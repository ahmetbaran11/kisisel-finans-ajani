"""Sözleşmenin HER gerçekleme için koşturulması — İster 1'in kanıtı.

Aşağıdaki sınıfların gövdesi neredeyse boştur. Bütün maddeler
`SiniflandiriciSozlesmesi`den gelir. Bu dosyanın kısalığı tezin kendisidir:
yeni bir sınıflandırıcı eklemek = üç satır yazıp aynı testten geçmek.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from finans_ajani.altyapi.siniflandirici.hafizali import (
    HafizaliSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.kural_tabanli import (
    KuralTabanliSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.varsayilan import (
    VarsayilanSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.zincir import ZincirSiniflandirici

from tests.sozlesme.sozlesme_temeli import SiniflandiriciSozlesmesi

KURALLAR = Path(__file__).resolve().parents[2] / "veri" / "kurallar.json"


class TestKuralTabanliSozlesme(SiniflandiriciSozlesmesi):
    @pytest.fixture
    def siniflandirici(self):
        return KuralTabanliSiniflandirici(KURALLAR)


class TestSektorSozlesme(SiniflandiriciSozlesmesi):
    @pytest.fixture
    def siniflandirici(self):
        return KuralTabanliSiniflandirici(
            KURALLAR.with_name("sektor-sozcukleri.json"))


class TestHafizaSozlesme(SiniflandiriciSozlesmesi):
    @pytest.fixture
    def siniflandirici(self):
        return HafizaliSiniflandirici("bos", lambda: [])


class TestVarsayilanSozlesme(SiniflandiriciSozlesmesi):
    @pytest.fixture
    def siniflandirici(self):
        return VarsayilanSiniflandirici()


class TestZincirSozlesme(SiniflandiriciSozlesmesi):
    """Zincirin kendisi de bir Siniflandirici'dir; aynı sözleşmeden geçer."""

    @pytest.fixture
    def siniflandirici(self):
        return ZincirSiniflandirici(
            [KuralTabanliSiniflandirici(KURALLAR), VarsayilanSiniflandirici()]
        )


# --- KAOTİK ALT BİLEŞEN: S8'in asıl sınaması ---------------------------

BOZUK_KURALLAR: dict[str, str] = {
    "gecersiz-json": "{ bu gecerli json degil ",
    "kok-nesne-yok": "[]",
    "kurallar-bos": json.dumps({"surum": 1, "kurallar": []}),
    "uydurma-kategori": json.dumps({
        "surum": 1,
        "kurallar": [{"kategori": "KRIPTO_PARA", "belirtim":
                      {"tur": "aciklama_icerir", "deger": "x"}}],
    }),
    "bilinmeyen-dugum": json.dumps({
        "surum": 1,
        "kurallar": [{"kategori": "MARKET", "belirtim":
                      {"tur": "yildiz_fali", "deger": "koc"}}],
    }),
    "guven-aralik-disi": json.dumps({
        "surum": 1,
        "kurallar": [{"kategori": "MARKET", "guven": 7.5, "belirtim":
                      {"tur": "aciklama_icerir", "deger": "migros"}}],
    }),
    "bos-belirtim-ogeleri": json.dumps({
        "surum": 1,
        "kurallar": [{"kategori": "MARKET", "belirtim":
                      {"tur": "veya", "ogeler": []}}],
    }),
    "gecersiz-duzenli-ifade": json.dumps({
        "surum": 1,
        "kurallar": [{"kategori": "MARKET", "belirtim":
                      {"tur": "aciklama_eslesir", "deger": "[a-"}}],
    }),
}


@pytest.fixture(params=sorted(BOZUK_KURALLAR), ids=sorted(BOZUK_KURALLAR))
def bozuk_kural_dosyasi(request, tmp_path) -> Path:
    yol = tmp_path / f"{request.param}.json"
    yol.write_text(BOZUK_KURALLAR[request.param], encoding="utf-8")
    return yol


class TestKaotikKuralDosyasiSozlesme(SiniflandiriciSozlesmesi):
    """Kural dosyası bozukken bile sözleşme GEÇERLİDİR.

    Beklenen davranış: ya geçerli bir sonuç, ya `SiniflandirmaHatasi`.
    Çökme, `None`, `KeyError`, `JSONDecodeError` — hepsi ihlaldir. Bu sınıf
    olmadan S5 maddesi kağıt üstünde kalırdı.
    """

    @pytest.fixture
    def siniflandirici(self, bozuk_kural_dosyasi):
        return KuralTabanliSiniflandirici(bozuk_kural_dosyasi)


class TestKaotikZincirSozlesme(SiniflandiriciSozlesmesi):
    """Bozuk halkalı zincir: Chain of Responsibility'nin dayanıklılık kanıtı.

    İlk halkanın kural dosyası bozuk. Zincir hatayı YUTAR, gerekçeye yazar
    ve varsayılana devreder — yani kullanıcı bir cevap alır, sistem ayakta
    kalır. Bozuk halka tek başına (yukarıdaki sınıfta) hata fırlatıyordu;
    zincire takılınca davranış değişir. Sözleşme ikisini de kabul eder,
    çünkü ikisi de sözleşmenin sınırları içindedir.
    """

    @pytest.fixture
    def siniflandirici(self, tmp_path):
        bozuk = tmp_path / "bozuk.json"
        bozuk.write_text("{ bozuk ", encoding="utf-8")
        return ZincirSiniflandirici(
            [KuralTabanliSiniflandirici(bozuk), VarsayilanSiniflandirici()]
        )

    def test_bozuk_halka_gerekcede_gorunur(self, siniflandirici):
        """Hata yutuluyor ama KAYBOLMUYOR."""
        from tests.sozlesme.fiksturler import istek

        sonuc = siniflandirici.siniflandir(istek("MIGROS MMM"))
        assert "atlanan halkalar" in sonuc.gerekce
        assert "kural-tabanli" in sonuc.gerekce


# --- LLM TARAFI: aynı sözleşme, farklı gerçekleme (İster 1) -------------

class TestLlmSozlesme(SiniflandiriciSozlesmesi):
    """LLM gerçeklemesi, kural tabanlıyla AYNI maddelerden geçer.

    Ağ gerektirmez: sahte istemci deterministiktir. Gerçek modelin sözleşmeyi
    geçip geçmediği `tests/ollama/` altında, sunucu ayaktaysa sınanır.
    """

    @pytest.fixture
    def siniflandirici(self):
        from finans_ajani.altyapi.llm.sahte_istemci import SahteLlmIstemcisi
        from finans_ajani.altyapi.siniflandirici.llm import LlmSiniflandirici

        return LlmSiniflandirici(SahteLlmIstemcisi(), sure_butcesi_sn=5.0)


class TestMaskeleyenLlmSozlesme(SiniflandiriciSozlesmesi):
    """Dekoratör sözleşmeyi DARALTMAZ (LSP).

    Sarılmış nesne de aynı maddelerden geçer; gizlilik eklemek davranışı
    bozmaz. Dekoratörün var olma şartı budur.
    """

    @pytest.fixture
    def siniflandirici(self):
        from finans_ajani.altyapi.gizlilik.desen_maskeleyici import (
            DesenMaskeleyici,
        )
        from finans_ajani.altyapi.llm.sahte_istemci import SahteLlmIstemcisi
        from finans_ajani.altyapi.siniflandirici.llm import LlmSiniflandirici
        from finans_ajani.altyapi.siniflandirici.maskeleyen import (
            MaskeleyenSiniflandirici,
        )

        return MaskeleyenSiniflandirici(
            LlmSiniflandirici(SahteLlmIstemcisi(), sure_butcesi_sn=5.0),
            DesenMaskeleyici(),
        )


class TestKaotikLlmSozlesme(SiniflandiriciSozlesmesi):
    """S8'in asıl sınaması LLM tarafında.

    Alt bileşen sekiz farklı şekilde bozulur: zaman aşımı, sunucu hatası,
    yarım JSON, boş yanıt, SÖZLÜK DIŞI KATEGORİ (halüsinasyon), düz metin,
    markdown'a sarılmış JSON ve ölçek dışı güven. Sözleşme hepsinde ya
    geçerli sonuç ya `SiniflandirmaHatasi` ister.
    """

    @pytest.fixture
    def siniflandirici(self):
        from finans_ajani.altyapi.llm.sahte_istemci import KaotikLlmIstemcisi
        from finans_ajani.altyapi.siniflandirici.llm import LlmSiniflandirici

        return LlmSiniflandirici(KaotikLlmIstemcisi(), sure_butcesi_sn=5.0)


class TestHibritZincirSozlesme(SiniflandiriciSozlesmesi):
    """Üretimde kullanılan tam dizilim: kural -> maskeleyen(llm) -> varsayilan."""

    @pytest.fixture
    def siniflandirici(self):
        from finans_ajani.kurulum.konteyner import (
            Dizilim,
            IstemciTuru,
            siniflandirici_kur,
        )

        return siniflandirici_kur(
            Dizilim.HIBRIT, KURALLAR, istemci_turu=IstemciTuru.SAHTE
        )


class TestKaotikHibritZincirSozlesme(SiniflandiriciSozlesmesi):
    """Bozuk model + sağlam kural: zincir ayakta kalmalı."""

    @pytest.fixture
    def siniflandirici(self):
        from finans_ajani.kurulum.konteyner import (
            Dizilim,
            IstemciTuru,
            siniflandirici_kur,
        )

        return siniflandirici_kur(
            Dizilim.HIBRIT, KURALLAR, istemci_turu=IstemciTuru.KAOTIK
        )

    def test_kaotik_model_zinciri_dusurmez(self, siniflandirici):
        from tests.sozlesme.fiksturler import ZOR_ISTEKLER

        for _etiket, istek in ZOR_ISTEKLER:
            sonuc = siniflandirici.siniflandir(istek)
            assert sonuc.kategori in istek.sozluk
