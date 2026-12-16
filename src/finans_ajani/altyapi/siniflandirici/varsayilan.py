"""VarsayilanSiniflandirici — zincirin son halkası.

Hiçbir şey bilmez, her zaman "karar veremedim" der. Varlık sebebi, use-case
katmanının `None` ile veya "hiç sonuç yok" durumuyla uğraşmamasıdır: sorunun
cevabı daima bir `SiniflandirmaSonucu` nesnesidir (S3).

Bu, Null Object kalıbının yalın bir örneğidir ve ayrı bir kalıp fişi
açmayı hak edecek kadar büyük değildir; Chain of Responsibility fişinin
"zincirin sonu" alt başlığında anılır.
"""
from __future__ import annotations

from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaIstegi,
    SiniflandirmaSonucu,
    Yetenek,
)


class VarsayilanSiniflandirici:
    @property
    def ad(self) -> str:
        return "varsayilan"

    @property
    def yetenek(self) -> Yetenek:
        return Yetenek.BAZEN_DEVREDER

    @property
    def sure_butcesi_sn(self) -> float:
        return 0.01

    def siniflandir(self, istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu:
        return SiniflandirmaSonucu.karar_veremedim(
            "Zincirin hiçbir halkası karar veremedi."
        )
