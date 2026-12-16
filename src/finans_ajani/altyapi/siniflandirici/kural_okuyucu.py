"""Kural dosyasını Belirtim ağacına çeviren okuyucu.

Kurallar KODA GÖMÜLÜ DEĞİL, veri dosyasındadır: yeni bir işyeri eklemek kod
değişikliği değil, veri değişikliğidir (OCP). Dosya biçimi JSON'dur; YAML
daha okunur olurdu ama harici bağımlılık gerektirirdi ve projenin "standart
kütüphane dışına çıkma" kısıtı buna ağır bastı (ADR-0007).

Bozuk kural dosyası, kural tabanlı gerçeklemenin de hata fırlatabildiği
anlamına gelir — sözleşme maddesi S5'in var olma sebebi budur.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Callable
from typing import Any

from finans_ajani.alan.deger_nesneleri.guven_skoru import (
    GecersizGuvenHatasi,
    GuvenSkoru,
)
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.kurallar.belirtim import (
    AciklamaEslesir,
    AciklamaIcerir,
    AciklamaKesikIcerir,
    Belirtim,
    Degil,
    KanalEsittir,
    KarsiTarafIcerir,
    TutarAraliginda,
    Ve,
    Veya,
    YonEsittir,
)
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandiriciYapilandirmaHatasi,
)


@dataclass(frozen=True, slots=True)
class Kural:
    ad: str
    kategori: KategoriKodu
    guven: GuvenSkoru
    oncelik: int
    belirtim: Belirtim


# Ek yaprak çözümleyici: düğümü tanırsa Belirtim, tanımazsa None döner.
# Bütçe dosyası kategori yapraklarını böyle ekler — Composite özyinelemesi
# (`belirtim_kur`) kopyalanmadan. Sınıflandırma isteğinin kategorisi
# olmadığı için bu yapraklar buraya sabit olarak konulamazdı.
EkYaprak = Callable[[dict[str, Any], str], Belirtim | None]


def _yaprak(
    dugum: dict[str, Any], yol: str, ek_yaprak: EkYaprak | None = None
) -> Belirtim:
    tur = dugum.get("tur")
    if ek_yaprak is not None:
        ozel = ek_yaprak(dugum, yol)
        if ozel is not None:
            return ozel
    try:
        if tur == "aciklama_icerir":
            return AciklamaIcerir(dugum["deger"])
        if tur == "aciklama_eslesir":
            return AciklamaEslesir(dugum["deger"])
        if tur == "aciklama_kesik_icerir":
            return AciklamaKesikIcerir(
                dugum["deger"], int(dugum.get("en_az_onek", 4))
            )
        if tur == "karsi_taraf_icerir":
            return KarsiTarafIcerir(dugum["deger"])
        if tur == "kanal":
            return KanalEsittir(dugum["deger"])
        if tur == "tutar_araligi":
            return TutarAraliginda(dugum.get("alt"), dugum.get("ust"))
        if tur == "yon":
            return YonEsittir(dugum["deger"])
    except (KeyError, ValueError, TypeError) as hata:
        raise SiniflandiriciYapilandirmaHatasi(
            f"{yol}: '{tur}' düğümü kurulamadı: {hata}"
        ) from hata
    raise SiniflandiriciYapilandirmaHatasi(f"{yol}: bilinmeyen düğüm türü: {tur!r}")


def belirtim_kur(
    dugum: Any, yol: str = "belirtim", ek_yaprak: EkYaprak | None = None
) -> Belirtim:
    """Composite ağacını özyinelemeli olarak kurar."""
    if not isinstance(dugum, dict):
        raise SiniflandiriciYapilandirmaHatasi(
            f"{yol}: nesne bekleniyordu, geldi: {type(dugum).__name__}"
        )
    tur = dugum.get("tur")
    if tur in ("ve", "veya"):
        ham = dugum.get("ogeler")
        if not isinstance(ham, list) or not ham:
            raise SiniflandiriciYapilandirmaHatasi(
                f"{yol}: '{tur}' en az bir öğe ister"
            )
        cocuklar = [
            belirtim_kur(o, f"{yol}.ogeler[{i}]", ek_yaprak)
            for i, o in enumerate(ham)
        ]
        return Ve(*cocuklar) if tur == "ve" else Veya(*cocuklar)
    if tur == "degil":
        return Degil(belirtim_kur(dugum.get("oge"), f"{yol}.oge", ek_yaprak))
    return _yaprak(dugum, yol, ek_yaprak)


def kurallari_oku(yol: Path) -> tuple[Kural, ...]:
    try:
        ham = json.loads(yol.read_text(encoding="utf-8"))
    except FileNotFoundError as hata:
        raise SiniflandiriciYapilandirmaHatasi(
            f"Kural dosyası bulunamadı: {yol}"
        ) from hata
    except (OSError, UnicodeDecodeError) as hata:
        raise SiniflandiriciYapilandirmaHatasi(
            f"Kural dosyası okunamadı: {yol} ({hata})"
        ) from hata
    except json.JSONDecodeError as hata:
        raise SiniflandiriciYapilandirmaHatasi(
            f"Kural dosyası geçerli JSON değil: {yol} (satır {hata.lineno})"
        ) from hata

    if not isinstance(ham, dict) or not isinstance(ham.get("kurallar"), list):
        raise SiniflandiriciYapilandirmaHatasi(
            f"{yol}: kök nesnede 'kurallar' listesi yok"
        )

    kurallar: list[Kural] = []
    for i, k in enumerate(ham["kurallar"]):
        etiket = f"kurallar[{i}]"
        if not isinstance(k, dict):
            raise SiniflandiriciYapilandirmaHatasi(f"{etiket}: nesne olmalı")
        try:
            kategori = KategoriKodu(k["kategori"])
        except (KeyError, ValueError) as hata:
            raise SiniflandiriciYapilandirmaHatasi(
                f"{etiket}: geçersiz kategori {k.get('kategori')!r}"
            ) from hata
        try:
            guven = GuvenSkoru(float(k.get("guven", 0.9)))
        except (GecersizGuvenHatasi, TypeError, ValueError) as hata:
            raise SiniflandiriciYapilandirmaHatasi(
                f"{etiket}: geçersiz güven {k.get('guven')!r}"
            ) from hata
        kurallar.append(
            Kural(
                ad=str(k.get("ad", etiket)),
                kategori=kategori,
                guven=guven,
                oncelik=int(k.get("oncelik", 0)),
                belirtim=belirtim_kur(k.get("belirtim"), f"{etiket}.belirtim"),
            )
        )

    if not kurallar:
        raise SiniflandiriciYapilandirmaHatasi(f"{yol}: kural listesi boş")

    # Yüksek öncelik önce; eşitlikte dosyadaki sıra korunur (kararlı sıralama).
    return tuple(sorted(kurallar, key=lambda k: -k.oncelik))
