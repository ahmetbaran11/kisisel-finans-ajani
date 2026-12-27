"""Belge yükleme ve maaşın sorulması — web arayüzünün ana senaryosu."""
from __future__ import annotations

import pytest

from tests.web.conftest import BASLIK, MAASLI, MAASSIZ

MART = "2026-03"


class TestYukleme:
    def test_yukleme_siniflandirir_ve_olay_yayinlar(self, ali):
        olay = ali.yukle(MAASSIZ)
        assert (olay["durum"], olay["eklenen"], olay["ay"]) == (
            "TAMAMLANDI", 3, MART)
        assert {d["kategori"]: d["kurus"] for d in ali.pano()["dilimler"]} == {
            "MARKET": 100_000, "EGLENCE": 25_000}
        [belge] = ali.iste("GET", "/api/belgeler").json
        assert (belge["ad"], belge["durum"]) == ("mart.csv", "TAMAMLANDI")

    def test_ikinci_yukleme_hicbir_sey_eklemez(self, ali):
        ali.yukle(MAASSIZ)
        once = ali.pano()
        assert ali.yukle(MAASSIZ, "kopya.csv")["durum"] == "ATLANDI"
        assert ali.pano() == once
        assert len(ali.iste("GET", "/api/belgeler").json) == 1

    def test_taninmayan_dosya_hata_olarak_gorunur(self, ali):
        assert ali.yukle("bu bir ekstre değil", "a.csv")["durum"] != "TAMAMLANDI"
        [belge] = ali.iste("GET", "/api/belgeler").json
        assert belge["durum"] == "HATA" and belge["not"]
        c = ali.iste("POST", f"/api/belgeler/{belge['id']}/yeniden")
        assert c.kod == 202

    @pytest.mark.parametrize(("ad", "kod"), [
        ("a.exe", 415), ("a.jpg", 415), (".csv", 415), ("", 415)])
    def test_yalniz_csv_ve_pdf(self, ali, ad, kod):
        c = ali.iste("POST", "/api/belgeler", ham=b"x", sorgu={"ad": ad})
        assert c.kod == kod

    @pytest.mark.parametrize("ad", [
        "../../kacak.csv", "..\\..\\kacak.csv", "C:\\kacak.csv",
        "/etc/kacak.csv"])
    def test_dosya_adi_klasorden_CIKAMAZ(self, ali, tmp_path, ad):
        ali.yukle(MAASSIZ, ad)
        [yol] = tmp_path.rglob("kacak.csv")
        assert yol.is_relative_to(
            tmp_path / "kullanicilar" / ali.kimlik / "belgeler")

    def test_yuzde_isaretli_ad_bozulmaz(self, ali):
        ali.yukle(MAASSIZ, "indirim %41 şubat.csv")
        [belge] = ali.iste("GET", "/api/belgeler").json
        assert belge["ad"] == "indirim _41 şubat.csv"   # 'A' olmamalı

    def test_buyuk_ve_bos_dosya_reddedilir(self, ali):
        c = ali.iste("POST", "/api/belgeler", ham=b"x", sorgu={"ad": "a.csv"},
                     CONTENT_LENGTH=str(11 * 1024 * 1024))
        assert c.kod == 413
        c = ali.iste("POST", "/api/belgeler", ham=b"", sorgu={"ad": "a.csv"})
        assert c.kod == 400


class TestMaas:
    def test_ekstrede_varsa_SORULMAZ(self, ali):
        assert ali.yukle(MAASLI)["eksik_maaslar"] == []
        assert ali.pano()["maas"]["kaynak"] == "EKSTRE"

    def test_ekstrede_yoksa_sorulur_ve_adaylar_gosterilir(self, ali):
        [eksik] = ali.yukle(MAASSIZ)["eksik_maaslar"]
        assert eksik["ay"] == MART and eksik["sorulmali"]
        assert [a["aciklama"] for a in eksik["adaylar"]] == [
            "ACME TEKNOLOJI AS ODEME"]

    def test_elle_girilen_gelire_eklenir(self, ali):
        ali.yukle(MAASSIZ)
        once = ali.pano()["gelir"]
        c = ali.iste("PUT", "/api/maas", {"ay": MART, "kurus": 3_000_050})
        assert c.kod == 200
        pano = ali.pano()
        assert pano["gelir"] == once + 3_000_050
        assert pano["maas"]["kaynak"] == "ELLE"
        assert pano["net"] == pano["gelir"] - pano["gider"]

    def test_isaretlenen_gelir_IKI_KEZ_sayilmaz(self, ali):
        [eksik] = ali.yukle(MAASSIZ)["eksik_maaslar"]
        once = ali.pano()["gelir"]
        ali.iste("PUT", "/api/maas",
                 {"ay": MART, "islem": eksik["adaylar"][0]["id"]})
        pano = ali.pano()
        assert pano["maas"]["kaynak"] == "ISARETLI"
        assert pano["gelir"] == once

    def test_ekstre_sonradan_gelirse_elle_girilen_dusurulur(self, ali):
        """Çift sayım: önce elle girildi, sonra maaşlı ekstre yüklendi."""
        ali.yukle(MAASSIZ)
        ali.iste("PUT", "/api/maas", {"ay": MART, "kurus": 2_400_000})
        ali.yukle(MAASLI, "tam.csv")
        pano = ali.pano()
        assert pano["maas"]["kaynak"] == "EKSTRE"
        assert pano["gelir"] == 2_875_000 + 2_400_000

    def test_maasim_yok_gecerli_cevaptir(self, ali):
        ali.yukle(MAASSIZ)
        ali.iste("PUT", "/api/maas", {"ay": MART, "kurus": 0})
        assert not ali.pano()["maas"]["sorulmali"]

    def test_her_ay_secilirse_sonraki_ekstrede_sorulmaz(self, ali):
        ali.yukle(MAASSIZ)
        ali.iste("PUT", "/api/maas",
                 {"ay": MART, "kurus": 3_000_000, "her_ay": True})
        nisan = BASLIK + "03.04.2026;MIGROS ATASEHIR;-500,00;1.000,00\n"
        assert ali.yukle(nisan, "nisan.csv")["eksik_maaslar"] == []
        pano = ali.pano("2026-04")
        assert pano["maas"]["kaynak"] == "VARSAYILAN"
        assert pano["gelir"] == 3_000_000

    @pytest.mark.parametrize("kurus", [-1, 1.5, "100", None, True, 10 ** 13])
    def test_gecersiz_tutar_reddedilir(self, ali, kurus):
        c = ali.iste("PUT", "/api/maas", {"ay": MART, "kurus": kurus})
        assert c.kod == 400

    def test_gider_maas_diye_isaretlenemez(self, ali):
        ali.yukle(MAASSIZ)
        gider = next(i for i in ali.iste("GET", "/api/islemler").json[
            "islemler"] if i["kurus"] < 0)
        c = ali.iste("PUT", "/api/maas", {"ay": MART, "islem": gider["id"]})
        assert c.kod == 400
