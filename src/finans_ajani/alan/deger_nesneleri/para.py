"""Para — tutar için değer nesnesi (h2/h3: birim, ismin parçası olmalı).

Kayan nokta KULLANILMAZ. Tutarlar kuruş cinsinden tamsayıdır; 45,00 TL -> 4500.
Tutar DAİMA pozitiftir; gider/gelir ayrımı IslemYonu ile ayrı alanda tutulur
(ADR-0009: işaretli tutar ile yön alanının birlikte kullanılması, iki ayrı
doğruluk kaynağı yaratır ve bütçe toplamlarını sessizce bozar).
"""
from __future__ import annotations

from dataclasses import dataclass


class GecersizParaHatasi(ValueError):
    """Tutar sözleşmeye uymuyor."""


@dataclass(frozen=True, slots=True)
class Para:
    kurus: int
    birim: str = "TRY"

    def __post_init__(self) -> None:
        if not isinstance(self.kurus, int) or isinstance(self.kurus, bool):
            raise GecersizParaHatasi(f"kurus tamsayı olmalı, geldi: {self.kurus!r}")
        if self.kurus < 0:
            raise GecersizParaHatasi(
                f"Para daima pozitiftir; yön ayrı alanda tutulur. Geldi: {self.kurus}"
            )
        if not self.birim or len(self.birim) != 3:
            raise GecersizParaHatasi(f"birim üç harfli olmalı, geldi: {self.birim!r}")

    @classmethod
    def metinden(cls, ham: str, ondalik_ayraci: str = ",", birim: str = "TRY") -> "Para":
        """'-1.234,56' / '1234.56' gibi banka metinlerini Para'ya çevirir.

        İşaret YOK SAYILIR; yönü çağıran belirler.
        """
        metin = ham.strip().replace(" ", "").replace("\u00a0", "")
        metin = metin.lstrip("+-")
        binlik = "." if ondalik_ayraci == "," else ","
        metin = metin.replace(binlik, "")
        if ondalik_ayraci != ".":
            metin = metin.replace(ondalik_ayraci, ".")
        if not metin:
            raise GecersizParaHatasi(f"boş tutar: {ham!r}")
        try:
            tam, _, kesir = metin.partition(".")
            kesir = (kesir + "00")[:2]
            return cls(int(tam or "0") * 100 + int(kesir), birim)
        except ValueError as e:
            raise GecersizParaHatasi(f"tutar çözümlenemedi: {ham!r}") from e

    def __str__(self) -> str:
        return f"{self.kurus // 100},{self.kurus % 100:02d} {self.birim}"
