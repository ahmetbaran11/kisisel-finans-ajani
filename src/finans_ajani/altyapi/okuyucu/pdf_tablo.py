"""PDF'teki işlem tablosunu bulur: tarih, açıklama, tutar(lar).

Kart ve hesap özeti okuyucularının ORTAK parçasıdır. Burada yalnızca satır
ve sütunlar bulunur; bir tutarın harcama mı gelir mi olduğu belge türüne
bağlıdır ve okuyucuların işidir.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import NamedTuple

from finans_ajani.alan.deger_nesneleri.normalizasyon import katla
from finans_ajani.altyapi.okuyucu.pdf_yerlesim import Hucre
from finans_ajani.uygulama.portlar.ekstre_okuyucu import BozukEkstreHatasi

_AYLAR = {ad: no for no, ad in enumerate(
    ("ocak", "subat", "mart", "nisan", "mayis", "haziran", "temmuz",
     "agustos", "eylul", "ekim", "kasim", "aralik"), 1)}
_TARIH = re.compile(
    r"(\d{1,2})(?:([./-])(\d{1,2})\2(\d{4}|\d{2})|\s+([^\W\d]+)\s+(\d{4}))"
    r"(?=[\s-]|$)")
_HARF = re.compile(r"[^\W\d_]{2}")
_SAAT = re.compile(r"^[\s-]*\d{1,2}:\d{2}(:\d{2})?\b")
_TUTAR = re.compile(
    r"(?P<on>[+-]?)\s*(?:(?:TL|TRY)\s|₺)?\s*(?P<sayi>\d{1,3}(?:\.\d{3})+,\d{2}|\d+,\d{2})"
    r"\s*(?:TL|TRY|₺)?\s*(?P<arka>[+-]?)", re.I)
_SONDA_TUTAR = re.compile(rf"(?P<once>.*\S)\s+{_TUTAR.pattern}", re.I)
_DEVIR = re.compile(r"\bdevreden\b|\bdevir\b|onceki (donem|ekstre|hesap|ay)")
_BASKA_SUTUN = re.compile(
    r"bakiye|puan|bonus|mil\b|para ?puan|taksit|kalan|usd|eur|doviz|yurt ?disi"
    r"|orijinal|limit|kur\b|worldpuan|maxi|chip")
_TAKSIT = re.compile(r"\(\s*(\d+)\s*/\s*(\d+)\s*\)")
_YONLU_SUTUN = re.compile(
    r"(borc|alacak|giren|cikan|cekilen|yatan)( tutari?)?( ?\(?(tl|try)\)?)?")
_HIZA = 12.0            # tarih sütununda kabul edilen kayma (punto)


class Baslik(NamedTuple):
    hucre: Hucre
    islem_mi: bool          # işlem tutarının sütunu mu
    ad: str                 # katlanmış başlık metni


@dataclass(slots=True)
class Satir:
    tarih: date
    sol: float
    aciklama: str
    tutarlar: list[tuple[Hucre, int, str]]      # hücre, kuruş, işaret
    sutunlar: list[Baslik]


def _ay_no(ad: str) -> int:
    """"Aralık" ya da "Ara" -> 12; ay değilse 0."""
    ad = katla(ad)
    return next((no for tam, no in _AYLAR.items()
                 if len(ad) >= 3 and tam.startswith(ad)), 0)


def _tarih_coz(metin: str) -> tuple[date, str] | None:
    """Hücre tarihle BAŞLIYORSA tarihi ve kalan metni verir."""
    m = _TARIH.match(metin)
    if not m:
        return None
    if m.group(3):
        ay, yil = int(m.group(3)), int(m.group(4))
    else:
        ay, yil = _ay_no(m.group(5)), int(m.group(6))
    try:
        gun = date(yil + 2000 if yil < 100 else yil, ay, int(m.group(1)))
    except ValueError:
        return None
    return gun, _SAAT.sub("", metin[m.end():]).strip()


def _tutar_coz(m: re.Match) -> tuple[int, str]:
    kurus = int(m.group("sayi").replace(".", "").replace(",", ""))
    return kurus, m.group("on") or m.group("arka")


def _basligi_coz(satir: list[Hucre]) -> list[Baslik] | None:
    katli = [(h, katla(h.metin)) for h in satir]
    if any(_tarih_coz(h.metin) or _TUTAR.fullmatch(h.metin) for h in satir):
        return None
    if not any("tarih" in m for _, m in katli):
        return None
    tutarlar = [h for h, m in katli
                if ("tutar" in m or m in ("tl", "try")
                    or _YONLU_SUTUN.fullmatch(m))
                and not _BASKA_SUTUN.search(m)]
    if not tutarlar:
        return None
    tl = [h for h in tutarlar if re.search(r"\b(tl|try)\b", katla(h.metin))]
    tek = [h for h in tutarlar if not _YONLU_SUTUN.fullmatch(katla(h.metin))]
    secilen = ([h for h in tl if h in tek] or tek or tutarlar[:1])[-1]
    return [Baslik(h, h is secilen, m) for h, m in katli
            if h is secilen or h in tutarlar or _BASKA_SUTUN.search(m)]


def _satiri_coz(satir: list[Hucre], sutunlar) -> Satir | None:
    for no, hucre in enumerate(satir):
        cozulen = _tarih_coz(hucre.metin)
        if cozulen:
            break
    else:
        return None
    tarih, kalan = cozulen
    aciklama, tutarlar = [kalan] if kalan else [], []
    sonraki: list[str] = []         # tutarlardan SONRA gelen metin
    for h in satir[no + 1:]:
        tam = _TUTAR.fullmatch(h.metin)
        if tam:
            tutarlar.append((h, *_tutar_coz(tam)))
            continue
        if tutarlar and h.metin in ("+", "-"):
            # İşaret tutardan uzak basılmış; atlanırsa ödeme harcama sanılır.
            onceki, kurus, isaret = tutarlar[-1]
            tutarlar[-1] = (onceki, kurus, isaret or h.metin)
            continue
        sonda = _SONDA_TUTAR.fullmatch(h.metin)
        if sonda and not tutarlar:
            # Açıklama ile tutar bitişik basılmış; tutarın yeri sağ kenardır.
            tutarlar.append((Hucre(h.sag - 1, h.sag, ""), *_tutar_coz(sonda)))
            aciklama.append(sonda.group("once"))
        elif not tutarlar:
            aciklama.append(h.metin)
        elif h.metin.upper() not in ("TL", "TRY", "₺"):
            sonraki.append(h.metin)
    if not tutarlar and kalan:
        sonda = _SONDA_TUTAR.fullmatch(kalan)
        if sonda:
            tutarlar.append(
                (Hucre(hucre.sag - 1, hucre.sag, ""), *_tutar_coz(sonda)))
            aciklama = [sonda.group("once")]
    metin = " ".join(aciklama)
    ikinci = _tarih_coz(metin)          # "işlem tarihi" + "valör"
    if ikinci:
        metin = ikinci[1]
    metin = _SAAT.sub("", metin).strip()
    if not _HARF.search(metin):
        metin = " ".join(sonraki)
    # Parantezli taksit eki doğal anahtardan silinir; aynı alışverişin
    # sonraki taksiti "zaten var" sayılıp kaybolurdu.
    metin = _TAKSIT.sub(r"\1/\2", metin)
    if not tutarlar:
        return None
    if not _HARF.search(metin):
        metin = ""
    return Satir(tarih, hucre.sol, metin, tutarlar, sutunlar)


def tutarlari_sec(
    islemler: list[Satir], yol: Path
) -> list[tuple[Satir, int, str]]:
    """Her işlemin tutarını, aynı düzendeki satırlara BİRLİKTE bakarak seçer.

    Tek satıra bakıp en yakın başlığı seçmek yanıltır: başlık sola, tutar
    sağa yaslıysa tutar komşu sütunun başlığına daha yakın düşer.
    """
    gruplar: dict[tuple, list[Satir]] = {}
    for satir in islemler:
        duzen = tuple((round(b.hucre.sol), b.islem_mi)
                      for b in satir.sutunlar)
        gruplar.setdefault(duzen, []).append(satir)
    secilen = {}
    for grup in gruplar.values():
        sutun = _tutar_sutunu(grup, yol)
        for satir in grup:
            secilen[id(satir)] = next(
                (k, i) for h, k, i in satir.tutarlar if not uzaklik(h, sutun))
    return [(s, *secilen[id(s)]) for s in islemler]


def tutar_sutunlari(grup: list[Satir]) -> list[Hucre]:
    """Alt alta (yatayda örtüşerek) duran tutarları sütunlara toplar."""
    sutunlar: list[Hucre] = []
    for h in sorted((h for s in grup for h, *_ in s.tutarlar),
                    key=lambda h: h.sol):
        if sutunlar and h.sol <= sutunlar[-1].sag:
            son = sutunlar[-1]
            sutunlar[-1] = Hucre(son.sol, max(son.sag, h.sag), "")
        else:
            sutunlar.append(h)
    return sutunlar


def basliklari_esle(
    sutunlar: list[Hucre], basliklar: list[Baslik]
) -> list[tuple[Hucre, Baslik]]:
    if len(basliklar) == len(sutunlar):
        # Sayılar tutuyorsa sıra, uzaklıktan güvenilirdir.
        return list(zip(sutunlar, basliklar))
    return [(c, min(basliklar, key=lambda b: uzaklik(c, b.hucre)))
            for c in sutunlar]


def _tutar_sutunu(grup: list[Satir], yol: Path) -> Hucre:
    """Alt alta gelen tutarlar bir sütundur; işlem tutarı HER satırda vardır.

    Puan, taksit gibi sütunlar bazı satırlarda boştur. Birden çok sütun her
    satırda doluysa karar başlığındır.
    """
    sutunlar = tutar_sutunlari(grup)
    dolu = [
        c for c in sutunlar
        if all(sum(not uzaklik(h, c) for h, *_ in s.tutarlar) == 1
               for s in grup)
    ]
    basliklar = grup[0].sutunlar
    if len(dolu) > 1 and basliklar:
        dolu = [c for c, b in basliklari_esle(sutunlar, basliklar)
                if b.islem_mi and c in dolu]
    if len(dolu) == 1:
        return dolu[0]
    # Yalnızca DÜZEN bilgisi: tutar, tarih ya da açıklama yazılmaz.
    doluluk = ", ".join(
        str(sum(any(not uzaklik(h, c) for h, *_ in s.tutarlar)
                for s in grup))
        for c in sutunlar)
    raise BozukEkstreHatasi(
        f"{yol.name}: işlem tutarının hangi sütunda olduğu belirlenemedi "
        f"(düzen: {len(grup)} işlem, {len(sutunlar)} tutar sütunu, "
        f"dolu satırlar {doluluk}, tanınan başlık {len(basliklar)})")


def uzaklik(a: Hucre, b: Hucre) -> float:
    return max(0.0, a.sol - b.sag, b.sol - a.sag)


def islemleri_bul(satirlar: list[list[Hucre]]) -> tuple[list[Satir], int]:
    """İşlem satırları ve ilk işlemden önceki satır sayısı."""
    sutunlar: list[Baslik] = []
    adaylar: list[tuple[int, Satir]] = []
    for no, satir in enumerate(satirlar):
        baslik = _basligi_coz(satir)
        if baslik:
            sutunlar = baslik
            continue
        cozulen = _satiri_coz(satir, sutunlar)
        if cozulen and not cozulen.aciklama:
            cozulen = replace(
                cozulen, aciklama=_komsu_aciklama(satirlar, no, cozulen.sol))
        if cozulen and cozulen.aciklama and not _DEVIR.search(
                katla(cozulen.aciklama)):
            adaylar.append((no, cozulen))
    if not adaylar:
        return [], len(satirlar)
    # Özet kutusundaki tarihler işlem sanılmasın: işlemlerin tarihi
    # alt alta aynı hizadadır.
    hizalar = [a.sol for _, a in adaylar]
    hiza = Counter(
        {h: sum(abs(h - d) <= _HIZA for d in hizalar) for h in hizalar}
    ).most_common(1)[0][0]
    secilen = [(no, a) for no, a in adaylar if abs(a.sol - hiza) <= _HIZA]
    return [a for _, a in secilen], secilen[0][0]


def _komsu_aciklama(satirlar, no: int, tarih_sol: float) -> str:
    """İki satıra bölünmüş açıklama, tarih satırının üstünde ve altında kalır."""
    parcalar = []
    for komsu in (no - 1, no + 1):
        if not 0 <= komsu < len(satirlar):
            continue
        hucreler = satirlar[komsu]
        metin = " ".join(h.metin for h in hucreler)
        if (hucreler[0].sol > tarih_sol + _HIZA and _HARF.search(metin)
                and not _basligi_coz(hucreler)
                and not any(_tarih_coz(h.metin) or _TUTAR.fullmatch(h.metin)
                            for h in hucreler)):
            parcalar.append(metin)
    return " ".join(parcalar)


def duzen_ozeti(satirlar: list[list[Hucre]]) -> str:
    """Hata mesajı için: belgenin içeriği değil, yalnızca SAYILAR."""
    tarihli = sum(any(_tarih_coz(h.metin) for h in s) for s in satirlar)
    tutarli = sum(any(_TUTAR.fullmatch(h.metin)
                      or _SONDA_TUTAR.fullmatch(h.metin) for h in s)
                  for s in satirlar)
    baslik = any(_basligi_coz(s) for s in satirlar)
    return (f"{len(satirlar)} satır, {tarihli} tarihli, {tutarli} tutarlı, "
            f"tablo başlığı {'var' if baslik else 'yok'}")
