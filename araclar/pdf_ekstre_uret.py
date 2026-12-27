"""Sentetik PDF ekstre üreteci — Profil C (üçüncü banka biçimi).

NEDEN GEREKLİ: elde gerçek PDF EKSTRE yok (gerçek dekontlar var, onlar
tek işlemlik makbuzdur ve kişisel veri içerdiği için sürüm kontrolüne
girmez). PDF adaptörünün testi bir PDF'e ihtiyaç duyar, o yüzden burada
üretilir.

PDF YAZICISI DA ELDE: harici bağımlılık kuralı üretece de uygulanır.
Yazılan PDF, okuyucunun desteklediği en sade yapıdır — Helvetica,
WinAnsiEncoding, FlateDecode'suz düz içerik akışı. Böylece test, okuyucuyu
kendi yazdığımız sıkıştırmanın tersine çevrilmesiyle değil, PDF'in
kendisiyle sınar.

UYARI: bu üretecin yazdığı PDF, gerçek banka PDF'lerinin ancak bir alt
kümesidir. Gerçek dosyalarda sıkıştırma, alt küme fontlar ve ToUnicode
eşlemleri vardır. `pdf_dusuk_seviye` onları da çözer ve bu, 10 gerçek
dekont üzerinde elle doğrulanmıştır; ama o dosyalar teslim edilemediği
için otomatik test bu sentetik biçim üzerinden koşar.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

TOHUM = 20261215
SAYFA_YUKSEKLIGI = 842
UST_KENAR = 800
SATIR_YUKSEKLIGI = 13
ALT_KENAR = 60

# Sütun sonu konumları. BAŞLIK DA SATIRLAR DA buradan üretilir; ikisinin
# ayrı yazılması, başlıkta 52'de biten BORC sütununun altına 60'ta biten
# tutar yazılmasına yol açtı ve okuyucu bütün satırları ALACAK sandı.
SUTUN_ACIKLAMA = 11
SUTUN_BORC_SONU = 61
SUTUN_ALACAK_SONU = 76


def _sutunla(tarih: str, aciklama: str, borc: str = "", alacak: str = "") -> str:
    satir = f"{tarih:<{SUTUN_ACIKLAMA}}{aciklama}"
    satir = satir.ljust(SUTUN_BORC_SONU - len(borc)) + borc
    return satir.ljust(SUTUN_ALACAK_SONU - len(alacak)) + alacak


def _baslik_satiri() -> str:
    return _sutunla("TARIH", "ACIKLAMA", "BORC", "ALACAK")

ISYERLERI = [
    ("MIGROS MMM ALISVERIS", 8_000, 60_000),
    ("A101 MAGAZACILIK", 3_000, 25_000),
    ("SOK MARKET SUBE 412", 2_500, 20_000),
    ("OPET AKARYAKIT ISTASYON", 40_000, 120_000),
    ("IETT ISTANBULKART DOLUM", 5_000, 20_000),
    ("BEDAS ELEKTRIK FATURASI", 15_000, 45_000),
    ("IGDAS DOGALGAZ ODEME", 20_000, 80_000),
    ("TURKCELL FATURA ODEME", 25_000, 50_000),
    ("YEMEKSEPETI SIPARIS", 8_000, 35_000),
    ("KAHVE DUNYASI SUBE", 4_000, 15_000),
    ("DEFACTO MAGAZA 221", 20_000, 90_000),
    ("ECZANE MERKEZ", 5_000, 40_000),
    ("UDEMY ONLINE EGITIM", 15_000, 60_000),
    ("SPOTIFY ABONELIK", 5_999, 5_999),
    ("SINEMA BILET ISTANBUL", 10_000, 25_000),
]


def _kacir(metin: str) -> str:
    """PDF dizgelerinde ( ) ve ters bölü kaçırılmalıdır."""
    return metin.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def _tutar(kurus: int) -> str:
    """1234567 -> '12.345,67' (binlik nokta, ondalık virgül)."""
    tam, kusurat = divmod(abs(kurus), 100)
    gruplar = []
    metin = str(tam)
    while len(metin) > 3:
        gruplar.insert(0, metin[-3:])
        metin = metin[:-3]
    gruplar.insert(0, metin)
    return ".".join(gruplar) + f",{kusurat:02d}"


def _satirlar(rastgele: random.Random) -> list[str]:
    satirlar = [
        "AKDENIZ BANKASI A.S.",
        "HESAP EKSTRESI",
        "",
        "HESAP NO : 4412-0098877",
        "IBAN     : TR87 0009 9001 2345 6789 0123 45",
        "DONEM    : 01.03.2026 - 31.03.2026",
        "",
        _baslik_satiri(),
        "-" * SUTUN_ALACAK_SONU,
    ]
    # Maaş: dönemin tek alacak kaydı
    satirlar.append(
        _sutunla("01.03.2026", "MAAS ODEMESI", alacak=_tutar(2_750_000))
    )
    for gun in range(2, 31):
        for _ in range(rastgele.randint(0, 2)):
            ad, alt, ust = rastgele.choice(ISYERLERI)
            kurus = rastgele.randrange(alt, ust + 1)
            satirlar.append(
                _sutunla(f"{gun:02d}.03.2026", ad, borc=_tutar(kurus))
            )
    # Kötü huylu satırlar: ayrıştırıcıyı zorlayanlar
    satirlar.append(
        _sutunla(
            "15.03.2026", "ODEME (REF: 9912) - IADE EDILDI",
            alacak=_tutar(12_000),
        )
    )
    # Aynı gün, aynı işyeri, aynı tutar: idempotentlik için iki ayrı kayıt
    satirlar.append(
        _sutunla("16.03.2026", "KAHVE DUNYASI SUBE", borc=_tutar(4_500))
    )
    satirlar.append(
        _sutunla("16.03.2026", "KAHVE DUNYASI SUBE", borc=_tutar(4_500))
    )
    satirlar.append("-" * SUTUN_ALACAK_SONU)
    satirlar.append("SAYFA SONU - DEVAMI ARKADADIR")
    return satirlar


def _pdf_yaz(satirlar: list[str]) -> bytes:
    """Sayfalara böler ve en sade PDF yapısını kurar."""
    sayfa_basina = (UST_KENAR - ALT_KENAR) // SATIR_YUKSEKLIGI
    sayfalar = [
        satirlar[i:i + sayfa_basina]
        for i in range(0, len(satirlar), sayfa_basina)
    ] or [[""]]

    nesneler: list[bytes] = []

    def ekle(govde: bytes) -> int:
        nesneler.append(govde)
        return len(nesneler)

    font_no = 3 + 2 * len(sayfalar)
    sayfa_nolari = [3 + 2 * i for i in range(len(sayfalar))]
    ekle(
        b"<< /Type /Catalog /Pages 2 0 R >>"
    )
    kids = b" ".join(f"{n} 0 R".encode("ascii") for n in sayfa_nolari)
    ekle(
        b"<< /Type /Pages /Kids [" + kids
        + f"] /Count {len(sayfalar)} >>".encode("ascii")
    )
    for sira, sayfa in enumerate(sayfalar):
        icerik_no = sayfa_nolari[sira] + 1
        ekle(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            b"/Resources << /Font << /F1 "
            + f"{font_no} 0 R".encode("ascii")
            + b" >> >> /Contents "
            + f"{icerik_no} 0 R".encode("ascii")
            + b" >>"
        )
        parcalar = [f"BT /F1 9 Tf 40 {UST_KENAR} Td".encode("latin-1")]
        for satir in sayfa:
            parcalar.append(
                b"(" + _kacir(satir).encode("latin-1", "replace") + b") Tj"
            )
            parcalar.append(f"0 -{SATIR_YUKSEKLIGI} Td".encode("ascii"))
        parcalar.append(b"ET")
        akis = b"\n".join(parcalar)
        ekle(
            f"<< /Length {len(akis)} >>\nstream\n".encode("ascii")
            + akis
            + b"\nendstream"
        )
    ekle(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
        b"/Encoding /WinAnsiEncoding >>"
    )

    cikti = bytearray(b"%PDF-1.4\n")
    konumlar = []
    for numara, govde in enumerate(nesneler, 1):
        konumlar.append(len(cikti))
        cikti += f"{numara} 0 obj\n".encode("ascii") + govde + b"\nendobj\n"
    xref = len(cikti)
    cikti += f"xref\n0 {len(nesneler) + 1}\n".encode("ascii")
    cikti += b"0000000000 65535 f \n"
    for konum in konumlar:
        cikti += f"{konum:010d} 00000 n \n".encode("ascii")
    cikti += (
        f"trailer\n<< /Size {len(nesneler) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref}\n%%EOF\n"
    ).encode("ascii")
    return bytes(cikti)


def uret(hedef: Path = Path("ciktilar/ornek")) -> Path:
    hedef.mkdir(parents=True, exist_ok=True)
    rastgele = random.Random(TOHUM)
    yol = hedef / "akdeniz_2026_03.pdf"
    yol.write_bytes(_pdf_yaz(_satirlar(rastgele)))
    return yol


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    yazilan = uret()
    print(f"  {yazilan}  ({yazilan.stat().st_size} bayt)")
