"""KategoriKodu — kapalı kategori sözlüğü.

Sözlüğün KAPALI olması mimari bir karardır (ADR-0003): LLM tabanlı
sınıflandırıcının uydurduğu (halüsinasyon) kategori, sözleşme testinin S1
maddesiyle yapısal olarak engellenir.
"""
from __future__ import annotations

from enum import Enum


class KategoriKodu(Enum):
    MARKET = "MARKET"
    ULASIM = "ULASIM"
    FATURA = "FATURA"
    TAKSIT = "TAKSIT"
    EGLENCE = "EGLENCE"
    SAGLIK = "SAGLIK"
    GIYIM = "GIYIM"
    EGITIM = "EGITIM"
    YEMEK = "YEMEK"
    KANTIN = "KANTIN"
    KIRA = "KIRA"
    GELIR = "GELIR"
    TRANSFER = "TRANSFER"
    DIGER = "DIGER"

    @classmethod
    def tum_kodlar(cls) -> tuple["KategoriKodu", ...]:
        return tuple(cls)

    def __str__(self) -> str:
        return self.value
