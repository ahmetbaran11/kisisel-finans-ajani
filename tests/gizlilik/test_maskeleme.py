"""İster 4 — "LLM'e gönderilen veride kişisel bilgiler maskelenir".

Bu dosyanın iddiası tek cümleyle: MASKELENMEMİŞ VERİ MODELE ULAŞMAZ.
İddiayı iki yönden sınarız:
  * maskeleyiciyi doğrudan (desen testleri, alan kapsamı, fail-closed),
  * dekoratörü uçtan uca, modele giden istemi KAYDEDEN bir casus istemciyle.
"""
from __future__ import annotations

import dataclasses
import re
from datetime import date

import pytest

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.altyapi.gizlilik.desen_maskeleyici import (
    DesenMaskeleyici,
    esnek_desen,
)
from finans_ajani.altyapi.llm.sahte_istemci import SahteLlmIstemcisi
from finans_ajani.altyapi.siniflandirici.kural_tabanli import (
    KuralTabanliSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.llm import LlmSiniflandirici
from finans_ajani.altyapi.siniflandirici.maskeleyen import (
    MaskeleyenSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.varsayilan import (
    VarsayilanSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.zincir import ZincirSiniflandirici
from finans_ajani.uygulama.portlar.maskeleyici import (
    MaskelemeHatasi,
    Maskeleyici,
)
from finans_ajani.uygulama.portlar.siniflandirici import SiniflandirmaIstegi

IBAN = "TR330006100519786457841326"
TELEFON = "0532 111 22 33"


def istek(aciklama: str, **ekstra) -> SiniflandirmaIstegi:
    return SiniflandirmaIstegi(
        islem_id=ekstra.pop("islem_id", "gizli-1"),
        tarih=date(2026, 3, 18),
        aciklama=aciklama,
        tutar_kurus=ekstra.pop("tutar_kurus", 50_000),
        yon=IslemYonu.BORC,
        kategori_sozlugu=KategoriKodu.tum_kodlar(),
        **ekstra,
    )


class CasusIstemci:
    """Modele giden istemleri kaydeder. Gizlilik iddiasının kanıtı budur."""

    def __init__(self) -> None:
        self.istemler: list[str] = []
        self._ic = SahteLlmIstemcisi()

    @property
    def model_adi(self) -> str:
        return "casus"

    def uret(self, istem: str, sure_butcesi_sn: float) -> str:
        self.istemler.append(istem)
        return self._ic.uret(istem, sure_butcesi_sn)


# --- maskeleyicinin kendisi --------------------------------------------

class TestDesenler:
    def test_porta_uyar(self):
        assert isinstance(DesenMaskeleyici(), Maskeleyici)

    @pytest.mark.parametrize(
        "ham, kalmamali",
        [
            (f"EFT GONDERIM {IBAN}", IBAN),
            (f"ARAMA {TELEFON}", "0532"),
            ("ILETISIM ahmet.baran@ornek.com", "@ornek.com"),
            ("TCKN 12345678901 DOGRULAMA", "12345678901"),
            ("KART 4532 1111 2222 3333", "4532"),
            ("DEKONT 998877665544332211", "998877665544332211"),
        ],
    )
    def test_kimlik_desenleri_kaybolur(self, ham, kalmamali):
        sonuc = DesenMaskeleyici().maskele(istek(ham))
        assert kalmamali not in sonuc.istek.aciklama
        assert sonuc.bir_sey_maskelendi

    def test_karsi_taraf_butunuyle_maskelenir(self):
        """Denetimde yakalanan asıl kusur: bu alan hiç maskelenmiyordu."""
        sonuc = DesenMaskeleyici().maskele(
            istek("HAVALE", karsi_taraf="MEHMET DEMIR")
        )
        assert sonuc.istek.karsi_taraf == "<KISI>"
        assert "MEHMET" not in str(sonuc.istek)

    def test_ad_aciklamada_da_silinir(self):
        sonuc = DesenMaskeleyici().maskele(
            istek("EFT GONDERIM AYSE YILMAZ", karsi_taraf="AYSE YILMAZ")
        )
        assert "AYSE" not in sonuc.istek.aciklama
        assert "YILMAZ" not in sonuc.istek.aciklama

    def test_turkce_yazim_farki_adi_kacirmaz(self):
        """Banka bir ay 'AYSE', bir ay 'AYŞE' yazabilir."""
        sonuc = DesenMaskeleyici().maskele(
            istek("EFT GONDERIM AYŞE YILMAZ", karsi_taraf="AYSE YILMAZ")
        )
        assert "AYŞE" not in sonuc.istek.aciklama

    def test_esnek_desen_bosluk_farkini_tolere_eder(self):
        desen = esnek_desen("AYSE YILMAZ")
        assert desen.search("Ayşe   Yılmaz")

    def test_siniflandirma_sinyalleri_korunur(self):
        """M3: tutar, tarih ve yön maskelenmez — onlar olmadan sınıflandırma
        yapılamaz. Gizlilik, veriyi işe yaramaz hâle getirmek değildir."""
        ham = istek("MIGROS MMM", tutar_kurus=45_670)
        sonuc = DesenMaskeleyici().maskele(ham)
        assert sonuc.istek.tutar_kurus == 45_670
        assert sonuc.istek.tarih == ham.tarih
        assert sonuc.istek.yon is ham.yon

    def test_girdi_degistirilmez(self):
        """M2: maskeleyici sorgudur, girdiyi yerinde değiştirmez."""
        ham = istek(f"EFT {IBAN}", karsi_taraf="AYSE YILMAZ")
        once = dataclasses.asdict(ham)
        DesenMaskeleyici().maskele(ham)
        assert dataclasses.asdict(ham) == once

    def test_temiz_metin_degismez(self):
        sonuc = DesenMaskeleyici().maskele(istek("MIGROS MMM 14:32"))
        assert sonuc.istek.aciklama == "MIGROS MMM 14:32"
        assert not sonuc.bir_sey_maskelendi

    def test_rapor_ham_degeri_TASIMAZ(self):
        """Gizliliği koruyan nesne gizliliği sızdırmamalı."""
        sonuc = DesenMaskeleyici().maskele(
            istek(f"EFT {IBAN}", karsi_taraf="AYSE YILMAZ")
        )
        rapor_metni = f"{sonuc.maskelenen_sayisi} {sonuc.bulunan_turler}"
        assert IBAN not in rapor_metni
        assert "AYSE" not in rapor_metni


class TestAlanKapsami:
    def test_her_metin_alani_kapsamda(self):
        """İsteğe yeni bir metin alanı eklenip maskeleme unutulursa KIRILIR.

        Denetimde bulunan kusurun yapısal panzehiri: kapsam listesi elle
        güncellenen bir yorum değil, testle zorlanan bir sözleşme."""
        metin_alanlari = {
            alan.name
            for alan in dataclasses.fields(SiniflandirmaIstegi)
            if alan.type in ("str", "str | None")
        }
        beyan = set(SiniflandirmaIstegi.metin_alanlari()) | {"islem_id"}
        assert metin_alanlari <= beyan, (
            f"Maskeleme kapsamı dışında metin alanı var: {metin_alanlari - beyan}"
        )

    @pytest.mark.parametrize("alan", SiniflandirmaIstegi.metin_alanlari())
    def test_her_beyan_edilen_alan_gercekten_maskelenir(self, alan):
        ham = istek("TEMIZ", **{alan: f"KIRLI {IBAN}"} if alan != "aciklama" else {})
        if alan == "aciklama":
            ham = istek(f"KIRLI {IBAN}")
        sonuc = DesenMaskeleyici().maskele(ham)
        assert IBAN not in (getattr(sonuc.istek, alan) or "")


class TestFailClosed:
    def test_denetim_kacan_kisisel_veriyi_yakalar(self):
        """Maskeleme sonrası denetim olmasaydı sessiz sızıntı olurdu.

        Burada karşı tarafın adı `kanal` alanına da yazılmış. Desen listesi
        kanal alanında ad aramaz; yakalayan şey, çıktıyı yeniden tarayan
        denetim adımıdır.
        """
        with pytest.raises(MaskelemeHatasi) as hata:
            DesenMaskeleyici().maskele(
                istek("TEMIZ", karsi_taraf="AYSE YILMAZ",
                      kanal="AYSE YILMAZ KANALI")
            )
        assert "Model ÇAĞRILMADI" in str(hata.value)

    def test_denetim_kapaliyken_ayni_girdi_gecer(self):
        """Denetimin gerçekten iş yaptığının kontrolü: kapatınca sızıyor."""
        sonuc = DesenMaskeleyici(denetle=False).maskele(
            istek("TEMIZ", karsi_taraf="AYSE YILMAZ", kanal="AYSE YILMAZ KANALI")
        )
        assert "AYSE" in (sonuc.istek.kanal or "")

    def test_maskeleme_patlarsa_model_CAGRILMAZ(self):
        """Fail-closed'ın tanımı: hata hâlinde veri DIŞARI ÇIKMAZ."""
        class PatlayanMaskeleyici:
            def maskele(self, istek):
                raise MaskelemeHatasi("desen motoru çöktü")

        casus = CasusIstemci()
        sarilmis = MaskeleyenSiniflandirici(
            LlmSiniflandirici(casus), PatlayanMaskeleyici()
        )
        with pytest.raises(MaskelemeHatasi):
            sarilmis.siniflandir(istek(f"EFT {IBAN}"))
        assert casus.istemler == [], "Maskeleme patladı ama model yine de çağrıldı!"

    def test_zincir_maskeleme_hatasini_yutar_ve_devreder(self, tmp_path):
        """Fail-closed sistemi DURDURMAZ: zincir bir sonraki halkaya geçer."""
        class PatlayanMaskeleyici:
            def maskele(self, istek):
                raise MaskelemeHatasi("desen motoru çöktü")

        casus = CasusIstemci()
        zincir = ZincirSiniflandirici([
            MaskeleyenSiniflandirici(
                LlmSiniflandirici(casus), PatlayanMaskeleyici()
            ),
            VarsayilanSiniflandirici(),
        ])
        sonuc = zincir.siniflandir(istek("ZZQJ BILINMEYEN"))
        assert sonuc.kategori is KategoriKodu.DIGER
        assert "atlanan halkalar" in sonuc.gerekce
        assert casus.istemler == []


# --- uçtan uca ----------------------------------------------------------

class TestUctanUca:
    def test_modele_giden_istemde_kisisel_veri_YOKTUR(self):
        casus = CasusIstemci()
        sarilmis = MaskeleyenSiniflandirici(
            LlmSiniflandirici(casus), DesenMaskeleyici()
        )
        sarilmis.siniflandir(istek(
            f"EFT GONDERIM {IBAN} AYSE YILMAZ {TELEFON}",
            karsi_taraf="AYSE YILMAZ", kanal="EFT",
        ))

        assert len(casus.istemler) == 1
        istem = casus.istemler[0]
        assert IBAN not in istem
        assert "AYSE" not in istem.upper()
        assert "YILMAZ" not in istem.upper()
        assert not re.search(r"\b0?5\d{2}[\s-]?\d{3}", istem)
        assert "<IBAN>" in istem and "<KISI>" in istem

    def test_kural_halkasi_maskelenmemis_metni_gorur(self):
        """Dekoratör YALNIZCA llm halkasını sarar.

        Kural tabanlı halka maskeli metin görseydi doğruluk karşılaştırması
        'iki sınıflandırıcı' değil 'maskeli vs maskesiz metin' farkını
        ölçerdi (ADR-0010).
        """
        from pathlib import Path

        kurallar = Path(__file__).resolve().parents[2] / "veri" / "kurallar.json"
        casus = CasusIstemci()
        zincir = ZincirSiniflandirici([
            KuralTabanliSiniflandirici(kurallar),
            MaskeleyenSiniflandirici(
                LlmSiniflandirici(casus), DesenMaskeleyici()
            ),
            VarsayilanSiniflandirici(),
        ])
        sonuc = zincir.siniflandir(istek("MIGROS MMM 14:32"))

        assert sonuc.kategori is KategoriKodu.MARKET
        assert casus.istemler == [], "Kural karar verdi, LLM hiç çağrılmamalıydı"

    def test_gerekce_maskeleme_sayisini_tasir(self):
        sarilmis = MaskeleyenSiniflandirici(
            LlmSiniflandirici(SahteLlmIstemcisi()), DesenMaskeleyici()
        )
        sonuc = sarilmis.siniflandir(
            istek(f"EFT {IBAN}", karsi_taraf="AYSE YILMAZ")
        )
        assert "maskelendi:" in sonuc.gerekce
        assert IBAN not in sonuc.gerekce
