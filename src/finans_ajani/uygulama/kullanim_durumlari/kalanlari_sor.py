"""KalanlariModeleSor — kuralların çözemediğini modele SORAN adım.

`IslemleriSiniflandir`den üç farkı vardır, üçü de modelin YAVAŞ olmasından:

  * İşlem değil İŞYERİ sorulur: 40 kez gidilen kafe tek soru eder.
  * Her cevap hemen yazılır; yarıda kesilen koşu yaptığını kaybetmez.
  * İlerleme duyurulur (Observer); kullanıcı yüzdeyi görür.

Koşu sürerken kullanıcı bir işlemi elle düzeltebilir. Bu yüzden yazmadan
önce işleme yeniden bakılır: insan kararının üzerine YAZILMAZ.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from finans_ajani.alan.deger_nesneleri.guven_skoru import GuvenSkoru
from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.deger_nesneleri.normalizasyon import isyeri_anahtari
from finans_ajani.alan.varliklar.islem import Islem
from finans_ajani.uygulama.kullanim_durumlari.butce_raporu_uret import (
    HARCAMA_DISI,
)
from finans_ajani.uygulama.kullanim_durumlari.islemleri_siniflandir import (
    istek_kur,
)
from finans_ajani.uygulama.portlar.islem_deposu import IslemDeposu
from finans_ajani.uygulama.portlar.llm_istemcisi import (
    LlmYanitHatasi,
    LlmZamanAsimiHatasi,
)
from finans_ajani.uygulama.portlar.siniflandirici import (
    Siniflandirici,
    SiniflandiriciErisimHatasi,
    SiniflandirmaHatasi,
)

GUVEN_ESIGI = 0.5
ART_ARDA_HATA_SINIRI = 3
# GELIR ve TRANSFER gider toplamına girmez. Modelin yanlış bir tahmini
# harcamayı rapordan SİLERDİ (denemede bir AVM'ye TRANSFER dedi); bu iki
# kararı yalnızca kurallar ve kullanıcı verebilir. KIRA da öyle: gerçek kira
# ödemesinde bu sözcük zaten yazar, modelin "kira" demesi hep tahmindir.
_GIDER_SOZLUGU = tuple(
    k for k in KategoriKodu.tum_kodlar() if k not in HARCAMA_DISI | {KategoriKodu.KIRA})


@dataclass(frozen=True, slots=True)
class SormaOzeti:
    isyeri: int             # sorulacak farklı işyeri
    sorulan: int = 0
    siniflandirilan: int = 0
    modele_ulasilamadi: bool = False


class KalanlariModeleSor:
    def __init__(
        self, model: Siniflandirici, depo: IslemDeposu, transaction
    ) -> None:
        self._model = model
        self._depo = depo
        self._transaction = transaction

    def calistir(
        self,
        ekstre_ozeti: str | None = None,
        ilerleme: Callable[[SormaOzeti], None] = lambda _: None,
    ) -> SormaOzeti:
        """`ekstre_ozeti` verilirse yalnız o belgedeki işyerleri sorulur."""
        gruplar = self._grupla(ekstre_ozeti)
        ozet = SormaOzeti(len(gruplar))
        ilerleme(ozet)
        sorulan = siniflandirilan = art_arda = 0
        for grup in gruplar:
            try:
                kategori, guven = self.sor(grup[0])
                art_arda = 0
            except SiniflandirmaHatasi as hata:
                art_arda += 1
                # Bağlantı yoksa sıradakileri denemek yalnızca bekletir.
                kopuk = (isinstance(hata, SiniflandiriciErisimHatasi)
                         and not isinstance(hata, LlmZamanAsimiHatasi))
                if kopuk or art_arda >= ART_ARDA_HATA_SINIRI:
                    ozet = SormaOzeti(
                        len(gruplar), sorulan, siniflandirilan, True)
                    ilerleme(ozet)
                    return ozet
            else:
                siniflandirilan += self._yaz(grup, kategori, guven)
            sorulan += 1
            ozet = SormaOzeti(len(gruplar), sorulan, siniflandirilan)
            ilerleme(ozet)
        return ozet

    def _grupla(self, ekstre_ozeti: str | None) -> list[list[Islem]]:
        gruplar: dict[tuple, list[Islem]] = {}
        for islem in self._depo.siniflandirilmamislar():
            anahtar = (isyeri_anahtari(islem.aciklama), islem.yon)
            gruplar.setdefault(anahtar, []).append(islem)
        secilen = [
            g for g in gruplar.values()
            if ekstre_ozeti is None
            or any(i.kaynak_ekstre_ozeti == ekstre_ozeti for i in g)
        ]
        # Çok işlemli işyeri önce: analiz en hızlı böyle anlam kazanır.
        return sorted(secilen, key=len, reverse=True)

    def sor(self, islem: Islem):
        """Tek işyerini sorar; emin olunmayan cevap DIGER olur."""
        sozluk = _GIDER_SOZLUGU if islem.yon is IslemYonu.BORC else ()
        try:
            sonuc = self._model.siniflandir(istek_kur(islem, sozluk))
        except LlmYanitHatasi:
            # Model cevap verdi ama sözlükte olmayan bir şey söyledi
            # ("KOZMETIK"): bizim sözlüğümüzde bunun adı DIGER'dir.
            return KategoriKodu.DIGER, GuvenSkoru.yok()
        if sonuc.karar_verildi and float(sonuc.guven) >= GUVEN_ESIGI:
            return sonuc.kategori, sonuc.guven
        return KategoriKodu.DIGER, sonuc.guven

    def _yaz(self, grup: list[Islem], kategori, guven) -> int:
        yazilan = 0
        with self._transaction():
            for islem in grup:
                guncel = self._depo.bul(islem.islem_anahtari)
                if guncel is None or guncel.kategori is not None:
                    continue
                self._depo.kategori_guncelle(
                    islem.islem_anahtari, kategori, guven, "LLM")
                yazilan += 1
        return yazilan
