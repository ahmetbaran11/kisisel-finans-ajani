"""KomutGecmisi — geri alma / yineleme yığını.

PROTOKOL DURUMLARI (A9'da durum diyagramı olarak çizilecek):

    BOS ──yap──> GERI_ALINABILIR ──geri_al──> YINELENEBILIR
                       ▲                            │
                       └──────── yinele ────────────┘
                       │
                       └──yap──> (yineleme yığını TEMİZLENİR)

Son kural, geri alma yığınlarının klasik kuralıdır: geri aldıktan sonra YENİ
bir komut yapılırsa, ileri gidilecek dal kopar. Aksi hâlde birbiriyle
çelişen iki tarih ortaya çıkardı.
"""
from __future__ import annotations

from enum import Enum

from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.uygulama.komutlar.kategori_duzelt import KategoriDuzeltKomutu
from finans_ajani.uygulama.komutlar.komut import (
    KayitDurumu,
    Komut,
    KomutHatasi,
)


class GecmisDurumu(Enum):
    BOS = "BOS"
    GERI_ALINABILIR = "GERI_ALINABILIR"
    YINELENEBILIR = "YINELENEBILIR"
    HER_IKISI = "HER_IKISI"


class KomutGecmisi:
    def __init__(self, gunluk, depo, saat) -> None:
        self._gunluk = gunluk
        self._depo = depo
        self._saat = saat

    # --- durum ---------------------------------------------------------
    @property
    def durum(self) -> GecmisDurumu:
        geri = self._gunluk.son_uygulanan() is not None
        ileri = self._gunluk.son_geri_alinan() is not None
        if geri and ileri:
            return GecmisDurumu.HER_IKISI
        if geri:
            return GecmisDurumu.GERI_ALINABILIR
        if ileri:
            return GecmisDurumu.YINELENEBILIR
        return GecmisDurumu.BOS

    @property
    def geri_alinacak_hedef(self) -> str:
        """Sıradaki geri almanın değiştireceği işlem; yoksa boş metin."""
        kayit = self._gunluk.son_uygulanan()
        return kayit["hedef"] if kayit else ""

    # --- geçişler ------------------------------------------------------
    def yap(self, komut: Komut) -> None:
        komut.calistir()
        # Yeni bir komut, geri alınmış dalı geçersiz kılar.
        self._gunluk.yineleme_dalini_kes()
        self._gunluk.ekle(
            tur=komut.tur,
            hedef=komut.hedef,
            onceki=komut.onceki_durum(),
            yeni=komut.yeni_durum(),
            zaman=self._saat.simdi(),
        )

    def geri_al(self) -> str:
        kayit = self._gunluk.son_uygulanan()
        if kayit is None:
            raise KomutHatasi("Geri alınacak komut yok.")
        komut = self._komut_kur(kayit)
        komut.geri_al()
        self._gunluk.durum_degistir(kayit["kayit_id"], KayitDurumu.GERI_ALINDI)
        return komut.aciklama

    def yinele(self) -> str:
        kayit = self._gunluk.son_geri_alinan()
        if kayit is None:
            raise KomutHatasi("Yinelenecek komut yok.")
        komut = self._komut_kur(kayit)
        komut.calistir()
        self._gunluk.durum_degistir(kayit["kayit_id"], KayitDurumu.UYGULANDI)
        return komut.aciklama

    def kayitlar(self, adet: int = 20) -> list[dict]:
        return self._gunluk.kayitlar(adet)

    # --- yeniden kurma -------------------------------------------------
    def _komut_kur(self, kayit: dict) -> Komut:
        """Günlük kaydından komut nesnesini yeniden kurar.

        Komut türü sayısı arttığında burası bir kayıt defterine dönüşür.
        Şimdilik tek tür var; erken soyutlama yapılmadı (h7: yanlış yerdeki
        kalıp bir anti-kalıptır).
        """
        if kayit["tur"] != "kategori_duzelt":
            raise KomutHatasi(f"Bilinmeyen komut türü: {kayit['tur']}")
        return KategoriDuzeltKomutu(
            depo=self._depo,
            islem_anahtari=kayit["hedef"],
            yeni_kategori=KategoriKodu(kayit["yeni"]["kategori"]),
            onceki=kayit["onceki"],
        )
