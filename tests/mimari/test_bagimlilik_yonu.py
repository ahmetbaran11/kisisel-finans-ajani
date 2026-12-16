"""Mimari bağımlılık testi — Clean Architecture'ın bağımlılık kuralı.

Bu test bir BELGE DEĞİL, bir ZORLAYICIDIR. Mimari erozyon (h11) ancak
otomatik denetlenirse durur; "dikkat edelim" demek yetmez. Biri alan
katmanından sqlite3 import ederse bu test kırmızı yanar.

Okların yönü: arayuz -> uygulama -> alan   ve   altyapi -> uygulama -> alan
Alan katmanı HİÇBİR katmanı tanımaz.
"""
from __future__ import annotations

import ast
from pathlib import Path

KOK = Path(__file__).resolve().parents[2] / "src" / "finans_ajani"

# Her katmanın import etmesine İZİN VERİLEN katmanlar.
IZINLI: dict[str, set[str]] = {
    "alan": {"alan"},
    "uygulama": {"alan", "uygulama"},
    "altyapi": {"alan", "uygulama", "altyapi"},
    "arayuz": {"alan", "uygulama", "kurulum", "arayuz"},
    # Bileşim kökü TEK İSTİSNADIR: her şeyi birleştirmek işidir.
    "kurulum": {"alan", "uygulama", "altyapi", "arayuz", "kurulum"},
}

# Alan ve uygulama katmanlarında yasak olan dış kütüphaneler.
YASAK_DIS = {"sqlite3", "csv", "requests", "urllib", "httpx", "ollama"}


def _katman(yol: Path) -> str:
    return yol.relative_to(KOK).parts[0]


def _modul_dosyalari() -> list[Path]:
    return [y for y in KOK.rglob("*.py") if y.name != "__init__.py"]


def _import_edilenler(yol: Path) -> list[str]:
    agac = ast.parse(yol.read_text(encoding="utf-8"), filename=str(yol))
    adlar: list[str] = []
    for dugum in ast.walk(agac):
        if isinstance(dugum, ast.Import):
            adlar.extend(a.name for a in dugum.names)
        elif isinstance(dugum, ast.ImportFrom) and dugum.module and dugum.level == 0:
            adlar.append(dugum.module)
    return adlar


def test_katmanlar_yalnizca_ice_dogru_bagimli():
    ihlaller: list[str] = []
    for yol in _modul_dosyalari():
        katman = _katman(yol)
        if katman not in IZINLI:
            continue
        for ad in _import_edilenler(yol):
            if not ad.startswith("finans_ajani."):
                continue
            hedef = ad.split(".")[1]
            if hedef not in IZINLI[katman]:
                ihlaller.append(
                    f"{yol.relative_to(KOK)}: {katman} -> {hedef} ({ad})"
                )
    assert not ihlaller, "Bağımlılık kuralı ihlali:\n  " + "\n  ".join(ihlaller)


def test_alan_ve_uygulama_altyapi_kutuphanesi_tanimaz():
    ihlaller: list[str] = []
    for yol in _modul_dosyalari():
        if _katman(yol) not in ("alan", "uygulama"):
            continue
        for ad in _import_edilenler(yol):
            kok = ad.split(".")[0]
            if kok in YASAK_DIS:
                ihlaller.append(f"{yol.relative_to(KOK)}: {ad}")
    assert not ihlaller, (
        "İç katmanlar altyapı kütüphanesi tanımamalı:\n  " + "\n  ".join(ihlaller)
    )


def test_alan_katmani_hicbir_dis_katmani_tanimaz():
    """En sert kural: alan katmanı yalnız kendisini bilir."""
    for yol in _modul_dosyalari():
        if _katman(yol) != "alan":
            continue
        for ad in _import_edilenler(yol):
            if ad.startswith("finans_ajani."):
                assert ad.split(".")[1] == "alan", (
                    f"{yol.relative_to(KOK)} alan katmanı dışına çıkıyor: {ad}"
                )
