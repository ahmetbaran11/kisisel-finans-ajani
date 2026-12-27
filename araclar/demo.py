"""Tek komutluk tanıtım: sistemin tamamını baştan sona çalıştırır.

    python araclar/demo.py

Amacı, kılavuzu okumadan sistemin NE YAPTIĞINI göstermektir. Her adımda
önce ne denendiği, sonra çıkan sonuç yazılır; sonuçların bir kısmı
bilerek "başarısız" görünür (mükerrer dosya reddi gibi) çünkü asıl
anlatılmak istenen odur.

GEÇİCİ bir klasörde çalışır: sizin web hesabınıza ya da
`veri/` altındaki dosyalara DOKUNMAZ. Çıkınca her şeyi siler.
"""

from __future__ import annotations

import shutil
import sys
import tempfile
from dataclasses import fields
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
# src/: paketin kendisi. KOK: 'araclar' paketi (ekstre üreteci) için.
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK))

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu  # noqa: E402
from finans_ajani.alan.deger_nesneleri.kategori_kodu import (  # noqa: E402
    KategoriKodu,
)
from finans_ajani.altyapi.gizlilik.desen_maskeleyici import (  # noqa: E402
    DesenMaskeleyici,
)
from finans_ajani.kurulum.konteyner import (  # noqa: E402
    Dizilim,
    konteyner_kur,
    siniflandirici_kur,
)
from finans_ajani.altyapi.siniflandirici.varsayilan import (  # noqa: E402
    VarsayilanSiniflandirici,
)
from finans_ajani.uygulama.komutlar.kategori_duzelt import (  # noqa: E402
    KategoriDuzeltKomutu,
)
from finans_ajani.uygulama.kullanim_durumlari.butce_raporu_uret import (  # noqa: E402,E501
    donemi_coz,
)
from finans_ajani.uygulama.portlar.siniflandirici import (  # noqa: E402
    SiniflandirmaIstegi,
)

import datetime  # noqa: E402

ADIM = 0


def baslik(metin: str, neden: str = "") -> None:
    """Adım başlığı; 'neden' o adımda neye bakılacağını söyler."""
    global ADIM
    ADIM += 1
    print()
    print("=" * 70)
    print(f"  ADIM {ADIM} — {metin}")
    if neden:
        print(f"  Bakılacak şey: {neden}")
    print("=" * 70)


def ice_aktar(k, yol: Path) -> None:
    sonuc = k.ice_aktar.calistir(yol, hesap_id="ev")
    print(f"  durum    : {sonuc.durum.value}")
    print(f"  okunan   : {sonuc.okunan}")
    print(f"  eklenen  : {sonuc.eklenen}")
    if sonuc.mesaj:
        print(f"  açıklama : {sonuc.mesaj}")


def rapor_satirlari(rapor) -> list[str]:
    """Ekrana ve PDF'e AYNI satırlar gider."""
    satirlar = [f"DÖNEM RAPORU — {rapor.donem}",
                f"{rapor.islem_sayisi} işlem", ""]
    satirlar += [f"{s.ad:<14}{str(s.toplam):>16}{s.adet:>5}"
                 for s in rapor.kategoriler]
    satirlar += ["-" * 35, f"{'GİDER':<14}{str(rapor.gider):>16}",
                 f"{'GELİR':<14}{str(rapor.gelir):>16}"]
    if rapor.bilinmeyen_adet:
        satirlar.append(f"[!] {rapor.bilinmeyen_adet} işlem sınıflandırılmamış "
                        f"({rapor.bilinmeyen_gider}); dağılıma dahil değil")
    satirlar += ["", "BÜTÇE"]
    satirlar += [f"{b.kalem.ad:<30}{str(b.harcanan):>14} / "
                 f"{str(b.limit):>12}  {b.seviye}" for b in rapor.butceler]
    return satirlar


def duzelt_ve_geri_al(k) -> None:
    """Anlatmak yetmez: kategori gerçekten değişir ve geri döner."""
    islem = k.islem_deposu.tumu()[0]

    def goster(etiket: str) -> None:
        simdiki = k.islem_deposu.bul(islem.islem_anahtari).kategori
        print(f"  {etiket:<18}: {islem.aciklama[:30]:<30} -> {simdiki}")

    yeni = (KategoriKodu.MARKET if islem.kategori is not KategoriKodu.MARKET
            else KategoriKodu.YEMEK)
    goster("önce")
    with k.transaction():
        k.gecmis.yap(KategoriDuzeltKomutu(
            depo=k.islem_deposu, islem_anahtari=islem.islem_anahtari,
            yeni_kategori=yeni))
    goster("düzeltince")
    with k.transaction():
        k.gecmis.geri_al()
    goster("geri alınca")
    print(
        "\n  Değişiklik bir KOMUT nesnesidir; günlüğe yazılır, geri\n"
        "  alınabilir. Web'deki 'Geri al' düğmesi de bunu çağırır."
    )


def ekstreleri_uret(hedef: Path) -> list[Path]:
    """Sentetik ekstre üretir. Gerçek dekont KULLANILMAZ."""
    from araclar import ekstre_uret

    return ekstre_uret.uret(hedef)


def maskelemeyi_goster() -> None:
    """Maskelemenin ne yaptığını tek bir işlem üzerinde gösterir."""
    maskeleyici = DesenMaskeleyici()
    ornekler = [
        "EFT GONDERIM TR33 0006 1005 1978 6457 8413 26 AHMET YILMAZ",
        "HAVALE MEHMET DEMIR 12345678901",
    ]
    for ham in ornekler:
        istek = SiniflandirmaIstegi(
            islem_id="demo",
            tarih=datetime.date(2026, 3, 15),
            aciklama=ham,
            tutar_kurus=150_000,
            yon=IslemYonu.BORC,
        )
        rapor = maskeleyici.maskele(istek)
        print(f"  LLM'e GİTMEDEN ÖNCE : {ham}")
        print(f"  LLM'e GİDEN         : {rapor.istek.aciklama}")
        print(f"  maskelenen alan     : {rapor.maskelenen_sayisi} "
              f"{rapor.bulunan_turler}\n")


def ayni_portu_goster() -> None:
    """İster 1: farklı gerçeklemeler, aynı port, aynı çağrı.

    Ollama'ya bağımlı DEĞİLDİR: kural tabanlı ve varsayılan gerçeklemeler
    yerel çalışır, ikisi de aynı sözleşmeyi imzalar.
    """
    istek = SiniflandirmaIstegi(
        islem_id="demo",
        tarih=datetime.date(2026, 3, 15),
        aciklama="MIGROS MMM ALISVERIS",
        tutar_kurus=24_750,
        yon=IslemYonu.BORC,
    )
    gerceklemeler = [
        ("kural-tabanli", siniflandirici_kur(Dizilim.KURAL)),
        ("varsayilan", VarsayilanSiniflandirici()),
    ]
    for ad, siniflandirici in gerceklemeler:
        sonuc = siniflandirici.siniflandir(istek)
        print(
            f"  {ad:<14} -> kategori={str(sonuc.kategori):<8} "
            f"guven={sonuc.guven.deger:<5} kaynak={sonuc.kaynak.value}"
        )
    print(
        "\n  Çağıran kod İKİSİNDE DE aynı: siniflandirici.siniflandir(istek).\n"
        "  'Hangisi takılı?' diye soran tek bir satır yok (İster 1, DIP).\n"
        "  Varsayılan gerçekleme 'bilmiyorum' der; bu bir HATA değil,\n"
        "  sözleşmenin S3 maddesidir."
    )


# Demo iki ayrı yere yazar ve ikisi BİLEREK farklıdır:
#   - geçici klasör: veritabanı ve sentetik ekstreler. Demonun kendi
#     çöpüdür, çıkışta silinir, sizin verinize karışmaz.
#   - ciktilar/     : BAKILACAK dosyalar (rapor PDF'i). Geçici klasöre
#     yazılırsa demo biter bitmez silinir ve kullanıcı ekranda gördüğü
#     yolda hiçbir şey bulamaz. Bir kez böyle oldu; ayrım o yüzden var.
CIKTI_KLASORU = KOK / "ciktilar"


def main_demo() -> int:
    gecici = Path(tempfile.mkdtemp(prefix="finans-demo-"))
    db = gecici / "demo.db"
    CIKTI_KLASORU.mkdir(exist_ok=True)
    print(f"\nGeçici çalışma klasörü: {gecici}")
    print("Sizin verilerinize dokunulmuyor; çıkışta silinecek.")
    print(f"Üretilen dosyalar burada KALACAK: {CIKTI_KLASORU}")

    try:
        baslik(
            "Sentetik ekstre üretimi",
            "gerçek banka dekontu kullanılmıyor; veri üretiliyor",
        )
        dosyalar = ekstreleri_uret(gecici / "ekstreler")
        for yol in dosyalar:
            print(f"  üretildi: {yol.name}")

        csv_yolu = next(y for y in dosyalar if y.name.endswith(".csv"))
        k = konteyner_kur(db)

        baslik(
            "İçe aktarma",
            "kaç işlem okundu ve kaçı veritabanına eklendi",
        )
        ice_aktar(k, csv_yolu)

        baslik(
            "AYNI dosya ikinci kez (idempotentlik)",
            "eklenen 0 olmalı — program aynı ekstreyi iki kez saymaz",
        )
        ice_aktar(k, csv_yolu)

        baslik(
            "Sınıflandırma",
            "kaç işleme karar verildi, kaçında karar verilemedi",
        )
        ozet = k.siniflandir.calistir()
        for alan in fields(ozet):
            print(f"  {alan.name.replace('_', ' '):<20}: "
                  f"{getattr(ozet, alan.name)}")

        baslik(
            "Aynı port, iki gerçekleme (İster 1)",
            "çağıran kodun değişmediği",
        )
        ayni_portu_goster()

        baslik(
            "Maskeleme (İster 4)",
            "yapısal kimlikler LLM'e gitmeden önce siliniyor",
        )
        maskelemeyi_goster()
        print(
            "  Maskelenen YEDİ desen: eposta, iban, iban-genel, telefon,\n"
            "  kart, tckn, uzun-sayi.\n\n"
            "  AD-SOYAD maskelenmez. Maskeleyici desen tabanlıdır; serbest\n"
            "  metindeki bir ad, bir işyeri adından desenle ayırt edilemez\n"
            "  ('AHMET YILMAZ' ile 'AHMET BAKKAL' aynı biçimdedir). Bunu\n"
            "  maskelemek bir ad listesi gerektirirdi. Sınır ADR-0010'da\n"
            "  yazılıdır; maskeleme tek yönlüdür, geri eşleme tutulmaz."
        )

        baslik("Dönem raporu ve bütçe", "kategori dağılımı ve aşılan bütçeler")
        satirlar = rapor_satirlari(
            k.butce_raporu.calistir(donemi_coz("2026-03", k.bugun())))
        for satir in satirlar:
            print(f"  {satir}")

        baslik(
            "Düzeltme ve geri alma (Command kalıbı)",
            "düzeltmenin GERÇEKTEN uygulanıp geri alındığı",
        )
        duzelt_ve_geri_al(k)

        baslik("Raporu PDF olarak yazma", "dosyanın gerçekten oluştuğu")
        pdf_yolu = CIKTI_KLASORU / "demo-rapor-2026-03.pdf"
        pdf_yolu.write_bytes(
            k.rapor_yazari.yaz(satirlar, "Dönem raporu 2026-03"))
        print(f"  PDF oluştu: {pdf_yolu.stat().st_size} bayt")
        print(f"  Dosya: {pdf_yolu}")
        print("  Bu dosya SİLİNMEZ; demo bittikten sonra açabilirsiniz.")
        k.kapat()

        print()
        print("=" * 70)
        print("  Demo bitti. Ayrıntı için: docs/teslim/kilavuz.pdf")
        print(f"  Üretilen rapor: {pdf_yolu}")
        print("=" * 70)
        return 0
    finally:
        shutil.rmtree(gecici, ignore_errors=True)
        print(f"\nGeçici klasör silindi: {gecici}")
        print(f"Çıktılar duruyor:   {CIKTI_KLASORU}")


if __name__ == "__main__":
    raise SystemExit(main_demo())
