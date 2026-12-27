"""Web zinciri ölçümünün testleri: küme bozulmadı mı, araç doğru mu sayıyor?"""
from __future__ import annotations

from araclar.dogruluk_olc import kumeyi_oku, olc
from araclar.web_dogruluk import KUME, WebZinciri, web_kurulumu
from finans_ajani.kurulum.konteyner import (
    VARSAYILAN_KURALLAR,
    Dizilim,
    IstemciTuru,
    siniflandirici_kur,
)


def test_bolumler_ORTUSMEZ():
    g, d = ({s.istek.aciklama for s in kumeyi_oku(KUME, b)}
            for b in ("gelistirme", "degerlendirme"))
    assert len(d) == 46 and not g & d


def test_web_kurallari_karar_verdiginde_eski_kuraldan_KOTU_degil():
    """Eşik değil KARŞILAŞTIRMA: aynı satırlarda iki kural kümesi."""
    satirlar = kumeyi_oku(KUME, "degerlendirme")
    eski = olc("eski", siniflandirici_kur(
        Dizilim.KURAL, VARSAYILAN_KURALLAR, istemci_turu=IstemciTuru.SAHTE),
        satirlar)
    web = olc("web", WebZinciri(web_kurulumu(), False), satirlar)
    assert web.kapsam > eski.kapsam
    assert web.isabet >= eski.isabet


def test_modelsiz_zincir_bilmedigini_VARSAYILAN_ile_soyler():
    satirlar = kumeyi_oku(KUME, "degerlendirme")
    web = olc("web", WebZinciri(web_kurulumu(), False), satirlar)
    assert web.karar_verilen < web.toplam
    assert web.hatali == 0
