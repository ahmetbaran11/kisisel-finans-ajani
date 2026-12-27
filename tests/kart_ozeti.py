"""Sentetik kredi kartı özeti PDF'i üretir (yalnızca testler için).

Her hücre AYRI yerleştirilir ve yazılış sırası kasıtlı olarak karışıktır:
gerçek özetler böyledir ve satır satır yazan üreteçler bunu sınayamaz.
"""
from __future__ import annotations

import zlib

SUTUNLAR = (40, 120, 330, 480)          # tarih, açıklama, puan, tutar
BASLIK = ("İşlem Tarihi", "Açıklama", "Kazanılan Puan", "Tutar (TL)")
_KART_BASI = [
    [(40, "ÖRNEK BANK Kredi Kartı Hesap Özeti")],
    # Özet kutusu: tarih ve tutar içerir ama İŞLEM DEĞİLDİR.
    [(300, "Son Ödeme Tarihi"), (480, "26.12.2026")],
    [(300, "Dönem Borcu"), (480, "4.210,00 TL")],
]


def _hucre(x: float, y: float, metin: str) -> bytes:
    ham = metin.encode("cp1254").replace(b"\\", b"\\\\")
    ham = ham.replace(b"(", b"\\(").replace(b")", b"\\)")
    return b"BT /F1 9 Tf 1 0 0 1 %.1f %.1f Tm (%s) Tj ET\n" % (x, y, ham)


def kart_pdf(islemler, baslik=BASLIK, bas=None, sutunlar=SUTUNLAR) -> bytes:
    satirlar = list(_KART_BASI if bas is None else bas)
    if baslik:
        satirlar.append(list(zip(sutunlar, baslik)))
    satirlar += [
        [(x, m) for x, m in zip(sutunlar, islem) if m] for islem in islemler
    ]
    hucreler = [_hucre(x, 780 - 16 * no, m)
                for no, satir in enumerate(satirlar) for x, m in satir]
    return pdf_paketle(b"".join(reversed(hucreler)))


def pdf_paketle(icerik: bytes) -> bytes:
    akis = zlib.compress(icerik)
    nesneler = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        # Kaynaklar üst düğümde: sayfa onları MİRAS alır.
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Type /Page /Parent 2 0 R /Contents 4 0 R >>",
        b"<< /Length %d /Filter /FlateDecode >>\nstream\n%s\nendstream"
        % (len(akis), akis),
        b"<< /Type /Font /Subtype /TrueType /BaseFont /Ornek /FirstChar 32 "
        b"/Widths [" + b"500 " * 224 + b"] >>",
    ]
    return b"%PDF-1.4\n" + b"".join(
        b"%d 0 obj\n%s\nendobj\n" % (no, n) for no, n in enumerate(nesneler, 1)
    ) + b"trailer << /Root 1 0 R >>\n%%EOF"


ORNEK = [
    ("02.12.2026", "MİGROS ATAŞEHİR", "12,50", "1.250,00"),
    ("05.12.2026", "NETFLIX.COM", "", "229,99"),
    ("07.12.2026", "TEKNOSA (3/6)", "", "2.000,00"),
    ("10.12.2026", "ÖDEME - TEŞEKKÜR EDERİZ", "", "-5.000,00"),
]
