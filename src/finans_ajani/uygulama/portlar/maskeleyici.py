"""Maskeleyici portu — gizlilik sınırı (İster 4).

NEDEN port metin değil, İSTEK NESNESİ alır? Çünkü istekte kişisel veri
taşıyabilen DÖRT alan var: `aciklama`, `karsi_taraf`, `kanal` ve dolaylı
olarak tutar+tarih bileşimi. İlk tasarımda port `str` alıyordu ve
`karsi_taraf` (EFT alıcısının adı soyadı) hiç maskelenmiyordu — denetimde
yakalanan gerçek bir kusurdu. Nesne almak, kapsamın sessizce daralmasını
yapısal olarak engeller; `tests/gizlilik` ayrıca `dataclasses.fields` ile
alan kapsamını denetler.

TEK YÖNLÜDÜR. Geri eşleme tablosu TUTULMAZ. Modelden geri gelen şey bir
kategori kodudur, metin değildir; dolayısıyla maskeyi çözmeye ihtiyaç yoktur.
Tutulmayan tablo sızdırılamaz — bu, "tablo yalnızca bellekte durur"
güvencesinden daha güçlüdür.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaHatasi,
    SiniflandirmaIstegi,
)


class MaskelemeHatasi(SiniflandirmaHatasi):
    """Maskeleme yapılamadı veya doğrulanamadı.

    `SiniflandirmaHatasi` soyundandır: use-case katmanı gizlilik hatasını da
    tek bir `except` ile karşılar, ama hata SESSİZCE YUTULMAZ — fırlatılması
    LLM'in HİÇ ÇAĞRILMADIĞI anlamına gelir (fail-closed).
    """


@dataclass(frozen=True, slots=True)
class MaskelemeRaporu:
    """Neyin maskelendiğinin SAYISAL özeti — değerlerin KENDİSİ değil.

    Rapora ham değer konulsaydı, gizliliği korumak için yazılan nesne
    gizliliği sızdıran nesne olurdu.
    """

    istek: SiniflandirmaIstegi
    maskelenen_sayisi: int
    bulunan_turler: tuple[str, ...]

    @property
    def bir_sey_maskelendi(self) -> bool:
        return self.maskelenen_sayisi > 0


@runtime_checkable
class Maskeleyici(Protocol):
    def maskele(self, istek: SiniflandirmaIstegi) -> MaskelemeRaporu:
        """Kişisel veriyi yer tutucuyla değiştirir.

        SÖYLEŞME:
          M1. Dönen istekte hiçbir kimlik deseni KALMAZ; kalırsa
              `MaskelemeHatasi` fırlatılır (maskeleme sonrası denetim).
          M2. Girdiyi DEĞİŞTİRMEZ; yeni bir istek nesnesi döner.
          M3. `tutar_kurus`, `tarih`, `yon` alanlarına DOKUNMAZ — bunlar
              sınıflandırma için zorunlu sinyallerdir.
        """
        ...
