"""Ollama adaptörü — yerel model sunucusuyla konuşur.

Harici kütüphane yok: `urllib.request` yeterli. Sunucu `localhost:11434`
üzerinde çalışır; veri makineden çıkmaz. Buna rağmen maskeleme uygulanır —
gizlilik sınırı ağ sınırı değil, port sınırıdır (ADR-0010).

`temperature=0` ve sabit `seed`: sözleşmenin S7 (kararlılık) maddesinin
mümkün olduğunca yüksek çıkması için. Garanti değildir, bu yüzden S7 bir
EŞİK sorar, eşitlik değil.
"""
from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request

from finans_ajani.uygulama.portlar.llm_istemcisi import (
    LlmYanitHatasi,
    LlmZamanAsimiHatasi,
)
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandiriciErisimHatasi,
)

VARSAYILAN_ADRES = "http://localhost:11434"
# Model seçimi bir ALTYAPI kararıdır; use-case katmanı etkilenmez.
# qwen2.5:7b seçildi çünkü işyeri adları Türkçedir ve 3B'lik modeller
# Türkçede belirgin biçimde zayıf kalır. Başka bir model denemek için
# `--model` yeterlidir; kod değişmez (ADR-0003'ün pratik karşılığı).
VARSAYILAN_MODEL = "qwen2.5:7b"


class OllamaIstemcisi:
    def __init__(
        self,
        model: str = VARSAYILAN_MODEL,
        adres: str = VARSAYILAN_ADRES,
        tohum: int = 42,
    ) -> None:
        self._model = model
        self._adres = adres.rstrip("/")
        self._tohum = tohum

    @property
    def model_adi(self) -> str:
        return self._model

    def erisilebilir_mi(self) -> bool:
        """Sunucu ayakta VE model inmiş mi?

        İkisini ayrı ayrı sormak yetmez. Sunucu ayakta ama model henüz
        inmemişken "erişilebilir" demek, testlerin atlanmak yerine
        "model not found" ile patlaması demektir. Bu, indirme sürerken
        bizzat yaşandı: `ollama serve` açılır açılmaz atlanan testler
        koşmaya başladı.
        """
        return self._model in (self.inmis_modeller() or frozenset())

    def sunucu_ayakta_mi(self) -> bool:
        """Yalnızca sunucuyu sorar, modeli DEĞİL.

        "Sunucu kapalı" ile "model inmemiş" ayrı tanılardır ve ayrı
        çözümleri vardır (`ollama serve` / `ollama pull`). Tek bir bayrakla
        ikisini birden söylemeye çalışmak, kullanıcıya yanlış komutu
        önermek demektir.
        """
        return self.inmis_modeller() is not None

    def inmis_modeller(self) -> frozenset[str] | None:
        """Sunucudaki modellerin adları; sunucuya ULAŞILAMAZSA None.

        Boş küme ile None farklı şeylerdir: boş küme "sunucu ayakta, hiç
        model yok", None "sunucu yok".
        """
        try:
            with urllib.request.urlopen(
                f"{self._adres}/api/tags", timeout=2
            ) as yanit:
                etiketler = json.loads(yanit.read().decode("utf-8"))
        except (urllib.error.URLError, socket.timeout, OSError, ValueError):
            return None
        adlar = set()
        for model in etiketler.get("models") or ():
            ad = model.get("name") or model.get("model") or ""
            if ad:
                adlar.add(ad)
                # "qwen2.5:7b" ve "qwen2.5" ikisi de kabul edilsin
                adlar.add(ad.split(":")[0])
        return frozenset(adlar)

    def uret(self, istem: str, sure_butcesi_sn: float) -> str:
        govde = json.dumps({
            "model": self._model,
            "prompt": istem,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "seed": self._tohum},
        }).encode("utf-8")

        istek = urllib.request.Request(
            f"{self._adres}/api/generate",
            data=govde,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(istek, timeout=sure_butcesi_sn) as yanit:
                ham = json.loads(yanit.read().decode("utf-8"))
        except socket.timeout as hata:
            raise LlmZamanAsimiHatasi(
                f"Model {sure_butcesi_sn}s içinde cevap vermedi"
            ) from hata
        except urllib.error.HTTPError as hata:
            raise SiniflandiriciErisimHatasi(
                f"Ollama HTTP {hata.code}: {hata.reason}"
            ) from hata
        except urllib.error.URLError as hata:
            raise SiniflandiriciErisimHatasi(
                f"Ollama'ya ulaşılamadı ({self._adres}): {hata.reason}. "
                "`ollama serve` çalışıyor mu?"
            ) from hata
        except (OSError, json.JSONDecodeError) as hata:
            raise SiniflandiriciErisimHatasi(f"Ollama yanıtı okunamadı: {hata}") from hata

        metin = ham.get("response")
        if not isinstance(metin, str):
            raise LlmYanitHatasi(f"Beklenen 'response' alanı yok: {list(ham)}")
        return metin
