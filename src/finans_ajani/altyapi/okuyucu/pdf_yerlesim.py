"""PDF metnini KONUMUYLA okur: sayfa -> satır -> hücre.

`pdf_dusuk_seviye.extract` metni dosyadaki yazılış sırasıyla verir. Kart
özetlerinde bu yetmez: her hücre ayrı ayrı yerleştirilir ve yazılış sırası
okuma sırası değildir. Burada her metin parçasının sayfadaki yeri
hesaplanır, aynı hizadakiler satır, aralarında boşluk olanlar ayrı hücre
sayılır. Genişlikler fontun kendi tablosundan okunur.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from finans_ajani.altyapi.okuyucu.pdf_dusuk_seviye import (
    PDF,
    parse_dict_keys,
    parse_tounicode,
)
from finans_ajani.altyapi.okuyucu.pdf_metin import (
    PdfOkunamadi,
    pdf_denetle,
)

Matris = tuple[float, float, float, float, float, float]
_BIRIM: Matris = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
_GLIFLER = {
    "Gbreve": "Ğ", "gbreve": "ğ", "Idotaccent": "İ", "Idot": "İ",
    "dotlessi": "ı", "Scedilla": "Ş", "scedilla": "ş", "Ccedilla": "Ç",
    "ccedilla": "ç", "Odieresis": "Ö", "odieresis": "ö", "Udieresis": "Ü",
    "udieresis": "ü", "space": " ", "period": ".", "comma": ",",
    "slash": "/", "hyphen": "-", "minus": "-", "plus": "+", "colon": ":",
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
}
_SIMGE = re.compile(
    rb"\s+|%[^\r\n]*|(?P<sayi>[+-]?(?:\d+\.?\d*|\.\d+))"
    rb"|/(?P<ad>[^\s/\[\]<>(){}%]*)|(?P<sozluk><<|>>)"
    rb"|<(?P<onalti>[0-9A-Fa-f\s]*)>|(?P<ac>\()|(?P<dizi>[\[\]])"
    rb"|(?P<islec>[A-Za-z'\"][A-Za-z0-9*'\"]*)|.", re.S,
)
_KACIS = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}


@dataclass(frozen=True, slots=True)
class Hucre:
    sol: float
    sag: float
    metin: str


@dataclass(slots=True)
class _Parca:
    sol: float
    sag: float
    y: float
    boy: float
    metin: str


def _carp(a: Matris, b: Matris) -> Matris:
    return (
        a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3],
        a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3],
        a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5],
    )


def _dizge(ham: bytes, i: int) -> tuple[bytes, int]:
    """Açılış parantezinden sonrasını okur; iç içe parantez ve kaçış çözülür."""
    cikti, derinlik = bytearray(), 1
    while i < len(ham):
        c = ham[i:i + 1]
        i += 1
        if c == b"\\":
            sonraki = ham[i:i + 1]
            sekizli = re.match(rb"[0-7]{1,3}", ham[i:i + 3])
            if sekizli:
                cikti.append(int(sekizli.group(), 8) & 0xFF)
                i += len(sekizli.group())
            else:
                i += 1
                if sonraki not in (b"\n", b"\r"):
                    cikti += _KACIS.get(sonraki, sonraki)
            continue
        if c == b"(":
            derinlik += 1
        elif c == b")":
            derinlik -= 1
            if not derinlik:
                break
        cikti += c
    return bytes(cikti), i


def _komutlar(ham: bytes):
    """İçerik akışını (işleç, işlenenler) çiftlerine ayırır."""
    yigin: list = []
    dizi: list | None = None
    i = 0
    while i < len(ham):
        m = _SIMGE.match(ham, i)
        i = m.end()
        tur = m.lastgroup
        if tur is None or tur == "sozluk":
            continue
        if tur == "dizi":
            if m.group() == b"[":
                dizi = []
            elif dizi is not None:
                yigin.append(dizi)
                dizi = None
            continue
        if tur == "islec":
            ad = m.group().decode("latin-1")
            if ad == "BI":          # satır içi görüntü: ikili veri, atla
                son = re.compile(rb"\sEI\s").search(ham, i)
                i = son.end() if son else len(ham)
            else:
                yield ad, yigin
            yigin = []
            continue
        if tur == "sayi":
            deger = float(m.group())
        elif tur == "ad":
            deger = m.group("ad")
        elif tur == "ac":
            deger, i = _dizge(ham, i)
        else:
            onalti = re.sub(rb"\s", b"", m.group("onalti"))
            deger = bytes.fromhex((onalti + b"0" * (len(onalti) % 2)).decode())
        (yigin if dizi is None else dizi).append(deger)


def _sayilar(ham: bytes | None) -> list[float]:
    return [float(s) for s in re.findall(rb"[+-]?\d*\.?\d+", ham or b"")]


class _Font:
    def __init__(self, pdf: PDF, no: int) -> None:
        govde = pdf.objs.get(no, (b"", None))[0]
        alan = parse_dict_keys(govde.strip().removeprefix(b"<<"))
        esleme = re.fullmatch(rb"(\d+)\s+\d+\s+R", alan.get(b"ToUnicode", b""))
        self.esleme = parse_tounicode(
            pdf.stream_of(int(esleme.group(1)))) if esleme else {}
        self.ikili = alan.get(b"Subtype", b"") == b"" and b"/Type0" in govde
        self.genislik: dict[int, float] = {}
        self.varsayilan = 500.0
        if self.ikili:
            self._cid_genislikleri(pdf, alan)
        else:
            ilk = int((_sayilar(alan.get(b"FirstChar")) or [0])[0])
            self.genislik = dict(enumerate(
                _sayilar(pdf.deref(alan.get(b"Widths"))), ilk))
            if not self.genislik and b"/Courier" in govde:
                self.varsayilan = 600.0
            self._farklar(pdf.deref(alan.get(b"Encoding")) or b"")

    def _cid_genislikleri(self, pdf: PDF, alan: dict) -> None:
        liste = pdf.deref(alan.get(b"DescendantFonts")) or b""
        no = re.search(rb"(\d+)\s+\d+\s+R", liste)
        alt = pdf.objs.get(int(no.group(1)), (b"",))[0] if no else liste
        alt_alan = parse_dict_keys(alt.strip().removeprefix(b"<<"))
        self.varsayilan = (_sayilar(alt_alan.get(b"DW")) or [1000.0])[0]
        w = pdf.deref(alt_alan.get(b"W")) or b""
        for m in re.finditer(
            rb"(\d+)\s*\[([^\]]*)\]|(\d+)\s+(\d+)\s+([\d.]+)",
            w.strip().removeprefix(b"["),
        ):
            if m.group(1):
                self.genislik.update(
                    enumerate(_sayilar(m.group(2)), int(m.group(1))))
            else:
                ilk, son = int(m.group(3)), min(int(m.group(4)), 65535)
                for kod in range(ilk, son + 1):
                    self.genislik[kod] = float(m.group(5))

    def _farklar(self, kodlama: bytes) -> None:
        m = re.search(rb"/Differences\s*\[(.*?)\]", kodlama, re.S)
        kod = 0
        for sayi, ad in re.findall(rb"(\d+)|/([^\s/\[\]]+)",
                                   m.group(1) if m else b""):
            if sayi:
                kod = int(sayi)
                continue
            metin = ad.decode("latin-1")
            harf = _GLIFLER.get(metin, metin if len(metin) == 1 else None)
            if harf:
                self.esleme.setdefault(kod, harf)
            kod += 1

    def coz(self, ham: bytes) -> list[tuple[str, float, bool]]:
        """(harf, genişlik, boşluk mu) — genişlik binde birim."""
        if self.ikili:
            kodlar = [int.from_bytes(ham[i:i + 2], "big")
                      for i in range(0, len(ham) - 1, 2)]
        else:
            kodlar = list(ham)
        sonuc = []
        for kod in kodlar:
            harf = self.esleme.get(kod)
            if harf is None:
                harf = "" if self.ikili else bytes([kod]).decode(
                    "cp1254", "ignore")
            sonuc.append((harf, self.genislik.get(kod, self.varsayilan),
                          kod == 32 and not self.ikili))
        return sonuc


class _Okuyucu:
    def __init__(self, ham: bytes) -> None:
        self.pdf = PDF(ham)
        self.fontlar: dict[int, _Font] = {}
        self.parcalar: list[_Parca] = []

    def _alan(self, no: int) -> dict:
        govde = self.pdf.objs.get(no, (b"", None))[0]
        return parse_dict_keys(govde.strip().removeprefix(b"<<"))

    def _sozluk(self, deger: bytes | None) -> dict:
        ham = (self.pdf.deref(deger) or b"").strip()
        return parse_dict_keys(ham.removeprefix(b"<<"))

    def sayfalar(self) -> list[tuple[int, bytes | None]]:
        """(sayfa no, kaynaklar) — kaynak üst düğümden MİRAS kalabilir."""
        bulunan: list[tuple[int, bytes | None]] = []
        gorulen: set[int] = set()

        def gez(no: int, miras: bytes | None) -> None:
            if no in gorulen or len(gorulen) > 5000:
                return
            gorulen.add(no)
            alan = self._alan(no)
            kaynak = alan.get(b"Resources", miras)
            if b"Kids" in alan:
                kids = self.pdf.deref(alan[b"Kids"]) or b""
                for m in re.finditer(rb"(\d+)\s+\d+\s+R", kids):
                    gez(int(m.group(1)), kaynak)
            else:
                bulunan.append((no, kaynak))

        for no, (govde, _) in list(self.pdf.objs.items()):
            if re.search(rb"/Type\s*/Catalog", govde):
                m = re.search(rb"/Pages\s+(\d+)\s+\d+\s+R", govde)
                if m:
                    gez(int(m.group(1)), None)
        return bulunan

    def sayfa_oku(self, no: int, kaynak: bytes | None) -> list[_Parca]:
        self.parcalar = []
        icerik = self._alan(no).get(b"Contents", b"")
        tek = re.fullmatch(rb"(\d+)\s+\d+\s+R", icerik)
        if tek and self.pdf.stream_of(int(tek.group(1))) is None:
            icerik = self.pdf.deref(icerik) or b""     # diziye başvuru
        akis = b"\n".join(
            self.pdf.stream_of(int(m.group(1))) or b""
            for m in re.finditer(rb"(\d+)\s+\d+\s+R", icerik))
        self._calistir(akis, kaynak, _BIRIM, 0)
        return self.parcalar

    def _font(self, fontlar: dict, ad: bytes) -> _Font | None:
        m = re.match(rb"(\d+)\s+\d+\s+R", fontlar.get(ad, b""))
        if not m:
            return None
        no = int(m.group(1))
        if no not in self.fontlar:
            self.fontlar[no] = _Font(self.pdf, no)
        return self.fontlar[no]

    def _calistir(self, akis: bytes, kaynak, ctm: Matris, derinlik: int):
        kaynaklar = self._sozluk(kaynak)
        fontlar = self._sozluk(kaynaklar.get(b"Font"))
        nesneler = self._sozluk(kaynaklar.get(b"XObject"))
        # font, boy, harf arası, sözcük arası, yatay ölçek, satır arası
        durum = [None, 1.0, 0.0, 0.0, 1.0, 0.0]
        yigin: list = []
        tm = satir = _BIRIM

        def yaz(ham: bytes) -> None:
            nonlocal tm
            font, boy, harf_arasi, sozcuk_arasi, olcek, _ = durum
            if font is None:
                return
            metin, ilerleme = "", 0.0
            for harf, genislik, bosluk in font.coz(ham):
                metin += harf
                ilerleme += (genislik / 1000 * boy + harf_arasi
                             + (sozcuk_arasi if bosluk else 0)) * olcek
            bas = _carp(tm, ctm)
            tm = _carp((1, 0, 0, 1, ilerleme, 0), tm)
            son = _carp(tm, ctm)
            # Yan yatmış yazı (kenar notu) satırlara karışmasın.
            if metin and abs(bas[1]) <= abs(bas[0]):
                self.parcalar.append(_Parca(
                    min(bas[4], son[4]), max(bas[4], son[4]), bas[5],
                    abs(boy * bas[3]) or 1.0, metin))

        def kaydir(x: float, y: float) -> None:
            nonlocal tm, satir
            tm = satir = _carp((1, 0, 0, 1, x, y), satir)

        for islec, a in _komutlar(akis):
            try:
                if islec == "q":
                    yigin.append((ctm, durum.copy()))
                elif islec == "Q" and yigin:
                    ctm, durum = yigin.pop()
                elif islec == "cm":
                    ctm = _carp(tuple(a[-6:]), ctm)
                elif islec == "BT":
                    tm = satir = _BIRIM
                elif islec == "Tf":
                    durum[0], durum[1] = self._font(fontlar, a[-2]), a[-1]
                elif islec in ("Tc", "Tw", "TL"):
                    durum[{"Tc": 2, "Tw": 3, "TL": 5}[islec]] = a[-1]
                elif islec == "Tz":
                    durum[4] = a[-1] / 100
                elif islec == "Tm":
                    tm = satir = tuple(a[-6:])
                elif islec in ("Td", "TD"):
                    if islec == "TD":
                        durum[5] = -a[-1]
                    kaydir(a[-2], a[-1])
                elif islec == "T*":
                    kaydir(0, -durum[5])
                elif islec == "Tj":
                    yaz(a[-1])
                elif islec in ("'", '"'):
                    if islec == '"':
                        durum[3], durum[2] = a[-3], a[-2]
                    kaydir(0, -durum[5])
                    yaz(a[-1])
                elif islec == "TJ":
                    for oge in a[-1]:
                        if isinstance(oge, bytes):
                            yaz(oge)
                        else:
                            kayma = -oge / 1000 * durum[1] * durum[4]
                            tm = _carp((1, 0, 0, 1, kayma, 0), tm)
                elif islec == "Do" and derinlik < 8:
                    m = re.match(rb"(\d+)", nesneler.get(a[-1], b""))
                    alan = self._alan(int(m.group(1))) if m else {}
                    if alan.get(b"Subtype") == b"" or b"BBox" in alan:
                        ic = _sayilar(alan.get(b"Matrix")) or list(_BIRIM)
                        self._calistir(
                            self.pdf.stream_of(int(m.group(1))) or b"",
                            alan.get(b"Resources", kaynak),
                            _carp(tuple(ic[:6]), ctm), derinlik + 1)
            except (IndexError, TypeError, ValueError):
                continue        # bozuk tek komut sayfanın kalanını düşürmesin


def _satirlara_ayir(parcalar: list[_Parca]) -> list[list[Hucre]]:
    satirlar: list[list[_Parca]] = []
    for p in sorted(parcalar, key=lambda p: -p.y):
        if satirlar and abs(satirlar[-1][0].y - p.y) <= max(
            1.5, 0.35 * min(p.boy, satirlar[-1][0].boy)
        ):
            satirlar[-1].append(p)
        else:
            satirlar.append([p])
    return [h for s in satirlar if (h := _hucrele(s))]


def _hucrele(satir: list[_Parca]) -> list[Hucre]:
    hucreler: list[Hucre] = []
    for p in sorted(satir, key=lambda p: p.sol):
        if not p.metin.strip():
            continue
        if hucreler:
            son = hucreler[-1]
            ara = p.sol - son.sag
            if (abs(p.sol - son.sol) < 1 and p.metin == son.metin):
                continue        # gölge/kalın için iki kez basılmış metin
            if ara < 0.9 * p.boy:
                # Belirgin çakışma da iki ayrı metindir (taşan hücre).
                bosluk = "" if -0.3 < ara / p.boy <= 0.15 else " "
                hucreler[-1] = Hucre(son.sol, max(son.sag, p.sag),
                                     son.metin + bosluk + p.metin)
                continue
        hucreler.append(Hucre(p.sol, p.sag, p.metin))
    return [Hucre(h.sol, h.sag, " ".join(h.metin.split())) for h in hucreler]


def satirlari_cikar(ham: bytes) -> list[list[Hucre]]:
    """Bütün sayfaların satırları, yukarıdan aşağıya."""
    pdf_denetle(ham)
    try:
        okuyucu = _Okuyucu(ham)
        satirlar = [
            s for no, kaynak in okuyucu.sayfalar()
            for s in _satirlara_ayir(okuyucu.sayfa_oku(no, kaynak))
        ]
    except Exception as hata:  # bozuk PDF çok çeşitli hata üretebilir
        raise PdfOkunamadi(
            f"PDF çözümlenemedi: {type(hata).__name__}") from hata
    if not satirlar:
        raise PdfOkunamadi(
            "PDF'te seçilebilir metin yok; taranmış görüntü olabilir")
    return satirlar
