"""KategoriDuzeltKomutu — kullanıcının elle düzeltmesi.

Düzeltme `ELLE` kaynağıyla yazılır. Bu önemlidir: doğruluk ölçümü (İster 4)
elle düzeltilmiş satırları otomatik kararlardan ayırabilmelidir, yoksa
kendi düzeltmelerimizi "model isabeti" sanarız.
"""
from __future__ import annotations

from typing import Any

from finans_ajani.alan.deger_nesneleri.guven_skoru import GuvenSkoru
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.uygulama.komutlar.komut import KomutHatasi

ELLE = "ELLE"


class KategoriDuzeltKomutu:
    def __init__(
        self,
        depo,                       # IslemDeposu portu
        islem_anahtari: str,
        yeni_kategori: KategoriKodu,
        onceki: dict[str, Any] | None = None,
    ) -> None:
        self._depo = depo
        self._islem_anahtari = islem_anahtari
        self._yeni = yeni_kategori
        # Geri alma için gereken önceki durum: ya dışarıdan (günlükten
        # okunarak) verilir, ya da `calistir` sırasında okunur.
        self._onceki = onceki

    @property
    def tur(self) -> str:
        return "kategori_duzelt"

    @property
    def hedef(self) -> str:
        return self._islem_anahtari

    @property
    def aciklama(self) -> str:
        eski = (self._onceki or {}).get("kategori") or "(yok)"
        return f"{self._islem_anahtari[:8]}: {eski} -> {self._yeni.value}"

    def onceki_durum(self) -> dict[str, Any]:
        return dict(self._onceki or {})

    def yeni_durum(self) -> dict[str, Any]:
        return {"kategori": self._yeni.value, "guven": 1.0, "kaynak": ELLE}

    # ------------------------------------------------------------------
    def calistir(self) -> None:
        islem = self._depo.bul(self._islem_anahtari)
        if islem is None:
            raise KomutHatasi(f"İşlem bulunamadı: {self._islem_anahtari}")
        if self._onceki is None:
            self._onceki = {
                "kategori": islem.kategori.value if islem.kategori else None,
                "guven": float(islem.guven) if islem.guven is not None else None,
                "kaynak": islem.kategori_kaynagi,
            }
        self._depo.kategori_guncelle(
            self._islem_anahtari, self._yeni, GuvenSkoru.kesin(), ELLE
        )

    def geri_al(self) -> None:
        if self._onceki is None:
            raise KomutHatasi(
                "Çalıştırılmamış komut geri alınamaz: önceki durum bilinmiyor."
            )
        kategori = self._onceki.get("kategori")
        guven = self._onceki.get("guven")
        self._depo.kategori_guncelle(
            self._islem_anahtari,
            KategoriKodu(kategori) if kategori else None,
            GuvenSkoru(guven) if guven is not None else None,
            self._onceki.get("kaynak"),
        )
