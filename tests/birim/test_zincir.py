"""ZincirSiniflandirici'nin DEVRETME KARARI.

NEDEN AYRI DOSYA. Zincirin kendisi sözleşme testinden geçiyor (bir
`Siniflandirici`dir) ve maskeleme testleri onu hata yutarken sınıyor.
Ama zincirin asıl kararı — "bu halkanın cevabını kabul edeyim mi, yoksa
bir sonrakine mi geçeyim?" — hiçbir yerde doğrudan sınanmıyordu. O karar
tek bir satırdır:

    if sonuc.karar_verildi and float(sonuc.guven) >= self._esik:

İçinde iki koşul ve bir sınır değeri var; üçü de ayrı ayrı yanlış
olabilir. Akış diyagramı (`docs/gorunumler/07-akis.md`) bu elması
çizdiği için testi de yazıldı: çizilen davranışın denetlenmesi gerekir.
"""
from __future__ import annotations

from datetime import date

import pytest

from finans_ajani.alan.deger_nesneleri.guven_skoru import GuvenSkoru
from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.altyapi.siniflandirici.zincir import (
    VARSAYILAN_ESIK,
    ZincirSiniflandirici,
)
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaHatasi,
    SiniflandirmaIstegi,
    SiniflandirmaSonucu,
    SiniflandiriciKaynagi,
    Yetenek,
)


def istek(aciklama: str = "MARKET ALISVERIS") -> SiniflandirmaIstegi:
    return SiniflandirmaIstegi(
        islem_id="t1",
        tarih=date(2026, 3, 1),
        aciklama=aciklama,
        tutar_kurus=12_500,
        yon=IslemYonu.BORC,
    )


class SahteHalka:
    """Ne döneceği dışarıdan verilen halka.

    Gerçek halkaların (kural, LLM) kendi karmaşıklığı var; burada sınanan
    onlar değil, ZİNCİRİN kararı. O yüzden halka bilerek aptal.
    """

    def __init__(
        self,
        ad: str,
        kategori: KategoriKodu | None = None,
        guven: float = 1.0,
        patlat: bool = False,
    ) -> None:
        self._ad = ad
        self._kategori = kategori
        self._guven = guven
        self._patlat = patlat
        self.cagrildi = 0

    @property
    def ad(self) -> str:
        return self._ad

    @property
    def yetenek(self) -> Yetenek:
        return Yetenek.BAZEN_DEVREDER

    @property
    def sure_butcesi_sn(self) -> float:
        return 1.0

    def siniflandir(self, _istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu:
        self.cagrildi += 1
        if self._patlat:
            raise SiniflandirmaHatasi(f"{self._ad} bilerek patladı")
        if self._kategori is None:
            return SiniflandirmaSonucu.karar_veremedim(f"{self._ad} bilmiyor")
        return SiniflandirmaSonucu(
            kategori=self._kategori,
            guven=GuvenSkoru(self._guven),
            kaynak=SiniflandiriciKaynagi.KURAL,
            gerekce=self._ad,
        )


class TestEsikKarari:
    def test_esigin_altindaki_karar_devredilir(self):
        zayif = SahteHalka("zayif", KategoriKodu.YEMEK, guven=0.3)
        guclu = SahteHalka("guclu", KategoriKodu.MARKET, guven=0.9)

        sonuc = ZincirSiniflandirici([zayif, guclu], esik=0.5).siniflandir(istek())

        assert sonuc.kategori is KategoriKodu.MARKET, (
            "0,3 güvenli karar eşiği geçmemeliydi"
        )
        assert guclu.cagrildi == 1, "İkinci halkaya hiç gidilmemiş"

    def test_esige_ESIT_guven_kabul_edilir(self):
        """Sınır değeri: karşılaştırma `>=`, `>` değil.

        `>` yazılsaydı tam eşikteki her karar boşa gider ve zincir
        gereksiz yere bir sonraki halkaya — çoğu kurulumda modele —
        giderdi. Sınır testi olmadan bu sessizce yanlış kalır.
        """
        tam = SahteHalka("tam", KategoriKodu.YEMEK, guven=0.5)
        sonraki = SahteHalka("sonraki", KategoriKodu.MARKET, guven=0.9)

        sonuc = ZincirSiniflandirici([tam, sonraki], esik=0.5).siniflandir(istek())

        assert sonuc.kategori is KategoriKodu.YEMEK
        assert sonraki.cagrildi == 0, "Eşiğe eşit karar kabul edilmeliydi"

    @pytest.mark.parametrize("guven", [0.49999, 0.5, 0.50001])
    def test_sinirin_iki_yani(self, guven):
        halka = SahteHalka("h", KategoriKodu.YEMEK, guven=guven)
        yedek = SahteHalka("yedek", KategoriKodu.MARKET, guven=1.0)

        ZincirSiniflandirici([halka, yedek], esik=0.5).siniflandir(istek())

        beklenen = 0 if guven >= 0.5 else 1
        assert yedek.cagrildi == beklenen

    def test_varsayilan_esik_yarimdir(self):
        """Eşiğin değeri belgede geçiyor; sabit kayarsa belge bayatlar."""
        assert VARSAYILAN_ESIK == 0.5


class TestDevretmeSebepleri:
    def test_karar_veremeyen_halka_devreder(self):
        bilmeyen = SahteHalka("bilmeyen", kategori=None)
        bilen = SahteHalka("bilen", KategoriKodu.KIRA, guven=0.8)

        sonuc = ZincirSiniflandirici([bilmeyen, bilen]).siniflandir(istek())

        assert sonuc.kategori is KategoriKodu.KIRA
        assert bilen.cagrildi == 1

    def test_patlayan_halka_zinciri_durdurmaz(self):
        patlayan = SahteHalka("patlayan", patlat=True)
        bilen = SahteHalka("bilen", KategoriKodu.KIRA, guven=0.8)

        sonuc = ZincirSiniflandirici([patlayan, bilen]).siniflandir(istek())

        assert sonuc.kategori is KategoriKodu.KIRA
        assert "atlanan halkalar" in sonuc.gerekce
        assert "patlayan" in sonuc.gerekce, "Hata KAYBOLMAMALI, gerekçede durmalı"

    def test_hicbiri_karar_veremezse_VARSAYILAN(self):
        zincir = ZincirSiniflandirici([
            SahteHalka("a", kategori=None),
            SahteHalka("b", kategori=None),
        ])

        sonuc = zincir.siniflandir(istek("ZZQJ BILINMEYEN"))

        assert sonuc.kaynak is SiniflandiriciKaynagi.VARSAYILAN
        assert sonuc.karar_verildi is False
        assert float(sonuc.guven) == 0.0

    def test_hepsi_patlarsa_yine_de_sonuc_doner(self):
        """S8: üçüncü ihtimal yok — ya sonuç ya SiniflandirmaHatasi."""
        zincir = ZincirSiniflandirici([
            SahteHalka("a", patlat=True),
            SahteHalka("b", patlat=True),
        ])

        sonuc = zincir.siniflandir(istek())

        assert sonuc.kaynak is SiniflandiriciKaynagi.VARSAYILAN
        assert "a" in sonuc.gerekce and "b" in sonuc.gerekce

    def test_hatalari_yut_kapaliyken_hata_yukari_cikar(self):
        zincir = ZincirSiniflandirici(
            [SahteHalka("a", patlat=True)], hatalari_yut=False
        )
        with pytest.raises(SiniflandirmaHatasi):
            zincir.siniflandir(istek())


class TestSiraOnemlidir:
    def test_ilk_yeterli_halka_kazanir_sonrakiler_cagrilmaz(self):
        ilk = SahteHalka("ilk", KategoriKodu.YEMEK, guven=0.9)
        sonraki = SahteHalka("sonraki", KategoriKodu.MARKET, guven=1.0)

        sonuc = ZincirSiniflandirici([ilk, sonraki]).siniflandir(istek())

        assert sonuc.kategori is KategoriKodu.YEMEK
        assert sonraki.cagrildi == 0, (
            "Zincir erken dönmeli: LLM halkası boşuna çağrılırsa "
            "hem yavaşlar hem gereksiz veri gönderilir"
        )

    def test_bos_zincir_kurulamaz(self):
        with pytest.raises(ValueError):
            ZincirSiniflandirici([])
