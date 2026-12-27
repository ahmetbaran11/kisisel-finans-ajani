"""Sınıflandırıcı portu — PROJENİN MİMARİ TEZİ (İster 1).

Use-case katmanı bu portu tanır, başka hiçbir şeyi tanımaz. Kural tabanlı ve
LLM tabanlı gerçeklemeler AYNI sözleşmeyi imzalar ve AYNI sözleşme testini
geçer. Use-case tarafında "hangisi takılı?" diye soran tek bir satır yoktur.
Dependency Inversion'ın bu projedeki somut karşılığı budur.

Sözleşme, imza uyumundan ibaret DEĞİLDİR. Aşağıdaki DAVRANIŞ maddeleri
(S1-S10) her gerçekleme için ayrı ayrı sınanır; detayı
`tests/sozlesme/sozlesme_temeli.py` dosyasındadır:

  S1  Dönen kategori `istek.kategori_sozlugu` dışına ÇIKMAZ.
  S2  0.0 <= guven <= 1.0.
  S3  "Karar veremedim" bir hata DEĞİLDİR: DIGER + 0.0 + VARSAYILAN döner.
      `None` dönülmez.
  S4  Metot bir SORGUDUR (CQS): hiçbir depoya yazmaz, girdiyi değiştirmez.
  S5  Fırlatılan HER hata `SiniflandirmaHatasi` soyundandır (LSP).
  S6  Yapılandırılmış süre bütçesini aşmaz.
  S7  Aynı istek N kez verildiğinde kategori kararlılığı >= k.
  S8  Alt bileşen (kural dosyası, model sunucusu) hata/gecikme/bozuk çıktı
      üretirse YA geçerli bir sonuç döner YA DA `SiniflandirmaHatasi`
      fırlatır. Üçüncü bir ihtimal yoktur: çökme, `None`, sözlük dışı
      kategori veya başka türden bir istisna sözleşme ihlalidir.
  S9  Boş açıklama, çok uzun açıklama, bilinmeyen kanal çökmeye yol açmaz.
  S10 Gerçekleme kendi yetenek seviyesini DOĞRU bildirir.

DOĞRULUK sözleşmenin parçası DEĞİLDİR. Sözleşme "ne döndürmen gerektiğini"
söyler, "ne kadar isabetli olman gerektiğini" değil; yoksa
`VarsayilanSiniflandirici` matematiksel olarak hiçbir zaman geçemezdi.
Doğruluk ayrı bir ölçüm hattıdır (`tests/dogruluk/`, İster 4).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Protocol, runtime_checkable

from finans_ajani.alan.deger_nesneleri.guven_skoru import GuvenSkoru
from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu


class SiniflandirmaHatasi(Exception):
    """Bütün sınıflandırma hatalarının tabanı (sözleşme maddesi S5).

    Kural tabanlı gerçekleme için de geçerlidir: kural dosyası bozuksa o da
    patlar. Use-case tek bir `except` ile iki gerçeklemeyi de karşılar; LSP'nin
    pratikteki anlamı budur.
    """


class SiniflandiriciYapilandirmaHatasi(SiniflandirmaHatasi):
    """Kural dosyası / model yapılandırması okunamadı."""


class SiniflandiriciErisimHatasi(SiniflandirmaHatasi):
    """Alt bileşene (model sunucusu, dosya) erişilemedi."""


class SiniflandiriciKaynagi(Enum):
    KURAL = "KURAL"
    LLM = "LLM"
    HAFIZA = "HAFIZA"           # aynı işyeri daha önce sınıflandırılmıştı
    VARSAYILAN = "VARSAYILAN"   # "karar veremedim"

    def __str__(self) -> str:
        return self.value


class Yetenek(Enum):
    """S10 — gerçeklemenin kendi hakkındaki beyanı.

    DAIMA_KARAR_VERIR : hiçbir zaman VARSAYILAN dönmez.
    BAZEN_DEVREDER    : karar veremediğinde VARSAYILAN döner, zincir devam eder.
    """

    DAIMA_KARAR_VERIR = "daima_karar_verir"
    BAZEN_DEVREDER = "bazen_devreder"


@dataclass(frozen=True, slots=True)
class SiniflandirmaIstegi:
    """Sınıflandırıcıya giden TEK veri yapısı.

    Islem varlığı DEĞİL, ondan türetilmiş bir istek gönderilir: sınıflandırıcı
    `islem_anahtari`, `kaynak_ekstre_ozeti`, `ordinal` gibi alanları görmemeli.
    Bu, maskeleme sınırını da sadeleştirir (İster 4): maskelenecek metin
    alanları tek yerde toplanır.
    """

    islem_id: str
    tarih: date
    aciklama: str
    tutar_kurus: int                   # DAİMA pozitif
    yon: IslemYonu
    karsi_taraf: str | None = None
    kanal: str | None = None
    kategori_sozlugu: tuple[KategoriKodu, ...] = ()

    @property
    def sozluk(self) -> tuple[KategoriKodu, ...]:
        """Boş bırakılmışsa tüm kodlar geçerlidir."""
        return self.kategori_sozlugu or KategoriKodu.tum_kodlar()

    @staticmethod
    def metin_alanlari() -> tuple[str, ...]:
        """Kişisel veri taşıyabilen alanlar — maskeleme kapsamının kaynağı.

        `tests/gizlilik/` bu listeyi `dataclasses.fields` ile karşılaştırır;
        isteğe yeni bir metin alanı eklenip maskeleme unutulursa test kırılır.
        """
        return ("aciklama", "karsi_taraf", "kanal")


@dataclass(frozen=True, slots=True)
class SiniflandirmaSonucu:
    kategori: KategoriKodu
    guven: GuvenSkoru
    kaynak: SiniflandiriciKaynagi
    gerekce: str = ""

    @property
    def karar_verildi(self) -> bool:
        return self.kaynak is not SiniflandiriciKaynagi.VARSAYILAN

    @classmethod
    def karar_veremedim(cls, gerekce: str = "") -> "SiniflandirmaSonucu":
        """S3 — "bilmiyorum" da geçerli bir cevaptır, hata değil."""
        return cls(
            kategori=KategoriKodu.DIGER,
            guven=GuvenSkoru.yok(),
            kaynak=SiniflandiriciKaynagi.VARSAYILAN,
            gerekce=gerekce or "Hiçbir kural veya model kararı eşleşmedi.",
        )


@runtime_checkable
class Siniflandirici(Protocol):
    @property
    def ad(self) -> str: ...

    @property
    def yetenek(self) -> Yetenek: ...

    @property
    def sure_butcesi_sn(self) -> float: ...

    def siniflandir(self, istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu: ...
