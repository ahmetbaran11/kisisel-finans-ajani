"""Kullanici — web arayüzüne giriş yapan kişi.

Varlık parolayı DEĞİL, parolanın özetini taşır. Düz parola yalnızca
kayıt/giriş çağrısının ömrü boyunca bellekte bulunur; hiçbir varlıkta,
hiçbir tabloda alanı yoktur.

Doğrulama kuralları burada durur, çünkü "geçerli kullanıcı adı nedir"
bir iş kuralıdır: web formu da ileride yazılacak başka bir arayüz de
aynı cevabı almalı.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

EN_KISA_PAROLA = 8
EN_UZUN_PAROLA = 128

_AD_DESENI = re.compile(r"[a-z0-9][a-z0-9_.-]{2,31}")
_EPOSTA_DESENI = re.compile(r"[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}")


class KullaniciBilgisiGecersiz(ValueError):
    """Kullanıcının düzeltebileceği bir form hatası; mesajı ona gösterilir."""


def kullanici_adi_dogrula(ham: str) -> str:
    ad = (ham or "").strip().lower()
    if not _AD_DESENI.fullmatch(ad):
        raise KullaniciBilgisiGecersiz(
            "Kullanıcı adı 3-32 karakter olmalı; yalnızca a-z, rakam, "
            "nokta, tire ve alt çizgi kullanın."
        )
    return ad


def eposta_dogrula(ham: str) -> str:
    """E-posta İSTEĞE BAĞLIDIR; verilmişse biçimi doğru olmalı."""
    eposta = (ham or "").strip()
    if eposta and (len(eposta) > 254 or not _EPOSTA_DESENI.fullmatch(eposta)):
        raise KullaniciBilgisiGecersiz("E-posta adresi geçerli görünmüyor.")
    return eposta


def ad_soyad_dogrula(ham: str) -> str:
    ad = " ".join((ham or "").split())
    if not 1 <= len(ad) <= 80:
        raise KullaniciBilgisiGecersiz("Ad soyad 1-80 karakter olmalı.")
    return ad


def parola_dogrula(ham: str) -> str:
    if not isinstance(ham, str) or len(ham) < EN_KISA_PAROLA:
        raise KullaniciBilgisiGecersiz(
            f"Şifre en az {EN_KISA_PAROLA} karakter olmalı."
        )
    if len(ham) > EN_UZUN_PAROLA:
        raise KullaniciBilgisiGecersiz(
            f"Şifre en çok {EN_UZUN_PAROLA} karakter olabilir."
        )
    return ham


@dataclass(frozen=True, slots=True)
class Kullanici:
    kimlik: str                  # rastgele; veri klasörünün adı da budur
    kullanici_adi: str
    ad_soyad: str
    eposta: str
    parola_ozeti: str
    kurtarma_ozeti: str
    olusturma_zamani: datetime
