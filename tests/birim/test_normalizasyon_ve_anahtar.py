from __future__ import annotations

from datetime import date

import pytest

from finans_ajani.alan.deger_nesneleri.dogal_anahtar import (
    grup_anahtari_uret,
    islem_anahtari_uret,
)
from finans_ajani.alan.deger_nesneleri.normalizasyon import (
    katla,
    normalize_aciklama,
    turkce_kucult,
)


class TestNormalizasyon:
    def test_turkce_kucultme_dilbilgisel_olarak_dogrudur(self):
        """Dilbilgisi doğru: I -> ı, İ -> i."""
        assert turkce_kucult("ISBANK") == "ısbank"
        assert turkce_kucult("İSTANBUL") == "istanbul"

    @pytest.mark.parametrize(
        "ascii_yazim, turkce_yazim",
        [
            ("MIGROS MMM", "MİGROS MMM"),
            ("ISTANBULKART DOLUM", "İSTANBULKART DOLUM"),
            ("SOK MARKET", "ŞOK MARKET"),
            ("DOGALGAZ", "DOĞALGAZ"),
            ("ECZANE SIFA", "ECZANE ŞİFA"),
        ],
    )
    def test_banka_ascii_ile_yazdiginda_da_ayni_anahtar(
        self, ascii_yazim, turkce_yazim
    ):
        """GERÇEK BİR HATANIN regresyon testi (ANAHTAR_SURUMU 1 -> 2).

        Dilbilgisel küçültme "MIGROS" -> "mıgros", "MİGROS" -> "migros" verir.
        Banka aynı marketi iki ay iki farklı yazdığında sürüm 1 mükerrer kayıt
        üretiyordu ve kural tabanlı sınıflandırıcı da hiçbirini tanımıyordu.
        Çözüm: küçültme yerine KATLAMA — "ı" ile "i" aynı sayılır.
        """
        assert normalize_aciklama(ascii_yazim) == normalize_aciklama(turkce_yazim)
        assert katla(ascii_yazim) == katla(turkce_yazim)

    @pytest.mark.parametrize(
        "ham",
        [
            "MIGROS MMM 14:32",
            "MIGROS MMM 09:05",
            "MIGROS MMM TERM 4821",
            "MIGROS MMM ****1234",
            "MIGROS MMM (3/6)",
            "MIGROS MMM 14:32 TERM 4821 ****9999",
        ],
    )
    def test_banka_gurultusu_temizlenir(self, ham):
        """Aynı işlem her ekstrede farklı gürültüyle gelse de aynı anahtara iner."""
        assert normalize_aciklama(ham) == normalize_aciklama("MIGROS MMM")

    def test_aksan_sadelestirilir(self):
        assert normalize_aciklama("ŞOK MARKET") == normalize_aciklama("SOK MARKET")

    def test_bos_aciklama_coktrmez(self):
        assert normalize_aciklama("") == ""
        assert normalize_aciklama("   ") == ""

    def test_farkli_isyerleri_ayni_gruba_dusmez(self):
        assert normalize_aciklama("MIGROS MMM") != normalize_aciklama("A101 MAGAZA")


class TestDogalAnahtar:
    def test_ayni_islem_ayni_grup_anahtari(self):
        a = grup_anahtari_uret("ev", date(2026, 3, 16), 4500, "KAMPUS KAFE 14:00")
        b = grup_anahtari_uret("ev", date(2026, 3, 16), 4500, "KAMPUS KAFE 09:12")
        assert a == b

    @pytest.mark.parametrize(
        "hesap, tarih, tutar, aciklama",
        [
            ("is", date(2026, 3, 16), 4500, "KAMPUS KAFE"),
            ("ev", date(2026, 3, 17), 4500, "KAMPUS KAFE"),
            ("ev", date(2026, 3, 16), 4501, "KAMPUS KAFE"),
            ("ev", date(2026, 3, 16), 4500, "DOMINOS PIZZA"),
        ],
    )
    def test_her_bilesen_anahtari_degistirir(self, hesap, tarih, tutar, aciklama):
        temel = grup_anahtari_uret("ev", date(2026, 3, 16), 4500, "KAMPUS KAFE")
        assert grup_anahtari_uret(hesap, tarih, tutar, aciklama) != temel

    def test_anahtar_surumu_anahtari_degistirir(self):
        """Normalizasyon kuralı değişirse geçmiş anahtarlar geçersizleşir."""
        a = grup_anahtari_uret("ev", date(2026, 3, 16), 4500, "X", anahtar_surumu="1")
        b = grup_anahtari_uret("ev", date(2026, 3, 16), 4500, "X", anahtar_surumu="2")
        assert a != b

    def test_bos_hesap_reddedilir(self):
        with pytest.raises(ValueError):
            grup_anahtari_uret("", date(2026, 3, 16), 4500, "X")

    def test_ordinal_islem_anahtarini_ayirir(self):
        grup = grup_anahtari_uret("ev", date(2026, 3, 16), 4500, "KAMPUS KAFE")
        assert islem_anahtari_uret(grup, 1) != islem_anahtari_uret(grup, 2)

    def test_ordinal_sifirdan_baslamaz(self):
        grup = grup_anahtari_uret("ev", date(2026, 3, 16), 4500, "X")
        with pytest.raises(ValueError):
            islem_anahtari_uret(grup, 0)
