"""İzlenen klasöre düşen ekstre, o kullanıcının hesabına gelir (İster 3)."""
from __future__ import annotations

import time

import pytest

from finans_ajani.arayuz.web import klasorden, sunucu
from tests.web.conftest import BASLIK

EKSTRE = BASLIK + "03.03.2026;MIGROS;-50,00;0,00\n"


@pytest.fixture
def ali_kaydi(ali):
    with ali.uygulama.kurulum.kimlik() as kimlik:
        return kimlik.ada_gore("DENEME")


def bekle(kosul) -> None:
    son = time.monotonic() + 5
    while not kosul():
        assert time.monotonic() < son
        time.sleep(0.02)


def test_klasore_dusen_ekstre_web_hesabina_gelir(
        ali, ali_kaydi, ileri_saat, tmp_path, monkeypatch):
    monkeypatch.setattr(klasorden, "ARALIK_SN", 0.02)
    klasor = tmp_path / "gelen"
    klasor.mkdir()
    dur = klasorden.izlemeyi_baslat(ali.uygulama, ali_kaydi, klasor)
    try:
        (klasor / "mart.csv").write_text(EKSTRE, encoding="utf-8")

        def geldi():
            ileri_saat.ilerlet(seconds=1)       # dosya durulsun
            return any(b["durum"] == "TAMAMLANDI" for b in
                       ali.iste("GET", "/api/belgeler").json)
        bekle(geldi)
    finally:
        dur.set()
    assert ali.pano()["gider"] == 5000
    assert (klasor / "mart.csv").exists()       # asıl dosyaya dokunulmaz


def test_bilinen_dosya_YENIDEN_yuklenmez(ali, ali_kaydi, tmp_path):
    ali.yukle(EKSTRE)
    yol = tmp_path / "ayni.csv"
    yol.write_text(EKSTRE, encoding="utf-8", newline="\n")
    dinleyici = klasorden.KlasordenYukle(ali.uygulama, ali_kaydi)
    dinleyici.dosya_hazir(klasorden.DosyaOlayi(yol, None, 10, None))
    assert not ali.uygulama.isler.bekleyenler(ali_kaydi.kimlik)
    assert len(ali.iste("GET", "/api/belgeler").json) == 1


@pytest.mark.parametrize("secenekler", [
    ["--izle", "."], ["--kullanici", "ali"]])
def test_izle_ve_kullanici_birlikte_istenir(secenekler):
    with pytest.raises(SystemExit):
        sunucu.main(secenekler)


def test_olmayan_kullanici_sunucuyu_baslatmaz(tmp_path, capsys):
    assert sunucu.main(["--veri", str(tmp_path), "--izle", str(tmp_path),
                        "--kullanici", "yok"]) == 1
    assert "kullanıcı bulunamadı" in capsys.readouterr().out
