"""Profil D — kredi kartı özeti PDF'i. Bütün özetler sentetiktir."""
from __future__ import annotations

from datetime import date

import pytest

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.altyapi.okuyucu.kredi_karti_pdf import KrediKartiPdfOkuyucu
from finans_ajani.altyapi.okuyucu.pdf_yerlesim import satirlari_cikar
from finans_ajani.uygulama.portlar.ekstre_okuyucu import (
    BozukEkstreHatasi,
    EkstreOkuyucu,
)
from tests.kart_ozeti import BASLIK, ORNEK, kart_pdf, pdf_paketle

BORC, ALACAK = IslemYonu.BORC, IslemYonu.ALACAK


@pytest.fixture
def oku(tmp_path):
    def _oku(ham: bytes, ad="ozet.pdf"):
        yol = tmp_path / ad
        yol.write_bytes(ham)
        okuyucu = KrediKartiPdfOkuyucu()
        assert okuyucu.tanir(yol)
        return list(okuyucu.oku(yol))
    return _oku


def ozet(satirlar):
    return [(s.tarih, s.aciklama, s.tutar.kurus, s.yon) for s in satirlar]


def test_portu_gerceklestirir():
    assert isinstance(KrediKartiPdfOkuyucu(), EkstreOkuyucu)


def test_ozet_okunur_puan_sutunu_tutar_SANILMAZ(oku):
    assert ozet(oku(kart_pdf(ORNEK))) == [
        (date(2026, 12, 2), "MİGROS ATAŞEHİR", 125_000, BORC),
        (date(2026, 12, 5), "NETFLIX.COM", 22_999, BORC),
        (date(2026, 12, 7), "TEKNOSA 3/6", 200_000, BORC),
        (date(2026, 12, 10), "ÖDEME - TEŞEKKÜR EDERİZ", 500_000, ALACAK),
    ]


@pytest.mark.parametrize("ad", [
    "Kredi_Karti_Hesap_Ozeti_AD_SOYAD_20261216_113225710.pdf", "a.pdf",
    "ÖZET (1).PDF"])
def test_dosya_adi_sonucu_ETKILEMEZ(oku, ad):
    assert len(oku(kart_pdf(ORNEK), ad)) == 4


@pytest.mark.parametrize("tarih", [
    "02.12.2026", "02/12/2026", "02-12-2026", "02.12.26", "2 Aralık 2026",
    "02.12.2026 03.12.2026"])
def test_tarih_bicimleri(oku, tarih):
    [satir] = oku(kart_pdf([(tarih, "MARKET", "", "10,00")]))
    assert (satir.tarih, satir.aciklama) == (date(2026, 12, 2), "MARKET")


@pytest.mark.parametrize("odeme", [
    "-500,00", "500,00-", "500,00 -", "500,00+", "+500,00 TL"])
def test_isaretli_tutar_odemedir(oku, odeme):
    satirlar = oku(kart_pdf([("02.12.2026", "MARKET", "", "10,00 TL"),
                             ("03.12.2026", "ÖDEME", "", odeme)]))
    assert [s.yon for s in satirlar] == [BORC, ALACAK]


def test_iki_isaret_birden_varsa_REDDEDILIR(oku):
    with pytest.raises(BozukEkstreHatasi, match="artı hem eksi"):
        oku(kart_pdf([("02.12.2026", "MARKET", "", "10,00-"),
                      ("03.12.2026", "ODEME", "", "50,00+")]))


def test_basliksiz_ama_tek_tutarli_ozet_okunur(oku):
    assert len(oku(kart_pdf(
        [("02.12.2026", "MARKET", "", "10,00")] * 3, baslik=None))) == 3


def test_basliksiz_iki_tutar_TAHMIN_EDILMEZ(oku):
    with pytest.raises(BozukEkstreHatasi, match="belirlenemedi"):
        oku(kart_pdf([("02.12.2026", "MARKET", "1,00", "10,00")],
                     baslik=None))


def _kayik_ozet(islemler):
    """Başlıkların yeri ile değerlerin yeri birbirini tutmaz."""
    basliklar = list(zip((40, 120, 480, 330), BASLIK))
    return kart_pdf(islemler, baslik=None, sutunlar=(40, 120, 330, 480),
                    bas=[[(40, "Kredi Kartı Hesap Özeti")],
                         [(40, "Son Ödeme Tarihi")], basliklar])


def test_tek_tutar_kaymis_basliga_ragmen_okunur(oku):
    """Kullanıcının bildirdiği hata: 'bir işlemde 1 tutar var'."""
    satirlar = oku(_kayik_ozet([
        ("02.12.2026", "MARKET", "", "1.250,00"),
        ("03.12.2026", "KAHVE", "", "45,00")]))
    assert [s.tutar.kurus for s in satirlar] == [125_000, 4_500]


def test_bazi_satirlarda_puan_varken_her_satirda_olan_sutun_secilir(oku):
    satirlar = oku(_kayik_ozet([
        ("02.12.2026", "MARKET", "12,50", "1.250,00"),
        ("03.12.2026", "KAHVE", "", "45,00")]))
    assert [s.tutar.kurus for s in satirlar] == [125_000, 4_500]


def test_iki_sutun_da_doluysa_baslik_karar_verir(oku):
    [satir] = oku(kart_pdf([("02.12.2026", "MARKET", "1,00", "10,00")]))
    assert satir.tutar.kurus == 1_000


def test_hicbir_sutun_tam_dolu_degilse_REDDEDILIR_ve_icerik_SIZMAZ(oku):
    with pytest.raises(BozukEkstreHatasi, match="belirlenemedi") as hata:
        oku(kart_pdf([("02.12.2026", "GIZLI", "77,00", ""),
                      ("03.12.2026", "MARKET", "", "88,00")]))
    assert "2 tutar sütunu, dolu satırlar 1, 1" in str(hata.value)
    for icerik in ("GIZLI", "77,00", "88,00", "02.12"):
        assert icerik not in str(hata.value)


def test_uzaga_basilmis_isaret_KAYBOLMAZ(oku):
    satirlar = oku(kart_pdf(
        [("02.12.2026", "MARKET", "", "10,00", ""),
         ("03.12.2026", "ÖDEME", "", "500,00", "-")],
        baslik=(*BASLIK, ""), sutunlar=(40, 120, 330, 440, 540)))
    assert [s.yon for s in satirlar] == [BORC, ALACAK]


def test_devreden_borc_harcama_sayilmaz(oku):
    satirlar = oku(kart_pdf([
        ("01.12.2026", "ÖNCEKİ DÖNEM BORCU", "", "9.000,00"),
        ("02.12.2026", "MARKET", "", "10,00")]))
    assert [s.aciklama for s in satirlar] == ["MARKET"]


def test_ayni_gun_ayni_tutar_iki_kayit_korunur(oku):
    assert len(oku(kart_pdf([("02.12.2026", "KAHVE", "", "45,00")] * 2))) == 2


def test_kart_ozeti_olmayan_pdf_taninmaz(tmp_path):
    yol = tmp_path / "x.pdf"
    yol.write_bytes(kart_pdf([], baslik=None, bas=[[(40, "ELEKTRIK")]]))
    assert not KrediKartiPdfOkuyucu().tanir(yol)


def test_islemsiz_ozetin_nedeni_soylenir(oku):
    with pytest.raises(BozukEkstreHatasi, match="işlem satırı bulunamadı"):
        oku(kart_pdf([]))


def test_harf_harf_yazilmis_metin_birlestirilir():
    """Bazı üreteçler kelimeyi TJ dizisiyle, boşluğu kaydırmayla yazar."""
    ham = pdf_paketle(b"q 2 0 0 2 0 0 cm BT /F1 9 Tf 20 300 Td "
                      b"[(MI)20(GROS)-400(ATA)] TJ 150 0 Td (1,00) Tj ET Q")
    assert [[h.metin for h in s] for s in satirlari_cikar(ham)] == [
        ["MIGROS ATA", "1,00"]]


