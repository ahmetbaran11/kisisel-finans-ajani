"""PlanDeposu ve PanoSorgulari portlarının SQLite gerçeklemeleri."""
from __future__ import annotations

import sqlite3
from datetime import date

from finans_ajani.alan.deger_nesneleri.para import Para
from finans_ajani.alan.varliklar.ekstre import Ekstre
from finans_ajani.alan.varliklar.plan import Hedef, MaasKaydi
from finans_ajani.altyapi.depo.baglanti import transaction
from finans_ajani.altyapi.depo.esleyiciler import satirdan_ekstre


class SqlitePlanDeposu:
    def __init__(self, baglanti: sqlite3.Connection) -> None:
        self._b = baglanti

    def maas(self, ay: str | None) -> MaasKaydi | None:
        satir = self._b.execute(
            "SELECT * FROM maas WHERE ay = ?", (ay or "",)
        ).fetchone()
        if satir is None:
            return None
        return MaasKaydi(Para(satir["tutar_kurus"]), satir["islem_anahtari"])

    def maas_yaz(self, ay: str | None, kayit: MaasKaydi) -> None:
        self._b.execute(
            "INSERT OR REPLACE INTO maas VALUES (?,?,?)",
            (ay or "", kayit.tutar.kurus, kayit.islem_anahtari),
        )

    def maas_sil(self, ay: str | None) -> None:
        self._b.execute("DELETE FROM maas WHERE ay = ?", (ay or "",))

    def limitler(self) -> dict[str, Para]:
        return {
            s["kategori"]: Para(s["limit_kurus"])
            for s in self._b.execute("SELECT * FROM butce_limiti")
        }

    def limitleri_yaz(self, limitler: dict[str, Para]) -> None:
        with transaction(self._b):
            self._b.execute("DELETE FROM butce_limiti")
            self._b.executemany(
                "INSERT INTO butce_limiti VALUES (?,?)",
                [(k, p.kurus) for k, p in limitler.items()],
            )

    def hedefler(self) -> list[Hedef]:
        return [
            Hedef(
                s["hedef_id"], s["ad"], Para(s["tutar_kurus"]),
                Para(s["biriken_kurus"]),
                date.fromisoformat(s["son_tarih"]) if s["son_tarih"] else None,
            )
            for s in self._b.execute("SELECT * FROM hedef ORDER BY hedef_id")
        ]

    def hedef_ekle(
        self, ad: str, tutar: Para, biriken: Para, son_tarih: date | None
    ) -> None:
        self._b.execute(
            """INSERT INTO hedef (ad, tutar_kurus, biriken_kurus, son_tarih)
               VALUES (?,?,?,?)""",
            (ad, tutar.kurus, biriken.kurus,
             son_tarih.isoformat() if son_tarih else None),
        )

    def hedef_biriken_yaz(self, kimlik: int, biriken: Para) -> bool:
        return self._b.execute(
            "UPDATE hedef SET biriken_kurus = ? WHERE hedef_id = ?",
            (biriken.kurus, kimlik),
        ).rowcount > 0

    def hedef_sil(self, kimlik: int) -> bool:
        return self._b.execute(
            "DELETE FROM hedef WHERE hedef_id = ?", (kimlik,)
        ).rowcount > 0

    def ayar(self, ad: str, varsayilan: str = "") -> str:
        satir = self._b.execute(
            "SELECT deger FROM ayar WHERE ad = ?", (ad,)
        ).fetchone()
        return satir["deger"] if satir else varsayilan

    def ayar_yaz(self, ad: str, deger: str) -> None:
        self._b.execute("INSERT OR REPLACE INTO ayar VALUES (?,?)", (ad, deger))

    def maas_islemini_tasi(self, eski: str, yeni: str) -> None:
        self._b.execute("UPDATE maas SET islem_anahtari = ? "
                        "WHERE islem_anahtari = ?", (yeni, eski))


class SqlitePanoSorgulari:
    def __init__(self, baglanti: sqlite3.Connection) -> None:
        self._b = baglanti

    def aylar(self) -> list[str]:
        return [
            s["ay"] for s in self._b.execute(
                "SELECT DISTINCT substr(tarih, 1, 7) AS ay FROM islem "
                "ORDER BY ay DESC"
            )
        ]

    def ekstreler(self) -> list[Ekstre]:
        return [
            satirdan_ekstre(s) for s in self._b.execute(
                "SELECT * FROM ekstre ORDER BY son_isleme_zamani DESC"
            )
        ]
