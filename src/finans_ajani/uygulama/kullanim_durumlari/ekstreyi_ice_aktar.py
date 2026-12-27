"""EkstreyiIceAktar — İster 3'ün kalbi: idempotent içe aktarma.

DÖRT SEVİYELİ SAVUNMA (ADR-0009, ADR-0023):

  Seviye 1 — Dosya içerik özeti (SHA-256)
      Aynı dosya ikinci kez görülürse hiç açılmaz. Dosya ADI kimlik değildir;
      "ekstre (1).csv" ile "ekstre.csv" aynı dosyadır.

  Seviye 2 — Banka referans numarası
      Ekstrede varsa KESİN kimliktir. Açıklama metni değişse bile yakalar.
      Her ekstrede bulunmaz; bu yüzden tek başına yeterli değildir.

  Seviye 3 — Doğal anahtar + ÇOK KÜMELİ (multiset) fark
      Satır satır karşılaştırma değil, GRUP SAYISI karşılaştırması yapılır.
      "Bu grup dosyada 2 kez geçiyor, veritabanında 1 kez var -> 1 tane ekle."
      Aynı gün aynı tutardaki iki gerçek işlem bu sayede korunur.

  Seviye 4 — Başka HESAPTAKİ aynı ekstre
      İlk üçü tek hesabın içindedir. Aynı ekstre başka bir hesap adıyla
      gelirse satırların çoğu orada zaten vardır; yalnızca eksikler eklenir.

Seviye 1 ve 2 "tek bir satırı" elemek için, Seviye 3 "kaç tane eksik" sorusunu
cevaplamak içindir. Hiçbiri diğerinin yerine geçmez.

İçe aktarma SINIFLANDIRMA YAPMAZ. Boru hattının adımları ayrıdır (İster 3);
sınıflandırma ayrı bir kullanım durumudur (A5).
"""
from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from enum import Enum
from pathlib import Path

from finans_ajani.alan.deger_nesneleri.dogal_anahtar import (
    banka_ref_anahtari_uret,
    grup_anahtari_uret,
    islem_anahtari_uret,
)
from finans_ajani.alan.deger_nesneleri.normalizasyon import ANAHTAR_SURUMU
from finans_ajani.alan.mukerrer import (
    baska_hesaptakileri_ayikla,
    ikinci_kopyayi_ayikla,
)
from finans_ajani.alan.varliklar.ekstre import Ekstre
from finans_ajani.alan.varliklar.ekstre_durumu import Durum, Karar
from finans_ajani.alan.varliklar.islem import Islem
from finans_ajani.uygulama.portlar.ekstre_okuyucu import (
    EkstreOkumaHatasi,
    HamSatir,
)

_OKUMA_PARCASI = 1 << 20


class IceAktarmaDurumu(Enum):
    TAMAMLANDI = "TAMAMLANDI"
    ATLANDI = "ATLANDI"                  # idempotentlik devreye girdi
    KARANTINA = "KARANTINA"              # dosya okunamadı
    ELLE_MUDAHALE = "ELLE_MUDAHALE"      # önceki durum kullanıcı kararı bekliyor
    MUTABAKAT_GEREKLI = "MUTABAKAT_GEREKLI"


@dataclass(frozen=True, slots=True)
class IceAktarmaSonucu:
    durum: IceAktarmaDurumu
    dosya: str
    icerik_ozeti: str
    profil: str = ""
    okunan: int = 0
    eklenen: int = 0
    atlanan_ref: int = 0
    atlanan_grup: int = 0
    atlanan_mukerrer: int = 0
    mutabakat_farki_kurus: int = 0
    mesaj: str = ""
    # Ekstrenin KAPSADIĞI dönem (ilk ve son işlem tarihi). Çağıran, içe
    # aktardığı veriyi raporlayabilsin diye taşınır: hat, bugünün ayını
    # değil işlediği ayı raporlamalı.
    donem_baslangic: date | None = None
    donem_bitis: date | None = None

    @property
    def basarili(self) -> bool:
        return self.durum in (
            IceAktarmaDurumu.TAMAMLANDI,
            IceAktarmaDurumu.ATLANDI,
            IceAktarmaDurumu.MUTABAKAT_GEREKLI,
        )


@dataclass
class _Aday:
    """İçe aktarma sırasında taşınan geçici satır."""

    ham: HamSatir
    grup_anahtari: str
    banka_ref_anahtari: str | None


def dosya_ozeti(yol: Path) -> str:
    """Seviye 1 — dosyanın içerik özeti. Dosya adı ve yolu dahil DEĞİLDİR."""
    ozetleyici = hashlib.sha256()
    with yol.open("rb") as dosya:
        for parca in iter(lambda: dosya.read(_OKUMA_PARCASI), b""):
            ozetleyici.update(parca)
    return ozetleyici.hexdigest()


class EkstreyiIceAktar:
    def __init__(
        self,
        secici,          # OkuyucuSecici
        islem_deposu,    # IslemDeposu portu
        ekstre_deposu,   # EkstreDeposu portu
        saat,            # Saat portu
        transaction,     # () -> context manager
    ) -> None:
        self._secici = secici
        self._islemler = islem_deposu
        self._ekstreler = ekstre_deposu
        self._saat = saat
        self._transaction = transaction

    # ------------------------------------------------------------------
    def calistir(
        self, yol: Path, hesap_id: str, zorla: bool = False
    ) -> IceAktarmaSonucu:
        ozet = dosya_ozeti(yol)
        simdi = self._saat.simdi()

        # --- SEVİYE 1 -------------------------------------------------
        onceki = self._ekstreler.bul(ozet)
        if onceki is not None:
            karar = onceki.durum_nesnesi.isle(simdi, zorla=zorla)
            if karar is Karar.ATLA:
                return IceAktarmaSonucu(
                    IceAktarmaDurumu.ATLANDI, yol.name, ozet,
                    profil=onceki.kaynak_profil,
                    mesaj=f"Bu dosya daha önce işlendi ({onceki.durum.value}).",
                )
            if karar is Karar.ELLE_MUDAHALE:
                return IceAktarmaSonucu(
                    IceAktarmaDurumu.ELLE_MUDAHALE, yol.name, ozet,
                    profil=onceki.kaynak_profil,
                    mesaj=(
                        f"Dosya {onceki.durum.value} durumunda. "
                        "Kullanıcı kararı gerekiyor; --zorla ile tekrar deneyin."
                    ),
                )
            # BASLAT veya KURTAR -> devam

        # --- Okuma ----------------------------------------------------
        try:
            okuyucu = self._secici.sec(yol)
            satirlar = tuple(okuyucu.oku(yol))
        except EkstreOkumaHatasi as hata:
            self._karantinaya_al(yol, ozet, hesap_id, onceki, simdi, str(hata))
            return IceAktarmaSonucu(
                IceAktarmaDurumu.KARANTINA, yol.name, ozet, mesaj=str(hata)
            )

        if not satirlar:
            self._karantinaya_al(
                yol, ozet, hesap_id, onceki, simdi, "Dosyada hiç işlem satırı yok."
            )
            return IceAktarmaSonucu(
                IceAktarmaDurumu.KARANTINA, yol.name, ozet,
                profil=okuyucu.profil_adi,
                mesaj="Dosyada hiç işlem satırı yok.",
            )

        self._isleniyor_isaretle(yol, ozet, hesap_id, okuyucu.profil_adi,
                                 onceki, simdi, satirlar)

        baslangic = min(s.tarih for s in satirlar)
        bitis = max(s.tarih for s in satirlar)
        okunan = len(satirlar)

        # --- SEVİYE 4 -------------------------------------------------
        # Tamamlanmış belgeyi zorlamak, "bunlar gerçekten ayrı" demektir.
        mukerrer = 0
        if not (zorla and onceki and onceki.durum is Durum.TAMAMLANDI):
            satirlar, kopya = ikinci_kopyayi_ayikla(satirlar)
            satirlar, baska = baska_hesaptakileri_ayikla(satirlar, [
                i for i in self._islemler.donem_islemleri(baslangic, bitis)
                if i.hesap_id != hesap_id])
            mukerrer = kopya + baska

        # --- SEVİYE 2 + 3 ---------------------------------------------
        adaylar = [
            _Aday(
                ham=s,
                grup_anahtari=grup_anahtari_uret(
                    hesap_id, s.tarih, s.tutar.kurus, s.aciklama
                ),
                banka_ref_anahtari=(
                    banka_ref_anahtari_uret(hesap_id, s.banka_referans_no)
                    if s.banka_referans_no
                    else None
                ),
            )
            for s in satirlar
        ]

        eklenecekler, atlanan_ref, atlanan_grup = self._fark_hesapla(adaylar)

        islemler = [
            self._islem_kur(aday, ordinal, hesap_id, ozet)
            for aday, ordinal in eklenecekler
        ]

        not_metni = (f"{okunan} işlemin {mukerrer} tanesi zaten kayıtlı; "
                     "iki kez sayılmadı." if mukerrer else "")

        with self._transaction():
            eklenen = self._islemler.ekle_toplu(islemler)
            # Atlanan satırlar başka hesapta: bu hesabın toplamı tutmaz.
            fark = 0 if mukerrer else self._mutabakat(
                hesap_id, baslangic, bitis, satirlar)
            durum = (
                Durum.MUTABAKAT_GEREKLI if fark else Durum.TAMAMLANDI
            )
            self._ekstre_kaydet(
                yol, ozet, hesap_id, okuyucu.profil_adi, onceki, simdi,
                durum, baslangic, bitis,
                not_metni=(
                    f"Dönem mutabakatı tutmuyor: fark {fark} kuruş. "
                    "Düzeltilmiş ekstre veya mükerrer kayıt olabilir; "
                    "hiçbir satır otomatik silinmedi."
                    if fark else not_metni
                ),
            )

        return IceAktarmaSonucu(
            durum=(
                IceAktarmaDurumu.MUTABAKAT_GEREKLI if fark
                else IceAktarmaDurumu.TAMAMLANDI
            ),
            dosya=yol.name,
            icerik_ozeti=ozet,
            profil=okuyucu.profil_adi,
            okunan=okunan,
            eklenen=eklenen,
            atlanan_ref=atlanan_ref,
            atlanan_grup=atlanan_grup,
            atlanan_mukerrer=mukerrer,
            mesaj=not_metni,
            mutabakat_farki_kurus=fark,
            donem_baslangic=baslangic,
            donem_bitis=bitis,
        )

    # ------------------------------------------------------------------
    def _fark_hesapla(
        self, adaylar: list[_Aday]
    ) -> tuple[list[tuple[_Aday, int]], int, int]:
        """Çok kümeli fark: her grup için kaç satır EKSİK?

        Önce Seviye 2 (referans numarası) ile kesin bilinen satırlar elenir;
        o satırların veritabanındaki karşılıkları, grup sayımından da
        DÜŞÜLÜR — yoksa aynı gruptaki gerçekten yeni bir satır yanlışlıkla
        "zaten var" sayılırdı.
        """
        ref_anahtarlari = [a.banka_ref_anahtari for a in adaylar
                           if a.banka_ref_anahtari]
        bilinen_ref = (
            self._islemler.ref_anahtarlarinin_gruplari(ref_anahtarlari)
            if ref_anahtarlari else {}
        )

        kalan: list[_Aday] = []
        atlanan_ref = 0
        tuketilen: Counter[str] = Counter()
        for aday in adaylar:
            if aday.banka_ref_anahtari and aday.banka_ref_anahtari in bilinen_ref:
                atlanan_ref += 1
                tuketilen[bilinen_ref[aday.banka_ref_anahtari]] += 1
            else:
                kalan.append(aday)

        gruplar = {a.grup_anahtari for a in kalan} | set(bilinen_ref.values())
        mevcut = self._islemler.grup_sayilari(gruplar)
        max_ordinal = self._islemler.grup_max_ordinal(gruplar)

        gruba_gore: dict[str, list[_Aday]] = defaultdict(list)
        for aday in kalan:
            gruba_gore[aday.grup_anahtari].append(aday)

        eklenecekler: list[tuple[_Aday, int]] = []
        atlanan_grup = 0
        for grup, grup_adaylari in gruba_gore.items():
            var_olan = max(0, mevcut.get(grup, 0) - tuketilen.get(grup, 0))
            eksik = len(grup_adaylari) - var_olan
            if eksik <= 0:
                atlanan_grup += len(grup_adaylari)
                continue
            atlanan_grup += var_olan
            siradaki = max_ordinal.get(grup, 0)
            # Dosya içindeki fiziksel sıra korunur; son `eksik` satır eklenir.
            for aday in grup_adaylari[var_olan:]:
                siradaki += 1
                eklenecekler.append((aday, siradaki))

        return eklenecekler, atlanan_ref, atlanan_grup

    # ------------------------------------------------------------------
    def _mutabakat(
        self, hesap_id: str, baslangic: date, bitis: date,
        satirlar: tuple[HamSatir, ...],
    ) -> int:
        """Dönem mutabakatı — düzeltilmiş/yeniden yayımlanmış ekstre dedektörü.

        Ekstrenin kendi dönemindeki İŞARETLİ toplam ile veritabanındaki
        toplam karşılaştırılır. Tutmuyorsa hiçbir satır SİLİNMEZ; ekstre
        MUTABAKAT_GEREKLI durumuna alınır ve kararı kullanıcı verir.
        Otomatik silme, gerçek bir işlemi sessizce yok etme riski taşır.
        """
        dosya_toplami = sum(
            (-s.tutar.kurus if s.yon.giderdir else s.tutar.kurus)
            for s in satirlar
        )
        veritabani_toplami = self._islemler.donem_toplami(
            hesap_id, baslangic, bitis
        )
        return veritabani_toplami - dosya_toplami

    # ------------------------------------------------------------------
    def _islem_kur(
        self, aday: _Aday, ordinal: int, hesap_id: str, ozet: str
    ) -> Islem:
        return Islem(
            islem_anahtari=islem_anahtari_uret(aday.grup_anahtari, ordinal),
            grup_anahtari=aday.grup_anahtari,
            ordinal=ordinal,
            hesap_id=hesap_id,
            tarih=aday.ham.tarih,
            aciklama=aday.ham.aciklama,
            tutar=aday.ham.tutar,
            yon=aday.ham.yon,
            anahtar_surumu=ANAHTAR_SURUMU,
            banka_ref_anahtari=aday.banka_ref_anahtari,
            banka_referans_no=aday.ham.banka_referans_no,
            karsi_taraf=aday.ham.karsi_taraf,
            kanal=aday.ham.kanal,
            kaynak_ekstre_ozeti=ozet,
        )

    # ------------------------------------------------------------------
    def _ekstre_kur(
        self, yol, ozet, hesap_id, profil, onceki, simdi, durum,
        baslangic=None, bitis=None, not_metni="",
    ) -> Ekstre:
        return Ekstre(
            icerik_ozeti=ozet,
            hesap_id=hesap_id,
            ilk_gorulen_ad=onceki.ilk_gorulen_ad if onceki else yol.name,
            boyut=yol.stat().st_size,
            kaynak_profil=profil,
            durum=durum,
            deneme_sayisi=(onceki.deneme_sayisi if onceki else 0) + 1,
            dosya_yolu=str(yol.resolve()),
            ilk_isleme_zamani=(
                onceki.ilk_isleme_zamani if onceki and onceki.ilk_isleme_zamani
                else simdi
            ),
            son_isleme_zamani=simdi,
            donem_baslangic=baslangic,
            donem_bitis=bitis,
            not_metni=not_metni,
        )

    def _isleniyor_isaretle(
        self, yol, ozet, hesap_id, profil, onceki, simdi, satirlar
    ) -> None:
        """ISLENIYOR kaydı AYRI transaction'da yazılır.

        Çökme olursa kayıt ISLENIYOR kalır; bayatlık eşiği geçince kurtarma
        devreye girer (EkstreDurumu.isle). Asıl ekleme ise tek bir
        transaction'da yapılır: ya hepsi ya hiçbiri.
        """
        with self._transaction():
            self._ekstreler.kaydet(
                self._ekstre_kur(
                    yol, ozet, hesap_id, profil, onceki, simdi,
                    Durum.ISLENIYOR,
                    min(s.tarih for s in satirlar),
                    max(s.tarih for s in satirlar),
                )
            )

    def _ekstre_kaydet(
        self, yol, ozet, hesap_id, profil, onceki, simdi, durum,
        baslangic, bitis, not_metni,
    ) -> None:
        self._ekstreler.kaydet(
            self._ekstre_kur(
                yol, ozet, hesap_id, profil, onceki, simdi, durum,
                baslangic, bitis, not_metni,
            )
        )

    def _karantinaya_al(
        self, yol, ozet, hesap_id, onceki, simdi, sebep: str
    ) -> None:
        with self._transaction():
            self._ekstreler.kaydet(
                self._ekstre_kur(
                    yol, ozet, hesap_id,
                    onceki.kaynak_profil if onceki else "bilinmiyor",
                    onceki, simdi, Durum.KARANTINA, not_metni=sebep,
                )
            )
