"""Profil C — PDF hesap ekstresi okuyucusu (Adapter, İster 2).

ÜÇÜNCÜ BİÇİM, ÜÇÜNCÜ SORUN. İlk iki adaptör metin ayrıştırıyordu:
Profil A işaretli tek tutar sütunu, Profil B ayrı Borç/Alacak sütunları.
PDF'te sütun diye bir şey YOKTUR; yalnızca sayfadaki konum vardır. Tutarın
borç mu alacak mı olduğu, hangi sütunun ALTINA denk geldiğiyle belli olur.

Bu yüzden okuyucu sütun sınırlarını BAŞLIK SATIRINDAN öğrenir ve her
tutarı en yakın sütuna yazar. Sabit sütun numarası gömmek, bankanın
şablonunu bir punto değiştirmesiyle bütün ekstreyi borç kaydına
çevirirdi — ve bu, sessizce olurdu.

Adaptörün sınırı burada da aynı: tanımadığını REDDEDER. Tanıyormuş gibi
yapıp yarısını okumak, idempotentlik katmanını da zehirler (eksik satırlı
bir içe aktarma "tamam" sayılır ve bir daha denenmez).
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import date
from pathlib import Path

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.para import GecersizParaHatasi, Para
from finans_ajani.altyapi.okuyucu.pdf_metin import PdfOkunamadi, metni_cikar
from finans_ajani.uygulama.portlar.ekstre_okuyucu import (
    BozukEkstreHatasi,
    HamSatir,
)

PROFIL_ADI = "akdeniz-pdf"
_IMZA = "AKDENIZ BANKASI"
_BASLIK = re.compile(r"\bTARIH\b.*\bACIKLAMA\b.*\bBORC\b.*\bALACAK\b")
_TARIH = re.compile(r"^(\d{2})\.(\d{2})\.(\d{4})\s+(.*)$")
_TUTAR = re.compile(r"\d{1,3}(?:\.\d{3})*,\d{2}")
# Sütun kaymasında yanlış tarafa yazmaktansa reddetmek için: bir tutarın
# sütun merkezine uzaklığı bu eşiği aşarsa satır bozuk sayılır.
_EN_FAZLA_SAPMA = 14


def _tutari_coz(metin: str) -> Para:
    return Para.metinden(metin, ondalik_ayraci=",")


class PdfEkstreOkuyucu:
    @property
    def profil_adi(self) -> str:
        return PROFIL_ADI

    def tanir(self, yol: Path) -> bool:
        if yol.suffix.lower() != ".pdf":
            return False
        try:
            metin = metni_cikar(yol.read_bytes())
        except (OSError, PdfOkunamadi):
            return False
        return _IMZA in metin and bool(_BASLIK.search(metin))

    def oku(self, yol: Path) -> Iterator[HamSatir]:
        try:
            metin = metni_cikar(yol.read_bytes())
        except PdfOkunamadi as hata:
            raise BozukEkstreHatasi(f"{yol.name}: {hata}") from hata

        satirlar = metin.splitlines()
        borc_sutunu, alacak_sutunu = self._sutunlari_bul(satirlar, yol)

        sira = 0
        for ham in satirlar:
            eslesme = _TARIH.match(ham.strip() and ham or "")
            if not eslesme:
                continue
            gun, ay, yil, kalan = eslesme.groups()
            tutarlar = list(_TUTAR.finditer(ham))
            if not tutarlar:
                # Tarihle başlayan ama tutarsız satır: devam satırı ya da
                # dipnot. Atlanır, hata değildir.
                continue
            if len(tutarlar) > 1:
                raise BozukEkstreHatasi(
                    f"{yol.name}: tek satırda {len(tutarlar)} tutar var, "
                    f"hangisinin işlem olduğu belirsiz: {ham.strip()!r}"
                )
            tutar_eslesmesi = tutarlar[0]
            yon = self._yonu_bul(
                tutar_eslesmesi.end(), borc_sutunu, alacak_sutunu, ham, yol
            )
            aciklama = _TUTAR.sub("", kalan).strip()
            try:
                tarih = date(int(yil), int(ay), int(gun))
                tutar = _tutari_coz(tutar_eslesmesi.group(0))
            except (ValueError, GecersizParaHatasi) as hata:
                raise BozukEkstreHatasi(
                    f"{yol.name}: satır çözülemedi ({hata}): {ham.strip()!r}"
                ) from hata
            sira += 1
            yield HamSatir(
                tarih=tarih,
                aciklama=aciklama,
                tutar=tutar,
                yon=yon,
                kanal="PDF",
                dosya_ici_sira=sira,
            )

    @staticmethod
    def _sutunlari_bul(satirlar: list[str], yol: Path) -> tuple[int, int]:
        """Sütun sınırlarını BAŞLIKTAN öğrenir, sabit sayı gömmez."""
        for ham in satirlar:
            if _BASLIK.search(ham):
                return ham.index("BORC") + len("BORC"), ham.index(
                    "ALACAK"
                ) + len("ALACAK")
        raise BozukEkstreHatasi(
            f"{yol.name}: sütun başlığı (TARIH/ACIKLAMA/BORC/ALACAK) "
            "bulunamadı; sütunların yeri bilinmeden tutar yönü belirlenemez"
        )

    @staticmethod
    def _yonu_bul(
        bitis: int, borc: int, alacak: int, ham: str, yol: Path
    ) -> IslemYonu:
        borc_sapmasi, alacak_sapmasi = abs(bitis - borc), abs(bitis - alacak)
        if min(borc_sapmasi, alacak_sapmasi) > _EN_FAZLA_SAPMA:
            raise BozukEkstreHatasi(
                f"{yol.name}: tutar hiçbir sütuna hizalanmıyor "
                f"(konum {bitis}, borç {borc}, alacak {alacak}): "
                f"{ham.strip()!r}"
            )
        return IslemYonu.BORC if borc_sapmasi <= alacak_sapmasi else IslemYonu.ALACAK
