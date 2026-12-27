"""Belirtim (Specification) + Composite kalıpları (İster 2).

NEDEN Specification? "Bu işlem market harcaması mıdır?" ve ileride "bu işlem
bütçe kuralını aşıyor mu?" soruları, iş kuralının KENDİSİDİR. If/else olarak
koda gömülürse ne ayrı ayrı test edilebilir ne de birleştirilebilir. Belirtim
olarak nesneleştirilince üçü birden mümkün olur: tek tek test, VE/VEYA/DEĞİL
ile birleştirme, ve veri dosyasından kurulabilme.

NEDEN Composite? `Ve`, `Veya`, `Degil` kendileri de birer Belirtim'dir. Çağıran
bir yaprak mı yoksa bir ağaç mı tuttuğunu bilmez — h10'daki "tekil ve bileşik
nesneler aynı arayüzle ele alınır" tanımı birebir budur.

Bu modül ALAN katmanındadır ve hiçbir dış katmanı tanımaz. Aday nesne üzerinde
yapısal (duck-typed) çalışır: hem `SiniflandirmaIstegi` hem de ileride bütçe
tarafındaki görünümler aynı yaprakları kullanabilsin diye.
"""
from __future__ import annotations

import re
from abc import ABC, abstractmethod
from collections.abc import Iterable
from typing import Any

from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.deger_nesneleri.normalizasyon import katla


def _sadelestir(metin: str) -> str:
    """Eşleştirme için metni ASCII'ye katlar.

    Doğal anahtarla AYNI katlama temelini kullanır (`normalizasyon.katla`):
    ikisi aynı metni farklı görseydi, kural eşleşen bir işlem anahtar
    tarafında başka bir işyeri sayılabilirdi.

    Gürültü deseni listesi ise BİLEREK paylaşılmaz. O liste sürümlüdür ve
    değişmesi geçmiş anahtarları geçersiz kılar; kural listesine işyeri
    eklemek böyle bir bedel ödememelidir.
    """
    return katla(metin)


class BelirtimUygulanamaz(TypeError):
    """Yaprak, verilen nesne türüne uygulanamıyor.

    Belirtim yaprakları ördek tiplidir: hem SiniflandirmaIstegi hem Islem
    üzerinde çalışırlar. Bu esnekliğin bedeli, eksik bir alanın "koşul
    sağlanmadı" gibi görünmesidir. İsteğe bağlı alanlarda (karsi_taraf,
    kanal) False dönmek doğrudur; ZORUNLU alanlarda değildir.
    """


class Belirtim(ABC):
    """Bir adayın bir iş kuralını sağlayıp sağlamadığını söyleyen nesne."""

    @abstractmethod
    def saglar(self, aday: Any) -> bool: ...

    @abstractmethod
    def metin(self) -> str:
        """İnsan okunur gerekçe — rapora ve `gerekce` alanına girer."""

    def __and__(self, diger: "Belirtim") -> "Belirtim":
        return Ve(self, diger)

    def __or__(self, diger: "Belirtim") -> "Belirtim":
        return Veya(self, diger)

    def __invert__(self) -> "Belirtim":
        return Degil(self)

    def __str__(self) -> str:
        return self.metin()


# --- Composite düğümleri -------------------------------------------------

class Ve(Belirtim):
    def __init__(self, *ogeler: Belirtim) -> None:
        if not ogeler:
            raise ValueError("Ve en az bir öğe ister")
        self.ogeler = ogeler

    def saglar(self, aday: Any) -> bool:
        return all(o.saglar(aday) for o in self.ogeler)

    def metin(self) -> str:
        return "(" + " VE ".join(o.metin() for o in self.ogeler) + ")"


class Veya(Belirtim):
    def __init__(self, *ogeler: Belirtim) -> None:
        if not ogeler:
            raise ValueError("Veya en az bir öğe ister")
        self.ogeler = ogeler

    def saglar(self, aday: Any) -> bool:
        return any(o.saglar(aday) for o in self.ogeler)

    def metin(self) -> str:
        return "(" + " VEYA ".join(o.metin() for o in self.ogeler) + ")"


class Degil(Belirtim):
    def __init__(self, oge: Belirtim) -> None:
        self.oge = oge

    def saglar(self, aday: Any) -> bool:
        return not self.oge.saglar(aday)

    def metin(self) -> str:
        return f"DEĞİL {self.oge.metin()}"


class Dogru(Belirtim):
    """Nötr eleman — boş kural listesini özel durum yapmamak için."""

    def saglar(self, aday: Any) -> bool:
        return True

    def metin(self) -> str:
        return "her zaman"


# --- Yapraklar -----------------------------------------------------------

class AciklamaIcerir(Belirtim):
    def __init__(self, parca: str) -> None:
        if not parca.strip():
            raise ValueError("AciklamaIcerir boş olamaz")
        self.parca = parca
        self._aranan = _sadelestir(parca)

    def saglar(self, aday: Any) -> bool:
        return self._aranan in _sadelestir(getattr(aday, "aciklama", "") or "")

    def metin(self) -> str:
        return f"açıklama '{self.parca}' içerir"


class AciklamaEslesir(Belirtim):
    """Düzenli ifadeyle eşleşme — sözcük sınırı gerektiren kurallar için."""

    def __init__(self, desen: str) -> None:
        try:
            self._desen = re.compile(_sadelestir(desen))
        except re.error as hata:
            raise ValueError(f"geçersiz desen: {desen!r}") from hata
        self.desen = desen

    def saglar(self, aday: Any) -> bool:
        return bool(
            self._desen.search(_sadelestir(getattr(aday, "aciklama", "") or ""))
        )

    def metin(self) -> str:
        return f"açıklama /{self.desen}/ desenine uyar"


class AciklamaKesikIcerir(Belirtim):
    """Bankanın KESTİĞİ işyeri adlarını da yakalar.

    GERÇEK DEKONTLARDAN ÖLÇÜLEN OLGU: banka açıklama alanını sabit genişliğe
    kırpar. İki gerçek dekontta açıklama tam 36 karakterdi ve işyeri adı
    sözcüğün ortasından kesilmişti:

        "EPOS ADDAX TEKSTIL KONFE 6819 1112 /"   <- KONFEKSIYON kesilmiş
        "QR  TAM BIRLIK GIDA PAZA 6819 1412 /"   <- PAZARI kesilmiş

    `AciklamaIcerir("konfeksiyon")` bu satırları KAÇIRIR. Kuralları kısa köke
    göre yazmak da çözüm değildir: kısa kök ("kon") başka sözcüklere yapışır.

    ÇÖZÜM: terimin bir ÖNEKİ metinde geçiyorsa ve o önek metinde bir sözcük
    sınırında bitiyorsa eşleşme sayılır. Böylece "konfe" eşleşir ama "market"
    terimi "MARKA DEGISIKLIGI" metnine yapışmaz ("mark" öneki metinde 'a' ile
    devam ettiği için reddedilir).
    """

    def __init__(self, terim: str, en_az_onek: int = 4) -> None:
        if len(terim.strip()) < en_az_onek:
            raise ValueError(
                f"terim en az {en_az_onek} karakter olmalı: {terim!r}"
            )
        self.terim = terim
        self.en_az_onek = en_az_onek
        self._katli = _sadelestir(terim)

    def saglar(self, aday: Any) -> bool:
        metin = _sadelestir(getattr(aday, "aciklama", "") or "")
        if not metin:
            return False
        if self._katli in metin:
            return True
        # Uzundan kısaya: en uzun eşleşen önek en az yanlış alarm üretir.
        for uzunluk in range(len(self._katli) - 1, self.en_az_onek - 1, -1):
            onek = self._katli[:uzunluk]
            if onek.endswith(" "):
                continue
            yer = metin.find(onek)
            while yer != -1:
                sonraki = yer + len(onek)
                bitis_sinirda = (
                    sonraki == len(metin) or not metin[sonraki].isalnum()
                )
                baslangic_sinirda = yer == 0 or not metin[yer - 1].isalnum()
                if bitis_sinirda and baslangic_sinirda:
                    return True
                yer = metin.find(onek, yer + 1)
        return False

    def metin(self) -> str:
        return f"açıklama '{self.terim}' içerir (kesilmiş hâli de sayılır)"


# --- İşlem üzerinde çalışan yapraklar ---------------------------------
#
# Yukarıdaki yapraklar SINIFLANDIRMA isteği üzerinde çalışır; aşağıdakiler
# kaydedilmiş İşlem üzerinde. İkisi de aynı Belirtim arayüzünü kullanır,
# çünkü Specification kalıbının kazancı tam olarak budur: Ve/Veya/Değil
# birleştiricileri her iki alan için yeniden yazılmaz. `saglar` ördek
# tiplidir (getattr), bu yüzden ortak alan adları (aciklama, kanal) her iki
# nesnede de çalışır.


class KategoriEsittir(Belirtim):
    """İşlemin kategorisi verilen kod mu?"""

    def __init__(self, kategori: KategoriKodu) -> None:
        self.kategori = kategori

    def saglar(self, aday: Any) -> bool:
        return getattr(aday, "kategori", None) is self.kategori

    def metin(self) -> str:
        return f"kategori = {self.kategori.value}"


class KategoriIcinde(Belirtim):
    """İşlemin kategorisi verilen kümede mi?

    Sınıflandırılmamış işlem (kategori=None) hiçbir kümeye girmez: bütçe
    hesabında "henüz bilmiyoruz" ile "bu kategoriye ait değil" aynı şey
    sayılmamalıdır.
    """

    def __init__(self, kategoriler: Iterable[KategoriKodu]) -> None:
        self.kategoriler = frozenset(kategoriler)
        if not self.kategoriler:
            raise ValueError("en az bir kategori verilmeli")

    def saglar(self, aday: Any) -> bool:
        kategori = getattr(aday, "kategori", None)
        return kategori is not None and kategori in self.kategoriler

    def metin(self) -> str:
        adlar = ", ".join(sorted(k.value for k in self.kategoriler))
        return f"kategori şunlardan biri: {adlar}"


class SiniflandirilmamisOlan(Belirtim):
    """Kategorisi henüz atanmamış işlemler.

    Rapor bunları AYRI göstermek zorundadır. Sınıflandırılmamış harcamayı
    sessizce DIGER sayan bir rapor, kullanıcıya "her şeyi biliyorum" der;
    oysa bilmemektedir.
    """

    def saglar(self, aday: Any) -> bool:
        return getattr(aday, "kategori", None) is None

    def metin(self) -> str:
        return "henüz sınıflandırılmamış"


class KendiHesabina(Belirtim):
    """Para kullanıcının KENDİ başka hesabına gidiyor.

    GERÇEK DEKONTLARDAN ÖLÇÜLEN OLGU: 4 giden dekontun 2'sinde alacaklı,
    hesap sahibinin kendisiydi. Bu bir harcama DEĞİLDİR; gider sayılırsa
    aylık toplam şişer.

    Kimlikler bileşim kökünden verilir, kural dosyasından değil: kendi
    IBAN'ınız ve adınız kişisel veridir ve sürüm kontrolüne girmemelidir.
    Web'de Ayarlar ekranından girilir.
    """

    def __init__(
        self, ibanlar: Iterable[str] = (), adlar: Iterable[str] = ()
    ) -> None:
        self.ibanlar = frozenset(
            _sadelestir(i).replace(" ", "") for i in ibanlar if i.strip()
        )
        self.adlar = frozenset(_sadelestir(a) for a in adlar if a.strip())

    def saglar(self, aday: Any) -> bool:
        if not self.ibanlar and not self.adlar:
            return False
        karsi = _sadelestir(getattr(aday, "karsi_taraf", "") or "")
        aciklama = _sadelestir(getattr(aday, "aciklama", "") or "")
        if karsi and karsi in self.adlar:
            return True
        bosluksuz = (karsi + " " + aciklama).replace(" ", "")
        if any(iban and iban in bosluksuz for iban in self.ibanlar):
            return True
        return any(ad and ad in aciklama for ad in self.adlar)

    def metin(self) -> str:
        return "kendi hesabına transfer"


class KarsiTarafIcerir(Belirtim):
    def __init__(self, parca: str) -> None:
        self.parca = parca
        self._aranan = _sadelestir(parca)

    def saglar(self, aday: Any) -> bool:
        return self._aranan in _sadelestir(getattr(aday, "karsi_taraf", "") or "")

    def metin(self) -> str:
        return f"karşı taraf '{self.parca}' içerir"


class KanalEsittir(Belirtim):
    def __init__(self, kanal: str) -> None:
        self.kanal = kanal
        self._aranan = _sadelestir(kanal)

    def saglar(self, aday: Any) -> bool:
        return _sadelestir(getattr(aday, "kanal", "") or "") == self._aranan

    def metin(self) -> str:
        return f"kanal = {self.kanal}"


class TutarAraliginda(Belirtim):
    """Kuruş cinsinden kapalı aralık. `None` sınırsız demektir."""

    def __init__(self, alt: int | None = None, ust: int | None = None) -> None:
        if alt is not None and ust is not None and alt > ust:
            raise ValueError(f"alt ({alt}) üstten ({ust}) büyük olamaz")
        self.alt, self.ust = alt, ust

    def saglar(self, aday: Any) -> bool:
        kurus = getattr(aday, "tutar_kurus", None)
        if kurus is None:
            # SESSİZCE False DÖNÜLMEZ. Tutar hiçbir nesnede isteğe bağlı
            # değildir; yoksa bu bir programlama hatasıdır ve bütçe
            # toplamını sessizce sıfırlar.
            raise BelirtimUygulanamaz(
                f"{type(aday).__name__} nesnesinde 'tutar_kurus' yok; "
                "TutarAraliginda uygulanamaz"
            )
        if self.alt is not None and kurus < self.alt:
            return False
        if self.ust is not None and kurus > self.ust:
            return False
        return True

    def metin(self) -> str:
        alt = "-∞" if self.alt is None else f"{self.alt / 100:.2f}"
        ust = "+∞" if self.ust is None else f"{self.ust / 100:.2f}"
        return f"tutar [{alt}, {ust}] aralığında"


class YonEsittir(Belirtim):
    def __init__(self, yon: str) -> None:
        self.yon = yon.upper()

    def saglar(self, aday: Any) -> bool:
        gelen = getattr(aday, "yon", None)
        return getattr(gelen, "value", str(gelen)) == self.yon

    def metin(self) -> str:
        return f"yön = {self.yon}"
