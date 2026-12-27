"""Klasöre düşen ekstreyi web'e taşıyan dinleyici (Observer, İster 3).

`KlasorIzleyici` bu sınıfı TANIMAZ; yalnızca "şu dosya hazır" der. Burada
da dosya okunmaz: kopyası, elle yüklenmiş gibi aynı iş kuyruğuna girer.
Asıl dosyaya dokunulmaz.
"""
from __future__ import annotations

import threading
from pathlib import Path

from finans_ajani.alan.varliklar.kullanici import Kullanici
from finans_ajani.arayuz.izleyici.klasor_izleyici import KlasorIzleyici
from finans_ajani.arayuz.web.uygulama import EN_BUYUK_BELGE, WebUygulamasi
from finans_ajani.uygulama.kullanim_durumlari.ekstreyi_ice_aktar import (
    dosya_ozeti,
)
from finans_ajani.uygulama.portlar.izleyici import DosyaOlayi

ARALIK_SN = 1.0


class KlasordenYukle:
    def __init__(self, uygulama: WebUygulamasi, kullanici: Kullanici) -> None:
        self._uygulama = uygulama
        self._kullanici = kullanici

    def dosya_hazir(self, olay: DosyaOlayi) -> None:
        if olay.boyut > EN_BUYUK_BELGE:
            raise ValueError("dosya çok büyük")
        # Her açılışta klasördeki eski dosyalar yeniden duyurulmasın.
        with self._uygulama.kurulum.alan(self._kullanici) as alan:
            if alan.k.ekstre_deposu.bul(dosya_ozeti(olay.yol)):
                return
        self._uygulama.belge_ekle(
            self._kullanici, olay.yol.name, olay.yol.read_bytes())

    def hata_oldu(self, olay: DosyaOlayi, hata: Exception) -> None:
        print(f"[!] {olay.yol.name} alınamadı: {hata}", flush=True)


def izlemeyi_baslat(
    uygulama: WebUygulamasi, kullanici: Kullanici, klasor: Path,
) -> threading.Event:
    """Klasörü arka planda yoklar; dönen olay `set()` edilince durur."""
    izleyici = KlasorIzleyici(klasor, uygulama.kurulum.saat)
    izleyici.abone_ol(KlasordenYukle(uygulama, kullanici))
    dur = threading.Event()

    def dongu() -> None:
        while not dur.wait(ARALIK_SN):
            izleyici.tara()

    threading.Thread(target=dongu, daemon=True).start()
    return dur
