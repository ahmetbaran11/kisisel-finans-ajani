"""Bileşim kökü (composition root).

Bağımlılıkların BİRLEŞTİRİLDİĞİ tek yer burasıdır. Use-case katmanı hangi
gerçeklemeyi aldığını bilmez; "new" çağrıları buraya hapsedilmiştir.
Dependency Inversion'ın pratikteki karşılığı budur (İster 1).

`siniflandirici_kur` fonksiyonuna dikkat: zincirin hangi halkalardan
oluşacağı bir PARAMETREDİR. Doğruluk ölçümü (İster 4) üç dizilimi —
yalnız kural, yalnız LLM, hibrit — aynı use-case koduyla karşılaştırır.

Bu dosya, mimari bağımlılık testinin TEK İSTİSNASIDIR: yalnızca burası hem
uygulama hem altyapı katmanını birlikte import edebilir.
"""
from __future__ import annotations

import sqlite3
from datetime import date
from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from finans_ajani.altyapi.yazici.pdf_yazici import PdfRaporYazari
from finans_ajani.altyapi.butce.butce_okuyucu import butce_oku
from finans_ajani.uygulama.kullanim_durumlari.butce_raporu_uret import (
    ButceRaporuUret,
)
from finans_ajani.uygulama.ajan import FinansAjani
from finans_ajani.uygulama.portlar.rapor_yazari import RaporYazari
from finans_ajani.uygulama.portlar.saat import Saat
from finans_ajani.altyapi.depo.baglanti import baglanti_ac, transaction
from finans_ajani.altyapi.depo.sqlite_depolar import (
    SqliteEkstreDeposu,
    SqliteIslemDeposu,
)
from finans_ajani.altyapi.depo.sqlite_komut_gunlugu import SqliteKomutGunlugu
from finans_ajani.altyapi.okuyucu.is_csv import IsCsvOkuyucu
from finans_ajani.altyapi.okuyucu.hesap_ozeti_pdf import (
    HesapOzetiPdfOkuyucu,
)
from finans_ajani.altyapi.okuyucu.kredi_karti_pdf import (
    KrediKartiPdfOkuyucu,
)
from finans_ajani.altyapi.okuyucu.pdf_ekstre import PdfEkstreOkuyucu
from finans_ajani.altyapi.okuyucu.secici import OkuyucuSecici
from finans_ajani.altyapi.okuyucu.vakif_csv import VakifCsvOkuyucu
from finans_ajani.altyapi.siniflandirici.kural_tabanli import (
    KuralTabanliSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.varsayilan import (
    VarsayilanSiniflandirici,
)
from finans_ajani.altyapi.gizlilik.desen_maskeleyici import DesenMaskeleyici
from finans_ajani.altyapi.llm.ollama_istemcisi import (
    VARSAYILAN_MODEL,
    OllamaIstemcisi,
)
from finans_ajani.altyapi.llm.sahte_istemci import (
    KaotikLlmIstemcisi,
    SahteLlmIstemcisi,
)
from finans_ajani.altyapi.siniflandirici.llm import LlmSiniflandirici
from finans_ajani.altyapi.siniflandirici.maskeleyen import (
    MaskeleyenSiniflandirici,
)
from finans_ajani.altyapi.siniflandirici.zincir import ZincirSiniflandirici
from finans_ajani.altyapi.sistem_saati import SistemSaati
from finans_ajani.uygulama.komutlar.gecmis import KomutGecmisi
from finans_ajani.uygulama.kullanim_durumlari.ekstreyi_ice_aktar import (
    EkstreyiIceAktar,
)
from finans_ajani.uygulama.kullanim_durumlari.islemleri_siniflandir import (
    IslemleriSiniflandir,
)
from finans_ajani.uygulama.portlar.siniflandirici import Siniflandirici

# Altyapı sabitleri buradan yeniden dışa verilir. Sunum katmanı
# `altyapi` paketini import edemez (bkz. tests/mimari); bileşim kökü
# bu sabitleri taşıyan tek kapıdır.
__all__ = [
    "VARSAYILAN_VERITABANI", "VARSAYILAN_KURALLAR", "VARSAYILAN_MODEL",
    "VARSAYILAN_BUTCE",
    "Dizilim", "IstemciTuru", "Konteyner", "konteyner_kur",
    "siniflandirici_kur", "llm_halkasi_kur", "llm_istemcisi_kur",
]

VARSAYILAN_VERITABANI = Path("veri/finans.db")
VARSAYILAN_KURALLAR = Path("veri/kurallar.json")
VARSAYILAN_BUTCE = Path("veri/butce.json")


class Dizilim(Enum):
    """Sınıflandırıcı dizilimleri — doğruluk ölçümünün karşılaştırdığı üç kol."""

    KURAL = "kural"
    LLM = "llm"
    HIBRIT = "hibrit"


class IstemciTuru(Enum):
    OLLAMA = "ollama"   # gerçek yerel model
    SAHTE = "sahte"     # deterministik taklit; ağ gerektirmez
    KAOTIK = "kaotik"   # bilerek bozuk; S8 gösterimi için


def llm_istemcisi_kur(tur: IstemciTuru, model: str = VARSAYILAN_MODEL):
    if tur is IstemciTuru.OLLAMA:
        return OllamaIstemcisi(model=model)
    if tur is IstemciTuru.KAOTIK:
        return KaotikLlmIstemcisi()
    return SahteLlmIstemcisi()


def llm_halkasi_kur(
    tur: IstemciTuru = IstemciTuru.OLLAMA,
    model: str = VARSAYILAN_MODEL,
    maskele: bool = True,
    sure_butcesi_sn: float = 20.0,
) -> Siniflandirici:
    """LLM halkasını kurar ve gizlilik dekoratörüyle SARAR.

    `maskele=False` YALNIZCA ölçüm içindir: maskelemenin doğruluğa etkisini
    sayabilmek için maskesiz kol da çalıştırılabilmelidir. Üretim yolunda
    (konteyner_kur) bu değer her zaman True'dur.
    """
    cekirdek = LlmSiniflandirici(
        llm_istemcisi_kur(tur, model), sure_butcesi_sn=sure_butcesi_sn
    )
    return (
        MaskeleyenSiniflandirici(cekirdek, DesenMaskeleyici())
        if maskele else cekirdek
    )


def siniflandirici_kur(
    dizilim: Dizilim = Dizilim.KURAL,
    kurallar: Path = VARSAYILAN_KURALLAR,
    llm_halkasi: Siniflandirici | None = None,
    istemci_turu: IstemciTuru = IstemciTuru.OLLAMA,
    model: str = VARSAYILAN_MODEL,
) -> Siniflandirici:
    """İstenen dizilimi kurar. Use-case bu seçimden habersizdir.

    Zincirin şekli:
        kural   : kural -> varsayilan
        llm     : maskeleyen(llm) -> varsayilan
        hibrit  : kural -> maskeleyen(llm) -> varsayilan

    Maskeleme dekoratörünün YALNIZCA llm halkasını sardığına dikkat:
    zincirin tamamını sarsaydı kural tabanlı halka da maskeli metin görür ve
    doğruluk karşılaştırması anlamını yitirirdi (ADR-0010).
    """
    halkalar: list[Siniflandirici] = []
    if dizilim in (Dizilim.KURAL, Dizilim.HIBRIT):
        halkalar.append(KuralTabanliSiniflandirici(kurallar))
    if dizilim in (Dizilim.LLM, Dizilim.HIBRIT):
        halkalar.append(
            llm_halkasi
            if llm_halkasi is not None
            else llm_halkasi_kur(istemci_turu, model)
        )
    halkalar.append(VarsayilanSiniflandirici())
    return ZincirSiniflandirici(halkalar)


@dataclass
class Konteyner:
    baglanti: sqlite3.Connection
    islem_deposu: SqliteIslemDeposu
    ekstre_deposu: SqliteEkstreDeposu
    komut_gunlugu: SqliteKomutGunlugu
    secici: OkuyucuSecici
    siniflandirici: Siniflandirici
    ice_aktar: EkstreyiIceAktar
    siniflandir: IslemleriSiniflandir
    gecmis: KomutGecmisi
    butce_raporu: ButceRaporuUret
    ajan: FinansAjani
    saat: Saat
    rapor_yazari: RaporYazari
    transaction: object

    def kapat(self) -> None:
        self.baglanti.close()

    def bugun(self) -> date:
        """Bugünün tarihi — DAİMA saat portundan.

        Sunum katmanının `date.today()` çağırması raporu test edilemez yapardı:
        "bu-ay" dönemi makinenin takvimine bağlı olurdu. SabitSaat ile
        test edilebilir kalması için tek kapı budur.
        """
        return self.saat.simdi().date()


def konteyner_kur(
    veritabani: Path | str = VARSAYILAN_VERITABANI,
    saat=None,
    dizilim: Dizilim = Dizilim.KURAL,
    kurallar: Path = VARSAYILAN_KURALLAR,
    llm_halkasi: Siniflandirici | None = None,
    istemci_turu: IstemciTuru = IstemciTuru.OLLAMA,
    model: str = VARSAYILAN_MODEL,
    butce: Path = VARSAYILAN_BUTCE,
    halkalari_kur: Callable[[SqliteIslemDeposu], list] | None = None,
) -> Konteyner:
    baglanti = baglanti_ac(veritabani)
    saat = saat or SistemSaati()

    islem_deposu = SqliteIslemDeposu(baglanti)
    ekstre_deposu = SqliteEkstreDeposu(baglanti)
    komut_gunlugu = SqliteKomutGunlugu(baglanti)
    secici = OkuyucuSecici(
        [VakifCsvOkuyucu(), IsCsvOkuyucu(), PdfEkstreOkuyucu(),
         KrediKartiPdfOkuyucu(), HesapOzetiPdfOkuyucu()]
    )
    # Hafıza halkası depoya bağlıdır; bu yüzden halkaları depo kurulunca
    # kuran bir işlev de verilebilir.
    siniflandirici = (
        ZincirSiniflandirici(halkalari_kur(islem_deposu), esik=0.0)
        if halkalari_kur else siniflandirici_kur(
            dizilim, kurallar, llm_halkasi, istemci_turu, model)
    )
    butce_raporu = ButceRaporuUret(islem_deposu, butce_oku(butce))

    @contextmanager
    def islem_sinirlari():
        with transaction(baglanti) as b:
            yield b

    ice_aktar_kd = EkstreyiIceAktar(
        secici=secici,
        islem_deposu=islem_deposu,
        ekstre_deposu=ekstre_deposu,
        saat=saat,
        transaction=islem_sinirlari,
    )
    siniflandir_kd = IslemleriSiniflandir(
        siniflandirici=siniflandirici,
        islem_deposu=islem_deposu,
        transaction=islem_sinirlari,
    )
    ajan = FinansAjani(ice_aktar_kd, siniflandir_kd, butce_raporu, saat)

    return Konteyner(
        baglanti=baglanti,
        islem_deposu=islem_deposu,
        ekstre_deposu=ekstre_deposu,
        komut_gunlugu=komut_gunlugu,
        secici=secici,
        siniflandirici=siniflandirici,
        ice_aktar=ice_aktar_kd,
        siniflandir=siniflandir_kd,
        gecmis=KomutGecmisi(komut_gunlugu, islem_deposu, saat),
        butce_raporu=butce_raporu,
        ajan=ajan,
        saat=saat,
        rapor_yazari=PdfRaporYazari(),
        transaction=islem_sinirlari,
    )
