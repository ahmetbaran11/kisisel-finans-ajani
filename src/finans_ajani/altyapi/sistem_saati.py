"""Saat portunun gerçek gerçeklemesi."""
from __future__ import annotations

from datetime import datetime


class SistemSaati:
    def simdi(self) -> datetime:
        return datetime.now()


class SabitSaat:
    """Testler için: zaman donar, bayatlık eşiği sınanabilir."""

    def __init__(self, an: datetime) -> None:
        self.an = an

    def simdi(self) -> datetime:
        return self.an

    def ilerlet(self, **kwargs) -> None:
        from datetime import timedelta

        self.an = self.an + timedelta(**kwargs)
