"""DesenMaskeleyici — kişisel veriyi yer tutucuyla değiştirir (İster 4).

İKİ AŞAMALI çalışır:

  1. MASKELE  — bilinen kimlik desenlerini yer tutucuya çevirir.
  2. DENETLE  — çıktıyı YENİDEN tarar. Hâlâ kimlik deseni varsa
                `MaskelemeHatasi` fırlatır ve model HİÇ ÇAĞRILMAZ.

İkinci aşama, "maskeledim herhâlde" ile "maskelediğimi doğruladım" arasındaki
farktır. Bir deseni unutursak sistem sessizce sızdırmaz; gürültüyle durur.
Bedeli, maskeleme sonrası denetimin yanlış alarm verebilmesidir (örneğin
açıklamada gerçekten 12 haneli bir ürün kodu varsa). Bu bedel bilinçli
seçildi: gizlilikte yanlış alarm, sessiz sızıntıdan ucuzdur.

KAPSAM SINIRI — dürüstçe: serbest metindeki kişi adları, karşı taraf alanında
da geçmiyorlarsa yakalanmaz. Türkçe ad soyad için güvenilir bir desen yoktur
ve isim listesi tutmak hem eksik hem de kendisi bir kişisel veri yığını olurdu.
Bu kalıntı risk raporda açıkça yazılır (ADR-0010, eksi maddesi).
"""
from __future__ import annotations

import re
from dataclasses import replace

from finans_ajani.uygulama.portlar.maskeleyici import (
    MaskelemeHatasi,
    MaskelemeRaporu,
)
from finans_ajani.uygulama.portlar.siniflandirici import SiniflandirmaIstegi

# Sıra ÖNEMLİDİR: IBAN, genel uzun sayı deseninden ÖNCE gelmeli, yoksa
# IBAN'ın rakam kısmı <SAYI> olarak maskelenir ve <IBAN> etiketi hiç çıkmaz.
DESENLER: tuple[tuple[str, str, str], ...] = (
    ("eposta", r"[\w.+-]+@[\w-]+\.[\w.]+", "<EPOSTA>"),
    ("iban", r"\bTR[\s]?\d{2}(?:[\s]?\d{4}){5}[\s]?\d{2}\b", "<IBAN>"),
    ("iban-genel", r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b", "<IBAN>"),
    ("telefon", r"(?:\+90|0)?[\s-]?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}\b",
     "<TELEFON>"),
    ("kart", r"\b(?:\d{4}[\s-]){3}\d{4}\b", "<KART>"),
    ("tckn", r"\b[1-9]\d{10}\b", "<TCKN>"),
    ("uzun-sayi", r"\b\d{8,}\b", "<SAYI>"),
)

_DERLENMIS = tuple((ad, re.compile(desen), yer) for ad, desen, yer in DESENLER)

#: Maskeleme sonrası denetimde ARANMAMASI gereken desenler.
_DENETIM = tuple(
    (ad, kalip) for ad, kalip, _ in _DERLENMIS if ad != "telefon"
) + (
    # Telefon deseni yer tutucu metinlerle çakışabildiği için denetimde
    # daha dar bir biçim kullanılır.
    ("telefon", re.compile(r"\b0?5\d{2}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}\b")),
)

# Türkçe harf çiftleri: banka bir ay "AYSE", bir ay "AYŞE" yazabilir.
_ESDEGER = {
    "i": "iıİI", "ı": "iıİI",
    "s": "sşSŞ", "ş": "sşSŞ",
    "g": "gğGĞ", "ğ": "gğGĞ",
    "u": "uüUÜ", "ü": "uüUÜ",
    "o": "oöOÖ", "ö": "oöOÖ",
    "c": "cçCÇ", "ç": "cçCÇ",
    "a": "aâAÂ", "â": "aâAÂ",
}


def esnek_desen(metin: str) -> re.Pattern[str] | None:
    """Bir adı, Türkçe harf varyasyonlarına dayanıklı desene çevirir.

    "AYSE YILMAZ" deseni "Ayşe  Yılmaz" metnini de yakalar.
    """
    parcalar: list[str] = []
    for karakter in metin.strip():
        if karakter.isspace():
            if parcalar and parcalar[-1] != r"\s+":
                parcalar.append(r"\s+")
            continue
        esler = _ESDEGER.get(karakter.lower())
        parcalar.append(f"[{esler}]" if esler else re.escape(karakter))
    if not parcalar:
        return None
    return re.compile("".join(parcalar), re.IGNORECASE)


class DesenMaskeleyici:
    def __init__(self, denetle: bool = True) -> None:
        # Denetimi kapatmak YALNIZCA test içindir; üretimde fail-closed şarttır.
        self._denetle = denetle

    # ------------------------------------------------------------------
    def maskele(self, istek: SiniflandirmaIstegi) -> MaskelemeRaporu:
        bulunan: list[str] = []
        sayac = 0

        aciklama, n = self._metni_maskele(istek.aciklama or "", bulunan)
        sayac += n

        # Karşı taraf alanı TANIMI GEREĞİ bir kişi/kurum adıdır; desen
        # aranmaz, alan bütünüyle yer tutucuya çevrilir.
        karsi_taraf = istek.karsi_taraf
        if karsi_taraf and karsi_taraf.strip():
            # Aynı ad açıklamada da geçiyorsa oradan da silinir — denetimde
            # yakalanan asıl kusur buydu.
            desen = esnek_desen(karsi_taraf)
            if desen is not None:
                aciklama, kac = desen.subn("<KISI>", aciklama)
                if kac:
                    sayac += kac
                    bulunan.append("kisi-adi-aciklamada")
            karsi_taraf = "<KISI>"
            sayac += 1
            bulunan.append("karsi-taraf")

        kanal, n = self._metni_maskele(istek.kanal or "", bulunan)
        sayac += n

        maskeli = replace(
            istek,
            aciklama=aciklama,
            karsi_taraf=karsi_taraf,
            kanal=kanal or None,
            # islem_id bir iç özet değeridir, kişisel veri değildir; ama
            # modelin görmesine de gerek yoktur.
            islem_id="<ID>",
        )

        if self._denetle:
            self._denetle_veya_patla(maskeli, istek)

        return MaskelemeRaporu(
            istek=maskeli,
            maskelenen_sayisi=sayac,
            bulunan_turler=tuple(dict.fromkeys(bulunan)),
        )

    # ------------------------------------------------------------------
    @staticmethod
    def _metni_maskele(metin: str, bulunan: list[str]) -> tuple[str, int]:
        toplam = 0
        for ad, kalip, yer_tutucu in _DERLENMIS:
            metin, kac = kalip.subn(yer_tutucu, metin)
            if kac:
                toplam += kac
                bulunan.append(ad)
        return metin, toplam

    def _denetle_veya_patla(
        self, maskeli: SiniflandirmaIstegi, ham: SiniflandirmaIstegi
    ) -> None:
        """Maskeleme SONRASI denetim — fail-closed'ın uygulandığı yer."""
        hedefler = {
            alan: (getattr(maskeli, alan) or "")
            for alan in SiniflandirmaIstegi.metin_alanlari()
        }
        for alan, deger in hedefler.items():
            for ad, kalip in _DENETIM:
                if kalip.search(deger):
                    raise MaskelemeHatasi(
                        f"Maskeleme sonrası denetim başarısız: '{alan}' alanında "
                        f"'{ad}' deseni hâlâ var. Model ÇAĞRILMADI."
                    )
        # Karşı taraf adı hiçbir alanda kalmamalı.
        if ham.karsi_taraf and ham.karsi_taraf.strip():
            desen = esnek_desen(ham.karsi_taraf)
            if desen is not None:
                for alan, deger in hedefler.items():
                    if desen.search(deger):
                        raise MaskelemeHatasi(
                            f"Maskeleme sonrası denetim başarısız: karşı taraf adı "
                            f"'{alan}' alanında hâlâ görünüyor. Model ÇAĞRILMADI."
                        )
