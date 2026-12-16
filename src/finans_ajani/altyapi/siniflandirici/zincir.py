"""ZincirSiniflandirici — Chain of Responsibility (İster 2).

KURAL -> (LLM) -> VARSAYILAN

Her halka ya kararı verir ya bir sonrakine devreder. Devretme koşulu iki
tanedir: halka "karar veremedim" demiştir (kaynak = VARSAYILAN), ya da
verdiği kararın güveni eşiğin altındadır.

NEDEN zincir, basit bir if/else yerine? Çünkü halka sayısı ve sırası
YAPILANDIRMADIR, kod değil. Yalnız kural, yalnız LLM, veya ikisi birden —
üçü de aynı koda dokunmadan kurulabilir. Doğruluk ölçümü (İster 4) tam
olarak bu üç dizilimi karşılaştırır.

DİKKAT: Zincir kendisi de bir `Siniflandirici`dir. Çağıran, elinde tek bir
halka mı yoksa bütün bir zincir mi tuttuğunu bilmez (Composite ile aynı
fikir). Bu sayede sözleşme testi zincire de uygulanabilir.
"""
from __future__ import annotations

from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaHatasi,
    SiniflandirmaIstegi,
    SiniflandirmaSonucu,
    Siniflandirici,
    Yetenek,
)

VARSAYILAN_ESIK = 0.5


class ZincirSiniflandirici:
    def __init__(
        self,
        halkalar: list[Siniflandirici],
        esik: float = VARSAYILAN_ESIK,
        hatalari_yut: bool = True,
    ) -> None:
        if not halkalar:
            raise ValueError("Zincir en az bir halka ister")
        self._halkalar = list(halkalar)
        self._esik = esik
        # Bir halkanın çökmesi bütün hattı durdurmamalı (S8). Hata yutulur
        # ama KAYBOLMAZ: gerekçe alanında taşınır ve raporda görünür.
        self._hatalari_yut = hatalari_yut

    @property
    def ad(self) -> str:
        return "zincir(" + " -> ".join(h.ad for h in self._halkalar) + ")"

    @property
    def yetenek(self) -> Yetenek:
        """Zincirin yeteneği SON halkasının yeteneğidir.

        Son halka devredebiliyorsa zincir de devredebilir; devredeceği kimse
        olmadığı için sonuç "karar veremedim" olur.
        """
        return self._halkalar[-1].yetenek

    @property
    def sure_butcesi_sn(self) -> float:
        return sum(h.sure_butcesi_sn for h in self._halkalar)

    @property
    def halkalar(self) -> tuple[Siniflandirici, ...]:
        return tuple(self._halkalar)

    def siniflandir(self, istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu:
        son = SiniflandirmaSonucu.karar_veremedim("Zincir boş çalıştı.")
        hatalar: list[str] = []

        for halka in self._halkalar:
            try:
                sonuc = halka.siniflandir(istek)
            except SiniflandirmaHatasi as hata:
                if not self._hatalari_yut:
                    raise
                hatalar.append(f"{halka.ad}: {hata}")
                continue

            son = sonuc
            if sonuc.karar_verildi and float(sonuc.guven) >= self._esik:
                return self._gerekceyi_zenginlestir(sonuc, halka, hatalar)

        return self._gerekceyi_zenginlestir(son, None, hatalar)

    @staticmethod
    def _gerekceyi_zenginlestir(
        sonuc: SiniflandirmaSonucu, halka, hatalar: list[str]
    ) -> SiniflandirmaSonucu:
        parcalar = []
        if halka is not None:
            parcalar.append(f"[{halka.ad}]")
        if sonuc.gerekce:
            parcalar.append(sonuc.gerekce)
        if hatalar:
            parcalar.append("atlanan halkalar -> " + "; ".join(hatalar))
        from dataclasses import replace

        return replace(sonuc, gerekce=" ".join(parcalar))
