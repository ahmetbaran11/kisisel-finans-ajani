"""Açıklama normalizasyonu — doğal anahtarın en kırılgan bileşeni.

NEDEN bu desenler siliniyor (h4/h5: "açıklayıcı yorum" meşru türlerden biridir;
kod NE yaptığını söyler, yorum NEDEN'ini):

Banka, aynı işlemi her indirişinde açıklamanın içine değişken gürültü koyabilir
(işlem saati, terminal numarası, dekont numarası). Bu gürültü temizlenmezse
aynı işlem her ekstrede FARKLI bir doğal anahtar üretir ve mükerrer kayıt oluşur.
Fazla agresif temizlik ise farklı işlemleri tek gruba düşürür; oradaki veri
kaybını çok kümeli (multiset) sayım önler — bkz. dogal_anahtar.py.

Desen listesi SÜRÜMLÜDÜR. Liste değişirse geçmiş anahtarlar yeniden
üretilemeyeceği için ANAHTAR_SURUMU artırılmalı ve geçiş (migrasyon) adımı
çalıştırılmalıdır. Sessizce değiştirmek, aylar sonra bütçe raporunda ortaya
çıkan bir mükerrer kayıt dalgası demektir (ADR-0009, eksi maddesi).
"""
from __future__ import annotations

import re
import unicodedata

# Bu sabit, gürültü deseni listesi VEYA katlama kuralı HER değiştiğinde
# artırılmalıdır.
#   1 -> ilk sürüm.
#   2 -> Türkçe I/İ tuzağı düzeltildi: küçültme yerine KATLAMA kullanılıyor.
#        Banka aynı işyerini bir ay "MIGROS" (ASCII I), bir ay "MİGROS" yazarsa
#        sürüm 1 iki FARKLI anahtar üretiyordu ve işlem mükerrer kaydediliyordu.
ANAHTAR_SURUMU = "2"

_GURULTU_DESENLERI: tuple[tuple[str, str], ...] = (
    ("saat damgası", r"\b\d{2}:\d{2}(:\d{2})?\b"),
    ("terminal / POS no", r"\b(TERM|POS)\s*\d+\b"),
    ("taksit eki", r"\(\s*\d+\s*/\s*\d+\s*\)"),
    ("kart maskesi", r"\*{2,}\s*\d{2,4}"),
    ("dekont / işlem no", r"\b(DEKONT|ISL|FIS|REF)\s*(NO)?\s*[:\-]?\s*\w+"),
    ("tarih damgası", r"\b\d{2}[./]\d{2}[./]\d{2,4}\b"),
)

_DERLENMIS = tuple(
    (ad, re.compile(desen, re.IGNORECASE)) for ad, desen in _GURULTU_DESENLERI
)

# Türkçe'ye duyarlı küçültme: I -> ı, İ -> i. DİLBİLGİSEL olarak doğrudur
# ama KİMLİK üretmek için yanlıştır; aşağıdaki açıklamaya bakınız.
_TR_KUCUK = str.maketrans({"I": "ı", "İ": "i", "Ş": "ş", "Ğ": "ğ", "Ü": "ü",
                           "Ö": "ö", "Ç": "ç"})

# Katlama tablosu: Türkçe'ye özgü harfleri ASCII karşılığına indirger.
# ı ve ğ, Unicode NFKD ile ayrışmaz (birleştirici işaret taşımazlar), bu yüzden
# açıkça yazılmaları gerekir.
_KATLAMA = str.maketrans({
    "ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g",
    "ü": "u", "Ü": "u", "ö": "o", "Ö": "o", "ç": "c", "Ç": "c",
    "â": "a", "Â": "a", "î": "i", "Î": "i", "û": "u", "Û": "u",
})


def turkce_kucult(metin: str) -> str:
    """Türkçe dilbilgisine uygun küçültme: I -> ı, İ -> i.

    KİMLİK ÜRETMEK İÇİN KULLANILMAZ. Sebebi acı bir ders: bankalar işyeri
    adını ASCII ile yazar ("MIGROS"), oysa sözcüğün Türkçe büyük hâli
    "MİGROS"tur. Dilbilgisel küçültme ilkini "mıgros", ikincisini "migros"
    yapar ve aynı market iki ayrı işyeri sanılır. Fonksiyon, farkı anlatmak
    ve karşılaştırma testinde kullanılmak üzere duruyor.
    """
    return metin.translate(_TR_KUCUK).lower()


def aksani_sadelestir(metin: str) -> str:
    """Birleştirici işaretleri atar (é -> e). ı/ğ için yetmez; bkz. `katla`."""
    ayrik = unicodedata.normalize("NFKD", metin)
    return "".join(k for k in ayrik if not unicodedata.combining(k))


def katla(metin: str) -> str:
    """Karşılaştırma için metni ASCII'ye katlar — "ı" ile "i" AYNI sayılır.

    Kimlik ve eşleştirme işlerinin ORTAK temelidir: hem doğal anahtar hem de
    kural eşleştirmesi bunu kullanır, yoksa ikisi aynı metni farklı görür.
    Katlama bilgi KAYBEDER ("sık" ile "sik" aynı olur); banka açıklamalarında
    bu riskin bedeli, mükerrer kayıt riskinden düşüktür.
    """
    return aksani_sadelestir(metin.translate(_KATLAMA).lower())


def normalize_aciklama(ham: str) -> str:
    """Banka açıklamasını karşılaştırılabilir biçime indirger.

    Adımlar sırayla: gürültü desenlerini sil -> ASCII'ye katla ->
    noktalamayı boşluğa çevir -> çoklu boşluğu teke indir.
    """
    metin = ham or ""
    for _ad, desen in _DERLENMIS:
        metin = desen.sub(" ", metin)
    metin = katla(metin)
    metin = re.sub(r"[^\w\s]", " ", metin, flags=re.UNICODE)
    metin = re.sub(r"\s+", " ", metin).strip()
    return metin


_ILLER = frozenset("""adana adiyaman afyon afyonkarahisar agri aksaray amasya
ankara antalya ardahan artvin aydin balikesir bartin batman bayburt bilecik
bingol bitlis bolu burdur bursa canakkale cankiri corum denizli diyarbakir
duzce edirne elazig erzincan erzurum eskisehir gaziantep giresun gumushane
hakkari hatay igdir isparta istanbul izmir kahramanmaras maras karabuk karaman
kars kastamonu kayseri kilis kirikkale kirklareli kirsehir kocaeli konya
kutahya malatya manisa mardin mersin icel mugla mus nevsehir nigde ordu
osmaniye rize sakarya samsun sanliurfa siirt sinop sirnak sivas tekirdag tokat
trabzon tunceli urfa usak van yalova yozgat zonguldak""".split())


def _yer_mi(sozcuk: str) -> bool:
    """İl adı ya da sonuna il yapışmış kesik ilçe ("CANKAANKARA")."""
    return any(sozcuk == il or (len(il) > 3 and sozcuk.endswith(il))
               for il in _ILLER)


def isyeri_anahtari(ham: str) -> str:
    """Aynı işyerinin farklı işlemlerini tek ada indirger.

    `normalize_aciklama`dan farkı: şube, sipariş ve terminal numaraları da
    atılır; kart ekstresinin "AD NO İL İLÇE TR" biçimindeyse yer adı da.
    Doğal anahtarda KULLANILMAZ; orada numara iki işlemi ayırabilir.
    """
    metin = normalize_aciklama(ham)
    sozcukler = [s for s in metin.split() if not s.isdigit()]
    # Banka alanı kırpınca ülke kodu ile yapışır: "KAHRAMANMARASTR".
    if sozcukler and sozcukler[-1][-2:] == "tr" and sozcukler[-1][:-2] in _ILLER:
        sozcukler[-1:] = [sozcukler[-1][:-2], "tr"]
    # Yer adı YALNIZCA ülke kodu varsa atılır: "METRO ISTANBUL" bir addır.
    if len(sozcukler) > 1 and sozcukler[-1] == "tr":
        sozcukler.pop()
        while len(sozcukler) > 1 and _yer_mi(sozcukler[-1]):
            sozcukler.pop()
    return " ".join(dict.fromkeys(sozcukler)) or metin


def silinen_desen_adlari() -> tuple[str, ...]:
    """Dokümantasyon ve test için: hangi gürültü türleri temizleniyor."""
    return tuple(ad for ad, _ in _GURULTU_DESENLERI)
