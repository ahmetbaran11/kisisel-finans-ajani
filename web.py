"""Web arayüzünü tek komutla başlatır: `python web.py`"""
import os
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "src"))
os.chdir(KOK)

from finans_ajani.arayuz.web.sunucu import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
