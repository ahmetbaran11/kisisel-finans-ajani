"""Web arayüzünün bileşim kökü.

Web katmanı somut hiçbir sınıfı tanımaz; ihtiyacı olan her şeyi buradan
hazır alır.

İZOLASYON (ADR-0021): her kullanıcının kendi veritabanı dosyası vardır ve
klasörün adı kullanıcı adı değil RASTGELE kimliktir.
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from finans_ajani.alan.butce.butce_kalemi import ButceKalemi
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.deger_nesneleri.normalizasyon import isyeri_anahtari
from finans_ajani.alan.kurallar.belirtim import KategoriEsittir, KendiHesabina
from finans_ajani.alan.mukerrer import kayitli_tekrarlar
from finans_ajani.alan.varliklar.ekstre_durumu import Durum
from finans_ajani.alan.varliklar.kullanici import Kullanici
from finans_ajani.altyapi.depo.sqlite_depolar import SqliteIslemDeposu
from finans_ajani.altyapi.depo.sqlite_kullanici_deposu import (
    SqliteKullaniciDeposu,
    SqliteOturumDeposu,
    kullanici_baglantisi_ac,
)
from finans_ajani.altyapi.depo.sqlite_plan_deposu import (
    SqlitePanoSorgulari,
    SqlitePlanDeposu,
)
from finans_ajani.altyapi.gizlilik.desen_maskeleyici import DesenMaskeleyici
from finans_ajani.altyapi.kimlik.scrypt_ozetleyici import ScryptOzetleyici
from finans_ajani.altyapi.llm.ollama_istemcisi import OllamaIstemcisi
from finans_ajani.altyapi.llm.ollama_sunucusu import OllamaSunucusu
from finans_ajani.altyapi.siniflandirici.hafizali import (
    HafizaliSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.kural_tabanli import (
    KuralTabanliSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.llm import (
    ISYERI_ISTEMI,
    LlmSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.maskeleyen import (
    MaskeleyenSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.varsayilan import (
    VarsayilanSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.zincir import ZincirSiniflandirici
from finans_ajani.altyapi.sistem_saati import SistemSaati
from finans_ajani.kurulum.konteyner import (
    Konteyner,
    konteyner_kur,
)
from finans_ajani.uygulama.ajan import HatSonucu
from finans_ajani.uygulama.komutlar.kategori_duzelt import ELLE
from finans_ajani.uygulama.kullanim_durumlari.butce_raporu_uret import (
    ButceRaporuUret,
)
from finans_ajani.uygulama.kullanim_durumlari.ekstreyi_ice_aktar import (
    dosya_ozeti,
)
from finans_ajani.uygulama.kullanim_durumlari.kalanlari_sor import (
    KalanlariModeleSor,
)
from finans_ajani.uygulama.kullanim_durumlari.kimlik import (
    DenemeSayaci,
    KimlikServisi,
)
from finans_ajani.uygulama.kullanim_durumlari.maas import MaasServisi
from finans_ajani.uygulama.kullanim_durumlari.pano import TOPLAM, PanoOlustur
from finans_ajani.uygulama.portlar.ekstre_okuyucu import EkstreOkumaHatasi
from finans_ajani.uygulama.portlar.siniflandirici import Siniflandirici

VARSAYILAN_VERI = Path("veri/kullanicilar")
# İsteğe bağlı, depoya girmez: bu kurulumu kullananın kendi işyerleri.
VARSAYILAN_KISISEL = Path("veri/kisisel-kurallar.json")
VARSAYILAN_ODEMELER = Path("veri/odeme-kurallari.json")
VARSAYILAN_MARKALAR = Path("veri/markalar.json")
VARSAYILAN_SEKTORLER = Path("veri/sektor-sozcukleri.json")
# Model ilk soruda diskten belleğe yüklenir; bu tek başına 20 sn sürebilir.
MODEL_SURESI_SN = 60.0
# Kurallar ya da model istemi değişince ARTIRILIR: eski sürümün otomatik
# kararları silinip yeniden verilir. Kullanıcının kararlarına dokunulmaz.
SINIFLANDIRMA_SURUMU = "6"
AYAR_SURUM = "siniflandirma_surumu"
AYAR_AYRI_BELGELER = "ayri_belgeler"
AYAR_IBANLAR = "ibanlar"


@dataclass
class KullaniciAlani:
    """Tek kullanıcının verisine bağlı, istek ömürlü nesne takımı."""

    k: Konteyner
    plan: SqlitePlanDeposu
    sorgu: SqlitePanoSorgulari
    maas: MaasServisi
    pano: PanoOlustur
    kalanlari_sor: KalanlariModeleSor
    kok: Path

    def eski_kararlari_yenile(self) -> bool:
        """Önceki sürümün otomatik kararlarını yeniden verilmek üzere siler."""
        if self.plan.ayar(AYAR_SURUM) == SINIFLANDIRMA_SURUMU:
            return False
        depo = self.k.islem_deposu
        with self.k.transaction():
            eski = [i for kaynak in ("KURAL", "HAFIZA", "LLM")
                    for i in depo.kaynaktan_siniflandirilanlar(kaynak)]
            for islem in eski:
                depo.kategori_guncelle(islem.islem_anahtari, None, None, None)
            self.plan.ayar_yaz(AYAR_SURUM, SINIFLANDIRMA_SURUMU)
        return bool(eski)

    def duzeltmeyi_yay(self, islem_anahtari: str) -> None:
        """Aynı işyerinin OTOMATİK kararlı işlemlerini düzeltmeye uydurur.

        Düzeltme geri alınınca da çağrılır: kardeş işlemler de düzeltmeden
        önceki karara döner. Elle düzeltilmiş işleme hiç dokunulmaz.
        """
        depo = self.k.islem_deposu
        kaynak = depo.bul(islem_anahtari)
        if kaynak is None:
            return
        anahtar = isyeri_anahtari(kaynak.aciklama)
        verilen = kaynak.kategori_kaynagi
        verilen = "HAFIZA" if verilen == ELLE else verilen
        with self.k.transaction():
            for i in depo.tumu():
                if (i.kategori_kaynagi == ELLE or i.yon is not kaynak.yon
                        or isyeri_anahtari(i.aciklama) != anahtar):
                    continue
                depo.kategori_guncelle(
                    i.islem_anahtari, kaynak.kategori, kaynak.guven, verilen)

    def tekrarlar(self) -> list:
        """Kullanıcının "bunlar ayrı" dediği belgeler bir daha sorulmaz."""
        ayri = self.plan.ayar(AYAR_AYRI_BELGELER).split()
        return kayitli_tekrarlar(
            i for i in self.k.islem_deposu.tumu()
            if i.kaynak_ekstre_ozeti not in ayri)

    def tekrarlari_kaldir(self) -> int:
        """Önceden iki kez kaydedilmiş işlemlerin fazla kopyasını siler."""
        with self.k.transaction():
            ciftler = self.tekrarlar()
            for fazla, korunan in ciftler:
                self.plan.maas_islemini_tasi(
                    fazla.islem_anahtari, korunan.islem_anahtari)
            return self.k.islem_deposu.sil(
                f.islem_anahtari for f, _ in ciftler)

    def belge_isle(self, yol: Path, hesap: str, zorla: bool) -> HatSonucu:
        # Okunamamış dosyayı yeniden yüklemek, kullanıcının "tekrar dene"
        # kararının kendisidir.
        onceki = self.k.ekstre_deposu.bul(dosya_ozeti(yol))
        if onceki is not None and onceki.durum is Durum.KARANTINA:
            zorla = True
        elif onceki is not None and zorla \
                and onceki.durum is Durum.TAMAMLANDI:
            with self.k.transaction():
                self.plan.ayar_yaz(AYAR_AYRI_BELGELER, " ".join({
                    *self.plan.ayar(AYAR_AYRI_BELGELER).split(),
                    onceki.icerik_ozeti}))
        return self.k.ajan.dosyayi_isle(
            yol, hesap_id=hesap or self._hesabi_tahmin_et(yol),
            rapor_ver=False, zorla=zorla,
        )

    def _hesabi_tahmin_et(self, yol: Path) -> str:
        """Hesap verilmediyse bankanın biçim adı hesap olur.

        Hesap, doğal anahtarın parçasıdır. Bütün bankaları tek hesaba
        yazmak, iki bankadaki aynı gün/aynı tutarlı işlemi mükerrer
        sayardı.
        """
        try:
            return self.k.secici.sec(yol).profil_adi
        except EkstreOkumaHatasi:
            return "bilinmiyor"


@dataclass
class WebKurulumu:
    veri: Path = VARSAYILAN_VERI
    kisisel: Path = VARSAYILAN_KISISEL
    odemeler: Path = VARSAYILAN_ODEMELER
    markalar: Path = VARSAYILAN_MARKALAR
    sektorler: Path = VARSAYILAN_SEKTORLER
    istemci: object = field(default_factory=OllamaIstemcisi)
    model_sunucusu: object = field(default_factory=OllamaSunucusu)
    saat: object = field(default_factory=SistemSaati)
    ozetleyici: object = field(default_factory=ScryptOzetleyici)
    _sayac: DenemeSayaci = field(default_factory=DenemeSayaci)

    @contextmanager
    def kimlik(self) -> Iterator[KimlikServisi]:
        baglanti = kullanici_baglantisi_ac(self.veri / "kullanicilar.db")
        try:
            yield KimlikServisi(
                SqliteKullaniciDeposu(baglanti), SqliteOturumDeposu(baglanti),
                self.ozetleyici, self.saat, self._sayac,
            )
        finally:
            baglanti.close()

    def klasor(self, kullanici: Kullanici) -> Path:
        return self.veri / kullanici.kimlik

    @contextmanager
    def alan(
        self, kullanici: Kullanici
    ) -> Iterator[KullaniciAlani]:
        kok = self.klasor(kullanici)
        k = konteyner_kur(
            veritabani=kok / "finans.db", saat=self.saat,
            halkalari_kur=self._halkalar,
        )
        plan = SqlitePlanDeposu(k.baglanti)
        try:
            raporcu = ButceRaporuUret(
                k.islem_deposu, _kalemler(plan),
                KendiHesabina(ibanlar=plan.ayar(AYAR_IBANLAR).split()),
            )
            maas = MaasServisi(k.islem_deposu, plan)
            yield KullaniciAlani(
                k=k, plan=plan, sorgu=SqlitePanoSorgulari(k.baglanti),
                maas=maas,
                pano=PanoOlustur(k.islem_deposu, plan, raporcu, maas),
                kalanlari_sor=KalanlariModeleSor(
                    self._model(), k.islem_deposu, k.transaction),
                kok=kok,
            )
        finally:
            k.kapat()

    def _halkalar(self, depo: SqliteIslemDeposu) -> list[Siniflandirici]:
        """Anında karar veren halkalar, güvenilirlik sırasıyla.

        Kullanıcının kendi kararı her şeyden öncedir. Modelin eski kararı
        en sondadır: sonradan eklenen bir kural onu düzeltebilsin.
        `kurallar.json` burada YOKTUR: ölçümün parçası olduğu için
        değiştirilemiyor, sözcük ortasına baktığı için de "taksit"e ULASIM,
        "viski"ye FATURA diyordu.
        """
        return [
            HafizaliSiniflandirici("kullanici", lambda:
                                   depo.kaynaktan_siniflandirilanlar(ELLE)),
            *([KuralTabanliSiniflandirici(self.kisisel)]
              if self.kisisel.exists() else []),
            KuralTabanliSiniflandirici(self.odemeler),
            KuralTabanliSiniflandirici(self.markalar),
            KuralTabanliSiniflandirici(self.sektorler),
            HafizaliSiniflandirici("model", lambda:
                                   depo.kaynaktan_siniflandirilanlar("LLM")),
            VarsayilanSiniflandirici(),
        ]

    def _model(self) -> Siniflandirici:
        return MaskeleyenSiniflandirici(
            LlmSiniflandirici(self.istemci, MODEL_SURESI_SN, ISYERI_ISTEMI),
            DesenMaskeleyici())

    def olcum_zinciri(self) -> Siniflandirici:
        """Web'in zinciri, HAFIZASIZ: her satır ilk kez görülüyormuş gibi."""
        class Hafizasiz:
            def kaynaktan_siniflandirilanlar(self, _):
                return []

        return ZincirSiniflandirici(self._halkalar(Hafizasiz()), esik=0.0)

    def olcum_modeli(self) -> KalanlariModeleSor:
        return KalanlariModeleSor(self._model(), None, None)

    def yapay_zeka_hazir_mi(self) -> bool:
        return self.istemci.erisilebilir_mi()


def _kalemler(plan: SqlitePlanDeposu) -> tuple[ButceKalemi, ...]:
    """Kullanıcının kategori limitlerini aynı Specification'a bağlar."""
    return tuple(
        ButceKalemi(ad, KategoriEsittir(KategoriKodu(ad)), limit)
        for ad, limit in plan.limitler().items() if ad != TOPLAM
    )
