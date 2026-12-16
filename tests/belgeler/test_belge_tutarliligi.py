"""Belgelerin koda uyduğunu denetler (İster 5).

NEDEN BU TESTLER VAR: bayat belge, belgesizlikten kötüdür. Olmayan bir
dosyaya atıf veren ADR, okuyucunun güvenini bir kez kırar ve bir daha
hiçbir belgeye inanılmaz. Burada denetlenen şey belgelerin *üslubu*
değil, **doğruluğu**.

Üç tür iddia denetleniyor:
  1. Belgelerde adı geçen dosya yolları gerçekten var mı?
  2. Belgeler arası bağlantılar çözülüyor mu?
  3. Belgedeki mimari iddialar kodda doğru mu?
"""
from __future__ import annotations

import io
import re
import tokenize
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[2]
BELGE_KLASORLERI = ("docs",)

# `backtick` içinde geçen, dosya yoluna benzeyen metinler
_YOL_DESENI = re.compile(
    r"`([a-zA-Z_][\w./-]*\.(?:py|json|md|dsl|puml|csv|db|toml))`"
)
# Markdown bağlantıları: [metin](hedef)
_BAGLANTI = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")


# calisma-notlari/ uygulama ÖNCESİ taslaklardır: planlanan ama sonradan
# değişen dosya adları içerirler. Tarihî kayıt oldukları için denetlenmez;
# güncel belgeler (adr, c4, gorunumler, kaliplar ve kökteki iki dosya)
# denetlenir.
_DENETLENMEYEN = "calisma-notlari"


def belgeler() -> list[Path]:
    bulunan = [KOK / "TESLIM.md", KOK / "README.md"]
    for klasor in BELGE_KLASORLERI:
        bulunan.extend(
            yol
            for yol in sorted((KOK / klasor).rglob("*.md"))
            if _DENETLENMEYEN not in yol.parts
        )
    return [b for b in bulunan if b.exists()]


def _depodaki_dosya_adlari() -> frozenset[str]:
    """Depodaki bütün dosya adları (klasörsüz).

    Belgeler bir dosyayı bazen çıplak adıyla anar (`kurallar.json`).
    Tam yol verilmediği sürece ad, depoda bir yerde bulunuyorsa yeterli.
    """
    atla = {".git", "__pycache__", ".pytest_cache", "dekont_ornekleri"}
    return frozenset(
        yol.name
        for yol in KOK.rglob("*")
        if yol.is_file() and not (atla & set(yol.parts))
    )


_DEPO_ADLARI = _depodaki_dosya_adlari()
_KOKLER = (KOK, KOK / "src" / "finans_ajani")


# Belgelerde geçen ama depoda OLMAYAN, kasten dışarıda bırakılmış adlar.
_MUAF = {
    "plantuml.jar",      # kullanıcının indireceği harici araç
    "profil.json",       # kişisel veri, .gitignore ile hariç
    "veri/profil.json",
}


def _yol_gecerli(ham: str) -> bool:
    """Belgede anılan dosya depoda var mı?

    Tam yol verilmişse o yol aranır. Çıplak ad verilmişse (`kurallar.json`)
    depoda aynı adla bir dosya bulunması yeter — belge bir dosyayı anmakla
    yerini tarif etmek zorunda değil.
    """
    temiz = ham.strip().lstrip("./")
    if temiz in _MUAF or temiz.split("/")[-1] in _MUAF:
        return True
    if "/" in temiz:
        # Belgeler bir modülü çoğu zaman PAKET köküne göre anar
        # (`uygulama/portlar/siniflandirici.py`), okurun zihninde katman
        # adı yolun başıdır. İki kök de denenir.
        return any((kok / temiz).exists() for kok in _KOKLER)
    return temiz in _DEPO_ADLARI


def _yalnizca_kod(kaynak: str) -> str:
    """Yorumları ve dizgeleri (docstring dâhil) atıp kalan kodu döndürür."""
    parcalar = []
    for simge in tokenize.generate_tokens(io.StringIO(kaynak).readline):
        if simge.type in (tokenize.COMMENT, tokenize.STRING):
            continue
        parcalar.append(simge.string)
    return " ".join(parcalar)


class TestYollar:
    @pytest.mark.parametrize(
        "belge", belgeler(), ids=lambda b: str(b.relative_to(KOK))
    )
    def test_belgede_gecen_dosya_yollari_vardir(self, belge):
        eksikler = []
        for ham in _YOL_DESENI.findall(belge.read_text(encoding="utf-8")):
            if not _yol_gecerli(ham):
                eksikler.append(ham)
        assert not eksikler, (
            f"{belge.relative_to(KOK)} olmayan dosyalara atıf veriyor: "
            f"{eksikler}"
        )

    @pytest.mark.parametrize(
        "belge", belgeler(), ids=lambda b: str(b.relative_to(KOK))
    )
    def test_markdown_baglantilari_cozulur(self, belge):
        kirik = []
        for hedef in _BAGLANTI.findall(belge.read_text(encoding="utf-8")):
            if hedef.startswith(("http://", "https://", "mailto:")):
                continue
            if not (belge.parent / hedef).resolve().exists():
                kirik.append(hedef)
        assert not kirik, (
            f"{belge.relative_to(KOK)} kırık bağlantı içeriyor: {kirik}"
        )


class TestAdrDizini:
    def test_her_adr_dizinde_listelenmis(self):
        dizin = (KOK / "docs/adr/README.md").read_text(encoding="utf-8")
        for adr in sorted((KOK / "docs/adr").glob("0*.md")):
            if adr.name.startswith("0000"):
                continue  # şablon
            assert adr.name in dizin, f"{adr.name} dizinde yok"

    def test_numaralar_benzersiz_ve_boşluksuz(self):
        numaralar = sorted(
            int(a.name[:4])
            for a in (KOK / "docs/adr").glob("0*.md")
            if not a.name.startswith("0000")
        )
        assert numaralar == list(range(1, len(numaralar) + 1)), (
            f"ADR numaralarında boşluk veya tekrar var: {numaralar}"
        )

    def test_her_adr_zorunlu_bolumleri_tasir(self):
        for adr in sorted((KOK / "docs/adr").glob("0*.md")):
            if adr.name.startswith("0000"):
                continue
            metin = adr.read_text(encoding="utf-8")
            for bolum in ("## Durum", "## Bağlam", "## Karar", "## Sonuçlar"):
                assert bolum in metin, f"{adr.name} içinde '{bolum}' yok"

    def test_her_adr_bedel_yaziyor(self):
        """'Bedeli yok' diyen ADR eksik yazılmıştır."""
        for adr in sorted((KOK / "docs/adr").glob("0*.md")):
            if adr.name.startswith("0000"):
                continue
            metin = adr.read_text(encoding="utf-8")
            assert "**Kötü" in metin or "## Neden reddedildi" in metin, (
                f"{adr.name} bir bedel/olumsuz sonuç bölümü içermiyor"
            )


class TestMimariIddialari:
    """Belgelerin kod hakkındaki iddiaları gerçekten doğru mu?"""

    def test_use_case_gerceklemeyi_tanimaz(self):
        """ADR-0003 ve C3 bunu iddia ediyor."""
        kaynak = (
            KOK
            / "src/finans_ajani/uygulama/kullanim_durumlari"
            / "islemleri_siniflandir.py"
        ).read_text(encoding="utf-8")
        # Yorum ve docstring'ler ATILIR: iddia KOD hakkındadır. Dosyanın
        # docstring'i zaten bu bağımsızlığı anlatmak için "kural" ve "LLM"
        # kelimelerini kullanıyor; onları ihlal saymak testi anlamsız kılar.
        kod = _yalnizca_kod(kaynak)
        for yasak in ("kural", "Kural", "llm", "Llm", "LLM", "ollama"):
            assert yasak not in kod, (
                f"use-case KODUNDA '{yasak}' geçiyor; ADR-0003'ün iddiası "
                "artık doğru değil"
            )

    def test_c3_diyagraminda_use_case_altyapiya_baglanmaz(self):
        """C4 README'de söz verilen ok yönü denetimi.

        Use-case kutusundan altyapı kutusuna doğrudan ok çizilirse,
        diyagram İster 1'in iddiasını kendi çürütür.
        """
        metin = (KOK / "docs/c4/c3-bilesen.md").read_text(encoding="utf-8")
        mermaid = metin.split("```mermaid")[1].split("```")[0]

        use_case = {"ua", "us", "ur", "uk"}
        altyapi = {
            "aCsv", "aPdf", "aKural", "aLlm", "aMask",
            "aZincir", "aDepo", "aOllama", "aSaat",
        }
        ihlaller = []
        for satir in mermaid.splitlines():
            eslesme = re.match(r"\s*(\w+)\s*-[.-]?->?\|?[^|]*\|?\s*(\w+)", satir)
            if not eslesme:
                continue
            kaynak_dugum, hedef = eslesme.group(1), eslesme.group(2)
            if kaynak_dugum in use_case and hedef in altyapi:
                ihlaller.append(satir.strip())
        assert not ihlaller, (
            "C3 diyagramında use-case'ten altyapıya DOĞRUDAN ok var:\n  "
            + "\n  ".join(ihlaller)
        )

    def test_izleyici_facade_tanimaz(self):
        """ADR-0011 ve süreç görünümü bunu iddia ediyor."""
        kaynak = (
            KOK / "src/finans_ajani/arayuz/izleyici/klasor_izleyici.py"
        ).read_text(encoding="utf-8")
        assert "FinansAjani" not in kaynak

    def test_harici_bagimlilik_yoktur(self):
        """TESLIM.md 'harici bağımlılık yok' diyor."""
        toml = (KOK / "pyproject.toml").read_text(encoding="utf-8")
        govde = toml.split("[project.optional-dependencies]")[0]
        eslesme = re.search(r"^dependencies\s*=\s*\[(.*?)\]", govde,
                            re.MULTILINE | re.DOTALL)
        assert eslesme, "pyproject.toml içinde dependencies bulunamadı"
        assert not eslesme.group(1).strip(), (
            f"Harici bağımlılık eklenmiş: {eslesme.group(1)}"
        )

    def test_kalip_fisleri_adi_gecen_kaliplari_kapsar(self):
        """İster 2'nin dört kalıbı fişlerde bulunmalı."""
        fisler = (KOK / "docs/kaliplar/README.md").read_text(encoding="utf-8")
        for kalip in ("Repository", "Adapter", "Specification", "Command"):
            assert f"**{kalip}**" in fisler, f"{kalip} fişi yok"


class TestTeslimBelgesi:
    def test_teslim_belgesi_bes_isteri_de_kapsar(self):
        metin = (KOK / "TESLIM.md").read_text(encoding="utf-8")
        for ister in range(1, 6):
            assert f"## İster {ister}" in metin, f"İster {ister} bölümü yok"

    def test_durustluk_bolumu_vardir(self):
        """Yapılmayanları yazmayan bir teslim belgesi eksiktir."""
        metin = (KOK / "TESLIM.md").read_text(encoding="utf-8")
        assert "neler yapılmadı" in metin.lower()
