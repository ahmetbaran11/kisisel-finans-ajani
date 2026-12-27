"""Web API — WSGI uygulaması, standart kütüphaneyle.

Bu katman İŞ KURALI İÇERMEZ: isteği doğrular, kullanım durumunu çağırır,
sonucu JSON'a çevirir (ADR-0020).

GÜVENLİK
  * Oturum çerezi HttpOnly + SameSite=Strict.
  * Durum değiştiren isteklerde Origin denetlenir ve gövde türü zorlanır
    (başka bir site bizim adımıza form gönderemesin).
  * Kullanıcı hiçbir istekte KİMİN verisini istediğini söylemez; veri
    alanı daima oturumdan türetilir.
"""
from __future__ import annotations

import json
import queue
import re
import secrets
import shutil
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import date
from http.cookies import CookieError, SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from finans_ajani.alan.butce.donem import Donem
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.deger_nesneleri.para import Para
from finans_ajani.alan.varliklar.kullanici import (
    Kullanici,
    KullaniciBilgisiGecersiz,
)
from finans_ajani.alan.varliklar.plan import Hedef
from finans_ajani.arayuz.web.bicim import (
    ekstre_json,
    ilerleme_json,
    islem_json,
    maas_json,
    pano_json,
    rapor_satirlari,
)
from finans_ajani.arayuz.web.olaylar import Ilerlemeler, Is, IsKuyrugu, Yayin
from finans_ajani.kurulum.web import (
    AYAR_IBANLAR,
    KullaniciAlani,
    WebKurulumu,
)
from finans_ajani.uygulama.komutlar.gecmis import GecmisDurumu
from finans_ajani.uygulama.komutlar.kategori_duzelt import KategoriDuzeltKomutu
from finans_ajani.uygulama.komutlar.komut import KomutHatasi
from finans_ajani.uygulama.kullanim_durumlari.butce_raporu_uret import (
    donemi_coz,
)
from finans_ajani.uygulama.kullanim_durumlari.ekstreyi_ice_aktar import (
    IceAktarmaDurumu,
    dosya_ozeti,
)
from finans_ajani.uygulama.kullanim_durumlari.kalanlari_sor import SormaOzeti
from finans_ajani.uygulama.kullanim_durumlari.kimlik import (
    AcilanOturum,
    CokFazlaDeneme,
    GirisReddedildi,
)
from finans_ajani.uygulama.kullanim_durumlari.pano import (
    limit_anahtari_dogrula,
)
from finans_ajani.uygulama.portlar.kimlik import KullaniciAdiAlinmis

STATIK = Path(__file__).with_name("statik")
CEREZ = "oturum"
EN_BUYUK_BELGE = 10 * 1024 * 1024
EN_BUYUK_JSON = 64 * 1024
EN_BUYUK_TUTAR = 10 ** 12          # kuruş; 10 milyar TL
UZANTILAR = {".csv", ".pdf"}
_TURLER = {".html": "text/html", ".css": "text/css",
           ".js": "text/javascript", ".svg": "image/svg+xml"}
_GUVENLIK = [
    ("Content-Security-Policy",
     "default-src 'self'; style-src 'self' 'unsafe-inline'; "
     "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),
    ("X-Content-Type-Options", "nosniff"),
    ("Referrer-Policy", "no-referrer"),
    ("Cache-Control", "no-store"),
]
_DURUMLAR = {
    200: "OK", 201: "Created", 202: "Accepted", 400: "Bad Request",
    401: "Unauthorized", 403: "Forbidden", 404: "Not Found",
    405: "Method Not Allowed", 409: "Conflict", 413: "Content Too Large",
    415: "Unsupported Media Type", 429: "Too Many Requests",
    500: "Internal Server Error", 503: "Service Unavailable",
}


class HttpHatasi(Exception):
    def __init__(self, kod: int, mesaj: str) -> None:
        super().__init__(mesaj)
        self.kod = kod


@dataclass
class Yanit:
    govde: bytes | Iterable[bytes] = b""
    kod: int = 200
    tur: str = "application/json; charset=utf-8"
    basliklar: list[tuple[str, str]] = field(default_factory=list)


def _json(veri, kod: int = 200, basliklar=()) -> Yanit:
    return Yanit(json.dumps(veri, ensure_ascii=False).encode("utf-8"), kod,
                 basliklar=list(basliklar))


@dataclass
class Istek:
    ortam: dict
    kullanici: Kullanici | None = None

    @property
    def yontem(self) -> str:
        return self.ortam["REQUEST_METHOD"]

    @property
    def yol(self) -> str:
        return self.ortam.get("PATH_INFO", "/") or "/"

    def sorgu(self, ad: str) -> str | None:
        return parse_qs(self.ortam.get("QUERY_STRING", "")).get(ad, [None])[0]

    @property
    def jeton(self) -> str | None:
        try:
            cerez = SimpleCookie(self.ortam.get("HTTP_COOKIE", ""))
        except CookieError:
            return None
        return cerez[CEREZ].value if CEREZ in cerez else None

    def govde(self, sinir: int) -> bytes:
        try:
            boy = int(self.ortam.get("CONTENT_LENGTH") or 0)
        except ValueError:
            raise HttpHatasi(400, "Geçersiz istek.") from None
        if boy < 0:
            raise HttpHatasi(400, "Geçersiz istek.")
        if boy > sinir:
            raise HttpHatasi(413, f"Dosya en çok {sinir // 1024 // 1024} MB "
                                  "olabilir.")
        ham = self.ortam["wsgi.input"].read(boy)
        if len(ham) != boy:
            raise HttpHatasi(400, "Yükleme yarım kaldı.")
        return ham

    def json(self) -> dict:
        tur = self.ortam.get("CONTENT_TYPE", "").split(";")[0].strip()
        if tur != "application/json":
            raise HttpHatasi(415, "JSON bekleniyordu.")
        try:
            veri = json.loads(self.govde(EN_BUYUK_JSON) or b"{}")
        except ValueError:
            raise HttpHatasi(400, "JSON okunamadı.") from None
        if not isinstance(veri, dict):
            raise HttpHatasi(400, "JSON nesnesi bekleniyordu.")
        return veri


def _metin(veri: dict, ad: str) -> str:
    deger = veri.get(ad, "")
    if not isinstance(deger, str):
        raise HttpHatasi(400, f"'{ad}' metin olmalı.")
    return deger


def _para(deger) -> Para:
    if type(deger) is not int or not 0 <= deger <= EN_BUYUK_TUTAR:
        raise HttpHatasi(400, "Geçerli bir tutar girin.")
    return Para(deger)


def _guvenli_ad(ham: str) -> str:
    """Yüklenen dosya adını klasör dışına çıkamaz hâle getirir."""
    ad = re.sub(r"[^\w .()\-]", "_", ham.replace("\\", "/").split("/")[-1])
    kok, nokta, uzanti = ad.strip(" .").rpartition(".")
    if not nokta or not kok or "." + uzanti.lower() not in UZANTILAR:
        raise HttpHatasi(
            415, "Yalnızca CSV ve PDF ekstreleri okunabiliyor."
        )
    return f"{kok[:80].rstrip(' .')}.{uzanti.lower()}"


def _ay(aktarma) -> str | None:
    bitis = aktarma.donem_bitis if aktarma else None
    return bitis.isoformat()[:7] if bitis else None


def _web_mesaji(aktarma, mesaj: str) -> str:
    """`zorla` seçeneğini anlatan mesajı ekrandaki karşılığına çevirir."""
    if aktarma and aktarma.durum is IceAktarmaDurumu.ELLE_MUDAHALE:
        return ("Bu belge daha önce yüklendi ve kontrol bekliyor. Belgelerim "
                "sayfasında \"Yeniden dene\"ye basın.")
    return mesaj


_ROTALAR: list[tuple[str, re.Pattern, Callable, bool]] = []


def rota(yontem: str, desen: str, acik: bool = False):
    """`acik=True` olmayan her uç oturum ister — unutulursa KAPALI kalır."""
    def sar(islev):
        _ROTALAR.append((yontem, re.compile(desen), islev, acik))
        return islev
    return sar


class WebUygulamasi:
    def __init__(self, kurulum: WebKurulumu) -> None:
        self.kurulum = kurulum
        self.yayin = Yayin()
        self.isler = IsKuyrugu(self.yayin)
        self.model_isleri = IsKuyrugu(self.yayin)
        self.ilerlemeler = Ilerlemeler(self.yayin)

    # --- WSGI ----------------------------------------------------------
    def __call__(self, ortam: dict, baslat: Callable) -> Iterable[bytes]:
        yanit = self._yanitla(Istek(ortam))
        basliklar = [("Content-Type", yanit.tur), *_GUVENLIK, *yanit.basliklar]
        if isinstance(yanit.govde, bytes):
            basliklar.append(("Content-Length", str(len(yanit.govde))))
            govde = [yanit.govde]
        else:
            govde = yanit.govde
        baslat(f"{yanit.kod} {_DURUMLAR[yanit.kod]}", basliklar)
        return govde

    def _yanitla(self, istek: Istek) -> Yanit:
        try:
            return self._yonlendir(istek)
        except HttpHatasi as hata:
            kod, mesaj = hata.kod, str(hata)
        except GirisReddedildi as hata:
            kod, mesaj = 401, str(hata)
        except CokFazlaDeneme as hata:
            kod, mesaj = 429, str(hata)
        except KullaniciAdiAlinmis as hata:
            kod, mesaj = 409, str(hata)
        except (KullaniciBilgisiGecersiz, KomutHatasi, ValueError) as hata:
            kod, mesaj = 400, str(hata)
        except Exception as hata:
            print(f"[!] {istek.yontem} {istek.yol}: "
                  f"{type(hata).__name__}: {hata}")
            kod, mesaj = 500, "Beklenmeyen bir hata oluştu."
        return _json({"hata": mesaj}, kod)

    def _yonlendir(self, istek: Istek) -> Yanit:
        if not istek.yol.startswith("/api/"):
            return self._statik(istek)
        if istek.yontem != "GET":
            self._kaynagi_denetle(istek)
        yol_var = False
        for yontem, desen, islev, acik in _ROTALAR:
            eslesme = desen.fullmatch(istek.yol)
            if eslesme is None:
                continue
            yol_var = True
            if yontem != istek.yontem:
                continue
            if not acik:
                with self.kurulum.kimlik() as kimlik:
                    istek.kullanici = kimlik.oturumdaki(istek.jeton)
                if istek.kullanici is None:
                    raise HttpHatasi(401, "Oturum açmanız gerekiyor.")
            return islev(self, istek, *eslesme.groups())
        raise HttpHatasi(405 if yol_var else 404, "Böyle bir adres yok.")

    @staticmethod
    def _kaynagi_denetle(istek: Istek) -> None:
        kaynak = istek.ortam.get("HTTP_ORIGIN")
        if kaynak and urlsplit(kaynak).netloc != istek.ortam.get("HTTP_HOST"):
            raise HttpHatasi(403, "İstek başka bir siteden geldi.")

    @staticmethod
    def _statik(istek: Istek) -> Yanit:
        if istek.yontem != "GET":
            raise HttpHatasi(405, "Bu adres yalnızca okunur.")
        # Klasör gezilmez: yalnızca bu düz klasördeki adlar sunulur.
        ad = istek.yol.lstrip("/") or "index.html"
        dosyalar = {y.name: y for y in STATIK.iterdir() if y.is_file()}
        if ad not in dosyalar:
            raise HttpHatasi(404, "Sayfa bulunamadı.")
        dosya = dosyalar[ad]
        return Yanit(dosya.read_bytes(),
                     tur=f"{_TURLER[dosya.suffix]}; charset=utf-8")

    # --- kimlik --------------------------------------------------------
    def _oturum_yaniti(
        self, oturum: AcilanOturum, hatirla: bool, **ek
    ) -> Yanit:
        cerez = (f"{CEREZ}={oturum.jeton}; Path=/; HttpOnly; SameSite=Strict")
        if hatirla:
            cerez += "; Max-Age=2592000"
        return _json({"kullanici": self._kullanici_json(oturum.kullanici),
                      **ek}, basliklar=[("Set-Cookie", cerez)])

    @staticmethod
    def _kullanici_json(k: Kullanici) -> dict:
        return {"kullanici_adi": k.kullanici_adi, "ad_soyad": k.ad_soyad,
                "eposta": k.eposta}

    @rota("POST", "/api/kayit", acik=True)
    def kayit(self, istek: Istek) -> Yanit:
        v = istek.json()
        with self.kurulum.kimlik() as kimlik:
            kullanici, kod = kimlik.kayit_ol(
                _metin(v, "kullanici_adi"), _metin(v, "ad_soyad"),
                _metin(v, "eposta"), _metin(v, "parola"),
            )
            oturum = kimlik.oturum_ac(kullanici)
        return self._oturum_yaniti(oturum, False, kurtarma_kodu=kod)

    @rota("POST", "/api/giris", acik=True)
    def giris(self, istek: Istek) -> Yanit:
        v = istek.json()
        hatirla = v.get("hatirla") is True
        with self.kurulum.kimlik() as kimlik:
            oturum = kimlik.giris_yap(
                _metin(v, "kullanici_adi"), _metin(v, "parola"), hatirla
            )
        return self._oturum_yaniti(oturum, hatirla)

    @rota("POST", "/api/sifre-yenile", acik=True)
    def sifre_yenile(self, istek: Istek) -> Yanit:
        v = istek.json()
        with self.kurulum.kimlik() as kimlik:
            kod = kimlik.sifre_yenile(
                _metin(v, "kullanici_adi"), _metin(v, "kurtarma_kodu"),
                _metin(v, "parola"),
            )
        return _json({"kurtarma_kodu": kod})

    @rota("POST", "/api/cikis", acik=True)
    def cikis(self, istek: Istek) -> Yanit:
        with self.kurulum.kimlik() as kimlik:
            kimlik.cikis_yap(istek.jeton)
        sil = f"{CEREZ}=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0"
        return _json({}, basliklar=[("Set-Cookie", sil)])

    @rota("GET", "/api/ben", acik=True)
    def ben(self, istek: Istek) -> Yanit:
        """Oturum yoksa 401 değil `null`: ilk açılış bir hata değildir."""
        with self.kurulum.kimlik() as kimlik:
            kullanici = kimlik.oturumdaki(istek.jeton)
        return _json({"kullanici": self._kullanici_json(kullanici)
                      if kullanici else None})

    # --- pano ve rapor -------------------------------------------------
    def _donem(self, alan: KullaniciAlani, metin: str | None) -> Donem:
        """Dönem istenmemişse VERİSİ OLAN son ay; bugünün boş ayı değil."""
        if not metin:
            aylar = alan.sorgu.aylar()
            metin = aylar[0] if aylar else "bu-ay"
        donem = donemi_coz(metin, alan.k.bugun())
        if donem.gun_sayisi < 28:
            raise HttpHatasi(400, "Dönem bir ay olmalı.")
        return donem

    @rota("GET", "/api/pano")
    def pano(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            donem = self._donem(alan, istek.sorgu("donem"))
            pano = alan.pano.calistir(donem, alan.k.bugun())
            aylar = alan.sorgu.aylar()
            return _json({
                **pano_json(pano),
                "aylar": aylar if donem.etiket in aylar
                else sorted({donem.etiket, *aylar}, reverse=True),
            })

    @rota("GET", "/api/egilim")
    def egilim(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            donem = self._donem(alan, istek.sorgu("donem"))
            return _json([
                {"ay": ay, "islem_sayisi": adet, "toplamlar": toplamlar}
                for ay, adet, toplamlar in alan.pano.egilim(donem)
            ])

    @rota("GET", "/api/rapor.pdf")
    def rapor_pdf(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            donem = self._donem(alan, istek.sorgu("donem"))
            pano = alan.pano.calistir(donem, alan.k.bugun())
            pdf = alan.k.rapor_yazari.yaz(
                rapor_satirlari(pano, istek.kullanici.ad_soyad),
                f"Dönem raporu {donem.etiket}",
            )
        return Yanit(pdf, tur="application/pdf", basliklar=[(
            "Content-Disposition",
            f'attachment; filename="rapor-{donem.etiket}.pdf"',
        )])

    # --- işlemler ------------------------------------------------------
    @rota("GET", "/api/islemler")
    def islemler(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            donem = self._donem(alan, istek.sorgu("donem"))
            return _json({
                "islemler": [
                    {**islem_json(i), "harcama": alan.pano.harcama_mi(i)}
                    for i in reversed(
                        alan.k.islem_deposu.donem_islemleri(
                            donem.baslangic, donem.bitis))
                ],
                "geri_alinabilir": alan.k.gecmis.durum in (
                    GecmisDurumu.GERI_ALINABILIR, GecmisDurumu.HER_IKISI),
            })

    @rota("PUT", r"/api/islemler/([0-9a-f]{64})/kategori")
    def kategori_duzelt(self, istek: Istek, anahtar: str) -> Yanit:
        ham = _metin(istek.json(), "kategori")
        if ham not in {k.value for k in KategoriKodu}:
            raise HttpHatasi(400, "Bilinmeyen kategori.")
        with self.kurulum.alan(istek.kullanici) as alan:
            alan.k.gecmis.yap(KategoriDuzeltKomutu(
                alan.k.islem_deposu, anahtar, KategoriKodu(ham)))
            alan.duzeltmeyi_yay(anahtar)
        return self._degisti(istek)

    @rota("POST", "/api/geri-al")
    def geri_al(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            hedef = alan.k.gecmis.geri_alinacak_hedef
            alan.k.gecmis.geri_al()
            alan.duzeltmeyi_yay(hedef)
        return self._degisti(istek)

    def _degisti(self, istek: Istek) -> Yanit:
        """Aynı kullanıcının açık diğer sekmeleri de tazelensin."""
        self.yayin.yayinla(istek.kullanici.kimlik, {"tur": "degisti"})
        return _json({})

    # --- sınıflandırma -------------------------------------------------
    @rota("POST", "/api/siniflandir")
    def kalanlari_surdur(self, istek: Istek) -> Yanit:
        """Yarım kalmış sınıflandırmayı sürdürür.

        Tarayıcı bunu her oturum açılışında çağırır: model kapalıyken ya da
        sunucu kapanınca açıkta kalan işlemler kullanıcı bir şey yapmadan
        tamamlanır.
        """
        kullanici = istek.kullanici
        if self.model_isleri.bekleyenler(kullanici.kimlik):
            return _json({"durum": "SURUYOR"})
        with self.kurulum.alan(kullanici) as alan:
            yenilendi = alan.eski_kararlari_yenile()
            ozet = alan.k.siniflandir.calistir()
        if yenilendi or ozet.siniflandirilan:
            self._degisti(istek)
        kalan = ozet.aday - ozet.siniflandirilan
        if not kalan:
            return _json({"durum": "BITTI"})
        if not self.kurulum.yapay_zeka_hazir_mi():
            return _json({"durum": "MODEL_YOK", "kalan": kalan})
        self._modele_sor(kullanici, secrets.token_hex(8),
                         "Bekleyen işlemler", None)
        return _json({"durum": "BASLADI", "kalan": kalan})

    @rota("GET", "/api/ilerleme")
    def ilerleme(self, istek: Istek) -> Yanit:
        return _json(self.ilerlemeler.surenler(istek.kullanici.kimlik))

    def _modele_sor(
        self, kullanici: Kullanici, no: str, ad: str, ozet: str | None
    ) -> None:
        """Modele sorma işini AYRI kuyruğa koyar.

        Belge kuyruğunda olsaydı dakikalar süren sorgu, sıradaki ekstrenin
        okunmasını bekletirdi.
        """
        def bildir(asama: str, **alanlar) -> None:
            self.ilerlemeler.bildir(kullanici.kimlik, no, asama, ad=ad,
                                    **alanlar)

        def calistir() -> dict:
            try:
                with self.kurulum.alan(kullanici) as alan:
                    self._sor(alan, ozet, bildir)
            except Exception:
                bildir("HATA", mesaj="Beklenmeyen bir hata oluştu.")
                raise
            return {}

        self.model_isleri.ekle(Is(
            kullanici.kimlik, ad, self.kurulum.saat.simdi(), calistir,
            duyur=False))

    def _sor(self, alan: KullaniciAlani, ozet: str | None, bildir) -> None:
        depo = alan.k.islem_deposu
        toplam = len(depo.siniflandirilmamislar())

        def sayilar(durum: SormaOzeti | None = None) -> dict:
            if ozet is not None:
                return ilerleme_json(depo.ekstre_islemleri(ozet))
            kalan = len(depo.siniflandirilmamislar())
            model = durum.siniflandirilan if durum else 0
            return {"toplam": toplam, "kalan": kalan, "model": model,
                    "kural": max(0, toplam - kalan - model), "hafiza": 0}

        alan.k.siniflandir.calistir()
        ilk = sayilar()
        if not ilk["kalan"]:
            return bildir("BITTI", **ilk)
        if not self.kurulum.yapay_zeka_hazir_mi():
            return bildir("MODEL_YOK", **ilk)
        basla = time.monotonic()

        def duyur(durum: SormaOzeti) -> None:
            sure = time.monotonic() - basla
            bildir("YAPAY_ZEKA", **sayilar(durum), tahmini_sn=round(
                sure / durum.sorulan * (durum.isyeri - durum.sorulan)
            ) if durum.sorulan else None)

        son = alan.kalanlari_sor.calistir(ozet, duyur)
        bildir("MODEL_YOK" if son.modele_ulasilamadi else "BITTI",
               **sayilar(son))

    # --- iki kez sayılanlar --------------------------------------------
    @rota("GET", "/api/tekrarlar")
    def tekrarlar(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            fazla = [f for f, _ in alan.tekrarlar()]
        return _json({"adet": len(fazla), "gider": sum(
            f.tutar.kurus for f in fazla if f.yon.giderdir)})

    @rota("POST", "/api/tekrarlar/kaldir")
    def tekrarlari_kaldir(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            silinen = alan.tekrarlari_kaldir()
        self._degisti(istek)
        return _json({"silinen": silinen})

    # --- belgeler ------------------------------------------------------
    @rota("GET", "/api/belgeler")
    def belgeler(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            kayitli = [ekstre_json(e) for e in alan.sorgu.ekstreler()]
        bekleyen = [
            {"id": f"is-{i.no}", "ad": i.ad,
             "tur": i.ad.rpartition(".")[2].upper(),
             "zaman": i.zaman.isoformat(), "durum": "ANALIZ", "not": "",
             "hesap": ""}
            for i in self.isler.bekleyenler(istek.kullanici.kimlik)
        ]
        # İşlenen dosya bir an hem kuyrukta hem tabloda görünebilir.
        adlar = {b["ad"] for b in bekleyen}
        return _json(bekleyen + [
            k for k in kayitli
            if not (k["durum"] == "ANALIZ" and k["ad"] in adlar)
        ])

    @rota("POST", "/api/belgeler")
    def belge_yukle(self, istek: Istek) -> Yanit:
        if not istek.ortam.get("CONTENT_TYPE", "").startswith(
            "application/octet-stream"
        ):
            raise HttpHatasi(415, "Dosya bekleniyordu.")
        hesap = " ".join((istek.sorgu("hesap") or "").split())[:40]
        return self.belge_ekle(istek.kullanici, istek.sorgu("ad") or "",
                               istek.govde(EN_BUYUK_BELGE), hesap)

    def belge_ekle(
        self, kullanici: Kullanici, ad: str, icerik: bytes, hesap: str = "",
    ) -> Yanit:
        """Belgeyi saklar ve sıraya koyar (yükleme ve klasör izleyici)."""
        ad = _guvenli_ad(ad)
        if not icerik:
            raise HttpHatasi(400, "Dosya boş.")
        klasor = (self.kurulum.klasor(kullanici) / "belgeler"
                  / secrets.token_hex(8))
        klasor.mkdir(parents=True)
        yol = klasor / ad
        yol.write_bytes(icerik)
        return self._belge_isini_ekle(kullanici, yol, ad, hesap, False)

    @rota("POST", r"/api/belgeler/([0-9a-f]{64})/yeniden")
    def belge_yeniden(self, istek: Istek, ozet: str) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            ekstre = alan.k.ekstre_deposu.bul(ozet)
        if ekstre is None or not Path(ekstre.dosya_yolu).is_file():
            raise HttpHatasi(404, "Belge bulunamadı; yeniden yükleyin.")
        hesap = "" if ekstre.hesap_id == "bilinmiyor" else ekstre.hesap_id
        return self._belge_isini_ekle(
            istek.kullanici, Path(ekstre.dosya_yolu), ekstre.ilk_gorulen_ad,
            hesap, True,
        )

    def _belge_isini_ekle(
        self, kullanici: Kullanici, yol: Path, ad: str, hesap: str,
        zorla: bool,
    ) -> Yanit:
        no = secrets.token_hex(8)

        def bildir(asama: str, **alanlar) -> None:
            self.ilerlemeler.bildir(kullanici.kimlik, no, asama, ad=ad,
                                    **alanlar)

        def calistir() -> dict:
            bildir("OKUNUYOR")
            try:
                return isle()
            except Exception:
                bildir("HATA", mesaj="Beklenmeyen bir hata oluştu.")
                raise

        def isle() -> dict:
            ozet = dosya_ozeti(yol)
            with self.kurulum.alan(kullanici) as alan:
                sonuc = alan.belge_isle(yol, hesap, zorla)
                aktarma = sonuc.ice_aktarma
                eksik = []
                if aktarma and aktarma.donem_baslangic:
                    ilk = aktarma.donem_baslangic.isoformat()[:7]
                    son = aktarma.donem_bitis.isoformat()[:7]
                    durumlar = [
                        alan.maas.durum(donemi_coz(ay, alan.k.bugun()))
                        for ay in sorted(alan.sorgu.aylar()) if ilk <= ay <= son
                    ]
                    eksik = [maas_json(d) for d in durumlar if d.sorulmali]
                sayilar = ilerleme_json(
                    alan.k.islem_deposu.ekstre_islemleri(ozet))
            if not sonuc.basarili:
                bildir("HATA", mesaj=_web_mesaji(aktarma, sonuc.mesaj))
            elif sayilar["kalan"]:
                bildir("YAPAY_ZEKA", **sayilar, ay=_ay(aktarma),
                       mukerrer=aktarma.atlanan_mukerrer)
                self._modele_sor(kullanici, no, ad, ozet)
            else:
                bildir("BITTI", **sayilar, ay=_ay(aktarma),
                       mukerrer=aktarma.atlanan_mukerrer)
            if aktarma and aktarma.durum is IceAktarmaDurumu.ATLANDI \
                    and not zorla:
                shutil.rmtree(yol.parent, ignore_errors=True)
            return {
                "durum": aktarma.durum.value if aktarma else "HATA",
                "mesaj": _web_mesaji(aktarma, sonuc.mesaj),
                "eklenen": aktarma.eklenen if aktarma else 0,
                "ay": _ay(aktarma),
                "eksik_maaslar": eksik,
            }

        if len(self.isler.bekleyenler(kullanici.kimlik)) >= 20:
            raise HttpHatasi(429, "Sırada çok fazla iş var, biraz bekleyin.")
        bildir("SIRADA")
        self.isler.ekle(
            Is(kullanici.kimlik, ad, self.kurulum.saat.simdi(), calistir))
        return _json({"id": no}, 202)

    # --- maaş ----------------------------------------------------------
    @rota("PUT", "/api/maas")
    def maas_yaz(self, istek: Istek) -> Yanit:
        v = istek.json()
        with self.kurulum.alan(istek.kullanici) as alan:
            donem = self._donem(alan, _metin(v, "ay"))
            if v.get("islem"):
                alan.maas.geliri_isaretle(donem, _metin(v, "islem"))
            else:
                alan.maas.elle_gir(donem, _para(v.get("kurus")),
                                   v.get("her_ay") is True)
        return self._degisti(istek)

    # --- bütçe, hedef, ayar --------------------------------------------
    @rota("GET", "/api/butce")
    def butce(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            return _json({k: p.kurus for k, p in alan.plan.limitler().items()})

    @rota("PUT", "/api/butce")
    def butce_yaz(self, istek: Istek) -> Yanit:
        limitler = {limit_anahtari_dogrula(k): _para(v)
                    for k, v in istek.json().items()}
        with self.kurulum.alan(istek.kullanici) as alan:
            alan.plan.limitleri_yaz(
                {k: p for k, p in limitler.items() if p.kurus})
        return self._degisti(istek)

    @rota("GET", "/api/hedefler")
    def hedefler(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            return _json([
                {"id": h.kimlik, "ad": h.ad, "tutar": h.tutar.kurus,
                 "biriken": h.biriken.kurus, "oran": h.oran,
                 "son_tarih": h.son_tarih.isoformat() if h.son_tarih else None}
                for h in alan.plan.hedefler()
            ])

    @rota("POST", "/api/hedefler")
    def hedef_ekle(self, istek: Istek) -> Yanit:
        v = istek.json()
        ham_tarih = _metin(v, "son_tarih")
        try:
            tarih = date.fromisoformat(ham_tarih) if ham_tarih else None
        except ValueError:
            raise HttpHatasi(400, "Geçerli bir tarih girin.") from None
        # Varlığın kendi kuralları burada çalışır; depoya bozuk hedef girmez.
        hedef = Hedef(0, _metin(v, "ad").strip(), _para(v.get("tutar")),
                      _para(v.get("biriken", 0)), tarih)
        with self.kurulum.alan(istek.kullanici) as alan:
            alan.plan.hedef_ekle(hedef.ad, hedef.tutar, hedef.biriken, tarih)
        return self._degisti(istek)

    @rota("PUT", r"/api/hedefler/(\d{1,9})")
    def hedef_guncelle(self, istek: Istek, kimlik: str) -> Yanit:
        biriken = _para(istek.json().get("biriken"))
        with self.kurulum.alan(istek.kullanici) as alan:
            if not alan.plan.hedef_biriken_yaz(int(kimlik), biriken):
                raise HttpHatasi(404, "Hedef bulunamadı.")
        return self._degisti(istek)

    @rota("DELETE", r"/api/hedefler/(\d{1,9})")
    def hedef_sil(self, istek: Istek, kimlik: str) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            if not alan.plan.hedef_sil(int(kimlik)):
                raise HttpHatasi(404, "Hedef bulunamadı.")
        return self._degisti(istek)

    @rota("GET", "/api/ayarlar")
    def ayarlar(self, istek: Istek) -> Yanit:
        with self.kurulum.alan(istek.kullanici) as alan:
            varsayilan = alan.plan.maas(None)
            return _json({
                "varsayilan_maas": varsayilan.tutar.kurus
                if varsayilan else None,
                "ibanlar": alan.plan.ayar(AYAR_IBANLAR).split(),
            })

    @rota("PUT", "/api/ayarlar")
    def ayarlari_yaz(self, istek: Istek) -> Yanit:
        v = istek.json()
        ibanlar = [
            re.sub(r"\s", "", s).upper()
            for s in _metin(v, "ibanlar").splitlines() if s.strip()
        ]
        if len(ibanlar) > 20 or not all(
            re.fullmatch(r"TR\d{24}", i) for i in ibanlar
        ):
            raise HttpHatasi(
                400, "IBAN 'TR' ile başlamalı ve 24 rakam içermeli "
                     "(her satıra bir tane).")
        maas = v.get("varsayilan_maas")
        with self.kurulum.alan(istek.kullanici) as alan:
            alan.maas.varsayilani_yaz(None if maas is None else _para(maas))
            alan.plan.ayar_yaz(AYAR_IBANLAR, " ".join(ibanlar))
        return self._degisti(istek)

    # --- canlı yayın ---------------------------------------------------
    @rota("GET", "/api/olaylar")
    def olaylar(self, istek: Istek) -> Yanit:
        return Yanit(self._akis(istek.kullanici.kimlik),
                     tur="text/event-stream; charset=utf-8")

    def _akis(self, kimlik: str) -> Iterable[bytes]:
        kuyruk = self.yayin.abone_ol(kimlik)
        try:
            yield b"retry: 2000\n\n"
            while True:
                try:
                    olay = kuyruk.get(timeout=15)
                    metin = json.dumps(olay, ensure_ascii=False)
                    yield f"data: {metin}\n\n".encode("utf-8")
                except queue.Empty:
                    yield b": canli\n\n"   # kopmuş sekmeyi fark ettirir
        finally:
            self.yayin.ayril(kimlik, kuyruk)
