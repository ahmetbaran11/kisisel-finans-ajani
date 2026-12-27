"""Kayıt, giriş, oturum ve kullanıcı izolasyonu — ADR-0021'in kanıtı."""
from __future__ import annotations

import sqlite3

import pytest

from finans_ajani.altyapi.kimlik.scrypt_ozetleyici import ScryptOzetleyici
from tests.web.conftest import MAASSIZ, Tarayici


def giris(t, ad="deneme", parola="uzun-parola", **ek):
    return t.iste("POST", "/api/giris",
                  {"kullanici_adi": ad, "parola": parola, **ek})


class TestKayitVeGiris:
    def test_kayit_oturum_acar(self, ali):
        ben = ali.iste("GET", "/api/ben").json["kullanici"]
        assert ben["kullanici_adi"] == "deneme"

    def test_kayitli_kullanici_baska_tarayicidan_girer(self, ali, uygulama):
        c = giris(Tarayici(uygulama), "DENEME")   # büyük/küçük harf önemsiz
        assert c.kod == 200

    def test_ayni_ad_ikinci_kez_alinamaz(self, ali, uygulama):
        c = Tarayici(uygulama).iste("POST", "/api/kayit", {
            "kullanici_adi": "Deneme", "ad_soyad": "Başka Kişi",
            "eposta": "", "parola": "uzun-parola"})
        assert c.kod == 409

    @pytest.mark.parametrize("bozuk", [
        {"kullanici_adi": "ab"}, {"kullanici_adi": "../ust"},
        {"ad_soyad": " "}, {"eposta": "posta-degil"}, {"parola": "kisa"},
        {"parola": 12345678},
    ])
    def test_gecersiz_bilgi_reddedilir(self, tarayici, bozuk):
        c = tarayici.iste("POST", "/api/kayit", {
            "kullanici_adi": "yeni", "ad_soyad": "Örnek Kişi", "eposta": "",
            "parola": "uzun-parola", **bozuk})
        assert c.kod == 400 and c.json["hata"]

    def test_yanlis_sifre_ile_olmayan_kullanici_AYIRT_EDILEMEZ(
        self, ali, uygulama
    ):
        t = Tarayici(uygulama)
        yanlis, olmayan = giris(t, parola="yanlis"), giris(t, "olmayan")
        assert (yanlis.kod, yanlis.ham) == (olmayan.kod, olmayan.ham)
        assert yanlis.kod == 401

    @pytest.mark.parametrize("ad", ["deneme", "olmayan"])
    def test_bes_hatali_deneme_kilitler_sure_dolunca_acilir(
        self, ali, uygulama, ileri_saat, ad
    ):
        t = Tarayici(uygulama)
        for _ in range(5):
            assert giris(t, ad, "yanlis").kod == 401
        assert giris(t, ad).kod == 429      # doğru şifre bile
        ileri_saat.ilerlet(minutes=1)
        assert giris(t, ad).kod == (200 if ad == "deneme" else 401)


class TestOturum:
    def test_cerez_javascripte_ve_baska_siteye_kapali(self, uygulama, ali):
        c = giris(Tarayici(uygulama), hatirla=True)
        cerez = c.basliklar["Set-Cookie"]
        assert "HttpOnly" in cerez and "SameSite=Strict" in cerez
        assert "Max-Age=2592000" in cerez

    def test_hatirlanmayan_oturum_12_saatte_duser(self, ali, ileri_saat):
        ileri_saat.ilerlet(hours=11)
        assert ali.iste("GET", "/api/pano").kod == 200
        ileri_saat.ilerlet(hours=2)
        assert ali.iste("GET", "/api/pano").kod == 401

    def test_cikis_jetonu_sunucuda_gecersiz_kilar(self, ali):
        eski = ali.cerez
        ali.iste("POST", "/api/cikis")
        ali.cerez = eski                    # çalınmış çerez işe yaramasın
        assert ali.iste("GET", "/api/pano").kod == 401

    @pytest.mark.parametrize("yol", [
        "/api/pano", "/api/egilim", "/api/rapor.pdf", "/api/islemler",
        "/api/belgeler", "/api/butce", "/api/hedefler", "/api/ayarlar",
        "/api/olaylar",
    ])
    def test_oturumsuz_hicbir_veri_ucu_acilmaz(self, tarayici, yol):
        assert tarayici.iste("GET", yol).kod == 401


class TestSifreYenileme:
    def yenile(self, t, kod, parola="yeni-parola"):
        return t.iste("POST", "/api/sifre-yenile", {
            "kullanici_adi": "deneme", "kurtarma_kodu": kod,
            "parola": parola})

    def test_kod_ile_yenilenir_eski_her_sey_duser(self, ali, uygulama):
        t = Tarayici(uygulama)
        # Elle yazılan kodda tire ve büyük harf aranmaz.
        c = self.yenile(t, ali.kurtarma_kodu.replace("-", " ").lower())
        assert c.kod == 200
        assert c.json["kurtarma_kodu"] != ali.kurtarma_kodu
        assert ali.iste("GET", "/api/pano").kod == 401   # açık oturum kapandı
        assert giris(t).kod == 401
        assert giris(t, parola="yeni-parola").kod == 200
        assert self.yenile(t, ali.kurtarma_kodu).kod == 401   # tek kullanımlık

    def test_yanlis_kod_reddedilir(self, ali, uygulama):
        c = self.yenile(Tarayici(uygulama), "AAAA-AAAA-AAAA-AAAA")
        assert c.kod == 401


class TestVeritabani:
    def test_sifre_kod_ve_jeton_ACIK_saklanmaz(self, ali, tmp_path):
        db = sqlite3.connect(tmp_path / "kullanicilar" / "kullanicilar.db")
        dokum = "\n".join(db.iterdump())
        db.close()
        assert "deneme" in dokum
        for sir in ("uzun-parola", ali.cerez.split("=", 1)[1],
                    ali.kurtarma_kodu, ali.kurtarma_kodu.replace("-", "")):
            assert sir not in dokum

    def test_bir_kullanici_digerinin_verisini_GOREMEZ(self, ali, uygulama):
        ali.yukle(MAASSIZ)
        veli = Tarayici(uygulama).kaydol("veli")
        assert ali.pano()["islem_sayisi"] == 3
        assert veli.pano()["islem_sayisi"] == 0
        assert veli.iste("GET", "/api/belgeler").json == []
        anahtar = ali.iste("GET", "/api/islemler").json["islemler"][0]["id"]
        c = veli.iste("PUT", f"/api/islemler/{anahtar}/kategori",
                      {"kategori": "KIRA"})
        assert c.kod == 400
        # AYNI ekstreyi o da yükleyebilmeli (ADR-0018'deki kaçak 1).
        assert veli.yukle(MAASSIZ)["eklenen"] == 3

    def test_canli_yayin_yalniz_sahibine_gider(self, ali, uygulama):
        veli = Tarayici(uygulama).kaydol("veli")
        kuyruk = uygulama.yayin.abone_ol(veli.kimlik)
        ali.yukle(MAASSIZ)
        assert kuyruk.empty()

    def test_klasor_adi_kullanici_adi_degil(self, ali, tmp_path):
        ali.yukle(MAASSIZ)
        adlar = {y.name for y in (tmp_path / "kullanicilar").iterdir()}
        assert "deneme" not in adlar


class TestScrypt:
    def test_gercek_parametrelerle_dogrular(self):
        o = ScryptOzetleyici()
        ozet = o.ozetle("uzun-parola")
        assert o.dogrula("uzun-parola", ozet)
        assert not o.dogrula("uzun-parolA", ozet)

    def test_ayni_sifre_iki_kez_farkli_ozet_verir(self):
        o = ScryptOzetleyici(n=2, r=1, p=1)
        assert o.ozetle("ayni") != o.ozetle("ayni")

    def test_parametre_degisse_de_eski_ozet_dogrulanir(self):
        eski = ScryptOzetleyici(n=2, r=1, p=1).ozetle("x")
        assert ScryptOzetleyici(n=4, r=1, p=1).dogrula("x", eski)

    @pytest.mark.parametrize("bozuk", ["", "duz-metin", "md5$1$1$1$a$b"])
    def test_bozuk_ozet_reddedilir(self, bozuk):
        assert not ScryptOzetleyici().dogrula("x", bozuk)
