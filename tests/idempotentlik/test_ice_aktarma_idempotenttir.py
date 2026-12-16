"""İster 3 — "aynı ekstre iki kez işlenmez" isterinin kanıtı.

Her test, PROJE-PLANI.md §6'daki üç savunma seviyesinden birini sınar.
"""
from __future__ import annotations

from finans_ajani.uygulama.kullanim_durumlari.ekstreyi_ice_aktar import (
    IceAktarmaDurumu,
)

HESAP = "ev"


def _say(konteyner) -> int:
    return len(konteyner.islem_deposu.tumu())


def _ice_aktar(konteyner, yol, zorla=False):
    return konteyner.ice_aktar.calistir(yol, HESAP, zorla=zorla)


class TestSeviye1DosyaOzeti:
    def test_ayni_dosya_ikinci_kez_islenmez(self, konteyner, ornek_veri):
        dosya = ornek_veri / "vakif_2026_03.csv"
        ilk = _ice_aktar(konteyner, dosya)
        sonra = _say(konteyner)

        ikinci = _ice_aktar(konteyner, dosya)

        assert ilk.durum is IceAktarmaDurumu.TAMAMLANDI
        assert ilk.eklenen > 0
        assert ikinci.durum is IceAktarmaDurumu.ATLANDI
        assert ikinci.eklenen == 0
        assert _say(konteyner) == sonra

    def test_dosya_adi_kimlik_degildir(self, konteyner, ornek_veri):
        """Aynı içerik farklı adla gelirse yine atlanır."""
        _ice_aktar(konteyner, ornek_veri / "vakif_2026_03.csv")
        once = _say(konteyner)

        sonuc = _ice_aktar(konteyner, ornek_veri / "vakif_2026_03_kopya.csv")

        assert sonuc.durum is IceAktarmaDurumu.ATLANDI
        assert _say(konteyner) == once


class TestSeviye3CokKumeliFark:
    def test_kismi_ortusen_donem_yalnizca_eksigi_ekler(self, konteyner, ornek_veri):
        """Şubat+Mart dosyası, Mart zaten varken yalnızca Şubat'ı eklemeli."""
        _ice_aktar(konteyner, ornek_veri / "vakif_2026_03.csv")
        mart_sayisi = _say(konteyner)

        sonuc = _ice_aktar(konteyner, ornek_veri / "vakif_2026_02_03.csv")

        assert sonuc.durum is IceAktarmaDurumu.TAMAMLANDI
        assert sonuc.atlanan_grup == mart_sayisi
        assert sonuc.eklenen == sonuc.okunan - mart_sayisi
        assert _say(konteyner) == sonuc.okunan

    def test_ayni_gun_ayni_tutar_iki_gercek_islem_KORUNUR(
        self, konteyner, ornek_veri
    ):
        """Tasarımın en kritik maddesi.

        16.03.2026'da iki kez 45,00 TL KAMPUS KAFE harcaması var. Ordinal
        olmasaydı UNIQUE kısıt ikincisini sessizce düşürür ve kullanıcı
        45 TL eksik harcama görürdü. Kayıp kayıt GÖRÜNMEZ; bu yüzden tasarım
        kayıp tarafına değil, görünür mükerrerlik tarafına meyleder.
        """
        _ice_aktar(konteyner, ornek_veri / "vakif_2026_03.csv")

        kahveler = [
            i for i in konteyner.islem_deposu.tumu()
            if i.tutar.kurus == 4500
            and i.tarih.isoformat() == "2026-03-16"
        ]

        assert len(kahveler) == 2, "İki gerçek işlemden biri kaybolmuş!"
        assert {k.ordinal for k in kahveler} == {1, 2}
        assert len({k.grup_anahtari for k in kahveler}) == 1, "Aynı grupta olmalı"
        assert len({k.islem_anahtari for k in kahveler}) == 2, "Anahtarlar ayrı olmalı"

    def test_tekrar_tekrar_calistirmak_sonucu_degistirmez(
        self, konteyner, ornek_veri
    ):
        """Idempotentliğin tanımı: f(f(x)) == f(x)."""
        dosya = ornek_veri / "vakif_2026_03.csv"
        _ice_aktar(konteyner, dosya)
        beklenen = _say(konteyner)

        for _ in range(3):
            _ice_aktar(konteyner, dosya, zorla=True)

        assert _say(konteyner) == beklenen


class TestIkiAnahtarUzayi:
    def test_ayni_donem_farkli_banka_bicimi_mukerrer_yaratmaz(
        self, konteyner, ornek_veri
    ):
        """Denetimde bulunan kritik kusurun regresyon testi.

        Aynı dönem önce referans numarasız (vakıf-csv), sonra referans
        numaralı (iş-csv) biçimde içe aktarılıyor. Sayım YALNIZCA referans
        anahtarı üzerinden yapılsaydı hiçbir satır eşleşmez ve BÜTÜN AY
        ikinci kez eklenirdi. grup_anahtari her satırda dolu olduğu için
        iki anahtar uzayı aynı yerde buluşur.
        """
        _ice_aktar(konteyner, ornek_veri / "vakif_2026_03.csv")
        once = _say(konteyner)

        sonuc = _ice_aktar(konteyner, ornek_veri / "is_2026_03.csv")

        assert sonuc.eklenen == 0, "Aynı dönem ikinci kez eklendi!"
        assert sonuc.atlanan_grup == once
        assert _say(konteyner) == once

    def test_ters_sira_da_mukerrer_yaratmaz(self, konteyner, ornek_veri):
        """Önce referans numaralı, sonra numarasız biçim."""
        _ice_aktar(konteyner, ornek_veri / "is_2026_03.csv")
        once = _say(konteyner)

        sonuc = _ice_aktar(konteyner, ornek_veri / "vakif_2026_03.csv")

        assert sonuc.eklenen == 0
        assert _say(konteyner) == once


class TestDonemMutabakati:
    def test_duzeltilmis_ekstre_isaretlenir_satir_silinmez(
        self, konteyner, ornek_veri
    ):
        """Düzeltilmiş ekstre, çapraz grup mükerrerliği yaratır.

        Bir tutar değişince satır YENİ bir gruba düşer ve eklenir; eski satır
        yerinde kalır. Sistem bunu otomatik SİLMEZ — gerçek bir işlemi sessizce
        yok etme riski var — MUTABAKAT_GEREKLI diyerek kullanıcıya bırakır.
        """
        _ice_aktar(konteyner, ornek_veri / "vakif_2026_03.csv")
        once = _say(konteyner)

        sonuc = _ice_aktar(konteyner, ornek_veri / "vakif_2026_03_duzeltilmis.csv")

        assert sonuc.durum is IceAktarmaDurumu.MUTABAKAT_GEREKLI
        assert sonuc.mutabakat_farki_kurus != 0
        assert _say(konteyner) > once, "Düzeltilmiş satır eklenmeli"

    def test_mutabakat_gerekli_dosya_zorlanmadan_tekrar_islenmez(
        self, konteyner, ornek_veri
    ):
        _ice_aktar(konteyner, ornek_veri / "vakif_2026_03.csv")
        dosya = ornek_veri / "vakif_2026_03_duzeltilmis.csv"
        _ice_aktar(konteyner, dosya)

        tekrar = _ice_aktar(konteyner, dosya)

        assert tekrar.durum is IceAktarmaDurumu.ELLE_MUDAHALE

    def test_temiz_ice_aktarmada_mutabakat_tutar(self, konteyner, ornek_veri):
        sonuc = _ice_aktar(konteyner, ornek_veri / "vakif_2026_03.csv")
        assert sonuc.mutabakat_farki_kurus == 0


class TestKarantina:
    def test_taninmayan_bicim_karantinaya_alinir(self, konteyner, tmp_path):
        bozuk = tmp_path / "bozuk.csv"
        bozuk.write_text("bu bir ekstre degil\n", encoding="utf-8")

        sonuc = _ice_aktar(konteyner, bozuk)

        assert sonuc.durum is IceAktarmaDurumu.KARANTINA
        assert _say(konteyner) == 0

    def test_karantina_dosyasi_tekrar_denenmez(self, konteyner, tmp_path):
        bozuk = tmp_path / "bozuk.csv"
        bozuk.write_text("bu bir ekstre degil\n", encoding="utf-8")
        _ice_aktar(konteyner, bozuk)

        tekrar = _ice_aktar(konteyner, bozuk)

        assert tekrar.durum is IceAktarmaDurumu.ELLE_MUDAHALE


class TestCokmeKurtarmasi:
    def test_bayat_isleniyor_kaydi_kurtarilir(self, konteyner, ornek_veri, saat):
        """Çöken bir çalıştırma ISLENIYOR kaydı bırakır; eşik geçince kurtarılır."""
        from finans_ajani.alan.varliklar.ekstre_durumu import Durum
        from finans_ajani.uygulama.kullanim_durumlari.ekstreyi_ice_aktar import (
            dosya_ozeti,
        )
        import dataclasses

        dosya = ornek_veri / "vakif_2026_03.csv"
        _ice_aktar(konteyner, dosya)
        beklenen = _say(konteyner)

        # Çökmeyi taklit et: kaydı ISLENIYOR'a çevir.
        ozet = dosya_ozeti(dosya)
        kayit = konteyner.ekstre_deposu.bul(ozet)
        with konteyner.baglanti:
            konteyner.ekstre_deposu.kaydet(
                dataclasses.replace(kayit, durum=Durum.ISLENIYOR)
            )

        saat.ilerlet(minutes=30)  # bayatlık eşiğini geç
        sonuc = _ice_aktar(konteyner, dosya)

        assert sonuc.durum is IceAktarmaDurumu.TAMAMLANDI
        assert sonuc.eklenen == 0, "Kurtarma mükerrer kayıt yaratmamalı"
        assert _say(konteyner) == beklenen
