"""Doğal anahtar — "bu işlemi daha önce gördüm mü?" sorusunun cevabı.

İKİ ANAHTAR birden üretilir ve ikisi de kaydedilir (ADR-0009):

  grup_anahtari  : DAİMA doludur. hesapId + tarih + tutar + normAçıklama + sürüm.
                   "Aynı gün, aynı tutarda, aynı açıklamalı işlemler" kümesini
                   adlandırır. Mükerrerlik sayımı DAİMA bunun üzerinden yapılır.

  islem_anahtari : grup_anahtari + ordinal. Satır düzeyinde benzersizdir;
                   veritabanındaki UNIQUE kısıt budur.

  banka_ref_anahtari : YALNIZCA ekstrede referans/dekont numarası varsa dolu.
                   Kesin kimliktir, ek bir UNIQUE kısıttır.

NEDEN ordinal şart? Aynı gün aynı kafeteryadan iki kez 45,00 TL kahve alınırsa
iki satırın grup anahtarı aynıdır. Ordinal olmasaydı UNIQUE kısıt ikinci satırı
sessizce düşürür ve kullanıcı 45 TL eksik harcama görürdü. Mükerrer kayıt
görünür ve düzeltilebilir; KAYIP kayıt görünmez — bu yüzden tasarım kayıp
tarafına değil, görünür taraf hatasına meyleder.

NEDEN iki anahtar uzayı birden? Aynı dönem önce referans numaralı CSV olarak,
sonra referans numarasız PDF olarak indirilirse; sayım yalnızca referans
anahtarı üzerinden yapılsaydı PDF'teki hiçbir satır eşleşmez ve BÜTÜN AY ikinci
kez eklenirdi. grup_anahtari her satırda bulunduğu için iki seviye aynı uzayda
buluşur.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date

from finans_ajani.alan.deger_nesneleri.normalizasyon import (
    ANAHTAR_SURUMU,
    normalize_aciklama,
)

_AYRAC = "|"


def _ozet(*parcalar: str) -> str:
    ham = _AYRAC.join(parcalar)
    return hashlib.sha256(ham.encode("utf-8")).hexdigest()


def grup_anahtari_uret(
    hesap_id: str,
    tarih: date,
    tutar_kurus: int,
    aciklama: str,
    anahtar_surumu: str = ANAHTAR_SURUMU,
) -> str:
    """Aynı gün + aynı tutar + aynı normalize açıklama kümesini adlandırır.

    Saat bilgisi bilinçli olarak dışarıda bırakılır: banka valör ve işlem saatini
    tutarsız verir, bazı biçimlerde hiç vermez.
    """
    if not hesap_id:
        raise ValueError(
            "hesap_id boş olamaz. Ekstre biçiminden hesap çıkarılamıyorsa "
            "içe aktarma reddedilir; sessiz varsayım yapılmaz (ADR-0009)."
        )
    return _ozet(
        hesap_id,
        tarih.isoformat(),
        str(tutar_kurus),
        normalize_aciklama(aciklama),
        anahtar_surumu,
    )


def islem_anahtari_uret(grup_anahtari: str, ordinal: int) -> str:
    """Satır düzeyinde benzersiz anahtar."""
    if ordinal < 1:
        raise ValueError(f"ordinal 1'den başlar, geldi: {ordinal}")
    return _ozet(grup_anahtari, str(ordinal))


def banka_ref_anahtari_uret(hesap_id: str, banka_referans_no: str) -> str:
    """Bankanın verdiği referans numarasından kesin kimlik.

    hesap_id mutlaka dahil edilir: bazı bankalar referans numarasını dönem
    içinde benzersiz yapar, küresel değil.
    """
    return _ozet(hesap_id, banka_referans_no.strip())


@dataclass(frozen=True, slots=True)
class AnahtarSeti:
    """Bir ekstre satırının bütün kimlik anahtarları."""

    grup_anahtari: str
    banka_ref_anahtari: str | None
    anahtar_surumu: str = ANAHTAR_SURUMU

    @property
    def kesin_kimlik_var(self) -> bool:
        return self.banka_ref_anahtari is not None
