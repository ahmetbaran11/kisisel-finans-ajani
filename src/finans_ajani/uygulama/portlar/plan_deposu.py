"""PlanDeposu ve PanoSorgulari portları.

PlanDeposu kullanıcının elle girdiği maaş, limit, hedef ve ayarları
saklar. PanoSorgulari yalnızca OKUR: ekranın ihtiyaç duyduğu iki listeyi
verir ve `IslemDeposu` portunu ekran ihtiyacıyla şişirmemek için ayrıdır.
"""
from __future__ import annotations

from datetime import date
from typing import Protocol, runtime_checkable

from finans_ajani.alan.deger_nesneleri.para import Para
from finans_ajani.alan.varliklar.ekstre import Ekstre
from finans_ajani.alan.varliklar.plan import Hedef, MaasKaydi


@runtime_checkable
class PlanDeposu(Protocol):
    def maas(self, ay: str | None) -> MaasKaydi | None:
        """O ayın kaydı; `None` verilirse her ay için geçerli varsayılan."""
        ...

    def maas_yaz(self, ay: str | None, kayit: MaasKaydi) -> None: ...

    def maas_sil(self, ay: str | None) -> None: ...

    def limitler(self) -> dict[str, Para]:
        """Kategori kodu -> aylık limit. 'TOPLAM' anahtarı genel limittir."""
        ...

    def limitleri_yaz(self, limitler: dict[str, Para]) -> None: ...

    def hedefler(self) -> list[Hedef]: ...

    def hedef_ekle(
        self, ad: str, tutar: Para, biriken: Para, son_tarih: date | None
    ) -> None: ...

    def hedef_biriken_yaz(self, kimlik: int, biriken: Para) -> bool: ...

    def hedef_sil(self, kimlik: int) -> bool: ...

    def ayar(self, ad: str, varsayilan: str = "") -> str: ...

    def ayar_yaz(self, ad: str, deger: str) -> None: ...


@runtime_checkable
class PanoSorgulari(Protocol):
    def aylar(self) -> list[str]:
        """İçinde işlem bulunan aylar, YENİDEN ESKİYE ('2026-03')."""
        ...

    def ekstreler(self) -> list[Ekstre]:
        """Yüklenmiş ekstreler, son işlenen başta."""
        ...
