"""Profil C — PDF ekstre adaptörü (İster 2: Adapter).

PDF'in CSV'den farkı sütun diye bir şeyin OLMAMASIDIR; yalnızca konum
vardır. Bu testlerin çoğu o konumsallığın doğru ve GÜVENLİ çözüldüğünü
sınar: şüpheye düşülen yerde tahmin edilmez, reddedilir.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from araclar.pdf_ekstre_uret import (
    SUTUN_ALACAK_SONU,
    _baslik_satiri,
    _pdf_yaz,
    _sutunla,
    _tutar,
)
from araclar.pdf_ekstre_uret import uret as pdf_uret
from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.altyapi.okuyucu.pdf_ekstre import PdfEkstreOkuyucu
from finans_ajani.altyapi.okuyucu.pdf_metin import PdfOkunamadi, metni_cikar
from finans_ajani.uygulama.portlar.ekstre_okuyucu import (
    BozukEkstreHatasi,
    EkstreOkuyucu,
)


@pytest.fixture(scope="module")
def pdf_yolu(tmp_path_factory) -> Path:
    return pdf_uret(tmp_path_factory.mktemp("pdf"))


@pytest.fixture
def okuyucu() -> PdfEkstreOkuyucu:
    return PdfEkstreOkuyucu()


def pdf_kur(tmp_path: Path, satirlar: list[str], ad: str = "x.pdf") -> Path:
    yol = tmp_path / ad
    yol.write_bytes(_pdf_yaz(satirlar))
    return yol


def govde(*veri_satirlari: str) -> list[str]:
    return [
        "AKDENIZ BANKASI A.S.",
        "HESAP EKSTRESI",
        _baslik_satiri(),
        "-" * SUTUN_ALACAK_SONU,
        *veri_satirlari,
    ]


class TestPortaUygunluk:
    def test_okuyucu_portu_gerceklestirir(self, okuyucu):
        assert isinstance(okuyucu, EkstreOkuyucu)

    def test_profil_adi_vardir(self, okuyucu):
        assert okuyucu.profil_adi == "akdeniz-pdf"


class TestTanima:
    def test_kendi_bicimini_tanir(self, okuyucu, pdf_yolu):
        assert okuyucu.tanir(pdf_yolu)

    def test_csv_dosyasini_tanimaz(self, okuyucu, tmp_path):
        yol = tmp_path / "a.csv"
        yol.write_text("Tarih;Aciklama;Tutar\n", encoding="utf-8")
        assert not okuyucu.tanir(yol)

    def test_baska_bankanin_pdfini_tanimaz(self, okuyucu, tmp_path):
        yol = pdf_kur(tmp_path, ["BASKA BANKA A.S.", "DEKONT", "bir seyler"])
        assert not okuyucu.tanir(yol)

    def test_pdf_olmayan_dosya_coktrmez(self, okuyucu, tmp_path):
        yol = tmp_path / "sahte.pdf"
        yol.write_bytes(b"bu bir PDF degil")
        assert not okuyucu.tanir(yol)

    def test_olmayan_dosya_coktrmez(self, okuyucu, tmp_path):
        assert not okuyucu.tanir(tmp_path / "yok.pdf")


class TestOkuma:
    def test_satirlar_okunur(self, okuyucu, pdf_yolu):
        satirlar = list(okuyucu.oku(pdf_yolu))
        assert len(satirlar) > 20
        assert all(s.tutar.kurus > 0 for s in satirlar)

    def test_yon_sutun_konumundan_belirlenir(self, okuyucu, tmp_path):
        """PDF'in asıl sorunu bu: tutar hangi sütunun altında?"""
        yol = pdf_kur(tmp_path, govde(
            _sutunla("05.03.2026", "MARKET ALISVERISI", borc=_tutar(12_345)),
            _sutunla("06.03.2026", "MAAS", alacak=_tutar(2_500_000)),
        ))
        satirlar = list(okuyucu.oku(yol))
        assert [s.yon for s in satirlar] == [IslemYonu.BORC, IslemYonu.ALACAK]
        assert satirlar[0].tutar.kurus == 12_345
        assert satirlar[1].tutar.kurus == 2_500_000

    def test_aciklama_tutardan_arindirilir(self, okuyucu, tmp_path):
        yol = pdf_kur(tmp_path, govde(
            _sutunla("05.03.2026", "MIGROS MMM", borc=_tutar(4_500)),
        ))
        satir = next(iter(okuyucu.oku(yol)))
        assert satir.aciklama == "MIGROS MMM"
        assert "45,00" not in satir.aciklama

    def test_dosya_ici_sira_artar(self, okuyucu, pdf_yolu):
        siralar = [s.dosya_ici_sira for s in okuyucu.oku(pdf_yolu)]
        assert siralar == list(range(1, len(siralar) + 1))

    def test_ayni_gun_ayni_tutar_iki_kayit_korunur(self, okuyucu, tmp_path):
        """İki gerçek kahve: tekilleştirme ADAPTÖRÜN işi değildir."""
        yol = pdf_kur(tmp_path, govde(
            _sutunla("16.03.2026", "KAHVE DUNYASI", borc=_tutar(4_500)),
            _sutunla("16.03.2026", "KAHVE DUNYASI", borc=_tutar(4_500)),
        ))
        assert len(list(okuyucu.oku(yol))) == 2

    def test_basliklar_islem_sanilmaz(self, okuyucu, pdf_yolu):
        """'===== SAYFA 2 =====' bir işlem değildir."""
        aciklamalar = [s.aciklama for s in okuyucu.oku(pdf_yolu)]
        assert not any("SAYFA" in a for a in aciklamalar)
        assert not any(a.startswith("-") for a in aciklamalar)

    def test_tutarsiz_satir_atlanir(self, okuyucu, tmp_path):
        """Tarihle başlayıp tutarı olmayan satır dipnottur, hata değil."""
        yol = pdf_kur(tmp_path, govde(
            "05.03.2026 DEVIR BAKIYESI ICIN ACIKLAMA",
            _sutunla("06.03.2026", "MIGROS", borc=_tutar(1_000)),
        ))
        assert len(list(okuyucu.oku(yol))) == 1


class TestGuvenliReddetme:
    """Şüphede tahmin etme: adaptörün en önemli davranışı."""

    def test_baslik_yoksa_reddedilir(self, okuyucu, tmp_path):
        """Sütun yeri bilinmeden yön belirlenemez; sabit sayı GÖMÜLMEZ."""
        yol = pdf_kur(tmp_path, [
            "AKDENIZ BANKASI A.S.",
            _sutunla("05.03.2026", "MIGROS", borc=_tutar(1_000)),
        ])
        with pytest.raises(BozukEkstreHatasi, match="sütun başlığı"):
            list(okuyucu.oku(yol))

    def test_hicbir_sutuna_hizalanmayan_tutar_reddedilir(
        self, okuyucu, tmp_path
    ):
        yol = pdf_kur(tmp_path, govde("05.03.2026 MIGROS 1.000,00"))
        with pytest.raises(BozukEkstreHatasi, match="hizalanmıyor"):
            list(okuyucu.oku(yol))

    def test_tek_satirda_iki_tutar_reddedilir(self, okuyucu, tmp_path):
        """Hangisi işlem tutarı? Tahmin etmek yerine reddedilir."""
        yol = pdf_kur(tmp_path, govde(
            _sutunla("05.03.2026", "MIGROS", borc=_tutar(1_000),
                     alacak=_tutar(2_000)),
        ))
        with pytest.raises(BozukEkstreHatasi, match="tutar var"):
            list(okuyucu.oku(yol))

    def test_gecersiz_tarih_reddedilir(self, okuyucu, tmp_path):
        yol = pdf_kur(tmp_path, govde(
            _sutunla("32.13.2026", "MIGROS", borc=_tutar(1_000)),
        ))
        with pytest.raises(BozukEkstreHatasi, match="çözülemedi"):
            list(okuyucu.oku(yol))


class TestMetinKatmani:
    def test_pdf_olmayan_reddedilir(self):
        with pytest.raises(PdfOkunamadi, match="geçerli bir PDF"):
            metni_cikar(b"merhaba")

    def test_sifreli_pdf_reddedilir(self):
        with pytest.raises(PdfOkunamadi, match="şifreli"):
            metni_cikar(b"%PDF-1.4\n/Encrypt 9 0 R\n")

    def test_metin_katmani_yoksa_anlasilir_hata(self, tmp_path):
        """Taranmış ekstre: 'bozuk' değil, 'bu biçim bende yok'."""
        yol = pdf_kur(tmp_path, [""])
        with pytest.raises(PdfOkunamadi, match="metin katmanı"):
            metni_cikar(yol.read_bytes())

    def test_sayfa_basliklari_istege_bagli(self, pdf_yolu):
        ham = pdf_yolu.read_bytes()
        assert "SAYFA" in metni_cikar(ham, sayfa_basliklari=True)
        assert "===== SAYFA" not in metni_cikar(ham)

    def test_turkce_karakterler_korunur(self, tmp_path):
        """WinAnsi ile yazılabilen Türkçe harfler bozulmamalı."""
        yol = pdf_kur(tmp_path, ["ÖDEME AÇIKLAMASI ÜÇ"])
        metin = metni_cikar(yol.read_bytes())
        assert "ÖDEME" in metin and "ÜÇ" in metin


class TestSeciciyleBirlikte:
    def test_secici_dogru_profili_bulur(self, konteyner, ornek_veri):
        """Üç biçim bir klasörde: seçici hangisinin hangisi olduğunu bilmeli."""
        beklenen = {
            "vakif_2026_03.csv": "vakif-csv",
            "is_2026_03.csv": "is-csv",
            "akdeniz_2026_03.pdf": "akdeniz-pdf",
        }
        for ad, profil in beklenen.items():
            okuyucu = konteyner.secici.sec(ornek_veri / ad)
            assert okuyucu.profil_adi == profil

    def test_pdf_ice_aktarma_idempotenttir(self, konteyner, ornek_veri):
        yol = ornek_veri / "akdeniz_2026_03.pdf"
        ilk = konteyner.ice_aktar.calistir(yol, hesap_id="ev")
        ikinci = konteyner.ice_aktar.calistir(yol, hesap_id="ev")
        assert ilk.eklenen > 0
        assert ikinci.eklenen == 0
