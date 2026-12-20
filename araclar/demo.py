"""Tek komutluk tanıtım: sistemin tamamını baştan sona çalıştırır.

    python araclar/demo.py

Amacı, kılavuzu okumadan sistemin NE YAPTIĞINI göstermektir. Her adımda
önce ne denendiği, sonra çıkan sonuç yazılır; sonuçların bir kısmı
bilerek "başarısız" görünür (mükerrer dosya reddi gibi) çünkü asıl
anlatılmak istenen odur.

GEÇİCİ bir klasörde çalışır: sizin veritabanınıza, profillerinize ya da
`veri/` altındaki dosyalara DOKUNMAZ. Çıkınca her şeyi siler.
"""

from __future__ import annotations

import contextlib
import io
import re
import shutil
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
# src/: paketin kendisi. KOK: 'araclar' paketi (ekstre üreteci) için.
sys.path.insert(0, str(KOK / "src"))
sys.path.insert(0, str(KOK))

from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu  # noqa: E402
from finans_ajani.arayuz.cli.ana import main  # noqa: E402
from finans_ajani.altyapi.gizlilik.desen_maskeleyici import (  # noqa: E402
    DesenMaskeleyici,
)
from finans_ajani.kurulum.konteyner import (  # noqa: E402
    Dizilim,
    siniflandirici_kur,
)
from finans_ajani.altyapi.siniflandirici.varsayilan import (  # noqa: E402
    VarsayilanSiniflandirici,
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


def komut(db: Path, *argumanlar: str) -> int:
    """CLI'ı gerçek haliyle çağırır ve komutu ekranda gösterir."""
    print(f"\n$ finans {' '.join(argumanlar)}\n")
    return main(["--veritabani", str(db), *argumanlar])


def komut_yakala(db: Path, *argumanlar: str) -> tuple[int, str]:
    """CLI'ı çağırır ama çıktıyı EKRANA basmaz, döndürür.

    İki yerde gerekiyor: işlem anahtarını çıktıdan okumak için ve
    9. adımda raporun ikinci kez kırk satır tekrar etmesini önlemek
    için. Beş dakikalık bir demoda kırk satırlık tekrar, sonu yer.
    """
    tampon = io.StringIO()
    with contextlib.redirect_stdout(tampon):
        kod = main(["--veritabani", str(db), *argumanlar])
    return kod, tampon.getvalue()


_ANAHTAR = re.compile(r"^([0-9a-f]{8})\s", re.M)


def ilk_anahtar(listele_ciktisi: str) -> str | None:
    """`listele` çıktısındaki ilk işlem anahtarı."""
    eslesme = _ANAHTAR.search(listele_ciktisi)
    return eslesme.group(1) if eslesme else None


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

        baslik(
            "İçe aktarma",
            "kaç işlem okundu ve kaçı veritabanına eklendi",
        )
        komut(db, "iceaktar", str(csv_yolu), "--hesap", "ev")

        baslik(
            "AYNI dosya ikinci kez (idempotentlik)",
            "eklenen 0 olmalı — program aynı ekstreyi iki kez saymaz",
        )
        komut(db, "iceaktar", str(csv_yolu), "--hesap", "ev")

        baslik(
            "Sınıflandırma",
            "kaç işleme karar verildi, kaçında karar verilemedi",
        )
        komut(db, "siniflandir")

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
        komut(db, "rapor", "--donem", "2026-03")

        baslik(
            "Düzeltme ve geri alma (Command kalıbı)",
            "düzeltmenin GERÇEKTEN uygulanıp geri alındığı",
        )
        print("\n$ finans listele --adet 1\n")
        _, listeleme = komut_yakala(db, "listele", "--adet", "1")
        print(listeleme, end="")
        anahtar = ilk_anahtar(listeleme)
        if anahtar is None:
            print("\n  [!] İşlem anahtarı okunamadı; düzeltme atlandı.")
        else:
            # Anlatmak yetmez: hoca "yazılım çalışır halde" istiyor.
            # Üç komut gerçekten koşar; kategori değişir ve geri döner.
            komut(db, "duzelt", anahtar, "MARKET")
            komut(db, "gecmis")
            komut(db, "geri-al")
            _, sonrasi = komut_yakala(db, "listele", "--adet", "1")
            print("\n  Düzeltmeden sonraki hali (kategori geri döndü):")
            for satir in sonrasi.splitlines():
                if satir.startswith(anahtar):
                    print(f"    {satir}")
            print(
                "\n  Değişiklik bir KOMUT nesnesidir; günlüğe yazılır ve\n"
                "  geri alınabilir. 'yinele' ile yeniden uygulanır."
            )

        baslik("Raporu PDF olarak yazma", "dosyanın gerçekten oluştuğu")
        pdf_yolu = CIKTI_KLASORU / "demo-rapor-2026-03.pdf"
        print(f"\n$ finans rapor --donem 2026-03 --pdf {pdf_yolu.name}\n")
        # Rapor 7. adımda zaten basıldı; aynı kırk satırı tekrar
        # dökmek yerine yalnızca PDF satırı gösterilir.
        _, rapor_ciktisi = komut_yakala(
            db, "rapor", "--donem", "2026-03", "--pdf", str(pdf_yolu)
        )
        print("  (rapor 7. adımdakiyle aynı; burada yalnızca dosya)")
        for satir in rapor_ciktisi.splitlines():
            if satir.startswith("PDF yazıldı"):
                print(f"  {satir}")
        if pdf_yolu.exists():
            print(f"\n  PDF oluştu: {pdf_yolu.stat().st_size} bayt")
            print(f"  Dosya: {pdf_yolu}")
            print("  Bu dosya SİLİNMEZ; demo bittikten sonra açabilirsiniz.")
        else:
            print("\n  [!] PDF oluşmadı.")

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
