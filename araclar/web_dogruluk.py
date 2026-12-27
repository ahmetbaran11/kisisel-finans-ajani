"""Web'in katmanlı zincirini, kural ve model TEK BAŞINA ile karşılaştırır.

`dogruluk_olc.py` İster 4'ün iki sınıflandırıcısını ölçer; web ise ikisini
katmanlayarak kullanır (ADR-0022). Bu araç "ikisi birlikte ne kazandırıyor?"
sorusunu aynı satırlarla cevaplar.

  gelistirme    : kurallar bu satırların hatalarına bakılarak yazıldı.
                  Buradaki sayı başarı ölçüsü DEĞİLDİR.
  degerlendirme : yazıldıktan sonra hiçbir kural değiştirilmedi.

Kullanım:
    python araclar/web_dogruluk.py                       # yalnız kurallar
    python araclar/web_dogruluk.py --istemci ollama      # gerçek model (~2 dk)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK), str(KOK / "src")]

from araclar.dogruluk_olc import kumeyi_oku, olc, tabloyu_yaz  # noqa: E402
from finans_ajani.alan.deger_nesneleri.para import Para  # noqa: E402
from finans_ajani.alan.varliklar.islem import Islem  # noqa: E402
from finans_ajani.kurulum.konteyner import (  # noqa: E402
    VARSAYILAN_KURALLAR,
    VARSAYILAN_MODEL,
    Dizilim,
    IstemciTuru,
    siniflandirici_kur,
)
from finans_ajani.kurulum.web import WebKurulumu  # noqa: E402
from finans_ajani.uygulama.portlar.siniflandirici import (  # noqa: E402
    SiniflandiriciKaynagi,
    SiniflandirmaSonucu,
)

KUME = KOK / "veri" / "web_kumesi.csv"


class WebZinciri:
    """Kullanıcının gördüğü sıra: kurallar, kalanı modele."""

    def __init__(self, kurulum: WebKurulumu, model_acik: bool) -> None:
        self._zincir = kurulum.olcum_zinciri()
        self._model = kurulum.olcum_modeli() if model_acik else None

    def siniflandir(self, istek) -> SiniflandirmaSonucu:
        sonuc = self._zincir.siniflandir(istek)
        if sonuc.karar_verildi or self._model is None:
            return sonuc
        kategori, guven = self._model.sor(Islem(
            "x", "x", 1, "olcum", istek.tarih, istek.aciklama,
            Para(istek.tutar_kurus), istek.yon, "x"))
        return SiniflandirmaSonucu(
            kategori, guven, SiniflandiriciKaynagi.LLM, "")


def web_kurulumu() -> WebKurulumu:
    # Kişisel kurallar ölçüme girmez: sonuç her bilgisayarda aynı çıkmalı.
    return WebKurulumu(kisisel=KOK / "veri" / "yok.json")


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--bolum", default="degerlendirme",
                   choices=["gelistirme", "degerlendirme"])
    a.add_argument("--istemci", default="yok", choices=["yok", "ollama"])
    secim = a.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    satirlar = kumeyi_oku(KUME, secim.bolum)
    gercek = secim.istemci == "ollama"
    print(f"{KUME.name}  bölüm={secim.bolum}  n={len(satirlar)}  "
          f"istemci={secim.istemci}")
    print("⚠ Satırlar uydurmadır; etiketleri de kuralları da proje yazarı "
          "yazdı.\n  Gerçek ekstrede sonuç daha düşük çıkabilir.\n")
    kollar = [("yalnız kural (kurallar.json)", siniflandirici_kur(
        Dizilim.KURAL, VARSAYILAN_KURALLAR,
        istemci_turu=IstemciTuru.SAHTE, model=VARSAYILAN_MODEL))]
    if gercek:
        kollar.append(("yalnız model", siniflandirici_kur(
            Dizilim.LLM, VARSAYILAN_KURALLAR,
            istemci_turu=IstemciTuru.OLLAMA, model=VARSAYILAN_MODEL)))
    kollar.append(("web zinciri, model kapalı",
                   WebZinciri(web_kurulumu(), False)))
    if gercek:
        kollar.append(("web zinciri, model açık",
                       WebZinciri(web_kurulumu(), True)))
    olcumler = [olc(ad, s, satirlar) for ad, s in kollar]
    tabloyu_yaz(olcumler)
    print(f"\n{olcumler[-1].ad}: hatalar")
    for satir in olcumler[-1].yanlislar:
        print(f"  {satir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
