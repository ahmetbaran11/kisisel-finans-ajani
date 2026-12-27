"""Pano, işlemler, bütçe, hedef, ayar ve HTTP kuralları."""
from __future__ import annotations

import re
import threading
import urllib.request

import pytest

from finans_ajani.arayuz.web.sunucu import sunucu_kur
from finans_ajani.arayuz.web.uygulama import STATIK
from tests.web.conftest import BASLIK, MAASSIZ


class TestPanoVeRapor:
    def test_toplamlar_birbirini_tutar(self, ali):
        ali.yukle(MAASSIZ)
        p = ali.pano()
        assert sum(d["kurus"] for d in p["dilimler"]) == p["gider"] == 125_000
        assert sum(d["oran"] for d in p["dilimler"]) == pytest.approx(1)

    def test_donem_verilmezse_verisi_olan_son_ay(self, ali, ileri_saat):
        ali.yukle(MAASSIZ)
        ileri_saat.ilerlet(days=90)         # oturum da düşer: yeniden gir
        ali.iste("POST", "/api/giris", {"kullanici_adi": "deneme",
                                        "parola": "uzun-parola"})
        assert ali.iste("GET", "/api/pano").json["donem"] == "2026-03"

    def test_siniflandirilamayan_gider_KAYBOLMAZ(self, ali):
        ali.yukle(BASLIK + "03.03.2026;ZZQX WVUT;-70,00;1.000,00\n")
        assert ali.pano()["gider"] == 7_000

    def test_rapor_pdf_iner(self, ali):
        ali.yukle(MAASSIZ)
        c = ali.iste("GET", "/api/rapor.pdf", sorgu={"donem": "2026-03"})
        assert c.ham.startswith(b"%PDF-")
        assert "rapor-2026-03.pdf" in c.basliklar["Content-Disposition"]

    def test_egilim_alti_ay_verir_bos_aylari_belirtir(self, ali):
        ali.yukle(MAASSIZ)
        e = ali.iste("GET", "/api/egilim", sorgu={"donem": "2026-03"}).json
        assert [a["ay"] for a in e] == ["2025-10", "2025-11", "2025-12",
                                        "2026-01", "2026-02", "2026-03"]
        assert [a["islem_sayisi"] for a in e] == [0, 0, 0, 0, 0, 3]

    @pytest.mark.parametrize("donem", ["2026-13", "abc", "'; DROP TABLE"])
    def test_bozuk_donem_reddedilir(self, ali, donem):
        assert ali.iste("GET", "/api/pano", sorgu={"donem": donem}).kod == 400


class TestIslemler:
    def test_duzelt_ve_geri_al(self, ali):
        ali.yukle(MAASSIZ)

        def durum():
            j = ali.iste("GET", "/api/islemler").json
            ilk = next(i for i in j["islemler"] if "MIGROS" in i["aciklama"])
            return ilk, j["geri_alinabilir"]

        ilk, geri = durum()
        assert ilk["kategori"] == "MARKET" and not geri
        c = ali.iste("PUT", f"/api/islemler/{ilk['id']}/kategori",
                     {"kategori": "KIRA"})
        assert c.kod == 200
        ilk, geri = durum()
        assert ilk["kategori"] == "KIRA" and geri
        ali.iste("POST", "/api/geri-al")
        ilk, geri = durum()
        assert ilk["kategori"] == "MARKET" and not geri

    def test_bilinmeyen_kategori_reddedilir(self, ali):
        c = ali.iste("PUT", f"/api/islemler/{'a' * 64}/kategori",
                     {"kategori": "UYDURMA"})
        assert c.kod == 400


class TestPlan:
    def test_butce_limiti_panoda_gorunur(self, ali):
        ali.yukle(MAASSIZ)
        ali.iste("PUT", "/api/butce", {"TOPLAM": 200_000, "MARKET": 50_000})
        p = ali.pano()
        assert p["limit"] == 200_000
        [market] = p["butceler"]
        assert (market["harcanan"], market["limit"]) == (100_000, 50_000)

    def test_bilinmeyen_limit_reddedilir(self, ali):
        assert ali.iste("PUT", "/api/butce", {"UYDURMA": 1}).kod == 400

    def test_hedef_ekle_guncelle_sil(self, ali):
        assert ali.iste("POST", "/api/hedefler", {
            "ad": "Tatil", "tutar": 2_000_000, "biriken": 500_000,
            "son_tarih": "2026-07-01"}).kod == 200
        [h] = ali.iste("GET", "/api/hedefler").json
        assert h["oran"] == 0.25
        yol = f"/api/hedefler/{h['id']}"
        ali.iste("PUT", yol, {"biriken": 1_000_000})
        assert ali.iste("GET", "/api/hedefler").json[0]["oran"] == 0.5
        assert ali.iste("DELETE", yol).kod == 200
        assert ali.iste("DELETE", yol).kod == 404

    def test_ayarlar_kaydedilir(self, ali):
        iban = "TR330006100519786457841326"
        assert ali.iste("PUT", "/api/ayarlar", {
            "varsayilan_maas": 100,
            "ibanlar": f" {iban} \n"}).kod == 200
        assert ali.iste("GET", "/api/ayarlar").json == {
            "varsayilan_maas": 100, "ibanlar": [iban]}

    def test_gecersiz_iban_reddedilir(self, ali):
        assert ali.iste("PUT", "/api/ayarlar", {"ibanlar": "TR12"}).kod == 400


class TestHttp:
    def test_baska_siteden_gelen_istek_reddedilir(self, ali):
        c = ali.iste("PUT", "/api/butce", {"TOPLAM": 1},
                     HTTP_ORIGIN="https://kotu.example")
        assert c.kod == 403
        c = ali.iste("PUT", "/api/butce", {"TOPLAM": 1},
                     HTTP_ORIGIN="http://localhost")
        assert c.kod == 200

    def test_form_govdesi_kabul_edilmez(self, ali):
        c = ali.iste("PUT", "/api/butce", {"TOPLAM": 1},
                     CONTENT_TYPE="text/plain")
        assert c.kod == 415

    @pytest.mark.parametrize("yol", [
        "/../uygulama.py", "/statik/../sunucu.py", "/uygulama.py", "/yok"])
    def test_statik_klasorun_disi_sunulmaz(self, tarayici, yol):
        assert tarayici.iste("GET", yol).kod == 404

    def test_beklenmeyen_hata_ayrinti_sizdirmaz(self, ali, monkeypatch):
        def patla(*a):
            raise RuntimeError("gizli ayrıntı")
        monkeypatch.setattr(ali.uygulama, "_donem", patla)
        c = ali.iste("GET", "/api/pano")
        assert c.kod == 500 and "gizli" not in c.json["hata"]

    def test_gercek_sunucu_canli_yayin_verir(self, ali):
        sunucu = sunucu_kur(ali.uygulama, "127.0.0.1", 0)
        threading.Thread(target=sunucu.serve_forever, daemon=True).start()
        try:
            istek = urllib.request.Request(
                f"http://127.0.0.1:{sunucu.server_port}/api/olaylar",
                headers={"Cookie": ali.cerez})
            with urllib.request.urlopen(istek, timeout=10) as akis:
                assert akis.readline() == b"retry: 2000\n"
                ali.uygulama.yayin.yayinla(ali.kimlik, {"tur": "degisti"})
                akis.readline()
                assert akis.readline() == b'data: {"tur": "degisti"}\n'
        finally:
            sunucu.shutdown()
            sunucu.server_close()


class TestOnYuz:
    def test_sayfa_ve_varliklari_sunulur(self, tarayici):
        c = tarayici.iste("GET", "/")
        assert c.kod == 200 and "Content-Security-Policy" in c.basliklar
        for ad in re.findall(r'(?:src|href)="([^"]+)"', c.ham.decode()):
            assert tarayici.iste("GET", f"/{ad}").kod == 200, ad

    def test_disaridan_hicbir_sey_yuklenmez(self):
        """Harici bağımlılık yok iddiası ön yüz için de geçerli."""
        for dosya in STATIK.iterdir():
            adresler = set(re.findall(r"https?://[^\s\"')]+",
                                      dosya.read_text(encoding="utf-8")))
            assert adresler <= {"http://www.w3.org/2000/svg"}, dosya.name

    def test_ham_html_basilmaz(self):
        """Ekstre açıklaması dış veridir; HTML olarak yorumlanamaz."""
        for dosya in STATIK.glob("*.js"):
            metin = dosya.read_text(encoding="utf-8")
            assert not re.search(
                r"innerHTML|outerHTML|insertAdjacentHTML|document\.write",
                metin), dosya.name
