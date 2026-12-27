"""Dönem raporu ve bütçe değerlendirmesi — use-case katmanı.

Bu sınıf SQLite'ı, arayüzü, dosya biçimlerini BİLMEZ. Yalnızca IslemDeposu
portunu ve alan nesnelerini tanır.

RAPORUN DÜRÜSTLÜK KURALI
------------------------
Rapor, bilmediği şeyi bildiği gibi göstermez. Üç ayrı toplam tutar:

  1. Sınıflandırılmış gider — kategorilere dağılmış, bütçeye sayılan.
  2. Sınıflandırılmamış gider — AYRI gösterilir, DIGER'e karıştırılmaz.
  3. Kendi hesabına transfer — giderden tamamen DIŞARIDA.

İkincisini DIGER sayan bir rapor "her şeyi biliyorum" der. Üçüncüsünü
gider sayan rapor ise aylık toplamı şişirir: gerçek dekontlarda 4 giden
havalenin 2'si kullanıcının kendi hesabınaydı.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from finans_ajani.alan.butce.butce_kalemi import ButceDurumu, ButceKalemi
from finans_ajani.alan.butce.donem import Donem
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.deger_nesneleri.para import Para
from finans_ajani.alan.kurallar.belirtim import Belirtim, Dogru, KategoriIcinde
from finans_ajani.alan.varliklar.islem import Islem
from finans_ajani.uygulama.portlar.islem_deposu import IslemDeposu

# Harcama SAYILMAYAN kategoriler. GELIR zaten gider değildir; TRANSFER ise
# paranın yer değiştirmesidir, yok olması değil.
HARCAMA_DISI = frozenset({KategoriKodu.GELIR, KategoriKodu.TRANSFER})


@dataclass(frozen=True, slots=True)
class KategoriSatiri:
    kategori: KategoriKodu
    toplam: Para
    adet: int

    @property
    def ad(self) -> str:
        return self.kategori.value


@dataclass(frozen=True, slots=True)
class DonemRaporu:
    donem: Donem
    hesap_id: str | None
    islem_sayisi: int
    gider: Para
    gelir: Para
    kategoriler: tuple[KategoriSatiri, ...]
    butceler: tuple[ButceDurumu, ...]
    bilinmeyen_gider: Para
    bilinmeyen_adet: int
    kendi_transferi: Para
    kendi_transferi_adet: int

    @property
    def net_kurus(self) -> int:
        """Gelir eksi gider. Negatif olabilir, bu yüzden Para değil."""
        return self.gelir.kurus - self.gider.kurus

    @property
    def kapsam(self) -> float:
        """Giderin ne kadarı sınıflandırılmış? Raporun kendi güven ölçüsü."""
        toplam = self.gider.kurus + self.bilinmeyen_gider.kurus
        return 1.0 if toplam == 0 else self.gider.kurus / toplam

    @property
    def asilan_butceler(self) -> tuple[ButceDurumu, ...]:
        return tuple(d for d in self.butceler if d.asildi_mi)


class ButceRaporuUret:
    def __init__(
        self,
        depo: IslemDeposu,
        kalemler: tuple[ButceKalemi, ...] = (),
        kendi_hesabi: Belirtim | None = None,
    ) -> None:
        self._depo = depo
        self._kalemler = tuple(kalemler)
        # Null Object: profil verilmemişse hiçbir işlem "kendi hesabım"
        # değildir. `if kendi_hesabi is not None` kontrolünü her çağrıya
        # serpiştirmemek için.
        self._kendi_hesabi = kendi_hesabi or ~Dogru()
        self._harcama_disi = KategoriIcinde(HARCAMA_DISI)

    def harcama_mi(self, islem: Islem) -> bool:
        """Gider toplamına giriyor mu? (sınıflandırılmamışlar DAHİL)"""
        return (
            islem.yon.giderdir
            and not self._kendi_hesabi.saglar(islem)
            and not self._harcama_disi.saglar(islem)
        )

    def calistir(
        self, donem: Donem, hesap_id: str | None = None
    ) -> DonemRaporu:
        islemler = self._depo.donem_islemleri(
            donem.baslangic, donem.bitis, hesap_id
        )
        return self.degerlendir(islemler, donem, hesap_id)

    def degerlendir(
        self,
        islemler: list[Islem],
        donem: Donem,
        hesap_id: str | None = None,
    ) -> DonemRaporu:
        """Hesaplamanın tamamı; depodan bağımsız olduğu için ayrı durur.

        Böylece bütçe mantığı veritabanı olmadan test edilebilir.
        """
        kategori_kurus: dict[KategoriKodu, int] = {}
        kategori_adet: dict[KategoriKodu, int] = {}
        gider = gelir = bilinmeyen = kendi = 0
        bilinmeyen_adet = kendi_adet = 0
        harcamalar: list[Islem] = []

        for islem in islemler:
            if self._kendi_hesabi.saglar(islem):
                kendi += islem.tutar.kurus
                kendi_adet += 1
                continue
            if not islem.yon.giderdir:
                if islem.gelirdir:
                    gelir += islem.tutar.kurus
                continue
            if islem.kategori is None:
                bilinmeyen += islem.tutar.kurus
                bilinmeyen_adet += 1
                continue
            if self._harcama_disi.saglar(islem):
                continue
            gider += islem.tutar.kurus
            kategori_kurus[islem.kategori] = (
                kategori_kurus.get(islem.kategori, 0) + islem.tutar.kurus
            )
            kategori_adet[islem.kategori] = (
                kategori_adet.get(islem.kategori, 0) + 1
            )
            harcamalar.append(islem)

        kategoriler = tuple(
            KategoriSatiri(k, Para(kurus), kategori_adet[k])
            for k, kurus in sorted(
                kategori_kurus.items(), key=lambda cift: (-cift[1], cift[0].value)
            )
        )
        return DonemRaporu(
            donem=donem,
            hesap_id=hesap_id,
            islem_sayisi=len(islemler),
            gider=Para(gider),
            gelir=Para(gelir),
            kategoriler=kategoriler,
            butceler=self._butceleri_olc(harcamalar, donem),
            bilinmeyen_gider=Para(bilinmeyen),
            bilinmeyen_adet=bilinmeyen_adet,
            kendi_transferi=Para(kendi),
            kendi_transferi_adet=kendi_adet,
        )

    def _butceleri_olc(
        self, harcamalar: list[Islem], donem: Donem
    ) -> tuple[ButceDurumu, ...]:
        """Her kalem için kapsamına giren harcamaları toplar.

        Kalemin dönem türü rapor dönemiyle uyuşmuyorsa kalem ATLANIR:
        haftalık bir limiti aylık toplamla karşılaştırmak, kullanıcıya
        dört kat aşım göstermek demektir.
        """
        durumlar = []
        for kalem in self._kalemler:
            if kalem.tur is not donem.tur:
                continue
            kapsanan = [i for i in harcamalar if kalem.kapsiyor_mu(i)]
            durumlar.append(
                ButceDurumu(
                    kalem=kalem,
                    donem=donem,
                    harcanan=Para(sum(i.tutar.kurus for i in kapsanan)),
                    islem_sayisi=len(kapsanan),
                )
            )
        return tuple(durumlar)


class DonemHatasi(ValueError):
    """Dönem metni anlaşılmadı — KULLANICI hatasıdır, çökme değil.

    Doğrulama olmadan `donemi_coz` ham `split`/`int` çağırıyordu ve
    'saçma' gibi bir girdi kullanıcıya Python yığın izi gösteriyordu.
    Yığın izi, yanlış yazılmış bir seçeneğin karşılığı olamaz: kullanıcı
    neyi yanlış yaptığını ondan anlayamaz.
    """


DONEM_BICIMLERI = "2026-03 | 2026-H12 | bu-ay | bu-hafta"


def donemi_coz(metin: str | None, bugun: date) -> Donem:
    """'2026-03', '2026-H12', 'bu-ay', 'bu-hafta' -> Donem.

    Tanımadığı her girdi için `DonemHatasi` fırlatır; sunum katmanı bunu
    yakalayıp tek satırlık bir ileti basar.
    """
    ham = (metin or "bu-ay").strip().lower()
    if ham == "bu-ay":
        return Donem.ayi_iceren(bugun)
    if ham == "bu-hafta":
        return Donem.haftayi_iceren(bugun)

    if "-h" in ham:
        yil_metni, _, hafta_metni = ham.partition("-h")
        if not (yil_metni.isdigit() and hafta_metni.isdigit()):
            raise DonemHatasi(
                f"'{metin}' anlaşılmadı. Hafta biçimi: 2026-H12 "
                f"(geçerli biçimler: {DONEM_BICIMLERI})"
            )
        hafta = int(hafta_metni)
        if not 1 <= hafta <= 53:
            raise DonemHatasi(
                f"hafta 1-53 arasında olmalı, '{hafta}' verildi"
            )
        try:
            baslangic = date.fromisocalendar(int(yil_metni), hafta, 1)
        except ValueError as hata:
            # 53. hafta her yılda yoktur; takvim söyler, biz uydurmayız.
            raise DonemHatasi(f"'{metin}': {hata}") from hata
        return Donem.haftayi_iceren(baslangic)

    yil_metni, ayrac, ay_metni = ham.partition("-")
    if not (ayrac and yil_metni.isdigit() and ay_metni.isdigit()):
        raise DonemHatasi(
            f"'{metin}' anlaşılmadı. Geçerli biçimler: {DONEM_BICIMLERI}"
        )
    ay = int(ay_metni)
    if not 1 <= ay <= 12:
        raise DonemHatasi(f"ay 1-12 arasında olmalı, '{ay}' verildi")
    return Donem.ay(int(yil_metni), ay)
