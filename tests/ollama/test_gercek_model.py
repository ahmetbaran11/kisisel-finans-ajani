"""Gerçek Ollama sunucusuna karşı koşan testler.

Sunucu kapalıysa ATLANIR. Test takımı bir arka plan servisine bağımlı
olmamalıdır (bkz. `sahte_istemci.py`); bu dosya isteğe bağlı bir ek
güvencedir, takımın omurgası değil.

Çalıştırmak için:
    ollama serve
    ollama pull llama3.2
    python -m pytest tests/ollama -q
"""
from __future__ import annotations

from pathlib import Path

import pytest

from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.altyapi.gizlilik.desen_maskeleyici import DesenMaskeleyici
from finans_ajani.altyapi.llm.ollama_istemcisi import OllamaIstemcisi
from finans_ajani.altyapi.siniflandirici.llm import LlmSiniflandirici
from finans_ajani.altyapi.siniflandirici.maskeleyen import (
    MaskeleyenSiniflandirici,
)
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandiriciKaynagi,
)

from tests.sozlesme.fiksturler import istek
from tests.sozlesme.sozlesme_temeli import SiniflandiriciSozlesmesi

KURALLAR = Path(__file__).resolve().parents[2] / "veri" / "kurallar.json"


def _neden_atlanir() -> str:
    istemci = OllamaIstemcisi()
    inmisler = istemci.inmis_modeller()
    if inmisler is None:
        return "Ollama sunucusu kapalı (`ollama serve` ile açın)"
    if istemci.model_adi.split(":")[0] not in inmisler:
        return (
            f"'{istemci.model_adi}' modeli inmemiş "
            f"(`ollama pull {istemci.model_adi}`). Sunucudakiler: "
            f"{sorted(inmisler) or 'yok'}"
        )
    return ""


_ATLAMA_NEDENI = _neden_atlanir()
ollama_gerekir = pytest.mark.skipif(bool(_ATLAMA_NEDENI), reason=_ATLAMA_NEDENI)


@ollama_gerekir
class TestGercekModelSozlesme(SiniflandiriciSozlesmesi):
    """Gerçek model de AYNI sözleşmeden geçmek zorundadır.

    Kararlılık eşiği 1.0 değil 0.8: `temperature=0` kararlılığı yükseltir
    ama garanti etmez. Sözleşme bunu YASAKLAMAZ, GÖRÜNÜR KILAR — iki
    gerçeklemenin gerçek farkı buradadır.
    """

    kararlilik_esigi = 0.8

    @pytest.fixture
    def siniflandirici(self):
        return MaskeleyenSiniflandirici(
            LlmSiniflandirici(OllamaIstemcisi(), sure_butcesi_sn=60.0),
            DesenMaskeleyici(),
        )


@ollama_gerekir
@pytest.mark.xfail(
    reason=(
        "qwen2.5:7b 'MIGROS MMM ALISVERIS' için GIYIM diyor. Model "
        "kusuru, sistem kusuru değil: sözleşme (kapalı sözlük, kaynak, "
        "güven) sağlanıyor, yalnızca verilen cevap yanlış. Bu bilgi "
        "süitte xfail olarak TUTULUYOR; silinirse kaybolur. Model "
        "değişip doğru cevap verirse xpass ile haber verir."
    ),
    strict=False,
)
def test_gercek_model_bilinen_isyerini_tanir():
    siniflandirici = LlmSiniflandirici(OllamaIstemcisi(), sure_butcesi_sn=60.0)
    sonuc = siniflandirici.siniflandir(istek("MIGROS MMM ALISVERIS", 45_670))
    assert sonuc.kaynak is SiniflandiriciKaynagi.LLM
    assert sonuc.kategori.value in {"MARKET", "DIGER"}


@ollama_gerekir
def test_gercek_model_SOZLESMEYI_saglar():
    """Model yanılsa bile sözleşme bozulmaz (İster 1).

    Yukarıdaki xfail'in ayrımı burada: modelin NE dediği ölçümün
    konusudur, sözleşmeye UYUP UYMADIĞI testin konusu. Kapalı sözlük
    dışına çıkan bir cevap gelseydi bu test kırılırdı.
    """
    siniflandirici = LlmSiniflandirici(OllamaIstemcisi(), sure_butcesi_sn=60.0)
    sonuc = siniflandirici.siniflandir(istek("MIGROS MMM ALISVERIS", 45_670))
    assert sonuc.kategori in KategoriKodu.tum_kodlar()
    assert 0.0 <= float(sonuc.guven) <= 1.0
    assert sonuc.kaynak is SiniflandiriciKaynagi.LLM
