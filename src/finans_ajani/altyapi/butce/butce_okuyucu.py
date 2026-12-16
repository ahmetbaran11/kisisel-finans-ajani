"""Bütçe kalemlerini JSON'dan okur — kural okuyucunun kardeşi.

Bütçe DEĞİŞTİRMEK kod değiştirmek değildir. Limitini 3000'den 3500'e
çekmek için kullanıcı Python bilmek zorunda kalmamalı.

Belirtim ağacının sözdizimi kurallar.json ile AYNIDIR ve `belirtim_kur`
oradan yeniden kullanılır; buraya yalnızca KATEGORİ yaprakları eklenir.
Kategori yaprağı kural dosyasına konulamazdı, çünkü sınıflandırma anında
işlemin kategorisi henüz yoktur — atanacak olan şey odur. Bütçe ise
atanmış kategoriye bakar. Aynı Belirtim soyutlaması, iki farklı yaşam
evresi.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from finans_ajani.alan.butce.butce_kalemi import ButceKalemi
from finans_ajani.alan.butce.donem import DonemTuru
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.deger_nesneleri.para import GecersizParaHatasi, Para
from finans_ajani.alan.kurallar.belirtim import (
    Belirtim,
    KategoriEsittir,
    KategoriIcinde,
)
from finans_ajani.altyapi.siniflandirici.kural_okuyucu import belirtim_kur


class ButceYapilandirmaHatasi(ValueError):
    """Bütçe dosyası okunamadı veya anlamsız."""


def _kategori(ham: str, yol: str) -> KategoriKodu:
    try:
        return KategoriKodu(ham)
    except ValueError:
        gecerli = ", ".join(k.value for k in KategoriKodu.tum_kodlar())
        raise ButceYapilandirmaHatasi(
            f"{yol}: bilinmeyen kategori {ham!r}. Geçerli olanlar: {gecerli}"
        ) from None


def _kategori_yapragi(dugum: dict[str, Any], yol: str) -> Belirtim | None:
    tur = dugum.get("tur")
    if tur == "kategori_esittir":
        return KategoriEsittir(_kategori(dugum["deger"], yol))
    if tur == "kategori_icinde":
        degerler = dugum.get("degerler")
        if not isinstance(degerler, list) or not degerler:
            raise ButceYapilandirmaHatasi(
                f"{yol}: 'kategori_icinde' en az bir kategori ister"
            )
        return KategoriIcinde(_kategori(d, yol) for d in degerler)
    return None


def butce_oku(yol: Path) -> tuple[ButceKalemi, ...]:
    """Dosya yoksa BOŞ demet döner — bütçe tanımlamamak bir hata değildir."""
    if not yol.exists():
        return ()
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as hata:
        raise ButceYapilandirmaHatasi(f"{yol} okunamadı: {hata}") from hata
    if not isinstance(veri, dict):
        raise ButceYapilandirmaHatasi(f"{yol}: en üstte nesne bekleniyordu")

    kalemler = []
    for sira, ham in enumerate(veri.get("kalemler") or ()):
        etiket = (
            ham.get("ad", f"kalemler[{sira}]")
            if isinstance(ham, dict)
            else f"kalemler[{sira}]"
        )
        try:
            kalemler.append(
                ButceKalemi(
                    ad=ham["ad"],
                    kapsam=belirtim_kur(
                        ham["kapsam"], f"{etiket}.kapsam", _kategori_yapragi
                    ),
                    limit=Para(int(round(float(ham["limit_tl"]) * 100))),
                    tur=DonemTuru(ham.get("donem", "AYLIK")),
                )
            )
        except ButceYapilandirmaHatasi:
            raise
        except (KeyError, TypeError, ValueError, GecersizParaHatasi) as hata:
            raise ButceYapilandirmaHatasi(
                f"'{etiket}' bütçe kalemi okunamadı: {hata}"
            ) from hata
    return tuple(kalemler)
