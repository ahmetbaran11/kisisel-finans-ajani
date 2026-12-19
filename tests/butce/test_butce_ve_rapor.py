"""Bütçe kalemleri ve dönem raporu (İster 2: Specification).

Bu testler VERİTABANI KULLANMAZ. `ButceRaporuUret.degerlendir` depodan
ayrıldığı için bütçe mantığı saf nesnelerle sınanabilir; SQLite'ı da
işin içine katan tek test en sonda.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from finans_ajani.alan.butce.butce_kalemi import (
    UYARI_ORANI,
    ButceKalemi,
    ButceSeviyesi,
)
from finans_ajani.alan.butce.donem import Donem, DonemTuru
from finans_ajani.alan.deger_nesneleri.guven_skoru import GuvenSkoru
from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.deger_nesneleri.para import Para
from finans_ajani.alan.kurallar.belirtim import (
    AciklamaIcerir,
    BelirtimUygulanamaz,
    KategoriEsittir,
    KategoriIcinde,
    KendiHesabina,
    TutarAraliginda,
)
from finans_ajani.alan.varliklar.islem import Islem
from finans_ajani.altyapi.butce.butce_okuyucu import (
    ButceYapilandirmaHatasi,
    butce_oku,
)
from finans_ajani.uygulama.kullanim_durumlari.butce_raporu_uret import (
    DonemHatasi,
    ButceRaporuUret,
    donemi_coz,
)

MART = Donem.ay(2026, 3)


def islem(
    aciklama: str = "MIGROS",
    kurus: int = 10_000,
    kategori: KategoriKodu | None = KategoriKodu.MARKET,
    yon: IslemYonu = IslemYonu.BORC,
    gun: int = 10,
    karsi_taraf: str | None = None,
) -> Islem:
    return Islem(
        islem_anahtari=f"a{aciklama}{gun}{kurus}",
        grup_anahtari="g",
        ordinal=1,
        hesap_id="ev",
        tarih=date(2026, 3, gun),
        aciklama=aciklama,
        tutar=Para(kurus),
        yon=yon,
        anahtar_surumu="2",
        karsi_taraf=karsi_taraf,
        kategori=kategori,
        guven=GuvenSkoru(0.9) if kategori else None,
    )


def rapor_uret(islemler, kalemler=(), kendi=None, donem=MART):
    return ButceRaporuUret(
        depo=None, kalemler=kalemler, kendi_hesabi=kendi
    ).degerlendir(islemler, donem, "ev")


class TestDonem:
    def test_ay_sonu_dogru_hesaplanir(self):
        assert Donem.ay(2026, 2).bitis == date(2026, 2, 28)
        assert Donem.ay(2024, 2).bitis == date(2024, 2, 29)

    def test_aralik_iki_ucu_de_dahildir(self):
        """Kapalı aralık: raporda '01.03 - 31.03' yazıp 31'i dışarıda
        bırakmak, fark edilmesi en zor hatalardandır."""
        assert MART.icerir(date(2026, 3, 1))
        assert MART.icerir(date(2026, 3, 31))
        assert not MART.icerir(date(2026, 4, 1))

    def test_hafta_pazartesi_baslar(self):
        hafta = Donem.haftayi_iceren(date(2026, 3, 18))  # çarşamba
        assert hafta.baslangic.weekday() == 0
        assert hafta.gun_sayisi == 7
        assert hafta.icerir(date(2026, 3, 18))

    def test_ters_aralik_reddedilir(self):
        with pytest.raises(ValueError, match="dönem sonu"):
            Donem(date(2026, 3, 10), date(2026, 3, 1), "x", DonemTuru.AYLIK)

    @pytest.mark.parametrize(
        "metin, beklenen_etiket",
        [("2026-03", "2026-03"), ("2026-H12", "2026-H12"), ("bu-ay", "2026-03")],
    )
    def test_donem_metni_cozulur(self, metin, beklenen_etiket):
        assert donemi_coz(metin, date(2026, 3, 18)).etiket == beklenen_etiket

    @pytest.mark.parametrize(
        "bozuk",
        ["saçma", "2026", "2026-13", "2026-00", "2026-H99", "2026-H0",
         "abcd-ef", "-", "2026-H", "H12"],
    )
    def test_anlasilmayan_donem_temiz_hata_verir(self, bozuk):
        """Yanlış yazılmış bir seçenek YIĞIN İZİ ile karşılanmamalı.

        Doğrulama eklenmeden önce `donemi_coz` ham `split`/`int`
        çağırıyordu; 'saçma' girdisi kullanıcıya Python yığın izi
        gösteriyordu. Yığın izi, kullanıcının neyi yanlış yazdığını
        anlatmaz; bu yüzden artık `DonemHatasi` fırlatılıyor ve CLI onu
        tek satırlık iletiye çeviriyor.
        """
        with pytest.raises(DonemHatasi):
            donemi_coz(bozuk, date(2026, 3, 18))

    def test_hata_iletisi_gecerli_bicimleri_sayar(self):
        """İleti, ne yazılması gerektiğini SÖYLEMELİ."""
        with pytest.raises(DonemHatasi) as yakalanan:
            donemi_coz("saçma", date(2026, 3, 18))
        ileti = str(yakalanan.value)
        for bicim in ("2026-03", "2026-H12", "bu-ay", "bu-hafta"):
            assert bicim in ileti, f"ileti '{bicim}' biçimini söylemiyor"

    def test_olmayan_53uncu_hafta_reddedilir(self):
        """Her yılda 53. hafta YOKTUR; takvim söyler, biz uydurmayız.

        2025'te 53. hafta yok, 2026'da VAR (28.12.2026). Bu yüzden
        sayıyı 1-53 aralığında görmek yetmez; yılı da takvime sormak
        gerekir.
        """
        with pytest.raises(DonemHatasi):
            donemi_coz("2025-H53", date(2026, 3, 18))

    def test_var_olan_53uncu_hafta_kabul_edilir(self):
        assert donemi_coz("2026-H53", date(2026, 3, 18)).etiket == "2026-H53"

    def test_bos_metin_varsayilana_duser(self):
        """Boş/None girdi hata DEĞİL: 'bu-ay' demektir (mevcut davranış)."""
        assert donemi_coz("", date(2026, 3, 18)).etiket == "2026-03"
        assert donemi_coz(None, date(2026, 3, 18)).etiket == "2026-03"

    def test_gecerli_hafta_cozulur(self):
        donem = donemi_coz("2026-H12", date(2026, 3, 18))
        assert donem.baslangic == date(2026, 3, 16)


class TestKapsamBelirtimi:
    """Kapsamın Belirtim olmasının kazancı: motor değişmeden kural değişir."""

    def test_kategori_kalemi_yalnizca_kendi_kategorisini_toplar(self):
        kalem = ButceKalemi("Market", KategoriEsittir(KategoriKodu.MARKET),
                            Para(300_000))
        rapor = rapor_uret(
            [islem(kurus=10_000),
             islem("LOKANTA", 5_000, KategoriKodu.YEMEK)],
            kalemler=(kalem,),
        )
        assert rapor.butceler[0].harcanan == Para(10_000)
        assert rapor.butceler[0].islem_sayisi == 1

    def test_bilesik_kapsam_haric_tutma_yapar(self):
        """"EGLENCE ama abonelikler hariç" — kod değil, veri değişikliği."""
        kapsam = KategoriEsittir(KategoriKodu.EGLENCE) & ~AciklamaIcerir(
            "abonelik"
        )
        kalem = ButceKalemi("Eğlence", kapsam, Para(100_000))
        rapor = rapor_uret(
            [islem("SINEMA", 8_000, KategoriKodu.EGLENCE),
             islem("MUZIK ABONELIK", 3_000, KategoriKodu.EGLENCE)],
            kalemler=(kalem,),
        )
        assert rapor.butceler[0].harcanan == Para(8_000)

    def test_coklu_kategori_kapsami(self):
        kalem = ButceKalemi(
            "Zorunlu",
            KategoriIcinde([KategoriKodu.KIRA, KategoriKodu.FATURA]),
            Para(900_000),
        )
        rapor = rapor_uret(
            [islem("KIRA", 500_000, KategoriKodu.KIRA),
             islem("FATURA", 30_000, KategoriKodu.FATURA),
             islem("MIGROS", 10_000, KategoriKodu.MARKET)],
            kalemler=(kalem,),
        )
        assert rapor.butceler[0].harcanan == Para(530_000)

    def test_tutar_araligi_yapragi_islem_uzerinde_calisir(self):
        """REGRESYON: yaprak `tutar_kurus` okuyor, Islem'de o ad yoktu.

        Sonuç sessiz bir sıfırdı: 'Büyük harcamalar' bütçesi hiçbir işlemi
        yakalamıyor ama hata da vermiyordu.
        """
        kalem = ButceKalemi("Büyük", TutarAraliginda(alt=50_000), Para(500_000))
        rapor = rapor_uret(
            [islem("BUYUK", 60_000), islem("KUCUK", 1_000)],
            kalemler=(kalem,),
        )
        assert rapor.butceler[0].harcanan == Para(60_000)

    def test_zorunlu_alan_eksikse_sessizce_gecilmez(self):
        class Yarim:
            kategori = None

        with pytest.raises(BelirtimUygulanamaz, match="tutar_kurus"):
            TutarAraliginda(alt=1).saglar(Yarim())


class TestSeviye:
    @pytest.mark.parametrize(
        "harcanan, beklenen",
        [
            (10_000, ButceSeviyesi.IYI),
            (80_000, ButceSeviyesi.UYARI),
            (100_000, ButceSeviyesi.UYARI),
            (100_001, ButceSeviyesi.ASILDI),
        ],
    )
    def test_esikler(self, harcanan, beklenen):
        kalem = ButceKalemi("K", KategoriEsittir(KategoriKodu.MARKET),
                            Para(100_000))
        rapor = rapor_uret([islem(kurus=harcanan)], kalemler=(kalem,))
        assert rapor.butceler[0].seviye is beklenen

    def test_limitin_tam_ustunde_asilmis_sayilmaz(self):
        """Sınır değeri: limit kadar harcamak aşmak DEĞİLDİR."""
        kalem = ButceKalemi("K", KategoriEsittir(KategoriKodu.MARKET),
                            Para(100_000))
        rapor = rapor_uret([islem(kurus=100_000)], kalemler=(kalem,))
        assert not rapor.butceler[0].asildi_mi
        assert rapor.butceler[0].kalan_kurus == 0

    def test_uyari_orani_makul(self):
        assert 0.5 < UYARI_ORANI < 1.0

    def test_asimda_kalan_negatiftir(self):
        kalem = ButceKalemi("K", KategoriEsittir(KategoriKodu.MARKET),
                            Para(10_000))
        rapor = rapor_uret([islem(kurus=25_000)], kalemler=(kalem,))
        assert rapor.butceler[0].kalan_kurus == -15_000


class TestRaporDurustlugu:
    """Rapor bilmediğini bildiği gibi göstermez."""

    def test_siniflandirilmamis_gider_ayri_tutulur(self):
        rapor = rapor_uret(
            [islem(kurus=10_000),
             islem("BILINMEYEN", 4_000, kategori=None)]
        )
        assert rapor.gider == Para(10_000)
        assert rapor.bilinmeyen_gider == Para(4_000)
        assert rapor.bilinmeyen_adet == 1
        # DIGER'e karıştırılmamalı
        assert all(s.kategori is not KategoriKodu.DIGER
                   for s in rapor.kategoriler)

    def test_kapsam_orani_bildirilir(self):
        rapor = rapor_uret(
            [islem(kurus=9_000), islem("X", 1_000, kategori=None)]
        )
        assert rapor.kapsam == pytest.approx(0.9)

    def test_gelir_gidere_karismaz(self):
        rapor = rapor_uret(
            [islem(kurus=10_000),
             islem("MAAS", 500_000, KategoriKodu.GELIR, IslemYonu.ALACAK)]
        )
        assert rapor.gider == Para(10_000)
        assert rapor.gelir == Para(500_000)
        assert rapor.net_kurus == 490_000

    def test_transfer_gider_sayilmaz(self):
        """Para yer değiştirir, yok olmaz."""
        rapor = rapor_uret(
            [islem(kurus=10_000),
             islem("EFT", 200_000, KategoriKodu.TRANSFER)]
        )
        assert rapor.gider == Para(10_000)

    def test_bos_donem_cokmez(self):
        rapor = rapor_uret([])
        assert rapor.islem_sayisi == 0
        assert rapor.gider == Para(0)
        assert rapor.kapsam == 1.0


class TestKendiHesabinaTransfer:
    """Gerçek dekont bulgusu: 4 giden havalenin 2'si kendi hesabına."""

    kendi = KendiHesabina(
        ibanlar=["TR33 0006 1005 1978 6457 8413 26"],
        adlar=["Ahmet Baran Uçar"],
    )

    def test_kendi_hesabina_giden_giderden_dusulur(self):
        rapor = rapor_uret(
            [islem(kurus=10_000),
             islem("FAST GONDERIM", 199_200, KategoriKodu.TRANSFER,
                   karsi_taraf="AHMET BARAN UCAR")],
            kendi=self.kendi,
        )
        assert rapor.gider == Para(10_000)
        assert rapor.kendi_transferi == Para(199_200)
        assert rapor.kendi_transferi_adet == 1

    def test_baskasina_giden_kendi_sayilmaz(self):
        rapor = rapor_uret(
            [islem("FAST", 50_000, KategoriKodu.TRANSFER,
                   karsi_taraf="MEHMET SAIT CELIK")],
            kendi=self.kendi,
        )
        assert rapor.kendi_transferi_adet == 0

    def test_iban_aciklamada_gecse_de_yakalanir(self):
        rapor = rapor_uret(
            [islem("EFT TR330006100519786457841326", 50_000,
                   KategoriKodu.TRANSFER)],
            kendi=self.kendi,
        )
        assert rapor.kendi_transferi_adet == 1

    def test_profil_yoksa_ayiklama_yapilmaz(self):
        """Sessizce sıfır varsaymaz; rapor bunu kullanıcıya söyler."""
        rapor = rapor_uret(
            [islem("FAST", 50_000, KategoriKodu.TRANSFER,
                   karsi_taraf="AHMET BARAN UCAR")],
            kendi=None,
        )
        assert rapor.kendi_transferi_adet == 0

    def test_turkce_yazim_farki_engel_degildir(self):
        """'Uçar' / 'UCAR' aynı kişidir (katlama)."""
        rapor = rapor_uret(
            [islem("X", 1_000, KategoriKodu.TRANSFER,
                   karsi_taraf="ahmet baran uçar")],
            kendi=self.kendi,
        )
        assert rapor.kendi_transferi_adet == 1


class TestDonemTuruAyrimi:
    def test_haftalik_kalem_aylik_raporda_olculmez(self):
        """Haftalık limiti aylık toplamla karşılaştırmak dört kat aşım
        gösterirdi."""
        haftalik = ButceKalemi(
            "Haftalık market", KategoriEsittir(KategoriKodu.MARKET),
            Para(90_000), DonemTuru.HAFTALIK,
        )
        rapor = rapor_uret([islem(kurus=200_000)], kalemler=(haftalik,))
        assert rapor.butceler == ()

    def test_haftalik_kalem_haftalik_raporda_olculur(self):
        haftalik = ButceKalemi(
            "Haftalık market", KategoriEsittir(KategoriKodu.MARKET),
            Para(90_000), DonemTuru.HAFTALIK,
        )
        hafta = Donem.haftayi_iceren(date(2026, 3, 10))
        rapor = rapor_uret([islem(kurus=50_000)], kalemler=(haftalik,),
                           donem=hafta)
        assert len(rapor.butceler) == 1


class TestButceDosyasi:
    def test_gercek_butce_dosyasi_okunur(self):
        kalemler = butce_oku(Path("veri/butce.json"))
        assert len(kalemler) >= 5
        assert all(k.limit.kurus > 0 for k in kalemler)
        assert {k.tur for k in kalemler} == {DonemTuru.AYLIK,
                                             DonemTuru.HAFTALIK}

    def test_olmayan_dosya_bos_doner(self, tmp_path):
        """Bütçe tanımlamamak hata değildir."""
        assert butce_oku(tmp_path / "yok.json") == ()

    @pytest.mark.parametrize(
        "icerik, parca",
        [
            ('{"kalemler": [{"ad": "x", "limit_tl": 10, '
             '"kapsam": {"tur": "kategori_esittir", "deger": "UYDURMA"}}]}',
             "bilinmeyen kategori"),
            ('{"kalemler": [{"ad": "x", "limit_tl": 10}]}', "okunamadı"),
            ('{"kalemler": [{"ad": "x", "limit_tl": 0, '
             '"kapsam": {"tur": "kategori_esittir", "deger": "MARKET"}}]}',
             "okunamadı"),
            ("bozuk json", "okunamadı"),
        ],
    )
    def test_bozuk_dosya_anlasilir_hata_verir(self, tmp_path, icerik, parca):
        yol = tmp_path / "butce.json"
        yol.write_text(icerik, encoding="utf-8")
        with pytest.raises(ButceYapilandirmaHatasi, match=parca):
            butce_oku(yol)

    def test_kalem_adi_hatada_gecer(self, tmp_path):
        yol = tmp_path / "butce.json"
        yol.write_text(
            '{"kalemler": [{"ad": "Market bütçem", "limit_tl": "abc", '
            '"kapsam": {"tur": "kategori_esittir", "deger": "MARKET"}}]}',
            encoding="utf-8",
        )
        with pytest.raises(ButceYapilandirmaHatasi, match="Market bütçem"):
            butce_oku(yol)


class TestDepoylaUctanUca:
    def test_rapor_veritabanindan_okur(self, konteyner, ornek_veri):
        konteyner.ice_aktar.calistir(
            ornek_veri / "vakif_2026_03.csv", hesap_id="ev"
        )
        konteyner.siniflandir.calistir()
        rapor = konteyner.butce_raporu.calistir(MART, "ev")
        assert rapor.islem_sayisi > 0
        assert rapor.gider.kurus > 0
        assert sum(s.toplam.kurus for s in rapor.kategoriler) == rapor.gider.kurus

    def test_donem_disindaki_islem_rapora_girmez(self, konteyner, ornek_veri):
        konteyner.ice_aktar.calistir(
            ornek_veri / "vakif_2026_02_03.csv", hesap_id="ev"
        )
        mart = konteyner.butce_raporu.calistir(Donem.ay(2026, 3), "ev")
        subat = konteyner.butce_raporu.calistir(Donem.ay(2026, 2), "ev")
        assert mart.islem_sayisi and subat.islem_sayisi
        tumu = konteyner.islem_deposu.tumu()
        assert mart.islem_sayisi + subat.islem_sayisi <= len(tumu)
