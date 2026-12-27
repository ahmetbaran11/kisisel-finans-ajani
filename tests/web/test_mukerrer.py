"""Aynı ekstre iki hesap adıyla gelirse harcama iki kez SAYILMAZ (ADR-0023)."""
from __future__ import annotations

import pytest

from tests.web.conftest import BASLIK

SATIRLAR = [(g, f"ISYERI {ad}", 10 * g) for g, ad in
            enumerate(("ALFA", "BETA", "GAMA", "DELTA", "EPSILON", "ZETA"), 1)]


def ekstre(satirlar) -> str:
    return BASLIK + "".join(f"{g:02}.03.2026;{ad};-{t},00;0,00\n"
                            for g, ad, t in satirlar)


def islemler(t) -> list:
    return t.iste("GET", "/api/islemler", sorgu={"donem": "2026-03"}
                  ).json["islemler"]


def belge(t, ad):
    return next(b for b in t.iste("GET", "/api/belgeler").json
                if b["ad"] == ad)


def eskiden_iki_kez_kaydet(t, monkeypatch):
    """Bu korumadan ÖNCE yüklenmiş veriyi kurar."""
    yol = "finans_ajani.uygulama.kullanim_durumlari.ekstreyi_ice_aktar."
    with monkeypatch.context() as m:
        for ad in ("baska_hesaptakileri_ayikla", "ikinci_kopyayi_ayikla"):
            m.setattr(yol + ad, lambda satirlar, *_: (satirlar, 0))
        t.yukle(ekstre(SATIRLAR), hesap="bir")
        t.yukle(ekstre(SATIRLAR) + "\n", "kopya.csv", hesap="iki")


def test_ayni_ekstre_baska_hesap_adiyla_EKLENMEZ(ali):
    ali.yukle(ekstre(SATIRLAR), hesap="bir")
    farkli_yazim = [(g, ad + " TR", t) for g, ad, t in SATIRLAR]
    ali.yukle(ekstre(farkli_yazim), "kopya.csv", hesap="iki")
    assert len(islemler(ali)) == 6
    assert ali.ilerleme[-1]["mukerrer"] == 6
    b = belge(ali, "kopya.csv")
    assert b["durum"] == "TAMAMLANDI" and "6 tanesi" in b["not"]


def test_yalnizca_EKSIK_satirlar_eklenir(ali):
    ali.yukle(ekstre(SATIRLAR), hesap="bir")
    ali.yukle(ekstre([*SATIRLAR, (9, "YENI YER", 7)]), "uzun.csv", hesap="iki")
    assert len(islemler(ali)) == 7


def test_kullanici_israr_ederse_hepsi_eklenir(ali):
    ali.yukle(ekstre(SATIRLAR), hesap="bir")
    ali.yukle(ekstre(SATIRLAR) + "\n", "kopya.csv", hesap="iki")
    no = belge(ali, "kopya.csv")["id"]
    assert ali.iste("POST", f"/api/belgeler/{no}/yeniden").kod == 202
    ali.uygulama.isler.bitmesini_bekle()
    assert len(islemler(ali)) == 12
    # "Bunlar ayrı" dendi; aynı soru bir daha sorulmaz.
    assert ali.iste("GET", "/api/tekrarlar").json["adet"] == 0


def test_iki_hesaptaki_tek_tuk_benzerlik_mukerrer_DEGILDIR(ali):
    ali.yukle(ekstre(SATIRLAR), hesap="bir")
    baska = [(g, "X", t if g < 4 else t + 1) for g, _, t in SATIRLAR]
    ali.yukle(ekstre(baska), "baska.csv", hesap="iki")
    assert len(islemler(ali)) == 12
    assert ali.iste("GET", "/api/tekrarlar").json["adet"] == 0


def test_listeyi_iki_kez_basan_belge_bir_kez_sayilir(ali):
    ali.yukle(ekstre(SATIRLAR + SATIRLAR))
    assert len(islemler(ali)) == 6


def test_gercekten_iki_kez_yapilan_harcama_KORUNUR(ali):
    ali.yukle(ekstre([*SATIRLAR, SATIRLAR[0]]))
    assert len(islemler(ali)) == 7


def test_eski_tekrarlar_bulunur_ONAYLA_silinir(ali, monkeypatch):
    eskiden_iki_kez_kaydet(ali, monkeypatch)
    assert ali.pano()["gider"] == 2 * 21_000
    assert ali.iste("GET", "/api/tekrarlar").json == {
        "adet": 6, "gider": 21_000}
    assert len(islemler(ali)) == 12              # sorulmadan silinmez
    assert ali.iste("POST", "/api/tekrarlar/kaldir").json == {"silinen": 6}
    assert ali.pano()["gider"] == 21_000
    assert ali.iste("GET", "/api/tekrarlar").json["adet"] == 0


@pytest.mark.parametrize("sira", [0, 1])
def test_elle_duzeltilen_kopya_KORUNUR(ali, monkeypatch, sira):
    eskiden_iki_kez_kaydet(ali, monkeypatch)
    ikili = [i for i in islemler(ali) if i["aciklama"] == "ISYERI ALFA"]
    ali.iste("PUT", f"/api/islemler/{ikili[sira]['id']}/kategori",
             {"kategori": "KANTIN"})
    ali.iste("POST", "/api/tekrarlar/kaldir")
    kalan = [i for i in islemler(ali) if i["aciklama"] == "ISYERI ALFA"]
    assert [(i["kategori"], i["kaynak"]) for i in kalan] == [
        ("KANTIN", "ELLE")]


def test_baskasinin_tekrarlari_gorunmez(ali, uygulama, monkeypatch):
    from tests.web.conftest import Tarayici

    eskiden_iki_kez_kaydet(ali, monkeypatch)
    veli = Tarayici(uygulama).kaydol("veli")
    assert veli.iste("GET", "/api/tekrarlar").json["adet"] == 0
    assert veli.iste("POST", "/api/tekrarlar/kaldir").json == {"silinen": 0}
    assert len(islemler(ali)) == 12
