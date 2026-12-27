"""demo.py canlı sunumda koşar; uçtan uca gerçekten çalışmalı."""
from __future__ import annotations

from araclar import demo


def test_demo_uctan_uca_kosar(tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(demo, "CIKTI_KLASORU", tmp_path)
    monkeypatch.setattr(demo, "ADIM", 0)
    assert demo.main_demo() == 0
    cikti = capsys.readouterr().out
    assert "ATLANDI" in cikti and "geri alınca" in cikti
    assert (tmp_path / "demo-rapor-2026-03.pdf").read_bytes()[:4] == b"%PDF"


class TestDemoAdimlari:
    """Demo planı ile demonun kendisi aynı sayıda adım anlatmalı."""

    def test_plan_ve_arac_ayni_adim_sayisini_soyluyor(self) -> None:
        import re
        from pathlib import Path
        kok = Path(__file__).resolve().parents[2]
        plan = (kok / "docs" / "teslim" / "demo-plani.md").read_text(
            encoding="utf-8"
        )
        plandaki = {
            int(n) for n in re.findall(r"^\| \d+:\d\d \| (\d+) —", plan, re.M)
        }
        kaynak = (kok / "araclar" / "demo.py").read_text(encoding="utf-8")
        aractaki = kaynak.count("baslik(")  - 1   # tanımın kendisi hariç
        assert plandaki == set(range(1, aractaki + 1)), (
            f"Plan {sorted(plandaki)} adımdan söz ediyor; "
            f"demo.py {aractaki} adım basıyor."
        )
