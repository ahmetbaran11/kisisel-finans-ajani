"""MaasServisi — bir ayın maaşı nereden biliniyor?

Kaynak sırası:

  1. EKSTRE     — açıklaması maaş diyen bir gelir satırı var.
  2. ISARETLI   — kullanıcı ekstredeki bir geliri "bu maaşım" diye gösterdi.
  3. ELLE       — kullanıcı o ay için tutar girdi.
  4. VARSAYILAN — kullanıcı "her ay bu kadar" dedi.
  5. EKSIK      — hiçbiri yok; arayüz sorar.

EKSTRENİN BAŞTA OLMASI ÇİFT SAYIMI ÖNLER: kullanıcı mart için 30.000 girip
sonra maaşın yazdığı ekstreyi yüklerse, gelir 60.000 görünmemeli. Bu yüzden
yalnızca 3 ve 4 gelir toplamına EKLENİR; 1 ve 2 zaten ekstrenin içindedir.

"Maaş satırı nedir" sorusu bir Belirtim'dir: sınıflandırma ve bütçe
kurallarının kullandığı Specification kalıbı üçüncü kez işe yarıyor.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from finans_ajani.alan.butce.donem import Donem
from finans_ajani.alan.deger_nesneleri.para import Para
from finans_ajani.alan.kurallar.belirtim import (
    AciklamaEslesir,
    Belirtim,
    YonEsittir,
)
from finans_ajani.alan.varliklar.islem import Islem
from finans_ajani.alan.varliklar.plan import MaasKaydi
from finans_ajani.uygulama.portlar.islem_deposu import IslemDeposu
from finans_ajani.uygulama.portlar.plan_deposu import PlanDeposu

MAAS_SATIRI: Belirtim = YonEsittir("ALACAK") & AciklamaEslesir(
    r"\bmaas(i|lar|lari)?\b|\bbordro\b|\bucret odemesi\b|\bpersonel odeme"
    r"|\bsalary\b|\bpayroll\b"
)


class MaasKaynagi(Enum):
    EKSTRE = "EKSTRE"
    ISARETLI = "ISARETLI"
    ELLE = "ELLE"
    VARSAYILAN = "VARSAYILAN"
    EKSIK = "EKSIK"


@dataclass(frozen=True, slots=True)
class MaasDurumu:
    ay: str
    kaynak: MaasKaynagi
    tutar: Para
    # Ekstrede maaş yazmıyorsa, maaş olabilecek gelirler (büyükten küçüğe).
    adaylar: tuple[Islem, ...] = ()

    @property
    def gelire_eklenecek_kurus(self) -> int:
        if self.kaynak in (MaasKaynagi.ELLE, MaasKaynagi.VARSAYILAN):
            return self.tutar.kurus
        return 0

    @property
    def sorulmali(self) -> bool:
        return self.kaynak is MaasKaynagi.EKSIK


class MaasServisi:
    def __init__(
        self, islemler: IslemDeposu, plan: PlanDeposu,
        maas_satiri: Belirtim = MAAS_SATIRI,
    ) -> None:
        self._islemler = islemler
        self._plan = plan
        self._maas_satiri = maas_satiri

    def durum(self, donem: Donem) -> MaasDurumu:
        ay = donem.etiket
        gelirler = [
            i for i in self._islemler.donem_islemleri(
                donem.baslangic, donem.bitis
            ) if i.gelirdir
        ]
        adaylar = tuple(sorted(gelirler, key=lambda i: -i.tutar.kurus)[:5])

        maaslar = [i for i in gelirler if self._maas_satiri.saglar(i)]
        if maaslar:
            return MaasDurumu(
                ay, MaasKaynagi.EKSTRE,
                Para(sum(i.tutar.kurus for i in maaslar)),
            )

        kayit = self._plan.maas(ay)
        if kayit is not None and kayit.islem_anahtari:
            isaretli = next(
                (i for i in gelirler
                 if i.islem_anahtari == kayit.islem_anahtari), None
            )
            if isaretli is not None:
                return MaasDurumu(
                    ay, MaasKaynagi.ISARETLI, isaretli.tutar, adaylar
                )
            kayit = None   # işaret boşa düşmüş: bilmiyoruz demektir
        if kayit is not None:
            return MaasDurumu(ay, MaasKaynagi.ELLE, kayit.tutar, adaylar)

        varsayilan = self._plan.maas(None)
        if varsayilan is not None:
            return MaasDurumu(
                ay, MaasKaynagi.VARSAYILAN, varsayilan.tutar, adaylar
            )
        return MaasDurumu(ay, MaasKaynagi.EKSIK, Para(0), adaylar)

    def elle_gir(self, donem: Donem, tutar: Para, her_ay: bool = False) -> None:
        self._plan.maas_yaz(donem.etiket, MaasKaydi(tutar))
        if her_ay:
            self._plan.maas_yaz(None, MaasKaydi(tutar))

    def geliri_isaretle(self, donem: Donem, islem_anahtari: str) -> None:
        islem = self._islemler.bul(islem_anahtari)
        if islem is None or not islem.gelirdir or not donem.icerir(islem.tarih):
            raise ValueError("Seçilen satır bu ayın bir geliri değil.")
        self._plan.maas_yaz(
            donem.etiket, MaasKaydi(islem.tutar, islem.islem_anahtari)
        )

    def varsayilani_yaz(self, tutar: Para | None) -> None:
        if tutar is None:
            self._plan.maas_sil(None)
        else:
            self._plan.maas_yaz(None, MaasKaydi(tutar))
