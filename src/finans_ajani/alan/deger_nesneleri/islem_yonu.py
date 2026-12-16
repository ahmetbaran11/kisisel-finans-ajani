"""IslemYonu — paranın yönü. Tutarın işareti yerine kullanılır."""
from __future__ import annotations

from enum import Enum


class IslemYonu(Enum):
    BORC = "BORC"      # hesaptan çıkan — gider
    ALACAK = "ALACAK"  # hesaba giren — gelir

    @property
    def giderdir(self) -> bool:
        return self is IslemYonu.BORC

    def __str__(self) -> str:
        return self.value
