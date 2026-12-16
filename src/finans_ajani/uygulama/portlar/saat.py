"""Saat portu — zaman da bir bağımlılıktır (h2/h3: test edilebilirlik).

`datetime.now()` doğrudan çağrılırsa bayatlık eşiği testi yazılamaz.
"""
from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable


@runtime_checkable
class Saat(Protocol):
    def simdi(self) -> datetime: ...
