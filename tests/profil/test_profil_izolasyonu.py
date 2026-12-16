"""Profil izolasyonu — ADR-0018'in kanıtı.

NEDEN BU TESTLER VAR: profil başına ayrı veritabanı seçildi, çünkü tek
veritabanında mantıksal ayrım HER SORGUNUN hatırlaması gereken bir
disiplindi ve o disiplin bu projede iki kez unutulmuştu. Fiziksel
ayrımın kazancı, izolasyonun hatırlanacak bir şey olmaktan çıkmasıdır.

Ama "ayrı dosya kullanıyoruz" bir iddiadır; iddia test edilmezse
belgede kalır. Buradaki testler izolasyonu DAVRANIŞ olarak sorar:
bir profilin konteyneri diğerinin verisini görebiliyor mu?
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from finans_ajani.alan.butce.donem import Donem
from finans_ajani.kurulum.profil import (
    ProfilAdiGecersiz,
    ProfilYok,
    ProfilZatenVar,
    ad_dogrula,
    profil_konteyneri,
    profil_listele,
    profil_olustur,
    profil_sil,
    profil_yukle,
)

KOK = Path(__file__).resolve().parents[2]


@pytest.fixture
def koku(tmp_path) -> Path:
    """Teste özel profil kökü; gerçek veri/profiller'e dokunulmaz."""
    return tmp_path / "profiller"


def _kur(koku: Path, ad: str, klasor: Path, saat=None):
    profil_olustur(ad, klasor, koku=koku)
    from finans_ajani.altyapi.sistem_saati import SabitSaat
    from datetime import datetime
    return profil_konteyneri(
        ad, koku=koku, saat=saat or SabitSaat(datetime(2026, 3, 20, 12, 0))
    )


class TestIzolasyon:
    def test_iki_profil_ayri_veritabani_dosyasi_kullanir(self, koku, tmp_path):
        a = profil_olustur("ahmet", tmp_path / "a", koku=koku)
        m = profil_olustur("mehmet", tmp_path / "m", koku=koku)
        assert a.veritabani != m.veritabani
        assert a.kok != m.kok

    def test_bir_profil_digerinin_islemlerini_GOREMEZ(
        self, koku, tmp_path, ornek_veri
    ):
        """İzolasyonun asıl sorusu: davranış olarak görünüyor mu?"""
        ka = _kur(koku, "ahmet", tmp_path / "a")
        ka.ajan.dosyayi_isle(ornek_veri / "vakif_2026_03.csv", hesap_id="ev")
        ahmet_sayisi = ka.butce_raporu.calistir(
            Donem.ay(2026, 3), None
        ).islem_sayisi
        ka.kapat()
        assert ahmet_sayisi > 0

        km = _kur(koku, "mehmet", tmp_path / "m")
        # Mehmet hiçbir şey yüklemedi.
        mehmet = km.butce_raporu.calistir(Donem.ay(2026, 3), None)
        km.kapat()
        assert mehmet.islem_sayisi == 0, (
            "Mehmet'in raporu Ahmet'in işlemlerini gösteriyor — izolasyon yok"
        )

    def test_AYNI_dosya_iki_profile_de_yuklenebilir(
        self, koku, tmp_path, ornek_veri
    ):
        """Bu bir GERİLEME testidir.

        Tek veritabanlı kipte `ekstre` tablosunun birincil anahtarı
        yalnızca dosya özetiydi. Aynı içerikli ekstreyi ikinci kişi
        yüklediğinde "bu dosya daha önce işlendi" denip SESSİZCE sıfır
        işlem ekleniyordu. Ayrı veritabanında böyle bir çarpışma yok.
        """
        yol = ornek_veri / "vakif_2026_03.csv"
        sayilar = []
        for ad in ("ahmet", "mehmet"):
            k = _kur(koku, ad, tmp_path / ad)
            sonuc = k.ajan.dosyayi_isle(yol, hesap_id="ev")
            sayilar.append(sonuc.ice_aktarma.eklenen)
            k.kapat()
        assert sayilar[0] > 0
        assert sayilar[1] == sayilar[0], (
            f"İkinci profil {sayilar[1]} işlem aldı, {sayilar[0]} bekleniyordu"
        )

    def test_profil_ICINDE_idempotentlik_korunur(
        self, koku, tmp_path, ornek_veri
    ):
        """İzolasyon, profil içi mükerrer korumasını bozmamalı."""
        yol = ornek_veri / "vakif_2026_03.csv"
        k = _kur(koku, "ahmet", tmp_path / "a")
        ilk = k.ajan.dosyayi_isle(yol, hesap_id="ev")
        ikinci = k.ajan.dosyayi_isle(yol, hesap_id="ev")
        k.kapat()
        assert ilk.ice_aktarma.eklenen > 0
        assert ikinci.ice_aktarma.eklenen == 0

    def test_bir_profil_silinince_digeri_saglam_kalir(
        self, koku, tmp_path, ornek_veri
    ):
        for ad in ("ahmet", "mehmet"):
            k = _kur(koku, ad, tmp_path / ad)
            k.ajan.dosyayi_isle(
                ornek_veri / "vakif_2026_03.csv", hesap_id="ev"
            )
            k.kapat()

        profil_sil("ahmet", koku=koku)
        assert profil_listele(koku=koku) == ["mehmet"]

        km = profil_konteyneri("mehmet", koku=koku)
        kalan = km.butce_raporu.calistir(Donem.ay(2026, 3), None)
        km.kapat()
        assert kalan.islem_sayisi > 0


class TestProfilAdi:
    @pytest.mark.parametrize(
        "ad", ["..", "../../etc", "a/b", "a\\b", "/mutlak", "C:/x", ".gizli"]
    )
    def test_klasor_disina_cikaran_ad_reddedilir(self, ad):
        """Profil adı bir KLASÖR adı olur; serbest bırakılamaz."""
        with pytest.raises(ProfilAdiGecersiz):
            ad_dogrula(ad)

    @pytest.mark.parametrize("ad", ["", "   ", "A" * 40, "ad soyad", "ü"])
    def test_bicimsiz_ad_reddedilir(self, ad):
        with pytest.raises(ProfilAdiGecersiz):
            ad_dogrula(ad)

    @pytest.mark.parametrize("ad", ["ahmet", "ahmet-2", "ev_butcesi", "a1"])
    def test_gecerli_adlar_kabul_edilir(self, ad):
        assert ad_dogrula(ad) == ad

    def test_buyuk_harf_kucultulur(self):
        assert ad_dogrula("Ahmet") == "ahmet"

    def test_ayni_ad_ikinci_kez_olusturulamaz(self, koku, tmp_path):
        profil_olustur("ahmet", tmp_path / "a", koku=koku)
        with pytest.raises(ProfilZatenVar):
            profil_olustur("ahmet", tmp_path / "a2", koku=koku)

    def test_olmayan_profil_anlamli_hata_verir(self, koku):
        with pytest.raises(ProfilYok, match="profil olustur"):
            profil_yukle("yok", koku=koku)


class TestGizlilik:
    def test_ozet_IBAN_basmaz(self, koku, tmp_path):
        import json
        profil_olustur("ahmet", tmp_path / "a", koku=koku)
        dosya = koku / "ahmet" / "profil.json"
        veri = json.loads(dosya.read_text(encoding="utf-8"))
        veri["kendi_ibanlarim"] = ["TR330006100519786457841326"]
        # Profil ADI listede görünmek zorunda (liste ondan ibaret);
        # gizlenmesi gereken HESAP SAHİBİNİN adı. Bu yüzden profil
        # adından ayırt edilebilir bir ad seçildi.
        veri["hesap_sahibi"] = "ZEYNEP KARAOGLU"
        dosya.write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")

        ozet = profil_yukle("ahmet", koku=koku).ozet()
        assert "TR33" not in ozet
        assert "ZEYNEP" not in ozet.upper()
        assert "KARAOGLU" not in ozet.upper()
        assert "kimlik kaydı=2" in ozet

    def test_profiller_koku_surum_kontrolu_disinda(self):
        """Gerçek kişilerin banka verisi burada durur."""
        deneme = KOK / "veri" / "profiller" / "_sizinti_denemesi.db"
        deneme.parent.mkdir(parents=True, exist_ok=True)
        deneme.write_text("x", encoding="utf-8")
        try:
            sonuc = subprocess.run(
                ["git", "check-ignore", "-q", str(deneme)],
                cwd=KOK, capture_output=True, timeout=30,
            )
            assert sonuc.returncode == 0, (
                "veri/profiller/ sürüm kontrolüne giriyor!"
            )
        finally:
            deneme.unlink(missing_ok=True)
