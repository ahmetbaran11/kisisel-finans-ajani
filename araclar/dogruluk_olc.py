"""A6 — İki sınıflandırıcının doğruluğunu AYNI veriyle karşılaştırır (İster 4).

Ölçüm neden sözleşme testinde DEĞİL? Çünkü sözleşme "ne döndürmen gerektiğini"
söyler, "ne kadar isabetli olman gerektiğini" değil. `VarsayilanSiniflandirici`
sözleşmeyi geçer ama doğruluğu sıfırdır; ikisini aynı teste koymak sözleşmeyi
anlamsızlaştırırdı.

ÜÇ SAYI birlikte okunur, tek başına hiçbiri yeterli değildir:

  KAPSAM  : kaç işlemde karar verdi? (devreden sınıflandırıcıda düşüktür)
  İSABET  : karar verdiklerinin kaçı doğru? (devreden sınıflandırıcıda yüksek)
  DOĞRULUK: toplamda kaçı doğru?

Kural tabanlı "bilmiyorum" diyerek isabetini korur ama kapsamı düşüktür.
LLM her şeye cevap verir, kapsamı tamdır ama yanlış da yapar. "Hangisi daha
iyi?" sorusunun cevabı bu üç sayıya ve tercihe bağlıdır — mimari karar tam
olarak budur ve ADR-0012'de yazılıdır.

TESADÜFİ İSABET sütunu: devreden sınıflandırıcı DIGER döner; gerçek etiket de
DIGER ise farkında olmadan doğru çıkar. Bu sayıyı ayrı göstermezsek devreden
sınıflandırıcının doğruluğunu olduğundan yüksek okuruz.

Kullanım:
    python araclar/dogruluk_olc.py                  # sahte model, ağsız
    python araclar/dogruluk_olc.py --istemci ollama # gerçek yerel model
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "src"))

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu  # noqa: E402
from finans_ajani.alan.deger_nesneleri.kategori_kodu import (  # noqa: E402
    KategoriKodu,
)
from finans_ajani.kurulum.konteyner import (  # noqa: E402
    VARSAYILAN_KURALLAR,
    VARSAYILAN_MODEL,
    llm_halkasi_kur,
    Dizilim,
    IstemciTuru,
    siniflandirici_kur,
)
from finans_ajani.uygulama.portlar.siniflandirici import (  # noqa: E402
    SiniflandirmaHatasi,
    SiniflandirmaIstegi,
    SiniflandiriciKaynagi,
)

VARSAYILAN_KUME = KOK / "veri" / "altin_kume.csv"


@dataclass
class Satir:
    sira: int
    bolum: str
    band: str
    istek: SiniflandirmaIstegi
    gercek: KategoriKodu


@dataclass
class Olcum:
    ad: str
    toplam: int = 0
    karar_verilen: int = 0
    dogru: int = 0
    dogru_karar_verilende: int = 0
    tesadufi_isabet: int = 0
    hatali: int = 0
    sure_sn: float = 0.0
    guven_toplami: float = 0.0
    band_dogru: Counter = field(default_factory=Counter)
    band_toplam: Counter = field(default_factory=Counter)
    yanlislar: list[str] = field(default_factory=list)

    @property
    def kapsam(self) -> float:
        return self.karar_verilen / self.toplam if self.toplam else 0.0

    @property
    def isabet(self) -> float:
        return (
            self.dogru_karar_verilende / self.karar_verilen
            if self.karar_verilen else 0.0
        )

    @property
    def dogruluk(self) -> float:
        return self.dogru / self.toplam if self.toplam else 0.0

    @property
    def ortalama_guven(self) -> float:
        return (
            self.guven_toplami / self.karar_verilen if self.karar_verilen else 0.0
        )


def kumeyi_oku(yol: Path, bolum: str) -> list[Satir]:
    satirlar: list[Satir] = []
    with yol.open(encoding="utf-8", newline="") as dosya:
        for kayit in csv.DictReader(dosya):
            if bolum != "hepsi" and kayit["bolum"] != bolum:
                continue
            satirlar.append(Satir(
                sira=int(kayit["sira"]),
                bolum=kayit["bolum"],
                band=kayit["band"],
                gercek=KategoriKodu(kayit["gercek_kategori"]),
                istek=SiniflandirmaIstegi(
                    islem_id=f"altin-{kayit['sira']}",
                    tarih=date(2026, 3, 15),
                    aciklama=kayit["aciklama"],
                    tutar_kurus=int(kayit["tutar_kurus"]),
                    yon=IslemYonu(kayit["yon"]),
                    karsi_taraf=kayit["karsi_taraf"] or None,
                    kanal=kayit["kanal"] or None,
                    kategori_sozlugu=KategoriKodu.tum_kodlar(),
                ),
            ))
    return satirlar


def olc(ad: str, siniflandirici, satirlar: list[Satir]) -> Olcum:
    olcum = Olcum(ad=ad, toplam=len(satirlar))
    basla = time.perf_counter()
    for satir in satirlar:
        try:
            sonuc = siniflandirici.siniflandir(satir.istek)
        except SiniflandirmaHatasi:
            olcum.hatali += 1
            olcum.band_toplam[satir.band] += 1
            continue

        olcum.band_toplam[satir.band] += 1
        karar_verildi = sonuc.kaynak is not SiniflandiriciKaynagi.VARSAYILAN
        dogru = sonuc.kategori is satir.gercek

        if dogru:
            olcum.dogru += 1
            olcum.band_dogru[satir.band] += 1
        if karar_verildi:
            olcum.karar_verilen += 1
            olcum.guven_toplami += float(sonuc.guven)
            if dogru:
                olcum.dogru_karar_verilende += 1
        elif dogru:
            # Devretti ama DIGER tuttu: farkında olmadan doğru.
            olcum.tesadufi_isabet += 1

        if not dogru and len(olcum.yanlislar) < 12:
            olcum.yanlislar.append(
                f"#{satir.sira:<3} [{satir.band:<9}] "
                f"{(satir.istek.aciklama or '(boş)')[:34]:<36} "
                f"gerçek={satir.gercek.value:<9} verdi={sonuc.kategori.value}"
            )
    olcum.sure_sn = time.perf_counter() - basla
    return olcum


def tabloyu_yaz(olcumler: list[Olcum]) -> None:
    print(f"{'DİZİLİM':<34} {'N':>3} {'KAPSAM':>7} {'İSABET':>7} "
          f"{'DOĞRULUK':>9} {'TESADÜF':>8} {'HATA':>5} {'GÜVEN':>6} {'SÜRE':>7}")
    print("-" * 106)
    for o in olcumler:
        print(
            f"{o.ad:<34} {o.toplam:>3} {o.kapsam:>6.0%} {o.isabet:>7.0%} "
            f"{o.dogruluk:>9.0%} {o.tesadufi_isabet:>8} {o.hatali:>5} "
            f"{o.ortalama_guven:>6.2f} {o.sure_sn:>6.2f}s"
        )


def bant_tablosu(olcumler: list[Olcum]) -> None:
    bantlar = ["kolay", "kural-kor", "ikisi-kor", "tuzak", "kesik"]
    print(f"\n{'DİZİLİM':<34} " + " ".join(f"{b:>11}" for b in bantlar))
    print("-" * 106)
    for o in olcumler:
        hucreler = []
        for band in bantlar:
            toplam = o.band_toplam.get(band, 0)
            if not toplam:
                hucreler.append(f"{'-':>11}")
            else:
                hucreler.append(
                    f"{o.band_dogru.get(band, 0):>4}/{toplam:<2} "
                    f"{o.band_dogru.get(band, 0) / toplam:>3.0%}"
                )
        print(f"{o.ad:<34} " + " ".join(hucreler))


def main() -> int:
    ayristirici = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ayristirici.add_argument("--kume", type=Path, default=VARSAYILAN_KUME)
    ayristirici.add_argument(
        "--bolum", choices=["gelistirme", "degerlendirme", "hepsi"],
        default="degerlendirme",
    )
    ayristirici.add_argument(
        "--istemci", choices=[t.value for t in IstemciTuru],
        default=IstemciTuru.SAHTE.value,
    )
    # Varsayılan model BİLEŞİM KÖKÜNDEN gelir, burada tekrar yazılmaz.
    # Yazıldığında ne oldu: kök qwen2.5:7b'ye geçti, bu dosya llama3.2'de
    # kaldı ve ölçüm sessizce "model yok" hatası alıp her işlemi
    # VARSAYILAN'a düşürdü — tablo LLM'i %0 kapsamla gösterdi. Ölçüm
    # aracının sessizce yanlış ölçmesi, ölçmemekten kötüdür.
    ayristirici.add_argument("--model", default=VARSAYILAN_MODEL)
    ayristirici.add_argument(
        "--maskeleme-bedeli", action="store_true",
        help="LLM kolunu maskeli ve MASKESİZ koşar; farkı T-1 olarak raporlar",
    )
    ayristirici.add_argument(
        "--yanlislari-goster", action="store_true",
        help="Her dizilimin ilk 12 hatasını listeler",
    )
    argumanlar = ayristirici.parse_args()

    for akis in (sys.stdout, sys.stderr):
        try:
            akis.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError):
            pass

    satirlar = kumeyi_oku(argumanlar.kume, argumanlar.bolum)
    if not satirlar:
        print(f"[!] {argumanlar.kume}: '{argumanlar.bolum}' bölümünde satır yok")
        return 1

    tur = IstemciTuru(argumanlar.istemci)
    print(f"Altın küme: {argumanlar.kume.name}  bölüm={argumanlar.bolum}  "
          f"n={len(satirlar)}  istemci={tur.value}")
    print("⚠ Veri sentetiktir ve etiketleri proje yazarı koymuştur. Sayılar "
          "yöntemin\n  kurulduğunu gösterir; gerçek banka verisine "
          "genellenemez.\n")

    kollar = [
        ("yalnız kural", Dizilim.KURAL),
        (f"yalnız llm ({tur.value})", Dizilim.LLM),
        (f"hibrit: kural -> llm ({tur.value})", Dizilim.HIBRIT),
    ]
    olcumler = []
    for ad, dizilim in kollar:
        siniflandirici = siniflandirici_kur(
            dizilim, VARSAYILAN_KURALLAR, istemci_turu=tur, model=argumanlar.model
        )
        olcumler.append(olc(ad, siniflandirici, satirlar))

    if argumanlar.maskeleme_bedeli:
        # T-1: maskelemenin doğruluğa bedeli VARSAYILMAZ, ölçülür.
        # maskele=False YALNIZCA burada kullanılır; üretim yolunda
        # (CLI, konteyner_kur) maskeleme her zaman açıktır.
        for etiket, maskeli in (("maskeli", True), ("MASKESİZ", False)):
            halka = llm_halkasi_kur(
                tur, argumanlar.model, maskele=maskeli, sure_butcesi_sn=20.0
            )
            olcumler.append(olc(f"llm — {etiket}", halka, satirlar))

    tabloyu_yaz(olcumler)
    bant_tablosu(olcumler)

    if argumanlar.yanlislari_goster:
        for o in olcumler:
            print(f"\n--- {o.ad}: ilk {len(o.yanlislar)} hata ---")
            for satir in o.yanlislar:
                print(f"  {satir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
