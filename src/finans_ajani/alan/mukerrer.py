"""Aynı ekstre iki kez mi sayılıyor? — idempotentliğin 4. seviyesi (ADR-0023).

İlk üç seviye TEK hesabın içinde çalışır; hesap, doğal anahtarın parçasıdır.
Aynı ekstre iki ayrı hesap adıyla (ya da biri PDF, biri CSV olarak)
yüklenince anahtarlar tutmaz ve her harcama iki kez sayılır.

Burada satır değil EKSTRE karşılaştırılır. Tek bir işlemin gün ve tutarının
iki hesapta aynı olması olağandır; bir ekstrenin çoğunun aynı olması değildir.
Açıklamaya bakılmaz: banka aynı işlemi PDF'te ve CSV'de farklı yazar.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence

from finans_ajani.alan.deger_nesneleri.normalizasyon import normalize_aciklama
from finans_ajani.alan.varliklar.islem import Islem

ESIK = 0.8
EN_AZ_ORTAK = 5


def _iz(satir) -> tuple:
    return satir.tarih, satir.tutar.kurus, satir.yon


def _ayni_ekstre_mi(a: Sequence, b: Sequence) -> bool:
    ortak = (Counter(map(_iz, a)) & Counter(map(_iz, b))).total()
    return ortak >= max(EN_AZ_ORTAK, ESIK * min(len(a), len(b)))


def baska_hesaptakileri_ayikla(satirlar: Sequence, mevcut: Iterable[Islem]):
    """(yeni satırlar, başka hesapta zaten kayıtlı olanların sayısı)

    `mevcut`: aynı dönemde BAŞKA hesaplardaki işlemler.
    """
    belgeler: dict[tuple, list[Islem]] = defaultdict(list)
    for islem in mevcut:
        belgeler[islem.hesap_id, islem.kaynak_ekstre_ozeti].append(islem)
    kayitli: Counter = Counter()
    for islemler in belgeler.values():
        if _ayni_ekstre_mi(satirlar, islemler):
            # Toplam değil EN BÜYÜK: iki eski kopya, iki ayrı harcama etmez.
            kayitli |= Counter(map(_iz, islemler))
    kalan = []
    for satir in satirlar:
        if kayitli[_iz(satir)] > 0:
            kayitli[_iz(satir)] -= 1
        else:
            kalan.append(satir)
    return tuple(kalan), len(satirlar) - len(kalan)


def ikinci_kopyayi_ayikla(satirlar: Sequence):
    """Listeyi baştan sona iki kez basan belgede ikinci kopyayı atar.

    Yalnızca İSTİSNASIZ her satır çift sayıda geçiyorsa devreye girer; tek
    başına iki kez geçen bir işlem (aynı gün iki kahve) gerçektir.
    """
    def anahtar(satir):
        return *_iz(satir), normalize_aciklama(satir.aciklama)

    sayilar = Counter(map(anahtar, satirlar))
    if (len(sayilar) < EN_AZ_ORTAK
            or any(adet % 2 for adet in sayilar.values())):
        return tuple(satirlar), 0
    kota = {a: adet // 2 for a, adet in sayilar.items()}
    kalan = []
    for satir in satirlar:
        if kota[anahtar(satir)] > 0:
            kota[anahtar(satir)] -= 1
            kalan.append(satir)
    return tuple(kalan), len(satirlar) - len(kalan)


def kayitli_tekrarlar(islemler: Iterable[Islem]) -> list[tuple[Islem, Islem]]:
    """(fazla kopya, korunacak işlem) çiftleri — önceden kaydedilmiş veri için.

    Elle düzeltilmiş kopya varsa o korunur.
    """
    belgeler: dict[tuple, list[Islem]] = defaultdict(list)
    for islem in islemler:
        belgeler[islem.hesap_id, islem.kaynak_ekstre_ozeti].append(islem)
    ciftler: list[tuple[Islem, Islem]] = []
    islenen: list[tuple[str, list[Islem]]] = []
    for (hesap, _), grup in belgeler.items():
        tek, fazla = ikinci_kopyayi_ayikla(grup)
        if fazla:
            ciftler += _esle(
                [i for i in grup if not any(i is t for t in tek)], tek)
        kalan = list(tek)
        for diger_hesap, digerleri in islenen:
            if diger_hesap != hesap and _ayni_ekstre_mi(kalan, digerleri):
                yeni = _esle(kalan, digerleri)
                ciftler += yeni
                cikan = {f.islem_anahtari for f, _ in yeni}
                kalan = [i for i in kalan if i.islem_anahtari not in cikan]
        islenen.append((hesap, kalan))
    return [(k, f) if f.kategori_kaynagi == "ELLE" != k.kategori_kaynagi
            else (f, k) for f, k in ciftler]


def _esle(fazlalar, korunanlar) -> list[tuple[Islem, Islem]]:
    bekleyen: dict[tuple, list[Islem]] = defaultdict(list)
    for islem in korunanlar:
        bekleyen[_iz(islem)].append(islem)
    return [(f, bekleyen[_iz(f)].pop(0)) for f in fazlalar if bekleyen[_iz(f)]]
