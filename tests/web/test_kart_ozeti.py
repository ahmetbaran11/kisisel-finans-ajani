"""Kredi kartı özetinin web'den yüklenmesi ve okunamayan dosyanın yeniden
denenmesi — kullanıcının bildirdiği hatanın gerileme testleri."""
from __future__ import annotations

from finans_ajani.altyapi.okuyucu.hesap_ozeti_pdf import HesapOzetiPdfOkuyucu
from finans_ajani.altyapi.okuyucu.kredi_karti_pdf import KrediKartiPdfOkuyucu
from tests.kart_ozeti import ORNEK, kart_pdf

AD = "Kredi_Karti_Hesap_Ozeti_AD_SOYAD_20261216_113225710.pdf"


def test_kart_ozeti_yuklenir_odeme_gelir_SAYILMAZ(ali):
    olay = ali.yukle(kart_pdf(ORNEK), AD)
    assert (olay["durum"], olay["eklenen"]) == ("TAMAMLANDI", 4)
    pano = ali.pano("2026-12")
    assert pano["gider"] == 125_000 + 22_999 + 200_000
    assert pano["gelir"] == 0
    [eksik] = olay["eksik_maaslar"]
    assert eksik["adaylar"] == []       # kart ödemesi maaş adayı değildir


def test_sonraki_ayin_taksiti_mukerrer_SANILMAZ(ali):
    ali.yukle(kart_pdf([("07.12.2026", "TEKNOSA (3/6)", "", "2.000,00")]))
    olay = ali.yukle(
        kart_pdf([("07.12.2026", "TEKNOSA (4/6)", "", "2.000,00")]))
    assert olay["eklenen"] == 1


def test_okunamayan_dosya_yeniden_yuklenince_ASIL_neden_gorunur(ali):
    bozuk = kart_pdf([])
    ilk, ikinci = ali.yukle(bozuk, AD), ali.yukle(bozuk, AD)
    assert ilk["mesaj"] == ikinci["mesaj"]
    assert "işlem satırı bulunamadı" in ikinci["mesaj"]
    assert "zorla" not in ikinci["mesaj"]


def test_okuyucu_duzelince_ayni_dosya_yeniden_yuklenebilir(ali, monkeypatch):
    with monkeypatch.context() as m:
        m.setattr(KrediKartiPdfOkuyucu, "tanir", lambda *_: False)
        m.setattr(HesapOzetiPdfOkuyucu, "tanir", lambda *_: False)
        assert "tanınmadı" in ali.yukle(kart_pdf(ORNEK), AD)["mesaj"]
    assert ali.yukle(kart_pdf(ORNEK), AD)["eklenen"] == 4
    [belge] = ali.iste("GET", "/api/belgeler").json
    assert belge["durum"] == "TAMAMLANDI"


def test_banka_karti_ozeti_yuklenir(ali):
    """"TLcard Hesap Ozeti" tanınmıyordu: ne kredi kartı ne bilinen banka."""
    ozet = kart_pdf(
        [("02.12.2026", "MARKET", "-100,00"), ("03.12.2026", "KAHVE", "-50,00")],
        baslik=("Tarih", "Açıklama", "Tutar"),
        bas=[[(40, "ÖRNEK TLcard Hesap Özeti")]])
    olay = ali.yukle(ozet, "TLcard Hesap Ozeti.pdf")
    assert (olay["durum"], olay["eklenen"]) == ("TAMAMLANDI", 2)
    assert ali.pano("2026-12")["gider"] == 15_000
