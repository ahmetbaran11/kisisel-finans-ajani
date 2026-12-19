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

import json
import sqlite3
from datetime import date
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from finans_ajani.alan.kurallar.belirtim import Belirtim, KendiHesabina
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
    "VARSAYILAN_BUTCE", "VARSAYILAN_PROFIL", "profil_oku",
    "Dizilim", "IstemciTuru", "Konteyner", "konteyner_kur",
    "siniflandirici_kur", "llm_halkasi_kur", "llm_istemcisi_kur",
]

VARSAYILAN_VERITABANI = Path("veri/finans.db")
VARSAYILAN_KURALLAR = Path("veri/kurallar.json")
VARSAYILAN_BUTCE = Path("veri/butce.json")
# Kişisel: kendi IBAN ve adınız. Yoksa kendi-hesap ayıklaması KAPALIDIR
# ve rapor bunu açıkça söyler (sessizce yanlış toplam vermez).
VARSAYILAN_PROFIL = Path("veri/profil.json")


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
    (CLI, konteyner_kur) bu değer her zaman True'dur.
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
    profil_var_mi: bool
    saat: Saat
    rapor_yazari: RaporYazari
    transaction: object

    def kapat(self) -> None:
        self.baglanti.close()

    def bugun(self) -> date:
        """Bugünün tarihi — DAİMA saat portundan.

        CLI'ın `date.today()` çağırması raporu test edilemez yapardı:
        "bu-ay" dönemi makinenin takvimine bağlı olurdu. SabitSaat ile
        test edilebilir kalması için tek kapı budur.
        """
        return self.saat.simdi().date()

    def kural_dokumu(self) -> list[str]:
        """Takılı dizilimdeki kuralları insan okunur satırlara çevirir.

        Bu metot BURADA durur, sunum katmanında değil: CLI'ın
        `KuralTabanliSiniflandirici` gibi somut bir altyapı sınıfını tanıması
        bağımlılık kuralını çiğnerdi ve `tests/mimari` bunu yakalar.
        """
        satirlar: list[str] = []
        for halka in getattr(self.siniflandirici, "halkalar", ()):
            kurallar = getattr(halka, "kurallar", None)
            if kurallar is None:
                continue
            satirlar.append(f"{len(kurallar)} kural (öncelik sırasıyla):")
            for kural in kurallar:
                satirlar.append(
                    f"  [{kural.oncelik:>3}] {kural.ad:<22} -> "
                    f"{kural.kategori.value:<9} güven={kural.guven}"
                )
                satirlar.append(f"        {kural.belirtim.metin()[:100]}")
        return satirlar or ["Takılı dizilimde kural tabanlı halka yok."]


def profil_oku(yol: Path = VARSAYILAN_PROFIL) -> Belirtim | None:
    """Kendi hesaplarını tanıyan Belirtim; profil yoksa None.

    None dönmek "hata" değil "bilgi yok" demektir. Rapor bunu görünce
    kendi-hesap ayıklamasını yapmaz ve bunu kullanıcıya SÖYLER. Sessizce
    sıfır varsaymak, 2 dekonttan 1'inin yanlış sayılması demekti.
    """
    if not yol.exists():
        return None
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    adlar = [veri.get("hesap_sahibi") or "", *(veri.get("diger_adlarim") or ())]
    ibanlar = veri.get("kendi_ibanlarim") or ()
    belirtim = KendiHesabina(ibanlar=ibanlar, adlar=[a for a in adlar if a])
    return belirtim if (belirtim.ibanlar or belirtim.adlar) else None


def konteyner_kur(
    veritabani: Path | str = VARSAYILAN_VERITABANI,
    saat=None,
    dizilim: Dizilim = Dizilim.KURAL,
    kurallar: Path = VARSAYILAN_KURALLAR,
    llm_halkasi: Siniflandirici | None = None,
    istemci_turu: IstemciTuru = IstemciTuru.OLLAMA,
    model: str = VARSAYILAN_MODEL,
    butce: Path = VARSAYILAN_BUTCE,
    profil: Path = VARSAYILAN_PROFIL,
) -> Konteyner:
    baglanti = baglanti_ac(veritabani)
    saat = saat or SistemSaati()

    islem_deposu = SqliteIslemDeposu(baglanti)
    ekstre_deposu = SqliteEkstreDeposu(baglanti)
    komut_gunlugu = SqliteKomutGunlugu(baglanti)
    secici = OkuyucuSecici(
        [VakifCsvOkuyucu(), IsCsvOkuyucu(), PdfEkstreOkuyucu()]
    )
    siniflandirici = siniflandirici_kur(
        dizilim, kurallar, llm_halkasi, istemci_turu, model
    )
    kendi_hesabi = profil_oku(profil)
    butce_raporu = ButceRaporuUret(
        islem_deposu, butce_oku(butce), kendi_hesabi
    )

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
        profil_var_mi=kendi_hesabi is not None,
        saat=saat,
        rapor_yazari=PdfRaporYazari(),
        transaction=islem_sinirlari,
    )
