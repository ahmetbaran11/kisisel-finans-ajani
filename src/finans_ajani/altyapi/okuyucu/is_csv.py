"""Profil B — "İş Bankası" tarzı CSV adaptörü (Adapter kalıbı, İster 2).

Profil A'dan FARKLARI:
  * Ayraç        : ,
  * Tarih        : 2026-03-14  (ISO)
  * Ondalık      : .
  * Tutar        : İKİ ayrı sütun (Borc / Alacak), işaretsiz
  * Referans no  : VAR  -> idempotentlik Seviye 2 (kesin kimlik) devreye girer
  * Karşı taraf  : AYRI sütun -> maskeleme buraya da bakmak zorunda (İster 4)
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

_GEREKLI = {"Date", "Description", "Debit", "Credit", "Reference"}


class IsCsvOkuyucu:
    @property
    def profil_adi(self) -> str:
        return "is-csv"

    def tanir(self, yol: Path) -> bool:
        if yol.suffix.lower() != ".csv":
            return False
        try:
            ilk = yol.read_text(encoding="utf-8-sig").splitlines()[:1]
        except (OSError, UnicodeDecodeError, IndexError):
            return False
        if not ilk:
            return False
        sutunlar = {s.strip() for s in ilk[0].split(",")}
        return _GEREKLI.issubset(sutunlar)

    def oku(self, yol: Path) -> Iterator[HamSatir]:
        with yol.open(encoding="utf-8-sig", newline="") as dosya:
            for sira, kayit in enumerate(csv.DictReader(dosya)):
                if not any((kayit.get(a) or "").strip() for a in _GEREKLI):
                    continue
                ham_tarih = (kayit.get("Date") or "").strip()
                try:
                    tarih = datetime.strptime(ham_tarih, "%Y-%m-%d").date()
                except ValueError as e:
                    raise BozukEkstreHatasi(
                        f"{yol.name}: satır {sira + 1} tarih çözümlenemedi: "
                        f"{ham_tarih!r}"
                    ) from e

                borc = (kayit.get("Debit") or "").strip()
                alacak = (kayit.get("Credit") or "").strip()
                if bool(borc) == bool(alacak):
                    raise BozukEkstreHatasi(
                        f"{yol.name}: satır {sira + 1} Debit/Credit sütunlarından "
                        f"tam olarak biri dolu olmalı (borc={borc!r}, alacak={alacak!r})"
                    )
                try:
                    tutar = Para.metinden(borc or alacak, ondalik_ayraci=".")
                except GecersizParaHatasi as e:
                    raise BozukEkstreHatasi(
                        f"{yol.name}: satır {sira + 1} tutar çözümlenemedi"
                    ) from e

                referans = (kayit.get("Reference") or "").strip() or None
                karsi = (kayit.get("Counterparty") or "").strip() or None
                yield HamSatir(
                    tarih=tarih,
                    aciklama=(kayit.get("Description") or "").strip(),
                    tutar=tutar,
                    yon=IslemYonu.BORC if borc else IslemYonu.ALACAK,
                    banka_referans_no=referans,
                    karsi_taraf=karsi,
                    kanal=(kayit.get("Channel") or "").strip() or None,
                    dosya_ici_sira=sira,
                )
