"""web.py Ollama'yı başlatır; başkasının başlattığına DOKUNMAZ."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from finans_ajani.altyapi.llm import ollama_sunucusu as modul


@pytest.fixture
def ortam(monkeypatch):
    """Gerçek süreç açılmaz."""
    o = SimpleNamespace(ayakta=False, inmis=True, acilan=[], olen=[],
                        acilinca_ayakta=True)

    class Surec:
        pid = 1

        def __init__(self, komut, **_):
            o.acilan.append(komut)
            o.ayakta = o.acilinca_ayakta

        def poll(self):
            return None

        def terminate(self):
            o.olen.append(1)

        def wait(self, timeout=None):
            return 0

    monkeypatch.setattr(modul.subprocess, "Popen", Surec)
    monkeypatch.setattr(modul.subprocess, "run",
                        lambda *a, **k: o.olen.append(1))
    monkeypatch.setattr(modul.OllamaIstemcisi, "sunucu_ayakta_mi",
                        lambda _: o.ayakta)
    monkeypatch.setattr(modul.OllamaIstemcisi, "erisilebilir_mi",
                        lambda _: o.ayakta and o.inmis)
    return o


def sunucu(program="ollama"):
    return modul.OllamaSunucusu(bekleme_sn=0.3, programi_bul=lambda: program)


def test_kapaliysa_baslatir_cikista_KAPATIR(ortam):
    s = sunucu()
    assert "başlatıldı" in s.baslat()
    assert ortam.acilan == [["ollama", "serve"]]
    s.durdur()
    s.durdur()
    assert ortam.olen == [1]


def test_zaten_aciksa_baslatmaz_ve_KAPATMAZ(ortam):
    ortam.ayakta = True
    s = sunucu()
    assert "zaten açık" in s.baslat()
    s.durdur()
    assert ortam.acilan == ortam.olen == []


def test_kurulu_degilse_web_yine_acilir(ortam):
    assert "kurulu değil" in sunucu(None).baslat()


def test_acilamazsa_sureci_ortada_BIRAKMAZ(ortam):
    ortam.acilinca_ayakta = False
    assert "açılamadı" in sunucu().baslat()
    assert ortam.olen == [1]


def test_model_inmemisse_ne_yapilacagini_soyler(ortam):
    ortam.inmis = False
    assert "ollama pull" in sunucu().baslat()


def test_baslatma_hatasi_programi_DUSURMEZ(ortam, monkeypatch):
    def patla(*_, **__):
        raise OSError("izin yok")
    monkeypatch.setattr(modul.subprocess, "Popen", patla)
    assert "başlatılamadı" in sunucu().baslat()


@pytest.mark.parametrize(("secenek", "beklenen"), [
    ([], ["baslat", "sun", "durdur"]),
    (["--ollama-acma"], ["sun", "durdur"])])
def test_web_py_CtrlC_ile_kapaninca_ollama_da_durur(
        monkeypatch, tmp_path, secenek, beklenen):
    from finans_ajani.arayuz.web import sunucu as web

    olan = []
    gercek = web.WebKurulumu
    monkeypatch.setattr(web, "WebKurulumu", lambda veri: gercek(
        veri=veri, model_sunucusu=SimpleNamespace(
            baslat=lambda: olan.append("baslat") or "",
            durdur=lambda: olan.append("durdur"))))

    def ctrl_c(_):
        olan.append("sun")
        raise KeyboardInterrupt
    monkeypatch.setattr(web._Sunucu, "serve_forever", ctrl_c)
    assert web.main(["--kapi", "0", "--tarayici-acma",
                     "--veri", str(tmp_path), *secenek]) == 0
    assert olan == beklenen
