"""Sunum için çeşitli ekstreler: altı uydurma kişi, üç ay, altı ayrı düzen.

Bankalar, kişiler, hesaplar ve işlemler UYDURMADIR; gerçek ekstrelerden
yalnızca DÜZEN fikri alındı (sütunlar, tarih yazımı, taksit satırları).
İşyeri adları yaygın zincirlerdir, çünkü sınıflandırma onlarla sınanır.

Üreteç SABİT TOHUMLUDUR ve her satırın beklenen kategorisini bilir;
`tests/web/test_cesitli_ornekler.py` dosyaları bununla karşılaştırır.
PDF'ler Chrome ile basılır: gerçek ekstreler gibi alt küme font taşırlar.

    python araclar/cesitli_ekstre_uret.py
"""
from __future__ import annotations

import calendar
import csv
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path

HEDEF = Path(__file__).resolve().parents[1] / "veri" / "ornek"
TOHUM = 20261227
YIL, AYLAR = 2026, (9, 10, 11)
AY_ADI = {9: "Eylül", 10: "Ekim", 11: "Kasım"}


@dataclass(frozen=True)
class Kalem:
    tarih: date
    aciklama: str
    kurus: int              # eksi: para çıktı
    kategori: str


@dataclass(frozen=True)
class Belge:
    yol: str                # veri/ornek altında
    duzen: str
    banka: str
    renk: str
    baslik: str
    kisi: str
    kalemler: tuple[Kalem, ...]
    acilis: int = 0
    aylar: tuple[int, ...] = ()


# --- harcama havuzları: (açıklama, kategori, en az TL, en çok TL, ağırlık) ---
OGRENCI = [
    ("KAMPUS KANTIN ISLETMESI", "KANTIN", 35, 140, 9),
    ("A101 4521 ANTAKYA", "MARKET", 45, 380, 5),
    ("SOK 9187 ANTAKYA", "MARKET", 40, 320, 4),
    ("BIM A.S. 7713", "MARKET", 50, 410, 4),
    ("HATAY DONER SALONU", "YEMEK", 120, 260, 3),
    ("YEMEKSEPETI ISTANBUL", "YEMEK", 190, 420, 3),
    ("KAHVE DUNYASI ANTAKYA", "YEMEK", 95, 210, 3),
    ("KENTKART DOLUM", "ULASIM", 100, 250, 4),
    ("KAMPUS KIRTASIYE FOTOKOPI", "EGITIM", 20, 180, 3),
    ("STEAM PURCHASE", "EGLENCE", 85, 450, 1),
    ("LC WAIKIKI 0312 ANTAKYA", "GIYIM", 350, 1100, 1),
    ("MERKEZ ECZANESI ANTAKYA", "SAGLIK", 90, 320, 1),
    ("METRO TURIZM OTOBUS BILETI", "ULASIM", 650, 980, 1),
]
CALISAN = [
    ("MIGROS MMM ATASEHIR ISTANBUL", "MARKET", 280, 1900, 6),
    ("CARREFOURSA KOZYATAGI", "MARKET", 220, 1650, 3),
    ("SOK 3306 ISTANBUL", "MARKET", 80, 540, 4),
    ("OPET UMRANIYE ISTANBUL", "ULASIM", 1100, 2300, 3),
    ("ISTANBULKART MOBIL DOLUM", "ULASIM", 200, 500, 3),
    ("ISPARK ISTANBUL", "ULASIM", 60, 180, 2),
    ("STARBUCKS PALLADIUM ISTANBUL", "YEMEK", 165, 390, 4),
    ("GETIRYEMEK ISTANBUL", "YEMEK", 260, 680, 4),
    ("KOFTECI YUSUF ATASEHIR", "YEMEK", 480, 1250, 2),
    ("ACIBADEM KOZYATAGI HASTANESI", "SAGLIK", 750, 2400, 1),
    ("DEFACTO 221 ISTANBUL", "GIYIM", 450, 1800, 1),
    ("D&R KULTUR SANAT 118", "EGITIM", 180, 720, 1),
    ("BILETIX ISTANBUL", "EGLENCE", 650, 1900, 1),
    ("GRATIS 640 ISTANBUL", "DIGER", 150, 780, 1),
]
AILE = [
    ("METRO GROSMARKET BORNOVA", "MARKET", 1800, 5200, 3),
    ("MIGROS JET KARSIYAKA IZMIR", "MARKET", 240, 1600, 5),
    ("BIM A.S. 2240 IZMIR", "MARKET", 180, 950, 5),
    ("SEMT KASABI ET URUNLERI", "MARKET", 700, 2100, 2),
    ("SHELL KARSIYAKA IZMIR", "ULASIM", 1400, 2700, 3),
    ("IZMIRIM KART DOLUM", "ULASIM", 150, 400, 2),
    ("KORFEZ BALIK LOKANTASI", "YEMEK", 1400, 3200, 2),
    ("BURGER KING MAVIBAHCE IZMIR", "YEMEK", 520, 1100, 2),
    ("KOTON KIDS 88 IZMIR", "GIYIM", 600, 2200, 2),
    ("FLO 412 IZMIR", "GIYIM", 900, 2600, 1),
    ("SEVGI COCUK HASTALIKLARI POLIKLINIGI", "SAGLIK", 1200, 2600, 1),
    ("YILDIZ ECZANESI IZMIR", "SAGLIK", 140, 860, 2),
    ("CINEMAXIMUM MAVIBAHCE", "EGLENCE", 640, 1300, 1),
    ("TOYZZ SHOP IZMIR", "DIGER", 450, 1900, 1),
    ("PATI VETERINER KLINIGI", "DIGER", 600, 1700, 1),
]
SERBEST = [
    ("ESPRESSOLAB MODA", "YEMEK", 140, 380, 6),
    ("MACROCENTER MODA", "MARKET", 350, 1900, 4),
    ("A101 1290 KADIKOY", "MARKET", 90, 520, 4),
    ("BITAKSI ISTANBUL", "ULASIM", 180, 620, 4),
    ("MARTI TEKNOLOJI 034", "ULASIM", 45, 160, 3),
    ("TRENDYOL YEMEK ISTANBUL", "YEMEK", 280, 640, 3),
    ("UDEMY ONLINE COURSES", "EGITIM", 250, 900, 1),
    ("MODA DIS KLINIGI", "SAGLIK", 1800, 5500, 1),
    ("YURTICI KARGO KADIKOY", "DIGER", 110, 340, 2),
    ("ZARA 3310 ISTANBUL", "GIYIM", 1200, 3900, 1),
    ("PARIBU CINEVERSE KADIKOY", "EGLENCE", 300, 620, 1),
]
YONETICI = [
    ("MACROCENTER ZORLU ISTANBUL", "MARKET", 1900, 8800, 5),
    ("NUSRET ETILER ISTANBUL", "YEMEK", 6500, 24000, 2),
    ("BIG CHEFS BEBEK", "YEMEK", 1900, 5200, 3),
    ("TURK HAVA YOLLARI ONLINE", "ULASIM", 7800, 42000, 2),
    ("SHELL LEVENT ISTANBUL", "ULASIM", 2600, 4800, 3),
    ("BOGAZICI VALE OTOPARK", "ULASIM", 350, 900, 3),
    ("BEYMEN ZORLU ISTANBUL", "GIYIM", 9500, 58000, 1),
    ("VAKKO NISANTASI", "GIYIM", 7200, 39000, 1),
    ("SAHIL OTELI BODRUM", "DIGER", 18000, 65000, 1),
    ("AMERIKAN HASTANESI NISANTASI", "SAGLIK", 5200, 21000, 1),
    ("PASSO.COM.TR", "EGLENCE", 2500, 9500, 1),
    ("REMZI KITABEVI AKMERKEZ", "EGITIM", 450, 2600, 1),
]
EMEKLI = [
    ("BIM A.S. 1187 ESKISEHIR", "MARKET", 90, 620, 6),
    ("TARIM KREDI KOOP MARKET 61", "MARKET", 150, 780, 4),
    ("SIFA ECZANESI ESKISEHIR", "SAGLIK", 60, 540, 4),
    ("HALK EKMEK BUFESI FIRIN", "YEMEK", 20, 80, 5),
    ("PARK CAY BAHCESI", "YEMEK", 45, 160, 3),
    ("ESKISEHIR OTOGARI BILET", "ULASIM", 380, 760, 1),
    ("PORSUK OPTIK GOZLUK", "SAGLIK", 900, 2800, 1),
    ("YUNUSELI TORUN OYUNCAK", "DIGER", 180, 650, 1),
]


def _g(ay: int, gun: int, aciklama: str, tl: float, kategori: str) -> Kalem:
    return Kalem(date(YIL, ay, gun), aciklama, round(tl * 100), kategori)


def _rastgele(rnd: random.Random, ay: int, havuz, adet: int) -> list[Kalem]:
    kalemler = []
    for _ in range(adet):
        ad, kategori, alt, ust, _ = rnd.choices(
            havuz, weights=[h[4] for h in havuz])[0]
        tl = rnd.randint(alt, ust - 1) + rnd.choice((0, 0, .5, .75, .9, .95))
        kalemler.append(_g(ay, rnd.randint(
            1, calendar.monthrange(YIL, ay)[1]), ad, -tl, kategori))
    return kalemler


def _sirala(kalemler) -> tuple[Kalem, ...]:
    return tuple(sorted(kalemler, key=lambda k: k.tarih))


def ogrenci(rnd) -> list[Belge]:
    belgeler = []
    for ay in AYLAR:
        k = _rastgele(rnd, ay, OGRENCI, 26) + [
            _g(ay, 6, "KYK BURS ODEMESI", 4000, "GELIR"),
            _g(ay, 2, "FAST GELEN AYSE YILMAZ HARCLIK", 6500, "GELIR"),
            _g(ay, 5, "KYK YURT UCRETI OGRENCI YURDU", -950, "EGITIM"),
            _g(ay, 12, "TURKCELL FATURA ODEMESI", -289.9, "FATURA"),
            _g(ay, 17, "SPOTIFY P2F81A STOCKHOLM", -59.99, "EGLENCE")]
        belgeler.append(Belge(
            f"1-ogrenci/anka_banka_karti_2026_{ay:02d}.pdf", "banka-karti",
            "Anka Bank", "#c2410c", "TL Kart Hesap Özeti", "ELİF ÖRNEK",
            _sirala(k), aylar=(ay,)))
    return belgeler


def calisan(rnd) -> list[Belge]:
    hesap, kart = [], []
    acilis = 1845075
    for n, ay in enumerate(AYLAR):
        harcama = _rastgele(rnd, ay, CALISAN, 27) + [
            _g(ay, 4, f"TEKNOSA ATASEHIR {n + 2}/6 Taksidi", -2499.83, "TAKSIT"),
            _g(ay, 9, f"IKEA UMRANIYE {n + 1}/3 Taksidi", -1866.5, "TAKSIT"),
            _g(ay, 14, "NETFLIX.COM ISTANBUL", -289.99, "EGLENCE"),
            _g(ay, 21, "YOUTUBE PREMIUM", -79.99, "EGLENCE")]
        if ay == 11:
            harcama += [
                _g(ay, 28, "ALISVERIS FAIZI", -412.36, "FATURA"),
                _g(ay, 28, "BSMV", -20.62, "FATURA"),
                _g(ay, 28, "KKDF", -61.85, "FATURA")]
        borc = -sum(k.kurus for k in harcama) / 100
        kart.append(Belge(
            f"2-calisan/bogaz_kredi_karti_2026_{ay:02d}.pdf", "kredi-karti",
            "Boğaz Bank", "#0f5c8c", "Kredi Kartı Hesap Özeti", "DENİZ ÖRNEK",
            _sirala([*harcama, _g(ay, 10, "ODEME - TESEKKUR EDERIZ",
                                  18500 + 750 * n, "TRANSFER")]),
            aylar=(ay,)))
        h = [
            _g(ay, 1, f"MAAS ODEMESI {AY_ADI[ay].upper()} 2026".replace(
                "Ü", "U"), 68500, "GELIR"),
            _g(ay, 2, "KIRA ODEMESI DAIRE 7", -24000, "KIRA"),
            _g(ay, 5, "SITE YONETIMI AIDAT", -1850, "FATURA"),
            _g(ay, 10, "KREDI KARTI BORC ODEMESI", -(18500 + 750 * n),
               "TRANSFER"),
            _g(ay, 12, "CK BOGAZICI ELEKTRIK FATURA",
               -rnd.randint(620, 980) - .4, "FATURA"),
            _g(ay, 13, "ISKI SU FATURASI", -rnd.randint(280, 420) - .15,
               "FATURA"),
            _g(ay, 15, "IGDAS DOGALGAZ FATURA",
               -(260, 640, 1480)[n] - .7, "FATURA"),
            _g(ay, 16, "TURK TELEKOM INTERNET", -649.9, "FATURA"),
            _g(ay, 18, "FAST GIDEN MEHMET DEMIR", -rnd.randint(5, 25) * 100,
               "TRANSFER"),
            _g(ay, 20, "ATM PARA CEKME ATASEHIR", -2000, "DIGER"),
            _g(ay, 25, "IHTIYAC KREDISI TAKSIT ODEMESI", -5420.18, "TAKSIT")]
        hesap.append(Belge(
            f"2-calisan/bogaz_vadesiz_hesap_2026_{ay:02d}.pdf", "bakiyeli",
            "Boğaz Bank", "#0f5c8c", "Vadesiz Hesap Özeti", "DENİZ ÖRNEK",
            _sirala(h), acilis, (ay,)))
        acilis += sum(k.kurus for k in h)
        assert borc > 0
    return hesap + kart


def aile(rnd) -> list[Belge]:
    hesap, kart = [], []
    for n, ay in enumerate(AYLAR):
        k = _rastgele(rnd, ay, AILE, 32) + [
            _g(ay, 3, f"VESTEL IZMIR {n + 4}/12 Taksidi", -3208.25, "TAKSIT"),
            _g(ay, 7, f"OZEL DENIZ KOLEJI {n + 1:02d}/10 Taksidi", -14500,
               "TAKSIT"),
            _g(ay, 11, "KUCUK KASIFLER ANAOKULU", -9800, "EGITIM"),
            _g(ay, 19, "DISNEY PLUS", -249.9, "EGLENCE"),
            _g(ay, 15, "HESAPTAN ODEME", 72000, "TRANSFER")]
        if n == 0:
            k.append(_g(ay, 8, "NEZIH KIRTASIYE IZMIR", -4260.4, "EGITIM"))
        kart.append(Belge(
            f"3-aile/lidya_kredi_karti_2026_{ay:02d}.pdf", "kredi-karti-arti",
            "Lidya Bankası", "#6b21a8", "Kredi Kartı Ekstresi", "CAN ÖRNEK",
            _sirala(k), aylar=(ay,)))
        hesap.append(_sirala([
            _g(ay, 1, "MAAS ODEMESI", 96250, "GELIR"),
            _g(ay, 3, "FAST GELEN SELIN ORNEK MAAS KATKISI", 58000, "GELIR"),
            _g(ay, 5, "KONUT KREDISI TAKSIT ODEMESI", -28750.44, "TAKSIT"),
            _g(ay, 6, "TASIT KREDISI TAKSIT ODEMESI", -11240.9, "TAKSIT"),
            _g(ay, 9, "GEDIZ ELEKTRIK FATURA", -rnd.randint(1100, 1700) - .3,
               "FATURA"),
            _g(ay, 10, "IZSU SU FATURASI", -rnd.randint(480, 760) - .85,
               "FATURA"),
            _g(ay, 14, "IZMIRGAZ DOGALGAZ", -(310, 720, 1950)[n] - .6,
               "FATURA"),
            _g(ay, 15, "KREDI KARTI ODEMESI", -72000, "TRANSFER"),
            _g(ay, 17, "VODAFONE NET INTERNET", -729, "FATURA"),
            _g(ay, 22, "SITE AIDAT ODEMESI", -2400, "FATURA")]))
    kalemler = tuple(k for ay in hesap for k in ay)
    return [Belge("3-aile/lidya_hesap_2026_09_11.pdf", "borc-alacak",
                  "Lidya Bankası", "#6b21a8", "Hesap Hareketleri",
                  "CAN ÖRNEK", kalemler, aylar=AYLAR), *kart]


def serbest(rnd) -> list[Belge]:
    k: list[Kalem] = []
    isler = [(38000, 17500), (12000,), (64000, 9500, 21000)]
    for ay, gelen in zip(AYLAR, isler):
        k += _rastgele(rnd, ay, SERBEST, 29)
        k += [_g(ay, 4 + 8 * i, f"EFT GELEN PROJE BEDELI FTR-{ay}{i + 1:02d}",
                 tl, "GELIR") for i, tl in enumerate(gelen)]
        k += [
            _g(ay, 1, "OFIS KIRASI MODA", -11500, "KIRA"),
            _g(ay, 3, "EV KIRASI", -21000, "KIRA"),
            _g(ay, 8, "TURKNET INTERNET FATURA", -549.9, "FATURA"),
            _g(ay, 11, "ENERJISA ELEKTRIK FATURA",
               -rnd.randint(540, 890) - .2, "FATURA"),
            _g(ay, 20, "MALI MUSAVIR UCRETI", -3500, "DIGER"),
            _g(ay, 26, "VERGI DAIRESI TAHSILAT", -rnd.randint(28, 74) * 100,
               "DIGER"),
            _g(ay, 23, "SPOTIFY P31C07 STOCKHOLM", -99, "EGLENCE")]
    return [Belge("4-serbest-calisan/hareketler_2026_09_11.csv", "is-csv",
                  "", "", "", "", _sirala(k), aylar=AYLAR)]


def yonetici(rnd) -> list[Belge]:
    k: list[Kalem] = []
    for n, ay in enumerate(AYLAR):
        k += _rastgele(rnd, ay, YONETICI, 24) + [
            _g(ay, 1, "MAAS ODEMESI", 385000, "GELIR"),
            _g(ay, 2, "KIRA ODEMESI REZIDANS", -95000, "KIRA"),
            _g(ay, 4, "REZIDANS AIDAT", -14500, "FATURA"),
            _g(ay, 8, "OZEL OKUL OGRETIM UCRETI", -48000, "EGITIM"),
            _g(ay, 11, "CK BOGAZICI ELEKTRIK FATURA",
               -rnd.randint(2900, 5200) - .55, "FATURA"),
            _g(ay, 12, "IGDAS DOGALGAZ FATURA", -(780, 2650, 6900)[n] - .1,
               "FATURA"),
            _g(ay, 18, "TASIT KREDISI TAKSIT ODEMESI", -37850.6, "TAKSIT")]
        if n == 1:
            k.append(_g(ay, 15, "PERFORMANS PRIMI ODEMESI", 210000, "GELIR"))
    return [Belge("5-yonetici/truva_hesap_2026_09_11.pdf", "uzun-tarihli",
                  "Truva Özel Bankacılık", "#1f3d2b", "Hesap Ekstresi",
                  "DEFNE ÖRNEK", _sirala(k), 64250000, AYLAR)]


def emekli(rnd) -> list[Belge]:
    belgeler, acilis = [], 912040
    for n, ay in enumerate(AYLAR):
        k = _sirala(_rastgele(rnd, ay, EMEKLI, 21) + [
            _g(ay, 17, "SGK EMEKLI MAASI", 22750, "GELIR"),
            _g(ay, 9, "OEDAS ELEKTRIK FATURA", -rnd.randint(290, 470) - .4,
               "FATURA"),
            _g(ay, 10, "ESKI SU FATURASI", -rnd.randint(140, 230) - .25,
               "FATURA"),
            _g(ay, 14, "ESGAZ DOGALGAZ", -(150, 520, 1390)[n] - .8,
               "FATURA"),
            _g(ay, 15, "TURK TELEKOM FATURA", -245, "FATURA"),
            _g(ay, 20, "HAVALE GIDEN TORUN HARCLIGI", -1000, "TRANSFER"),
            _g(ay, 24, "KIZILAY BAGIS", -200, "DIGER")])
        belgeler.append(Belge(
            f"6-emekli/hesap_hareketleri_2026_{ay:02d}.csv", "vakif-csv",
            "ORNEK BANK", "", "HESAP HAREKETLERI", "ORNEK MUSTERI", k,
            acilis, (ay,)))
        acilis += sum(x.kurus for x in k)
    return belgeler


def belgeler() -> list[Belge]:
    hepsi = [b for no, kisi in enumerate(
        (ogrenci, calisan, aile, serbest, yonetici, emekli))
        for b in kisi(random.Random(TOHUM + no))]
    # Aynı hesap, aynı ay, başka biçim: mükerrer korumasını göstermek için.
    asil = next(b for b in hepsi if b.yol.endswith("vadesiz_hesap_2026_11.pdf"))
    hepsi.append(Belge(
        "7-ayni-ekstre-iki-bicim/bogaz_vadesiz_hesap_2026_11.csv",
        "vakif-csv", "BOGAZ BANK", "", "HESAP HAREKETLERI", "ORNEK MUSTERI",
        asil.kalemler, asil.acilis, (11,)))
    hepsi.append(Belge(
        "7-ayni-ekstre-iki-bicim/bogaz_vadesiz_hesap_2026_11.pdf",
        asil.duzen, asil.banka, asil.renk, asil.baslik, asil.kisi,
        asil.kalemler, asil.acilis, asil.aylar))
    return hepsi


# --- yazıcılar ---------------------------------------------------------------
def tl(kurus: int) -> str:
    tam, kusur = divmod(abs(kurus), 100)
    return f"{tam:,}".replace(",", ".") + f",{kusur:02d}"


def _isaretli(kurus: int) -> str:
    return ("-" if kurus < 0 else "") + tl(kurus)


def _csv(b: Belge, yol: Path) -> None:
    with yol.open("w", encoding="utf-8", newline="") as dosya:
        if b.duzen == "is-csv":
            y = csv.writer(dosya, lineterminator="\n")
            y.writerow(("Date", "Description", "Debit", "Credit",
                        "Reference", "Counterparty", "Channel"))
            for no, k in enumerate(b.kalemler, 1):
                tutar = f"{abs(k.kurus) / 100:.2f}"
                y.writerow((k.tarih.isoformat(), k.aciklama,
                            *(("", tutar) if k.kurus > 0 else (tutar, "")),
                            f"TRX{YIL}{no:05d}", "",
                            "EFT" if "EFT" in k.aciklama else "POS"))
            return
        dosya.write(f"{b.banka} - {b.baslik}\nMusteri: {b.kisi}\n"
                    "Tarih;Açıklama;Tutar;Bakiye\n")
        bakiye = b.acilis
        for k in b.kalemler:
            bakiye += k.kurus
            dosya.write(f"{k.tarih:%d.%m.%Y};{k.aciklama};"
                        f"{_isaretli(k.kurus)};{_isaretli(bakiye)}\n")


_STIL = """
@page { size: A4; margin: 14mm 13mm 16mm; }
* { box-sizing: border-box; }
body { font: 8.6pt Arial, sans-serif; color: #1c2430; margin: 0; }
header { display: flex; justify-content: space-between; align-items: center;
  border-bottom: 3px solid var(--r); padding-bottom: 9px; }
.logo { display: flex; align-items: center; gap: 9px; font-size: 17pt;
  font-weight: 700; color: var(--r); }
.logo i { width: 25px; height: 25px; background: var(--r);
  border-radius: 50% 50% 50% 4px; }
h1 { font-size: 12pt; margin: 0; }
.ust { display: flex; gap: 14px; margin: 13px 0; }
.ust > div { flex: 1; border: 1px solid #d5dbe3; border-radius: 5px;
  padding: 9px 11px; }
.ust p { margin: 0 0 5px; display: flex; justify-content: space-between; }
.ust p:last-child { margin: 0; }
table { width: 100%; border-collapse: collapse; }
th { background: var(--r); color: #fff; text-align: left; padding: 6px 7px;
  -webkit-print-color-adjust: exact; }
td { padding: 4.6px 7px; border-bottom: 1px solid #e4e8ee; }
tr { break-inside: avoid; }
tbody tr:nth-child(even) td { background: #f7f9fb;
  -webkit-print-color-adjust: exact; }
.s { text-align: right; white-space: nowrap; }
footer { margin-top: 14px; font-size: 7pt; color: #66717f; }
"""


def _donem(b: Belge) -> str:
    son = calendar.monthrange(YIL, b.aylar[-1])[1]
    return (f"01.{b.aylar[0]:02d}.{YIL} - {son}.{b.aylar[-1]:02d}.{YIL}")


def _tablo(b: Belge) -> tuple[list[str], list[list[str]], int]:
    """(başlıklar, satırlar, sağa yaslı ilk sütun)."""
    satirlar, bakiye = [], b.acilis
    for k in b.kalemler:
        bakiye += k.kurus
        gun = f"{k.tarih:%d.%m.%Y}"
        if b.duzen == "banka-karti":
            satirlar.append([gun, k.aciklama, _isaretli(k.kurus) + " TL"])
        elif b.duzen == "bakiyeli":
            satirlar.append([gun, k.aciklama, _isaretli(k.kurus),
                             _isaretli(bakiye)])
        elif b.duzen == "uzun-tarihli":
            satirlar.append([
                f"{k.tarih.day:02d} {AY_ADI[k.tarih.month]} {YIL}",
                k.aciklama, _isaretli(k.kurus), _isaretli(bakiye)])
        elif b.duzen == "borc-alacak":
            satirlar.append([gun, k.aciklama,
                             tl(k.kurus) if k.kurus < 0 else "",
                             tl(k.kurus) if k.kurus > 0 else ""])
        elif b.duzen == "kredi-karti":
            puan = (tl(abs(k.kurus) // 200) if k.kategori in
                    ("MARKET", "YEMEK", "ULASIM") else "")
            satirlar.append([gun, k.aciklama, puan, _isaretli(-k.kurus)])
        else:                                   # kredi-karti-arti
            satirlar.append([gun, k.aciklama,
                             tl(k.kurus) + (" +" if k.kurus > 0 else "")])
    baslik = {
        "banka-karti": ["İşlem Tarihi", "Açıklama", "Tutar"],
        "bakiyeli": ["Tarih", "Açıklama", "Tutar (TL)", "Bakiye (TL)"],
        "uzun-tarihli": ["Tarih", "İşlem Açıklaması", "Tutar", "Bakiye"],
        "borc-alacak": ["Tarih", "Açıklama", "Borç", "Alacak"],
        "kredi-karti": ["İşlem Tarihi", "Açıklama", "Kazanılan Puan",
                        "Tutar (TL)"],
        "kredi-karti-arti": ["İşlem Tarihi", "İşlem Açıklaması", "Tutar"],
    }[b.duzen]
    return baslik, satirlar, 2


def _html(b: Belge) -> str:
    giren = sum(k.kurus for k in b.kalemler if k.kurus > 0)
    cikan = -sum(k.kurus for k in b.kalemler if k.kurus < 0)
    sol = [("Sayın", b.kisi), ("Dönem", _donem(b))]
    if b.duzen.startswith("kredi-karti"):
        sol.append(("Kart No", "5406 **** **** 6789"))
        sag = [("Dönem Harcaması", tl(cikan) + " TL"),
               ("Ödemeler", tl(giren) + " TL"),
               ("Son Ödeme Tarihi", f"10.{b.aylar[-1] + 1:02d}.{YIL}")]
    else:
        sol.append(("Kart No", "4532 **** **** 3333")
                   if b.duzen == "banka-karti"
                   else ("IBAN", "TR33 **** **** **** 1326"))
        sag = [("Toplam Giren", tl(giren) + " TL"),
               ("Toplam Çıkan", tl(cikan) + " TL")]
        if b.acilis:
            sag.append(("Dönem Başı Bakiye", tl(b.acilis) + " TL"))
    kutu = lambda ciftler: "<div>" + "".join(          # noqa: E731
        f"<p><span>{escape(a)}</span><b>{escape(d)}</b></p>"
        for a, d in ciftler) + "</div>"
    baslik, satirlar, sag_no = _tablo(b)
    hucre = lambda etiket, no, m: (                    # noqa: E731
        f"<{etiket}{' class=s' if no >= sag_no else ''}>{escape(m)}"
        f"</{etiket}>")
    return (
        f"<!doctype html><html lang=tr><meta charset=utf-8>"
        f"<title>{escape(b.banka)} {escape(b.baslik)}</title>"
        f"<style>:root{{--r:{b.renk}}}{_STIL}</style>"
        f"<header><div class=logo><i></i>{escape(b.banka)}</div>"
        f"<h1>{escape(b.baslik)}</h1></header>"
        f"<div class=ust>{kutu(sol)}{kutu(sag)}</div><table><thead><tr>"
        + "".join(hucre("th", no, m) for no, m in enumerate(baslik))
        + "</tr></thead><tbody>"
        + "".join("<tr>" + "".join(hucre("td", no, m)
                                   for no, m in enumerate(s)) + "</tr>"
                  for s in satirlar)
        + "</tbody></table><footer>Örnek belgedir. Banka, kişi ve işlemler "
          "uydurmadır; gösterim amacıyla üretilmiştir.</footer></html>")


def _pdf(b: Belge, yol: Path, tarayici: Path) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as g:
        kaynak = Path(g, "ekstre.html")
        kaynak.write_text(_html(b), encoding="utf-8")
        yol.unlink(missing_ok=True)
        subprocess.run(
            [str(tarayici), "--headless", "--disable-gpu",
             "--no-pdf-header-footer", f"--user-data-dir={g}/profil",
             f"--print-to-pdf={yol}", kaynak.as_uri()],
            capture_output=True, timeout=90, check=True)
    if not yol.is_file():
        raise SystemExit(f"{yol.name} basılamadı")


def uret(hedef: Path = HEDEF) -> list[Path]:
    from belge_pdf import tarayici_bul

    pdfler, yollar = [], []
    for b in belgeler():
        yol = hedef / b.yol
        yol.parent.mkdir(parents=True, exist_ok=True)
        yollar.append(yol)
        if yol.suffix == ".csv":
            _csv(b, yol)
        else:
            pdfler.append((b, yol))
    tarayici = tarayici_bul()
    with ThreadPoolExecutor(3) as havuz:
        list(havuz.map(lambda c: _pdf(*c, tarayici), pdfler))
    return yollar


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for yazilan in uret():
        print(f"  {yazilan.relative_to(HEDEF)}  "
              f"({yazilan.stat().st_size // 1024} KB)")
