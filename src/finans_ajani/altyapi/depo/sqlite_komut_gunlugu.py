"""KomutGunlugu portunun SQLite gerçeklemesi.

Kayıtlar SİLİNMEZ, durumları değişir. Denetim izi (audit trail) bu sayede
bozulmaz: "bu kategoriyi kim, ne zaman, neyden neye çevirdi, geri aldı mı?"
sorusunun cevabı tabloda durur.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime

from finans_ajani.uygulama.komutlar.komut import KayitDurumu


def _kayda_cevir(satir: sqlite3.Row) -> dict:
    return {
        "kayit_id": satir["kayit_id"],
        "tur": satir["tur"],
        "hedef": satir["hedef"],
        "onceki": json.loads(satir["onceki"]),
        "yeni": json.loads(satir["yeni"]),
        "zaman": satir["zaman"],
        "durum": satir["durum"],
    }


class SqliteKomutGunlugu:
    def __init__(self, baglanti: sqlite3.Connection) -> None:
        self._b = baglanti

    def ekle(
        self, tur: str, hedef: str, onceki: dict, yeni: dict, zaman: datetime
    ) -> int:
        imlec = self._b.execute(
            """INSERT INTO komut_gunlugu (tur, hedef, onceki, yeni, zaman, durum)
               VALUES (?,?,?,?,?,?)""",
            (
                tur, hedef,
                json.dumps(onceki, ensure_ascii=False),
                json.dumps(yeni, ensure_ascii=False),
                zaman.isoformat(),
                KayitDurumu.UYGULANDI.value,
            ),
        )
        return int(imlec.lastrowid)

    def son_uygulanan(self) -> dict | None:
        satir = self._b.execute(
            """SELECT * FROM komut_gunlugu WHERE durum = ?
               ORDER BY kayit_id DESC LIMIT 1""",
            (KayitDurumu.UYGULANDI.value,),
        ).fetchone()
        return _kayda_cevir(satir) if satir else None

    def son_geri_alinan(self) -> dict | None:
        satir = self._b.execute(
            """SELECT * FROM komut_gunlugu WHERE durum = ?
               ORDER BY kayit_id DESC LIMIT 1""",
            (KayitDurumu.GERI_ALINDI.value,),
        ).fetchone()
        return _kayda_cevir(satir) if satir else None

    def durum_degistir(self, kayit_id: int, durum: KayitDurumu) -> None:
        self._b.execute(
            "UPDATE komut_gunlugu SET durum = ? WHERE kayit_id = ?",
            (durum.value, kayit_id),
        )

    def yineleme_dalini_kes(self) -> int:
        imlec = self._b.execute(
            "UPDATE komut_gunlugu SET durum = ? WHERE durum = ?",
            (KayitDurumu.IPTAL.value, KayitDurumu.GERI_ALINDI.value),
        )
        return imlec.rowcount or 0

    def kayitlar(self, adet: int = 20) -> list[dict]:
        return [
            _kayda_cevir(s)
            for s in self._b.execute(
                "SELECT * FROM komut_gunlugu ORDER BY kayit_id DESC LIMIT ?",
                (adet,),
            )
        ]
