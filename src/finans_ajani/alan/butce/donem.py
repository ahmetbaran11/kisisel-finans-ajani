"""Donem — bütçenin üzerinde hesaplandığı kapalı tarih aralığı.

Ay ve hafta sınırları alan bilgisidir, altyapı değil: "mart ayı" ne
SQLite'ın ne de arayüzün tanımlayacağı bir şeydir. Bu yüzden burada durur.

Aralık İKİ UCU DA DAHİLDİR (baslangic <= t <= bitis). Yarı açık aralık
(bitis hariç) daha yaygındır ama rapor metninde "01.03 - 31.03" yazıp
hesapta 31.03'ü dışarıda bırakmak, fark edilmesi en zor hatalardandır.
Kapalı aralık seçildi ve adı `icerir()` ile açıkça sorulur.
"""
from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum


class DonemTuru(Enum):
    AYLIK = "AYLIK"
    HAFTALIK = "HAFTALIK"

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class Donem:
    baslangic: date
    bitis: date
    etiket: str
    tur: DonemTuru

    def __post_init__(self) -> None:
        if self.bitis < self.baslangic:
            raise ValueError(
                f"dönem sonu başından önce olamaz: {self.baslangic} > {self.bitis}"
            )

    @classmethod
    def ay(cls, yil: int, ay: int) -> "Donem":
        son = calendar.monthrange(yil, ay)[1]
        return cls(
            baslangic=date(yil, ay, 1),
            bitis=date(yil, ay, son),
            etiket=f"{yil}-{ay:02d}",
            tur=DonemTuru.AYLIK,
        )

    @classmethod
    def ayi_iceren(cls, tarih: date) -> "Donem":
        return cls.ay(tarih.year, tarih.month)

    @classmethod
    def haftayi_iceren(cls, tarih: date) -> "Donem":
        """Pazartesi - Pazar. ISO hafta numarası etiket olur."""
        pazartesi = tarih - timedelta(days=tarih.weekday())
        pazar = pazartesi + timedelta(days=6)
        iso = pazartesi.isocalendar()
        return cls(
            baslangic=pazartesi,
            bitis=pazar,
            etiket=f"{iso.year}-H{iso.week:02d}",
            tur=DonemTuru.HAFTALIK,
        )

    def icerir(self, tarih: date) -> bool:
        return self.baslangic <= tarih <= self.bitis

    @property
    def gun_sayisi(self) -> int:
        return (self.bitis - self.baslangic).days + 1

    def __str__(self) -> str:
        return (
            f"{self.etiket} "
            f"({self.baslangic.strftime('%d.%m.%Y')} - "
            f"{self.bitis.strftime('%d.%m.%Y')})"
        )
