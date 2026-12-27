"""HafizaliSiniflandirici — aynı işyeri ikinci kez SORULMAZ.

Ayrı bir hafıza tablosu yoktur: daha önce verilmiş kararlar zaten
işlemlerin üzerinde durur ve oradan okunur. Bu yüzden bir düzeltme geri
alınınca hafıza da kendiliğinden eski hâline döner.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable

from finans_ajani.alan.deger_nesneleri.guven_skoru import GuvenSkoru
from finans_ajani.alan.deger_nesneleri.normalizasyon import isyeri_anahtari
from finans_ajani.alan.varliklar.islem import Islem
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaIstegi,
    SiniflandirmaSonucu,
    SiniflandiriciKaynagi,
    Yetenek,
)


class HafizaliSiniflandirici:
    def __init__(self, ad: str, oku: Callable[[], Iterable[Islem]]) -> None:
        self._ad = ad
        self._oku = oku
        self._bilinen: dict | None = None

    @property
    def ad(self) -> str:
        return f"hafiza({self._ad})"

    @property
    def yetenek(self) -> Yetenek:
        return Yetenek.BAZEN_DEVREDER

    @property
    def sure_butcesi_sn(self) -> float:
        return 0.5

    def siniflandir(self, istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu:
        if self._bilinen is None:
            # Eskiden yeniye okunur: çelişkide SON karar geçerlidir.
            self._bilinen = {
                (isyeri_anahtari(i.aciklama), i.yon): (i.kategori, i.guven)
                for i in self._oku()
            }
        anahtar = isyeri_anahtari(istek.aciklama)
        kategori, guven = self._bilinen.get((anahtar, istek.yon), (None, None))
        if not anahtar or kategori not in istek.sozluk:
            return SiniflandirmaSonucu.karar_veremedim("İşyeri ilk kez görülüyor.")
        return SiniflandirmaSonucu(
            kategori, guven or GuvenSkoru.yok(), SiniflandiriciKaynagi.HAFIZA,
            "Aynı işyeri daha önce böyle sınıflandırıldı.")
