"""Kural dosyasının KENDİSİNİN testleri — altın kümeden BAĞIMSIZ.

Bu testler değerlendirme verisine bakmaz. Amaçları, kural yazarken yapılan
klasik hataları yakalamaktır: fazla geniş desen, fazla dar desen, yanlış
öncelik. Böyle bir test takımı olmadan kurallar ancak doğruluk ölçümünde
patlar ve o noktada ölçüm verisine bakarak düzeltme yapmak zorunda kalırsınız
— bu da ölçümü geçersiz kılar.

SÜRÜM 2'DE DÜZELTİLEN GERÇEK HATALAR (geliştirme bölümünde görüldü):
  * "kanal = EFT" tek başına TRANSFER sayılıyordu ve öncelik 80 ile bütün
    kategori kurallarını eziyordu: "IGDAS DOGALGAZ ODEME" -> TRANSFER.
  * KIRA deseni "\\bkira\\b" idi ve "EV KIRASI" ile eşleşmiyordu.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.altyapi.siniflandirici.kural_tabanli import (
    KuralTabanliSiniflandirici,
)
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaIstegi,
    SiniflandiriciKaynagi,
)

KURALLAR = Path(__file__).resolve().parents[2] / "veri" / "kurallar.json"


@pytest.fixture(scope="module")
def siniflandirici():
    return KuralTabanliSiniflandirici(KURALLAR)


def _istek(aciklama, tutar=50000, yon=IslemYonu.BORC, kanal=None):
    return SiniflandirmaIstegi(
        islem_id="t", tarih=date(2026, 3, 15), aciklama=aciklama,
        tutar_kurus=tutar, yon=yon, kanal=kanal,
        kategori_sozlugu=KategoriKodu.tum_kodlar(),
    )


@pytest.mark.parametrize(
    "aciklama, kanal, beklenen",
    [
        ("MIGROS MMM 14:32", "POS", KategoriKodu.MARKET),
        ("MİGROS JET", "POS", KategoriKodu.MARKET),
        ("ISTANBULKART DOLUM", "POS", KategoriKodu.ULASIM),
        ("İSTANBULKART DOLUM", "POS", KategoriKodu.ULASIM),
        ("ECZANE SIFA", "POS", KategoriKodu.SAGLIK),
        ("ECZANE ŞİFA", "POS", KategoriKodu.SAGLIK),
        # Kanal EFT ama açıklama fatura: kategori kuralı kazanmalı.
        ("IGDAS DOGALGAZ ODEME", "EFT", KategoriKodu.FATURA),
        ("İGDAŞ DOĞALGAZ ÖDEME", "EFT", KategoriKodu.FATURA),
        ("BEDAS ELEKTRIK FATURASI", "EFT", KategoriKodu.FATURA),
        # Kira: hem "KIRA" hem "KIRASI" yakalanmalı.
        ("EV KIRASI MART", "EFT", KategoriKodu.KIRA),
        ("KIRA ODEMESI", "EFT", KategoriKodu.KIRA),
        # Açık transfer sözcüğü varsa TRANSFER.
        ("EFT GONDERIM", "EFT", KategoriKodu.TRANSFER),
        ("HAVALE MEHMET DEMIR", "EFT", KategoriKodu.TRANSFER),
        ("FAST GONDERIM", "EFT", KategoriKodu.TRANSFER),
    ],
)
def test_beklenen_kategoriler(siniflandirici, aciklama, kanal, beklenen):
    sonuc = siniflandirici.siniflandir(_istek(aciklama, kanal=kanal))
    assert sonuc.kategori is beklenen, f"gerekçe: {sonuc.gerekce}"
    assert sonuc.kaynak is SiniflandiriciKaynagi.KURAL


def test_kiralama_kira_sayilmaz(siniflandirici):
    """Fazla geniş desen avı: 'KIRALAMA' içinde 'KIRA' geçer ama kira değildir."""
    sonuc = siniflandirici.siniflandir(_istek("BISIKLET KIRALAMA ISBIKE"))
    assert sonuc.kategori is not KategoriKodu.KIRA


def test_iade_gelir_sayilmaz(siniflandirici):
    sonuc = siniflandirici.siniflandir(
        _istek("MARKET ALISVERISI IADE", 12000, IslemYonu.ALACAK)
    )
    assert sonuc.kategori is not KategoriKodu.GELIR


def test_gercek_gelir_gelir_sayilir(siniflandirici):
    sonuc = siniflandirici.siniflandir(
        _istek("MAAS ODEMESI", 2_400_000, IslemYonu.ALACAK)
    )
    assert sonuc.kategori is KategoriKodu.GELIR


def test_kanal_tek_basina_transfer_yapmaz(siniflandirici):
    """Sürüm 1'in hatası: kanal EFT ise her şey TRANSFER oluyordu."""
    sonuc = siniflandirici.siniflandir(
        _istek("UDEMY KURS SATIN ALMA", kanal="EFT")
    )
    assert sonuc.kategori is KategoriKodu.EGITIM


def test_bilinmeyen_isyerinde_devreder(siniflandirici):
    """Kural tabanlının TAVRI: bilmiyorsa uydurmaz."""
    sonuc = siniflandirici.siniflandir(_istek("ZUHTU BAKKALIYE"))
    assert sonuc.kaynak is SiniflandiriciKaynagi.VARSAYILAN


# --- VARSAYILAN YANLILIĞI: gerçek dekontlardan çıkan tasarım ilkesi -----

class TestVarsayilanYanliligi:
    """Bankanın 'işlem türü' alanına GÜVENİLMEZ.

    GERÇEK DEKONTLARDAN ÖLÇÜLEN OLGU: 10 dekontun yalnızca 2'sinde
    "ÖDEME TÜRÜ" alanı var ve ikisinde de değer AYNI: "Bireysel Ödeme".
    Sebebi teknik değil, insani: uygulama bu seçeneği varsayılan işaretli
    getiriyor ve kimse değiştirmiyor. Alan dolu görünür, otoriter görünür,
    bilgi taşımaz.

    Bu, projede ikinci kez karşılaşılan aynı hatadır. Kural dosyası sürüm
    1'de "kanal = EFT" tek başına TRANSFER sayılıyordu ve öncelik 80 ile
    bütün kategori kurallarını eziyordu. Aynı tuzak, farklı alan.

    İLKE: ödeme yolunu/türünü bildiren alanlar (kanal, EPOS/QR/FAST önekleri,
    "ödeme türü") TEK BAŞINA kategori sinyali olamaz. Bu testler ilkeyi kural
    dosyasının yapısı üzerinde zorlar — yorum olarak bırakılsaydı bir sonraki
    kural eklemede yine unutulurdu.
    """

    @staticmethod
    def _yapraklar(belirtim) -> list:
        from finans_ajani.alan.kurallar.belirtim import Degil, Ve, Veya

        if isinstance(belirtim, (Ve, Veya)):
            return [
                y for o in belirtim.ogeler
                for y in TestVarsayilanYanliligi._yapraklar(o)
            ]
        if isinstance(belirtim, Degil):
            return TestVarsayilanYanliligi._yapraklar(belirtim.oge)
        return [belirtim]

    def test_kanal_yaprigi_tek_basina_kural_kurmaz(self, siniflandirici):
        from finans_ajani.alan.kurallar.belirtim import (
            AciklamaEslesir,
            AciklamaIcerir,
            AciklamaKesikIcerir,
            KanalEsittir,
        )

        aciklama_turleri = (AciklamaIcerir, AciklamaEslesir, AciklamaKesikIcerir)
        for kural in siniflandirici.kurallar:
            yapraklar = self._yapraklar(kural.belirtim)
            if not any(isinstance(y, KanalEsittir) for y in yapraklar):
                continue
            assert any(isinstance(y, aciklama_turleri) for y in yapraklar), (
                f"'{kural.ad}' kuralı yalnızca kanala bakıyor. Kanal, "
                "varsayılan yanlılığı taşıyan bir alandır; açıklamadan gelen "
                "bir kanıtla birlikte kullanılmalıdır."
            )

    @pytest.mark.parametrize(
        "aciklama",
        [
            "EPOS ADDAX TEKSTIL KONFE 6819 1112",
            "QR  TAM BIRLIK GIDA PAZA 6819 1412",
        ],
    )
    def test_odeme_yolu_oneki_kategoriyi_belirlemez(
        self, siniflandirici, aciklama
    ):
        """EPOS/QR ödeme yoludur. Kararı işyeri adı vermeli, önek değil."""
        sonuc = siniflandirici.siniflandir(_istek(aciklama))
        assert sonuc.kategori is not KategoriKodu.DIGER
        assert sonuc.kategori is not KategoriKodu.TRANSFER

    def test_bos_aciklamali_fast_transferdir_ama_guvenle_degil(
        self, siniflandirici
    ):
        """Gerçek dekonttan: "AÇIKLAMA: FAST -" — açıklama fiilen boş.

        TRANSFER demek doğrudur (para yolu belli), ama bunun bir HARCAMA
        kategorisi olmadığı unutulmamalı: bütçe raporunda transferler
        giderden ayrı tutulmalıdır.
        """
        sonuc = siniflandirici.siniflandir(_istek("FAST -", kanal="EFT"))
        assert sonuc.kategori is KategoriKodu.TRANSFER


class TestKesikAciklama:
    """Banka açıklamayı 36 karaktere kırpıyor (10 gerçek dekontta ölçüldü)."""

    @pytest.mark.parametrize(
        "aciklama, beklenen",
        [
            ("EPOS ADDAX TEKSTIL KONFE 6819 1112", KategoriKodu.GIYIM),
            ("QR  TAM BIRLIK GIDA PAZA 6819 1412", KategoriKodu.MARKET),
            ("EPOS TEKSTIL KONFEKSIYON LTD", KategoriKodu.GIYIM),
            ("QR BIRLIK GIDA PAZARI", KategoriKodu.MARKET),
        ],
    )
    def test_kesik_isyeri_adi_yakalanir(
        self, siniflandirici, aciklama, beklenen
    ):
        sonuc = siniflandirici.siniflandir(_istek(aciklama))
        assert sonuc.kategori is beklenen, f"gerekçe: {sonuc.gerekce}"

    def test_kesik_eslesme_alakasiz_sozcuge_yapismaz(self, siniflandirici):
        """Kısa kök tuzağı: 'market' terimi 'MARKA' sözcüğüne yapışmamalı."""
        sonuc = siniflandirici.siniflandir(_istek("MARKA TESCIL UCRETI"))
        assert sonuc.kategori is not KategoriKodu.MARKET
