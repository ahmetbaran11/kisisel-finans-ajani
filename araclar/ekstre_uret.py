"""A0 — Sentetik ekstre üreteci.

Elde gerçek banka ekstresi olmadığı için test ve değerlendirme verisi burada
üretilir (PROJE-PLANI.md §10.3). Üreteç SABİT TOHUMLUDUR: her çalıştırmada
aynı dosyaları verir, böylece testler deterministik kalır.

Bilinçli olarak "kötü huylu" satırlar da üretilir — aynı gün aynı tutarda iki
işlem, boş açıklama, çok uzun açıklama, taksit ekleri, saat damgaları. Amaç
idempotentlik ve sözleşme testlerinin gerçek dünyadaki zorlukların bir kısmını
görmesidir.

Kullanım:
    python -m araclar.ekstre_uret [hedef_klasor]
"""
from __future__ import annotations

import csv
import random
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

TOHUM = 20261215
VARSAYILAN_HEDEF = Path("veri/ornek")


@dataclass(frozen=True)
class Isyeri:
    ad: str
    kategori: str          # altın kümenin gerçek etiketi (A6'da kullanılacak)
    alt_kurus: int
    ust_kurus: int
    kanal: str = "POS"


KATALOG: tuple[Isyeri, ...] = (
    Isyeri("MIGROS MMM", "MARKET", 4500, 68000),
    Isyeri("A101 MAGAZA", "MARKET", 2500, 32000),
    Isyeri("CARREFOURSA", "MARKET", 6000, 95000),
    Isyeri("ISTANBULKART DOLUM", "ULASIM", 5000, 20000),
    Isyeri("BP AKARYAKIT", "ULASIM", 50000, 180000),
    Isyeri("MARTI SCOOTER", "ULASIM", 1500, 9000),
    Isyeri("TURKCELL FATURA", "FATURA", 28000, 52000),
    Isyeri("IGDAS DOGALGAZ", "FATURA", 35000, 140000),
    Isyeri("BEDAS ELEKTRIK", "FATURA", 22000, 90000),
    Isyeri("SPOTIFY ABONELIK", "EGLENCE", 5999, 5999),
    Isyeri("CINEMAXIMUM", "EGLENCE", 12000, 28000),
    Isyeri("STEAM GAMES", "EGLENCE", 9000, 75000),
    Isyeri("ECZANE SIFA", "SAGLIK", 8000, 45000),
    Isyeri("MEDICANA HASTANE", "SAGLIK", 50000, 320000),
    Isyeri("LC WAIKIKI", "GIYIM", 20000, 120000),
    Isyeri("DEFACTO", "GIYIM", 15000, 90000),
    Isyeri("UDEMY KURS", "EGITIM", 7000, 40000),
    Isyeri("KIRTASIYE AS", "EGITIM", 3000, 18000),
    Isyeri("KAMPUS KAFE", "YEMEK", 4500, 4500),
    Isyeri("YEMEKSEPETI", "YEMEK", 11000, 42000),
    Isyeri("DOMINOS PIZZA", "YEMEK", 18000, 55000),
    Isyeri("EV KIRASI", "KIRA", 1200000, 1200000, "EFT"),
)

GELIRLER: tuple[Isyeri, ...] = (
    Isyeri("BURS ODEMESI", "GELIR", 350000, 350000, "EFT"),
    Isyeri("MAAS", "GELIR", 2400000, 2400000, "EFT"),
)


@dataclass
class Hareket:
    tarih: date
    aciklama: str
    kurus: int
    gider: bool
    referans: str | None
    karsi_taraf: str | None
    kanal: str
    kategori: str


def _gurultu_ekle(rnd: random.Random, ad: str) -> str:
    """Bankanın açıklamaya eklediği değişken gürültü.

    Bu gürültü normalizasyon tarafından temizlenmezse aynı işlem her ekstrede
    farklı bir doğal anahtar üretir.
    """
    parcalar = [ad]
    if rnd.random() < 0.45:
        parcalar.append(f"{rnd.randrange(0, 24):02d}:{rnd.randrange(0, 60):02d}")
    if rnd.random() < 0.30:
        parcalar.append(f"TERM {rnd.randrange(1000, 9999)}")
    if rnd.random() < 0.15:
        toplam = rnd.choice([3, 6, 9, 12])
        parcalar.append(f"({rnd.randrange(1, toplam + 1)}/{toplam})")
    if rnd.random() < 0.20:
        parcalar.append(f"****{rnd.randrange(1000, 9999)}")
    return " ".join(parcalar)


def hareketler_uret(
    rnd: random.Random, baslangic: date, gun_sayisi: int, adet: int
) -> list[Hareket]:
    hareketler: list[Hareket] = []
    for _ in range(adet):
        isyeri = rnd.choice(KATALOG)
        tarih = baslangic + timedelta(days=rnd.randrange(gun_sayisi))
        kurus = rnd.randrange(isyeri.alt_kurus, isyeri.ust_kurus + 1)
        hareketler.append(
            Hareket(
                tarih=tarih,
                aciklama=_gurultu_ekle(rnd, isyeri.ad),
                kurus=kurus,
                gider=True,
                referans=None,
                karsi_taraf=None,
                kanal=isyeri.kanal,
                kategori=isyeri.kategori,
            )
        )

    # Gelir satırları
    for isyeri in GELIRLER:
        hareketler.append(
            Hareket(
                tarih=baslangic + timedelta(days=rnd.randrange(gun_sayisi)),
                aciklama=isyeri.ad,
                kurus=isyeri.alt_kurus,
                gider=False,
                referans=None,
                karsi_taraf="AYSE YILMAZ" if isyeri.ad == "BURS ODEMESI" else None,
                kanal=isyeri.kanal,
                kategori=isyeri.kategori,
            )
        )

    # --- KÖTÜ HUYLU SATIRLAR (bilinçli) ---------------------------------
    orta = baslangic + timedelta(days=gun_sayisi // 2)

    # 1) Aynı gün, aynı tutar, aynı açıklama: iki GERÇEK kahve.
    #    Ordinal olmadan ikincisi sessizce kaybolur.
    for _ in range(2):
        hareketler.append(
            Hareket(orta, "KAMPUS KAFE", 4500, True, None, None, "POS", "YEMEK")
        )

    # 2) Boş açıklama (sözleşme maddesi S9)
    hareketler.append(
        Hareket(orta, "", 7300, True, None, None, "POS", "DIGER")
    )

    # 3) Çok uzun açıklama (sözleşme maddesi S9)
    hareketler.append(
        Hareket(
            orta + timedelta(days=1),
            "ODEME " + "X" * 300,
            15900, True, None, None, "POS", "DIGER",
        )
    )

    # 4) Kişisel veri içeren EFT — maskeleme testinin hedefi (İster 4)
    hareketler.append(
        Hareket(
            orta + timedelta(days=2),
            "EFT GONDERIM TR330006100519786457841326 AYSE YILMAZ 0532 111 22 33",
            50000, True, None, "AYSE YILMAZ", "EFT", "TRANSFER",
        )
    )

    hareketler.sort(key=lambda h: (h.tarih, h.aciklama))
    return hareketler


def vakif_csv_yaz(yol: Path, hareketler: list[Hareket]) -> None:
    """Profil A: ; ayraçlı, gg.aa.yyyy, virgüllü ondalık, işaretli tek tutar."""
    bakiye = 5_000_00
    satirlar = [
        "VAKIF BANKASI - HESAP HAREKETLERI",
        "Musteri: ORNEK MUSTERI",
        "Tarih;Açıklama;Tutar;Bakiye",
    ]
    for h in hareketler:
        delta = -h.kurus if h.gider else h.kurus
        bakiye += delta
        tutar = f"{abs(delta) // 100:,}".replace(",", ".") + f",{abs(delta) % 100:02d}"
        if h.gider:
            tutar = "-" + tutar
        bak = f"{abs(bakiye) // 100:,}".replace(",", ".") + f",{abs(bakiye) % 100:02d}"
        satirlar.append(
            f"{h.tarih.strftime('%d.%m.%Y')};{h.aciklama};{tutar};{bak}"
        )
    yol.write_text("\n".join(satirlar) + "\n", encoding="utf-8")


def is_csv_yaz(yol: Path, hareketler: list[Hareket]) -> None:
    """Profil B: , ayraçlı, ISO tarih, ayrı Debit/Credit, referans numaralı."""
    with yol.open("w", encoding="utf-8", newline="") as dosya:
        yazici = csv.writer(dosya)
        yazici.writerow(
            ["Date", "Description", "Debit", "Credit",
             "Reference", "Counterparty", "Channel"]
        )
        for i, h in enumerate(hareketler, start=1):
            tutar = f"{h.kurus // 100}.{h.kurus % 100:02d}"
            yazici.writerow([
                h.tarih.isoformat(),
                h.aciklama,
                tutar if h.gider else "",
                "" if h.gider else tutar,
                h.referans or f"REF{i:06d}",
                h.karsi_taraf or "",
                h.kanal,
            ])


def uret(hedef: Path) -> list[Path]:
    hedef.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(TOHUM)

    mart = hareketler_uret(rnd, date(2026, 3, 1), 31, 40)
    subat = hareketler_uret(rnd, date(2026, 2, 1), 28, 25)

    uretilen: list[Path] = []

    # 1) Profil A — Mart
    y = hedef / "vakif_2026_03.csv"
    vakif_csv_yaz(y, mart)
    uretilen.append(y)

    # 2) Aynı içerik, FARKLI ad -> Seviye 1 (içerik özeti) sınaması
    y = hedef / "vakif_2026_03_kopya.csv"
    y.write_text(
        (hedef / "vakif_2026_03.csv").read_text(encoding="utf-8"), encoding="utf-8"
    )
    uretilen.append(y)

    # 3) Şubat + Mart birlikte -> KISMİ ÖRTÜŞME, çok kümeli fark sınaması
    y = hedef / "vakif_2026_02_03.csv"
    vakif_csv_yaz(y, sorted(subat + mart, key=lambda h: (h.tarih, h.aciklama)))
    uretilen.append(y)

    # 4) Düzeltilmiş ekstre: bir tutar 10 katına çıkmış -> dönem mutabakatı
    duzeltilmis = [
        Hareket(h.tarih, h.aciklama, h.kurus * 10 if i == 3 else h.kurus,
                h.gider, h.referans, h.karsi_taraf, h.kanal, h.kategori)
        for i, h in enumerate(mart)
    ]
    y = hedef / "vakif_2026_03_duzeltilmis.csv"
    vakif_csv_yaz(y, duzeltilmis)
    uretilen.append(y)

    # 5) Profil B — Mart, referans numaralı (Seviye 2 sınaması)
    y = hedef / "is_2026_03.csv"
    is_csv_yaz(y, mart)
    uretilen.append(y)

    # 6) Profil C — PDF ekstre. Üç biçim de aynı klasörde bulunsun ki
    # adaptör seçimi ve dosya izleyici gerçek bir karışımla sınansın.
    # Hem "python araclar/ekstre_uret.py" hem "from araclar.ekstre_uret
    # import uret" ile çalışsın: betik olarak koşarken proje kökü
    # sys.path'te olmaz ve 'araclar' paketi bulunamaz.
    try:
        from araclar.pdf_ekstre_uret import uret as pdf_uret
    except ModuleNotFoundError:
        from pdf_ekstre_uret import uret as pdf_uret

    uretilen.append(pdf_uret(hedef))

    return uretilen


def main() -> int:
    hedef = Path(sys.argv[1]) if len(sys.argv) > 1 else VARSAYILAN_HEDEF
    for yol in uret(hedef):
        if yol.suffix.lower() == ".pdf":
            print(f"  {yol}  ({yol.stat().st_size} bayt)")
            continue
        satir_sayisi = len(yol.read_text(encoding="utf-8").splitlines())
        print(f"  {yol}  ({satir_sayisi} satır)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
