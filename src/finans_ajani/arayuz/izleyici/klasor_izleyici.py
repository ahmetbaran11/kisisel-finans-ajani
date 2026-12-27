"""KlasorIzleyici — Observer öznesi (İster 3, hattın 1. adımı).

NEDEN YOKLAMA (polling) VE NEDEN BU KADAR BASİT: işletim sistemi dosya
olayları (ReadDirectoryChangesW / inotify) platforma bağlıdır ve harici
bağımlılık ister. Kişisel finans ölçeğinde klasörde birkaç dosya olur;
saniyede bir bakmak fazlasıyla yeterlidir. Mimari karar, basit olanın
yeteceğini kabul etmektir.

ASIL ZORLUK YARIM DOSYADIR. Banka sitesinden inen bir ekstre, klasörde
belirdiği anda TAMAMLANMIŞ DEĞİLDİR; yazılmaya devam eder. O anda okunursa
ayrıştırıcı ya patlar ya da satırların yarısını alır — ve ikincisi çok
daha kötüdür, çünkü eksik içe aktarma "tamamlandı" diye kaydedilir ve
idempotentlik katmanı bir daha denemez.

ÇÖZÜM — DURULMA: dosya ancak boyutu `durulma_sn` boyunca DEĞİŞMEDİYSE
hazır sayılır. Zaman `Saat` portundan gelir, bu yüzden test gerçek
zamanda beklemez.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

from finans_ajani.uygulama.portlar.izleyici import (
    DosyaOlayi,
    OlayDinleyicisi,
    OlayTuru,
)
from finans_ajani.uygulama.portlar.saat import Saat

VARSAYILAN_DESENLER = ("*.csv", "*.pdf")
VARSAYILAN_DURULMA_SN = 2.0
# 0 = durulma kapalı: dosya ilk görüldüğü anda hazır sayılır.
# Yalnızca dosyanın tam yazıldığından eminken kullanılmalıdır.


class KlasorIzleyici:
    def __init__(
        self,
        klasor: Path,
        saat: Saat,
        desenler: tuple[str, ...] = VARSAYILAN_DESENLER,
        durulma_sn: float = VARSAYILAN_DURULMA_SN,
    ) -> None:
        self.klasor = Path(klasor)
        self._saat = saat
        self._desenler = desenler
        self._durulma = timedelta(seconds=durulma_sn)
        self._dinleyiciler: list[OlayDinleyicisi] = []
        # yol -> (boyut, ilk bu boyutta görüldüğü an)
        self._bekleyen: dict[Path, tuple[int, datetime]] = {}
        # yol -> bildirilmiş son boyut
        self._bildirilen: dict[Path, int] = {}

    # --- Observer ---------------------------------------------------
    def abone_ol(self, dinleyici: OlayDinleyicisi) -> None:
        if dinleyici not in self._dinleyiciler:
            self._dinleyiciler.append(dinleyici)

    def aboneligi_birak(self, dinleyici: OlayDinleyicisi) -> None:
        if dinleyici in self._dinleyiciler:
            self._dinleyiciler.remove(dinleyici)

    @property
    def dinleyici_sayisi(self) -> int:
        return len(self._dinleyiciler)

    def _duyur(self, olay: DosyaOlayi) -> None:
        for dinleyici in list(self._dinleyiciler):
            try:
                dinleyici.dosya_hazir(olay)
            except Exception as hata:  # bir dinleyici diğerlerini susturmaz
                self._hatayi_duyur(dinleyici, olay, hata)

    def _hatayi_duyur(
        self, kaynak: OlayDinleyicisi, olay: DosyaOlayi, hata: Exception
    ) -> None:
        try:
            kaynak.hata_oldu(olay, hata)
        except Exception:
            # Hata bildiriminin kendisi patlarsa yapılacak bir şey yok;
            # izleyici her hâlükârda ayakta kalmalıdır.
            pass

    # --- Tarama -----------------------------------------------------
    def tara(self) -> list[DosyaOlayi]:
        """Bir tur yoklar ve HAZIR olan dosyaları duyurur.

        Döngü kurmaz: ne zaman çağrılacağına çağıran karar verir. Testler
        bunu doğrudan çağırır, web sunucusu bir arka plan döngüsünde.
        """
        simdi = self._saat.simdi()
        hazirlar: list[DosyaOlayi] = []
        if not self.klasor.is_dir():
            return hazirlar

        gorulenler: set[Path] = set()
        for desen in self._desenler:
            for yol in sorted(self.klasor.glob(desen)):
                if not yol.is_file():
                    continue
                gorulenler.add(yol)
                try:
                    boyut = yol.stat().st_size
                except OSError:
                    # Dosya tarama sırasında silinmiş/kilitli olabilir.
                    self._bekleyen.pop(yol, None)
                    continue
                olay = self._degerlendir(yol, boyut, simdi)
                if olay is not None:
                    hazirlar.append(olay)

        # Silinen dosyaların izi bırakılmaz: aynı adla yeni bir dosya
        # gelirse GELDI sayılmalı, DEGISTI değil.
        for yol in set(self._bildirilen) - gorulenler:
            self._bildirilen.pop(yol, None)
            self._bekleyen.pop(yol, None)

        for olay in hazirlar:
            self._duyur(olay)
        return hazirlar

    def _degerlendir(
        self, yol: Path, boyut: int, simdi: datetime
    ) -> DosyaOlayi | None:
        onceki_bildirilen = self._bildirilen.get(yol)
        if onceki_bildirilen == boyut:
            return None  # zaten bildirildi, değişmemiş

        if boyut == 0:
            # Boş dosya: yazılmaya henüz başlanmamış olabilir.
            return None

        if self._durulma <= timedelta(0):
            # Durulma KAPALI. Tek örnekle "dosya büyümeyi bıraktı" denemez;
            # bu yüzden 0 saniye "hemen işle" demektir ve ancak dosyanın
            # tam yazıldığından eminken (testler, elle kopyalanmış klasör)
            # kullanılmalıdır.
            self._bekleyen.pop(yol, None)
            self._bildirilen[yol] = boyut
            return DosyaOlayi(
                yol=yol,
                tur=OlayTuru.GELDI if onceki_bildirilen is None
                else OlayTuru.DEGISTI,
                boyut=boyut,
                gorulme=simdi,
            )

        bekleyen = self._bekleyen.get(yol)
        if bekleyen is None or bekleyen[0] != boyut:
            # Yeni ya da hâlâ büyüyor: durulma saatini sıfırla.
            self._bekleyen[yol] = (boyut, simdi)
            return None
        if simdi - bekleyen[1] < self._durulma:
            return None  # henüz yeterince durmadı

        self._bekleyen.pop(yol, None)
        self._bildirilen[yol] = boyut
        return DosyaOlayi(
            yol=yol,
            tur=OlayTuru.GELDI if onceki_bildirilen is None
            else OlayTuru.DEGISTI,
            boyut=boyut,
            gorulme=simdi,
        )

    def bilinen_dosyalari_isaretle(self) -> int:
        """Klasörde HÂLİHAZIRDA olanları bildirilmiş say.

        İlk çalıştırmada klasördeki eski 50 ekstrenin hepsini birden
        işlemeye kalkmamak için. Dönen sayı, atlanan dosya adedidir.
        """
        sayi = 0
        for desen in self._desenler:
            for yol in self.klasor.glob(desen):
                if yol.is_file():
                    try:
                        self._bildirilen[yol] = yol.stat().st_size
                        sayi += 1
                    except OSError:
                        continue
        return sayi
