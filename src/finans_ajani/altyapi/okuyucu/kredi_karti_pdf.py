"""Profil D — kredi kartı hesap özeti PDF'i (Adapter, İster 2).

İlk üç profil TEK bankanın biçimidir. Kart özetleri ise bankalar arasında
aynı iskeleti paylaşır: tarih, açıklama, tutar. Bu adaptör o iskeleti arar
ve sütunların yerini başlıktan öğrenir.

YÖN: kart özetinde işaretsiz tutar harcamadır; ödeme ve iade işaretli
yazılır. Hangi işaretin kullanıldığı bankaya göre değişir ("-500,00",
"500,00 -", "500,00 +"), ama bir ekstrede ikisi birden bulunmaz. İkisi de
varsa yön belirsizdir ve dosya REDDEDİLİR.

HATA MESAJLARI ekstre içeriği TAŞIMAZ; kullanıcı mesajı paylaşabilir.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.normalizasyon import katla
from finans_ajani.alan.deger_nesneleri.para import Para
from finans_ajani.alan.varliklar.islem import KREDI_KARTI
from finans_ajani.altyapi.okuyucu.pdf_metin import PdfOkunamadi
from finans_ajani.altyapi.okuyucu.pdf_tablo import (
    islemleri_bul,
    tutarlari_sec,
)
from finans_ajani.altyapi.okuyucu.pdf_yerlesim import satirlari_cikar
from finans_ajani.uygulama.portlar.ekstre_okuyucu import (
    BozukEkstreHatasi,
    HamSatir,
)

PROFIL_ADI = "kredi-karti-pdf"
_KART = re.compile(r"kredi kart|kart (hesap )?ozeti|kart ekstre")
_BORC = re.compile(r"son odeme tarihi|asgari|donem borcu|kart limiti")


class KrediKartiPdfOkuyucu:
    @property
    def profil_adi(self) -> str:
        return PROFIL_ADI

    def tanir(self, yol: Path) -> bool:
        if yol.suffix.lower() != ".pdf":
            return False
        try:
            satirlar = satirlari_cikar(yol.read_bytes())
        except (OSError, PdfOkunamadi):
            return False
        metin = "\n".join(katla(" ".join(h.metin for h in s))
                          for s in satirlar)
        return bool(_KART.search(metin) and _BORC.search(metin))

    def oku(self, yol: Path) -> Iterator[HamSatir]:
        try:
            satirlar = satirlari_cikar(yol.read_bytes())
        except (OSError, PdfOkunamadi) as hata:
            raise BozukEkstreHatasi(f"{yol.name}: {hata}") from hata

        islemler, _ = islemleri_bul(satirlar)
        if not islemler:
            raise BozukEkstreHatasi(
                f"{yol.name}: kredi kartı özeti olduğu anlaşıldı ama "
                f"işlem satırı bulunamadı ({len(satirlar)} satır okundu)")
        secilen = tutarlari_sec(islemler, yol)
        if len({isaret for *_, isaret in secilen if isaret}) > 1:
            raise BozukEkstreHatasi(
                f"{yol.name}: tutarlarda hem artı hem eksi işareti var; "
                "hangisinin ödeme olduğu belirlenemedi")
        if len(secilen) > 1 and all(isaret for *_, isaret in secilen):
            raise BozukEkstreHatasi(
                f"{yol.name}: bütün tutarlar işaretli; harcama ile ödeme "
                "ayırt edilemedi")
        for sira, (satir, kurus, isaret) in enumerate(secilen):
            yield HamSatir(
                tarih=satir.tarih, aciklama=satir.aciklama,
                tutar=Para(kurus),
                yon=IslemYonu.ALACAK if isaret else IslemYonu.BORC,
                kanal=KREDI_KARTI, dosya_ici_sira=sira,
            )
