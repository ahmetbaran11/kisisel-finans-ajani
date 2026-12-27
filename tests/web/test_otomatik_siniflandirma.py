"""Yükleme -> kural -> sektör -> hafıza -> model: kullanıcı hiçbir şey yapmaz."""
from __future__ import annotations

import pytest

from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandiriciErisimHatasi,
)
from tests.web.conftest import BASLIK


def ekstre(*satirlar) -> str:
    return BASLIK + "".join(
        f"{gun:02}.03.2026;{ad};{tutar};0,00\n" for gun, ad, tutar in satirlar)


def kategoriler(t) -> dict:
    v = t.iste("GET", "/api/islemler", sorgu={"donem": "2026-03"}).json
    return {i["aciklama"]: (i["kategori"], i["kaynak"]) for i in v["islemler"]}


def duzelt(t, aciklama, kategori):
    v = t.iste("GET", "/api/islemler", sorgu={"donem": "2026-03"}).json
    no = next(i["id"] for i in v["islemler"] if i["aciklama"] == aciklama)
    assert t.iste("PUT", f"/api/islemler/{no}/kategori",
                  {"kategori": kategori}).kod == 200


KARISIK = ekstre((1, "MIGROS", "-10,00"), (2, "YILDIZ ECZANESI", "-20,00"),
                 (3, "ZORLU ADRES 12", "-30,00"),
                 (4, "ZORLU ADRES 57", "-40,00"))


def test_yukleme_tek_basina_HEPSINI_siniflandirir(ali, model):
    model.acik = True
    ali.yukle(KARISIK)
    assert kategoriler(ali) == {
        "MIGROS": ("MARKET", "KURAL"), "YILDIZ ECZANESI": ("SAGLIK", "KURAL"),
        "ZORLU ADRES 12": ("YEMEK", "LLM"), "ZORLU ADRES 57": ("YEMEK", "LLM")}
    assert len(model.istemler) == 1         # iki şube, TEK soru


def test_ilerleme_asamalari_ve_sayilari(ali, model):
    model.acik = True
    ali.yukle(KARISIK)
    o = ali.ilerleme
    assert [x["asama"] for x in o][:2] == ["SIRADA", "OKUNUYOR"]
    assert o[-1]["asama"] == "BITTI"
    assert len({x["id"] for x in o}) == 1
    ilk = next(x for x in o if x["asama"] == "YAPAY_ZEKA")
    assert (ilk["toplam"], ilk["kural"], ilk["kalan"]) == (4, 2, 2)
    assert (o[-1]["model"], o[-1]["kalan"], o[-1]["ay"]) == (2, 0, "2026-03")
    assert ali.iste("GET", "/api/ilerleme").json == []


def test_ikinci_ekstrede_ayni_isyeri_SORULMAZ(ali, model):
    model.acik = True
    ali.yukle(ekstre((3, "ZORLU ADRES 12", "-30,00")))
    ali.yukle(ekstre((9, "ZORLU ADRES 99", "-70,00")))
    assert len(model.istemler) == 1
    assert kategoriler(ali)["ZORLU ADRES 99"] == ("YEMEK", "HAFIZA")


def test_kullanicinin_duzeltmesi_kuraldan_ve_modelden_USTUNDUR(ali, model):
    model.acik = True
    ali.yukle(ekstre((1, "MIGROS", "-10,00"), (3, "ZORLU ADRES", "-30,00")))
    duzelt(ali, "MIGROS", "YEMEK")
    duzelt(ali, "ZORLU ADRES", "KIRA")
    ali.yukle(ekstre((11, "MIGROS 7", "-10,00"), (13, "ZORLU ADRES 8", "-3,00")))
    k = kategoriler(ali)
    assert k["MIGROS 7"] == ("YEMEK", "HAFIZA")
    assert k["ZORLU ADRES 8"] == ("KIRA", "HAFIZA")


def test_kosu_sirasindaki_elle_duzeltme_EZILMEZ(ali, model):
    model.acik = True

    def cevap(_):
        duzelt(ali, "ZORLU ADRES", "KIRA")
        return '{"kategori": "YEMEK", "guven": 0.9}'
    model.cevap = cevap
    ali.yukle(ekstre((3, "ZORLU ADRES", "-30,00")))
    assert kategoriler(ali)["ZORLU ADRES"] == ("KIRA", "ELLE")


@pytest.mark.parametrize("cevap", [
    '{"kategori": "KOZMETIK", "guven": 0.9}',      # sözlük dışı
    '{"kategori": "GELIR", "guven": 0.9}',         # harcama gelir olamaz
    '{"kategori": "TRANSFER", "guven": 0.9}',      # gideri rapordan silerdi
    '{"kategori": "YEMEK", "guven": 0.2}',         # emin değil
    "anlamsiz"])
def test_kullanilamaz_cevap_DIGER_olur_gider_KAYBOLMAZ(ali, model, cevap):
    model.acik = True
    model.cevap = lambda _: cevap
    ali.yukle(ekstre((3, "ZORLU ADRES", "-30,00")))
    assert kategoriler(ali)["ZORLU ADRES"] == ("DIGER", "LLM")
    assert ali.pano()["gider"] == 3_000


def test_model_kapaliyken_kurallar_calisir_acilinca_SURER(ali, model):
    ali.yukle(KARISIK)
    son = ali.ilerleme[-1]
    assert (son["asama"], son["kural"], son["kalan"]) == ("MODEL_YOK", 2, 2)
    assert ali.iste("POST", "/api/siniflandir").json == {
        "durum": "MODEL_YOK", "kalan": 2}
    model.acik = True
    assert ali.iste("POST", "/api/siniflandir").json["durum"] == "BASLADI"
    ali.uygulama.model_isleri.bitmesini_bekle()
    assert None not in {k for k, _ in kategoriler(ali).values()}
    assert ali.iste("POST", "/api/siniflandir").json == {"durum": "BITTI"}


def test_model_yarida_kapanirsa_yapilan_KORUNUR(ali, model):
    model.acik = True

    def cevap(_):
        if len(model.istemler) > 1:
            raise SiniflandiriciErisimHatasi("kapandı")
        return '{"kategori": "YEMEK", "guven": 0.9}'
    model.cevap = cevap
    ali.yukle(ekstre(*((n, f"ADRES {'ABCDEFGH'[n]}X", "-1,00")
                       for n in range(1, 6))))
    son = ali.ilerleme[-1]
    assert (son["asama"], son["model"], son["kalan"]) == ("MODEL_YOK", 1, 4)
    assert len(model.istemler) == 2         # kopukken sıradakiler denenmez


def test_kisisel_veri_modele_MASKELI_gider(ali, model):
    model.acik = True
    ali.yukle(ekstre((3, "ZORLU TR330006100519786457841326", "-30,00")))
    assert model.istemler and "TR3300061005" not in model.istemler[0]


def test_okunamayan_dosyanin_ilerlemesi_HATA_ile_biter(ali):
    ali.yukle("bos", "x.csv")
    assert ali.ilerleme[-1]["asama"] == "HATA"
    assert "tanınmadı" in ali.ilerleme[-1]["mesaj"]


@pytest.mark.parametrize(("aciklama", "kategori"), [
    ("KARDELEN PETROL", "ULASIM"), ("CARSI EKMEK FIRINI", "YEMEK"),
    ("METRO ISTANBUL", "ULASIM"), ("ÖZ KASAP", "MARKET"),
    ("DENIZ YAPI MARKET", "DIGER"), ("KART AIDATI", "FATURA"),
    ("ANADOLU LISESI OKULU", "EGITIM"), ("KREDI KARTI BORC ODEMESI", "TRANSFER"),
    ("YILMAZ TURIZM SAN TIC", None), ("YURT DISI ISLEM", None)])
def test_sektor_sozcukleri(ali, aciklama, kategori):
    ali.yukle(ekstre((3, aciklama, "-30,00")))
    assert kategoriler(ali)[aciklama][0] == kategori


@pytest.mark.parametrize(("aciklama", "kategori"), [
    # Kart ekstresi biçimi: ad, terminal no, kesik ilçe + il, ülke
    ("SOK SOK 10441 ANKARA CANKAANKARA TR", "MARKET"),
    ("Cankaya Subesi 1 ANKARA TR", "DIGER"), ("OPET 4412 KOCAELI TR", "ULASIM"),
    ("IYZICO/TRENDYOL ISTANBUL TR", "DIGER"), ("MAVI 12 IZMIR TR", "GIYIM"),
    ("TRENDYOL YEMEK ISTANBUL TR", "YEMEK"),
    ("GETIR YEMEK ISTANBUL TR", "YEMEK"), ("GETIR 1", "MARKET"),
    # Marka adı gündelik sözcük ya da soyadı olabilir
    ("KARACA ECZANESI 3 VAN TR", "SAGLIK"), ("MAVI KAFE VAN TR", "YEMEK"),
    ("CAGRI KUAFOR VAN TR", "DIGER"), ("AHMET MIGROS", "MARKET"),
    ("ZORLU SOK NO 5", None)])
def test_markalar_ve_kart_ekstresi_bicimi(ali, aciklama, kategori):
    ali.yukle(ekstre((3, aciklama, "-30,00")))
    assert kategoriler(ali)[aciklama][0] == kategori


def test_model_yer_adini_ve_tutari_GORMEZ(ali, model):
    model.acik = True
    ali.yukle(ekstre((3, "ZORLU ADRES 12 ANKARA CANKAANKARA TR", "-193,90")))
    istem = model.istemler[0]
    assert "İşyeri adı: ZORLU ADRES\n" in istem
    assert "193" not in istem and "ANKARA" not in istem


def test_model_KIRA_diyemez(ali, model):
    model.acik = True
    model.cevap = lambda _: '{"kategori": "KIRA", "guven": 0.9}'
    ali.yukle(ekstre((3, "ZORLU ADRES", "-30,00")))
    assert kategoriler(ali)["ZORLU ADRES"] == ("DIGER", "LLM")


def test_eski_surumun_yanlis_kararlari_YENILENIR_elle_olan_KALIR(
        ali, model, uygulama):
    from finans_ajani.kurulum.web import AYAR_SURUM

    model.acik = True
    model.cevap = lambda _: '{"kategori": "ULASIM", "guven": 0.9}'
    ali.yukle(ekstre((3, "ZORLU ADRES", "-30,00"), (4, "BASKA YER", "-5,00"),
                     (5, "MIGROS", "-9,00")))
    duzelt(ali, "BASKA YER", "EGITIM")
    duzelt(ali, "MIGROS", "YEMEK")
    with uygulama.kurulum.kimlik() as servis:
        kisi = servis.oturumdaki(ali.cerez.split("=", 1)[1])
    model.cevap = lambda _: '{"kategori": "GIYIM", "guven": 0.9}'
    ali.iste("POST", "/api/siniflandir")         # yeni sürüm yazılır
    uygulama.model_isleri.bitmesini_bekle()
    with uygulama.kurulum.alan(kisi) as alan:
        alan.plan.ayar_yaz(AYAR_SURUM, "1")
        alan.k.baglanti.commit()
    assert ali.iste("POST", "/api/siniflandir").json["durum"] == "BASLADI"
    uygulama.model_isleri.bitmesini_bekle()
    assert kategoriler(ali) == {
        "ZORLU ADRES": ("GIYIM", "LLM"), "BASKA YER": ("EGITIM", "ELLE"),
        "MIGROS": ("YEMEK", "ELLE")}
    # İkinci açılış yeniden sormaz
    n = len(model.istemler)
    assert ali.iste("POST", "/api/siniflandir").json == {"durum": "BITTI"}
    assert len(model.istemler) == n


@pytest.mark.parametrize(("aciklama", "kategori"), [
    # Faiz ve abonelik FATURA, taksidin kendisi TAKSIT'tir
    ("BSMV (Faiz)", "FATURA"), ("Taksit faizi", "FATURA"),
    ("Kredi faizi", "FATURA"), ("KKDF", "FATURA"),
    ("01/10 ABCD 35 03.Tak ANKARA 1.664,00 TL İşlemin 3/4 Taksidi", "TAKSIT"),
    ("12/11 TEKNOSA 2.Tak 3.000,00 TL İşlemin 2/6 Taksidi", "TAKSIT"),
    ("IHTIYAC KREDISI 5. TAKSIT", "TAKSIT"), ("UEDAS BURSA", "FATURA"),
    ("KASKI SU TAHSILAT", "FATURA"), ("AKSA DOGAL GAZ ORDU TR", "FATURA"),
    ("SUPERBOX ODEME", "FATURA"), ("TURK.NET ILETISIM", "FATURA"),
    # Sözcüğün ORTASINA bakılmaz: taksi/taksit, iski/viski, kurs/kursunlu
    ("TAKSI 34 TAB ISTANBUL TR", "ULASIM"),
    ("TAKSIM KEBAP ISTANBUL TR", "YEMEK"), ("VISKI EVI IZMIR TR", None),
    ("KURSUNLU KOYU MANAV BOLU TR", "MARKET"),
    ("BIMCELL TL YUKLEME", "FATURA"), ("MATBAA BASKI", "DIGER"),
    # TRANSFER gideri rapordan düşürür; servis ücreti transfer değildir
    ("TRANSFER SHUTTLE HAVAALANI", "ULASIM"), ("FAST ORNEK KISI", "TRANSFER"),
    ("KREDI KARTI ODEMESI", "TRANSFER")])
def test_odeme_turleri_ve_sozcuk_siniri(ali, aciklama, kategori):
    ali.yukle(ekstre((3, aciklama, "-30,00")))
    assert kategoriler(ali)[aciklama][0] == kategori


def test_duzeltme_ayni_isyerinin_HEPSINE_yayilir_geri_alinir(ali, model):
    model.acik = True
    ali.yukle(ekstre((3, "ZORLU ADRES 12", "-30,00"),
                     (4, "ZORLU ADRES 57", "-40,00"),
                     (5, "ZORLU ADRES 9", "-50,00"), (6, "BASKA YER", "-1,00")))
    duzelt(ali, "ZORLU ADRES 9", "KIRA")
    duzelt(ali, "ZORLU ADRES 12", "GIYIM")
    assert kategoriler(ali) == {
        "ZORLU ADRES 12": ("GIYIM", "ELLE"),
        "ZORLU ADRES 57": ("GIYIM", "HAFIZA"),
        "ZORLU ADRES 9": ("KIRA", "ELLE"),          # elle olan ezilmez
        "BASKA YER": ("YEMEK", "LLM")}
    assert ali.iste("POST", "/api/geri-al").kod == 200
    k = kategoriler(ali)
    assert k["ZORLU ADRES 12"][0] == k["ZORLU ADRES 57"][0] == "KIRA"
    assert k["ZORLU ADRES 9"] == ("KIRA", "ELLE")


def test_kantin_kisisel_kuralla_taninir_modele_SUNULMAZ(ali, model, tmp_path):
    model.acik = True
    (tmp_path / "kisisel.json").write_text(
        '{"surum": 1, "kurallar": [{"ad": "k", "kategori": "KANTIN", '
        '"guven": 0.95, "oncelik": 90, "belirtim": {"tur": '
        '"aciklama_eslesir", "deger": "^ornek isletme ankara"}}]}',
        encoding="utf-8")
    model.cevap = lambda _: '{"kategori": "KANTIN", "guven": 0.9}'
    ali.yukle(ekstre((3, "ORNEK ISLETME ANKARATR", "-30,00"),
                     (4, "YURT KANTINI", "-5,00"), (5, "ZORLU ADRES", "-9,00")))
    assert kategoriler(ali) == {
        "ORNEK ISLETME ANKARATR": ("KANTIN", "KURAL"),
        "YURT KANTINI": ("KANTIN", "KURAL"), "ZORLU ADRES": ("DIGER", "LLM")}
    duzelt(ali, "ZORLU ADRES", "KANTIN")
    ali.yukle(ekstre((9, "ZORLU ADRES 4", "-9,00")))
    assert kategoriler(ali)["ZORLU ADRES 4"] == ("KANTIN", "HAFIZA")
    model.cevap = lambda _: '{"kategori": "TAKSIT", "guven": 0.9}'
    ali.yukle(ekstre((10, "BILINMEZ", "-2,00")))
    assert kategoriler(ali)["BILINMEZ"] == ("DIGER", "LLM")
    dilimler = {d["kategori"] for d in ali.pano()["dilimler"]}
    assert "KANTIN" in dilimler
