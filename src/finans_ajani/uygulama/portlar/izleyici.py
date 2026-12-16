"""Dosya izleme portu — Observer kalıbının sözleşmesi (İster 3).

HATTIN İLK ADIMI BURADA BİTER. İzleyici yalnızca "şu dosya hazır" der;
onu okumaz, ayrıştırmaz, veritabanına yazmaz. Hocanın istediği ayrım
budur: izleme / içe aktarma / sınıflandırma / rapor ayrı adımlardır.

Ayrımın pratik kazancı: izleyiciyi hiç çalıştırmadan içe aktarmayı test
edebiliyoruz (bütün idempotentlik testleri böyle koşuyor), ve içe
aktarmayı hiç çalıştırmadan izleyiciyi test edebiliyoruz (aşağıdaki
dinleyici sahteleri).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Protocol, runtime_checkable


class OlayTuru(Enum):
    GELDI = "GELDI"      # klasörde ilk kez görüldü
    DEGISTI = "DEGISTI"  # daha önce görülmüştü, içeriği değişti

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True, slots=True)
class DosyaOlayi:
    yol: Path
    tur: OlayTuru
    boyut: int
    gorulme: datetime


@runtime_checkable
class OlayDinleyicisi(Protocol):
    """Observer. Dönüş değeri YOKTUR: dinleyici izleyiciyi yönlendiremez.

    Bir dinleyicinin patlaması diğerlerini susturmamalıdır; izleyici
    hataları yutar ve `hata_oldu` ile bildirir.
    """

    def dosya_hazir(self, olay: DosyaOlayi) -> None: ...

    def hata_oldu(self, olay: DosyaOlayi, hata: Exception) -> None: ...
