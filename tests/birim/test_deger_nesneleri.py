from __future__ import annotations

import pytest

from finans_ajani.alan.deger_nesneleri.guven_skoru import (
    GecersizGuvenHatasi,
    GuvenSkoru,
)
from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.para import GecersizParaHatasi, Para


class TestPara:
    @pytest.mark.parametrize(
        "ham, ayrac, beklenen",
        [
            ("-1.234,56", ",", 123456),
            ("1.234,56", ",", 123456),
            ("45,00", ",", 4500),
            ("0,99", ",", 99),
            ("1234.56", ".", 123456),
            ("81.89", ".", 8189),
            ("12000", ",", 1200000),
        ],
    )
    def test_banka_metinlerini_cozumler(self, ham, ayrac, beklenen):
        assert Para.metinden(ham, ondalik_ayraci=ayrac).kurus == beklenen

    def test_isaret_yok_sayilir_yon_ayri_alandadir(self):
        assert Para.metinden("-45,00").kurus == Para.metinden("45,00").kurus

    def test_negatif_para_reddedilir(self):
        with pytest.raises(GecersizParaHatasi):
            Para(-1)

    def test_bool_tamsayi_sayilmaz(self):
        with pytest.raises(GecersizParaHatasi):
            Para(True)

    def test_bos_tutar_reddedilir(self):
        with pytest.raises(GecersizParaHatasi):
            Para.metinden("   ")


class TestGuvenSkoru:
    @pytest.mark.parametrize("deger", [-0.01, 1.01, 2.0, -1])
    def test_aralik_disi_reddedilir(self, deger):
        with pytest.raises(GecersizGuvenHatasi):
            GuvenSkoru(deger)

    def test_sinirlar_kabul_edilir(self):
        assert float(GuvenSkoru.yok()) == 0.0
        assert float(GuvenSkoru.kesin()) == 1.0


class TestIslemYonu:
    def test_borc_giderdir(self):
        assert IslemYonu.BORC.giderdir
        assert not IslemYonu.ALACAK.giderdir
