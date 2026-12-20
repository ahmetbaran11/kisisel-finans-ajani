"""Anlatım metninden Türkçe altyazılı rehber videosu üretir.

    python araclar/video_rehber.py

NE ÜRETİR. `ciktilar/rehber-video.mp4` — `docs/teslim/video-metni.md`
metnindeki dokuz bölümü, her bölümde ekranda ne olacağını ve o sırada
söylenecek cümleyi gösteren sessiz bir video. Her sahne, o cümlenin
konuşma süresi kadar ekranda kalır.

KİMİN İÇİN. Bu video teslim edilmek için DEĞİL, prova içindir. Kendi
anlatımınızı kaydetmeden önce izleyip temposunu öğrenmek, ya da
kaydederken arkada oynatıp demonun canlı patlama riskini ortadan
kaldırmak için.

Ses yok — bilerek. Makinede Türkçe seslendirme sesi yok ve olsaydı bile
robot sesiyle anlatılmış bir sınav videosu işe yaramazdı. Söylenecek
her cümle altyazı olarak ekranda.

NASIL ÇALIŞIR. Her sahne bir HTML sayfası; Chrome ile PNG'ye basılıyor,
sonra ffmpeg kareleri süreleriyle birleştiriyor. Mermaid diyagramları
için kullanılan yöntemin aynısı — projede zaten var olan iki araç.

GEREKİR: Chrome ve ffmpeg.
"""

from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

from araclar.telemetin import (  # noqa: E402
    _satir_ici as markdown_cevir,
    bolumleri_oku,
)

CIKTI = KOK / "ciktilar"
HEDEF = CIKTI / "rehber-video.mp4"
EN, BOY = 1920, 1080
HIZ = 135           # kelime/dakika — anlatım metninin kendi varsayımı
EN_KISA = 3.0       # saniye; çok kısa sahne okunamıyor

_CHROME_YOLLARI = (
    Path(r"C:/Program Files/Google/Chrome/Application/chrome.exe"),
    Path(r"C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"),
)


def chrome_bul() -> Path | None:
    for yol in _CHROME_YOLLARI:
        if yol.exists():
            return yol
    bulunan = shutil.which("chrome") or shutil.which("google-chrome")
    return Path(bulunan) if bulunan else None


# ffmpeg PATH'te olmayabilir: winget kendi bağlantı klasörüne koyar,
# elle açılan arşiv ise nereye açıldıysa oraya. Bilinen yerlere bakılıyor.
def _ffmpeg_adaylari() -> list[Path]:
    ev = Path.home()
    yerel = os.environ.get("LOCALAPPDATA", "")
    adaylar = [
        ev / "ffmpeg" / "bin" / "ffmpeg.exe",
        ev / "ffmpeg" / "ffmpeg.exe",
        Path(r"C:/ffmpeg/bin/ffmpeg.exe"),
        Path(r"C:/Program Files/ffmpeg/bin/ffmpeg.exe"),
    ]
    if yerel:
        adaylar.append(Path(yerel) / "Microsoft" / "WinGet" / "Links"
                       / "ffmpeg.exe")
    return adaylar


def ffmpeg_bul() -> str | None:
    yoldaki = shutil.which("ffmpeg")
    if yoldaki:
        return yoldaki
    for aday in _ffmpeg_adaylari():
        if aday.exists():
            return str(aday)
    return None


# --------------------------------------------------------------- sahne

_STIL = """
  * { box-sizing:border-box; margin:0; padding:0; }
  body {
    width:1920px; height:1080px; overflow:hidden;
    background:#11161c; color:#e8edf2;
    font-family:"Segoe UI",system-ui,sans-serif;
    display:flex; flex-direction:column;
  }
  header {
    display:flex; align-items:baseline; gap:26px;
    padding:30px 60px 22px; border-bottom:3px solid #1d2733;
  }
  .no {
    font-size:30px; font-weight:800; color:#11161c; background:#2b7bb9;
    border-radius:10px; padding:7px 20px; letter-spacing:1px;
  }
  .baslik { font-size:40px; font-weight:700; letter-spacing:.4px; }
  .saat {
    margin-left:auto; font-size:30px; color:#7f93a8;
    font-variant-numeric:tabular-nums; letter-spacing:1.5px;
  }
  .ekranda {
    padding:16px 60px; background:#15304a; color:#9fd0f5; font-size:25px;
  }
  .ekranda b { color:#d6ecff; }
  .ekranda code {
    font-family:Consolas,monospace; background:#0d2033;
    padding:3px 11px; border-radius:5px; font-size:.92em;
  }
  main { flex:1; display:flex; min-height:0; }
  .sol {
    flex:1.25; padding:34px 46px; overflow:hidden;
    border-right:3px solid #1d2733; background:#0d1218;
  }
  pre {
    font-family:Consolas,"Courier New",monospace;
    font-size:21px; line-height:1.42; color:#c7d6e4; white-space:pre;
  }
  pre .vurgu { color:#ffd98a; font-weight:700; }
  pre .komut { color:#7fe0a8; font-weight:700; }
  pre .basli { color:#6fb3e8; }
  .sag {
    flex:1; padding:40px 48px; display:flex; flex-direction:column;
    justify-content:center;
  }
  .sag.tek { padding:40px 13vw; }
  .sag.tek .soz { font-size:44px; line-height:1.48; }
  .sag .etiket {
    font-size:19px; text-transform:uppercase; letter-spacing:2.4px;
    color:#7f93a8; margin-bottom:22px;
  }
  .soz { font-size:37px; line-height:1.5; font-weight:450; }
  .soz b { color:#ffd98a; font-weight:700; }
  .soz code {
    font-family:Consolas,monospace; font-size:.88em; background:#1d2733;
    padding:3px 10px; border-radius:5px; color:#9fd0f5;
  }
  footer {
    display:flex; align-items:center; gap:22px;
    padding:16px 60px; background:#0a0e13; border-top:3px solid #1d2733;
    font-size:21px; color:#7f93a8;
  }
  /* display:block şart: satır içi bir öğede width yüzdesi yok sayılır
     ve çubuk hiç dolmaz. */
  .cubuk { flex:1; display:block; height:11px; background:#070a0e;
           border:1px solid #243140; border-radius:6px; overflow:hidden; }
  .dolu { display:block; height:100%; background:#4ea3e8; }
  .tam { width:1920px; height:1080px; display:flex;
         flex-direction:column; align-items:center; justify-content:center;
         gap:34px; text-align:center; }
  .tam h1 { font-size:76px; letter-spacing:.5px; }
  .tam .alt { font-size:36px; color:#6fb3e8; }
  .tam .kunye { font-size:26px; color:#7f93a8; line-height:1.7; }
  .tam .uyari {
    margin-top:26px; font-size:24px; color:#ffd98a;
    border:2px solid #4a3a1a; background:#201a0c;
    padding:18px 34px; border-radius:10px; max-width:1200px; line-height:1.6;
  }
"""


def _dk(saniye: float) -> str:
    saniye = int(saniye)
    return f"{saniye // 60:02d}:{saniye % 60:02d}"


def _terminal(satirlar: list[str]) -> str:
    """Demo çıktısını renklendirir: komutlar yeşil, başlıklar mavi."""
    cikti = []
    for ham in satirlar:
        s = html.escape(ham)
        if ham.startswith("$ "):
            cikti.append(f'<span class="komut">{s}</span>')
        elif ham.startswith("  ADIM ") or ham.startswith("====="):
            cikti.append(f'<span class="basli">{s}</span>')
        elif ham.lstrip().startswith(("[+]", "[=]", "[<]", "[!]", "[>]")):
            cikti.append(f'<span class="vurgu">{s}</span>')
        else:
            cikti.append(s)
    return "\n".join(cikti)


def _sahne_html(*, no: int, baslik: str, saat: str, ekranda: str,
                terminal: str, soz: str, ilerleme: float) -> str:
    # Terminal çıktısı olmayan bölümlerde (mimari, tez, kararlar) sol
    # sütun boş kalıyordu; ekranın yarısı boşa gidiyordu. O bölümlerde
    # altyazı tüm genişliği alsın.
    sol_sutun = f'<div class="sol"><pre>{terminal}</pre></div>' if terminal \
        else ""
    genis = "" if terminal else " tek"
    return f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<style>{_STIL}</style></head><body>
<header>
  <span class="no">{no}</span>
  <span class="baslik">{baslik}</span>
  <span class="saat">{saat}</span>
</header>
<div class="ekranda">EKRANDA: {ekranda or "—"}</div>
<main>
  {sol_sutun}
  <div class="sag{genis}">
    <div class="etiket">Söyleyeceğiniz</div>
    <div class="soz">{soz}</div>
  </div>
</main>
<footer>
  <span>Prova rehberi · ses yok, okunacak metin sağda</span>
  <span class="cubuk"><span class="dolu"
        style="width:{ilerleme * 100:.1f}%"></span></span>
  <span>15:00</span>
</footer>
</body></html>"""


def _kapak_html(*, baslik: str, alt: str, kunye: str, uyari: str = "") -> str:
    uyari_html = f'<div class="uyari">{uyari}</div>' if uyari else ""
    return f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<style>{_STIL}</style></head><body>
<div class="tam">
  <h1>{baslik}</h1>
  <div class="alt">{alt}</div>
  <div class="kunye">{kunye}</div>
  {uyari_html}
</div>
</body></html>"""


# ------------------------------------------------------- sahne listesi

DEMO_CIKTISI = KOK / "ciktilar" / "demo-ciktisi.txt"


def demo_ciktisini_uret() -> bool:
    """Demoyu koşturup çıktısını saklar.

    NEDEN: `ciktilar/` git'e girmiyor, yani temiz bir kopyada demo
    çıktısı yok. Araç onu kendi üretmezse video sol sütunu boş çıkar
    ve bunu ancak videoyu izlerken fark edersiniz.
    """
    print("[>] Demo çıktısı yok; demo koşturuluyor...")
    ortam = dict(os.environ, PYTHONIOENCODING="utf-8")
    sonuc = subprocess.run(
        [sys.executable, str(KOK / "araclar" / "demo.py")],
        capture_output=True, text=True, encoding="utf-8",
        cwd=KOK, env=ortam, timeout=900,
    )
    if sonuc.returncode != 0:
        print(f"[!] Demo {sonuc.returncode} ile çıktı.", file=sys.stderr)
        return False
    metin = sonuc.stdout
    # Geçici klasör ve proje kökü makineye özel; videoda sabit görünsün.
    metin = re.sub(r"C:\\Users\\[^\\]+\\AppData\\Local\\Temp\\finans-demo-\w+",
                   r"%TEMP%\\finans-demo", metin)
    metin = metin.replace(str(KOK) + "\\", "")
    DEMO_CIKTISI.parent.mkdir(parents=True, exist_ok=True)
    DEMO_CIKTISI.write_text(metin, encoding="utf-8")
    print(f"[+] {DEMO_CIKTISI.relative_to(KOK)} "
          f"({len(metin.splitlines())} satır)")
    return True


def demo_satirlari() -> dict[int, list[str]]:
    """Demo çıktısını adım adım böler: {adım no: satırlar}."""
    if not DEMO_CIKTISI.exists() and not demo_ciktisini_uret():
        return {}
    adimlar: dict[int, list[str]] = {}
    simdiki: int | None = None
    for satir in DEMO_CIKTISI.read_text(encoding="utf-8").splitlines():
        if satir.strip().startswith("ADIM "):
            try:
                simdiki = int(satir.strip().split()[1])
            except (IndexError, ValueError):
                simdiki = None
            if simdiki is not None:
                adimlar[simdiki] = []
        if simdiki is not None:
            adimlar[simdiki].append(satir)
    return adimlar


# Hangi anlatım bölümü, demonun hangi adımlarını gösterir.
BOLUM_ADIMLARI = {
    1: [1], 2: [], 3: [], 4: [1], 5: [2, 3],
    6: [6], 7: [4], 8: [8], 9: [9],
}

# "Üçüncü adım: ..." diyen cümle, demonun 3. adımını göstermeli.
# Canlı demo bölümünde altyazı adım adım ilerliyor; sol sütun sabit
# kalırsa metin "birinci adım" derken ekranda dördüncü adım durur.
_SIRA_SOZCUKLERI = {
    "birinci": 1, "ikinci": 2, "üçüncü": 3, "dördüncü": 4, "beşinci": 5,
    "altıncı": 6, "yedinci": 7, "sekizinci": 8, "dokuzuncu": 9,
}


def _turkce_kucult(sozcuk: str) -> str:
    """Türkçe'ye göre küçültür.

    Python'ın `lower()`'ı "İ" harfini "i" değil, "i" + birleşik nokta
    (U+0307) yapıyor; sözlükteki "ikinci" ile eşleşmiyor. "I" da "i"
    oluyor, oysa Türkçe'de "ı" olmalı. İki harf elle çevriliyor.
    """
    return sozcuk.replace("İ", "i").replace("I", "ı").lower()


def paragrafin_adimi(paragraf: str) -> int | None:
    """Cümle bir sıra sözcüğüyle başlıyorsa o adımın numarası."""
    ilk = _turkce_kucult(paragraf.split(" ", 1)[0].strip()).rstrip(":,.")
    return _SIRA_SOZCUKLERI.get(ilk)


def sahneleri_kur() -> list[tuple[str, float]]:
    """(html metni, saniye) çiftleri — videonun tamamı."""
    bolumler = bolumleri_oku()
    adimlar = demo_satirlari()
    sahneler: list[tuple[str, float]] = []

    sahneler.append((_kapak_html(
        baslik="Kişisel Finans Otomasyon Ajanı",
        alt="15 dakikalık anlatım — prova rehberi",
        kunye="Ahmet Baran Uçar · Yazılım Tasarımı ve Mimarisi<br>"
              "Dokuz bölüm · ses yok, okunacak metin ekranda",
        uyari="Bu video TESLİM İÇİN DEĞİL, prova içindir. Temposunu "
              "öğrenmek için izleyin, ya da kendi anlatımınızı "
              "kaydederken arkada oynatın.",
    ), 6.0))

    for bolum in bolumler:
        varsayilan: list[str] = []
        for adim in BOLUM_ADIMLARI.get(bolum.no, []):
            varsayilan += adimlar.get(adim, [])
        for sira, paragraf in enumerate(bolum.paragraflar):
            kendi_adimi = paragrafin_adimi(paragraf)
            satirlar = (adimlar.get(kendi_adimi, varsayilan)
                        if kendi_adimi else varsayilan)
            # Sol sütuna sığacak kadarı; fazlası okunmuyor zaten.
            terminal = _terminal(satirlar[:34])
            kelime = len(paragraf.split())
            saniye = max(EN_KISA, kelime / HIZ * 60)
            # Paragraf başına düşen anı, bölümün içinde oranla.
            oran = (sira + 1) / len(bolum.paragraflar)
            an = bolum.basla + (bolum.bitir - bolum.basla) * oran
            sahneler.append((_sahne_html(
                no=bolum.no,
                baslik=markdown_cevir(bolum.baslik),
                saat=f"{_dk(bolum.basla)}–{_dk(bolum.bitir)}",
                ekranda=markdown_cevir(bolum.ekran),
                terminal=terminal,
                soz=markdown_cevir(paragraf),
                ilerleme=min(1.0, an / 900),
            ), saniye))

    sahneler.append((_kapak_html(
        baslik="Prova bitti",
        alt="Sıra sizde",
        kunye="Telemetin: <b>python araclar/telemetin.py</b><br>"
              "Adım adım plan: <b>docs/teslim/tam-puan-plani.pdf</b><br>"
              "Canlı demo: <b>python araclar/demo.py</b>",
    ), 7.0))
    return sahneler


# ------------------------------------------------------------- üretim

def kareleri_bas(sahneler, klasor: Path, chrome: Path) -> list[Path]:
    kareler: list[Path] = []
    for sira, (sayfa, _) in enumerate(sahneler):
        html_yolu = klasor / f"sahne-{sira:03d}.html"
        png_yolu = klasor / f"kare-{sira:03d}.png"
        html_yolu.write_text(sayfa, encoding="utf-8")
        subprocess.run(
            [str(chrome), "--headless", "--disable-gpu", "--hide-scrollbars",
             f"--window-size={EN},{BOY}",
             f"--screenshot={png_yolu}", str(html_yolu)],
            capture_output=True, timeout=120,
        )
        if not png_yolu.exists():
            raise RuntimeError(f"{sira}. kare basılamadı.")
        kareler.append(png_yolu)
        print(f"\r    kare {sira + 1}/{len(sahneler)}", end="", flush=True)
    print()
    return kareler


def videoyu_birlestir(kareler, sureler, klasor: Path, ffmpeg: str) -> None:
    """ffmpeg'in concat demuxer'ı: her kare kendi süresi kadar durur."""
    liste = klasor / "kareler.txt"
    satirlar = []
    for kare, saniye in zip(kareler, sureler):
        satirlar.append(f"file '{kare.as_posix()}'")
        satirlar.append(f"duration {saniye:.3f}")
    # Son kare iki kez yazılmalı; concat demuxer'ın bilinen kuralı,
    # yoksa son sahne hiç görünmez.
    satirlar.append(f"file '{kareler[-1].as_posix()}'")
    liste.write_text("\n".join(satirlar) + "\n", encoding="utf-8")

    HEDEF.parent.mkdir(parents=True, exist_ok=True)
    sonuc = subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(liste),
         "-vf", "fps=12,format=yuv420p", "-c:v", "libx264",
         "-preset", "medium", "-crf", "26", "-movflags", "+faststart",
         str(HEDEF)],
        capture_output=True, text=True, timeout=1800,
    )
    if sonuc.returncode != 0 or not HEDEF.exists():
        kuyruk = (sonuc.stderr or "")[-1200:]
        raise RuntimeError(f"ffmpeg başarısız:\n{kuyruk}")


def main() -> int:
    chrome = chrome_bul()
    if chrome is None:
        print("[!] Chrome bulunamadı; kareler basılamaz.", file=sys.stderr)
        return 1
    ffmpeg = ffmpeg_bul()
    if ffmpeg is None:
        print("[!] ffmpeg bulunamadı. Kurmak için:\n"
              "      winget install Gyan.FFmpeg", file=sys.stderr)
        return 1

    sahneler = sahneleri_kur()
    toplam = sum(s for _, s in sahneler)
    print(f"[>] {len(sahneler)} sahne, toplam {toplam / 60:.1f} dakika")

    calisma = CIKTI / ".video-kareleri"
    if calisma.exists():
        shutil.rmtree(calisma)
    calisma.mkdir(parents=True)
    try:
        kareler = kareleri_bas(sahneler, calisma, chrome)
        print("[>] ffmpeg birleştiriyor...")
        videoyu_birlestir(kareler, [s for _, s in sahneler], calisma, ffmpeg)
    finally:
        shutil.rmtree(calisma, ignore_errors=True)

    boyut = HEDEF.stat().st_size
    print(f"[+] {HEDEF}")
    print(f"    {toplam / 60:.1f} dakika · {boyut / 1024 / 1024:.1f} MB "
          f"· {EN}x{BOY}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
