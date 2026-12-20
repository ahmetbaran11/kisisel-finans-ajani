"""`video-metni.md`'den kayıt için telemetin (teleprompter) sayfası üretir.

    python araclar/telemetin.py

NEDEN VAR. Video çekerken iki şey aynı anda yapılamıyor: metne bakmak
ve ekranı göstermek. Kâğıttan okununca göz aşağı kayıyor, ezberden
anlatılınca sayılar yanlış söyleniyor — ve bu projede sayılar ölçülmüş
sayılar, yuvarlanırsa anlatının tamamı zayıflıyor.

Sayfa anlatım metninden ÜRETİLİYOR, elle yazılmıyor. Metin değişince
telemetin de değişir; ikisinin ayrı düşmesi mümkün değil.

Üretilen dosya tek parça HTML: harici bağımlılık yok, internet
gerekmiyor, çift tıklanıp açılıyor.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

KOK = Path(__file__).resolve().parents[1]
KAYNAK = KOK / "docs" / "teslim" / "video-metni.md"
HEDEF = KOK / "docs" / "teslim" / "telemetin.html"

# "## 4 — Canlı demo (5:00–7:30)"  →  no, başlık, başlangıç, bitiş
_BOLUM = re.compile(r"^## (\d+) — (.+?) \((\d+):(\d\d)[–-](\d+):(\d\d)\)\s*$")
_EKRAN = re.compile(r"^\[EKRAN\]\s*(.*)$")


class Bolum(NamedTuple):
    no: int
    baslik: str
    basla: int          # saniye
    bitir: int          # saniye
    ekran: str
    paragraflar: list[str]

    @property
    def kelime(self) -> int:
        return sum(len(p.split()) for p in self.paragraflar)


def _satir_ici(metin: str) -> str:
    """Markdown'ın kalın ve kod imlerini HTML'e çevirir."""
    güvenli = html.escape(metin)
    güvenli = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", güvenli)
    güvenli = re.sub(r"`(.+?)`", r"<code>\1</code>", güvenli)
    return güvenli


def bolumleri_oku(kaynak: Path = KAYNAK) -> list[Bolum]:
    """Anlatım metnini bölümlere ayırır.

    Konuşulacak metin '>' ile başlayan satırlar; boş '>' satırı
    paragrafı bitirir. Bu, `tests/belgeler`'in kelime sayarken
    kullandığı kuralın aynısı — iki yer ayrı düşmesin diye.
    """
    bolumler: list[Bolum] = []
    no = baslik = None
    basla = bitir = 0
    ekran = ""
    ekran_suruyor = False
    paragraflar: list[str] = []
    parca: list[str] = []

    def kapat() -> None:
        nonlocal parca
        if parca:
            paragraflar.append(" ".join(parca))
            parca = []

    def bitir_bolum() -> None:
        kapat()
        if no is not None and paragraflar:
            bolumler.append(
                Bolum(no, baslik, basla, bitir, ekran, list(paragraflar))
            )

    for satir in kaynak.read_text(encoding="utf-8").splitlines():
        eslesme = _BOLUM.match(satir)
        if eslesme:
            bitir_bolum()
            no = int(eslesme.group(1))
            baslik = eslesme.group(2)
            basla = int(eslesme.group(3)) * 60 + int(eslesme.group(4))
            bitir = int(eslesme.group(5)) * 60 + int(eslesme.group(6))
            ekran = ""
            ekran_suruyor = False
            paragraflar = []
            continue
        if no is None:
            continue
        ekran_eslesme = _EKRAN.match(satir)
        if ekran_eslesme:
            ekran = ekran_eslesme.group(1)
            ekran_suruyor = True
            continue
        # [EKRAN] yönergesi bir satıra sığmayabilir; sonraki düz satırlar
        # da ona aittir. Yalnızca ilk satırı almak, yönergeyi ortasından
        # keser — ve bunu ancak videoyu izlerken fark edersiniz.
        if ekran_suruyor:
            if satir.strip() and not satir.startswith(("[", ">", "#", "-")):
                ekran = f"{ekran} {satir.strip()}".strip()
                continue
            ekran_suruyor = False
        if satir.startswith(">"):
            govde = satir[1:].strip()
            if govde:
                parca.append(govde)
            else:
                kapat()
        elif satir.startswith("## ") or satir.startswith("---"):
            # Bölüm bitti; "## Kayıttan önce son kontrol" gibi ekler
            # telemetne girmez.
            if satir.startswith("## "):
                bitir_bolum()
                no = None
            else:
                kapat()

    bitir_bolum()
    return bolumler


def _sayfa(bolumler: list[Bolum]) -> str:
    veri = [
        {
            "no": b.no,
            "baslik": b.baslik,
            "basla": b.basla,
            "bitir": b.bitir,
            "ekran": _satir_ici(b.ekran),
            "paragraflar": [_satir_ici(p) for p in b.paragraflar],
            "kelime": b.kelime,
        }
        for b in bolumler
    ]
    toplam = sum(b.kelime for b in bolumler)
    return _SABLON.replace("__VERI__", json.dumps(veri, ensure_ascii=False))\
                  .replace("__TOPLAM__", str(toplam))\
                  .replace("__SON__", str(bolumler[-1].bitir if bolumler else 0))


_SABLON = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Telemetin — 15 dakikalık video</title>
<style>
  :root { --mor:#2b7bb9; --koyu:#0f3d5c; --kagit:#11161c; }
  * { box-sizing: border-box; }
  body {
    margin:0; background:var(--kagit); color:#e8edf2;
    font-family:"Segoe UI",system-ui,sans-serif;
    display:flex; flex-direction:column; height:100vh; overflow:hidden;
  }
  header {
    display:flex; align-items:center; gap:18px; flex-wrap:wrap;
    padding:10px 20px; background:#0a0e13; border-bottom:2px solid #1d2733;
  }
  #sure { font-size:30px; font-weight:700; font-variant-numeric:tabular-nums;
          letter-spacing:1px; }
  #sure.gec { color:#ff8a65; }
  #sure.asti { color:#ff5252; }
  .etiket { font-size:11px; text-transform:uppercase; letter-spacing:1.3px;
            color:#7f93a8; }
  .kutu { display:flex; flex-direction:column; line-height:1.25; }
  .deger { font-size:16px; font-weight:600; }
  button {
    background:var(--mor); color:#fff; border:0; border-radius:6px;
    padding:8px 16px; font-size:14px; font-weight:600; cursor:pointer;
  }
  button.ikincil { background:#2a3845; }
  button:hover { filter:brightness(1.15); }
  #ekran {
    padding:9px 20px; background:#15304a; color:#9fd0f5;
    font-size:15px; border-bottom:1px solid #1d2733;
  }
  #ekran b, #ekran code { color:#d6ecff; }
  main { flex:1; overflow-y:auto; scroll-behavior:smooth; padding:0 6vw; }
  .bolum { padding:34px 0 10px; border-top:1px solid #1d2733; }
  .bolum:first-child { border-top:0; }
  .bolum h2 {
    font-size:17px; color:#6fb3e8; margin:0 0 14px;
    text-transform:uppercase; letter-spacing:1.6px;
  }
  p.soz {
    font-size:30px; line-height:1.52; margin:0 0 22px; font-weight:450;
  }
  p.soz b { color:#ffd98a; font-weight:700; }
  p.soz code {
    font-family:Consolas,monospace; font-size:0.86em;
    background:#1d2733; padding:2px 7px; border-radius:4px; color:#9fd0f5;
  }
  .bolum.gecmis { opacity:.3; }
  .bolum.simdi { opacity:1; }
  .bolum.ileri { opacity:.5; }
  #alt {
    padding:7px 20px; background:#0a0e13; border-top:1px solid #1d2733;
    font-size:12px; color:#7f93a8;
  }
  kbd { background:#2a3845; border-radius:3px; padding:1px 6px;
        font-family:inherit; color:#cfe0ef; }
  #cubuk { height:4px; background:#1d2733; }
  #dolu { height:100%; width:0; background:var(--mor); transition:width .4s; }
</style>
</head>
<body>

<header>
  <div id="sure">00:00</div>
  <div class="kutu"><span class="etiket">Hedef</span>
    <span class="deger" id="hedef">—</span></div>
  <div class="kutu"><span class="etiket">Bölüm</span>
    <span class="deger" id="bolumAd">—</span></div>
  <div class="kutu"><span class="etiket">Üst sınır</span>
    <span class="deger">15:00</span></div>
  <button id="baslat">Başlat</button>
  <button id="sifirla" class="ikincil">Sıfırla</button>
  <button id="kaydir" class="ikincil">Kaydırma: açık</button>
</header>

<div id="cubuk"><div id="dolu"></div></div>
<div id="ekran">—</div>
<main id="govde"></main>
<div id="alt">
  <kbd>Boşluk</kbd> başlat/duraklat &nbsp;·&nbsp;
  <kbd>↑</kbd><kbd>↓</kbd> yazı boyu &nbsp;·&nbsp;
  <kbd>←</kbd><kbd>→</kbd> bölüm atla &nbsp;·&nbsp;
  <kbd>R</kbd> sıfırla &nbsp;·&nbsp; __TOPLAM__ kelime
</div>

<script>
const VERI = __VERI__;
const SON = __SON__;
const govde = document.getElementById("govde");

VERI.forEach(b => {
  const d = document.createElement("section");
  d.className = "bolum ileri";
  d.dataset.no = b.no;
  d.dataset.basla = b.basla;
  d.dataset.ekran = b.ekran;
  const dk = n => String(Math.floor(n/60)).padStart(2,"0")+":"+String(n%60).padStart(2,"0");
  d.innerHTML = "<h2>" + b.no + " — " + b.baslik +
    " &nbsp;·&nbsp; " + dk(b.basla) + "–" + dk(b.bitir) + "</h2>" +
    b.paragraflar.map(p => '<p class="soz">' + p + "</p>").join("");
  govde.appendChild(d);
});

let saniye = 0, calisiyor = false, kaydir = true, boy = 30, zaman = null;
const sureEl = document.getElementById("sure");
const dk2 = n => String(Math.floor(n/60)).padStart(2,"0")+":"+String(Math.floor(n%60)).padStart(2,"0");

function suruyor() {
  sureEl.textContent = dk2(saniye);
  sureEl.className = saniye > 900 ? "asti" : (saniye > 840 ? "gec" : "");
  document.getElementById("dolu").style.width =
    Math.min(100, saniye / 900 * 100) + "%";

  let simdiki = VERI[0];
  for (const b of VERI) if (saniye >= b.basla) simdiki = b;
  document.getElementById("bolumAd").textContent = simdiki.no + " — " + simdiki.baslik;
  document.getElementById("hedef").textContent =
    dk2(simdiki.basla) + "–" + dk2(simdiki.bitir);
  document.getElementById("ekran").innerHTML = simdiki.ekran || "—";

  document.querySelectorAll(".bolum").forEach(d => {
    const no = +d.dataset.no;
    d.className = "bolum " + (no < simdiki.no ? "gecmis"
                   : no === simdiki.no ? "simdi" : "ileri");
    if (no === simdiki.no && kaydir && calisiyor) {
      d.scrollIntoView({ behavior:"smooth", block:"start" });
    }
  });
}

function donustur() {
  calisiyor = !calisiyor;
  document.getElementById("baslat").textContent = calisiyor ? "Duraklat" : "Başlat";
  if (calisiyor) zaman = setInterval(() => { saniye++; suruyor(); }, 1000);
  else clearInterval(zaman);
}

document.getElementById("baslat").onclick = donustur;
document.getElementById("sifirla").onclick = () => {
  if (calisiyor) donustur();
  saniye = 0; suruyor(); govde.scrollTo({ top:0, behavior:"smooth" });
};
document.getElementById("kaydir").onclick = e => {
  kaydir = !kaydir;
  e.target.textContent = "Kaydırma: " + (kaydir ? "açık" : "kapalı");
};
document.addEventListener("keydown", e => {
  if (e.code === "Space") { e.preventDefault(); donustur(); }
  else if (e.key === "ArrowUp" || e.key === "ArrowDown") {
    e.preventDefault();
    boy = Math.max(18, Math.min(52, boy + (e.key === "ArrowUp" ? 2 : -2)));
    document.querySelectorAll("p.soz").forEach(p => p.style.fontSize = boy + "px");
  } else if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
    e.preventDefault();
    let simdiki = VERI[0];
    for (const b of VERI) if (saniye >= b.basla) simdiki = b;
    const sonraki = VERI.find(b => b.no === simdiki.no + (e.key === "ArrowRight" ? 1 : -1));
    if (sonraki) { saniye = sonraki.basla; suruyor(); }
  } else if (e.key === "r" || e.key === "R") {
    document.getElementById("sifirla").click();
  }
});
suruyor();
</script>
</body>
</html>
"""


def main() -> int:
    if not KAYNAK.exists():
        print(f"[!] {KAYNAK} yok.", file=sys.stderr)
        return 1
    bolumler = bolumleri_oku()
    if not bolumler:
        print("[!] Anlatım metninde bölüm bulunamadı.", file=sys.stderr)
        return 1
    HEDEF.write_text(_sayfa(bolumler), encoding="utf-8")
    toplam = sum(b.kelime for b in bolumler)
    print(f"[+] {HEDEF.relative_to(KOK)}")
    print(f"    {len(bolumler)} bölüm, {toplam} kelime, "
          f"~{toplam / 135:.1f} dakika konuşma")
    for b in bolumler:
        print(f"    {b.no}. {b.baslik:<22} {b.kelime:>4} kelime "
              f"({b.kelime / 135 * 60:.0f} sn) · ayrılan "
              f"{b.bitir - b.basla} sn")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
