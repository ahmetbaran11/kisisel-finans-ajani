"""Kimlik portları — kullanıcı deposu, oturum deposu, parola özetleyici.

Use-case katmanı ne SQLite'ı ne de scrypt'i tanır. Özetleyicinin ayrı bir
port olması testleri de hızlandırır: gerçek scrypt kasıtlı olarak yavaştır.
"""
from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable

from finans_ajani.alan.varliklar.kullanici import Kullanici


class KullaniciAdiAlinmis(Exception):
    """Kullanıcı adı benzersizliği DEPODA zorlanır, önceden sorularak değil.

    "Önce sor, sonra ekle" iki eşzamanlı kayıtta ikisine de "boş" der.
    """


@runtime_checkable
class KullaniciDeposu(Protocol):
    def ekle(self, kullanici: Kullanici) -> None: ...

    def ada_gore(self, kullanici_adi: str) -> Kullanici | None: ...

    def kimlige_gore(self, kimlik: str) -> Kullanici | None: ...

    def parola_yaz(
        self, kimlik: str, parola_ozeti: str, kurtarma_ozeti: str
    ) -> None: ...


@runtime_checkable
class OturumDeposu(Protocol):
    """Jetonun kendisini değil ÖZETİNİ alır ve saklar."""

    def ac(self, jeton_ozeti: str, kimlik: str, bitis: datetime) -> None: ...

    def kimlik_bul(self, jeton_ozeti: str, simdi: datetime) -> str | None: ...

    def kapat(self, jeton_ozeti: str) -> None: ...

    def hepsini_kapat(self, kimlik: str) -> None: ...


@runtime_checkable
class ParolaOzetleyici(Protocol):
    def ozetle(self, parola: str) -> str: ...

    def dogrula(self, parola: str, ozet: str) -> bool: ...
