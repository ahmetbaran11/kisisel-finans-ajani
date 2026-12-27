"""Komut (Command) kalıbı — kategori düzeltme ve geri alma (İster 2).

NEDEN Command? Kullanıcının "bu işlem MARKET değil, YEMEK" düzeltmesi
doğrudan bir UPDATE olarak yazılsaydı geri alınamazdı. Command, eylemi bir
NESNEYE dönüştürür; nesnenin içinde hem ileri adım hem de ters adım vardır.
Geri alma, "ters SQL yazmak" değil, nesnenin kendi `geri_al()` metodudur.

h8/h9'daki uyarı: "Komut nesnesi işi KENDİ yapmaz, yapacak olanı bilir."
Burada da öyle: komut depoyu tanır, SQL'i değil.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Protocol, runtime_checkable


class KomutHatasi(Exception):
    """Komut yaşam döngüsü ihlali."""


class KayitDurumu(Enum):
    UYGULANDI = "UYGULANDI"
    GERI_ALINDI = "GERI_ALINDI"
    # Geri alındıktan SONRA yeni bir komut yapılınca ileri dal kopar;
    # o kayıtlar silinmez, iptal edilir (denetim izi korunur).
    IPTAL = "IPTAL"


@runtime_checkable
class Komut(Protocol):
    @property
    def tur(self) -> str: ...

    @property
    def aciklama(self) -> str: ...

    @property
    def hedef(self) -> str: ...

    def onceki_durum(self) -> dict[str, Any]: ...

    def yeni_durum(self) -> dict[str, Any]: ...

    def calistir(self) -> None: ...

    def geri_al(self) -> None: ...


@runtime_checkable
class KomutGunlugu(Protocol):
    """Komut geçmişinin KALICI kaydı.

    Bellekte tutulsaydı geri alma yalnızca tek bir çalıştırma içinde işe
    yarardı; web'de her istek ayrı bir bağlantıdır. Geçmişin kalıcı olması,
    "dün yaptığım düzeltmeyi bugün geri al" senaryosunu mümkün kılar.
    """

    def ekle(
        self, tur: str, hedef: str, onceki: dict, yeni: dict, zaman: datetime
    ) -> int: ...

    def son_uygulanan(self) -> dict | None: ...

    def son_geri_alinan(self) -> dict | None: ...

    def durum_degistir(self, kayit_id: int, durum: KayitDurumu) -> None: ...

    def yineleme_dalini_kes(self) -> int:
        """Geri alınmış kayıtları iptal eder; yineleme dalını koparır."""
        ...

    def kayitlar(self, adet: int = 20) -> list[dict]: ...
