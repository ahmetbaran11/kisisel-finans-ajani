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
import json
import re
import shutil
import subprocess
import sys
import tempfile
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
<div id="hedef"></div>
<script>
mermaid.initialize({{ startOnLoad: false, theme: 'neutral' }});
mermaid.render('diyagram', {kaynak})
  .then(function (sonuc) {{
    document.getElementById('hedef').innerHTML = sonuc.svg;
  }})
  .catch(function (hata) {{
    document.getElementById('hedef').textContent = 'HATA: ' + hata.message;
  }});
</script></body></html>
"""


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

    # ÖNCE SVG aranır, sonra hata. Tersi işe yaramaz: `--dump-dom`
    # sayfanın kendi <script> metnini de basar, o metinde de 'HATA:'
    # dizgesi geçer ve her diyagram yanlışlıkla başarısız sayılır.
    eslesme = re.search(r"<svg.*?</svg>", dom, re.S)
    if eslesme:
        return eslesme.group(0)

    hata = re.search(r'id="hedef"[^>]*>HATA: ([^<]+)', dom)
    if hata:
        raise ValueError(f"Mermaid çizemedi: {hata.group(1).strip()}")
    raise ValueError("DOM içinde SVG bulunamadı")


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
