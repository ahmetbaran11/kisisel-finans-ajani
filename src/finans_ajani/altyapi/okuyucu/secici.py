"""Okuyucu seçici — kayıt defteri (registry).

Bu AYRI BİR KALIP DEĞİLDİR. GoF Factory Method değil, basit bir kayıt
defteridir; Adapter kalıp fişinin "adaptör seçimi" alt başlığıdır. Kalıp
sayısını şişirmemek bilinçli bir karardır (h7/h10: yanlış yerdeki kalıp bir
anti-kalıptır).
"""
from __future__ import annotations

from pathlib import Path

from finans_ajani.uygulama.portlar.ekstre_okuyucu import (
    BicimTaninmadiHatasi,
    EkstreOkuyucu,
)


class OkuyucuSecici:
    def __init__(self, okuyucular: list[EkstreOkuyucu]) -> None:
        self._okuyucular = list(okuyucular)

    def sec(self, yol: Path) -> EkstreOkuyucu:
        for okuyucu in self._okuyucular:
            if okuyucu.tanir(yol):
                return okuyucu
        bilinen = ", ".join(o.profil_adi for o in self._okuyucular)
        raise BicimTaninmadiHatasi(
            f"{yol.name}: ekstre biçimi tanınmadı. Okunabilen biçimler: {bilinen}"
        )

    @property
    def profiller(self) -> tuple[str, ...]:
        return tuple(o.profil_adi for o in self._okuyucular)
