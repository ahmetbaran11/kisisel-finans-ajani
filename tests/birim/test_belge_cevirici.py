"""`araclar/belge_pdf.py` içindeki Markdown çeviricisinin testleri.

NEDEN VAR. Bu çevirici teslim edilen iki PDF'i üretiyor. Bir çevirme
hatası derleme hatası vermez; sessizce yanlış görünen bir belge üretir
ve bunu ancak PDF'i sayfa sayfa okuyan biri fark eder.

Buradaki testlerin çoğu gerçek bir kusurdan doğdu: ADR-0009'un numaralı
listesi PDF'te "1, 2, 1" diye numaralanıyordu, çünkü satır kaydırılmış
bir madde listeyi bölüyor ve sonraki madde yeni bir liste başlatıyordu.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from araclar.belge_pdf import PDFLER, baslik_oku, markdown_cevir, satir_ici

KOK = Path(__file__).resolve().parents[2]
HERHANGI = KOK / "docs" / "adr" / "README.md"


def cevir(metin: str) -> str:
    return markdown_cevir(metin, HERHANGI)


class TestListeler:
    def test_numarali_liste_tek_parca_kalir(self) -> None:
        """Satır kaydırması listeyi BÖLMEMELİ.

        Bölerse numaralandırma 1'e döner ve okuyucu üç maddelik listeyi
        "1, 2, 1" diye görür. PDF'te tam olarak bu olmuştu.
        """
        html = cevir(
            "1. **Aynı içerik, farklı ad.** Tarayıcı indirir.\n"
            "2. **Örtüşen dönemler.** Şubat-Mart ekstresi, daha önce\n"
            "alınmış Mart ekstresiyle 47 satır örtüşür.\n"
            "3. **Aynı banka, farklı dosya biçimi.** Aynı işlemler hem\n"
            "CSV hem PDF olarak gelir.\n"
        )
        assert html.count("<ol>") == 1, "liste bölünmüş"
        assert html.count("<li>") == 3
        assert "47 satır örtüşür" in html
        # Kaydırılan satır KENDİ paragrafına düşmemeli.
        assert "<p>alınmış Mart" not in html

    def test_kaydirilan_satir_maddeye_katilir(self) -> None:
        html = cevir("- birinci satır\nikinci satır\n")
        assert html.count("<li>") == 1
        assert "birinci satır ikinci satır" in html

    def test_bos_satirli_gevsek_liste_bolunmez(self) -> None:
        html = cevir("- bir\n\n- iki\n\n- üç\n")
        assert html.count("<ul>") == 1
        assert html.count("<li>") == 3

    def test_listeden_sonraki_baslik_listeyi_bitirir(self) -> None:
        html = cevir("- bir\n- iki\n\n## Sonraki bölüm\n")
        assert html.count("<ul>") == 1
        assert "<h2>Sonraki bölüm</h2>" in html
        assert "<li>Sonraki bölüm" not in html

    def test_listeden_sonraki_tablo_maddeye_yapismaz(self) -> None:
        html = cevir("- bir\n| A | B |\n|---|---|\n| 1 | 2 |\n")
        assert "<table" in html
        assert "<li>| A | B |</li>" not in html


class TestTablolar:
    def test_basliklar_ve_hucreler(self) -> None:
        html = cevir("| Seçenek | Değerlendirme |\n|---|---|\n| A | iyi |\n")
        assert "<th>Seçenek</th>" in html
        assert "<td>iyi</td>" in html

    def test_ayrac_satiri_govdeye_girmez(self) -> None:
        html = cevir("| A |\n|---|\n| 1 |\n")
        assert "---" not in html
        assert html.count("<tr>") == 2        # başlık + bir satır


class TestSatirIci:
    def test_kod_icindeki_yildiz_kalin_olmaz(self) -> None:
        assert "<b>" not in satir_ici("`a ** b`")

    def test_kalin_ve_kod_birlikte(self) -> None:
        html = satir_ici("**kesin** ve `kod`")
        assert "<b>kesin</b>" in html
        assert "<code>kod</code>" in html

    def test_baglanti_metni_kalir_adres_atilir(self) -> None:
        html = satir_ici("bkz [ADR-0009](docs/adr/0009-idempotentlik.md)")
        assert "ADR-0009" in html
        assert "0009-idempotentlik.md" not in html

    def test_html_kacirilir(self) -> None:
        assert "&lt;script&gt;" in satir_ici("<script>")


class TestBloklar:
    def test_mermaid_kaynagi_basilmaz(self) -> None:
        html = cevir("```mermaid\nflowchart TD\n  A --> B\n```\n")
        assert "flowchart" not in html

    def test_diger_citler_basilir(self) -> None:
        html = cevir("```python\nx = 1\n```\n")
        assert "<pre><code>x = 1</code></pre>" in html

    def test_details_blogu_atlanir(self) -> None:
        html = cevir("<details><summary>Kaynak</summary>\ngizli\n</details>\n")
        assert "gizli" not in html

    def test_alinti(self) -> None:
        assert "<blockquote>" in cevir("> bir alıntı\n")


class TestBaslikOkuma:
    def test_ilk_h1_alinir(self) -> None:
        assert baslik_oku("# Başlık\n\n## Alt\n") == "Başlık"

    def test_h1_yoksa_cokmez(self) -> None:
        assert baslik_oku("## yalnız alt başlık\n") == "(başlıksız)"


class TestGercekBelgeler:
    """Çevirici gerçek belgelerin hepsini sessizce yutuyor mu?"""

    @pytest.mark.parametrize(
        "yol",
        [b for t in PDFLER for b in t.belgeler],
    )
    def test_her_belge_cevrilebiliyor(self, yol: str) -> None:
        belge = KOK / yol
        html = markdown_cevir(belge.read_text(encoding="utf-8"), belge)
        assert html.strip(), f"{yol} boş çevrildi"

    @pytest.mark.parametrize(
        "yol",
        [b for t in PDFLER for b in t.belgeler if b.startswith("docs/adr/")],
    )
    def test_adr_bolumleri_basliga_donusuyor(self, yol: str) -> None:
        """ADR'lerin Bağlam/Karar/Sonuçlar başlıkları kaybolmamalı."""
        belge = KOK / yol
        metin = belge.read_text(encoding="utf-8")
        html = markdown_cevir(metin, belge)
        for satir in metin.splitlines():
            if satir.startswith("## "):
                assert f"<h2>{satir[3:].strip()}</h2>" in html or \
                       satir[3:].strip() in html, satir
