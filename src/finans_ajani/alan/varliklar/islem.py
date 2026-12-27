"""Islem — kimliği olan varlık (entity).

Kimliği `islem_anahtari`dir; alanları değişse bile aynı işlemdir.
Değer nesnelerinden (Para, KategoriKodu, GuvenSkoru) farkı budur.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

from finans_ajani.alan.deger_nesneleri.guven_skoru import GuvenSkoru
from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.deger_nesneleri.para import Para

# Kart özetinden gelen işlemlerin kanalı.
KREDI_KARTI = "KREDI_KARTI"


@dataclass(frozen=True, slots=True)
class Islem:
    islem_anahtari: str
    grup_anahtari: str
    ordinal: int
    hesap_id: str
    tarih: date
    aciklama: str
    tutar: Para
    yon: IslemYonu
    anahtar_surumu: str
    banka_ref_anahtari: str | None = None
    banka_referans_no: str | None = None
    karsi_taraf: str | None = None
    kanal: str | None = None
    kategori: KategoriKodu | None = None
    guven: GuvenSkoru | None = None
    kategori_kaynagi: str | None = None
    kaynak_ekstre_ozeti: str = ""

    @property
    def siniflandirildi(self) -> bool:
        return self.kategori is not None

    @property
    def gelirdir(self) -> bool:
        """Hesaba giren her para gelir DEĞİLDİR.

        Kart özetindeki alacak satırı ya borcun ödenmesidir ya da iadedir;
        gelir sayılırsa kartını ödeyen kişi zenginleşmiş görünür.
        """
        return not self.yon.giderdir and self.kanal != KREDI_KARTI

    @property
    def tutar_kurus(self) -> int:
        """Tutarın kuruş değeri — DAİMA pozitif.

        SiniflandirmaIstegi ile AYNI adı taşır. Belirtim yaprakları ördek
        tiplidir (getattr) ve iki nesne üzerinde de çalışır; ad ayrılığı
        yaprağın birinde sessizce False dönmesine yol açar. Bu tam olarak
        yaşandı: `TutarAraliginda` bütçe kaleminde hiçbir işlemi
        yakalamıyordu, hata vermeden.
        """
        return self.tutar.kurus

    @property
    def isaretli_kurus(self) -> int:
        """Bütçe toplamları için: gider negatif, gelir pozitif.

        Bu DÖNÜŞTÜRME yalnızca hesaplama anında yapılır; saklanan tutar daima
        pozitiftir (bkz. Para).
        """
        return -self.tutar.kurus if self.yon.giderdir else self.tutar.kurus

    def kategorilendir(
        self, kategori: KategoriKodu, guven: GuvenSkoru, kaynak: str
    ) -> "Islem":
        """Yeni bir Islem döndürür; varlık yerinde değiştirilmez."""
        return replace(
            self, kategori=kategori, guven=guven, kategori_kaynagi=kaynak
        )
