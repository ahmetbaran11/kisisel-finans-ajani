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


class TestSayilarGuncel:
    """Belgedeki test sayısı bayatlamasın.

    NEDEN: TESLIM.md'deki "N test geçiyor" satırı üç kez bayat yakalandı
    ve hiçbiri fark edilmedi, çünkü hiçbir şey onu sorgulamıyordu. Hocaya
    verilen bir belgedeki yanlış sayı, belgesizlikten kötüdür.

    Sayıyı pytest'in KENDİ oturumundan okur: `testscollected`, bu koşuda
    toplanan test sayısıdır. Alt küme koşulduğunda anlamsız olacağı için
    yalnızca tam süit koşusunda sorulur.

    "Tam koşu"yu sayıya bakarak anlamak YETMEZ: `--ignore=tests/ollama`
    ile koşulduğunda da 2000'in üzerinde test toplanır, ama belgedeki
    sayı tutmaz ve denetim yanlış yere patlar. Bu yüzden toplama
    daraltan bir argüman verilmiş mi, ona da bakılır.
    """

    _ESIK = 1000  # altında "tam süit koşulmuyor" demektir

    def test_teslim_belgesindeki_sayi_gercek_sayiyla_uyusur(self, request):
        toplanan = request.session.testscollected
        yapilandirma = request.session.config
        daraltan = [
            a for a in (yapilandirma.getoption("ignore") or [])
        ] + [
            a for a in yapilandirma.invocation_params.args
            if not a.startswith("-")
        ]
        if daraltan:
            pytest.skip(
                f"toplama daraltılmış ({daraltan}); bu denetim yalnızca "
                "argümansız tam koşuda anlamlıdır"
            )
        if toplanan < self._ESIK:
            pytest.skip(
                f"tam süit koşulmuyor ({toplanan} test toplandı); "
                "bu denetim yalnızca tam koşuda anlamlıdır"
            )
        metin = (KOK / "TESLIM.md").read_text(encoding="utf-8")
        eslesme = re.search(
            r"\*\*(\d+) geçiyor\*\*, (\d+) atlanıyor(?:, (\d+) bilinen kusur)?",
            metin,
        )
        assert eslesme, "TESLIM.md'de test sonucu satırı bulunamadı"
        gecen = int(eslesme.group(1))
        atlanan = int(eslesme.group(2))
        # xfail: bilerek tutulan bilinen kusur (model kalitesi, sözleşme değil)
        bilinen = int(eslesme.group(3) or 0)
        assert gecen + atlanan + bilinen == toplanan, (
            f"TESLIM.md {gecen} geçen + {atlanan} atlanan + {bilinen} "
            f"bilinen kusur = {gecen + atlanan + bilinen} diyor; gerçek "
            f"toplanan sayı {toplanan}. Belgeyi güncelleyin."
        )


class TestSatirSayilariGuncel:
    """TESLIM.md'deki satır/dosya sayıları bayatlamasın.

    NEDEN: "Belgelerdeki satır sayıları bayattı" bir kez yakalanıp elle
    düzeltilmiş, ama teste bağlanmamıştı — ve yeniden bayatladı
    (3941 → 4021). Test sayısı için `TestSayilarGuncel` yazıldığında
    öğrenilen ders buydu: elle düzeltilen sayı yine bayatlar, denetime
    bağlanan sayı bayatlayamaz.

    Satır sayısı her commit'te oynayacağı için **tolerans** tanınır:
    küçük sapma kabul, belirgin sapma kırılma sebebidir.
    """

    _TOLERANS = 0.02  # %2

    @staticmethod
    def _say(klasor: str) -> tuple[int, int]:
        dosyalar = sorted((KOK / klasor).rglob("*.py"))
        satir = sum(
            len(d.read_text(encoding="utf-8").splitlines()) for d in dosyalar
        )
        return satir, len(dosyalar)

    @pytest.mark.parametrize(
        ("etiket", "klasor"), [("Kaynak kod", "src"), ("Test kodu", "tests")]
    )
    def test_belgedeki_sayi_gercege_yakin(self, etiket: str, klasor: str):
        metin = (KOK / "TESLIM.md").read_text(encoding="utf-8")
        eslesme = re.search(
            rf"\| {re.escape(etiket)} \| (\d+) satır, (\d+) dosya \|", metin
        )
        assert eslesme, f"TESLIM.md'de '{etiket}' satırı bulunamadı"
        yazan_satir, yazan_dosya = int(eslesme.group(1)), int(eslesme.group(2))
        gercek_satir, gercek_dosya = self._say(klasor)

        assert yazan_dosya == gercek_dosya, (
            f"TESLIM.md {etiket} için {yazan_dosya} dosya diyor; "
            f"gerçek {gercek_dosya}. Belgeyi güncelleyin."
        )
        sapma = abs(yazan_satir - gercek_satir) / gercek_satir
        assert sapma <= self._TOLERANS, (
            f"TESLIM.md {etiket} için {yazan_satir} satır diyor; gerçek "
            f"{gercek_satir} (%{sapma * 100:.1f} sapma). Belgeyi güncelleyin."
        )


class TestBelgeSayilariGuncel:
    """ADR ve kalıp sayıları bayatlamasın.

    NEDEN: bu, bayat sayı sınıfının DÖRDÜNCÜ tekrarıydı. Önce TESLIM.md'deki
    test sayısı (üç kez), sonra satır sayıları, sonra README'deki "17 ADR"
    — ADR-0018 eklendiğinde güncellenmedi. Her seferinde elle düzeltildi,
    her seferinde yeniden bayatladı. Elle düzeltilen sayı bayatlar;
    denetime bağlanan sayı bayatlayamaz.
    """

    def test_adr_sayisi_belgelerle_uyusur(self):
        gercek = len([
            d for d in (KOK / "docs" / "adr").glob("0*.md")
            if not d.name.startswith("0000")
        ])
        # "en az 4 ADR" hocanın İSTERİ, projenin sayısı değil — dışlanır.
        # Aynı şekilde "Plan 16 ADR öngörüyordu" bir plan kaydıdır.
        desen = re.compile(r"(?<!en az )(?<!Plan )(\d+) ADR")
        # Sayı 'ADR'den SONRA da yazılabiliyor: "| ADR sayısı | 19 |".
        # Bu biçim ilk denetimde gözden kaçtı ve TESLIM.md bir sürüm
        # boyunca 18 dedi; desen o yüzden iki yönlü.
        ters_desen = re.compile(r"ADR sayısı\s*\|\s*(\d+)")
        # Üçüncü biçim: "17 mimari karar kaydı". README bunu diyordu ve
        # ADR-0018 ile ADR-0019 eklenince bayatladı — yine 'ADR' sözcüğü
        # geçmediği için denetim görmedi.
        uzun_desen = re.compile(r"(\d+) mimari karar kaydı")
        # Bu iki biçimin dışında yazılan sayı denetlenmez. TESLIM.md'de
        # bir hücre "**18** (7'si tam metin...)" diyordu ve bayat kaldı:
        # sayı 'ADR' sözcüğüne hiç değmiyordu. Çözüm deseni daha da
        # genişletmek değil — her biçimi kovalamak mümkün değil —
        # BELGEYİ denetlenen biçimde yazmaktır: "19 ADR".
        for belge in ("README.md", "TESLIM.md"):
            metin = (KOK / belge).read_text(encoding="utf-8")
            yazanlar = (desen.findall(metin) + ters_desen.findall(metin)
                        + uzun_desen.findall(metin))
            for yazan in yazanlar:
                assert int(yazan) == gercek, (
                    f"{belge} '{yazan} ADR' diyor; gerçek {gercek}. "
                    "Belgeyi güncelleyin."
                )

    def test_takas_sayisi_uyusur(self):
        """Trade-off tablosundaki satır sayısı belgelerle uyuşmalı.

        README '12 takas' diyordu, TESLIM.md '13 takas'. İkisi aynı
        tabloyu sayıyordu; biri bayattı. Hangisinin doğru olduğu
        tabloya bakılarak değil, SAYILARAK bilinir.
        """
        metin = (KOK / "docs" / "trade-off.md").read_text(encoding="utf-8")
        satirlar = [
            s for s in metin.splitlines()
            if s.startswith("|") and not re.match(r"^\|[\s:|-]+\|?$", s)
        ]
        gercek = len(satirlar) - 1          # başlık satırı takas değildir
        for belge in ("README.md", "TESLIM.md"):
            okunan = (KOK / belge).read_text(encoding="utf-8")
            for yazan in re.findall(r"(\d+) takas", okunan):
                assert int(yazan) == gercek, (
                    f"{belge} '{yazan} takas' diyor; gerçek {gercek}."
                )

    def test_kalip_fisi_sayisi_uyusur(self):
        """Fiş sayısı ile kalıp sayısı AYRI şeylerdir.

        3. fiş 'Specification + Composite' iki kalıbı birden anlatır:
        11 fiş, 12 kalıp. README bir ara bunu '12 kalıp fişi' diye
        yazmıştı — fiş sayısını yanlış veriyordu.
        """
        metin = (KOK / "docs" / "kaliplar" / "README.md").read_text(
            encoding="utf-8"
        )
        fis = len(re.findall(r"^## \d+\. ", metin, re.M))
        okunan = (KOK / "README.md").read_text(encoding="utf-8")
        eslesme = re.search(r"(\d+) fiş, (\d+) kalıp", okunan)
        assert eslesme, "README'de fiş/kalıp sayısı satırı bulunamadı"
        assert int(eslesme.group(1)) == fis, (
            f"README {eslesme.group(1)} fiş diyor; gerçek {fis}."
        )


class TestKalipSayilari:
    """12 kalıp var ama fiş sayısı 11: Specification ile Composite tek
    fişi paylaşıyor.

    NEDEN TEST: belgeler bir süre "12 kalıp fişi" dedi. Hoca fişleri
    sayarsa 11 bulur ve aradaki farkı siz değil o fark eder. Sayı
    belgede duruyorsa gerçekle eşleşmeli.
    """

    @staticmethod
    def _oku() -> tuple[int, int]:
        import re
        metin = (KOK / "docs" / "kaliplar" / "README.md").read_text(
            encoding="utf-8"
        )
        tablo = re.findall(r"^\| (\d+) \| \*\*(.+?)\*\*", metin, re.M)
        fisler = re.findall(r"^## (\d+)\. (.+)$", metin, re.M)
        return len(tablo), len(fisler)

    def test_tabloda_on_iki_kalip_var(self) -> None:
        kalip, _ = self._oku()
        assert kalip == 12, f"Tabloda {kalip} kalıp listeleniyor."

    def test_fis_sayisi_belgelerle_uyusuyor(self) -> None:
        _, fis = self._oku()
        teslim = (KOK / "TESLIM.md").read_text(encoding="utf-8")
        assert f"{fis} fiş" in teslim, (
            f"README'de {fis} fiş var; TESLIM.md başka sayı söylüyor."
        )

    def test_birlesik_fis_aciklanmis(self) -> None:
        """Fiş sayısı kalıp sayısından azsa, SEBEBİ yazılı olmalı."""
        kalip, fis = self._oku()
        if kalip == fis:
            pytest.skip("fiş sayısı kalıp sayısına eşit")
        for belge in ("TESLIM.md", "docs/teslim/tam-puan-plani.html"):
            metin = (KOK / belge).read_text(encoding="utf-8")
            if "kalıp" not in metin:
                continue
            assert "Specification" in metin and "Composite" in metin, (
                f"{belge} {kalip} kalıptan söz ediyor ama {fis} fişin "
                "sebebini söylemiyor."
            )


class TestSozlesmeTestiSayisi:
    """Belgelerdeki "N sözleşme testi" sayısı gerçekle uyuşuyor mu?

    NEDEN: bu sayı projenin mimari tezinin kanıtı — "beş gerçekleme aynı
    sözleşmeden geçiyor" derken kaç testten söz edildiği önemli. Üstelik
    sözleşme testleri parametrik: yeni bir gerçekleme eklenince sayı
    KENDİLİĞİNDEN büyür, kimse farkı görmez. Nitekim TESLIM.md bir süre
    1600 derken gerçek 1608'di; onu bu test yokken kaçırdık.
    """

    @staticmethod
    def _gercek() -> int:
        import subprocess, sys, re
        ciktı = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/sozlesme",
             "--collect-only", "-q"],
            cwd=KOK, capture_output=True, text=True, timeout=180,
        ).stdout
        eslesme = re.search(r"(\d+) tests? collected", ciktı)
        assert eslesme, f"toplama sayısı okunamadı:\n{ciktı[-500:]}"
        return int(eslesme.group(1))

    @pytest.mark.parametrize("belge", ["TESLIM.md", "docs/teslim/sunum.html"])
    def test_belgedeki_sayi_gercekle_uyusur(self, belge: str) -> None:
        import re
        metin = (KOK / belge).read_text(encoding="utf-8")
        # YALNIZCA sözleşme testinden söz eden satırlara bak. Belgede
        # başka test sayıları da var (süitin tamamı, Ollama kapalı hali);
        # satırla sınırlamazsak onlar da bu denetime takılır.
        gecenler: set[int] = set()
        for satir in metin.splitlines():
            if "sozlesme" not in satir and "sözleşme test" not in satir:
                continue
            # Markdown kalını (**N**) ve HTML kalını (<b>N</b>) birlikte;
            # sunum HTML, TESLIM.md Markdown.
            desen = r"(?:\*\*|<b>)([\d.]+) (?:sözleşme )?test"
            for n in re.findall(desen, satir):
                gecenler.add(int(n.replace(".", "")))
        if not gecenler:
            pytest.skip(f"{belge} sözleşme testi sayısından söz etmiyor")
        gercek = self._gercek()
        assert gecenler == {gercek}, (
            f"{belge} {sorted(gecenler)} diyor; tests/sozlesme gerçekte "
            f"{gercek} test topluyor."
        )


class TestTamPuanPlani:
    """`docs/teslim/tam-puan-plani.html` sunumda söylenecek sayıları
    taşıyor; bayatlarsa yanlış sayı SESLİ söylenir.

    NEDEN AYRI BİR TEST: bu belge diğerlerinden farklı. Kılavuz yanlışsa
    okuyan düzeltir; bu belgedeki bir sayı yanlışsa hocanın karşısında
    söylenir ve geri alınamaz. İçindeki her sayının kaynağı projede
    duruyor — burada o kaynaklarla karşılaştırılıyor.
    """

    @staticmethod
    def _plan() -> str:
        """HTML kaynağı, boşlukları tekleştirilmiş.

        Kaynakta satırlar seksen karakterde kaydırılıyor; cümle aranırken
        o kaydırmaya takılmamak için tek boşluğa indiriliyor. Tarayıcı da
        zaten böyle okur.
        """
        ham = (KOK / "docs" / "teslim" / "tam-puan-plani.html").read_text(
            encoding="utf-8"
        )
        return " ".join(ham.split())

    def test_belge_ve_pdfi_var(self) -> None:
        for ad in ("tam-puan-plani.html", "tam-puan-plani.pdf"):
            yol = KOK / "docs" / "teslim" / ad
            assert yol.exists(), f"{ad} yok."
            assert yol.stat().st_size > 5000, f"{ad} şüpheli küçük."

    def test_dogruluk_sayilari_teslimle_ayni(self) -> None:
        """%60, %72, %79 — kaynağı TESLIM.md'deki ölçüm tablosu."""
        plan = self._plan()
        teslim = (KOK / "TESLIM.md").read_text(encoding="utf-8")
        for sayi in ("%60", "%72", "%79", "%65"):
            assert sayi in plan, f"planda {sayi} yok."
            assert sayi.replace("%", "") + "%" in teslim, (
                f"TESLIM.md artık {sayi} demiyor; plan bayatladı."
            )

    def test_tesadufi_isabet_sayisi_dogru(self) -> None:
        """Kuralın 5 tesadüfi isabeti var, hibritin 0."""
        assert "beş tesadüfi isabeti var, hibritin sıfır" in self._plan()
        teslim = (KOK / "TESLIM.md").read_text(encoding="utf-8")
        assert "5 tesadüfi isabeti var, hibritin 0" in teslim

    def test_diyagram_sayisi_dogru(self) -> None:
        diskteki = len(
            list((KOK / "docs" / "c4" / "gorseller").glob("*.svg"))
            + list((KOK / "docs" / "gorunumler" / "gorseller").glob("*.svg"))
        )
        assert f"<b>{diskteki} diyagram</b>" in self._plan(), (
            f"Diskte {diskteki} diyagram var; plan başka sayı söylüyor."
        )

    def test_video_suresi_metinle_ayni(self) -> None:
        """Plandaki süre, anlatım metninin GERÇEK uzunluğu mu?

        Sayı iki belgede birden geçiyor ve metin her düzenlendiğinde
        değişiyor. Sabit yazarsak her ikisini de elle güncellemek
        gerekir — ve biri unutulur. Onun yerine kelime burada sayılıyor.
        """
        metin = (KOK / "docs" / "teslim" / "video-metni.md").read_text(
            encoding="utf-8"
        )
        # Söylenecek metin: '>' ile başlayan satırlar.
        kelime = sum(
            len(satir.lstrip("> ").split())
            for satir in metin.splitlines()
            if satir.startswith(">")
        )
        dakika = kelime / 135  # ~135 kelime/dakika, metnin kendi varsayımı
        plan = self._plan()
        assert f"{kelime} kelime" in metin, (
            f"video-metni.md kendi uzunluğunu yanlış söylüyor; "
            f"gerçek {kelime} kelime."
        )
        assert f"{kelime} kelime" in plan, (
            f"tam-puan-plani {kelime} kelime demiyor."
        )
        # Metin noktayı, plan virgülü kullanıyor (biri Markdown, biri HTML).
        assert f"{dakika:.1f}".replace(".", ",") in plan, (
            f"plan {dakika:.1f} dakika demiyor."
        )
        assert f"{dakika:.1f} dakikalık" in metin, (
            f"video-metni.md {dakika:.1f} dakika demiyor."
        )
        assert dakika < 13, (
            f"Anlatım metni {dakika:.1f} dakika konuşma; demo ve "
            "duraklamalarla 15 dakikalık üst sınır aşılabilir."
        )

    def test_demo_adim_sayisi_dogru(self) -> None:
        kaynak = (KOK / "araclar" / "demo.py").read_text(encoding="utf-8")
        adim = kaynak.count("baslik(") - 1
        assert f"{adim} adım" in self._plan() or "dokuz adım" in self._plan()
        assert adim == 9, f"demo {adim} adım basıyor; plan 'dokuz' diyor."

    def test_sayilan_pdfler_gercekten_var(self) -> None:
        """Plan 'beş PDF'i USB'ye koyun' diyor — beşi de var mı?"""
        plan = self._plan()
        assert "Beş PDF'i" in plan
        for ad in ("kilavuz", "sunum", "demo-sunumu", "diyagramlar",
                   "kararlar"):
            yol = KOK / "docs" / "teslim" / f"{ad}.pdf"
            assert yol.exists(), f"Plan {ad}.pdf'ten söz ediyor ama yok."

    def test_adi_gecen_adrler_var(self) -> None:
        import re
        for no in sorted(set(re.findall(r"ADR-(\d{4})", self._plan()))):
            assert list((KOK / "docs" / "adr").glob(f"{no}-*.md")), (
                f"Plan ADR-{no}'e gönderiyor ama o ADR yok."
            )


class TestTeslimPdfleri:
    """`araclar/belge_pdf.py` hangi belgeleri basıyor?

    NEDEN: belgeler PDF olarak da teslim ediliyor, çünkü bir Markdown
    dosyasının çift tıklanarak açıldığında nasıl görüneceği
    bilgisayardan bilgisayara değişir. Yeni bir belge eklenirse araç onu
    KENDİLİĞİNDEN basmaz — listede adı geçmiyorsa sessizce dışarıda
    kalır ve PDF eksik teslim edilir. Bu testin işi o sessizliği bozmak.
    """

    # Hangi klasördeki belgeler hangi PDF'e girmeli.
    KAPSAM = {
        "diyagramlar.pdf": ("docs/c4", "docs/gorunumler"),
        "kararlar.pdf": ("docs/adr", "docs/kaliplar"),
    }

    @staticmethod
    def _tanimlar() -> dict:
        from araclar.belge_pdf import PDFLER
        return {t.dosya: t for t in PDFLER}

    def test_listedeki_belgeler_var(self) -> None:
        for tanim in self._tanimlar().values():
            for yol in tanim.belgeler:
                assert (KOK / yol).exists(), (
                    f"belge_pdf.py {yol} basmaya çalışıyor ama dosya yok."
                )

    def test_hicbir_belge_iki_pdfe_birden_girmiyor(self) -> None:
        gorulen: dict[str, str] = {}
        for ad, tanim in self._tanimlar().items():
            for yol in tanim.belgeler:
                assert yol not in gorulen, (
                    f"{yol} hem {gorulen[yol]} hem {ad} içinde."
                )
                gorulen[yol] = ad

    @pytest.mark.parametrize("pdf_adi", sorted(KAPSAM))
    def test_klasordeki_her_belge_listede(self, pdf_adi: str) -> None:
        tanim = self._tanimlar()[pdf_adi]
        diskteki = {
            y.relative_to(KOK).as_posix()
            for klasor in self.KAPSAM[pdf_adi]
            for y in (KOK / klasor).glob("*.md")
        }
        eksik = diskteki - set(tanim.belgeler)
        assert not eksik, (
            f"Bu belgeler {pdf_adi} içine girmiyor: {sorted(eksik)}. "
            f"araclar/belge_pdf.py içindeki PDFLER listesine ekleyin."
        )

    @pytest.mark.parametrize("pdf_adi", sorted(KAPSAM))
    def test_pdf_basilmis(self, pdf_adi: str) -> None:
        pdf = KOK / "docs" / "teslim" / pdf_adi
        assert pdf.exists(), (
            f"docs/teslim/{pdf_adi} yok; "
            f"`python araclar/belge_pdf.py` ile basın."
        )
        assert pdf.read_bytes()[:5] == b"%PDF-", f"{pdf_adi} bozuk."


class TestVideoMetni:
    """Video metninin kendi süre iddiası doğru mu?

    NEDEN: metne bir bölüm eklenince kelime sayısı artar ama belgenin
    başındaki "şu kadar dakika" cümlesi olduğu yerde kalır. Hocanın üst
    sınırı 15 dakika; yanlış bir süre iddiası kaydın ortasında fark
    edilir, ki orası düzeltmek için geç bir yerdir.
    """

    DAKIKADA_KELIME = 135

    @staticmethod
    def _metin() -> str:
        return (KOK / "docs" / "teslim" / "video-metni.md").read_text(
            encoding="utf-8"
        )

    def test_kelime_sayisi_iddiasi_dogru(self) -> None:
        metin = self._metin()
        gercek = sum(
            len(s.split()) for s in re.findall(r"^> (.*)$", metin, re.M)
        )
        iddia = re.search(r"Söylenecek metin (\d+) kelime", metin)
        assert iddia, "video-metni.md kelime sayısını söylemiyor."
        assert int(iddia.group(1)) == gercek, (
            f"Belge {iddia.group(1)} kelime diyor; gerçek sayı {gercek}."
        )

    def test_sure_ust_siniri_asilmiyor(self) -> None:
        gercek = sum(
            len(s.split())
            for s in re.findall(r"^> (.*)$", self._metin(), re.M)
        )
        dakika = gercek / self.DAKIKADA_KELIME
        # Konuşma 11 dakikayı geçerse demo ve duraklamalarla birlikte
        # 15 dakikalık üst sınır tehlikeye girer.
        assert dakika < 11, (
            f"Konuşma metni {dakika:.1f} dakika; demo ve duraklamalarla "
            f"15 dakikayı aşma riski var. Metni kısaltın."
        )


class TestKilavuzOrnekleri:
    """Kılavuzdaki örnek komutlar gerçekten var mı?

    NEDEN: kılavuzun 14. bölümü `finans <komut> --<seçenek>` biçiminde
    onlarca örnek veriyor. Bir komut yeniden adlandırılırsa ya da bir
    seçenek kaldırılırsa kılavuz sessizce yanlış olur — ve kılavuzu
    okuyan kişi programı değil kendini suçlar. Burada CLI'nin KENDİ
    ayrıştırıcısı kaynak alınıyor, elle tutulan bir liste değil.
    """

    # Kılavuzda `finans ...` diye kısaltılmış komut satırları.
    _ORNEK = re.compile(r"finans (?:--profil \w+ )?([a-z-]+)")
    # PowerShell değişkenleri ve kılavuzun kendi takma adı komut değildir.
    _KOMUT_DISI = frozenset({"iceaktar-"})

    @staticmethod
    def _kilavuz() -> str:
        return (KOK / "docs" / "teslim" / "kilavuz.html").read_text(
            encoding="utf-8"
        )

    @staticmethod
    def _cli():
        from finans_ajani.arayuz.cli.ana import _ayristirici
        return _ayristirici()

    @staticmethod
    def _alt_ayristiricilar(ayristirici) -> dict:
        """Alt KOMUTLAR. `choices` taşıyan her eylem alt komut değildir:
        `duzelt` komutunun `kategori` argümanı da choices taşır."""
        import argparse as _ap
        for eylem in ayristirici._actions:
            if isinstance(eylem, _ap._SubParsersAction):
                return dict(eylem.choices)
        return {}

    def test_ornek_komutlar_gercekten_var(self) -> None:
        komutlar = set(self._alt_ayristiricilar(self._cli()))
        assert komutlar, "CLI alt komutları okunamadı"
        gecenler = {
            k for k in self._ORNEK.findall(self._kilavuz())
            if k not in self._KOMUT_DISI
        }
        assert gecenler, "kılavuzda örnek komut bulunamadı"
        yok = gecenler - komutlar
        assert not yok, (
            f"Kılavuz olmayan komutlardan söz ediyor: {sorted(yok)}. "
            f"Gerçek komutlar: {sorted(komutlar)}"
        )

    def test_ornek_secenekler_gercekten_var(self) -> None:
        """`finans rapor --donem` gibi her komut/seçenek çifti doğru mu?"""
        altlar = self._alt_ayristiricilar(self._cli())
        satirlar = re.findall(
            r"finans (?:--profil \w+ )?([a-z-]+)([^<\n]*)", self._kilavuz()
        )
        denetlenen = 0
        for komut, kalan in satirlar:
            alt = altlar.get(komut)
            if alt is None:
                continue
            # `profil sil --onayla` gibi iç içe komutlarda seçenek ALT
            # komuta aittir; bir düzey daha inilir.
            icerdekiler = self._alt_ayristiricilar(alt)
            if icerdekiler:
                sonraki = kalan.strip().split(" ")[0] if kalan.strip() else ""
                if sonraki in icerdekiler:
                    alt = icerdekiler[sonraki]
            gecerli = {
                ad for eylem in alt._actions for ad in eylem.option_strings
            }
            for secenek in re.findall(r"(--[a-z-]+)", kalan):
                denetlenen += 1
                assert secenek in gecerli, (
                    f"`finans {komut} {secenek}` kılavuzda geçiyor ama "
                    f"böyle bir seçenek yok. Gerçekler: {sorted(gecerli)}"
                )
        assert denetlenen >= 10, (
            f"Yalnızca {denetlenen} seçenek denetlendi; desen bozulmuş olabilir."
        )

    def test_ornek_kategoriler_gercek(self) -> None:
        """`finans duzelt <anahtar> YEMEK` gibi örneklerdeki kategoriler."""
        from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
        gecerli = {k.value for k in KategoriKodu}
        gecenler = set(
            re.findall(r"finans duzelt \w+ ([A-Z]+)", self._kilavuz())
        )
        assert gecenler, "kılavuzda duzelt örneği yok"
        assert gecenler <= gecerli, (
            f"Kılavuzda olmayan kategori: {sorted(gecenler - gecerli)}"
        )


class TestSunumSayilari:
    """Sunum slaytlarındaki sayılar gerçeğe uyuyor mu?

    NEDEN: "Sayılarla proje" slaydı üç bayat sayıyla yakalandı — 6.545
    satır (gerçek 6.826), 2.096 geçen test (gerçek 2.249), 18 ADR
    (gerçek 19). Hiçbiri fark edilmemişti, çünkü denetimler yalnızca
    Markdown'a bakıyordu; HTML sunumlara bakan bir şey yoktu. Hocaya
    yansıtılacak slayttaki yanlış sayı, slayt olmamasından kötüdür.

    Sayılar noktalı yazılır (2.249), ayrıştırırken nokta atılır.
    """

    SUNUM = "docs/teslim/sunum.html"

    @staticmethod
    def _sayi_kutulari() -> dict[str, int]:
        """etiketin ilk satırı -> büyük sayı."""
        metin = (KOK / TestSunumSayilari.SUNUM).read_text(encoding="utf-8")
        kutular = re.findall(
            r'<div class="buyuk-sayi">([\d.]+)</div>'
            r'<div class="etiket">([^<]+)',
            metin,
        )
        return {etiket.strip(): int(sayi.replace(".", ""))
                for sayi, etiket in kutular}

    def test_kaynak_satir_sayisi(self) -> None:
        kutular = self._sayi_kutulari()
        assert "satır kaynak kod" in kutular, "slayttaki kutular okunamadı"
        gercek = sum(
            len(y.read_text(encoding="utf-8").splitlines())
            for y in (KOK / "src").rglob("*.py")
        )
        iddia = kutular["satır kaynak kod"]
        sapma = abs(iddia - gercek) / gercek
        assert sapma < 0.03, (
            f"Sunum {iddia} satır diyor; gerçek {gercek} "
            f"(%{sapma * 100:.1f} sapma)."
        )

    def test_adr_sayisi(self) -> None:
        gercek = len([
            y for y in (KOK / "docs" / "adr").glob("[0-9]*.md")
            if y.name != "0000-sablon.md"
        ])
        assert self._sayi_kutulari()["mimari karar kaydı"] == gercek

    def test_gecen_test_sayisi_teslim_ile_ayni(self) -> None:
        """Sunum ile TESLIM.md aynı sayıyı söylemeli.

        TESLIM.md'nin kendisi gerçek koşuya karşı denetleniyor
        (TestSayilarGuncel), yani buradaki eşitlik sunumu da gerçeğe
        bağlar.
        """
        teslim = (KOK / "TESLIM.md").read_text(encoding="utf-8")
        eslesme = re.search(r"\*\*(\d+) geçiyor\*\*", teslim)
        assert eslesme, "TESLIM.md geçen test sayısını söylemiyor"
        assert self._sayi_kutulari()["geçen test"] == int(eslesme.group(1)), (
            "Sunumdaki geçen test sayısı TESLIM.md ile uyuşmuyor."
        )

    def test_slayt_sayisi_teslim_ile_ayni(self) -> None:
        gercek = (KOK / self.SUNUM).read_text(encoding="utf-8").count(
            'class="slayt'
        )
        teslim = (KOK / "TESLIM.md").read_text(encoding="utf-8")
        eslesme = re.search(r"sunum\.html\) — (\d+) slayt", teslim)
        assert eslesme, "TESLIM.md sunum slayt sayısını söylemiyor"
        assert int(eslesme.group(1)) == gercek, (
            f"TESLIM.md {eslesme.group(1)} slayt diyor; gerçek {gercek}."
        )

    def test_sayfa_numaralari_sirali(self) -> None:
        """Slayt araya eklenince elle yazılan numaralar kayar."""
        metin = (KOK / self.SUNUM).read_text(encoding="utf-8")
        numaralar = [
            int(n) for n in
            re.findall(r'<div class="sayfa-no">(\d+)</div>', metin)
        ]
        assert numaralar, "sunumda sayfa numarası yok"
        beklenen = list(range(numaralar[0], numaralar[0] + len(numaralar)))
        assert numaralar == beklenen, (
            f"Sayfa numaraları sıralı değil: {numaralar}"
        )
