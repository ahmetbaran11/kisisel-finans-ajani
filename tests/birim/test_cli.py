"""CLI dumanı testi.

Sunum katmanı testsiz bırakılırsa, iş mantığı sağlamken komutun kendisi
çöker ve bunu ancak sunumda fark edersiniz. Bu dosya her alt komutu en az
bir kez gerçekten çağırır.
"""
from __future__ import annotations

import pytest

from finans_ajani.arayuz.cli.ana import kurus_bicimle, main


@pytest.fixture
def ortam(tmp_path, ornek_veri, monkeypatch):
    """CLI'ı geçici bir veritabanı ve kural dosyasıyla çalıştırır."""
    import finans_ajani.arayuz.cli.ana as ana
    from finans_ajani.kurulum.konteyner import VARSAYILAN_KURALLAR

    monkeypatch.setattr(ana, "VARSAYILAN_KURALLAR", VARSAYILAN_KURALLAR)
    return {
        "db": ["--veritabani", str(tmp_path / "cli.db")],
        "ekstre": str(ornek_veri / "vakif_2026_03.csv"),
    }


class TestKurusBicimle:
    @pytest.mark.parametrize(
        "kurus, beklenen",
        [
            (0, "0,00"), (5, "0,05"), (4500, "45,00"), (123456, "1234,56"),
            # Tabana yuvarlama tuzağı: -78213 // 100 == -783'tür.
            (-78213, "-782,13"), (-5, "-0,05"), (-100, "-1,00"),
        ],
    )
    def test_isaretli_kurus_dogru_bicimlenir(self, kurus, beklenen):
        assert kurus_bicimle(kurus) == beklenen


class TestKomutlar:
    def test_profiller(self, capsys):
        assert main(["profiller"]) == 0
        assert "vakif-csv" in capsys.readouterr().out

    def test_kurallar(self, ortam, capsys):
        assert main([*ortam["db"], "kurallar"]) == 0
        assert "kural (öncelik sırasıyla)" in capsys.readouterr().out

    def test_iceaktar_listele_siniflandir_akisi(self, ortam, capsys):
        assert main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"]) == 0
        assert "eklenen=47" in capsys.readouterr().out

        assert main([*ortam["db"], "siniflandir"]) == 0
        cikti = capsys.readouterr().out
        assert "Takılı sınıflandırıcı: zincir(kural-tabanli -> varsayilan)" in cikti
        assert "sınıflandırılan=" in cikti

        assert main([*ortam["db"], "listele", "--adet", "3"]) == 0
        assert "AÇIKLAMA" in capsys.readouterr().out

    def test_iceaktar_ikinci_kez_atlar(self, ortam, capsys):
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        capsys.readouterr()
        assert main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"]) == 0
        assert "daha önce işlendi" in capsys.readouterr().out

    def test_olmayan_dosya_hata_kodu_verir(self, ortam, capsys):
        assert main([*ortam["db"], "iceaktar", "yok.csv", "--hesap", "ev"]) == 1
        assert "bulunamadı" in capsys.readouterr().out

    def test_duzelt_geri_al_yinele(self, ortam, capsys):
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        main([*ortam["db"], "siniflandir"])
        capsys.readouterr()

        main([*ortam["db"], "listele", "--siniflandirilmamis", "--adet", "1"])
        satirlar = capsys.readouterr().out.strip().splitlines()
        anahtar = satirlar[-1].split()[0]

        assert main([*ortam["db"], "duzelt", anahtar, "YEMEK"]) == 0
        assert "GERI_ALINABILIR" in capsys.readouterr().out

        assert main([*ortam["db"], "geri-al"]) == 0
        assert "YINELENEBILIR" in capsys.readouterr().out

        assert main([*ortam["db"], "yinele"]) == 0
        capsys.readouterr()

        assert main([*ortam["db"], "gecmis"]) == 0
        assert "UYGULANDI" in capsys.readouterr().out

    def test_bos_gecmiste_geri_al_hata_kodu_verir(self, ortam, capsys):
        assert main([*ortam["db"], "geri-al"]) == 1
        assert "Geri alınacak komut yok" in capsys.readouterr().out

    def test_llm_dizilimi_sahte_istemciyle_calisir(self, ortam, capsys):
        """Ağ gerektirmeyen kol: zincirde maskeleyici dekoratörü görünmeli."""
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        capsys.readouterr()
        assert main(
            [*ortam["db"], "siniflandir", "--dizilim", "llm", "--istemci", "sahte"]
        ) == 0
        cikti = capsys.readouterr().out
        assert "zincir(maskeleyen(llm(sahte-model)) -> varsayilan)" in cikti
        assert "LLM=" in cikti

    def test_hibrit_dizilimde_kural_once_gelir(self, ortam, capsys):
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        capsys.readouterr()
        assert main(
            [*ortam["db"], "siniflandir", "--dizilim", "hibrit",
             "--istemci", "sahte"]
        ) == 0
        cikti = capsys.readouterr().out
        assert "kural-tabanli -> maskeleyen(llm" in cikti
        assert "KURAL=" in cikti

    def test_kaotik_istemci_hatti_durdurmaz(self, ortam, capsys):
        """Bozuk model: işler yine sınıflandırılır, çökme olmaz."""
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        capsys.readouterr()
        assert main(
            [*ortam["db"], "siniflandir", "--dizilim", "hibrit",
             "--istemci", "kaotik"]
        ) == 0
        assert "hatalı=0" in capsys.readouterr().out

    def test_onek_ile_duzeltme(self, ortam, capsys):
        """Kullanıcı 64 karakterlik özeti elle yazmaz; listedeki öneki yazar."""
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        main([*ortam["db"], "listele", "--adet", "1"])
        anahtar = capsys.readouterr().out.strip().splitlines()[-1].split()[0]

        assert len(anahtar) == 8, "Listede kısa önek gösterilmeli"
        assert main([*ortam["db"], "duzelt", anahtar, "MARKET"]) == 0

    def test_bilinmeyen_onek_hata_kodu_verir(self, ortam, capsys):
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        capsys.readouterr()
        assert main([*ortam["db"], "duzelt", "zzzzzzzz", "MARKET"]) == 1
        assert "bulunamadı" in capsys.readouterr().out

    def test_joker_karakter_butun_tabloyu_secmez(self, ortam, capsys):
        """SQL LIKE joker karakteri kaçırılmazsa '%' her satıra uyardı."""
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        capsys.readouterr()
        assert main([*ortam["db"], "duzelt", "%", "MARKET"]) == 1
        assert "bulunamadı" in capsys.readouterr().out


class TestGun4Komutlari:
    def test_rapor_kategori_dagilimi_ve_butce_yazar(self, ortam, capsys):
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        main([*ortam["db"], "siniflandir"])
        capsys.readouterr()
        assert main([*ortam["db"], "rapor", "--donem", "2026-03"]) == 0
        cikti = capsys.readouterr().out
        assert "DÖNEM RAPORU" in cikti
        assert "GİDER" in cikti and "GELİR" in cikti
        assert "BÜTÇE" in cikti

    def test_rapor_pdf_dosyasi_yazar(self, ortam, capsys, tmp_path):
        """--pdf verilince rapor ayrıca dosyaya da yazılır."""
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        main([*ortam["db"], "siniflandir"])
        capsys.readouterr()
        hedef = tmp_path / "cikti" / "rapor.pdf"
        kod = main([
            *ortam["db"], "rapor", "--donem", "2026-03",
            "--pdf", str(hedef),
        ])
        assert kod == 0
        assert hedef.exists(), "PDF yazılmadı"
        assert hedef.read_bytes().startswith(b"%PDF-")
        assert "PDF yazıldı" in capsys.readouterr().out

    def test_rapor_pdf_ekrandakiyle_ayni_satirlari_tasir(self, ortam, capsys,
                                                         tmp_path):
        """PDF ile ekran çıktısı AYNI kaynaktan üretilmeli.

        İkisi ayrı yerde biçimlenseydi biri değişip öteki eskide
        kalırdı; bu test o ayrışmayı yakalar.
        """
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        main([*ortam["db"], "siniflandir"])
        capsys.readouterr()
        hedef = tmp_path / "r.pdf"
        main([*ortam["db"], "rapor", "--donem", "2026-03",
              "--pdf", str(hedef)])
        ekran = capsys.readouterr().out
        ham = hedef.read_bytes()
        # Ekranda görünen ayırt edici satırlar PDF'te de olmalı.
        for parca in ("DÖNEM RAPORU", "GİDER", "BÜTÇE"):
            assert parca in ekran
            assert parca.encode("cp1254") in ham, f"{parca} PDF'te yok"

    def test_pdf_verilmezse_dosya_olusmaz(self, ortam, capsys, tmp_path):
        """--pdf yoksa yan etki olmamalı."""
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        capsys.readouterr()
        # 'ortam' düzeneği tmp_path'e örnek ekstreler koyuyor (PDF dahil),
        # bu yüzden klasörün boş olmasına değil, DEĞİŞMEMESİNE bakılır.
        once = {y for y in tmp_path.rglob("*") if y.is_file()}
        main([*ortam["db"], "rapor", "--donem", "2026-03"])
        sonra = {y for y in tmp_path.rglob("*") if y.is_file()}
        assert sonra == once, f"yeni dosya: {sonra - once}"

    def test_rapor_siniflandirilmamisi_ayri_bildirir(self, ortam, capsys):
        """Rapor bilmediğini bildiği gibi göstermemeli."""
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        capsys.readouterr()
        main([*ortam["db"], "rapor", "--donem", "2026-03"])
        cikti = capsys.readouterr().out
        assert "sınıflandırılmamış" in cikti

    def test_rapor_profil_yoksa_uyarir(self, ortam, capsys):
        main([*ortam["db"], "iceaktar", ortam["ekstre"], "--hesap", "ev"])
        capsys.readouterr()
        main([*ortam["db"], "rapor", "--donem", "2026-03"])
        assert "profil.json" in capsys.readouterr().out

    def test_bos_donem_coktrmez(self, ortam, capsys):
        capsys.readouterr()
        assert main([*ortam["db"], "rapor", "--donem", "2019-01"]) == 0
        assert "işlem yok" in capsys.readouterr().out

    def test_butce_komutu_kapsamlari_doker(self, ortam, capsys):
        capsys.readouterr()
        assert main([*ortam["db"], "butce"]) == 0
        cikti = capsys.readouterr().out
        assert "bütçe kalemi" in cikti
        assert "kapsam:" in cikti

    def test_izle_olmayan_klasore_anlasilir_cevap_verir(self, ortam, capsys):
        capsys.readouterr()
        assert main([*ortam["db"], "izle", "yok-boyle-bir-klasor"]) == 2
        assert "klasör yok" in capsys.readouterr().out

    def test_izle_klasordeki_dosyayi_isler(self, ortam, tmp_path, capsys):
        import shutil

        klasor = tmp_path / "gelen"
        klasor.mkdir()
        shutil.copy(ortam["ekstre"], klasor)
        capsys.readouterr()
        assert main([
            *ortam["db"], "izle", str(klasor),
            "--tur", "1", "--durulma", "0", "--aralik", "0", "--bastan",
        ]) == 0
        cikti = capsys.readouterr().out
        assert "[GELDI]" in cikti
        assert "1 dosya işlendi" in cikti

    def test_izle_varsayilanda_mevcut_dosyalari_atlar(
        self, ortam, tmp_path, capsys
    ):
        """İlk çalıştırmada klasördeki eski ekstreler işlenmemeli."""
        import shutil

        klasor = tmp_path / "gelen"
        klasor.mkdir()
        shutil.copy(ortam["ekstre"], klasor)
        capsys.readouterr()
        main([
            *ortam["db"], "izle", str(klasor),
            "--tur", "1", "--durulma", "0", "--aralik", "0",
        ])
        cikti = capsys.readouterr().out
        assert "mevcut dosya atlandı" in cikti
        assert "0 dosya işlendi" in cikti


class TestProfilKomutlari:
    """Kişi profili komutları (ADR-0018)."""

    def test_bicimler_komutu_calisir(self, capsys):
        assert main(["bicimler"]) == 0
        assert "csv" in capsys.readouterr().out.lower()

    def test_profiller_eski_adi_hala_calisir(self, capsys):
        """Geriye uyumluluk: eski ad takma ad olarak korundu."""
        assert main(["profiller"]) == 0

    def test_profil_listele_bos_kokte_cokmez(self, tmp_path, monkeypatch, capsys):
        import finans_ajani.kurulum.profil as pm
        monkeypatch.setattr(pm, "PROFILLER_KOKU", tmp_path / "yok")
        assert main(["profil", "listele"]) == 0
        assert "Hiç profil yok" in capsys.readouterr().out

    def test_profil_olustur_ve_listele(self, tmp_path, monkeypatch, capsys):
        import finans_ajani.kurulum.profil as pm
        monkeypatch.setattr(pm, "PROFILLER_KOKU", tmp_path / "p")
        assert main(["profil", "olustur", "ahmet"]) == 0
        capsys.readouterr()
        assert main(["profil", "listele"]) == 0
        assert "ahmet" in capsys.readouterr().out

    def test_gecersiz_profil_adi_cokmez_hata_doner(self, tmp_path, monkeypatch, capsys):
        import finans_ajani.kurulum.profil as pm
        monkeypatch.setattr(pm, "PROFILLER_KOKU", tmp_path / "p")
        assert main(["profil", "olustur", "../kacis"]) == 2
        assert "Geçersiz profil adı" in capsys.readouterr().out

    def test_silme_onay_olmadan_yapilmaz(self, tmp_path, monkeypatch, capsys):
        """Geri alınamaz işlem, açık onay ister."""
        import finans_ajani.kurulum.profil as pm
        monkeypatch.setattr(pm, "PROFILLER_KOKU", tmp_path / "p")
        main(["profil", "olustur", "ahmet"])
        capsys.readouterr()
        assert main(["profil", "sil", "ahmet"]) == 2
        assert "geri alınamaz" in capsys.readouterr().out
        assert (tmp_path / "p" / "ahmet").exists()

    def test_onayla_ile_silinir(self, tmp_path, monkeypatch, capsys):
        import finans_ajani.kurulum.profil as pm
        monkeypatch.setattr(pm, "PROFILLER_KOKU", tmp_path / "p")
        main(["profil", "olustur", "ahmet"])
        capsys.readouterr()
        assert main(["profil", "sil", "ahmet", "--onayla"]) == 0
        assert not (tmp_path / "p" / "ahmet").exists()

    def test_olmayan_profille_analiz_hata_doner(self, tmp_path, monkeypatch, capsys):
        import finans_ajani.kurulum.profil as pm
        monkeypatch.setattr(pm, "PROFILLER_KOKU", tmp_path / "p")
        assert main(["analiz-et", "yok"]) == 2
        assert "Profil bulunamadı" in capsys.readouterr().out
