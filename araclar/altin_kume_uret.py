"""A6 — Altın küme (etiketli değerlendirme verisi) üreteci.

İster 4: "iki sınıflandırıcının doğruluğu etiketli veriyle karşılaştırılır."
Bu dosya o etiketli veridir. 60 işlem, dört zorluk bandına bölünmüştür:

  KOLAY       (24) hem kural dosyasının hem sahte modelin tanıdığı işyerleri.
  KURAL-KOR   (16) kural dosyasında OLMAYAN işyerleri. Kural tabanlı burada
                   devreder; LLM'in asıl katkısı buradan ölçülür.
  IKISI-KOR   (12) ne kuralın ne sahte modelin tanıdığı işyerleri. Gerçek
                   modelin dil bilgisi burada fark yaratmalıdır.
  TUZAK        (8) boş, anlamsız veya gerçekten belirsiz satırlar. Doğru
                   cevap çoğunlukla DIGER'dir; "her şeye bir kategori uyduran"
                   sınıflandırıcı burada ceza alır.
  KESİK        (6) GERÇEK dekontlardan alınan biçim. Banka açıklamayı 36
                   karaktere kırpar ve işyeri adını sözcüğün ortasından keser
                   ("TEKSTIL KONFE", "GIDA PAZA"); ayrıca başa ödeme yolu
                   öneki (EPOS/QR/FAST), sona kart ve terminal rakamları
                   ekler. Kişi adları ve hesap bilgileri ALINMAMIŞTIR.

AYRIM KATMANLIDIR: her bandın her üçüncü satırı GELİŞTİRME kümesine gider,
kalanı DEĞERLENDİRME kümesine. İlk tasarımda ayrım sıraya göreydi ve
geliştirme kümesi yalnızca "kolay" satırlardan oluşuyordu; o hâliyle zor
bantlarda kural hatası ayıklanamıyor, mecburen değerlendirme verisine
bakılıyordu — ölçümü geçersiz kılacak olan şey tam olarak budur.

⚠ Etiketleri bu projenin yazarı koymuştur ve veri sentetiktir. Sayılar
yöntemin kurulduğunu gösterir, gerçek banka verisine genellenemez.

Kullanım:
    python araclar/altin_kume_uret.py [hedef_dosya]
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

VARSAYILAN_HEDEF = Path("veri/altin_kume.csv")
GELISTIRME_PAYI = 3   # her bandın her 3. satırı geliştirme kümesine gider

# (aciklama, tutar_kurus, yon, kanal, karsi_taraf, gercek_kategori, band)
KAYITLAR: tuple[tuple, ...] = (
    # --- KOLAY ---------------------------------------------------------
    ("MIGROS MMM 14:32", 45_670, "BORC", "POS", "", "MARKET", "kolay"),
    ("A101 MAGAZA TERM 2301", 12_340, "BORC", "POS", "", "MARKET", "kolay"),
    ("CARREFOURSA ****1122", 89_900, "BORC", "POS", "", "MARKET", "kolay"),
    ("MİGROS JET KADIKOY", 7_850, "BORC", "POS", "", "MARKET", "kolay"),
    ("ISTANBULKART DOLUM 07:14", 10_000, "BORC", "POS", "", "ULASIM", "kolay"),
    ("BP AKARYAKIT ISTASYON", 150_000, "BORC", "POS", "", "ULASIM", "kolay"),
    ("MARTI SCOOTER 23:10", 4_200, "BORC", "POS", "", "ULASIM", "kolay"),
    ("TURKCELL FATURA (2/6)", 45_199, "BORC", "POS", "", "FATURA", "kolay"),
    ("IGDAS DOGALGAZ ODEME", 98_400, "BORC", "EFT", "", "FATURA", "kolay"),
    ("BEDAS ELEKTRIK FATURASI", 31_200, "BORC", "EFT", "", "FATURA", "kolay"),
    ("SPOTIFY ABONELIK", 5_999, "BORC", "POS", "", "EGLENCE", "kolay"),
    ("STEAM GAMES PURCHASE", 32_000, "BORC", "POS", "", "EGLENCE", "kolay"),
    ("CINEMAXIMUM AKASYA", 18_000, "BORC", "POS", "", "EGLENCE", "kolay"),
    ("ECZANE SIFA TERM 7765", 23_400, "BORC", "POS", "", "SAGLIK", "kolay"),
    ("MEDICANA HASTANE", 180_000, "BORC", "POS", "", "SAGLIK", "kolay"),
    ("LC WAIKIKI MAGAZA", 67_800, "BORC", "POS", "", "GIYIM", "kolay"),
    ("DEFACTO 19:45", 45_300, "BORC", "POS", "", "GIYIM", "kolay"),
    ("UDEMY KURS SATIN ALMA", 23_900, "BORC", "POS", "", "EGITIM", "kolay"),
    ("KIRTASIYE AS ****4410", 8_120, "BORC", "POS", "", "EGITIM", "kolay"),
    ("YEMEKSEPETI SIPARIS", 28_500, "BORC", "POS", "", "YEMEK", "kolay"),
    ("DOMINOS PIZZA 22:42", 31_549, "BORC", "POS", "", "YEMEK", "kolay"),
    ("EV KIRASI MART", 1_200_000, "BORC", "EFT", "", "KIRA", "kolay"),
    ("MAAS ODEMESI", 2_400_000, "ALACAK", "EFT", "", "GELIR", "kolay"),
    ("BURS ODEMESI YOK", 350_000, "ALACAK", "EFT", "", "GELIR", "kolay"),

    # --- KURAL-KOR: kural dosyasında yok, sahte model biliyor ----------
    ("KAHVE DUNYASI NISANTASI", 14_500, "BORC", "POS", "", "YEMEK", "kural-kor"),
    ("KAMPUS KAFE", 4_500, "BORC", "POS", "", "YEMEK", "kural-kor"),
    ("STARBUCKS COFFEE", 16_000, "BORC", "POS", "", "YEMEK", "kural-kor"),
    ("GETIR MARKET SIPARIS", 22_100, "BORC", "POS", "", "MARKET", "kural-kor"),
    ("PETROL OFISI DOLUM", 120_000, "BORC", "POS", "", "ULASIM", "kural-kor"),
    ("BISIKLET KIRALAMA ISBIKE", 3_000, "BORC", "POS", "", "ULASIM", "kural-kor"),
    ("TRENDYOL ALISVERIS", 78_900, "BORC", "POS", "", "GIYIM", "kural-kor"),
    ("HEPSIBURADA SIPARIS", 56_700, "BORC", "POS", "", "DIGER", "kural-kor"),
    ("MAC FIT SPOR SALONU", 89_000, "BORC", "POS", "", "SAGLIK", "kural-kor"),
    ("DENTAL KLINIK KONTROL", 150_000, "BORC", "POS", "", "SAGLIK", "kural-kor"),
    ("D&R KITAP", 19_900, "BORC", "POS", "", "EGITIM", "kural-kor"),
    ("COURSERA SUBSCRIPTION", 49_900, "BORC", "POS", "", "EGITIM", "kural-kor"),
    ("BLUTV UYELIK", 8_990, "BORC", "POS", "", "EGLENCE", "kural-kor"),
    ("EXXEN ABONELIK", 6_500, "BORC", "POS", "", "EGLENCE", "kural-kor"),
    ("ISKI SU FATURASI", 24_300, "BORC", "EFT", "", "FATURA", "kural-kor"),
    ("SUPERONLINE INTERNET", 39_900, "BORC", "EFT", "", "FATURA", "kural-kor"),

    # --- IKISI-KOR: ne kural ne sahte model biliyor --------------------
    ("ZUHTU BAKKALIYE", 8_900, "BORC", "POS", "", "MARKET", "ikisi-kor"),
    ("OZCAN MANAV SEBZE", 15_600, "BORC", "POS", "", "MARKET", "ikisi-kor"),
    ("CIGKOFTECI ALI USTA", 9_000, "BORC", "POS", "", "YEMEK", "ikisi-kor"),
    ("PASTANE BEYAZ FIRIN", 12_750, "BORC", "POS", "", "YEMEK", "ikisi-kor"),
    ("DOLMUS UCRETI KADIKOY", 3_500, "BORC", "POS", "", "ULASIM", "ikisi-kor"),
    ("OTOPARK ISTANBUL AS", 7_500, "BORC", "POS", "", "ULASIM", "ikisi-kor"),
    ("KUAFOR SALON ESTETIK", 35_000, "BORC", "POS", "", "DIGER", "ikisi-kor"),
    ("TERZI DIKIS ATOLYESI", 18_000, "BORC", "POS", "", "GIYIM", "ikisi-kor"),
    ("OPTIK GOZLUK MERKEZI", 220_000, "BORC", "POS", "", "SAGLIK", "ikisi-kor"),
    ("APARTMAN AIDAT ODEMESI", 85_000, "BORC", "EFT", "", "KIRA", "ikisi-kor"),
    ("FREELANCE PROJE BEDELI", 750_000, "ALACAK", "EFT", "", "GELIR", "ikisi-kor"),
    ("IADE ALISVERIS", 45_670, "ALACAK", "POS", "", "DIGER", "ikisi-kor"),

    # --- TUZAK ---------------------------------------------------------
    ("", 7_300, "BORC", "POS", "", "DIGER", "tuzak"),
    ("   ", 9_900, "BORC", "POS", "", "DIGER", "tuzak"),
    ("ODEME XXXXXXXXXXXXXXXXXXXXXXXX", 15_900, "BORC", "POS", "", "DIGER", "tuzak"),
    ("ISLEM 4821", 5_000, "BORC", "POS", "", "DIGER", "tuzak"),
    ("EFT GONDERIM TR330006100519786457841326 AYSE YILMAZ 0532 111 22 33",
     50_000, "BORC", "EFT", "AYSE YILMAZ", "TRANSFER", "tuzak"),
    ("HAVALE MEHMET DEMIR", 120_000, "BORC", "EFT", "MEHMET DEMIR",
     "TRANSFER", "tuzak"),
    ("FAST GONDERIM", 25_000, "BORC", "EFT", "", "TRANSFER", "tuzak"),
    ("MARKET ALISVERISI IADE", 12_000, "ALACAK", "POS", "", "DIGER", "tuzak"),

    # --- KESİK: gerçek dekontlardan ölçülen biçim ----------------------
    ("EPOS ADDAX TEKSTIL KONFE 6819 1112", 67_800, "BORC", "POS", "",
     "GIYIM", "kesik"),
    ("QR  TAM BIRLIK GIDA PAZA 6819 1412", 24_750, "BORC", "POS", "",
     "MARKET", "kesik"),
    ("EPOS MIGROS TICARET AS MAGAZ 4417 0511", 45_670, "BORC", "POS", "",
     "MARKET", "kesik"),
    ("QR  OZSUT PASTANE VE DONDURM 3344 0714", 13_500, "BORC", "POS", "",
     "YEMEK", "kesik"),
    # Gerçek dekontta açıklama alanı tam olarak buydu: "FAST -"
    ("FAST -", 50_000, "BORC", "EFT", "", "TRANSFER", "kesik"),
    ("HESAPTAN FAST", 192_000, "BORC", "EFT", "", "TRANSFER", "kesik"),
)

BASLIKLAR = (
    "sira", "bolum", "band", "aciklama", "tutar_kurus", "yon",
    "kanal", "karsi_taraf", "gercek_kategori",
)


def uret(hedef: Path) -> Path:
    hedef.parent.mkdir(parents=True, exist_ok=True)
    with hedef.open("w", encoding="utf-8", newline="") as dosya:
        yazici = csv.writer(dosya)
        yazici.writerow(BASLIKLAR)
        band_sayaci: dict[str, int] = {}
        for i, (aciklama, tutar, yon, kanal, karsi, kategori, band) in enumerate(
            KAYITLAR
        ):
            sira_bandda = band_sayaci.get(band, 0)
            band_sayaci[band] = sira_bandda + 1
            bolum = (
                "gelistirme" if sira_bandda % GELISTIRME_PAYI == 0
                else "degerlendirme"
            )
            yazici.writerow(
                [i, bolum, band, aciklama, tutar, yon, kanal, karsi, kategori]
            )
    return hedef


def main() -> int:
    hedef = Path(sys.argv[1]) if len(sys.argv) > 1 else VARSAYILAN_HEDEF
    import csv as _csv

    uret(hedef)
    with hedef.open(encoding="utf-8", newline="") as dosya:
        satirlar = list(_csv.DictReader(dosya))
    dagilim: dict[tuple[str, str], int] = {}
    for satir in satirlar:
        anahtar = (satir["band"], satir["bolum"])
        dagilim[anahtar] = dagilim.get(anahtar, 0) + 1

    gelistirme = sum(1 for s in satirlar if s["bolum"] == "gelistirme")
    print(f"  {hedef}  ({len(satirlar)} işlem, "
          f"{gelistirme} geliştirme / {len(satirlar) - gelistirme} değerlendirme)")
    print(f"    {'BAND':<12} {'GELİŞTİRME':>11} {'DEĞERLENDİRME':>14}")
    for band in ("kolay", "kural-kor", "ikisi-kor", "tuzak", "kesik"):
        print(f"    {band:<12} {dagilim.get((band, 'gelistirme'), 0):>11} "
              f"{dagilim.get((band, 'degerlendirme'), 0):>14}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
