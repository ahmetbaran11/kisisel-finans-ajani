"""Command kalıbı: düzeltme, geri alma, yineleme, kalıcı geçmiş."""
from __future__ import annotations

import pytest

from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.uygulama.komutlar.gecmis import GecmisDurumu
from finans_ajani.uygulama.komutlar.kategori_duzelt import (
    ELLE,
    KategoriDuzeltKomutu,
)
from finans_ajani.uygulama.komutlar.komut import Komut, KomutHatasi


@pytest.fixture
def islem_anahtari(konteyner, ornek_veri) -> str:
    konteyner.ice_aktar.calistir(ornek_veri / "vakif_2026_03.csv", "ev")
    konteyner.siniflandir.calistir()
    return konteyner.islem_deposu.tumu()[0].islem_anahtari


def _komut(konteyner, anahtar, kategori=KategoriKodu.YEMEK):
    return KategoriDuzeltKomutu(konteyner.islem_deposu, anahtar, kategori)


class TestKategoriDuzeltKomutu:
    def test_porta_uyar(self, konteyner, islem_anahtari):
        assert isinstance(_komut(konteyner, islem_anahtari), Komut)

    def test_calistir_kategoriyi_elle_olarak_yazar(self, konteyner, islem_anahtari):
        with konteyner.transaction():
            _komut(konteyner, islem_anahtari).calistir()

        islem = konteyner.islem_deposu.bul(islem_anahtari)
        assert islem.kategori is KategoriKodu.YEMEK
        assert islem.kategori_kaynagi == ELLE
        assert float(islem.guven) == 1.0

    def test_geri_al_onceki_durumu_aynen_geri_getirir(
        self, konteyner, islem_anahtari
    ):
        once = konteyner.islem_deposu.bul(islem_anahtari)
        komut = _komut(konteyner, islem_anahtari)

        with konteyner.transaction():
            komut.calistir()
        with konteyner.transaction():
            komut.geri_al()

        sonra = konteyner.islem_deposu.bul(islem_anahtari)
        assert sonra.kategori == once.kategori
        assert sonra.kategori_kaynagi == once.kategori_kaynagi
        assert sonra.guven == once.guven

    def test_calistirilmamis_komut_geri_alinamaz(self, konteyner, islem_anahtari):
        with pytest.raises(KomutHatasi):
            _komut(konteyner, islem_anahtari).geri_al()

    def test_olmayan_islem_hata_verir(self, konteyner):
        with pytest.raises(KomutHatasi):
            _komut(konteyner, "boyle-bir-anahtar-yok").calistir()


class TestKomutGecmisi:
    def test_bos_gecmiste_geri_alinamaz(self, konteyner):
        assert konteyner.gecmis.durum is GecmisDurumu.BOS
        with pytest.raises(KomutHatasi):
            konteyner.gecmis.geri_al()
        with pytest.raises(KomutHatasi):
            konteyner.gecmis.yinele()

    def test_yap_geri_al_yinele_dongusu(self, konteyner, islem_anahtari):
        once = konteyner.islem_deposu.bul(islem_anahtari).kategori

        with konteyner.transaction():
            konteyner.gecmis.yap(_komut(konteyner, islem_anahtari))
        assert konteyner.gecmis.durum is GecmisDurumu.GERI_ALINABILIR

        with konteyner.transaction():
            konteyner.gecmis.geri_al()
        assert konteyner.gecmis.durum is GecmisDurumu.YINELENEBILIR
        assert konteyner.islem_deposu.bul(islem_anahtari).kategori == once

        with konteyner.transaction():
            konteyner.gecmis.yinele()
        assert konteyner.gecmis.durum is GecmisDurumu.GERI_ALINABILIR
        assert (
            konteyner.islem_deposu.bul(islem_anahtari).kategori
            is KategoriKodu.YEMEK
        )

    def test_yeni_komut_yineleme_dalini_koparir(self, konteyner, islem_anahtari):
        """Geri aldıktan sonra yeni komut yapılırsa ileri gidilemez."""
        with konteyner.transaction():
            konteyner.gecmis.yap(_komut(konteyner, islem_anahtari))
        with konteyner.transaction():
            konteyner.gecmis.geri_al()
        with konteyner.transaction():
            konteyner.gecmis.yap(
                _komut(konteyner, islem_anahtari, KategoriKodu.ULASIM)
            )

        assert konteyner.gecmis.durum is GecmisDurumu.GERI_ALINABILIR
        with pytest.raises(KomutHatasi):
            konteyner.gecmis.yinele()

    def test_coklu_geri_alma_lifo_sirasiyla(self, konteyner, islem_anahtari):
        for kategori in (KategoriKodu.YEMEK, KategoriKodu.ULASIM, KategoriKodu.GIYIM):
            with konteyner.transaction():
                konteyner.gecmis.yap(_komut(konteyner, islem_anahtari, kategori))

        with konteyner.transaction():
            konteyner.gecmis.geri_al()
        assert (
            konteyner.islem_deposu.bul(islem_anahtari).kategori
            is KategoriKodu.ULASIM
        )
        with konteyner.transaction():
            konteyner.gecmis.geri_al()
        assert (
            konteyner.islem_deposu.bul(islem_anahtari).kategori
            is KategoriKodu.YEMEK
        )

    def test_gecmis_kalicidir(self, konteyner, islem_anahtari, tmp_path, saat):
        """CLI'da her komut ayrı bir süreçtir; geçmiş diskte yaşamalı."""
        from finans_ajani.kurulum.konteyner import konteyner_kur

        with konteyner.transaction():
            konteyner.gecmis.yap(_komut(konteyner, islem_anahtari))
        yol = tmp_path / "test.db"
        konteyner.kapat()

        yeni = konteyner_kur(yol, saat=saat)
        try:
            assert yeni.gecmis.durum is GecmisDurumu.GERI_ALINABILIR
            with yeni.transaction():
                yeni.gecmis.geri_al()
            assert yeni.gecmis.durum is GecmisDurumu.YINELENEBILIR
        finally:
            yeni.kapat()

    def test_iptal_edilen_kayit_silinmez(self, konteyner, islem_anahtari):
        """Denetim izi korunur: kayıt IPTAL olur, yok olmaz."""
        with konteyner.transaction():
            konteyner.gecmis.yap(_komut(konteyner, islem_anahtari))
        with konteyner.transaction():
            konteyner.gecmis.geri_al()
        with konteyner.transaction():
            konteyner.gecmis.yap(
                _komut(konteyner, islem_anahtari, KategoriKodu.ULASIM)
            )

        durumlar = [k["durum"] for k in konteyner.gecmis.kayitlar()]
        assert "IPTAL" in durumlar
        assert len(durumlar) == 2
