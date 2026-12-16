"""ButceKalemi — bir bütçe kuralı (İster 2: Specification).

Hocanın istediği kullanım tam olarak budur: "bütçe kuralları için
Specification". Kalemin KAPSAMI bir Belirtim'dir, yani şu üçü aynı
mekanizmayla yazılır ve `&`, `|`, `~` ile birleştirilebilir:

    "MARKET kategorisi"                 -> KategoriEsittir(MARKET)
    "MARKET veya YEMEK"                 -> KategoriEsittir(M) | KategoriEsittir(Y)
    "EGLENCE ama abonelikler hariç"     -> KategoriEsittir(E) & ~AciklamaIcerir("abonelik")

Kapsamın Belirtim olmasının bedeli, kategoriye göre basit bir sözlük
toplamından daha fazla kod yazmaktır. Kazancı, üçüncü örnek: "abonelikler
hariç" isteği geldiğinde bütçe motoru DEĞİŞMEZ, yalnızca veri değişir.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from finans_ajani.alan.butce.donem import Donem, DonemTuru
from finans_ajani.alan.deger_nesneleri.para import Para
from finans_ajani.alan.kurallar.belirtim import Belirtim

# Limitin bu oranına gelince uyarılır. "Aştıktan sonra haber vermek"
# bütçenin işine yaramaz; eşik, davranış değiştirmeye vakit kalsın diyedir.
UYARI_ORANI = 0.8


class ButceSeviyesi(Enum):
    IYI = "IYI"
    UYARI = "UYARI"
    ASILDI = "ASILDI"

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class ButceKalemi:
    ad: str
    kapsam: Belirtim
    limit: Para
    tur: DonemTuru = DonemTuru.AYLIK

    def __post_init__(self) -> None:
        if not self.ad.strip():
            raise ValueError("bütçe kaleminin adı olmalı")
        if self.limit.kurus <= 0:
            raise ValueError(f"'{self.ad}' limiti sıfırdan büyük olmalı")

    def kapsiyor_mu(self, islem) -> bool:
        return self.kapsam.saglar(islem)


@dataclass(frozen=True, slots=True)
class ButceDurumu:
    """Bir kalemin bir dönemdeki durumu — salt okunur sonuç nesnesi."""

    kalem: ButceKalemi
    donem: Donem
    harcanan: Para
    islem_sayisi: int

    @property
    def limit(self) -> Para:
        return self.kalem.limit

    @property
    def oran(self) -> float:
        return self.harcanan.kurus / self.limit.kurus

    @property
    def kalan_kurus(self) -> int:
        """Aşıldıysa NEGATİF. Para kullanılmaz: Para daima pozitiftir."""
        return self.limit.kurus - self.harcanan.kurus

    @property
    def seviye(self) -> ButceSeviyesi:
        if self.harcanan.kurus > self.limit.kurus:
            return ButceSeviyesi.ASILDI
        if self.oran >= UYARI_ORANI:
            return ButceSeviyesi.UYARI
        return ButceSeviyesi.IYI

    @property
    def asildi_mi(self) -> bool:
        return self.seviye is ButceSeviyesi.ASILDI
