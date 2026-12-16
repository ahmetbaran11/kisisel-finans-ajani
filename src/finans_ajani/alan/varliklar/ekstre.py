"""Ekstre — işlenen bir ekstre dosyasının kaydı (İslenenEkstre).

Dosyanın ADI veya YOLU asla kimlik değildir; kimlik yalnızca içerik özetidir.
Aynı dosya farklı adla kopyalansa bile aynı ekstredir.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from finans_ajani.alan.varliklar.ekstre_durumu import Durum, EkstreDurumu


@dataclass(frozen=True, slots=True)
class Ekstre:
    icerik_ozeti: str            # SHA-256, BİRİNCİL ANAHTAR
    hesap_id: str
    ilk_gorulen_ad: str
    boyut: int
    kaynak_profil: str
    durum: Durum
    deneme_sayisi: int = 0
    dosya_yolu: str = ""
    ilk_isleme_zamani: datetime | None = None
    son_isleme_zamani: datetime | None = None
    donem_baslangic: date | None = None
    donem_bitis: date | None = None
    not_metni: str = ""

    @property
    def durum_nesnesi(self) -> EkstreDurumu:
        return EkstreDurumu(self.durum, self.son_isleme_zamani)
