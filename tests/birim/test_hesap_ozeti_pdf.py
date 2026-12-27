"""Profil E — genel hesap / banka kartı özeti PDF'i. Bütün belgeler sentetik."""
from __future__ import annotations

import pytest

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.altyapi.okuyucu.hesap_ozeti_pdf import HesapOzetiPdfOkuyucu
from finans_ajani.uygulama.portlar.ekstre_okuyucu import (
    BozukEkstreHatasi,
    EkstreOkuyucu,
)
from tests.kart_ozeti import kart_pdf, pdf_paketle

BORC, ALACAK = IslemYonu.BORC, IslemYonu.ALACAK
KART = [[(40, "ÖRNEK TLcard Hesap Özeti")]]
HESAP = [[(40, "ÖRNEK BANK Hesap Hareketleri")]]
UCLU = ("Tarih", "Açıklama", "Tutar")
BAKIYELI = ("Tarih", "Açıklama", "Tutar", "Bakiye")
AYRI = ("Tarih", "Açıklama", "Borç", "Alacak", "Bakiye")


@pytest.fixture
def oku(tmp_path):
    def _oku(islemler, baslik=UCLU, bas=HESAP, sutunlar=(40, 120, 330, 420, 510)):
        yol = tmp_path / "ozet.pdf"
        yol.write_bytes(islemler if isinstance(islemler, bytes) else kart_pdf(
            islemler, baslik=baslik, bas=bas, sutunlar=sutunlar))
        okuyucu = HesapOzetiPdfOkuyucu()
        assert okuyucu.tanir(yol)
        return [(s.aciklama, s.tutar.kurus, s.yon) for s in okuyucu.oku(yol)]
    return _oku


def test_portu_gerceklestirir():
    assert isinstance(HesapOzetiPdfOkuyucu(), EkstreOkuyucu)


ISARETLI = [("01.12.2026", "MARKET", "-100,00", "900,00"),
            ("02.12.2026", "MAAŞ", "5.000,00", "5.900,00"),
            ("03.12.2026", "KAHVE", "-50,00", "5.850,00")]
BEKLENEN = [("MARKET", 10_000, BORC), ("MAAŞ", 500_000, ALACAK),
            ("KAHVE", 5_000, BORC)]


@pytest.mark.parametrize("baslik", [BAKIYELI, None])
@pytest.mark.parametrize("sira", [1, -1])
def test_bakiyeli_ozet_iki_sirada_da_basliksiz_da_okunur(oku, baslik, sira):
    assert oku(ISARETLI[::sira], baslik) == BEKLENEN[::sira]


def test_isaretsiz_tutarin_yonu_bakiyeden_bulunur(oku):
    assert oku([("01.12.2026", "MARKET", "100,00", "", "900,00"),
                ("02.12.2026", "MAAŞ", "", "5.000,00", "5.900,00"),
                ("03.12.2026", "KAHVE", "50,00", "", "5.850,00")],
               AYRI) == BEKLENEN


def test_sifir_yazilan_bos_sutun_islem_sayilmaz(oku):
    assert oku([("01.12.2026", "MARKET", "100,00", "0,00"),
                ("02.12.2026", "MAAŞ", "0,00", "5.000,00")],
               AYRI[:4]) == BEKLENEN[:2]


def test_bakiye_tutmuyorsa_REDDEDILIR(oku):
    """Atlanmış satır sessizce geçilmez."""
    with pytest.raises(BozukEkstreHatasi, match="bakiye işlemlerle tutmuyor"):
        oku([ISARETLI[0], ISARETLI[2]], BAKIYELI)


def test_ayni_gun_ayni_tutarda_sirayi_isaret_belirler(oku):
    satirlar = [("01.12.2026", "A", "-10,00", "90,00"),
                ("01.12.2026", "B", "-10,00", "80,00")]
    satirlar = [(t, "MARKET " + a * 2, u, b) for t, a, u, b in satirlar]
    assert [y for *_, y in oku(satirlar, BAKIYELI)] == [BORC, BORC]
    assert [y for *_, y in oku(satirlar[::-1], BAKIYELI)] == [BORC, BORC]


@pytest.mark.parametrize(("harcama", "iade"), [
    ("{}", "-{}"), ("-{}", "{}"), ("-{}", "+{}"), ("{}", "+{}")])
def test_banka_karti_ozetinde_cogunluk_harcamadir(oku, harcama, iade):
    satirlar = [(f"0{n}.12.2026", "MARKET", harcama.format("10,00"))
                for n in range(1, 5)]
    satirlar.append(("05.12.2026", "İADE", iade.format("20,00")))
    assert [y for *_, y in oku(satirlar, bas=KART)] == [BORC] * 4 + [ALACAK]


def test_tumu_isaretsiz_kartta_harcama_hesapta_BELIRSIZ(oku):
    satirlar = [("01.12.2026", "MARKET", "10,00"),
                ("02.12.2026", "KAHVE", "20,00")]
    assert [y for *_, y in oku(satirlar, bas=KART)] == [BORC, BORC]
    with pytest.raises(BozukEkstreHatasi, match="gelir mi gider mi"):
        oku(satirlar)


@pytest.mark.parametrize("tarih", [
    "02.12.2026 14:33", "02/12/2026-14:33:10", "2 Ara 2026"])
def test_saatli_ve_kisa_ayli_tarih(oku, tarih):
    assert oku([(tarih, "MARKET", "-10,00")]) == [("MARKET", 1_000, BORC)]


def test_aciklama_tutardan_sonra_gelebilir(oku):
    assert oku([("02.12.2026", "-10,00 TL", "90,00 TL", "MARKET")],
               ("Tarih", "Tutar", "Bakiye", "Açıklama")) == [
        ("MARKET", 1_000, BORC)]


def test_iki_satira_bolunmus_aciklama_KAYBOLMAZ(oku):
    satirlar = [("", "ÖRNEK MARKET", ""), ("02.12.2026", "", "-10,00"),
                ("", "ŞUBESİ", ""), ("03.12.2026", "KAHVE", "-5,00")]
    assert oku(satirlar)[0] == ("ÖRNEK MARKET ŞUBESİ", 1_000, BORC)


def test_tablosuz_pdf_icerigi_SIZDIRMADAN_reddedilir(oku):
    ham = kart_pdf([], baslik=None, bas=[[(40, "GIZLI AD"), (300, "77,00")]])
    with pytest.raises(BozukEkstreHatasi, match="işlem tablosu") as hata:
        oku(ham)
    assert "1 satır, 0 tarihli, 1 tutarlı, tablo başlığı yok" in str(hata.value)
    assert "GIZLI" not in str(hata.value) and "77" not in str(hata.value)


@pytest.mark.parametrize(("ham", "neden"), [
    (kart_pdf([]).replace(b"trailer <<", b"trailer << /Encrypt 9 0 R"),
     "şifreli"),
    (pdf_paketle(b"0 0 100 100 re f"), "taranmış"),
    (b"bu bir PDF degil", "geçerli bir PDF değil"),
])
def test_acilamayan_pdfin_ASIL_nedeni_soylenir(oku, ham, neden):
    with pytest.raises(BozukEkstreHatasi, match=neden):
        oku(ham)
