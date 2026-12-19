"""Belgelerdeki Mermaid diyagramlarını SVG dosyasına basar.

    python araclar/diyagram_bas.py --mermaid <mermaid.min.js yolu>

NEDEN VAR. ADR-0015, diyagramların kaynak olarak depoda tutulmasına ama
üretilmiş görsellerin bulunmamasına karar vermişti; gerekçe, o sırada
Java ve Graphviz kurulu olmamasıydı (PlantUML ve Structurizr ikisini de
ister). Mermaid bunların hiçbirine ihtiyaç duymaz: tarayıcıda koşan bir
JavaScript kütüphanesidir. Bu araç, belgelere zaten gömülü olan Mermaid
kaynağını başsız (headless) bir tarayıcıda çizdirip SVG'yi alır.

KAPSAM. Yalnızca TESLİM belgeleri basılır: `docs/c4/` ve
`docs/gorunumler/`. `docs/calisma-notlari/` altındaki taslaklar
basılmaz; onlar karar sürecinin kaydıdır, teslim edilen belge değildir.

MERMAID KÜTÜPHANESİ DEPODA TUTULMAZ. 3,5 MB'lık bir JavaScript dosyası,
yalnızca belge üretmek için depoya girmeyi hak etmiyor. Yolu dışarıdan
verilir; indirme komutu `docs/c4/README.md` içinde yazılıdır. Üretilen
SVG'ler depoya girer — onlar teslimin parçasıdır.

ÇALIŞMA ZAMANI BAĞIMLILIĞI DEĞİLDİR. Bu bir geliştirme aracıdır; ADR-0002
yalnızca `src/` içindeki çalışan sistemi bağlar.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]

# Yalnızca teslim belgeleri. Sıra, çıktıdaki okunabilirlik için.
BELGE_KLASORLERI = ("docs/c4", "docs/gorunumler")

TARAYICI_ADAYLARI = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
)

SAYFA_KALIBI = """<!DOCTYPE html>
<html><head><meta charset="utf-8">
<script src="mermaid.min.js"></script>
<style>body {{ margin: 0; background: #fff; }}</style>
</head><body>
<pre id="cikti"></pre>
<script>
mermaid.initialize({{
  startOnLoad: false,
  theme: 'neutral',
  // HTML etiketleri AÇIK (Mermaid'in varsayılanı). Belgelerdeki C4
  // kutuları yazılarında <b> ve <i> kullanıyor; kapatılırsa bunlar
  // düz metin olarak "<b> Banka </b>" diye çizilir. Üretilen dosyanın
  // geçerli XML olduğu, yazılmadan önce ayrıca denetlenir.
  htmlLabels: true
}});
mermaid.render('diyagram', {kaynak})
  .then(function (sonuc) {{
    document.getElementById('cikti').textContent = 'SVG:' + sonuc.svg;
  }})
  .catch(function (hata) {{
    document.getElementById('cikti').textContent = 'HATA:' + hata.message;
  }});
</script></body></html>
"""

# Sonuç <pre> içine METİN olarak konur, DOM'a SVG olarak değil. Nedeni:
# `--dump-dom` sayfayı HTML kurallarıyla serileştirir, XML kurallarıyla
# değil; DOM'dan okunan SVG bu yüzden bozuk çıkar. <pre> içindeki metin
# ise kaçırılmış olarak basılır, geri çevirince Mermaid'in ürettiği
# dizgenin birebir kendisi elde edilir.
CIKTI_DESENI = re.compile(r'<pre id="cikti">(.*?)</pre>', re.S)

# HTML'in "void" etiketleri kapanmaz (<br>), XML'de ise kapanmak
# zorundadır (<br/>). Mermaid, kutu yazılarını <foreignObject> içinde
# HTML olarak çizer ve bunları HTML kuralıyla yazar; dosya o yüzden
# geçerli XML olmaz. Aşağıdaki çeviri tek işi budur, başka hiçbir
# şeye dokunmaz; kalan bir bozukluk olursa ayrıştırma denetimi yakalar.
VOID_DESENI = re.compile(
    r"<(br|hr|img|input|meta|link|area|base|col|embed|source|track|wbr)"
    r"((?:[^>\"']|\"[^\"]*\"|'[^']*')*?)/?>",
    re.I,
)


def xml_yap(svg: str) -> str:
    """Kapanmayan HTML etiketlerini XML biçimine çevirir."""
    return VOID_DESENI.sub(lambda e: f"<{e.group(1)}{e.group(2)}/>", svg)


KOK_ETIKET = re.compile(r"<svg\b[^>]*>")
VIEWBOX_DESENI = re.compile(r'viewBox="\s*([-\d.]+)\s+([-\d.]+)\s+'
                            r'([\d.]+)\s+([\d.]+)\s*"')
GENISLIK_DESENI = re.compile(r'\s(?:width|height)="[^"]*"')


def olcu_ver(svg: str) -> str:
    """Kök <svg> etiketine gerçek genişlik ve yüksekliği yazar.

    Mermaid `width="100%"` üretir, yükseklik hiç vermez. Dosya tek
    başına açıldığında bu sorun değildir; ama belgeye
    `![...](...svg)` ile gömüldüğünde tarayıcı resmin ne kadar yer
    kaplayacağını bilemez ve 150 piksellik varsayılana düşer.
    viewBox'taki ölçü yazılınca resim kendi boyunda görünür.
    """
    kok = KOK_ETIKET.search(svg)
    olcu = VIEWBOX_DESENI.search(kok.group(0)) if kok else None
    if not olcu:
        return svg
    en, boy = round(float(olcu.group(3))), round(float(olcu.group(4)))
    yeni_kok = GENISLIK_DESENI.sub("", kok.group(0))
    yeni_kok = yeni_kok.replace("<svg", f'<svg width="{en}" height="{boy}"', 1)
    return svg[: kok.start()] + yeni_kok + svg[kok.end():]


def tarayici_bul() -> Path:
    """Kurulu bir Chrome ya da Edge bulur."""
    for aday in TARAYICI_ADAYLARI:
        yol = Path(aday)
        if yol.exists():
            return yol
    raise SystemExit(
        "Chrome ya da Edge bulunamadı. Diyagramları basmak için biri gerekli."
    )


def mermaid_bloklari(belge: Path) -> list[str]:
    """Bir Markdown dosyasındaki ```mermaid bloklarının kaynaklarını verir."""
    parcalar = belge.read_text(encoding="utf-8").split("```mermaid")
    return [p.split("```")[0].strip() for p in parcalar[1:]]


def svg_bas(
    kaynak: str, tarayici: Path, mermaid_js: Path, calisma: Path
) -> str:
    """Tek bir Mermaid kaynağını SVG metnine çevirir.

    Tarayıcı, sayfayı çizdikten sonra DOM'u basar; SVG oradan alınır.
    Ekran görüntüsü yerine DOM seçildi: SVG ölçeklenebilir, yazdırmada
    bulanıklaşmaz ve dosya boyutu küçüktür.
    """
    sayfa = calisma / "sayfa.html"
    sayfa.write_text(
        SAYFA_KALIBI.format(kaynak=json.dumps(kaynak)), encoding="utf-8"
    )
    shutil.copy(mermaid_js, calisma / "mermaid.min.js")

    sonuc = subprocess.run(
        [
            str(tarayici),
            "--headless",
            "--disable-gpu",
            "--virtual-time-budget=15000",
            "--dump-dom",
            sayfa.as_uri(),
        ],
        capture_output=True,
        timeout=120,
    )
    dom = sonuc.stdout.decode("utf-8", "replace")

    eslesme = CIKTI_DESENI.search(dom)
    if not eslesme:
        raise ValueError("Sayfa çıktı vermedi (tarayıcı çizemedi)")

    icerik = html.unescape(eslesme.group(1))
    if icerik.startswith("HATA:"):
        raise ValueError(f"Mermaid çizemedi: {icerik[5:].strip()}")
    if not icerik.startswith("SVG:"):
        raise ValueError("Çıktı tanınmadı")

    svg = olcu_ver(xml_yap(icerik[4:].strip()))
    # Dosyayı yazmadan önce AYRIŞTIRILIR. Bozuk bir SVG sessizce
    # diske yazılırsa hata, belgeye gömüldüğünde ortaya çıkar.
    try:
        ET.fromstring(svg)
    except ET.ParseError as hata:
        raise ValueError(f"Üretilen SVG geçerli XML değil: {hata}") from hata
    return svg


def main() -> int:
    ayristirici = argparse.ArgumentParser(description=__doc__)
    ayristirici.add_argument(
        "--mermaid",
        required=True,
        help="mermaid.min.js dosyasının yolu",
    )
    argumanlar = ayristirici.parse_args()

    mermaid_js = Path(argumanlar.mermaid)
    if not mermaid_js.exists():
        raise SystemExit(f"mermaid.min.js bulunamadı: {mermaid_js}")

    tarayici = tarayici_bul()
    print(f"Tarayıcı: {tarayici.name}")
    print(f"Mermaid : {mermaid_js}")

    basilan = 0
    calisma = Path(tempfile.mkdtemp(prefix="diyagram-"))
    try:
        for klasor_adi in BELGE_KLASORLERI:
            klasor = KOK / klasor_adi
            hedef_klasor = klasor / "gorseller"
            for belge in sorted(klasor.glob("*.md")):
                bloklar = mermaid_bloklari(belge)
                for sira, kaynak in enumerate(bloklar, 1):
                    ad = belge.stem
                    if len(bloklar) > 1:
                        ad = f"{ad}-{sira}"
                    hedef_klasor.mkdir(parents=True, exist_ok=True)
                    hedef = hedef_klasor / f"{ad}.svg"
                    try:
                        svg = svg_bas(kaynak, tarayici, mermaid_js, calisma)
                    except (ValueError, subprocess.TimeoutExpired) as hata:
                        print(f"  [!] {hedef.name}: {hata}")
                        continue
                    hedef.write_text(svg, encoding="utf-8")
                    basilan += 1
                    print(f"  [+] {klasor_adi}/gorseller/{hedef.name} "
                          f"({len(svg)} bayt)")
    finally:
        shutil.rmtree(calisma, ignore_errors=True)

    print(f"\n{basilan} diyagram basıldı.")
    return 0 if basilan else 1


if __name__ == "__main__":
    sys.exit(main())
