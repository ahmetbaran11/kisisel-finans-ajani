"""Sözleşme testinin ortak girdileri.

Bu liste KASITLI olarak düşmancadır. Sözleşme, "iyi günde" değil, kötü günde
ne olduğunu sabitler; iki gerçeklemenin ayrıştığı yer tam olarak burasıdır.
"""
from __future__ import annotations

from datetime import date

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.uygulama.portlar.siniflandirici import SiniflandirmaIstegi


def istek(
    aciklama: str,
    tutar_kurus: int = 10000,
    yon: IslemYonu = IslemYonu.BORC,
    **ekstra,
) -> SiniflandirmaIstegi:
    return SiniflandirmaIstegi(
        islem_id=ekstra.pop("islem_id", "test-1"),
        tarih=ekstra.pop("tarih", date(2026, 3, 16)),
        aciklama=aciklama,
        tutar_kurus=tutar_kurus,
        yon=yon,
        **ekstra,
    )


#: (etiket, istek) — her sözleşme maddesi bu listenin TAMAMI üzerinde koşar.
ZOR_ISTEKLER: list[tuple[str, SiniflandirmaIstegi]] = [
    ("olagan-market", istek("MIGROS MMM", 45000)),
    ("bos-aciklama", istek("")),
    ("yalnizca-bosluk", istek("     \t  ")),
    ("cok-uzun-aciklama", istek("ODEME " + "X" * 1000)),
    ("bilinmeyen-isyeri", istek("ZZQJ KURUMSAL 99")),
    ("duzenli-ifade-tuzagi", istek(r".*+?[](){}|^$\ (1/2)")),
    ("unicode-ve-emoji", istek("KAHVE ☕ DÜKKÂNI — ŞİŞLİ/İSTANBUL")),
    ("sifir-tutar", istek("IADE", 0)),
    ("cok-buyuk-tutar", istek("ARSA ALIMI", 999_999_999_99)),
    ("bilinmeyen-kanal", istek("TAKAS", kanal="KRIPTO-ATM")),
    ("kisisel-veri", istek(
        "EFT GONDERIM TR330006100519786457841326 AYSE YILMAZ 0532 111 22 33",
        50000, karsi_taraf="AYSE YILMAZ", kanal="EFT",
    )),
    ("alacak-yonu", istek("MAAS ODEMESI", 2_400_000, IslemYonu.ALACAK)),
    ("yeni-satir-ve-sekme", istek("MARKET\nALISVERIS\tPOS")),
    ("bos-sozluk-tum-kodlar", istek("MIGROS", kategori_sozlugu=())),
    ("dar-sozluk", istek(
        "MIGROS MMM",
        kategori_sozlugu=(KategoriKodu.ULASIM, KategoriKodu.DIGER),
    )),
]

#: S7 (kararlılık) için tekrarlanan istek.
KARARLILIK_ISTEGI = istek("MIGROS MMM ALISVERIS", 45000)
