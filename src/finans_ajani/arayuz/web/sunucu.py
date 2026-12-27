"""Web sunucusunu başlatır: `python -m finans_ajani.arayuz.web.sunucu`.

Öntanımlı olarak YALNIZCA bu bilgisayardan erişilir (127.0.0.1). Ağa
açmak bilinçli bir seçimdir; trafik şifresiz HTTP'dir.
"""
from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

from finans_ajani.arayuz.web.klasorden import izlemeyi_baslat
from finans_ajani.arayuz.web.uygulama import WebUygulamasi
from finans_ajani.kurulum.web import VARSAYILAN_VERI, WebKurulumu


class _Sunucu(ThreadingMixIn, WSGIServer):
    daemon_threads = True
    # Windows'ta SO_REUSEADDR iki sunucunun aynı kapıyı SESSİZCE
    # paylaşmasına izin verir; ikinci başlatma hata vermeli.
    allow_reuse_address = sys.platform != "win32"

    def handle_error(self, request, client_address) -> None:
        # Kapanan sekme bir arıza değildir; gerisi görünmeli.
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


class _Isleyici(WSGIRequestHandler):
    def address_string(self) -> str:
        return self.client_address[0]     # ters DNS sorgusu yapma

    def log_request(self, code="-", size="-") -> None:
        pass


def sunucu_kur(uygulama: WebUygulamasi, adres: str, kapi: int) -> WSGIServer:
    return make_server(adres, kapi, uygulama, _Sunucu, _Isleyici)


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(prog="finans-web")
    a.add_argument("--adres", default="127.0.0.1")
    a.add_argument("--kapi", type=int, default=8000)
    a.add_argument("--veri", type=Path, default=VARSAYILAN_VERI)
    a.add_argument("--tarayici-acma", action="store_true")
    a.add_argument("--ollama-acma", action="store_true",
                   help="Ollama'yı kendiliğinden başlatma")
    a.add_argument("--izle", type=Path, metavar="KLASOR",
                   help="bu klasöre düşen ekstreleri kendiliğinden yükle")
    a.add_argument("--kullanici", help="--izle ile: kimin hesabına")
    secim = a.parse_args(argv)
    if bool(secim.izle) != bool(secim.kullanici):
        a.error("--izle ve --kullanici birlikte verilir")

    kurulum = WebKurulumu(veri=secim.veri)
    for dosya in (kurulum.odemeler, kurulum.markalar, kurulum.sektorler):
        if not dosya.exists():
            print(f"[!] {dosya} bulunamadı; proje kökünden çalıştırın.")
            return 1
    izlenen = None
    if secim.izle:
        with kurulum.kimlik() as kimlik:
            izlenen = kimlik.ada_gore(secim.kullanici)
        if izlenen is None or not secim.izle.is_dir():
            print(f"[!] {'klasör' if izlenen else 'kullanıcı'} bulunamadı.")
            return 1
    uygulama = WebUygulamasi(kurulum)
    try:
        sunucu = sunucu_kur(uygulama, secim.adres, secim.kapi)
    except OSError as hata:
        print(f"[!] {secim.kapi} numaralı kapı açılamadı ({hata}). "
              "--kapi ile başka bir numara verin.")
        return 1
    try:
        if not secim.ollama_acma:
            print("Yapay zekâ hazırlanıyor...", flush=True)
            print(kurulum.model_sunucusu.baslat(), flush=True)
        if izlenen:
            izlemeyi_baslat(uygulama, izlenen, secim.izle)
            print(f"İzlenen klasör: {secim.izle}", flush=True)
        _sun(sunucu, secim)
    except KeyboardInterrupt:
        print("\nKapatıldı.")
    finally:
        sunucu.server_close()
        kurulum.model_sunucusu.durdur()
    return 0


def _sun(sunucu: WSGIServer, secim: argparse.Namespace) -> None:
    url = f"http://{secim.adres}:{secim.kapi}/"
    print(f"Kişisel Finans Ajanı: {url}   (durdurmak için Ctrl+C)", flush=True)
    if not secim.tarayici_acma:
        webbrowser.open(url)
    sunucu.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
