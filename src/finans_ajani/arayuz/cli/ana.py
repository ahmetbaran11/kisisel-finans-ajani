"""Komut satırı arayüzü — sunum katmanı.

Bu katman İŞ KURALI İÇERMEZ: argümanı okur, kullanım durumunu çağırır,
sonucu biçimlendirir.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.uygulama.kullanim_durumlari.butce_raporu_uret import (
    DonemHatasi,
    donemi_coz,
)
from finans_ajani.arayuz.izleyici.klasor_izleyici import KlasorIzleyici
from finans_ajani.kurulum.profil import (
    ProfilHatasi,
    profil_konteyneri,
    profil_listele,
    profil_olustur,
    profil_sil,
    profil_yukle,
)
from finans_ajani.kurulum.konteyner import (
    VARSAYILAN_KURALLAR,
    VARSAYILAN_VERITABANI,
    VARSAYILAN_MODEL,
    Dizilim,
    IstemciTuru,
    konteyner_kur,
)
from finans_ajani.uygulama.komutlar.kategori_duzelt import (
    KategoriDuzeltKomutu,
)
from finans_ajani.uygulama.komutlar.komut import KomutHatasi
from finans_ajani.uygulama.kullanim_durumlari.ekstreyi_ice_aktar import (
    IceAktarmaDurumu,
)

_SIMGE = {
    IceAktarmaDurumu.TAMAMLANDI: "[+]",
    IceAktarmaDurumu.ATLANDI: "[=]",
    IceAktarmaDurumu.KARANTINA: "[!]",
    IceAktarmaDurumu.ELLE_MUDAHALE: "[?]",
    IceAktarmaDurumu.MUTABAKAT_GEREKLI: "[~]",
}


def kurus_bicimle(kurus: int) -> str:
    """İşaretli kuruşu TL metnine çevirir.

    NEDEN elle işaret: Python'da -78213 // 100 == -783'tür (tabana yuvarlama),
    -782 değil. Doğrudan bölme, eksi farkları bir kuruş birim yanlış gösterir.
    """
    isaret = "-" if kurus < 0 else ""
    mutlak = abs(kurus)
    return f"{isaret}{mutlak // 100},{mutlak % 100:02d}"


def _ayristirici() -> argparse.ArgumentParser:
    ayristirici = argparse.ArgumentParser(
        prog="finans", description="Kişisel Finans Otomasyon Ajanı"
    )
    ayristirici.add_argument(
        "--veritabani", type=Path, default=VARSAYILAN_VERITABANI
    )
    ayristirici.add_argument(
        "--profil",
        metavar="AD",
        help="Bu profilin veritabanıyla çalış (veri/profiller/<AD>/)",
    )
    altlar = ayristirici.add_subparsers(dest="komut", required=True)

    ia = altlar.add_parser("iceaktar", help="Ekstre dosyasını içe aktarır")
    ia.add_argument("dosyalar", nargs="+", type=Path)
    ia.add_argument(
        "--hesap", required=True,
        help="Hesap kimliği. Doğal anahtarın parçasıdır; tahmin edilmez.",
    )
    ia.add_argument(
        "--zorla", action="store_true",
        help="TAMAMLANDI/KARANTINA durumundaki dosyayı yeniden işler.",
    )

    ls = altlar.add_parser("listele", help="Kayıtlı işlemleri listeler")
    ls.add_argument("--adet", type=int, default=20)
    ls.add_argument(
        "--siniflandirilmamis", action="store_true",
        help="Yalnızca kategorisi olmayanları gösterir",
    )

    sn = altlar.add_parser(
        "siniflandir", help="İşlemleri sınıflandırır (İster 1)"
    )
    sn.add_argument("--hesap")
    sn.add_argument(
        "--dizilim", choices=[d.value for d in Dizilim], default=Dizilim.KURAL.value,
        help="Hangi sınıflandırıcı dizilimi takılsın (use-case bunu bilmez)",
    )
    sn.add_argument(
        "--istemci", choices=[t.value for t in IstemciTuru],
        default=IstemciTuru.OLLAMA.value,
        help="LLM istemcisi: ollama (gerçek), sahte (ağsız), kaotik (bozuk)",
    )
    sn.add_argument("--model", default=None, help="Ollama model adı")

    dz = altlar.add_parser(
        "duzelt", help="Bir işlemin kategorisini elle düzeltir (Command)"
    )
    dz.add_argument(
        "islem_anahtari",
        help="Tam anahtar veya listede görünen kısa önek",
    )
    dz.add_argument(
        "kategori", choices=[k.value for k in KategoriKodu]
    )

    altlar.add_parser("geri-al", help="Son düzeltmeyi geri alır")
    altlar.add_parser("yinele", help="Geri alınan düzeltmeyi yineler")
    gc = altlar.add_parser("gecmis", help="Komut geçmişini gösterir")
    gc.add_argument("--adet", type=int, default=10)

    rp = altlar.add_parser("rapor", help="Dönem raporu ve bütçe durumu")
    rp.add_argument(
        "--donem",
        default="bu-ay",
        help="2026-03 | 2026-H12 | bu-ay | bu-hafta (varsayılan: bu-ay)",
    )
    rp.add_argument("--hesap", default=None, help="Yalnızca bu hesap")
    rp.add_argument(
        "--pdf",
        default=None,
        metavar="DOSYA",
        help="Raporu ayrıca bu dosyaya PDF olarak yazar",
    )
    altlar.add_parser("butce", help="Tanımlı bütçe kalemlerini gösterir")
    iz = altlar.add_parser(
        "izle", help="Klasörü izler, yeni ekstreyi otomatik işler"
    )
    iz.add_argument("klasor", help="İzlenecek klasör")
    iz.add_argument(
        "--aralik", type=float, default=1.0, help="Tarama aralığı (sn)"
    )
    iz.add_argument(
        "--durulma",
        type=float,
        default=2.0,
        help="Dosya bu süre boyunca değişmezse hazır sayılır (sn)",
    )
    iz.add_argument(
        "--tur", type=int, default=0, help="Kaç tur taransın (0 = sonsuz)"
    )
    iz.add_argument(
        "--bastan",
        action="store_true",
        help="Klasörde hâlihazırda olan dosyaları da işle",
    )
    # "bicimler": EKSTRE BİÇİMLERİNİ listeler. Eski adı "profiller"di;
    # kişi profilleri eklenince "profil" ile "profiller" yan yana
    # okunamaz hâle geldi. Eski ad takma ad olarak korunuyor.
    altlar.add_parser("bicimler", help="Tanınan ekstre biçimlerini gösterir")
    altlar.add_parser("profiller", help=argparse.SUPPRESS)
    altlar.add_parser("kurallar", help="Yüklü sınıflandırma kurallarını gösterir")

    pr = altlar.add_parser("profil", help="Kişi profillerini yönetir")
    pralt = pr.add_subparsers(dest="altkomut", required=True)
    pro = pralt.add_parser("olustur", help="Yeni profil oluşturur")
    pro.add_argument("ad")
    pro.add_argument(
        "--klasor", type=Path, default=None,
        help="İzlenecek klasör (varsayılan: profilin içinde gelen/)",
    )
    pralt.add_parser("listele", help="Profilleri listeler")
    prg = pralt.add_parser("goster", help="Bir profilin ayrıntısı")
    prg.add_argument("ad")
    prs = pralt.add_parser("sil", help="Profili ve BÜTÜN verisini siler")
    prs.add_argument("ad")
    prs.add_argument(
        "--onayla", action="store_true",
        help="Gerekli: silme geri alınamaz",
    )

    an = altlar.add_parser(
        "analiz-et",
        help="Profilin klasöründeki ekstreleri işler ve raporlar",
    )
    an.add_argument("ad", help="Profil adı")
    an.add_argument("--hesap", default="ev")
    an.add_argument("--donem", default=None, help="YYYY-AA")
    return ayristirici


def _ice_aktar(konteyner, argumanlar) -> int:
    hatali = 0
    for dosya in argumanlar.dosyalar:
        if not dosya.exists():
            print(f"[!] {dosya}: dosya bulunamadı")
            hatali += 1
            continue
        sonuc = konteyner.ice_aktar.calistir(
            dosya, argumanlar.hesap, zorla=argumanlar.zorla
        )
        simge = _SIMGE[sonuc.durum]
        print(
            f"{simge} {sonuc.dosya}  profil={sonuc.profil or '-'}  "
            f"okunan={sonuc.okunan}  eklenen={sonuc.eklenen}  "
            f"atlanan(ref={sonuc.atlanan_ref}, grup={sonuc.atlanan_grup})"
        )
        if sonuc.mesaj:
            print(f"      {sonuc.mesaj}")
        if sonuc.durum is IceAktarmaDurumu.MUTABAKAT_GEREKLI:
            print(
                f"      Dönem mutabakatı tutmuyor: fark "
                f"{kurus_bicimle(sonuc.mutabakat_farki_kurus)} TL. "
                "Hiçbir satır silinmedi."
            )
        if not sonuc.basarili:
            hatali += 1
    return 1 if hatali else 0


def _listele(konteyner, argumanlar) -> int:
    if argumanlar.siniflandirilmamis:
        islemler = konteyner.islem_deposu.siniflandirilmamislar()
        baslik = "Sınıflandırılmamış"
    else:
        islemler = konteyner.islem_deposu.tumu()
        baslik = "Toplam"
    print(f"{baslik} {len(islemler)} işlem. İlk {argumanlar.adet}:")
    print(
        f"{'ANAHTAR':<10} {'TARIH':<11} {'TUTAR':>12} {'KATEGORI':<9} "
        f"{'KAYNAK':<10} AÇIKLAMA"
    )
    for islem in islemler[: argumanlar.adet]:
        aciklama = (islem.aciklama or "(boş)")[:34]
        kategori = islem.kategori.value if islem.kategori else "-"
        kaynak = islem.kategori_kaynagi or "-"
        print(
            f"{islem.islem_anahtari[:8]:<10} {islem.tarih.isoformat():<11} "
            f"{str(islem.tutar):>12} {kategori:<9} {kaynak:<10} {aciklama}"
        )
    return 0


def _siniflandir(konteyner, argumanlar) -> int:
    print(f"Takılı sınıflandırıcı: {konteyner.siniflandir.siniflandirici_adi}")
    ozet = konteyner.siniflandir.calistir(argumanlar.hesap)
    print(
        f"  aday={ozet.aday}  sınıflandırılan={ozet.siniflandirilan}  "
        f"karar verilemeyen={ozet.karar_verilemeyen}  hatalı={ozet.hatali}"
    )
    if ozet.siniflandirilan:
        print(f"  ortalama güven: {ozet.ortalama_guven:.2f}")
    if ozet.kaynak_dagilimi:
        dagilim = ", ".join(
            f"{k}={v}" for k, v in sorted(ozet.kaynak_dagilimi.items())
        )
        print(f"  kaynak dağılımı: {dagilim}")
    if ozet.kategori_dagilimi:
        print("  kategoriler:")
        for kategori, adet in ozet.kategori_dagilimi.most_common():
            print(f"    {kategori:<10} {adet}")
    for hata in ozet.hatalar:
        print(f"  [!] {hata}")
    return 0


def _anahtar_coz(konteyner, onek: str) -> str | None:
    """Kullanıcının yazdığı kısa öneki tam anahtara çevirir."""
    if konteyner.islem_deposu.bul(onek) is not None:
        return onek
    adaylar = konteyner.islem_deposu.onek_ile_bul(onek)
    if not adaylar:
        print(f"[!] '{onek}' önekiyle işlem bulunamadı.")
        return None
    if len(adaylar) > 1:
        print(f"[!] '{onek}' öneki {len(adaylar)} işleme uyuyor; daha uzun yazın:")
        for islem in adaylar:
            print(f"      {islem.islem_anahtari[:16]}  {islem.aciklama[:40]}")
        return None
    return adaylar[0].islem_anahtari


def _duzelt(konteyner, argumanlar) -> int:
    anahtar = _anahtar_coz(konteyner, argumanlar.islem_anahtari)
    if anahtar is None:
        return 1
    komut = KategoriDuzeltKomutu(
        depo=konteyner.islem_deposu,
        islem_anahtari=anahtar,
        yeni_kategori=KategoriKodu(argumanlar.kategori),
    )
    try:
        with konteyner.transaction():
            konteyner.gecmis.yap(komut)
    except KomutHatasi as hata:
        print(f"[!] {hata}")
        return 1
    print(f"[+] {komut.aciklama}")
    print(f"    geçmiş durumu: {konteyner.gecmis.durum.value}")
    return 0


def _geri_al(konteyner, _argumanlar) -> int:
    try:
        with konteyner.transaction():
            aciklama = konteyner.gecmis.geri_al()
    except KomutHatasi as hata:
        print(f"[!] {hata}")
        return 1
    print(f"[<] geri alındı: {aciklama}")
    print(f"    geçmiş durumu: {konteyner.gecmis.durum.value}")
    return 0


def _yinele(konteyner, _argumanlar) -> int:
    try:
        with konteyner.transaction():
            aciklama = konteyner.gecmis.yinele()
    except KomutHatasi as hata:
        print(f"[!] {hata}")
        return 1
    print(f"[>] yinelendi: {aciklama}")
    print(f"    geçmiş durumu: {konteyner.gecmis.durum.value}")
    return 0


def _gecmis(konteyner, argumanlar) -> int:
    kayitlar = konteyner.gecmis.kayitlar(argumanlar.adet)
    print(f"Geçmiş durumu: {konteyner.gecmis.durum.value}")
    if not kayitlar:
        print("  (kayıt yok)")
        return 0
    print(f"{'ID':>4}  {'DURUM':<12} {'HEDEF':<10} DEĞİŞİM")
    for k in kayitlar:
        onceki = k["onceki"].get("kategori") or "(yok)"
        yeni = k["yeni"].get("kategori")
        print(
            f"{k['kayit_id']:>4}  {k['durum']:<12} {k['hedef'][:8]:<10} "
            f"{onceki} -> {yeni}"
        )
    return 0


def _kurallar(konteyner, _argumanlar) -> int:
    for satir in konteyner.kural_dokumu():
        print(satir)
    return 0



def _cubuk(oran: float, genislik: int = 20) -> str:
    """Oranı görsel çubuğa çevirir. Aşım ayrı işaretle gösterilir."""
    dolu = min(int(round(oran * genislik)), genislik)
    gosterge = "#" * dolu + "." * (genislik - dolu)
    return f"[{gosterge}]" + ("!" if oran > 1.0 else " ")


def _rapor_satirlari(konteyner, rapor, donem) -> list[str]:
    """Rapor metnini satır listesi olarak kurar.

    Ekrana basmak ve PDF'e yazmak AYNI satırları kullanır. Biçim iki
    ayrı yerde yazılsaydı biri değiştiğinde öteki unutulur, PDF sessizce
    eski görünümü basmaya devam ederdi.
    """
    satirlar = [f"DÖNEM RAPORU — {donem}"]
    if rapor.hesap_id:
        satirlar.append(f"Hesap: {rapor.hesap_id}")
    satirlar.append(f"{rapor.islem_sayisi} işlem")
    satirlar.append("")

    if not rapor.islem_sayisi:
        satirlar.append("  Bu dönemde işlem yok.")
        return satirlar

    satirlar.append(f"{'KATEGORİ':<12} {'TUTAR':>12} {'ADET':>5}  PAY")
    satirlar.append("-" * 52)
    for satir in rapor.kategoriler:
        pay = satir.toplam.kurus / rapor.gider.kurus if rapor.gider.kurus else 0
        satirlar.append(
            f"{satir.ad:<12} {str(satir.toplam):>12} {satir.adet:>5}  "
            f"{pay:>5.0%}"
        )
    satirlar.append("-" * 52)
    satirlar.append(f"{'GİDER':<12} {str(rapor.gider):>12}")
    satirlar.append(f"{'GELİR':<12} {str(rapor.gelir):>12}")
    satirlar.append(f"{'NET':<12} {kurus_bicimle(rapor.net_kurus):>12}")

    # Raporun kendi dürüstlük bölümü: bilmediğini ayrı söyler.
    if rapor.bilinmeyen_adet:
        satirlar.append("")
        satirlar.append(
            f"[!] {rapor.bilinmeyen_adet} işlem sınıflandırılmamış "
            f"({rapor.bilinmeyen_gider}). Yukarıdaki dağılıma DAHİL DEĞİL; "
            f"giderin {rapor.kapsam:.0%}'i sınıflandırılmış."
        )
        satirlar.append("    'siniflandir' komutu bu oranı yükseltir.")
    if rapor.kendi_transferi_adet:
        satirlar.append("")
        satirlar.append(
            f"[i] {rapor.kendi_transferi_adet} işlem kendi hesabınıza "
            f"transfer ({rapor.kendi_transferi}); giderden ÇIKARILDI."
        )
    elif not konteyner.profil_var_mi:
        satirlar.append("")
        satirlar.append(
            "[i] veri/profil.json yok: kendi hesaplarınız arasındaki "
            "transferler gider sayılıyor olabilir."
        )
        satirlar.append(
            "    Örnek için veri/ornek-profil.json dosyasına bakın."
        )

    if not rapor.butceler:
        satirlar.append("")
        satirlar.append(f"{donem.tur} dönem için tanımlı bütçe kalemi yok.")
        return satirlar

    satirlar.append("")
    satirlar.append(f"BÜTÇE ({donem.tur})")
    satirlar.append("-" * 72)
    for durum in rapor.butceler:
        satirlar.append(
            f"{durum.kalem.ad:<30} {str(durum.harcanan):>11} / "
            f"{str(durum.limit):>11} {_cubuk(durum.oran)} "
            f"{durum.seviye}"
        )
    asilan = rapor.asilan_butceler
    if asilan:
        satirlar.append("")
        satirlar.append(f"[!] {len(asilan)} bütçe aşıldı:")
        for durum in asilan:
            satirlar.append(
                f"    {durum.kalem.ad}: "
                f"{kurus_bicimle(durum.kalan_kurus)} TL"
            )
    return satirlar


def _rapor(konteyner, argumanlar) -> int:
    donem = donemi_coz(argumanlar.donem, konteyner.bugun())
    rapor = konteyner.butce_raporu.calistir(donem, argumanlar.hesap)
    satirlar = _rapor_satirlari(konteyner, rapor, donem)

    print()
    for satir in satirlar:
        print(satir)

    hedef = getattr(argumanlar, "pdf", None)
    if hedef:
        yol = Path(hedef)
        if yol.parent.name or yol.parent.is_absolute():
            yol.parent.mkdir(parents=True, exist_ok=True)
        # Somut PDF kodu DEĞİL, port çağrılır: gerçeklemeyi
        # bileşim kökü takar (bkz. uygulama/portlar/rapor_yazari.py).
        yazar = konteyner.rapor_yazari
        yol.write_bytes(yazar.yaz(satirlar, f"Dönem raporu {donem}"))
        print(f"\nPDF yazıldı: {yol}")
    return 0


def _butce(konteyner, _argumanlar) -> int:
    """Tanımlı bütçe kalemlerini ve kapsamlarını döker."""
    kalemler = konteyner.butce_raporu._kalemler
    if not kalemler:
        print("Tanımlı bütçe kalemi yok (veri/butce.json).")
        return 0
    print(f"{len(kalemler)} bütçe kalemi:")
    for kalem in kalemler:
        print(f"  {kalem.ad}  [{kalem.tur}]  limit {kalem.limit}")
        print(f"      kapsam: {kalem.kapsam.metin()}")
    return 0



def _izle(konteyner, argumanlar) -> int:
    """Klasörü izler; yeni ekstre gelince hattı çalıştırır (Observer)."""
    klasor = Path(argumanlar.klasor)
    if not klasor.is_dir():
        print(f"[!] klasör yok: {klasor}")
        return 2

    izleyici = KlasorIzleyici(
        klasor, konteyner.saat, durulma_sn=argumanlar.durulma
    )
    izleyici.abone_ol(konteyner.ajan)
    izleyici.abone_ol(_EkranaYazan())

    if not argumanlar.bastan:
        atlanan = izleyici.bilinen_dosyalari_isaretle()
        if atlanan:
            print(f"[i] {atlanan} mevcut dosya atlandı (--bastan ile işleyin)")

    print(
        f"İzleniyor: {klasor}  (her {argumanlar.aralik}sn, "
        f"durulma {argumanlar.durulma}sn) — durdurmak için Ctrl-C"
    )
    turlar = 0
    try:
        while argumanlar.tur == 0 or turlar < argumanlar.tur:
            izleyici.tara()
            turlar += 1
            if argumanlar.tur and turlar >= argumanlar.tur:
                break
            time.sleep(argumanlar.aralik)
    except KeyboardInterrupt:
        print("\nDurduruldu.")
    sonuclar = konteyner.ajan.gecmis.sonuclar
    print(f"{turlar} tur tarandı, {len(sonuclar)} dosya işlendi.")
    _hat_gecmisini_yaz(sonuclar)
    return 0


def _profil_komutu(argumanlar) -> int:
    """Profil YÖNETİMİ — konteyner kurmadan çalışır.

    Hangi veritabanıyla çalışılacağına karar veren komut budur; o karar
    verilmeden konteyner kurmak tavuk-yumurta olurdu.
    """
    alt = argumanlar.altkomut
    if alt == "listele":
        adlar = profil_listele()
        if not adlar:
            print("Hiç profil yok. 'profil olustur <ad>' ile başlayın.")
            return 0
        print(f"{len(adlar)} profil:")
        for ad in adlar:
            print("  " + profil_yukle(ad).ozet())
        return 0

    if alt == "olustur":
        profil = profil_olustur(argumanlar.ad, argumanlar.klasor)
        print(f"[+] profil oluşturuldu: {profil.ad}")
        print(f"    klasör      : {profil.izlenen_klasor}")
        print(f"    veritabanı  : {profil.veritabani}")
        print(f"    profil dosyası: {profil.profil_dosyasi}")
        print("    Kendi IBAN'larınızı profil dosyasına yazarsanız "
              "kendi-hesabına transferler giderden ayıklanır.")
        return 0

    if alt == "goster":
        profil = profil_yukle(argumanlar.ad)
        print(f"Profil: {profil.ad}")
        print(f"  klasör     : {profil.izlenen_klasor}")
        print(f"  veritabanı : {profil.veritabani}")
        # IBAN ve ad BASILMAZ; yalnızca tanımlı olup olmadığı söylenir.
        print(f"  kendi IBAN sayısı : {len(profil.kendi_ibanlarim)}")
        print(f"  hesap sahibi adı  : {'tanımlı' if profil.hesap_sahibi else 'yok'}")
        return 0

    if alt == "sil":
        if not argumanlar.onayla:
            print(f"[!] '{argumanlar.ad}' profilinin BÜTÜN verisi silinecek "
                  "ve bu geri alınamaz.")
            print("    Onaylıyorsanız: profil sil "
                  f"{argumanlar.ad} --onayla")
            return 2
        kok = profil_sil(argumanlar.ad)
        print(f"[+] silindi: {kok}")
        return 0
    return 2


def _analiz_et(konteyner, argumanlar) -> int:
    """Profilin klasöründeki ekstreleri işler, sonra raporlar (Facade)."""
    profil = profil_yukle(argumanlar.ad)
    klasor = profil.izlenen_klasor
    if not klasor.is_dir():
        print(f"[!] klasör yok: {klasor}")
        return 2

    dosyalar = sorted(
        y for y in klasor.iterdir()
        if y.is_file() and y.suffix.lower() in (".csv", ".pdf")
    )
    if not dosyalar:
        print(f"[i] {klasor} içinde ekstre yok (.csv / .pdf).")
        return 0

    print(f"Profil: {profil.ad} — {len(dosyalar)} dosya")
    for yol in dosyalar:
        konteyner.ajan.dosyayi_isle(yol, hesap_id=argumanlar.hesap)
    _hat_gecmisini_yaz(konteyner.ajan.gecmis.sonuclar)
    return 0


def _hat_gecmisini_yaz(sonuclar) -> None:
    """İzleme bitince her dosyanın hattan geçişini özetler.

    ADR-0011 program içi Observer'ın bedelini "akışı uçtan uca izlemek
    zorlaşır" diye yazıyor ve bunu HatGecmisi'nin hafiflettiğini söylüyor.
    Geçmiş toplanıp hiç gösterilmezse o hafifletme yalnızca belgede kalır:
    kullanıcı dosyanın GELDİĞİNİ görür, ne olduğunu göremez.
    """
    if not sonuclar:
        return
    print("\nHat geçmişi:")
    for sonuc in sonuclar:
        isaret = "+" if sonuc.basarili else "!"
        print(f"  [{isaret}] {sonuc.dosya}")

        ice = sonuc.ice_aktarma
        if ice is not None:
            print(
                f"      içe aktarma [{ice.profil or '?'}]: "
                f"okunan {ice.okunan}, eklenen {ice.eklenen}, "
                f"atlanan {ice.atlanan_ref + ice.atlanan_grup} "
                f"({ice.durum.name})"
            )
        if sonuc.mesaj:
            print(f"      {sonuc.mesaj}")

        ozet = sonuc.siniflandirma
        if ozet is not None and ozet.aday:
            print(
                f"      sınıflandırma: {ozet.aday} aday → "
                f"{ozet.siniflandirilan} karar"
                + (f", {ozet.karar_verilemeyen} karar yok"
                   if ozet.karar_verilemeyen else "")
            )
            # Dağılım adaylarIN TAMAMI üzerindendir, karar verilenler
            # üzerinden değil: hangi halkanın devrettiği de bilgidir.
            dagilim = ", ".join(
                f"{kaynak} {adet}"
                for kaynak, adet in sorted(ozet.kaynak_dagilimi.items())
            )
            if dagilim:
                print(f"      kaynaklar: {dagilim}")

        rapor = sonuc.rapor
        if rapor is not None:
            asan = [d for d in rapor.butceler if d.asildi_mi]
            print(
                f"      rapor {rapor.donem.etiket}: "
                f"gider {rapor.gider}, {len(asan)} bütçe aşıldı"
            )
            for durum in asan:
                print(f"        ! {durum.kalem.ad}: "
                      f"{durum.harcanan} / {durum.kalem.limit}")


class _EkranaYazan:
    """İkinci bir gözlemci: aynı olayı ekrana yazar.

    Varlık sebebi gösterimdir — Observer'ın kazancı, yeni bir davranış
    eklemek için ne izleyicinin ne ajanın değişmesidir.
    """

    def dosya_hazir(self, olay) -> None:
        print(f"  [{olay.tur}] {olay.yol.name} ({olay.boyut} bayt)")

    def hata_oldu(self, olay, hata) -> None:
        print(f"  [!] {olay.yol.name}: {hata}")


def _ciktiyi_utf8_yap() -> None:
    """Windows konsolu varsayılan olarak cp1254 kullanır ve Türkçe çıktıda
    UnicodeEncodeError atar. Sunum sırasında çökmemek için akış UTF-8'e alınır.
    """
    for akis in (sys.stdout, sys.stderr):
        try:
            akis.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError):
            pass


def _hangi_profil(argumanlar) -> str | None:
    """Hangi profille çalışılacak?

    `analiz-et <ad>` profil adını KONUM olarak alır (kullanıcının beklediği
    yazım bu); diğer komutlar `--profil <ad>` bayrağıyla. İkisi de yoksa
    profilsiz kip: bugünkü tekil veritabanı. Geriye uyumluluk böyle korunur.
    """
    if getattr(argumanlar, "komut", None) == "analiz-et":
        return argumanlar.ad
    return getattr(argumanlar, "profil", None)


def _konteyner_coz(argumanlar):
    ortak = dict(
        dizilim=Dizilim(getattr(argumanlar, "dizilim", Dizilim.KURAL.value)),
        kurallar=VARSAYILAN_KURALLAR,
        istemci_turu=IstemciTuru(
            getattr(argumanlar, "istemci", IstemciTuru.OLLAMA.value)
        ),
        model=getattr(argumanlar, "model", None) or VARSAYILAN_MODEL,
    )
    ad = _hangi_profil(argumanlar)
    if ad:
        return profil_konteyneri(ad, **ortak)
    return konteyner_kur(argumanlar.veritabani, **ortak)


def main(argv: list[str] | None = None) -> int:
    _ciktiyi_utf8_yap()
    argumanlar = _ayristirici().parse_args(argv)

    # Profil yönetimi veritabanı açmaz: hangi veritabanıyla çalışılacağına
    # karar veren komut zaten budur.
    if argumanlar.komut == "profil":
        try:
            return _profil_komutu(argumanlar)
        except ProfilHatasi as hata:
            print(f"[!] {hata}")
            return 2

    try:
        konteyner = _konteyner_coz(argumanlar)
    except (NotImplementedError, ValueError, ProfilHatasi) as hata:
        print(f"[!] {hata}")
        return 2

    isleyiciler = {
        "iceaktar": _ice_aktar,
        "listele": _listele,
        "siniflandir": _siniflandir,
        "duzelt": _duzelt,
        "geri-al": _geri_al,
        "yinele": _yinele,
        "gecmis": _gecmis,
        "kurallar": _kurallar,
        "rapor": _rapor,
        "butce": _butce,
        "izle": _izle,
        "analiz-et": _analiz_et,
    }
    try:
        if argumanlar.komut in ("bicimler", "profiller"):
            for profil in konteyner.secici.profiller:
                print(f"  {profil}")
            return 0
        isleyici = isleyiciler.get(argumanlar.komut)
        if isleyici is None:
            return 2
        try:
            return isleyici(konteyner, argumanlar)
        except (ProfilHatasi, DonemHatasi) as hata:
            # Kullanıcı hatası: tek satır ileti, yığın izi YOK.
            print(f"[!] {hata}")
            return 2
    finally:
        konteyner.kapat()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
