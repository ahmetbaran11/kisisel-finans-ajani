from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK))

from finans_ajani.altyapi.sistem_saati import SabitSaat  # noqa: E402
from finans_ajani.kurulum.konteyner import konteyner_kur  # noqa: E402


@pytest.fixture
def saat() -> SabitSaat:
    return SabitSaat(datetime(2026, 3, 20, 12, 0, 0))


@pytest.fixture
def konteyner(tmp_path, saat):
    """Her test kendi veritabanıyla çalışır."""
    k = konteyner_kur(tmp_path / "test.db", saat=saat)
    yield k
    k.kapat()


@pytest.fixture
def ornek_veri(tmp_path) -> Path:
    """Sentetik ekstreleri teste özel bir klasöre üretir (sabit tohumlu)."""
    from araclar.ekstre_uret import uret

    hedef = tmp_path / "ornek"
    uret(hedef)
    return hedef
