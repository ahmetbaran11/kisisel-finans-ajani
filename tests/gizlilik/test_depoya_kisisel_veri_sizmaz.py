"""Depoya kişisel veri sızmadığını denetler.

NEDEN BU TEST VAR: proje artık GERÇEK banka ekstreleriyle de kullanılıyor.
`.gitignore` doğru yazıldığı sürece sorun yok — ama `.gitignore` sessizce
yanlış yazılabilen bir dosyadır. Nitekim bir kez yanlış yazıldı: belgeler
"ekstreni `veri/gelen/` klasörüne bırak" diyordu ve o klasör sürüm
kontrolüne dâhildi.

Bu test `.gitignore`'a GÜVENMEZ; git'in gerçekten izleyeceği dosyaların
içine bakar ve tanımadığı bir kimlik numarası bulursa patlar.

Maskeleme testlerinden (test_maskeleme.py) farkı: orası LLM'e GİDEN
veriyi, burası DEPOYA GİREN veriyi korur. İkisi ayrı sınırdır.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[2]

# --- Tanınan sentetik değerler -------------------------------------
# Üreteçlerin ve testlerin kullandığı sahte kimlikler. Rakamlar
# boşluksuz tutulur; karşılaştırma da boşluksuz yapılır.
TANINAN_HESAPLAR = {
    "TR330006100519786457841326",   # üreteçlerin sahte hesabı
    "TR870009900123456789012345",   # PDF üretecinin sahte hesabı
    "TR000000000000000000000000",   # veri/ornek-profil.json şablonu
}
TANINAN_KIMLIKLER = {
    "12345678901",                  # maskeleme testlerinin sahte TCKN'si
}
TANINAN_KARTLAR = {
    "4532111122223333",
    "5406670123456789",
}
TANINAN_TELEFONLAR = {
    "05321112233",
}
TANINAN_EPOSTALAR = {
    "ad.soyad@ornek.com",
    "ahmet.baran@ornek.com",
    # Hocanın ders sunumlarındaki kurumsal adresi; sunumların kendisi
    # dağıtılmış materyaldir.
    "ibrahim.kok@istiklal.edu.tr",
}

_IBAN = re.compile(r"TR[\s]?\d{2}[\s\d]{20,32}")
_TCKN = re.compile(r"(?<![\d.])[1-9]\d{10}(?![\d.])")
_KART = re.compile(r"(?<!\d)\d{4}[\s-]\d{4}[\s-]\d{4}[\s-]\d{4}(?!\d)")
_TEL = re.compile(r"(?<!\d)0[\s]?5\d{2}[\s]?\d{3}[\s]?\d{2}[\s]?\d{2}(?!\d)")
_EPOSTA = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

_METINSIZ = {".db", ".sqlite3", ".png", ".jpg", ".jpeg", ".ico", ".zip"}


def _rakamla(ham: str) -> str:
    return re.sub(r"[\s-]", "", ham).upper()


def izlenecek_dosyalar() -> list[Path]:
    """Git'in gerçekten depoya alacağı dosyalar.

    `git add -A -n` kuru koşudur: hiçbir şey değiştirmez, ama
    `.gitignore` uygulandıktan SONRA geriye ne kaldığını söyler.
    """
    try:
        cikti = subprocess.run(
            ["git", "add", "-A", "-n"],
            cwd=KOK, capture_output=True, text=True, timeout=60,
        ).stdout
    except (OSError, subprocess.SubprocessError):  # pragma: no cover
        pytest.skip("git çalıştırılamadı")
    yollar = []
    for satir in cikti.splitlines():
        eslesme = re.match(r"add '(.+)'$", satir)
        if eslesme:
            yollar.append(KOK / eslesme.group(1))
    # Zaten izlenen dosyalar da dâhil olsun
    try:
        izlenen = subprocess.run(
            ["git", "ls-files"],
            cwd=KOK, capture_output=True, text=True, timeout=60,
        ).stdout.splitlines()
        yollar.extend(KOK / y for y in izlenen if y)
    except (OSError, subprocess.SubprocessError):  # pragma: no cover
        pass
    return sorted({y for y in yollar if y.is_file()})


def _metin(yol: Path) -> str:
    if yol.suffix.lower() == ".pdf":
        from finans_ajani.altyapi.okuyucu.pdf_metin import PdfOkunamadi, metni_cikar
        try:
            return metni_cikar(yol.read_bytes())
        except (PdfOkunamadi, Exception):
            return ""
    if yol.suffix.lower() in _METINSIZ:
        return ""
    try:
        return yol.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return ""


def tarama() -> list[str]:
    """Depoya girecek dosyalarda TANINMAYAN kimlik arar."""
    bulgular = []
    for yol in izlenecek_dosyalar():
        if KOK / "tests" / "gizlilik" == yol.parent and yol.name == Path(__file__).name:
            continue  # bu dosyanın kendi izin listesi
        metin = _metin(yol)
        if not metin:
            continue
        bagil = yol.relative_to(KOK).as_posix()

        for ham in _IBAN.findall(metin):
            if _rakamla(ham) not in TANINAN_HESAPLAR:
                bulgular.append(f"{bagil}: tanınmayan IBAN {ham.strip()!r}")
        # TCKN ve kart aranırken IBAN'ların içindeki rakam dizileri
        # yanlış eşleşmesin diye önce IBAN'lar metinden çıkarılır.
        temiz = _IBAN.sub(" ", metin)
        for ham in _TCKN.findall(temiz):
            if ham not in TANINAN_KIMLIKLER:
                bulgular.append(f"{bagil}: tanınmayan 11 haneli kimlik {ham!r}")
        for ham in _KART.findall(temiz):
            if _rakamla(ham) not in TANINAN_KARTLAR:
                bulgular.append(f"{bagil}: tanınmayan kart numarası {ham!r}")
        for ham in _TEL.findall(temiz):
            if _rakamla(ham) not in TANINAN_TELEFONLAR:
                bulgular.append(f"{bagil}: tanınmayan telefon {ham!r}")
        for ham in _EPOSTA.findall(metin):
            if ham.lower() not in TANINAN_EPOSTALAR:
                bulgular.append(f"{bagil}: tanınmayan e-posta {ham!r}")
    return bulgular


class TestDepoSizintisi:
    def test_depoya_tanınmayan_kimlik_girmez(self):
        bulgular = tarama()
        assert not bulgular, (
            "Depoya girecek dosyalarda tanınmayan kişisel veri var:\n  "
            + "\n  ".join(bulgular)
            + "\n\nGerçek veriyse: dosyayı .gitignore'a ekleyin. "
            "Sentetikse: bu dosyanın TANINAN_* listesine ekleyin."
        )

    def test_izlenen_klasor_surum_kontrolu_disinda(self, tmp_path):
        """`izle veri/gelen` komutu oraya GERÇEK ekstre bırakılmasını söyler."""
        deneme = KOK / "veri" / "gelen" / "_sizinti_denemesi.csv"
        deneme.write_text("tarih;aciklama;tutar\n", encoding="utf-8")
        try:
            sonuc = subprocess.run(
                ["git", "check-ignore", "-q", str(deneme)],
                cwd=KOK, capture_output=True, timeout=30,
            )
            assert sonuc.returncode == 0, (
                "veri/gelen/ içindeki dosyalar sürüm kontrolüne giriyor! "
                "Gerçek banka ekstresi oraya bırakılıyor."
            )
        finally:
            deneme.unlink(missing_ok=True)

    def test_gitkeep_korunur(self):
        """Klasörün kendisi kalmalı ki belgelerdeki komut çalışsın."""
        sonuc = subprocess.run(
            ["git", "check-ignore", "-q", "veri/gelen/.gitkeep"],
            cwd=KOK, capture_output=True, timeout=30,
        )
        assert sonuc.returncode != 0, ".gitkeep de ignore edilmiş"

    def test_dekont_ornekleri_ignore_edilir(self):
        """Dekont klasörüne konan bir dosya sürüm kontrolüne GİREMEZ.

        Klasörün İÇİNDEKİ bir yol sorulur, klasörün kendisi değil.
        Nedeni: `.gitignore` deseni `dekont_ornekleri/` — sondaki eğik
        çizgi yüzünden git bunu yalnızca DİSKTE VAR OLAN bir klasörle
        eşleştirir. Klasörün kendisi sorulduğunda, klasör silinmişse
        test gizlilik bozulmadığı hâlde kırılıyordu.

        Asıl güvence "klasör ignore listesinde mi" değil, "oraya bir
        dekont koyarsam commit'lenebilir mi" sorusudur; test de artık
        bunu soruyor ve klasör yokken de anlamlı kalıyor.
        """
        for yol in ("dekont_ornekleri/ornek.pdf", "veri/profil.json"):
            sonuc = subprocess.run(
                ["git", "check-ignore", "-q", yol],
                cwd=KOK, capture_output=True, timeout=30,
            )
            assert sonuc.returncode == 0, f"{yol} ignore edilmiyor"
