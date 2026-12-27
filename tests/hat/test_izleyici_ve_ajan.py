"""İşleme hattı: dosya izleme (Observer) ve Facade (İster 3).

Hocanın istediği ayrımın kanıtı burada: izleyici testleri veritabanına
HİÇ dokunmaz, Facade testleri ise izleyiciyi hiç çalıştırmaz. Adımlar
birleştirilmiş olsaydı ikisi de yazılamazdı.

Zaman SabitSaat'ten gelir; hiçbir test gerçek zamanda beklemez.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest

from finans_ajani.altyapi.sistem_saati import SabitSaat
from finans_ajani.arayuz.izleyici.klasor_izleyici import KlasorIzleyici
from finans_ajani.alan.butce.donem import Donem
from finans_ajani.uygulama.portlar.izleyici import (
    DosyaOlayi,
    OlayDinleyicisi,
    OlayTuru,
)

BASLANGIC = datetime(2026, 3, 20, 12, 0, 0)


class Kaydeden:
    """Test gözlemcisi: gördüğü olayları saklar."""

    def __init__(self) -> None:
        self.olaylar: list[DosyaOlayi] = []
        self.hatalar: list[tuple[str, str]] = []

    def dosya_hazir(self, olay: DosyaOlayi) -> None:
        self.olaylar.append(olay)

    def hata_oldu(self, olay: DosyaOlayi, hata: Exception) -> None:
        self.hatalar.append((olay.yol.name, str(hata)))

    @property
    def adlar(self) -> list[str]:
        return [o.yol.name for o in self.olaylar]


class Patlayan:
    """Patlayan gözlemci: diğerlerini susturmamalı."""

    def __init__(self) -> None:
        self.cagrildi = 0

    def dosya_hazir(self, olay: DosyaOlayi) -> None:
        self.cagrildi += 1
        raise RuntimeError("bu dinleyici bozuk")

    def hata_oldu(self, olay: DosyaOlayi, hata: Exception) -> None:
        pass


@pytest.fixture
def saat() -> SabitSaat:
    """SabitSaat'in kendi `ilerlet(seconds=...)` metodu kullanılır."""
    return SabitSaat(BASLANGIC)


@pytest.fixture
def klasor(tmp_path) -> Path:
    hedef = tmp_path / "gelen"
    hedef.mkdir()
    return hedef


def yaz(klasor: Path, ad: str, icerik: str = "a,b\n1,2\n") -> Path:
    yol = klasor / ad
    yol.write_text(icerik, encoding="utf-8")
    return yol


class TestObserver:
    def test_dinleyici_portu_gerceklesir(self):
        assert isinstance(Kaydeden(), OlayDinleyicisi)

    def test_abone_ol_ve_birak(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat)
        dinleyici = Kaydeden()
        izleyici.abone_ol(dinleyici)
        assert izleyici.dinleyici_sayisi == 1
        izleyici.abone_ol(dinleyici)  # ikinci kez eklenmez
        assert izleyici.dinleyici_sayisi == 1
        izleyici.aboneligi_birak(dinleyici)
        assert izleyici.dinleyici_sayisi == 0

    def test_birden_cok_dinleyici_ayni_olayi_alir(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        a, b = Kaydeden(), Kaydeden()
        izleyici.abone_ol(a)
        izleyici.abone_ol(b)
        yaz(klasor, "x.csv")
        izleyici.tara()
        assert a.adlar == b.adlar == ["x.csv"]

    def test_patlayan_dinleyici_digerlerini_susturmaz(self, klasor, saat):
        """Observer'ın can alıcı özelliği."""
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        patlayan, saglam = Patlayan(), Kaydeden()
        izleyici.abone_ol(patlayan)
        izleyici.abone_ol(saglam)
        yaz(klasor, "x.csv")
        izleyici.tara()
        assert patlayan.cagrildi == 1
        assert saglam.adlar == ["x.csv"]

    def test_patlayan_dinleyiciye_hata_bildirilir(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        kaydeden = Kaydeden()

        class YarimPatlayan(Kaydeden):
            def dosya_hazir(self, olay):
                raise RuntimeError("bozuk")

        yarim = YarimPatlayan()
        izleyici.abone_ol(yarim)
        izleyici.abone_ol(kaydeden)
        yaz(klasor, "x.csv")
        izleyici.tara()
        assert yarim.hatalar and "bozuk" in yarim.hatalar[0][1]


class TestDurulma:
    """Yarım yazılmış dosya okunmamalı — izleyicinin asıl zorluğu."""

    def test_buyuyen_dosya_hazir_sayilmaz(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=2)
        dinleyici = Kaydeden()
        izleyici.abone_ol(dinleyici)

        yaz(klasor, "buyuyen.csv", "ilk")
        assert izleyici.tara() == []       # ilk görülme
        saat.ilerlet(seconds=3)
        yaz(klasor, "buyuyen.csv", "ilk + daha fazla")  # hâlâ yazılıyor
        assert izleyici.tara() == []       # boyut değişti, saat sıfırlandı
        saat.ilerlet(seconds=3)
        assert len(izleyici.tara()) == 1   # durdu, artık hazır
        assert dinleyici.adlar == ["buyuyen.csv"]

    def test_durulma_suresi_dolmadan_bildirilmez(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=5)
        yaz(klasor, "x.csv")
        izleyici.tara()
        saat.ilerlet(seconds=4)
        assert izleyici.tara() == []
        saat.ilerlet(seconds=2)
        assert len(izleyici.tara()) == 1

    def test_bos_dosya_hazir_sayilmaz(self, klasor, saat):
        """0 bayt: yazılmaya başlanmamış olabilir."""
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        yaz(klasor, "bos.csv", "")
        assert izleyici.tara() == []

    def test_durulma_sifirsa_ilk_gorusta_hazirdir(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        yaz(klasor, "x.csv")
        assert len(izleyici.tara()) == 1


class TestTarama:
    def test_ayni_dosya_iki_kez_bildirilmez(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        yaz(klasor, "x.csv")
        assert len(izleyici.tara()) == 1
        saat.ilerlet(seconds=60)
        assert izleyici.tara() == []

    def test_degisen_dosya_degisti_olarak_bildirilir(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        yaz(klasor, "x.csv", "ilk")
        assert izleyici.tara()[0].tur is OlayTuru.GELDI
        yaz(klasor, "x.csv", "degisti, daha uzun")
        assert izleyici.tara()[0].tur is OlayTuru.DEGISTI

    def test_silinip_geri_gelen_dosya_yeniden_GELDI_olur(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        yol = yaz(klasor, "x.csv", "ilk")
        izleyici.tara()
        yol.unlink()
        izleyici.tara()
        yaz(klasor, "x.csv", "yeni icerik")
        assert izleyici.tara()[0].tur is OlayTuru.GELDI

    def test_desen_disindaki_dosya_gormezden_gelinir(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        yaz(klasor, "notlar.txt")
        yaz(klasor, "ekstre.csv")
        assert [o.yol.name for o in izleyici.tara()] == ["ekstre.csv"]

    def test_pdf_de_izlenir(self, klasor, saat):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        (klasor / "e.pdf").write_bytes(b"%PDF-1.4 sahte ama dosya var")
        assert len(izleyici.tara()) == 1

    def test_olmayan_klasor_coktrmez(self, tmp_path, saat):
        izleyici = KlasorIzleyici(tmp_path / "yok", saat)
        assert izleyici.tara() == []

    def test_mevcut_dosyalar_isaretlenebilir(self, klasor, saat):
        """İlk çalıştırmada klasördeki 50 eski ekstre işlenmemeli."""
        yaz(klasor, "eski1.csv")
        yaz(klasor, "eski2.csv")
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        assert izleyici.bilinen_dosyalari_isaretle() == 2
        assert izleyici.tara() == []
        yaz(klasor, "yeni.csv")
        assert [o.yol.name for o in izleyici.tara()] == ["yeni.csv"]


class TestFacade:
    """Facade adımları SIRALAR, birleştirmez."""

    def test_dosya_hattan_gecer(self, konteyner, ornek_veri):
        sonuc = konteyner.ajan.dosyayi_isle(
            ornek_veri / "vakif_2026_03.csv", hesap_id="ev"
        )
        assert sonuc.basarili
        assert sonuc.ice_aktarma.eklenen > 0
        assert sonuc.siniflandirma is not None
        assert sonuc.rapor is not None

    def test_tekrar_eden_dosya_ucuzdur(self, konteyner, ornek_veri):
        """İdempotentliğin görünür kazancı: ikinci kez sınıflandırma yok."""
        yol = ornek_veri / "vakif_2026_03.csv"
        konteyner.ajan.dosyayi_isle(yol, hesap_id="ev")
        ikinci = konteyner.ajan.dosyayi_isle(yol, hesap_id="ev")
        assert ikinci.ice_aktarma.eklenen == 0
        assert ikinci.siniflandirma is None

    def test_taninmayan_dosya_hatayi_yutmaz_ama_coktrmez(
        self, konteyner, tmp_path
    ):
        yol = tmp_path / "bilinmeyen.csv"
        yol.write_text("bu hicbir profile uymuyor\n", encoding="utf-8")
        sonuc = konteyner.ajan.dosyayi_isle(yol)
        assert not sonuc.basarili
        # Mesaj, istisnadan da içe aktarma raporundan da gelebilir;
        # çağıran bunu bilmek zorunda değil.
        assert "ekstre biçimi tanınmadı" in sonuc.mesaj

    def test_gecmis_tutulur(self, konteyner, ornek_veri):
        konteyner.ajan.dosyayi_isle(ornek_veri / "vakif_2026_03.csv")
        konteyner.ajan.dosyayi_isle(ornek_veri / "is_2026_03.csv")
        assert len(konteyner.ajan.gecmis.sonuclar) == 2


    def test_ice_aktarma_sonucu_donemi_tasir(self, konteyner, ornek_veri):
        """Rapor adımının dönemi bilebilmesi için gereken bilgi."""
        sonuc = konteyner.ajan.dosyayi_isle(
            ornek_veri / "vakif_2026_03.csv", hesap_id="ev"
        )
        ice = sonuc.ice_aktarma
        assert ice.donem_baslangic is not None
        assert ice.donem_bitis is not None
        assert ice.donem_baslangic.month == 3
        assert ice.donem_bitis.month == 3

    def test_rapor_islenen_donemi_kapsar_bugunu_degil(
        self, konteyner, ornek_veri
    ):
        """Hat, işlediği ayı raporlar; takvimdeki bugünü değil.

        Bu test bir kusuru sabitliyor: rapor `Donem.ayi_iceren(bugün)`
        ile üretilirken Mart ekstresi düşürüldüğünde Aralık raporu
        çıkıyordu — her seferinde "0,00 TL, 0 bütçe aşıldı". Hattın son
        adımı böylece hiçbir şey anlatmıyordu.
        """
        sonuc = konteyner.ajan.dosyayi_isle(
            ornek_veri / "vakif_2026_03.csv", hesap_id="ev"
        )
        rapor = sonuc.rapor
        assert rapor is not None
        assert rapor.donem.baslangic.month == 3
        assert rapor.donem.baslangic.year == 2026
        # Ekstrede gider var; rapor onu görmeli.
        assert rapor.gider.kurus > 0
        assert rapor.islem_sayisi > 0

    def test_baska_ayin_raporu_bostur(self, konteyner, ornek_veri):
        """Yukarıdaki testin neden gerektiğini gösterir.

        Ekstrenin kapsamadığı bir ay istendiğinde rapor gerçekten boştur.
        Eski davranış (her zaman içinde bulunulan ayı raporlamak) bu yüzden
        sessizce YANLIŞ değil, sessizce BOŞ veriyordu — hattın son adımı
        hiçbir şey anlatmıyordu.

        Ay açıkça yazılır; `bugün` kullanılsaydı test duvardaki takvime
        bağlı olur, Mart 2026'da kendiliğinden geçerdi.
        """
        konteyner.ajan.dosyayi_isle(
            ornek_veri / "vakif_2026_03.csv", hesap_id="ev"
        )
        bos = konteyner.butce_raporu.calistir(Donem.ay(2026, 12), "ev")
        assert bos.islem_sayisi == 0
        assert bos.gider.kurus == 0

    def test_ajan_dinleyici_portunu_gerceklestirir(self, konteyner):
        assert isinstance(konteyner.ajan, OlayDinleyicisi)


class TestIzleyiciVeAjanBirlikte:
    """Uçtan uca: klasöre dosya düşer, hat kendiliğinden çalışır."""

    def test_klasore_dusen_ekstre_islenir(
        self, konteyner, ornek_veri, klasor, saat
    ):
        izleyici = KlasorIzleyici(klasor, saat, durulma_sn=0)
        izleyici.abone_ol(konteyner.ajan)

        hedef = klasor / "vakif_2026_03.csv"
        hedef.write_bytes((ornek_veri / "vakif_2026_03.csv").read_bytes())
        izleyici.tara()

        sonuclar = konteyner.ajan.gecmis.sonuclar
        assert len(sonuclar) == 1
        assert sonuclar[0].basarili
        assert konteyner.islem_deposu.tumu()

    def test_izleyici_ajani_tanimaz(self, klasor, saat):
        """Bağımlılık yönü: izleyici porta bakar, somut ajana değil."""
        import inspect

        from finans_ajani.arayuz.izleyici import klasor_izleyici

        kaynak = inspect.getsource(klasor_izleyici)
        assert "FinansAjani" not in kaynak
        assert "ajan" not in kaynak.lower().replace("finans_ajani", "")
