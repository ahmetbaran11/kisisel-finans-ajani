"""Web testlerinin ortak araçları.

Ağ AÇILMAZ: WSGI uygulaması bir fonksiyondur, süreç içinde çağrılır.
Bütün ekstreler, adlar ve şifreler sentetiktir.
"""
from __future__ import annotations

import io
import json
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from urllib.parse import urlencode

import pytest

from finans_ajani.altyapi.kimlik.scrypt_ozetleyici import ScryptOzetleyici
from finans_ajani.arayuz.web.uygulama import WebUygulamasi
from finans_ajani.kurulum.web import WebKurulumu

BASLIK = ("VAKIF BANKASI - HESAP HAREKETLERI\nMusteri: ORNEK MUSTERI\n"
          "Tarih;Açıklama;Tutar;Bakiye\n")
MAASSIZ = BASLIK + (
    "03.03.2026;MIGROS ATASEHIR;-1.000,00;9.000,00\n"
    "09.03.2026;ACME TEKNOLOJI AS ODEME;28.750,00;37.750,00\n"
    "20.03.2026;NETFLIX;-250,00;37.500,00\n"
)
MAASLI = MAASSIZ + "25.03.2026;MAAS;24.000,00;61.500,00\n"


class SahteModel:
    """Ollama'nın yerine geçer: testler gerçek modeli ASLA çağırmaz."""

    model_adi = "sahte"

    def __init__(self) -> None:
        self.acik = False
        self.cevap = lambda istem: '{"is": "x", "kategori": "YEMEK", "guven": 0.9}'
        self.istemler: list[str] = []

    def erisilebilir_mi(self) -> bool:
        return self.acik

    def uret(self, istem: str, sure_butcesi_sn: float) -> str:
        self.istemler.append(istem)
        return self.cevap(istem)


class IleriSaat:
    """Elle ilerletilen saat: oturum süresi beklemeden sınanır."""

    def __init__(self) -> None:
        self.an = datetime(2026, 3, 20, 12, 0)

    def simdi(self) -> datetime:
        return self.an

    def bugun(self):
        return self.an.date()

    def ilerlet(self, **sure) -> None:
        self.an += timedelta(**sure)


@dataclass
class Cevap:
    kod: int
    basliklar: dict
    ham: bytes

    @property
    def json(self):
        return json.loads(self.ham)


@dataclass
class Tarayici:
    """Çerez tutan küçük istemci: her örneği ayrı bir tarayıcıdır."""

    uygulama: WebUygulamasi
    cerez: str = ""
    ilerleme: list = field(default_factory=list, repr=False)
    kurtarma_kodu: str = field(default="", repr=False)

    def iste(self, yontem, yol, veri=None, *, sorgu=None, ham=None, **ortam):
        govde = ham if ham is not None else (
            b"" if veri is None and yontem == "GET"
            else json.dumps(veri or {}).encode())
        tur = "application/octet-stream" if ham is not None \
            else "application/json"
        yakalanan = {}

        def baslat(durum, basliklar):
            yakalanan.update(kod=int(durum[:3]), basliklar=dict(basliklar))

        parcalar = self.uygulama({
            "REQUEST_METHOD": yontem, "PATH_INFO": yol,
            "QUERY_STRING": urlencode(sorgu or {}), "HTTP_HOST": "localhost",
            "HTTP_COOKIE": self.cerez, "CONTENT_TYPE": tur,
            "CONTENT_LENGTH": str(len(govde)), "wsgi.input": io.BytesIO(govde),
            **ortam,
        }, baslat)
        cevap = Cevap(ham=b"".join(parcalar), **yakalanan)
        if "Set-Cookie" in cevap.basliklar:
            self.cerez = cevap.basliklar["Set-Cookie"].split(";")[0]
        return cevap

    def kaydol(self, ad="deneme", parola="uzun-parola"):
        c = self.iste("POST", "/api/kayit", {
            "kullanici_adi": ad, "ad_soyad": "Örnek Kişi", "eposta": "",
            "parola": parola})
        assert c.kod == 200, c.json
        self.kurtarma_kodu = c.json["kurtarma_kodu"]
        return self

    def yukle(self, icerik: str | bytes, ad="mart.csv", hesap=""):
        """Yükler, analizin bitmesini bekler, `bitti` olayını döndürür."""
        if isinstance(icerik, str):
            icerik = icerik.encode()
        elif ad == "mart.csv":
            ad = "ozet.pdf"
        kimlik = self.kimlik
        kuyruk = self.uygulama.yayin.abone_ol(kimlik)
        c = self.iste("POST", "/api/belgeler", ham=icerik,
                      sorgu={"ad": ad, "hesap": hesap})
        assert c.kod == 202, c.json
        self.uygulama.isler.bitmesini_bekle()
        self.uygulama.model_isleri.bitmesini_bekle()
        olaylar = [kuyruk.get_nowait() for _ in range(kuyruk.qsize())]
        self.uygulama.yayin.ayril(kimlik, kuyruk)
        self.ilerleme = [o for o in olaylar if o["tur"] == "ilerleme"]
        return next(o for o in olaylar if o["tur"] == "bitti")

    @property
    def kimlik(self) -> str:
        with self.uygulama.kurulum.kimlik() as servis:
            return servis.oturumdaki(self.cerez.split("=", 1)[1]).kimlik

    def pano(self, donem="2026-03"):
        return self.iste("GET", "/api/pano", sorgu={"donem": donem}).json


@pytest.fixture
def ileri_saat() -> IleriSaat:
    return IleriSaat()


@pytest.fixture
def model() -> SahteModel:
    return SahteModel()


@pytest.fixture
def uygulama(tmp_path, ileri_saat, model) -> WebUygulamasi:
    return WebUygulamasi(WebKurulumu(
        veri=tmp_path / "kullanicilar", saat=ileri_saat, istemci=model,
        kisisel=tmp_path / "kisisel.json",
        # Test maliyeti: gerçek parametreler özet başına ~0,2 sn harcar.
        ozetleyici=ScryptOzetleyici(n=2, r=1, p=1),
    ))


@pytest.fixture
def tarayici(uygulama) -> Tarayici:
    return Tarayici(uygulama)


@pytest.fixture
def ali(tarayici) -> Tarayici:
    return tarayici.kaydol()
