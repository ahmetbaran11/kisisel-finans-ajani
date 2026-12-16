"""GuvenSkoru — 0.0 ile 1.0 arasında kapalı aralık (sözleşme maddesi S2)."""
from __future__ import annotations

from dataclasses import dataclass


class GecersizGuvenHatasi(ValueError):
    """Güven skoru [0.0, 1.0] aralığının dışında."""


@dataclass(frozen=True, slots=True, order=True)
class GuvenSkoru:
    deger: float

    def __post_init__(self) -> None:
        if not isinstance(self.deger, (int, float)) or isinstance(self.deger, bool):
            raise GecersizGuvenHatasi(f"sayı olmalı, geldi: {self.deger!r}")
        if not (0.0 <= float(self.deger) <= 1.0):
            raise GecersizGuvenHatasi(f"0.0 <= g <= 1.0 olmalı, geldi: {self.deger}")

    @classmethod
    def yok(cls) -> "GuvenSkoru":
        """Karar verilemediğinde kullanılır (sözleşme maddesi S3)."""
        return cls(0.0)

    @classmethod
    def kesin(cls) -> "GuvenSkoru":
        return cls(1.0)

    def __float__(self) -> float:
        return float(self.deger)

    def __str__(self) -> str:
        return f"{self.deger:.2f}"
