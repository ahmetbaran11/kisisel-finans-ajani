"""Sahte ve kaotik LLM istemcileri — test altyapısı.

NEDEN SAHTE İSTEMCİ? Sözleşme testinin model sunucusu olmadan koşması için.
Test takımı bir arka plan servisine bağımlı olursa, servis kapalıyken takım
kırmızı yanar ve ekip testlere güvenmeyi bırakır.

NEDEN KAOTİK İSTEMCİ? Sözleşmenin S8 maddesi ("alt bileşen bozulduğunda ne
olur?") ancak alt bileşen gerçekten bozulursa sınanır. Kaotik istemci
DETERMİNİSTİKTİR: bozulma türünü istemin özetinden seçer, rastgele değil.
Rastgele olsaydı test bazen geçer bazen kalırdı ve hiçbirine güvenilmezdi.
"""
from __future__ import annotations

import hashlib
import json
import re
import time

from finans_ajani.uygulama.portlar.llm_istemcisi import (
    LlmIstemcisi,
    LlmZamanAsimiHatasi,
)
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandiriciErisimHatasi,
)

#: Sahte modelin "bildiği" anahtar sözcükler. Kural dosyasından BİLEREK
#: farklıdır: aynı olsaydı doğruluk karşılaştırması iki aynı şeyi ölçerdi.
BILGI: tuple[tuple[str, str, float], ...] = (
    ("kafe", "YEMEK", 0.82),
    ("cafe", "YEMEK", 0.82),
    ("kampus", "YEMEK", 0.7),
    ("pizza", "YEMEK", 0.9),
    ("yemek", "YEMEK", 0.88),
    ("dominos", "YEMEK", 0.86),
    ("migros", "MARKET", 0.94),
    ("a101", "MARKET", 0.9),
    ("carrefour", "MARKET", 0.92),
    ("market", "MARKET", 0.8),
    ("istanbulkart", "ULASIM", 0.93),
    ("akaryakit", "ULASIM", 0.9),
    ("scooter", "ULASIM", 0.85),
    ("marti", "ULASIM", 0.8),
    ("fatura", "FATURA", 0.9),
    ("dogalgaz", "FATURA", 0.9),
    ("elektrik", "FATURA", 0.9),
    ("turkcell", "FATURA", 0.88),
    ("spotify", "EGLENCE", 0.9),
    ("steam", "EGLENCE", 0.88),
    ("cinema", "EGLENCE", 0.9),
    ("eczane", "SAGLIK", 0.92),
    ("hastane", "SAGLIK", 0.92),
    ("medicana", "SAGLIK", 0.85),
    ("waikiki", "GIYIM", 0.86),
    ("defacto", "GIYIM", 0.86),
    ("udemy", "EGITIM", 0.88),
    ("kirtasiye", "EGITIM", 0.84),
    ("kira", "KIRA", 0.95),
    ("maas", "GELIR", 0.95),
    ("burs", "GELIR", 0.9),
    ("eft", "TRANSFER", 0.75),
)


class SahteLlmIstemcisi:
    """Deterministik, ağ gerektirmeyen model taklidi.

    Gerçek bir modelin iki huyunu taklit eder: anahtar sözcük bulamazsa da
    BİR ŞEY söyler (asla "bilmiyorum" demez) ve güven skorunu kendisi uydurur.
    """

    def __init__(self, gecikme_sn: float = 0.0) -> None:
        self._gecikme = gecikme_sn

    _ACIKLAMA = re.compile(r"^-\s*a[çc][ıi]klama:\s*(.*)$", re.MULTILINE)

    @property
    def model_adi(self) -> str:
        return "sahte-model"

    @classmethod
    def _aciklamayi_ayikla(cls, istem: str) -> str:
        eslesme = cls._ACIKLAMA.search(istem)
        return eslesme.group(1) if eslesme else ""

    def uret(self, istem: str, sure_butcesi_sn: float) -> str:
        if self._gecikme:
            time.sleep(min(self._gecikme, sure_butcesi_sn))
        from finans_ajani.alan.deger_nesneleri.normalizasyon import katla

        # YALNIZCA açıklama satırına bakılır, istemin tamamına DEĞİL.
        # İlk sürüm bütün istemi tarıyordu; istemin içinde kategori listesi
        # de geçtiği için sahte model her işleme "YEMEK" diyordu ve doğruluk
        # ölçümü anlamsız çıkıyordu. Gerçek bir modelin istemi nasıl okuduğunu
        # taklit etmek, test ikizinin işidir.
        katlanmis = katla(self._aciklamayi_ayikla(istem))
        for anahtar, kategori, guven in BILGI:
            if anahtar in katlanmis:
                return json.dumps({
                    "kategori": kategori,
                    "guven": guven,
                    "gerekce": f"'{anahtar}' ifadesi geçiyor",
                })
        # Bilmediğinde de tahmin eder — DAIMA_KARAR_VERIR tavrı budur.
        return json.dumps({
            "kategori": "DIGER",
            "guven": 0.35,
            "gerekce": "tanıdık bir ifade bulunamadı, tahmin",
        })


class KaotikLlmIstemcisi:
    """S8'in sınanması: alt bileşen bozulduğunda sözleşme bozulur mu?

    Bozulma türü istemin SHA-256 özetinden seçilir; aynı istem her zaman
    aynı şekilde bozulur.
    """

    BOZULMALAR = (
        "saglam", "zaman-asimi", "sunucu-hatasi", "bozuk-json",
        "bos-yanit", "sozluk-disi", "json-degil-metin", "ic-ice-metin",
    )

    def __init__(self, temel: LlmIstemcisi | None = None) -> None:
        self._temel = temel or SahteLlmIstemcisi()

    @property
    def model_adi(self) -> str:
        return f"kaotik({self._temel.model_adi})"

    def _bozulma(self, istem: str) -> str:
        ozet = hashlib.sha256(istem.encode("utf-8")).digest()
        return self.BOZULMALAR[ozet[0] % len(self.BOZULMALAR)]

    def uret(self, istem: str, sure_butcesi_sn: float) -> str:
        bozulma = self._bozulma(istem)

        if bozulma == "zaman-asimi":
            raise LlmZamanAsimiHatasi("Model cevap vermedi (kaotik)")
        if bozulma == "sunucu-hatasi":
            raise SiniflandiriciErisimHatasi("Ollama HTTP 429 (kaotik)")
        if bozulma == "bozuk-json":
            return '{"kategori": "MARKET", "guven": '
        if bozulma == "bos-yanit":
            return ""
        if bozulma == "sozluk-disi":
            # Halüsinasyon: sözlükte olmayan bir kategori uydurur.
            return json.dumps({
                "kategori": "KRIPTO_YATIRIM", "guven": 0.99, "gerekce": "emin"
            })
        if bozulma == "json-degil-metin":
            return "Tabii ki! Bu işlem bence market alışverişi olabilir."
        if bozulma == "ic-ice-metin":
            # Model JSON'u markdown bloğuna sarar ve ölçek dışı güven verir.
            return (
                "```json\n"
                '{"kategori": "market", "guven": 1.7, "gerekce": "kesin"}\n'
                "```"
            )
        return self._temel.uret(istem, sure_butcesi_sn)
