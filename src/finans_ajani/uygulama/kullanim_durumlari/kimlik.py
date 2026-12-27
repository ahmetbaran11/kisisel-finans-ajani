"""KimlikServisi — kayıt, giriş, oturum ve şifre yenileme.

GÜVENLİK KARARLARI (ADR-0021):

  1. Giriş hatası TEK mesajdır. "Böyle bir kullanıcı yok" demek, kayıtlı
     adları tek tek öğrenmenin yoludur. Kullanıcı bulunamadığında da özet
     hesaplanır; yoksa cevap süresi aynı bilgiyi sızdırırdı.
  2. Oturum jetonunun yalnızca ÖZETİ saklanır. Veritabanı dosyasını ele
     geçiren biri açık oturumları kullanamaz.
  3. Art arda hatalı deneme o hesabı kısa süre kilitler.
  4. Şifre yenileme E-POSTA GÖNDERMEZ: sistem yerel çalışır, posta sunucusu
     yoktur. Yerine kayıtta bir kez gösterilen kurtarma kodu kullanılır.
"""
from __future__ import annotations

import hashlib
import secrets
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta

from finans_ajani.alan.varliklar.kullanici import (
    Kullanici,
    ad_soyad_dogrula,
    eposta_dogrula,
    kullanici_adi_dogrula,
    parola_dogrula,
)

OTURUM_OMRU = timedelta(hours=12)
HATIRLANAN_OTURUM_OMRU = timedelta(days=30)
EN_COK_HATALI_DENEME = 5
KILIT_SURESI = timedelta(minutes=1)
# Karıştırılan karakterler (0/O, 1/I/L) yok: kod elle yazılacak.
_KOD_ALFABESI = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


class GirisReddedildi(Exception):
    """Ad, şifre ya da kurtarma kodu yanlış — hangisi olduğu SÖYLENMEZ."""


class CokFazlaDeneme(Exception):
    pass


@dataclass(frozen=True, slots=True)
class AcilanOturum:
    kullanici: Kullanici
    jeton: str
    bitis: datetime


class DenemeSayaci:
    """Hatalı denemeleri ada göre sayar.

    Bellekte tutulur: tek süreçli bir uygulamada yeniden başlatmanın
    sayacı sıfırlaması kabul edilen bedeldir. Kayıtlı olmayan adlar da
    sayılır, yoksa kilit mesajı adın kayıtlı olduğunu ele verirdi.
    """

    def __init__(self) -> None:
        self._kilit = threading.Lock()
        self._denemeler: dict[str, tuple[int, datetime]] = {}

    def kontrol(self, ad: str, simdi: datetime) -> None:
        with self._kilit:
            adet, son = self._denemeler.get(ad, (0, simdi))
            if simdi - son >= KILIT_SURESI:
                self._denemeler.pop(ad, None)
            elif adet >= EN_COK_HATALI_DENEME:
                raise CokFazlaDeneme(
                    "Çok fazla hatalı deneme. Bir dakika sonra tekrar deneyin."
                )

    def hatali(self, ad: str, simdi: datetime) -> None:
        with self._kilit:
            if len(self._denemeler) > 10_000:
                self._denemeler.clear()
            self._denemeler[ad] = (self._denemeler.get(ad, (0, simdi))[0] + 1,
                                   simdi)

    def basarili(self, ad: str) -> None:
        with self._kilit:
            self._denemeler.pop(ad, None)


def jeton_ozeti(jeton: str) -> str:
    # Jeton 256 bit rastgeledir; parola gibi yavaş özet gerekmez.
    return hashlib.sha256(jeton.encode("utf-8")).hexdigest()


def _kod_sadelestir(kod: str) -> str:
    return "".join(h for h in (kod or "").upper() if h.isalnum())


class KimlikServisi:
    def __init__(self, kullanicilar, oturumlar, ozetleyici, saat,
                 sayac: DenemeSayaci | None = None) -> None:
        self._kullanicilar = kullanicilar
        self._oturumlar = oturumlar
        self._ozetleyici = ozetleyici
        self._saat = saat
        self._sayac = sayac or DenemeSayaci()

    def kayit_ol(
        self, kullanici_adi: str, ad_soyad: str, eposta: str, parola: str
    ) -> tuple[Kullanici, str]:
        """Kullanıcıyı ve BİR KEZ gösterilecek kurtarma kodunu döndürür."""
        kod, kod_ozeti = self._kod_uret()
        kullanici = Kullanici(
            kimlik="k" + secrets.token_hex(12),
            kullanici_adi=kullanici_adi_dogrula(kullanici_adi),
            ad_soyad=ad_soyad_dogrula(ad_soyad),
            eposta=eposta_dogrula(eposta),
            parola_ozeti=self._ozetleyici.ozetle(parola_dogrula(parola)),
            kurtarma_ozeti=kod_ozeti,
            olusturma_zamani=self._saat.simdi(),
        )
        self._kullanicilar.ekle(kullanici)
        return kullanici, kod

    def giris_yap(
        self, kullanici_adi: str, parola: str, hatirla: bool = False
    ) -> AcilanOturum:
        kullanici = self._kanitla(
            kullanici_adi, parola or "", lambda k: k.parola_ozeti,
            "Kullanıcı adı veya şifre hatalı.",
        )
        return self.oturum_ac(kullanici, hatirla)

    def oturum_ac(
        self, kullanici: Kullanici, hatirla: bool = False
    ) -> AcilanOturum:
        jeton = secrets.token_urlsafe(32)
        bitis = self._saat.simdi() + (
            HATIRLANAN_OTURUM_OMRU if hatirla else OTURUM_OMRU
        )
        self._oturumlar.ac(jeton_ozeti(jeton), kullanici.kimlik, bitis)
        return AcilanOturum(kullanici, jeton, bitis)

    def oturumdaki(self, jeton: str | None) -> Kullanici | None:
        if not jeton:
            return None
        kimlik = self._oturumlar.kimlik_bul(
            jeton_ozeti(jeton), self._saat.simdi()
        )
        return self._kullanicilar.kimlige_gore(kimlik) if kimlik else None

    def ada_gore(self, kullanici_adi: str) -> Kullanici | None:
        """Yalnızca sunucuyu başlatan kişi içindir; web'e açılmaz."""
        return self._kullanicilar.ada_gore(kullanici_adi.strip().lower())

    def cikis_yap(self, jeton: str | None) -> None:
        if jeton:
            self._oturumlar.kapat(jeton_ozeti(jeton))

    def sifre_yenile(
        self, kullanici_adi: str, kurtarma_kodu: str, yeni_parola: str
    ) -> str:
        """Yeni kurtarma kodunu döndürür; kullanılan kod geçersizleşir.

        Bütün oturumlar kapanır: şifresini yenileyen kişi çoğu zaman
        hesabına başkasının girdiğinden şüphelenen kişidir.
        """
        parola_dogrula(yeni_parola)
        kullanici = self._kanitla(
            kullanici_adi, _kod_sadelestir(kurtarma_kodu),
            lambda k: k.kurtarma_ozeti,
            "Kullanıcı adı veya kurtarma kodu hatalı.",
        )
        kod, kod_ozeti = self._kod_uret()
        self._kullanicilar.parola_yaz(
            kullanici.kimlik, self._ozetleyici.ozetle(yeni_parola), kod_ozeti
        )
        self._oturumlar.hepsini_kapat(kullanici.kimlik)
        return kod

    # ------------------------------------------------------------------
    def _kanitla(self, kullanici_adi, sir, ozet_sec, mesaj) -> Kullanici:
        ad = (kullanici_adi or "").strip().lower()
        simdi = self._saat.simdi()
        self._sayac.kontrol(ad, simdi)
        kullanici = self._kullanicilar.ada_gore(ad)
        if kullanici is None:
            self._ozetleyici.ozetle(sir)   # süre farkı sızmasın
            dogru = False
        else:
            dogru = self._ozetleyici.dogrula(sir, ozet_sec(kullanici))
        if not dogru:
            self._sayac.hatali(ad, simdi)
            raise GirisReddedildi(mesaj)
        self._sayac.basarili(ad)
        return kullanici

    def _kod_uret(self) -> tuple[str, str]:
        ham = "".join(secrets.choice(_KOD_ALFABESI) for _ in range(16))
        kod = "-".join(ham[i:i + 4] for i in range(0, 16, 4))
        return kod, self._ozetleyici.ozetle(ham)
