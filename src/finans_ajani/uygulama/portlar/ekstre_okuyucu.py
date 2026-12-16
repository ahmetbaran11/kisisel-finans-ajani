"""EkstreOkuyucu portu — Adapter kalıbının sözleşmesi (İster 2).

Use-case katmanı CSV, PDF veya banka biçimlerini TANIMAZ. Yalnızca bu portu
bilir; her biçim için bir adaptör yazılır ve hepsi aynı kanonik satırı üretir.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable, Protocol, runtime_checkable

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.para import Para


class EkstreOkumaHatasi(Exception):
    """Bütün okuma hatalarının tabanı. Use-case YALNIZCA bunu yakalar."""


class BicimTaninmadiHatasi(EkstreOkumaHatasi):
    """Hiçbir adaptör bu dosyayı tanımadı."""


class BozukEkstreHatasi(EkstreOkumaHatasi):
    """Biçim tanındı ama içerik çözümlenemedi."""


@dataclass(frozen=True, slots=True)
class HamSatir:
    """Bütün biçimlerin indirgendiği KANONİK satır.

    Adaptörün tek işi budur: banka biçimini buna çevirmek. Tarih biçimi,
    ondalık ayracı, sütun adları, borç/alacak işareti farkları adaptörde kalır.
    """

    tarih: date
    aciklama: str
    tutar: Para
    yon: IslemYonu
    banka_referans_no: str | None = None
    karsi_taraf: str | None = None
    kanal: str | None = None
    dosya_ici_sira: int = 0


@dataclass(frozen=True, slots=True)
class OkunanEkstre:
    profil_adi: str
    satirlar: tuple[HamSatir, ...]

    @property
    def donem_baslangic(self) -> date | None:
        return min((s.tarih for s in self.satirlar), default=None)

    @property
    def donem_bitis(self) -> date | None:
        return max((s.tarih for s in self.satirlar), default=None)


@runtime_checkable
class EkstreOkuyucu(Protocol):
    """Bir ekstre dosyasını kanonik satırlara çevirir.

    SÖZLEŞME:
      O1. `tanir()` yan etkisizdir ve dosyayı değiştirmez.
      O2. `oku()` yalnızca EkstreOkumaHatasi soyundan hata fırlatır.
      O3. Dönen her HamSatir'in tutarı POZİTİFTİR; yön `yon` alanındadır.
      O4. `dosya_ici_sira` dosyadaki fiziksel sırayı korur (0'dan başlar).
    """

    @property
    def profil_adi(self) -> str: ...

    def tanir(self, yol: Path) -> bool: ...

    def oku(self, yol: Path) -> Iterable[HamSatir]: ...
