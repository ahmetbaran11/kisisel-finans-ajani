"""PDF yazıcının sınamaları.

Burada SINANAMAYAN bir şey var ve bunu baştan söylemek gerekir: bir
glifin ekranda gerçekten ÇİZİLİP çizilmediği. Test PDF'in doğru
kurulduğunu doğrular; çizmeyi görüntüleyici yapar ve her
görüntüleyicinin yedek yazı tipi aynı glifleri taşımaz. Bu yüzden
aşağıdaki testler "ğ harfi doğru BAYTA ve doğru GLİF ADINA eşlendi mi"
sorusunu sorar — kodun sorumluluğu burada biter.
"""

from __future__ import annotations

import pytest

from finans_ajani.altyapi.yazici.pdf_yazici import (
    pdfe_yaz,
    satir_basina_sayfa,
)


class TestYapi:
    def test_pdf_imzasiyla_baslar(self):
        ham = pdfe_yaz(["merhaba"])
        assert ham.startswith(b"%PDF-")
        assert ham.rstrip().endswith(b"%%EOF")

    def test_bos_liste_de_gecerli_pdf_uretir(self):
        """Boş dönem raporu da dosya olmalı; çökmemeli."""
        ham = pdfe_yaz([])
        assert ham.startswith(b"%PDF-")
        assert b"/Count 1" in ham

    def test_capraz_basvuru_konumlari_dogru(self):
        """xref'teki her konum gerçekten bir 'N 0 obj' başlatmalı.

        Konumlar bir bayt kayarsa görüntüleyici dosyayı açamaz; bu
        sessiz bir bozulmadır, boyutundan anlaşılmaz.
        """
        ham = pdfe_yaz(["bir", "iki"])
        xref_bas = ham.index(b"\nxref\n") + 6
        govde = ham[xref_bas:].split(b"trailer")[0].splitlines()
        # İlk satır nesne sayısı, ikincisi serbest girdi.
        for satir in govde[2:]:
            if not satir.strip():
                continue
            konum = int(satir.split()[0])
            assert ham[konum:konum + 2].rstrip().isdigit() or \
                ham[konum:konum + 10].split(b" ")[0].isdigit()
            assert b" 0 obj" in ham[konum:konum + 20]


class TestTurkceHarfler:
    """ğ ı ş İ Ğ Ş — WinAnsi'de olmayan, Türkçe raporda şart olan harfler."""

    @pytest.mark.parametrize(
        "harf,bayt,glif",
        [
            ("ğ", 0xF0, b"/gbreve"),
            ("Ğ", 0xD0, b"/Gbreve"),
            ("ı", 0xFD, b"/dotlessi"),
            ("İ", 0xDD, b"/Idotaccent"),
            ("ş", 0xFE, b"/scedilla"),
            ("Ş", 0xDE, b"/Scedilla"),
        ],
    )
    def test_harf_dogru_bayta_ve_glif_adina_eslenir(self, harf, bayt, glif):
        ham = pdfe_yaz([harf])
        assert bytes([bayt]) in ham, f"{harf} cp1254 baytı yazılmamış"
        assert glif in ham, f"{harf} için {glif} /Differences'ta yok"

    def test_eglence_kelimesi_bozulmadan_yazilir(self):
        """Gerçek bir bütçe kalemi adı: 'Eğlence'.

        Bu kelime WinAnsi ile yazılsaydı 'E?lence' olurdu.
        """
        ham = pdfe_yaz(["Eğlence (abonelikler hariç)"])
        # Parantezler kaçırıldığı için beklenen dizge de kaçırılmış hâlde.
        beklenen = "Eğlence \\(abonelikler hariç\\)".encode("cp1254")
        assert beklenen in ham

    def test_soru_isaretine_dusen_harf_yok(self):
        """Rapor metninde geçen TÜM Türkçe harfler cp1254'te olmalı."""
        alfabe = "abcçdefgğhıijklmnoöprsştuüvyz" \
                 "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ"
        for harf in alfabe:
            assert harf.encode("cp1254", "replace") != b"?", harf

    def test_kodlama_sozlugu_winansi_uzerine_kuruludur(self):
        ham = pdfe_yaz(["ğ"])
        assert b"/BaseEncoding /WinAnsiEncoding" in ham
        assert b"/Differences [" in ham


class TestKacirma:
    """Parantez ve ters bölü PDF dizgesini erken kapatır."""

    def test_parantez_kacirilir(self):
        ham = pdfe_yaz(["bir (iki) uc"])
        assert b"bir \\(iki\\) uc" in ham

    def test_ters_bolu_kacirilir(self):
        ham = pdfe_yaz(["yol\\dosya"])
        assert b"yol\\\\dosya" in ham

    def test_kacirilmamis_parantez_kalmaz(self):
        """Bütçe çubuğu köşeli parantez kullanır; o kaçırılmamalı."""
        ham = pdfe_yaz(["[####....]"])
        assert b"[####....]" in ham


class TestSayfalama:
    def test_uzun_rapor_birden_cok_sayfaya_boluner(self):
        satirlar = [f"satir {i}" for i in range(satir_basina_sayfa() * 2 + 5)]
        ham = pdfe_yaz(satirlar)
        assert b"/Count 3" in ham

    def test_kisa_rapor_tek_sayfa(self):
        ham = pdfe_yaz(["a", "b", "c"])
        assert b"/Count 1" in ham

    def test_sayfa_numarasi_altlikta_yazar(self):
        ham = pdfe_yaz([f"s{i}" for i in range(satir_basina_sayfa() + 1)])
        assert b"sayfa 1/2" in ham
        assert b"sayfa 2/2" in ham

    def test_baslik_altliga_girer(self):
        ham = pdfe_yaz(["x"], baslik="Dönem raporu 2026-03")
        assert "Dönem raporu 2026-03".encode("cp1254") in ham


class TestEsaralikliYaziTipi:
    def test_courier_kullanilir(self):
        """Rapor sütunları boşlukla hizalanır; orantılı yazı tipi bozar."""
        ham = pdfe_yaz(["a"])
        assert b"/BaseFont /Courier" in ham
