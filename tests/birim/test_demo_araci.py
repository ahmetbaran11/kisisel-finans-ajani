"""demo.py canlı sunumda koşar; uçtan uca gerçekten çalışmalı."""
from __future__ import annotations

from pathlib import Path

from araclar import demo


def test_demo_uctan_uca_kosar(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(demo, "CIKTI_KLASORU", tmp_path)
    monkeypatch.setattr(demo, "ADIM", 0)
    assert demo.main_demo() == 0
    cikti = capsys.readouterr().out
    assert "ATLANDI" in cikti and "geri alınca" in cikti
    assert (tmp_path / "demo-rapor-2026-03.pdf").read_bytes()[:4] == b"%PDF"


def test_teslim_belgesi_ayni_adim_sayisini_soyluyor() -> None:
    kok = Path(__file__).resolve().parents[2]
    kaynak = (kok / "araclar" / "demo.py").read_text(encoding="utf-8")
    assert kaynak.count("baslik(") - 1 == 9   # tanımın kendisi hariç
    assert "dokuz adım" in (kok / "TESLIM.md").read_text(encoding="utf-8")
