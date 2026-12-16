"""Profil A — "VakıfBank" tarzı CSV adaptörü (Adapter kalıbı, İster 2).

Biçim özellikleri — Profil B ile FARKLARI kasıtlıdır, Adapter'ın yükü budur:
  * Ayraç        : ;
  * Tarih        : 14.03.2026  (gün.ay.yıl)
  * Ondalık      : ,           (binlik ayracı .)
  * Tutar        : TEK sütun, işaretli (eksi = gider)
  * Referans no  : YOK  -> idempotentlik Seviye 3'e (doğal anahtar) düşer
  * Önsöz        : dosyanın başında 2 satır başlık metni var
"""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Iterator

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.para import GecersizParaHatasi, Para
from finans_ajani.uygulama.portlar.ekstre_okuyucu import (
    BozukEkstreHatasi,
    HamSatir,
)

_BASLIKLAR = ("Tarih", "Aciklama", "Tutar", "Bakiye")


def _metni_oku(yol: Path) -> list[str]:
    return yol.read_text(encoding="utf-8-sig").splitlines()


class VakifCsvOkuyucu:
    @property
    def profil_adi(self) -> str:
        return "vakif-csv"

    def tanir(self, yol: Path) -> bool:
        if yol.suffix.lower() != ".csv":
            return False
        try:
            satirlar = _metni_oku(yol)
        except (OSError, UnicodeDecodeError):
            return False
        return any(
            ";".join(_BASLIKLAR) in s.replace("Açıklama", "Aciklama")
            for s in satirlar[:6]
        )

    def oku(self, yol: Path) -> Iterator[HamSatir]:
        satirlar = _metni_oku(yol)
        baslik_indeksi = next(
            (
                i
                for i, s in enumerate(satirlar)
                if s.replace("Açıklama", "Aciklama").startswith("Tarih;")
            ),
            None,
        )
        if baslik_indeksi is None:
            raise BozukEkstreHatasi(f"{yol.name}: başlık satırı bulunamadı")

        okuyucu = csv.reader(satirlar[baslik_indeksi + 1:], delimiter=";")
        for sira, alanlar in enumerate(okuyucu):
            if not alanlar or not any(a.strip() for a in alanlar):
                continue
            if len(alanlar) < 3:
                raise BozukEkstreHatasi(
                    f"{yol.name}: satır {sira + 1} eksik sütun: {alanlar!r}"
                )
            ham_tarih, aciklama, ham_tutar = alanlar[0], alanlar[1], alanlar[2]
            try:
                tarih = datetime.strptime(ham_tarih.strip(), "%d.%m.%Y").date()
            except ValueError as e:
                raise BozukEkstreHatasi(
                    f"{yol.name}: satır {sira + 1} tarih çözümlenemedi: {ham_tarih!r}"
                ) from e
            try:
                tutar = Para.metinden(ham_tutar, ondalik_ayraci=",")
            except GecersizParaHatasi as e:
                raise BozukEkstreHatasi(
                    f"{yol.name}: satır {sira + 1} tutar çözümlenemedi: {ham_tutar!r}"
                ) from e
            eksi = ham_tutar.strip().startswith("-")
            yield HamSatir(
                tarih=tarih,
                aciklama=aciklama.strip(),
                tutar=tutar,
                yon=IslemYonu.BORC if eksi else IslemYonu.ALACAK,
                banka_referans_no=None,
                dosya_ici_sira=sira,
            )
