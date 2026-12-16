"""Kişi profilleri — her profil KENDİ veritabanı ve kişisel dosyasıyla.

NEDEN BURADA (kurulum/): profil bir ALAN kavramı değil, bir DAĞITIM
kavramıdır. "Hangi kişinin verisiyle çalışıyoruz" sorusu, hangi
konteynerin kurulacağına karar verir; iş kurallarını ilgilendirmez.
`alan/` ve `uygulama/` bu dosyadan habersizdir ve öyle kalmalıdır.

NEDEN PROFİL BAŞINA AYRI VERİTABANI (ADR-0018): tek veritabanında
`profil_id` sütunuyla mantıksal ayrım da mümkündü. Seçilmedi, çünkü o
ayrım HER SORGUNUN hatırlaması gereken bir disiplindir — ve bu projede
tam olarak o disiplinin iki kez unutulduğu ölçüldü:

  1. `ekstre` tablosunun birincil anahtarı yalnızca `icerik_ozeti`ydi:
     aynı içerikli dosyayı ikinci kişi yüklediğinde SESSİZCE sıfır
     işlem alıyordu.
  2. `rapor` komutu hesap verilmediğinde bütün hesapları birleştiriyordu.

Ayrı veritabanında bu iki kusur da YOK OLUR: bir profilin bağlantısı
diğerinin verisine erişemez, çünkü o veri o dosyada değildir.

PROFİL ile HESAP farkı: profil KİŞİdir, hesap o kişinin BANKA hesabıdır.
Ahmet'in iki bankası varsa, ikisi de `ahmet` profilinin içinde iki ayrı
`hesap_id`dir. İkisini tek alana bindirmek bu durumu ifade edilemez
kılardı.
"""
from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from finans_ajani.kurulum.konteyner import Konteyner, konteyner_kur

__all__ = [
    "PROFILLER_KOKU", "Profil", "ProfilHatasi", "ProfilAdiGecersiz",
    "ProfilYok", "ProfilZatenVar", "ad_dogrula", "profil_olustur",
    "profil_yukle", "profil_listele", "profil_sil", "profil_konteyneri",
]

PROFILLER_KOKU = Path("veri/profiller")

# Profil adı bir KLASÖR ADI olur. Serbest bırakılırsa `../../..` gibi bir
# ad dosya sistemini profil kökünün dışına taşırdı; bu yüzden ad kapalı
# bir alfabeye hapsedilir. Nokta da yasaktır: ".." tek başına eşleşmesin.
_AD_DESENI = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")

_SABLON_NOT = (
    "Kendi IBAN'larınızı ve adınızı buraya yazın. Boş bırakılırsa "
    "kendi-hesabına-transfer ayıklaması KAPALI kalır ve rapor bunu söyler."
)


class ProfilHatasi(Exception):
    """Profil işlemlerinin ortak hata kökü."""


class ProfilAdiGecersiz(ProfilHatasi):
    pass


class ProfilYok(ProfilHatasi):
    pass


class ProfilZatenVar(ProfilHatasi):
    pass


@dataclass(frozen=True, slots=True)
class Profil:
    """Bir kişinin verisinin NEREDE durduğu ve kim olduğu."""

    ad: str
    kok: Path
    izlenen_klasor: Path
    hesap_sahibi: str = ""
    diger_adlarim: tuple[str, ...] = ()
    kendi_ibanlarim: tuple[str, ...] = ()

    @property
    def veritabani(self) -> Path:
        return self.kok / "finans.db"

    @property
    def profil_dosyasi(self) -> Path:
        return self.kok / "profil.json"

    def ozet(self) -> str:
        """Listelemede gösterilen satır.

        IBAN ve ad BASILMAZ, yalnızca sayılır. Profil listesi omuz
        üstünden okunabilen bir ekrandır; kimlik bilgisini oraya
        dökmenin hiçbir kazancı yok.
        """
        kimlik = len(self.kendi_ibanlarim) + (1 if self.hesap_sahibi else 0)
        return (
            f"{self.ad:<16} klasör={self.izlenen_klasor}  "
            f"kimlik kaydı={kimlik}"
        )


def ad_dogrula(ad: str) -> str:
    """Profil adını klasör adı olarak güvenli hâle getirir ya da reddeder."""
    temiz = (ad or "").strip().lower()
    if not _AD_DESENI.match(temiz):
        raise ProfilAdiGecersiz(
            f"Geçersiz profil adı: {ad!r}. Küçük harf, rakam, '-' ve '_' "
            "kullanın (en çok 32 karakter, harf ya da rakamla başlasın)."
        )
    return temiz


def _koku_coz(koku: Path | str | None) -> Path:
    """Profil kökünü ÇAĞRI ANINDA çözer.

    `koku: Path = PROFILLER_KOKU` yazılsaydı varsayılan import anında
    donardı: modül değişkenini sonradan değiştirmek (yapılandırma ya da
    test için) hiçbir işe yaramazdı. Varsayılanı None tutup burada
    çözmek, kökü çalışma anında değiştirilebilir kılar.
    """
    return Path(koku) if koku is not None else PROFILLER_KOKU


def _kok(ad: str, koku: Path | str | None) -> Path:
    return _koku_coz(koku) / ad_dogrula(ad)


def profil_olustur(
    ad: str,
    izlenen_klasor: Path | str | None = None,
    koku: Path | str | None = None,
) -> Profil:
    """Profil klasörünü ve şablon profil.json'ı oluşturur."""
    kok = _kok(ad, koku)
    if kok.exists():
        raise ProfilZatenVar(f"Profil zaten var: {kok}")
    klasor = Path(izlenen_klasor) if izlenen_klasor else kok / "gelen"
    kok.mkdir(parents=True)
    klasor.mkdir(parents=True, exist_ok=True)
    icerik = {
        "_not": _SABLON_NOT,
        "ad": ad_dogrula(ad),
        "izlenen_klasor": str(klasor),
        "hesap_sahibi": "",
        "diger_adlarim": [],
        "kendi_ibanlarim": [],
    }
    (kok / "profil.json").write_text(
        json.dumps(icerik, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return profil_yukle(ad, koku)


def profil_yukle(ad: str, koku: Path | str | None = None) -> Profil:
    """Profili diskten okur. Yoksa ProfilYok atar."""
    kok = _kok(ad, koku)
    dosya = kok / "profil.json"
    if not dosya.exists():
        raise ProfilYok(
            f"Profil bulunamadı: {ad!r}. "
            f"'profil olustur {ad}' ile oluşturabilirsiniz."
        )
    try:
        veri = json.loads(dosya.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as hata:
        raise ProfilHatasi(f"{dosya} okunamadı: {hata}") from hata
    klasor = veri.get("izlenen_klasor") or str(kok / "gelen")
    return Profil(
        ad=ad_dogrula(ad),
        kok=kok,
        izlenen_klasor=Path(klasor),
        hesap_sahibi=veri.get("hesap_sahibi") or "",
        diger_adlarim=tuple(veri.get("diger_adlarim") or ()),
        kendi_ibanlarim=tuple(veri.get("kendi_ibanlarim") or ()),
    )


def profil_listele(koku: Path | str | None = None) -> list[str]:
    """Var olan profil adları, alfabetik."""
    kok = _koku_coz(koku)
    if not kok.is_dir():
        return []
    return sorted(
        y.name for y in kok.iterdir()
        if y.is_dir() and (y / "profil.json").exists()
    )


def profil_sil(ad: str, koku: Path | str | None = None) -> Path:
    """Profilin KLASÖRÜNÜ tamamen siler. Geri alınamaz.

    Çağıranın onayı alması beklenir; bu fonksiyon sormaz.
    """
    kok = _kok(ad, koku)
    if not kok.is_dir():
        raise ProfilYok(f"Profil bulunamadı: {ad!r}")
    shutil.rmtree(kok)
    return kok


def profil_konteyneri(
    ad: str, koku: Path | str | None = None, **kalan
) -> Konteyner:
    """Bir profile bağlı konteyner.

    İzolasyonun tamamı bu iki satırdadır: veritabanı ve kişisel profil
    dosyası profilin kendi klasöründen gelir. Başka profilin verisine
    erişecek bir sorgu yazılamaz, çünkü o veri bu bağlantının gördüğü
    dosyada yoktur.
    """
    profil = profil_yukle(ad, koku)
    profil.kok.mkdir(parents=True, exist_ok=True)
    return konteyner_kur(
        veritabani=profil.veritabani,
        profil=profil.profil_dosyasi,
        **kalan,
    )
