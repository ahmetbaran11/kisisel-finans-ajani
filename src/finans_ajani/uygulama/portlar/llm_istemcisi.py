"""LlmIstemcisi portu — model sunucusuyla konuşmanın soyutlaması.

LlmSiniflandirici'nin HTTP, JSON gövdesi, Ollama'nın uç nokta adresi gibi
şeyleri bilmesine gerek yoktur; onun işi istem kurmak ve cevabı yorumlamaktır.
Bu ayrım sayesinde:

  * sözleşme testi model sunucusu OLMADAN koşar (sahte istemci),
  * kaotik istemci ile S8 maddesi gerçekten sınanabilir,
  * Ollama'yı bulut sağlayıcıyla değiştirmek tek bir adaptör yazmaktır.

Son madde, "yerel model kullanıyoruz, maskelemeye gerek yok" itirazının
cevabıdır: gizlilik sınırı AĞ sınırı değil, PORT sınırıdır (ADR-0010).
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable

from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandiriciErisimHatasi,
)


class LlmZamanAsimiHatasi(SiniflandiriciErisimHatasi):
    """Model süre bütçesi içinde cevap vermedi."""


class LlmYanitHatasi(SiniflandiriciErisimHatasi):
    """Model cevap verdi ama cevap kullanılabilir değil."""


@runtime_checkable
class LlmIstemcisi(Protocol):
    @property
    def model_adi(self) -> str: ...

    def uret(self, istem: str, sure_butcesi_sn: float) -> str:
        """İstemi modele gönderir, ham metin cevabı döndürür.

        SÖZLEŞME:
          L1. Yalnızca `SiniflandiriciErisimHatasi` soyundan hata fırlatır.
          L2. `sure_butcesi_sn` aşılırsa `LlmZamanAsimiHatasi` fırlatır.
          L3. Dönen metnin GEÇERLİ JSON OLMASI GARANTİ DEĞİLDİR; doğrulama
              çağıranın işidir. Model halüsinasyonu bir ağ hatası değildir.
        """
        ...
