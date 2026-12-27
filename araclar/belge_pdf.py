"""Belgeleri okunabilir PDF'lere basar.

    python araclar/belge_pdf.py                 # hepsi
    python araclar/belge_pdf.py diyagramlar     # yalnız biri

İki PDF üretilir:
  diyagramlar.pdf  — C4 ve 4+1 belgeleri, görselleriyle
  kararlar.pdf     — takas tablosu, kalıp fişleri, bütün ADR'ler, sözlükçe

NEDEN VAR. Belgeler Markdown'dır ve GitHub'da düzgün görünür.
Ama bir Markdown dosyası ÇİFT TIKLAYARAK açıldığında ne görüneceği
bilgisayardan bilgisayara değişir: kimi görüntüleyici tabloyu düz metin
basar, kimi resmi hiç göstermez, kimi ham HTML'i ekrana döker. Teslim
edilen belgenin nasıl görüneceği okuyanın kurulumuna bırakılamaz.
PDF'te bu sorun yoktur.

NE BASILIR. Aşağıdaki PDFLER listesinde adı geçen belgeler. Diyagram
belgeleri yanlarındaki SVG'lerle birlikte basılır; Mermaid KAYNAK
blokları basılmaz, çünkü PDF'te kimse okumaz ve yalnızca sayfaları
şişirir — kaynak zaten belgenin kendisinde duruyor.

NEDEN ELDE YAZILMIŞ ÇEVİRİCİ. Projenin kuralı harici bağımlılık
kullanmamaktır (ADR-0002). Burada çevrilmesi gereken Markdown alt kümesi
dardır ve belgelerin hepsi aynı elden çıkmıştır: başlık, paragraf, tablo,
liste, alıntı, çit, resim, yatay çizgi ve satır içi kalın/italik/kod/
bağlantı. Genel amaçlı bir Markdown kütüphanesi bu iş için fazla.

GÖRSELLER GÖMÜLMEZ, BAĞLANILIR. SVG'ler `<img>` ile çağrılır, HTML'in
içine yapıştırılmaz. Nedeni: Mermaid her SVG'ye aynı `diyagram` kimliğini
verir ve iç `<style>` bloklarını o kimliğe göre yazar. Aynı sayfaya iki
SVG yapıştırılırsa stiller birbirine karışır. `<img>` her birini ayrı
belge olarak çizer; çakışma olmaz.
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

KOK = Path(__file__).resolve().parents[1]
TESLIM = KOK / "docs" / "teslim"

# ADR dosyaları 0001'den başlayarak numaralı; elle yazmak yerine taranır,
# yoksa yeni bir ADR eklendiğinde liste sessizce geride kalır.
_ADRLER = tuple(
    sorted(
        y.relative_to(KOK).as_posix()
        for y in (KOK / "docs" / "adr").glob("[0-9]*.md")
        if y.name != "0000-sablon.md"
    )
)


class PdfTanimi(NamedTuple):
    dosya: str
    baslik: str
    altbaslik: str
    belgeler: tuple[str, ...]


# Sıra okuma sırasıdır, alfabe değil.
PDFLER = (
    PdfTanimi(
        "diyagramlar.pdf",
        "Mimari diyagramlar",
        "C4 modeli ve 4+1 görünümleri, akış diyagramlarıyla",
        # Önce sistem dışarıdan (C4), sonra içeriden (4+1).
        # README'ler kendi bölümlerinin kapağı gibi başa gelir.
        (
            "docs/c4/README.md",
            "docs/c4/c1-baglam.md",
            "docs/c4/c2-konteyner.md",
            "docs/c4/c3-bilesen.md",
            "docs/gorunumler/README.md",
            "docs/gorunumler/01-mantiksal.md",
            "docs/gorunumler/02-gelistirme.md",
            "docs/gorunumler/03-surec.md",
            "docs/gorunumler/04-fiziksel.md",
            "docs/gorunumler/05-senaryolar.md",
            "docs/gorunumler/06-durum.md",
            "docs/gorunumler/07-akis.md",
            "docs/gorunumler/08-web.md",
        ),
    ),
    PdfTanimi(
        "kararlar.pdf",
        "Mimari kararlar ve tasarım kalıpları",
        "Takas tablosu, 12 kalıp, bütün ADR'ler ve sözlükçe",
        # Önce NEYİN tartıldığı (takaslar), sonra NE kullanıldığı
        # (kalıplar), sonra NEDEN öyle karar verildiği (ADR'ler).
        # Şablon ve sözlükçe ek olarak sona konur.
        (
            "docs/trade-off.md",
            "docs/kaliplar/README.md",
            "docs/adr/README.md",
        )
        + _ADRLER
        + (
            "docs/adr/0000-sablon.md",
            "docs/sozlukce.md",
        ),
    ),
)

TARAYICI_ADAYLARI = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
)

STIL = """
@page { size: A4 portrait; margin: 17mm 15mm 15mm; }
* { box-sizing: border-box; -webkit-print-color-adjust: exact;
    print-color-adjust: exact; }
body {
  font-family: "Segoe UI", Calibri, system-ui, sans-serif;
  font-size: 10.3pt; line-height: 1.55; color: #15232e; margin: 0;
}
h1 {
  font-size: 19pt; color: #0f3d5c; margin: 0 0 4px;
  border-bottom: 2.5px solid #0f3d5c; padding-bottom: 7px;
  page-break-after: avoid;
}
h2 {
  font-size: 13.5pt; color: #0f3d5c; margin: 19px 0 6px;
  border-bottom: 1px solid #d7e3ea; padding-bottom: 4px;
  page-break-after: avoid;
}
h3 { font-size: 11.3pt; color: #0f3d5c; margin: 15px 0 5px;
     page-break-after: avoid; }
h4 { font-size: 10.5pt; color: #2b5068; margin: 12px 0 4px;
     page-break-after: avoid; }
p { margin: 7px 0; }
code {
  font-family: Consolas, "Courier New", monospace; font-size: 0.89em;
  background: #eef3f6; padding: 1px 5px; border-radius: 3px; color: #0b3550;
}
pre {
  font-family: Consolas, "Courier New", monospace; font-size: 9pt;
  background: #10212e; color: #e6eef3; padding: 10px 13px;
  border-radius: 5px; line-height: 1.45; margin: 9px 0;
  white-space: pre-wrap; overflow-wrap: break-word;
  page-break-inside: avoid;
}
pre code { background: none; color: inherit; padding: 0; }
table {
  border-collapse: collapse; width: 100%; font-size: 9.2pt; margin: 9px 0;
  page-break-inside: auto;
}
tr { page-break-inside: avoid; }
thead { display: table-header-group; }
th, td {
  border: 1px solid #cfdbe3; padding: 4.5px 8px; text-align: left;
  vertical-align: top;
}
th { background: #eef3f6; color: #0f3d5c; font-weight: 600; }
tbody tr:nth-child(even) { background: #f8fafb; }
blockquote {
  margin: 10px 0; padding: 8px 14px; background: #f4f8fa;
  border-left: 4px solid #2b7bb9; color: #2b5068;
}
blockquote p { margin: 4px 0; }
ul, ol { margin: 7px 0; padding-left: 21px; }
li { margin: 4px 0; }
hr { border: none; border-top: 1px solid #d7e3ea; margin: 16px 0; }
.sekil { text-align: center; margin: 13px 0; page-break-inside: avoid; }
.sekil img { max-width: 100%; max-height: 215mm; }
/* Geniş diyagramlar kendi YATAY sayfalarına alınır. Dikey A4'te
   177 mm'ye sıkışan 4500 piksellik bir diyagramın yazısı 2 punto
   olur; kimse okuyamaz. Yatayda sayfa 277 mm olur. */
@page yatay { size: A4 landscape; margin: 11mm; }
.genis { page: yatay; page-break-before: always;
         text-align: center; }
.genis img { max-width: 100%; max-height: 176mm; }
.genis h3 { text-align: left; margin-top: 0; }
.kucuk-uyari {
  font-size: 8.5pt; color: #8a6a3a; background: #fdf7ec;
  border-left: 3px solid #c08a2e; padding: 5px 10px; margin: 7px auto 0;
  max-width: 190mm; text-align: left;
}
.sekil .yazi {
  font-size: 8.6pt; color: #5a6b76; margin-top: 5px; font-style: italic;
}
.belge { page-break-before: always; }
.belge:first-of-type { page-break-before: auto; }
.kapak { page-break-after: always; padding-top: 55mm; }
.kapak h1 { font-size: 27pt; border: none; }
.kapak .alt { font-size: 13pt; color: #5a6b76; margin-top: 10px; }
.kapak .kunye { font-size: 10pt; color: #7d8d98; margin-top: 40px;
                line-height: 1.9; }
.icindekiler { font-size: 10pt; }
.icindekiler td { border: none; padding: 3px 0; }
.icindekiler .no { color: #7d8d98; width: 26px; }
.not-kaynak {
  font-size: 8.8pt; color: #7d8d98; font-style: italic; margin: 6px 0 10px;
}
"""


def tarayici_bul() -> Path:
    for aday in TARAYICI_ADAYLARI:
        if Path(aday).exists():
            return Path(aday)
    raise SystemExit("Chrome ya da Edge bulunamadı; PDF basılamıyor.")


# --- Markdown -> HTML ----------------------------------------------------

_KOD = re.compile(r"`([^`]+)`")
_KALIN = re.compile(r"\*\*([^*]+)\*\*")
_ITALIK = re.compile(r"(?<![*\w])\*([^*\n]+)\*(?!\*)")
_BAGLANTI = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_RESIM = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")
_TABLO_AYRAC = re.compile(r"^\|[\s:|-]+\|?$")
_OLCU = re.compile(r'<svg[^>]*?width="(\d+)"[^>]*?height="(\d+)"')

# Mermaid yazıları SVG biriminde yaklaşık 16'dır. Sayfaya sığdırınca
# kaç puntoya düştüğü buradan hesaplanır; eşikler göz kararı değil,
# ölçüdür: 7 punto okunur, 6'nın altı okunmaz.
DIKEY_PT = 510          # dikey A4'te kullanılabilir genişlik (punto)
YATAY_PT = 756          # yatay A4'te kullanılabilir genişlik (punto)
YAZI_BIRIMI = 16
OKUNUR_PT = 7.0
COK_KUCUK_PT = 6.0


def yerlesim(svg: Path) -> tuple[bool, bool]:
    """(yatay sayfaya alınsın mı, çok küçük kaldı mı).

    Dosya okunamazsa diyagram dikey akışta bırakılır: biçimlendirme
    kararı yüzünden belge basılmasın diye.
    """
    try:
        olcu = _OLCU.search(svg.read_text(encoding="utf-8")[:600])
    except OSError:
        return False, False
    if not olcu:
        return False, False
    en = int(olcu.group(1))
    return (YAZI_BIRIMI * DIKEY_PT / en < OKUNUR_PT,
            YAZI_BIRIMI * YATAY_PT / en < COK_KUCUK_PT)


def satir_ici(metin: str) -> str:
    """Satır içi işaretlemeyi HTML'e çevirir.

    SIRA ÖNEMLİ. Önce kaçırma yapılır, sonra kod: kodun içindeki
    `**` yıldızları kalın sayılmamalı. Kod parçaları yer tutucuya
    alınır, diğer çevrimler yapılır, en sonda geri konur.
    """
    metin = html.escape(metin, quote=False)
    kodlar: list[str] = []

    def kod_sakla(e: re.Match[str]) -> str:
        kodlar.append(e.group(1))
        return f"\x00{len(kodlar) - 1}\x00"

    metin = _KOD.sub(kod_sakla, metin)
    # Bağlantı PDF'te tıklanamaz bir hedefe gidiyor olabilir (.md dosyası);
    # yalnızca METNİ gösterilir, adres atılır. Okuyan zaten PDF'te.
    metin = _BAGLANTI.sub(lambda e: e.group(1), metin)
    metin = _KALIN.sub(r"<b>\1</b>", metin)
    metin = _ITALIK.sub(r"<i>\1</i>", metin)
    for i, k in enumerate(kodlar):
        metin = metin.replace(f"\x00{i}\x00", f"<code>{k}</code>")
    return metin


_MADDE_SIZ = re.compile(r"^\s*[-*] ")
_MADDE_NUM = re.compile(r"^\s*\d+\. ")
# Bir maddenin ALTINDAKİ satır yeni bir blok başlatmıyorsa, o maddenin
# devamıdır. Bu olmadan satır kaydırılmış bir madde listeyi böler ve
# numaralandırma 1'e döner — PDF'te ADR-0009'da tam olarak bu oldu.
_YENI_BLOK = re.compile(r"^\s*(?:#|\||```|>|---|!\[|<)")


def _liste_yaz(satirlar: list[str], i: int, cikti: list[str]) -> int:
    """Bir listeyi yazar, satır kaydırmalarını maddeye katarak."""
    numarali = bool(_MADDE_NUM.match(satirlar[i]))
    desen = _MADDE_NUM if numarali else _MADDE_SIZ
    etiket = "ol" if numarali else "ul"
    maddeler: list[list[str]] = []

    while i < len(satirlar):
        s = satirlar[i]
        if desen.match(s):
            maddeler.append([desen.sub("", s, count=1).strip()])
            i += 1
            continue
        if not s.strip():
            # Boş satır listeyi bitirir — ARDINDAN yine aynı türde bir
            # madde gelmiyorsa. Gelirse liste "gevşek" liste olarak sürer.
            j = i
            while j < len(satirlar) and not satirlar[j].strip():
                j += 1
            if j < len(satirlar) and desen.match(satirlar[j]):
                i = j
                continue
            break
        if maddeler and not _YENI_BLOK.match(s) and not _MADDE_SIZ.match(s) \
                and not _MADDE_NUM.match(s):
            maddeler[-1].append(s.strip())
            i += 1
            continue
        break

    cikti.append(f"<{etiket}>")
    for madde in maddeler:
        cikti.append("<li>" + satir_ici(" ".join(madde)) + "</li>")
    cikti.append(f"</{etiket}>")
    return i


def _tablo_yaz(satirlar: list[str], cikti: list[str]) -> None:
    def hucreler(s: str) -> list[str]:
        return [h.strip() for h in s.strip().strip("|").split("|")]

    cikti.append('<table class="uzun">')
    cikti.append("<thead><tr>"
                 + "".join(f"<th>{satir_ici(h)}</th>" for h in hucreler(satirlar[0]))
                 + "</tr></thead>")
    cikti.append("<tbody>")
    for s in satirlar[2:]:
        cikti.append("<tr>"
                     + "".join(f"<td>{satir_ici(h)}</td>" for h in hucreler(s))
                     + "</tr>")
    cikti.append("</tbody></table>")


def markdown_cevir(metin: str, belge: Path) -> str:
    """Belgelerin kullandığı Markdown alt kümesini HTML'e çevirir."""
    satirlar = metin.splitlines()
    cikti: list[str] = []
    i = 0
    paragraf: list[str] = []

    def paragrafi_bitir() -> None:
        if paragraf:
            cikti.append("<p>" + satir_ici(" ".join(paragraf)) + "</p>")
            paragraf.clear()

    while i < len(satirlar):
        s = satirlar[i]

        # <details> bloğu: Mermaid kaynağını saklar. PDF'e girmez.
        if s.strip().startswith("<details"):
            paragrafi_bitir()
            while i < len(satirlar) and "</details>" not in satirlar[i]:
                i += 1
            i += 1
            continue

        # Diğer ham HTML satırları atlanır (belgelerde yalnızca
        # <details>/<summary> var; başkası çıkarsa görmezden gelinir).
        if s.strip().startswith("<") and not s.strip().startswith("<br"):
            i += 1
            continue

        if s.startswith("```"):
            paragrafi_bitir()
            dil = s[3:].strip()
            i += 1
            govde: list[str] = []
            while i < len(satirlar) and not satirlar[i].startswith("```"):
                govde.append(satirlar[i])
                i += 1
            i += 1
            if dil != "mermaid":        # Mermaid kaynağı PDF'e girmez
                icerik = html.escape("\n".join(govde), quote=False)
                cikti.append(f"<pre><code>{icerik}</code></pre>")
            continue

        resim = _RESIM.match(s)
        if resim:
            paragrafi_bitir()
            yol = (belge.parent / resim.group(2)).resolve()
            yatay, cok_kucuk = yerlesim(yol)
            sinif = "genis" if yatay else "sekil"
            uyari = ""
            if cok_kucuk:
                try:
                    goreli = yol.relative_to(KOK).as_posix()
                except ValueError:
                    goreli = yol.name
                uyari = (f'<div class="kucuk-uyari">Bu diyagram sayfaya '
                         f'sığması için çok küçüldü. Yakınlaştırarak ya da '
                         f'tam boyutlu dosyayı açarak okuyun: '
                         f'<code>{html.escape(goreli)}</code></div>')
            cikti.append(
                f'<div class="{sinif}"><img src="{yol.as_uri()}" '
                f'alt="{html.escape(resim.group(1))}">'
                f'<div class="yazi">{satir_ici(resim.group(1))}</div>'
                f'{uyari}</div>'
            )
            i += 1
            continue

        if s.startswith("#"):
            paragrafi_bitir()
            düzey = len(s) - len(s.lstrip("#"))
            cikti.append(f"<h{düzey}>{satir_ici(s[düzey:].strip())}"
                         f"</h{düzey}>")
            i += 1
            continue

        if s.startswith("|"):
            paragrafi_bitir()
            tablo = []
            while i < len(satirlar) and satirlar[i].startswith("|"):
                tablo.append(satirlar[i])
                i += 1
            if len(tablo) >= 2 and _TABLO_AYRAC.match(tablo[1]):
                _tablo_yaz(tablo, cikti)
            continue

        if _MADDE_SIZ.match(s) or _MADDE_NUM.match(s):
            paragrafi_bitir()
            i = _liste_yaz(satirlar, i, cikti)
            continue

        if s.startswith(">"):
            paragrafi_bitir()
            alinti: list[str] = []
            while i < len(satirlar) and satirlar[i].startswith(">"):
                alinti.append(satirlar[i].lstrip(">").strip())
                i += 1
            cikti.append("<blockquote><p>"
                         + satir_ici(" ".join(a for a in alinti if a))
                         + "</p></blockquote>")
            continue

        if re.match(r"^-{3,}$", s.strip()):
            paragrafi_bitir()
            cikti.append("<hr>")
            i += 1
            continue

        if not s.strip():
            paragrafi_bitir()
            i += 1
            continue

        paragraf.append(s.strip())
        i += 1

    paragrafi_bitir()
    return "\n".join(cikti)


def baslik_oku(metin: str) -> str:
    for s in metin.splitlines():
        if s.startswith("# "):
            return s[2:].strip()
    return "(başlıksız)"


def sayfa_kur(tanim: PdfTanimi) -> tuple[str, list[str]]:
    govdeler: list[str] = []
    basliklar: list[str] = []

    for yol in tanim.belgeler:
        belge = KOK / yol
        if not belge.exists():
            print(f"  [!] {yol} yok, atlandı")
            continue
        metin = belge.read_text(encoding="utf-8")
        basliklar.append(baslik_oku(metin))
        govde = markdown_cevir(metin, belge)
        govdeler.append(
            f'<div class="belge">{govde}\n'
            f'<div class="not-kaynak">Kaynak: {yol}</div></div>'
        )
        print(f"  [+] {yol}")

    icindekiler = "".join(
        f'<tr><td class="no">{n}.</td><td>{html.escape(b)}</td></tr>'
        for n, b in enumerate(basliklar, 1)
    )
    kapak = f"""<div class="kapak">
<h1>{html.escape(tanim.baslik)}</h1>
<div class="alt">{html.escape(tanim.altbaslik)}</div>
<div class="kunye">
  <b>Kişisel Finans Otomasyon Ajanı</b><br>
  Ahmet Baran Uçar — Yazılım Tasarımı ve Mimarisi<br>
  {len(basliklar)} belge · Aralık 2026
</div>
<table class="icindekiler" style="margin-top:28px">{icindekiler}</table>
</div>"""

    belge = ("<!DOCTYPE html>\n<html lang=\"tr\">\n<head>\n"
             "<meta charset=\"utf-8\">\n"
             f"<title>{html.escape(tanim.baslik)}</title>\n"
             f"<style>{STIL}</style>\n</head>\n<body>\n"
             + kapak + "\n" + "\n".join(govdeler) + "\n</body>\n</html>\n")
    return belge, basliklar


def bas(tanim: PdfTanimi, tarayici: Path) -> bool:
    print(f"\n--- {tanim.dosya} ---")
    belge, basliklar = sayfa_kur(tanim)
    if not basliklar:
        print("  Basılacak belge bulunamadı.")
        return False

    hedef = TESLIM / tanim.dosya
    calisma = Path(tempfile.mkdtemp(prefix="belge-pdf-"))
    try:
        ara = calisma / "belge.html"
        ara.write_text(belge, encoding="utf-8")
        hedef.parent.mkdir(parents=True, exist_ok=True)
        onceki = hedef.stat().st_mtime if hedef.exists() else 0.0
        sonuc = subprocess.run(
            [
                str(tarayici), "--headless", "--disable-gpu",
                "--no-pdf-header-footer",
                "--virtual-time-budget=20000",
                f"--print-to-pdf={hedef}",
                ara.as_uri(),
            ],
            capture_output=True,
            timeout=180,
        )
        # Eski bir dosyanın varlığı başarı sayılmaz: tarayıcı sessizce
        # çökerse dünkü PDF yerinde durur ve araç "başardım" der.
        if not hedef.exists() or hedef.stat().st_mtime <= onceki:
            print(sonuc.stderr.decode("utf-8", "replace")[-800:])
            print("  [!] PDF yazılamadı.")
            return False
    finally:
        shutil.rmtree(calisma, ignore_errors=True)

    ham = hedef.read_bytes()
    sayfa = len(re.findall(rb"/Type\s*/Page[^s]", ham))
    print(f"  => {hedef.relative_to(KOK)} — {sayfa} sayfa, "
          f"{len(ham) // 1024} KB")
    return True


def main(argumanlar: list[str]) -> int:
    istenen = argumanlar[0] if argumanlar else None
    if istenen:
        secili = tuple(t for t in PDFLER
                       if t.dosya.removesuffix(".pdf") == istenen)
        if not secili:
            adlar = ", ".join(t.dosya.removesuffix(".pdf") for t in PDFLER)
            print(f"Bilinmeyen PDF: {istenen}. Seçenekler: {adlar}")
            return 2
    else:
        secili = PDFLER

    tarayici = tarayici_bul()
    print(f"Tarayıcı: {tarayici.name}")
    return 0 if all([bas(t, tarayici) for t in secili]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
