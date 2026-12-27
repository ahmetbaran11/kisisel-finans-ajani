"""IslemDeposu ve EkstreDeposu portlarının SQLite gerçeklemeleri."""
from __future__ import annotations

import sqlite3
from datetime import date
from typing import Iterable

from finans_ajani.alan.varliklar.ekstre import Ekstre
from finans_ajani.alan.varliklar.islem import Islem
from finans_ajani.altyapi.depo.esleyiciler import (
    ekstre_satirina,
    islem_satirina,
    satirdan_ekstre,
)

_PARCA = 400  # SQLite değişken sınırına takılmamak için


def _parcala(ogeler: list[str]):
    for i in range(0, len(ogeler), _PARCA):
        yield ogeler[i:i + _PARCA]


class SqliteIslemDeposu:
    def __init__(self, baglanti: sqlite3.Connection) -> None:
        self._b = baglanti

    def ekle_toplu(self, islemler: Iterable[Islem]) -> int:
        satirlar = [islem_satirina(i) for i in islemler]
        if not satirlar:
            return 0
        self._b.executemany(
            """INSERT INTO islem (
                   islem_anahtari, grup_anahtari, ordinal, anahtar_surumu,
                   banka_ref_anahtari, banka_referans_no, hesap_id, tarih,
                   aciklama, tutar_kurus, para_birimi, yon, karsi_taraf, kanal,
                   kategori, guven, kategori_kaynagi, kaynak_ekstre_ozeti)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            satirlar,
        )
        return len(satirlar)

    def grup_sayilari(self, grup_anahtarlari: Iterable[str]) -> dict[str, int]:
        anahtarlar = list(dict.fromkeys(grup_anahtarlari))
        sonuc: dict[str, int] = {}
        for parca in _parcala(anahtarlar):
            yer = ",".join("?" * len(parca))
            for satir in self._b.execute(
                f"""SELECT grup_anahtari, COUNT(*) AS adet FROM islem
                    WHERE grup_anahtari IN ({yer}) GROUP BY grup_anahtari""",
                parca,
            ):
                sonuc[satir["grup_anahtari"]] = satir["adet"]
        return sonuc

    def grup_max_ordinal(self, grup_anahtarlari: Iterable[str]) -> dict[str, int]:
        anahtarlar = list(dict.fromkeys(grup_anahtarlari))
        sonuc: dict[str, int] = {}
        for parca in _parcala(anahtarlar):
            yer = ",".join("?" * len(parca))
            for satir in self._b.execute(
                f"""SELECT grup_anahtari, MAX(ordinal) AS enbuyuk FROM islem
                    WHERE grup_anahtari IN ({yer}) GROUP BY grup_anahtari""",
                parca,
            ):
                sonuc[satir["grup_anahtari"]] = satir["enbuyuk"] or 0
        return sonuc

    def ref_anahtarlarinin_gruplari(
        self, ref_anahtarlari: Iterable[str]
    ) -> dict[str, str]:
        anahtarlar = [a for a in dict.fromkeys(ref_anahtarlari) if a]
        sonuc: dict[str, str] = {}
        for parca in _parcala(anahtarlar):
            yer = ",".join("?" * len(parca))
            for satir in self._b.execute(
                f"""SELECT banka_ref_anahtari, grup_anahtari FROM islem
                    WHERE banka_ref_anahtari IN ({yer})""",
                parca,
            ):
                sonuc[satir["banka_ref_anahtari"]] = satir["grup_anahtari"]
        return sonuc

    def donem_toplami(self, hesap_id: str, baslangic: date, bitis: date) -> int:
        satir = self._b.execute(
            """SELECT COALESCE(SUM(CASE WHEN yon = 'BORC'
                                        THEN -tutar_kurus ELSE tutar_kurus END), 0)
                      AS toplam
               FROM islem
               WHERE hesap_id = ? AND tarih BETWEEN ? AND ?""",
            (hesap_id, baslangic.isoformat(), bitis.isoformat()),
        ).fetchone()
        return int(satir["toplam"])

    def donem_islemleri(
        self, baslangic: date, bitis: date, hesap_id: str | None = None
    ) -> list[Islem]:
        from finans_ajani.altyapi.depo.esleyiciler import satirdan_islem

        sorgu = "SELECT * FROM islem WHERE tarih BETWEEN ? AND ?"
        parametreler: tuple = (baslangic.isoformat(), bitis.isoformat())
        if hesap_id:
            sorgu += " AND hesap_id = ?"
            parametreler += (hesap_id,)
        sorgu += " ORDER BY tarih, ordinal"
        return [satirdan_islem(s) for s in self._b.execute(sorgu, parametreler)]

    def donem_sayisi(self, hesap_id: str, baslangic: date, bitis: date) -> int:
        satir = self._b.execute(
            """SELECT COUNT(*) AS adet FROM islem
               WHERE hesap_id = ? AND tarih BETWEEN ? AND ?""",
            (hesap_id, baslangic.isoformat(), bitis.isoformat()),
        ).fetchone()
        return int(satir["adet"])

    def bul(self, islem_anahtari: str) -> Islem | None:
        from finans_ajani.altyapi.depo.esleyiciler import satirdan_islem

        satir = self._b.execute(
            "SELECT * FROM islem WHERE islem_anahtari = ?", (islem_anahtari,)
        ).fetchone()
        return satirdan_islem(satir) if satir else None

    def onek_ile_bul(self, onek: str) -> list[Islem]:
        from finans_ajani.altyapi.depo.esleyiciler import satirdan_islem

        if not onek:
            return []
        # LIKE joker karakterleri kaçırılır: kullanıcı '%' yazarsa bütün
        # tabloyu seçmesin.
        temiz = onek.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return [
            satirdan_islem(s)
            for s in self._b.execute(
                "SELECT * FROM islem WHERE islem_anahtari LIKE ? ESCAPE '\\' "
                "ORDER BY tarih, ordinal LIMIT 10",
                (temiz + "%",),
            )
        ]

    def siniflandirilmamislar(self, hesap_id: str | None = None) -> list[Islem]:
        from finans_ajani.altyapi.depo.esleyiciler import satirdan_islem

        sorgu = "SELECT * FROM islem WHERE kategori IS NULL"
        parametreler: tuple = ()
        if hesap_id:
            sorgu += " AND hesap_id = ?"
            parametreler = (hesap_id,)
        sorgu += " ORDER BY tarih, ordinal"
        return [satirdan_islem(s) for s in self._b.execute(sorgu, parametreler)]

    def ekstre_islemleri(self, icerik_ozeti: str) -> list[Islem]:
        from finans_ajani.altyapi.depo.esleyiciler import satirdan_islem

        return [satirdan_islem(s) for s in self._b.execute(
            "SELECT * FROM islem WHERE kaynak_ekstre_ozeti = ?",
            (icerik_ozeti,))]

    def kaynaktan_siniflandirilanlar(self, kaynak: str) -> list[Islem]:
        from finans_ajani.altyapi.depo.esleyiciler import satirdan_islem

        return [satirdan_islem(s) for s in self._b.execute(
            "SELECT * FROM islem WHERE kategori_kaynagi = ? "
            "AND kategori IS NOT NULL ORDER BY tarih, ordinal", (kaynak,))]

    def kategori_guncelle(
        self, islem_anahtari: str, kategori, guven, kaynak
    ) -> None:
        self._b.execute(
            """UPDATE islem
                  SET kategori = ?, guven = ?, kategori_kaynagi = ?
                WHERE islem_anahtari = ?""",
            (
                kategori.value if kategori is not None else None,
                float(guven) if guven is not None else None,
                kaynak,
                islem_anahtari,
            ),
        )

    def sil(self, islem_anahtarlari: Iterable[str]) -> int:
        silinen = 0
        for parca in _parcala(list(islem_anahtarlari)):
            yer = ",".join("?" * len(parca))
            silinen += self._b.execute(
                f"DELETE FROM islem WHERE islem_anahtari IN ({yer})", parca
            ).rowcount
        return silinen

    def tumu(self) -> list[Islem]:
        from finans_ajani.altyapi.depo.esleyiciler import satirdan_islem

        return [
            satirdan_islem(s)
            for s in self._b.execute("SELECT * FROM islem ORDER BY tarih, ordinal")
        ]


class SqliteEkstreDeposu:
    def __init__(self, baglanti: sqlite3.Connection) -> None:
        self._b = baglanti

    def bul(self, icerik_ozeti: str) -> Ekstre | None:
        satir = self._b.execute(
            "SELECT * FROM ekstre WHERE icerik_ozeti = ?", (icerik_ozeti,)
        ).fetchone()
        return satirdan_ekstre(satir) if satir else None

    def kaydet(self, ekstre: Ekstre) -> None:
        self._b.execute(
            """INSERT INTO ekstre (
                   icerik_ozeti, hesap_id, ilk_gorulen_ad, boyut, kaynak_profil,
                   durum, deneme_sayisi, dosya_yolu, ilk_isleme_zamani,
                   son_isleme_zamani, donem_baslangic, donem_bitis, not_metni)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(icerik_ozeti) DO UPDATE SET
                   durum             = excluded.durum,
                   deneme_sayisi     = excluded.deneme_sayisi,
                   dosya_yolu        = excluded.dosya_yolu,
                   son_isleme_zamani = excluded.son_isleme_zamani,
                   donem_baslangic   = excluded.donem_baslangic,
                   donem_bitis       = excluded.donem_bitis,
                   not_metni         = excluded.not_metni""",
            ekstre_satirina(ekstre),
        )
