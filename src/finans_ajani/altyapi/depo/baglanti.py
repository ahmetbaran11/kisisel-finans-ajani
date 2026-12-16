"""SQLite bağlantısı ve transaction sınırı."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from finans_ajani.altyapi.depo.sema import SEMA


def baglanti_ac(yol: Path | str) -> sqlite3.Connection:
    if str(yol) != ":memory:":
        Path(yol).parent.mkdir(parents=True, exist_ok=True)
    baglanti = sqlite3.connect(str(yol), isolation_level=None)
    baglanti.row_factory = sqlite3.Row
    baglanti.executescript(SEMA)
    return baglanti


@contextmanager
def transaction(baglanti: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """Ya hepsi ya hiçbiri.

    İçe aktarmada bütün işlemler VE ekstre kaydı aynı transaction'dadır;
    yarım kalan bir içe aktarma veritabanında iz bırakmaz.
    """
    baglanti.execute("BEGIN IMMEDIATE")
    try:
        yield baglanti
    except Exception:
        baglanti.execute("ROLLBACK")
        raise
    else:
        baglanti.execute("COMMIT")
