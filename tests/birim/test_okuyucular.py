"""Adapter kalıbının sözleşmesi: iki farklı banka biçimi, TEK kanonik satır."""
from __future__ import annotations

import pytest

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.altyapi.okuyucu.is_csv import IsCsvOkuyucu
from finans_ajani.altyapi.okuyucu.secici import OkuyucuSecici
from finans_ajani.altyapi.okuyucu.vakif_csv import VakifCsvOkuyucu
from finans_ajani.uygulama.portlar.ekstre_okuyucu import (
    BicimTaninmadiHatasi,
    BozukEkstreHatasi,
    EkstreOkuyucu,
)

OKUYUCULAR = [VakifCsvOkuyucu(), IsCsvOkuyucu()]


@pytest.mark.parametrize("okuyucu", OKUYUCULAR, ids=lambda o: o.profil_adi)
def test_porta_uyar(okuyucu):
    assert isinstance(okuyucu, EkstreOkuyucu)


@pytest.mark.parametrize("okuyucu", OKUYUCULAR, ids=lambda o: o.profil_adi)
def test_tutar_daima_pozitif_yon_ayri_alanda(okuyucu, ornek_veri):
    dosya = next(y for y in ornek_veri.glob("*.csv") if okuyucu.tanir(y))
    satirlar = list(okuyucu.oku(dosya))

    assert satirlar
    assert all(s.tutar.kurus >= 0 for s in satirlar)
    assert {s.yon for s in satirlar} <= {IslemYonu.BORC, IslemYonu.ALACAK}


@pytest.mark.parametrize("okuyucu", OKUYUCULAR, ids=lambda o: o.profil_adi)
def test_dosya_ici_sira_korunur(okuyucu, ornek_veri):
    dosya = next(y for y in ornek_veri.glob("*.csv") if okuyucu.tanir(y))
    siralar = [s.dosya_ici_sira for s in okuyucu.oku(dosya)]
    assert siralar == sorted(siralar)


def test_iki_profil_ayni_donemde_ayni_toplami_verir(ornek_veri):
    """Adapter'ın asıl kanıtı: biçim farkı use-case'e sızmaz."""
    vakif = VakifCsvOkuyucu()
    isb = IsCsvOkuyucu()

    v = list(vakif.oku(ornek_veri / "vakif_2026_03.csv"))
    i = list(isb.oku(ornek_veri / "is_2026_03.csv"))

    def toplam(satirlar):
        return sum(
            (-s.tutar.kurus if s.yon.giderdir else s.tutar.kurus) for s in satirlar
        )

    assert len(v) == len(i)
    assert toplam(v) == toplam(i)


def test_yalnizca_kendi_bicimini_tanir(ornek_veri):
    vakif, isb = VakifCsvOkuyucu(), IsCsvOkuyucu()
    assert vakif.tanir(ornek_veri / "vakif_2026_03.csv")
    assert not vakif.tanir(ornek_veri / "is_2026_03.csv")
    assert isb.tanir(ornek_veri / "is_2026_03.csv")
    assert not isb.tanir(ornek_veri / "vakif_2026_03.csv")


def test_secici_taninmayan_bicimi_reddeder(tmp_path):
    bozuk = tmp_path / "bozuk.csv"
    bozuk.write_text("merhaba\n", encoding="utf-8")
    with pytest.raises(BicimTaninmadiHatasi):
        OkuyucuSecici(OKUYUCULAR).sec(bozuk)


def test_bozuk_tarih_bozuk_ekstre_hatasi_verir(tmp_path):
    """Sözleşme O2: her hata EkstreOkumaHatasi soyundan olmalı."""
    dosya = tmp_path / "x.csv"
    dosya.write_text(
        "Tarih;Açıklama;Tutar;Bakiye\n32.13.2026;X;-1,00;0,00\n", encoding="utf-8"
    )
    with pytest.raises(BozukEkstreHatasi):
        list(VakifCsvOkuyucu().oku(dosya))


def test_debit_ve_credit_ayni_anda_dolu_olamaz(tmp_path):
    dosya = tmp_path / "x.csv"
    dosya.write_text(
        "Date,Description,Debit,Credit,Reference,Counterparty,Channel\n"
        "2026-03-01,X,10.00,20.00,REF1,,POS\n",
        encoding="utf-8",
    )
    with pytest.raises(BozukEkstreHatasi):
        list(IsCsvOkuyucu().oku(dosya))
