"""Kullanıcının ELLE verdiği bilgiler: maaş kaydı ve birikim hedefi.

Ekstreden okunan her şey `Islem`'dir. Buradakiler ekstrede yazmaz;
kullanıcı söyler. İkisini ayrı tutmak, rapordaki bir rakamın bankadan mı
yoksa kullanıcıdan mı geldiğini her zaman söyleyebilmemizi sağlar.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from finans_ajani.alan.deger_nesneleri.para import Para


@dataclass(frozen=True, slots=True)
class MaasKaydi:
    """Bir ayın maaşı.

    `islem_anahtari` doluysa kullanıcı "ekstredeki şu gelir maaşımdı"
    demiştir: tutar zaten gelir toplamındadır ve İKİNCİ KEZ EKLENMEZ.
    Tutarın 0 olması da geçerli bir cevaptır: "bu ay maaşım yok".
    """

    tutar: Para
    islem_anahtari: str | None = None


@dataclass(frozen=True, slots=True)
class Hedef:
    kimlik: int
    ad: str
    tutar: Para
    biriken: Para
    son_tarih: date | None = None

    def __post_init__(self) -> None:
        if not self.ad.strip() or len(self.ad) > 60:
            raise ValueError("Hedefin adı 1-60 karakter olmalı.")
        if self.tutar.kurus <= 0:
            raise ValueError("Hedef tutarı sıfırdan büyük olmalı.")

    @property
    def oran(self) -> float:
        return self.biriken.kurus / self.tutar.kurus
