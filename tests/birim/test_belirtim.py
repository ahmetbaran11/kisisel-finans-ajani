"""Specification + Composite kalıplarının testleri."""
from __future__ import annotations

import pytest

from finans_ajani.alan.kurallar.belirtim import (
    BelirtimUygulanamaz,
    AciklamaEslesir,
    AciklamaIcerir,
    Degil,
    Dogru,
    KanalEsittir,
    KarsiTarafIcerir,
    TutarAraliginda,
    Ve,
    Veya,
    YonEsittir,
)
from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu

from tests.sozlesme.fiksturler import istek


class TestYapraklar:
    def test_aciklama_icerir_buyuk_kucuk_harf_duyarsiz(self):
        assert AciklamaIcerir("migros").saglar(istek("MIGROS MMM 12:35"))
        assert AciklamaIcerir("MIGROS").saglar(istek("migros mmm"))

    def test_aciklama_icerir_turkce_harfleri_katlar(self):
        assert AciklamaIcerir("sok market").saglar(istek("ŞOK MARKET KADIKOY"))
        assert AciklamaIcerir("dogalgaz").saglar(istek("İGDAŞ DOĞALGAZ"))

    def test_bos_parca_reddedilir(self):
        with pytest.raises(ValueError):
            AciklamaIcerir("   ")

    def test_duzenli_ifade_eslesmesi(self):
        assert AciklamaEslesir(r"\bkira\b").saglar(istek("EV KIRASI ODEME"))  is False
        assert AciklamaEslesir(r"\bkira\b").saglar(istek("KIRA ODEMESI"))

    def test_gecersiz_duzenli_ifade_reddedilir(self):
        with pytest.raises(ValueError):
            AciklamaEslesir("[a-")

    def test_tutar_araligi_kapalidir(self):
        belirtim = TutarAraliginda(1000, 2000)
        assert belirtim.saglar(istek("X", 1000))
        assert belirtim.saglar(istek("X", 2000))
        assert not belirtim.saglar(istek("X", 999))
        assert not belirtim.saglar(istek("X", 2001))

    def test_tutar_araligi_tek_yonlu_olabilir(self):
        assert TutarAraliginda(alt=1000).saglar(istek("X", 999_999))
        assert TutarAraliginda(ust=1000).saglar(istek("X", 0))

    def test_ters_aralik_reddedilir(self):
        with pytest.raises(ValueError):
            TutarAraliginda(2000, 1000)

    def test_yon_ve_kanal(self):
        a = istek("X", kanal="EFT", yon=IslemYonu.ALACAK)
        assert YonEsittir("ALACAK").saglar(a)
        assert not YonEsittir("BORC").saglar(a)
        assert KanalEsittir("eft").saglar(a)

    def test_karsi_taraf(self):
        a = istek("X", karsi_taraf="AYŞE YILMAZ")
        assert KarsiTarafIcerir("ayse").saglar(a)
        assert not KarsiTarafIcerir("mehmet").saglar(a)

    def test_istege_bagli_alan_eksikse_false_doner(self):
        """Açıklama ve kanal İSTEĞE BAĞLIDIR; yokluğu 'sağlamadı' demektir."""
        class Bos:
            pass

        assert not AciklamaIcerir("x").saglar(Bos())
        assert not KanalEsittir("eft").saglar(Bos())

    def test_zorunlu_alan_eksikse_sessizce_gecilmez(self):
        """Tutar hiçbir nesnede isteğe bağlı değildir.

        REGRESYON: `TutarAraliginda` eksik alanda False dönüyordu. Yaprak
        hem SiniflandirmaIstegi (tutar_kurus) hem Islem üzerinde çalışır,
        ama Islem'de o ad YOKTU — yaprak hiçbir işlemi yakalamıyor, hata
        da vermiyordu. 'Büyük harcamalar' bütçesi sessizce 0,00 TL
        gösteriyordu. Artık Islem'de de `tutar_kurus` var ve alan gerçekten
        eksikse yaprak susmuyor.
        """
        class Bos:
            pass

        with pytest.raises(BelirtimUygulanamaz, match="tutar_kurus"):
            TutarAraliginda(1, 2).saglar(Bos())


class TestCompositeDugumleri:
    def test_ve_veya_degil(self):
        market = AciklamaIcerir("migros")
        buyuk = TutarAraliginda(alt=10000)
        a = istek("MIGROS MMM", 45000)

        assert Ve(market, buyuk).saglar(a)
        assert not Ve(market, TutarAraliginda(ust=100)).saglar(a)
        assert Veya(AciklamaIcerir("yok"), market).saglar(a)
        assert Degil(AciklamaIcerir("yok")).saglar(a)

    def test_operatorlerle_birlestirme(self):
        a = istek("MIGROS MMM", 45000)
        birlesik = (AciklamaIcerir("migros") | AciklamaIcerir("a101")) & ~KanalEsittir("eft")
        assert birlesik.saglar(a)

    def test_ic_ice_agac(self):
        """Composite: ağaç ile yaprak aynı arayüzü sunar."""
        agac = Ve(
            Veya(AciklamaIcerir("migros"), AciklamaIcerir("a101")),
            Degil(Veya(KanalEsittir("eft"), YonEsittir("ALACAK"))),
            TutarAraliginda(alt=1000),
        )
        assert agac.saglar(istek("A101 MAGAZA", 2500))
        assert not agac.saglar(istek("A101 MAGAZA", 2500, kanal="EFT"))
        assert not agac.saglar(istek("A101 MAGAZA", 500))

    def test_metin_insanca_okunur(self):
        agac = Ve(AciklamaIcerir("migros"), TutarAraliginda(alt=1000))
        metin = agac.metin()
        assert "VE" in metin and "migros" in metin

    def test_bos_bilesik_reddedilir(self):
        with pytest.raises(ValueError):
            Ve()
        with pytest.raises(ValueError):
            Veya()

    def test_dogru_notr_elemandir(self):
        assert Dogru().saglar(istek("herhangi"))
