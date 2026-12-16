"""Kural tabanlı sınıflandırıcı — portun BİRİNCİ gerçeklemesi (İster 1).

Deterministiktir, hızlıdır, açıklanabilirdir: her kararın yanında onu
tetikleyen kuralın insan okunur metni döner. Bedeli, kural listesinin dışına
çıkamamasıdır — "KAMPUS KAFE" listede yoksa karar veremez ve devreder.

Kural dosyası GEÇ yüklenir (ilk `siniflandir` çağrısında). Böylece bozuk bir
kural dosyası, kurulum anında değil, PORT SINIRINDA ve
`SiniflandirmaHatasi` olarak görünür — sözleşme maddesi S5 bunu şart koşar.
"""
from __future__ import annotations

from pathlib import Path

from finans_ajani.altyapi.siniflandirici.kural_okuyucu import (
    Kural,
    kurallari_oku,
)
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaIstegi,
    SiniflandirmaSonucu,
    SiniflandiriciKaynagi,
    Yetenek,
)


class KuralTabanliSiniflandirici:
    def __init__(self, kural_dosyasi: Path, sure_butcesi_sn: float = 0.5) -> None:
        self._dosya = Path(kural_dosyasi)
        self._kurallar: tuple[Kural, ...] | None = None
        self._butce = sure_butcesi_sn

    @property
    def ad(self) -> str:
        return "kural-tabanli"

    @property
    def yetenek(self) -> Yetenek:
        # Kural listesinde olmayan bir işyerinde karar veremez ve devreder.
        return Yetenek.BAZEN_DEVREDER

    @property
    def sure_butcesi_sn(self) -> float:
        return self._butce

    @property
    def kurallar(self) -> tuple[Kural, ...]:
        if self._kurallar is None:
            self._kurallar = kurallari_oku(self._dosya)
        return self._kurallar

    def siniflandir(self, istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu:
        sozluk = set(istek.sozluk)
        for kural in self.kurallar:
            # S1: sözlük dışı kategori ÜRETİLMEZ. Kural eşleşse bile
            # kategorisi bu isteğin sözlüğünde yoksa kural atlanır.
            if kural.kategori not in sozluk:
                continue
            if kural.belirtim.saglar(istek):
                return SiniflandirmaSonucu(
                    kategori=kural.kategori,
                    guven=kural.guven,
                    kaynak=SiniflandiriciKaynagi.KURAL,
                    gerekce=f"{kural.ad}: {kural.belirtim.metin()}",
                )
        return SiniflandirmaSonucu.karar_veremedim(
            f"{len(self.kurallar)} kuralın hiçbiri eşleşmedi."
        )
