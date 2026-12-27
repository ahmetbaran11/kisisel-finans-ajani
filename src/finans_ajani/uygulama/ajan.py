"""FinansAjani — hattın Facade'ı (İster 3).

Facade'ın işi adımları BİRLEŞTİRMEK DEĞİL, SIRALAMAKTIR. İçe aktarma,
sınıflandırma ve rapor ayrı sınıflar olarak kalır; burada yalnızca
"önce şu, sonra şu" bilgisi vardır ve bu bilgi tek yerde durur.

Ayrımın kanıtı: bu sınıfı silerseniz üç adım da tek tek çalışmaya devam
eder (bütün testleri öyle koşuyor). Birleştirilmiş olsalardı silemezdiniz.

Dinleyici olarak da davranır (`dosya_hazir`), böylece KlasorIzleyici'ye
abone edilebilir. İzleyici ajanı TANIMAZ: port üzerinden konuşurlar.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from finans_ajani.alan.butce.donem import Donem
from finans_ajani.uygulama.kullanim_durumlari.butce_raporu_uret import (
    ButceRaporuUret,
    DonemRaporu,
)
from finans_ajani.uygulama.kullanim_durumlari.ekstreyi_ice_aktar import (
    EkstreyiIceAktar,
    IceAktarmaSonucu,
)
from finans_ajani.uygulama.kullanim_durumlari.islemleri_siniflandir import (
    IslemleriSiniflandir,
    SiniflandirmaOzeti,
)
from finans_ajani.uygulama.portlar.ekstre_okuyucu import EkstreOkumaHatasi
from finans_ajani.uygulama.portlar.izleyici import DosyaOlayi
from finans_ajani.uygulama.portlar.saat import Saat


@dataclass(frozen=True, slots=True)
class HatSonucu:
    """Bir dosyanın hattan geçişinin tam özeti."""

    dosya: str
    ice_aktarma: IceAktarmaSonucu | None = None
    siniflandirma: SiniflandirmaOzeti | None = None
    rapor: DonemRaporu | None = None
    hata: str = ""

    @property
    def basarili(self) -> bool:
        """İçe aktarmanın KENDİ başarı tanımını kullanır.

        Burada ikinci bir tanım yazmak (örneğin "ice_aktarma is not None")
        karantinaya alınmış bir dosyayı başarılı gösterirdi: sonuç nesnesi
        döner, ama dosya hiç okunamamıştır.
        """
        if self.hata or self.ice_aktarma is None:
            return False
        return self.ice_aktarma.basarili

    @property
    def mesaj(self) -> str:
        """Ne olduğunu anlatan tek metin.

        Başarısızlığın iki ayrı kaynağı var: hattın fırlattığı istisna
        (`hata`) ve içe aktarmanın kendi raporu (karantina, mutabakat).
        Çağıranın hangisine bakacağını bilmek zorunda kalması, arayüz ile
        testlerin farklı yerlere bakmasına ve birinin sessiz kalmasına
        yol açardı.
        """
        if self.hata:
            return self.hata
        return self.ice_aktarma.mesaj if self.ice_aktarma else ""


@dataclass
class HatGecmisi:
    """Dinleyici olarak gelen olayların kaydı; testler ve demo okur."""

    sonuclar: list[HatSonucu] = field(default_factory=list)

    def ekle(self, sonuc: HatSonucu) -> None:
        self.sonuclar.append(sonuc)


class FinansAjani:
    def __init__(
        self,
        ice_aktar: EkstreyiIceAktar,
        siniflandir: IslemleriSiniflandir,
        butce_raporu: ButceRaporuUret,
        saat: Saat,
        hesap_id: str = "ev",
    ) -> None:
        self._ice_aktar = ice_aktar
        self._siniflandir = siniflandir
        self._butce_raporu = butce_raporu
        self._saat = saat
        self._hesap_id = hesap_id
        self.gecmis = HatGecmisi()

    def dosyayi_isle(
        self, yol: Path, hesap_id: str | None = None, rapor_ver: bool = True,
        zorla: bool = False,
    ) -> HatSonucu:
        """İçe aktar -> sınıflandır -> raporla. Her adım kendi sınıfında."""
        hesap = hesap_id or self._hesap_id
        try:
            ice_aktarma = self._ice_aktar.calistir(
                yol, hesap_id=hesap, zorla=zorla
            )
        except EkstreOkumaHatasi as hata:
            return self._kaydet(HatSonucu(dosya=yol.name, hata=str(hata)))

        if not ice_aktarma.eklenen:
            # Yeni satır yoksa sınıflandırmaya ve rapora gerek yok.
            # İdempotentliğin görünür kazancı: tekrar eden dosya ucuzdur.
            return self._kaydet(
                HatSonucu(dosya=yol.name, ice_aktarma=ice_aktarma)
            )

        siniflandirma = self._siniflandir.calistir()
        rapor = None
        if rapor_ver:
            # Rapor, İŞLENEN ekstrenin dönemine aittir; bugünün ayına değil.
            # Mart ekstresi düşürüldüğünde Aralık raporu basmak, hattın son
            # adımını anlamsız kılıyordu: her zaman "0,00 TL, 0 bütçe aşıldı".
            #
            # Birden çok ayı kapsayan ekstrede SON ayın raporu verilir;
            # rapor komutuyla diğer aylar ayrıca istenebilir.
            gun = ice_aktarma.donem_bitis or self._saat.simdi().date()
            rapor = self._butce_raporu.calistir(Donem.ayi_iceren(gun), hesap)
        return self._kaydet(
            HatSonucu(
                dosya=yol.name,
                ice_aktarma=ice_aktarma,
                siniflandirma=siniflandirma,
                rapor=rapor,
            )
        )

    def _kaydet(self, sonuc: HatSonucu) -> HatSonucu:
        self.gecmis.ekle(sonuc)
        return sonuc

    # --- OlayDinleyicisi ---------------------------------------------
    def dosya_hazir(self, olay: DosyaOlayi) -> None:
        self.dosyayi_isle(olay.yol)

    def hata_oldu(self, olay: DosyaOlayi, hata: Exception) -> None:
        self._kaydet(
            HatSonucu(dosya=olay.yol.name, hata=f"{type(hata).__name__}: {hata}")
        )
