"""IslemDeposu ve EkstreDeposu portları — Repository kalıbı (İster 2).

Use-case katmanı SQL bilmez. Depo, testte bellekte çalışan sahte bir nesneyle
değiştirilebilir; "not hesabı veritabanı olmadan denenebiliyor mu?" (h12,
test edilebilirlik) sorusunun cevabı budur.
"""
from __future__ import annotations

from datetime import date
from typing import Iterable, Protocol, runtime_checkable

from finans_ajani.alan.deger_nesneleri.guven_skoru import GuvenSkoru
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.varliklar.ekstre import Ekstre
from finans_ajani.alan.varliklar.islem import Islem


@runtime_checkable
class IslemDeposu(Protocol):
    def ekle_toplu(self, islemler: Iterable[Islem]) -> int:
        """İşlemleri ekler, eklenen sayıyı döndürür."""
        ...

    def grup_sayilari(self, grup_anahtarlari: Iterable[str]) -> dict[str, int]:
        """Her grup anahtarı için veritabanındaki satır sayısı.

        İdempotentliğin çok kümeli (multiset) farkı bu sayıya dayanır.
        """
        ...

    def grup_max_ordinal(self, grup_anahtarlari: Iterable[str]) -> dict[str, int]:
        """Her grup için kullanılmış en büyük ordinal (yoksa 0)."""
        ...

    def ref_anahtarlarinin_gruplari(
        self, ref_anahtarlari: Iterable[str]
    ) -> dict[str, str]:
        """Bilinen banka referans anahtarları -> ait oldukları grup anahtarı."""
        ...

    def donem_toplami(self, hesap_id: str, baslangic: date, bitis: date) -> int:
        """Dönemdeki işaretli kuruş toplamı — dönem mutabakatı için."""
        ...

    def donem_islemleri(
        self, baslangic: date, bitis: date, hesap_id: str | None = None
    ) -> list[Islem]:
        """Dönemdeki işlemler (iki uç da dahil).

        Bütçe raporu bunun üzerinden hesaplar. Filtrelemeyi SQL'e değil
        Belirtim'e bırakmak bilinçlidir: bütçe kapsamı rastgele bir mantık
        ağacıdır ve SQL'e çevrilmesi bütçe kurallarını altyapıya sızdırır.
        Kişisel finans ölçeğinde (yılda birkaç bin satır) bunun bedeli
        ölçülebilir değildir.
        """
        ...

    def donem_sayisi(self, hesap_id: str, baslangic: date, bitis: date) -> int:
        ...

    def bul(self, islem_anahtari: str) -> Islem | None:
        ...

    def onek_ile_bul(self, onek: str) -> list[Islem]:
        """Anahtar ÖNEKİYLE eşleşen işlemler.

        Kullanıcı 64 karakterlik SHA-256 özetini elle yazmaz; listede gördüğü
        kısa öneki yazar. Birden çok eşleşme çıkarsa karar kullanıcıya bırakılır,
        rastgele biri seçilmez."""
        ...

    def siniflandirilmamislar(self, hesap_id: str | None = None) -> list[Islem]:
        """Henüz kategorisi olmayan işlemler."""
        ...

    def ekstre_islemleri(self, icerik_ozeti: str) -> list[Islem]:
        """Tek bir belgeden gelen işlemler."""
        ...

    def kaynaktan_siniflandirilanlar(self, kaynak: str) -> list[Islem]:
        """Kategorisi verilen kaynaktan gelen işlemler, eskiden yeniye."""
        ...

    def tumu(self) -> list[Islem]:
        ...

    def sil(self, islem_anahtarlari: Iterable[str]) -> int:
        """İşlemleri siler. YALNIZCA kullanıcı onaylayınca çağrılır."""
        ...

    def kategori_guncelle(
        self,
        islem_anahtari: str,
        kategori: "KategoriKodu | None",
        guven: "GuvenSkoru | None",
        kaynak: str | None,
    ) -> None:
        """Tek bir işlemin kategorisini yazar.

        `None` geçmek kategoriyi SİLER — Command kalıbının geri alma adımı
        bunu kullanır (işlem sınıflandırılmamış hâline döner).
        """
        ...


@runtime_checkable
class EkstreDeposu(Protocol):
    def bul(self, icerik_ozeti: str) -> Ekstre | None: ...

    def kaydet(self, ekstre: Ekstre) -> None: ...
