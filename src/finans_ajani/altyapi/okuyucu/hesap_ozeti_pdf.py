"""Profil E — genel hesap / banka kartı özeti PDF'i (Adapter, İster 2).

Belirli bir bankayı ya da başlığı aramaz; içinde işlem tablosu olan her
PDF'i dener. Listede SONDUR ve her PDF'i kabul eder: okuyamazsa "biçim
tanınmadı" yerine asıl nedeni (şifreli, taranmış, tablo yok) söyler.

YÖN üç kanıttan, güvenilirlik sırasıyla bulunur:

  1. BAKİYE   — bakiye azaldıysa para çıkmıştır. Aynı hesap, atlanmış bir
                satırı da yakalar: bakiye tutmuyorsa dosya REDDEDİLİR.
  2. SÜTUN    — ayrı Borç ve Alacak sütunları.
  3. İŞARET   — hesapta eksi çıkıştır. Banka kartı özetinde bankaya göre
                değişir; orada çoğunluk harcama kabul edilir.

Hiçbiri yoksa yön TAHMİN EDİLMEZ.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from pathlib import Path

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.normalizasyon import katla
from finans_ajani.alan.deger_nesneleri.para import Para
from finans_ajani.altyapi.okuyucu.pdf_metin import PdfOkunamadi
from finans_ajani.altyapi.okuyucu.pdf_tablo import (
    Satir,
    basliklari_esle,
    duzen_ozeti,
    islemleri_bul,
    tutar_sutunlari,
    tutarlari_sec,
    uzaklik,
)
from finans_ajani.altyapi.okuyucu.pdf_yerlesim import satirlari_cikar
from finans_ajani.uygulama.portlar.ekstre_okuyucu import (
    BozukEkstreHatasi,
    HamSatir,
)

PROFIL_ADI = "hesap-ozeti-pdf"
BORC, ALACAK = IslemYonu.BORC, IslemYonu.ALACAK
_KART = re.compile(
    r"tl ?card|tl ?kart|banka kart|debit|on odemeli"
    r"|kart (no|numara|ozet|hesap|ekstre)")
_CIKAN = re.compile(r"borc|cikan|cekilen")
_GIREN = re.compile(r"alacak|giren|yatan")

Sonuc = list[tuple[int, IslemYonu]]         # her satır için kuruş ve yön


class HesapOzetiPdfOkuyucu:
    @property
    def profil_adi(self) -> str:
        return PROFIL_ADI

    def tanir(self, yol: Path) -> bool:
        return yol.suffix.lower() == ".pdf"

    def oku(self, yol: Path) -> Iterator[HamSatir]:
        try:
            satirlar = satirlari_cikar(yol.read_bytes())
        except (OSError, PdfOkunamadi) as hata:
            raise BozukEkstreHatasi(f"{yol.name}: {hata}") from hata

        islemler, ilk = islemleri_bul(satirlar)
        # Başlıksız tek satır, dekont ya da fatura da olabilir.
        if not islemler or (len(islemler) < 2 and not islemler[0].sutunlar):
            raise BozukEkstreHatasi(
                f"{yol.name}: PDF açıldı ama içinde işlem tablosu "
                f"bulunamadı (düzen: {duzen_ozeti(satirlar)})")
        ust_metin = katla(
            "\n".join(h.metin for s in satirlar[:ilk] for h in s))
        sonuc = (
            _bakiyeden(islemler, yol)
            or _sutundan(islemler)
            or _isaretten(islemler, bool(_KART.search(ust_metin)), yol)
        )
        for sira, (satir, (kurus, yon)) in enumerate(zip(islemler, sonuc)):
            yield HamSatir(
                tarih=satir.tarih, aciklama=satir.aciklama,
                tutar=Para(kurus), yon=yon, dosya_ici_sira=sira,
            )


def _hucreler(satir: Satir, sutunlar) -> dict[int, tuple[int, str]]:
    """Sütun no -> (kuruş, işaret)."""
    return {
        no: (kurus, isaret)
        for h, kurus, isaret in satir.tutarlar
        for no, sutun in enumerate(sutunlar) if not uzaklik(h, sutun)
    }


def _bakiyeden(islemler: list[Satir], yol: Path) -> Sonuc | None:
    if len(islemler) < 2:
        return None
    sutunlar = tutar_sutunlari(islemler)
    tablo = [_hucreler(s, sutunlar) for s in islemler]
    # Yeni işlem üstte de altta da olabilir.
    ters = islemler[0].tarih > islemler[-1].tarih
    belirsiz = islemler[0].tarih == islemler[-1].tarih
    for bakiye in reversed(range(len(sutunlar))):
        if not all(bakiye in s for s in tablo):
            continue
        bulunan = {
            yonu: sonuc for yonu in (ters, not ters)
            if (sonuc := _bakiyeyi_yurut(
                tablo[::-1] if yonu else tablo, bakiye, len(sutunlar)))
        }
        if not bulunan or (belirsiz and len(bulunan) > 1):
            continue
        yonu = next(iter(bulunan))
        sonuc = bulunan[yonu][::-1] if yonu else bulunan[yonu]
        sirasiz = [no for no, s in enumerate(sonuc) if s is None]
        if sirasiz:
            raise BozukEkstreHatasi(
                f"{yol.name}: ilk işlemin yönü (gelir mi gider mi) "
                "belirlenemedi")
        return sonuc
    if any("bakiye" in b.ad for b in islemler[0].sutunlar):
        doluluk = ", ".join(str(sum(no in s for s in tablo))
                            for no in range(len(sutunlar)))
        raise BozukEkstreHatasi(
            f"{yol.name}: bakiye işlemlerle tutmuyor; okunamayan satır "
            f"olabilir (düzen: {len(islemler)} işlem, {len(sutunlar)} tutar "
            f"sütunu, dolu satırlar {doluluk})")
    return None


def _bakiyeyi_yurut(tablo, bakiye: int, sutun_sayisi: int) -> list | None:
    """Eskiden yeniye sıralı tabloda her bakiye farkı bir tutara eşit mi?

    İlk satırın farkı bilinmez; yönü diğer satırlardan öğrenilir.
    """
    def deger(satir) -> int:
        kurus, isaret = satir[bakiye]
        return -kurus if isaret == "-" else kurus

    ogrenilen: dict[tuple[int, str], set[IslemYonu]] = {}
    sonuc: list = []
    for once, simdi in zip(tablo, tablo[1:]):
        fark = deger(simdi) - deger(once)
        eslesen = [(no, isaret) for no, (kurus, isaret) in simdi.items()
                   if no != bakiye and kurus and kurus == abs(fark)]
        if not eslesen:
            return None
        yon = ALACAK if fark > 0 else BORC
        # İşaret bakiyeyle çelişiyorsa sıra yanlış varsayılmıştır.
        if any(i == ("-" if fark > 0 else "+") for _, i in eslesen):
            return None
        for anahtar in eslesen:
            ogrenilen.setdefault(anahtar, set()).add(yon)
        sonuc.append((abs(fark), yon))
    return [_ilk_satir(tablo[0], bakiye, ogrenilen, sutun_sayisi), *sonuc]


def _ilk_satir(satir, bakiye: int, ogrenilen, sutun_sayisi: int):
    bilinen = {no for no, _ in ogrenilen}
    adaylar = [(no, k, i) for no, (k, i) in satir.items()
               if no != bakiye and k]
    adaylar = [a for a in adaylar if a[0] in bilinen] or adaylar
    if len(adaylar) != 1:
        return None
    no, kurus, isaret = adaylar[0]
    if isaret:
        return kurus, BORC if isaret == "-" else ALACAK
    yonler = ogrenilen.get((no, ""), set())
    if len(yonler) == 1:
        return kurus, next(iter(yonler))
    if not yonler and (no, "-") in ogrenilen:
        return kurus, ALACAK
    if not yonler and (no, "+") in ogrenilen:
        return kurus, BORC
    if not yonler and sutun_sayisi == 3:
        # Borç/Alacak ayrı sütunlarda: öbürünün yönü biliniyorsa bu tersidir.
        diger = set().union(*ogrenilen.values())
        if len(diger) == 1:
            return kurus, BORC if diger == {ALACAK} else ALACAK
    return None


def _sutundan(islemler: list[Satir]) -> Sonuc | None:
    """Borç ve Alacak ayrı sütunlardaysa."""
    sutunlar = tutar_sutunlari(islemler)
    basliklar = islemler[0].sutunlar
    if not (any(_CIKAN.match(b.ad) for b in basliklar)
            and any(_GIREN.match(b.ad) for b in basliklar)):
        return None
    yonler = {}
    for no, (_, b) in enumerate(basliklari_esle(sutunlar, basliklar)):
        if _CIKAN.match(b.ad):
            yonler[no] = BORC
        elif _GIREN.match(b.ad):
            yonler[no] = ALACAK
    sonuc = []
    for satir in islemler:
        dolu = [(kurus, yonler[no])
                for no, (kurus, _) in _hucreler(satir, sutunlar).items()
                if no in yonler and kurus]
        if len(dolu) != 1:
            return None
        sonuc.append(dolu[0])
    return sonuc


def _isaretten(islemler: list[Satir], kart_mi: bool, yol: Path) -> Sonuc:
    secilen = [(k, i) for _, k, i in tutarlari_sec(islemler, yol)]
    eksi = sum(i == "-" for _, i in secilen)
    arti = sum(i == "+" for _, i in secilen)
    isaretsiz = len(secilen) - eksi - arti
    if arti:
        # "+" her belgede giriştir; kalanı (eksi ya da işaretsiz) çıkıştır.
        if not (eksi and isaretsiz):
            return [(k, ALACAK if i == "+" else BORC) for k, i in secilen]
    elif not kart_mi:
        if eksi:
            return [(k, BORC if i == "-" else ALACAK) for k, i in secilen]
    elif eksi >= 2 * isaretsiz:
        return [(k, BORC if i == "-" else ALACAK) for k, i in secilen]
    elif isaretsiz >= 2 * eksi:
        return [(k, ALACAK if i == "-" else BORC) for k, i in secilen]
    raise BozukEkstreHatasi(
        f"{yol.name}: tutarların gelir mi gider mi olduğu belirlenemedi "
        f"(düzen: {eksi} eksi, {arti} artı, {isaretsiz} işaretsiz, "
        f"bakiye ve borç/alacak sütunu yok)")
