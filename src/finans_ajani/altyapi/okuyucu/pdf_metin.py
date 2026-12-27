"""PDF metin katmanını okur — `pdf_dusuk_seviye` üzerine ince bir kapak.

İki katmanın ayrı durmasının sebebi, birinin DEĞİŞME SEBEBİNİN diğerinden
farklı olmasıdır (tek sorumluluk): alttaki modül PDF biçimi değişirse
değişir, bu modül ise "ekstre okurken neyi hata sayarız" kararı değişirse.

Bu modülün tek kararı şudur: PDF'i çözemezsek `PdfOkunamadi` atarız,
tahmin etmeyiz. Tanımadığı biçimi tanıyormuş gibi yapan bir okuyucu
sessizce yanlış işlem üretir; reddederse `OkuyucuSecici` bir sonraki
profili dener (Chain of Responsibility).
"""
from __future__ import annotations

import re

from finans_ajani.altyapi.okuyucu.pdf_dusuk_seviye import extract

_SAYFA_BASLIGI = re.compile(r"^(\[toplam \d+ sayfa\]|===== SAYFA \d+ =====)$")


class PdfOkunamadi(ValueError):
    """Bu PDF desteklenen biçimde değil ya da metin katmanı yok."""


def pdf_denetle(ham: bytes) -> None:
    if not ham.startswith(b"%PDF"):
        raise PdfOkunamadi("dosya geçerli bir PDF değil")
    if b"/Encrypt" in ham:
        raise PdfOkunamadi(
            "PDF şifreli ya da korumalı. Dosyayı tarayıcıda açın, Yazdır > "
            "'PDF olarak kaydet' ile kopyasını alıp onu yükleyin"
        )


def metni_cikar(ham: bytes, sayfa_basliklari: bool = False) -> str:
    """PDF baytlarından düz metin.

    `sayfa_basliklari=False` (varsayılan) ekstre ayrıştırıcısı içindir:
    "===== SAYFA 2 =====" satırları işlem satırı sanılmamalıdır.
    """
    pdf_denetle(ham)
    try:
        metin = extract(ham)
    except PdfOkunamadi:
        raise
    except Exception as hata:  # alttaki katman çok çeşitli hata atabilir
        raise PdfOkunamadi(f"PDF çözümlenemedi: {type(hata).__name__}") from hata

    satirlar = [s.rstrip() for s in metin.splitlines()]
    if not sayfa_basliklari:
        satirlar = [s for s in satirlar if not _SAYFA_BASLIGI.match(s.strip())]
    temiz = "\n".join(s for s in satirlar if s.strip())
    if not temiz:
        raise PdfOkunamadi(
            "PDF'te metin katmanı yok (taranmış görüntü olabilir; "
            "OCR bu projenin kapsamı dışındadır)"
        )
    return temiz
