"""Doğruluk ÖLÇÜM HATTININ testleri — İster 4'ün altyapısı.

DİKKAT: Burada "LLM şu kadar doğru olmalı" diye bir iddia YOKTUR. Böyle bir
eşik koymak, modeli değiştirdiğimizde testin kırılması ve ekibin eşiği
sürekli aşağı çekmesi demek olurdu. Test edilen şey ÖLÇÜMÜN KENDİSİDİR:
hat çalışıyor mu, sayılar tutarlı mı, altın küme bozulmamış mı.

Sayıların kendisi `araclar/dogruluk_olc.py` ile üretilir ve rapora girer.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from araclar.dogruluk_olc import kumeyi_oku, olc
from araclar.altin_kume_uret import KAYITLAR, uret
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.kurulum.konteyner import (
    VARSAYILAN_KURALLAR,
    Dizilim,
    IstemciTuru,
    siniflandirici_kur,
)

BANTLAR = {"kolay", "kural-kor", "ikisi-kor", "tuzak", "kesik"}


@pytest.fixture(scope="module")
def kume_yolu(tmp_path_factory) -> Path:
    return uret(tmp_path_factory.mktemp("altin") / "altin_kume.csv")


class TestAltinKumeButunlugu:
    def test_kayit_sayisi_sabittir(self):
        assert len(KAYITLAR) == 66

    def test_her_etiket_sozluktedir(self):
        for kayit in KAYITLAR:
            assert KategoriKodu(kayit[-2]) in KategoriKodu.tum_kodlar()

    def test_bantlar_beklenen_kumedir(self):
        assert {k[-1] for k in KAYITLAR} == BANTLAR

    def test_ayrim_katmanlidir(self, kume_yolu):
        """Her bandın HEM geliştirme HEM değerlendirme tarafı olmalı.

        İlk tasarımda ayrım sıraya göreydi ve geliştirme kümesi yalnızca
        'kolay' satırlardan oluşuyordu; o hâliyle zor bantlarda kural hatası
        ayıklanamıyordu.
        """
        gelistirme = {s.band for s in kumeyi_oku(kume_yolu, "gelistirme")}
        degerlendirme = {s.band for s in kumeyi_oku(kume_yolu, "degerlendirme")}
        assert gelistirme == BANTLAR
        assert degerlendirme == BANTLAR

    def test_iki_bolum_ortusmez(self, kume_yolu):
        g = {s.sira for s in kumeyi_oku(kume_yolu, "gelistirme")}
        d = {s.sira for s in kumeyi_oku(kume_yolu, "degerlendirme")}
        assert not (g & d)
        assert len(g | d) == 66


@pytest.fixture(scope="module")
def satirlar(kume_yolu):
    return kumeyi_oku(kume_yolu, "degerlendirme")


def _kol(dizilim: Dizilim):
    return siniflandirici_kur(
        dizilim, VARSAYILAN_KURALLAR, istemci_turu=IstemciTuru.SAHTE
    )


class TestOlcumHatti:
    @pytest.mark.parametrize(
        "dizilim", list(Dizilim), ids=lambda d: d.value
    )
    def test_her_kol_cokmeden_olculur(self, dizilim, satirlar):
        olcum = olc(dizilim.value, _kol(dizilim), satirlar)
        assert olcum.toplam == len(satirlar)
        assert olcum.hatali == 0
        assert 0.0 <= olcum.kapsam <= 1.0
        assert 0.0 <= olcum.isabet <= 1.0
        assert 0.0 <= olcum.dogruluk <= 1.0

    def test_sayilar_tutarlidir(self, satirlar):
        olcum = olc("kural", _kol(Dizilim.KURAL), satirlar)
        # Doğru sayısı = karar verilip doğru olanlar + tesadüfi isabetler
        assert olcum.dogru == olcum.dogru_karar_verilende + olcum.tesadufi_isabet
        assert olcum.dogru_karar_verilende <= olcum.karar_verilen
        assert olcum.karar_verilen + olcum.hatali <= olcum.toplam

    def test_olcum_deterministiktir(self, satirlar):
        """Sahte istemci rastgele değildir; aynı koşu aynı sayıyı vermeli."""
        a = olc("x", _kol(Dizilim.HIBRIT), satirlar)
        b = olc("x", _kol(Dizilim.HIBRIT), satirlar)
        assert (a.dogru, a.karar_verilen) == (b.dogru, b.karar_verilen)

    def test_kaotik_model_olcumu_cokertmez(self, satirlar):
        """Bozuk model doğruluğu düşürür ama hattı durdurmaz."""
        kol = siniflandirici_kur(
            Dizilim.HIBRIT, VARSAYILAN_KURALLAR, istemci_turu=IstemciTuru.KAOTIK
        )
        olcum = olc("kaotik", kol, satirlar)
        assert olcum.toplam == len(satirlar)
        assert olcum.hatali == 0, "Zincir bozuk halkayı yutmalıydı"


class TestTavirFarki:
    """İster 4'ün asıl sorusu: iki gerçeklemenin TAVRI nasıl farklı?"""

    def test_kural_tabanli_bilmedigini_uydurmaz(self, satirlar):
        """Devreden sınıflandırıcı: kapsamı düşük, isabeti yüksek."""
        olcum = olc("kural", _kol(Dizilim.KURAL), satirlar)
        assert olcum.kapsam < 1.0, "Kural tabanlı her şeye cevap vermemeli"
        assert olcum.isabet >= 0.9, (
            "Kural tabanlının değeri, cevap verdiğinde haklı olmasıdır"
        )

    def test_hibrit_kapsami_yalniz_kuraldan_genistir(self, satirlar):
        """Zincirin varlık sebebi: LLM, kuralın devrettiğini üstlenir."""
        kural = olc("kural", _kol(Dizilim.KURAL), satirlar)
        hibrit = olc("hibrit", _kol(Dizilim.HIBRIT), satirlar)
        assert hibrit.kapsam > kural.kapsam

    def test_hibrit_kural_kararlarini_bozmaz(self, satirlar):
        """Zincirde kural ÖNCE gelir; LLM onun kararlarını ezemez."""
        kural = olc("kural", _kol(Dizilim.KURAL), satirlar)
        hibrit = olc("hibrit", _kol(Dizilim.HIBRIT), satirlar)
        assert hibrit.dogru_karar_verilende >= kural.dogru_karar_verilende
