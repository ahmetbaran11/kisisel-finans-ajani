"""Kullanıcı ve oturum deposu — AYRI bir veritabanı dosyası.

Kimlik verisi (kullanicilar.db) ile finans verisi (kişi başına finans.db)
aynı dosyada durmaz: giriş kontrolü yapan kod hiçbir işlem satırını
göremez, finans kodu da hiçbir parola özetini (ADR-0018'in devamı).
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from finans_ajani.alan.varliklar.kullanici import Kullanici
from finans_ajani.uygulama.portlar.kimlik import KullaniciAdiAlinmis

SEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS kullanici (
    kimlik           TEXT PRIMARY KEY,
    kullanici_adi    TEXT NOT NULL UNIQUE,
    ad_soyad         TEXT NOT NULL,
    eposta           TEXT NOT NULL DEFAULT '',
    parola_ozeti     TEXT NOT NULL,
    kurtarma_ozeti   TEXT NOT NULL,
    olusturma_zamani TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS oturum (
    jeton_ozeti TEXT PRIMARY KEY,
    kimlik      TEXT NOT NULL REFERENCES kullanici (kimlik) ON DELETE CASCADE,
    bitis       TEXT NOT NULL
);
"""


def kullanici_baglantisi_ac(yol: Path | str) -> sqlite3.Connection:
    Path(yol).parent.mkdir(parents=True, exist_ok=True)
    baglanti = sqlite3.connect(str(yol), isolation_level=None)
    baglanti.row_factory = sqlite3.Row
    baglanti.executescript(SEMA)
    return baglanti


class SqliteKullaniciDeposu:
    def __init__(self, baglanti: sqlite3.Connection) -> None:
        self._b = baglanti

    def ekle(self, kullanici: Kullanici) -> None:
        try:
            self._b.execute(
                "INSERT INTO kullanici VALUES (?,?,?,?,?,?,?)",
                (kullanici.kimlik, kullanici.kullanici_adi, kullanici.ad_soyad,
                 kullanici.eposta, kullanici.parola_ozeti,
                 kullanici.kurtarma_ozeti,
                 kullanici.olusturma_zamani.isoformat()),
            )
        except sqlite3.IntegrityError as hata:
            raise KullaniciAdiAlinmis(
                "Bu kullanıcı adı alınmış, başka bir ad deneyin."
            ) from hata

    def ada_gore(self, kullanici_adi: str) -> Kullanici | None:
        return self._bul("kullanici_adi", kullanici_adi)

    def kimlige_gore(self, kimlik: str) -> Kullanici | None:
        return self._bul("kimlik", kimlik)

    def parola_yaz(
        self, kimlik: str, parola_ozeti: str, kurtarma_ozeti: str
    ) -> None:
        self._b.execute(
            """UPDATE kullanici SET parola_ozeti = ?, kurtarma_ozeti = ?
               WHERE kimlik = ?""",
            (parola_ozeti, kurtarma_ozeti, kimlik),
        )

    def _bul(self, sutun: str, deger: str) -> Kullanici | None:
        # `sutun` yalnızca bu sınıfın iki sabitinden gelir, girdiden değil.
        s = self._b.execute(
            f"SELECT * FROM kullanici WHERE {sutun} = ?", (deger,)
        ).fetchone()
        if s is None:
            return None
        return Kullanici(
            s["kimlik"], s["kullanici_adi"], s["ad_soyad"], s["eposta"],
            s["parola_ozeti"], s["kurtarma_ozeti"],
            datetime.fromisoformat(s["olusturma_zamani"]),
        )


class SqliteOturumDeposu:
    def __init__(self, baglanti: sqlite3.Connection) -> None:
        self._b = baglanti

    def ac(self, jeton_ozeti: str, kimlik: str, bitis: datetime) -> None:
        self._b.execute(
            "INSERT INTO oturum VALUES (?,?,?)",
            (jeton_ozeti, kimlik, bitis.isoformat()),
        )

    def kimlik_bul(self, jeton_ozeti: str, simdi: datetime) -> str | None:
        satir = self._b.execute(
            "SELECT kimlik, bitis FROM oturum WHERE jeton_ozeti = ?",
            (jeton_ozeti,),
        ).fetchone()
        if satir is None:
            return None
        if datetime.fromisoformat(satir["bitis"]) <= simdi:
            self.kapat(jeton_ozeti)
            return None
        return satir["kimlik"]

    def kapat(self, jeton_ozeti: str) -> None:
        self._b.execute(
            "DELETE FROM oturum WHERE jeton_ozeti = ?", (jeton_ozeti,)
        )

    def hepsini_kapat(self, kimlik: str) -> None:
        self._b.execute("DELETE FROM oturum WHERE kimlik = ?", (kimlik,))
