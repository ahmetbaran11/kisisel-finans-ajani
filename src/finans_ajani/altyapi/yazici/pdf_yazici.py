"""Metin satırlarını PDF'e yazar — harici bağımlılık YOKTUR.

Üç tasarım kararı burada açıklanmalı, çünkü hiçbiri keyfî değil:

1. **Neden elde yazıldı.** Proje stdlib dışına çıkmaz (ADR-0002).
   reportlab/fpdf eklemek, tek bir çıktı biçimi için çalışma zamanı
   bağımlılığı demekti. PDF'in burada kullanılan altkümesi (düz metin,
   tek yazı tipi) birkaç yüz satırda yazılabilecek kadar küçük.

2. **Neden Courier.** Rapor sütunlarını BOŞLUKLA hizalar ve bütçe
   doluluğunu `[####....]` diye çizer. Orantılı bir yazı tipinde (ör.
   Helvetica) 'i' ile 'W' aynı genişlikte olmadığından bu hizalama
   dağılır; tablo ekranda düzgün, PDF'te eğri çıkar. Courier eşaralıklı
   olduğu için ekrandaki görünüm birebir korunur.

3. **Neden cp1254.** Standart yazı tiplerinin WinAnsi kodlamasında
   ğ ı ş İ Ğ Ş YOKTUR — Türkçe bir raporda bunlar '?' olurdu. cp1254
   (Türkçe) bu altı harfi taşır; WinAnsi'den yalnızca altı konumda
   ayrıldığı için /Differences dizisi de altı girdiden ibaret kalıyor.
"""

from __future__ import annotations

SAYFA_GENISLIGI = 595          # A4 dikey, punto cinsinden
SAYFA_YUKSEKLIGI = 842
SOL_KENAR = 40
UST_KENAR = 800
ALT_KENAR = 50
PUNTO = 9
SATIR_YUKSEKLIGI = 12

# cp1254'ün WinAnsiEncoding'den ayrıldığı ALTI konum. Soldaki sayı bayt
# değeri, sağdaki Adobe glif adı. Bu dizi olmadan ğ ı ş İ Ğ Ş yanlış
# glife düşer (Ð ý þ Ý gibi).
_TURKCE_FARKLAR = (
    (0xD0, "Gbreve"), (0xDD, "Idotaccent"), (0xDE, "Scedilla"),
    (0xF0, "gbreve"), (0xFD, "dotlessi"), (0xFE, "scedilla"),
)


def _kacir(satir: str) -> bytes:
    """Metni cp1254'e çevirir ve PDF dizgesi için kaçırır.

    Kaçırma ÇEVİRİDEN SONRA, bayt üzerinde yapılır: ters bölü ve
    parantez PDF dizgesini erken kapatır.
    """
    ham = satir.encode("cp1254", "replace")
    ham = ham.replace(b"\\", b"\\\\")
    return ham.replace(b"(", b"\\(").replace(b")", b"\\)")


def satir_basina_sayfa() -> int:
    """Bir sayfaya sığan satır sayısı."""
    return (UST_KENAR - ALT_KENAR) // SATIR_YUKSEKLIGI


def pdfe_yaz(satirlar: list[str], baslik: str = "") -> bytes:
    """Satırları A4 dikey bir PDF'e dizer ve baytlarını döndürür.

    Satırlar olduğu gibi yazılır: kırpma ya da sarma yapılmaz, çünkü
    rapor satırları zaten sayfaya sığacak genişlikte üretiliyor ve
    sarma sütun hizasını bozardı.
    """
    sayfa_basina = satir_basina_sayfa()
    sayfalar = [
        satirlar[i:i + sayfa_basina]
        for i in range(0, len(satirlar), sayfa_basina)
    ] or [[""]]

    nesneler: list[bytes] = []

    def ekle(govde: bytes) -> int:
        nesneler.append(govde)
        return len(nesneler)

    # Nesne numaraları önceden hesaplanır: sayfa ve içerik akışı
    # birbirine atıfta bulunduğu için numaralar baştan bilinmeli.
    sayfa_nolari = [3 + 2 * i for i in range(len(sayfalar))]
    font_no = 3 + 2 * len(sayfalar)
    kodlama_no = font_no + 1

    ekle(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = b" ".join(f"{n} 0 R".encode("ascii") for n in sayfa_nolari)
    ekle(
        b"<< /Type /Pages /Kids [" + kids
        + f"] /Count {len(sayfalar)} >>".encode("ascii")
    )

    for sira, sayfa in enumerate(sayfalar):
        icerik_no = sayfa_nolari[sira] + 1
        ekle(
            b"<< /Type /Page /Parent 2 0 R /MediaBox "
            + f"[0 0 {SAYFA_GENISLIGI} {SAYFA_YUKSEKLIGI}] ".encode("ascii")
            + b"/Resources << /Font << /F1 "
            + f"{font_no} 0 R".encode("ascii")
            + b" >> >> /Contents "
            + f"{icerik_no} 0 R".encode("ascii")
            + b" >>"
        )
        parcalar = [
            f"BT /F1 {PUNTO} Tf {SOL_KENAR} {UST_KENAR} Td".encode("ascii")
        ]
        for satir in sayfa:
            parcalar.append(b"(" + _kacir(satir) + b") Tj")
            parcalar.append(f"0 -{SATIR_YUKSEKLIGI} Td".encode("ascii"))
        # Sayfa altlığı: kaçıncı sayfa olduğu ve varsa başlık.
        altlik = f"{baslik}  —  sayfa {sira + 1}/{len(sayfalar)}".strip(" —")
        parcalar.append(b"ET")
        parcalar.append(
            f"BT /F1 7 Tf {SOL_KENAR} {ALT_KENAR - 18} Td".encode("ascii")
            + b" (" + _kacir(altlik) + b") Tj ET"
        )
        akis = b"\n".join(parcalar)
        ekle(
            f"<< /Length {len(akis)} >>\nstream\n".encode("ascii")
            + akis + b"\nendstream"
        )

    ekle(
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding "
        + f"{kodlama_no} 0 R >>".encode("ascii")
    )
    farklar = b" ".join(
        f"{kod} /{ad}".encode("ascii") for kod, ad in _TURKCE_FARKLAR
    )
    ekle(
        b"<< /Type /Encoding /BaseEncoding /WinAnsiEncoding "
        b"/Differences [" + farklar + b"] >>"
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


class PdfRaporYazari:
    """`RaporYazari` portunun PDF gerçeklemesi.

    İnce bir sarmalayıcıdır: işi `pdfe_yaz` yapar. Sınıf olmasının tek
    nedeni portun sözleşmesini (uzantı dahil) taşıyabilmesi; bileşim
    kökü bunu takar, arayüz yalnızca portu tanır.
    """

    @property
    def uzanti(self) -> str:
        return ".pdf"

    def yaz(self, satirlar: list[str], baslik: str = "") -> bytes:
        """Y1: sorgudur — diske dokunmaz, yalnızca bayt döndürür."""
        return pdfe_yaz(satirlar, baslik)
