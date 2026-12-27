"""PanoOlustur — ana sayfa ve rapor ekranının tek veri kaynağı.

Hesabı BAŞTAN YAPMAZ: dönem toplamlarını `ButceRaporuUret`'ten, maaşı
`MaasServisi`'nden alır ve birleştirir. Ekran ile PDF raporu böylece
aynı kuralla aynı sayıyı söyler.

Tek fark bilinçlidir: ekrandaki "toplam gider" sınıflandırılmamış
harcamayı da İÇERİR ve onu dağılımda ayrı bir dilim olarak gösterir.
Kart "12.000 harcadınız" derken 2.000'i gizlemek olmaz.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from finans_ajani.alan.butce.donem import Donem
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.varliklar.islem import Islem
from finans_ajani.uygulama.kullanim_durumlari.butce_raporu_uret import (
    ButceRaporuUret,
    DonemRaporu,
)
from finans_ajani.uygulama.kullanim_durumlari.maas import (
    MaasDurumu,
    MaasServisi,
)
from finans_ajani.uygulama.portlar.islem_deposu import IslemDeposu
from finans_ajani.uygulama.portlar.plan_deposu import PlanDeposu

TOPLAM = "TOPLAM"
SINIFLANDIRILMAMIS = "SINIFLANDIRILMAMIS"


def onceki_ay(donem: Donem) -> Donem:
    yil, ay = donem.baslangic.year, donem.baslangic.month
    return Donem.ay(yil - 1, 12) if ay == 1 else Donem.ay(yil, ay - 1)


def yuzde_degisim(simdi: int, once: int) -> float | None:
    """Önceki ay sıfırsa karşılaştırma YOKTUR; sonsuz artış uydurulmaz."""
    return None if once <= 0 else (simdi - once) / once * 100


@dataclass(frozen=True, slots=True)
class DilimSatiri:
    kategori: str
    kurus: int
    adet: int
    oran: float


@dataclass(frozen=True, slots=True)
class Pano:
    donem: Donem
    gelir_kurus: int
    gider_kurus: int
    gelir_degisimi: float | None
    gider_degisimi: float | None
    limit_kurus: int | None
    dilimler: tuple[DilimSatiri, ...]
    maas: MaasDurumu
    en_yuksek: Islem | None
    en_dusuk: Islem | None
    gunluk_ortalama_kurus: int
    rapor: DonemRaporu
    son_islemler: tuple[Islem, ...]

    @property
    def net_kurus(self) -> int:
        return self.gelir_kurus - self.gider_kurus


class PanoOlustur:
    def __init__(
        self, islemler: IslemDeposu, plan: PlanDeposu,
        raporcu: ButceRaporuUret, maas: MaasServisi,
    ) -> None:
        self._islemler = islemler
        self._plan = plan
        self._raporcu = raporcu
        self._maas = maas

    def calistir(self, donem: Donem, bugun: date) -> Pano:
        islemler = self._islemler.donem_islemleri(donem.baslangic, donem.bitis)
        rapor = self._raporcu.degerlendir(islemler, donem)
        maas = self._maas.durum(donem)
        gelir = rapor.gelir.kurus + maas.gelire_eklenecek_kurus
        gider = _toplam_gider(rapor)

        once = onceki_ay(donem)
        once_rapor = self._raporcu.calistir(once)
        once_gelir = 0
        if once_rapor.islem_sayisi:
            once_gelir = (once_rapor.gelir.kurus
                          + self._maas.durum(once).gelire_eklenecek_kurus)

        harcamalar = sorted(
            (i for i in islemler if self._raporcu.harcama_mi(i)),
            key=lambda i: i.tutar.kurus,
        )
        limit = self._plan.limitler().get(TOPLAM)
        # İçinde bulunulan ayda henüz yaşanmamış günler ortalamayı düşürmesin.
        gun = donem.gun_sayisi
        if donem.icerir(bugun):
            gun = (bugun - donem.baslangic).days + 1
        return Pano(
            donem=donem,
            gelir_kurus=gelir,
            gider_kurus=gider,
            gelir_degisimi=yuzde_degisim(gelir, once_gelir),
            gider_degisimi=yuzde_degisim(gider, _toplam_gider(once_rapor)),
            limit_kurus=limit.kurus if limit else None,
            dilimler=_dilimler(rapor, gider),
            maas=maas,
            en_yuksek=harcamalar[-1] if harcamalar else None,
            en_dusuk=harcamalar[0] if harcamalar else None,
            gunluk_ortalama_kurus=round(gider / gun),
            rapor=rapor,
            son_islemler=tuple(reversed(islemler))[:6],
        )

    def harcama_mi(self, islem: Islem) -> bool:
        """Dağılım dilimlerine giren işlem mi? (panodaki hesapla aynı ölçüt)"""
        return self._raporcu.harcama_mi(islem)

    def egilim(self, son: Donem, ay_sayisi: int = 6) -> list[tuple[str, int, dict]]:
        """Son `ay_sayisi` ayın kategori toplamları, eskiden yeniye."""
        aylar = [son]
        while len(aylar) < ay_sayisi:
            aylar.append(onceki_ay(aylar[-1]))
        sonuc = []
        for donem in reversed(aylar):
            rapor = self._raporcu.calistir(donem)
            sonuc.append((
                donem.etiket, rapor.islem_sayisi,
                {d.kategori: d.kurus
                 for d in _dilimler(rapor, _toplam_gider(rapor))},
            ))
        return sonuc


def _toplam_gider(rapor: DonemRaporu) -> int:
    return rapor.gider.kurus + rapor.bilinmeyen_gider.kurus


def _dilimler(rapor: DonemRaporu, gider: int) -> tuple[DilimSatiri, ...]:
    ham = [(s.kategori.value, s.toplam.kurus, s.adet)
           for s in rapor.kategoriler]
    if rapor.bilinmeyen_adet:
        ham.append((SINIFLANDIRILMAMIS, rapor.bilinmeyen_gider.kurus,
                    rapor.bilinmeyen_adet))
    ham.sort(key=lambda s: -s[1])
    return tuple(
        DilimSatiri(ad, kurus, adet, kurus / gider if gider else 0.0)
        for ad, kurus, adet in ham
    )


def limit_anahtari_dogrula(ad: str) -> str:
    """Limit ya geneldir ya da bir HARCAMA kategorisinedir."""
    gecerli = {TOPLAM} | {
        k.value for k in KategoriKodu
        if k not in (KategoriKodu.GELIR, KategoriKodu.TRANSFER)
    }
    if ad not in gecerli:
        raise ValueError(f"Bu kategori için limit konulamaz: {ad}")
    return ad
