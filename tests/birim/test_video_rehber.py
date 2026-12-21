"""`araclar/video_rehber.py` — sahne kurulumunun testleri.

NEDEN VAR. Video bir rehber: kullanıcı onu izleyip kendi anlatımının
temposunu öğreniyor. Sahne kurulumu bozulursa video yine üretilir —
sessizce yanlış üretilir. Altyazı "üçüncü adım" derken solda başka bir
adım durursa bunu ancak on dakikalık videoyu izlerken fark edersiniz.

Videonun kendisi burada üretilmiyor: Chrome ve ffmpeg gerekir, dakikalar
sürer. Sınanan şey, üretimden ÖNCE kararlaştırılan her şey.
"""
from __future__ import annotations

import re

import pytest

import html

from araclar.video_rehber import (
    EN,
    BOY,
    HIZ,
    EN_KISA,
    SES_HIZI,
    konusma_metni,
    paragrafin_adimi,
    sahneleri_kur,
)

SAHNELER = sahneleri_kur()


class TestSahneler:
    def test_sahne_uretildi(self) -> None:
        assert len(SAHNELER) > 40, f"yalnızca {len(SAHNELER)} sahne kuruldu."

    def test_her_sahne_gecerli_html(self) -> None:
        for sira, (sayfa, _, _) in enumerate(SAHNELER):
            assert sayfa.startswith("<!DOCTYPE html>"), f"{sira}. sahne"
            assert sayfa.rstrip().endswith("</html>"), f"{sira}. sahne"

    def test_sureler_makul(self) -> None:
        for sira, (_, saniye, _) in enumerate(SAHNELER):
            assert saniye >= EN_KISA, (
                f"{sira}. sahne {saniye:.1f} sn — okunamayacak kadar kısa."
            )
            assert saniye < 40, f"{sira}. sahne {saniye:.1f} sn — çok uzun."

    def test_toplam_sure_on_bes_dakikanin_altinda(self) -> None:
        toplam = sum(s.saniye for s in SAHNELER)
        assert toplam < 15 * 60, (
            f"Video {toplam / 60:.1f} dakika; anlatımın üst sınırı 15."
        )

    def test_kapak_ve_kapanis_var(self) -> None:
        assert "prova rehberi" in SAHNELER[0].html.lower()
        assert "TESLİM İÇİN DEĞİL" in SAHNELER[0].html
        assert "Prova bitti" in SAHNELER[-1].html

    def test_markdown_imleri_sizmiyor(self) -> None:
        """`**kalın**` ve `` `kod` `` HTML'e çevrilmeli, metinde kalmamalı.

        Yalnızca altyazıya ve EKRANDA şeridine bakılıyor. Terminal
        sütununa bakılamaz: demo çıktısında maskelenmiş kart numarası
        (`****1727`) geçiyor ve o, çevrilmemiş bir kalın imi değil.
        """
        for sira, (sayfa, _, _) in enumerate(SAHNELER):
            parcalar = re.findall(
                r'<div class="soz">(.*?)</div>'
                r'|<div class="ekranda">(.*?)</div>',
                sayfa, re.S,
            )
            for altyazi, ekranda in parcalar:
                metin = altyazi or ekranda
                assert "**" not in metin, (
                    f"{sira}. sahnede çevrilmemiş ** var: {metin[:80]}"
                )
                assert "`" not in metin, (
                    f"{sira}. sahnede çevrilmemiş ` var: {metin[:80]}"
                )

    def test_cozunurluk_tam_hd(self) -> None:
        assert (EN, BOY) == (1920, 1080)
        assert f"width:{EN}px" in SAHNELER[0].html

    def test_ilerleme_cubugu_artiyor(self) -> None:
        oranlar = []
        for sayfa, _, _ in SAHNELER:
            eslesme = re.search(r'class="dolu"\s+style="width:([\d.]+)%', sayfa)
            if eslesme:
                oranlar.append(float(eslesme.group(1)))
        assert oranlar, "hiçbir sahnede ilerleme çubuğu yok."
        assert oranlar == sorted(oranlar), "ilerleme çubuğu geri gidiyor."
        assert oranlar[-1] <= 100.0

    def test_ilerleme_cubugu_gercekten_cizilir(self) -> None:
        """Genişlik doğru olabilir ama yine de görünmeyebilir.

        `.dolu` satır içi bir öğeyse tarayıcı width yüzdesini yok sayar
        ve çubuk hep boş çıkar. Bu bir kez başıma geldi: sayılar
        doğruydu, video on dakika boyunca boş çubuk gösterdi.
        """
        stil = SAHNELER[1].html
        assert ".dolu { display:block" in stil, (
            "`.dolu` display:block değil; width yüzdesi yok sayılır."
        )


class TestSeslendirme:
    """Seslendirilecek metin, altyazının imlerinden arınmış hali olmalı."""

    def test_her_sahnenin_sozu_var(self) -> None:
        sozsuz = [i for i, s in enumerate(SAHNELER) if not s.soz.strip()]
        assert not sozsuz, f"{sozsuz} numaralı sahnelerde söz yok."

    def test_imler_seslendirmeye_sizmiyor(self) -> None:
        """`**` ya da backtick okunursa ses saçmalar."""
        for sira, sahne in enumerate(SAHNELER):
            assert "**" not in sahne.soz, f"{sira}. sahnenin sözünde **"
            assert "`" not in sahne.soz, f"{sira}. sahnenin sözünde backtick"

    def test_soz_altyaziyla_ayni_sey(self) -> None:
        """Söylenen ile yazılan birbirinden kopmamalı."""
        for sahne in SAHNELER:
            eslesme = re.search(r'<div class="soz">(.*?)</div>',
                                sahne.html, re.S)
            if not eslesme:
                continue       # kapak sahneleri
            yazili = re.sub(r"<[^>]+>", "", eslesme.group(1))
            yazili = " ".join(html.unescape(yazili).split())
            assert yazili == sahne.soz, (
                f"Ekranda '{yazili[:60]}' yazıyor ama "
                f"'{sahne.soz[:60]}' okunuyor."
            )

    @pytest.mark.parametrize("ham,beklenen", [
        ("**Gerçek** veri yok.", "Gerçek veri yok."),
        ("`demo.py` koşuyor.", "demo.py koşuyor."),
        ("Düz cümle.", "Düz cümle."),
        ("Çok   boşluklu\n  cümle.", "Çok boşluklu cümle."),
    ])
    def test_konusma_metni_temizliyor(self, ham, beklenen) -> None:
        assert konusma_metni(ham) == beklenen

    def test_alt_serit_sesin_durumunu_dogru_soyluyor(self) -> None:
        """Şerit "ses yok" derken ses varsa, video kendi hakkında yalan
        söylüyor demektir. Bir kez öyle üretildi."""
        sessiz = sahneleri_kur(sesli=False)
        sesli = sahneleri_kur(sesli=True)
        icerikli = next(i for i, x in enumerate(sessiz)
                        if 'class="soz"' in x.html)
        assert "ses yok" in sessiz[icerikli].html
        assert "ses yok" not in sesli[icerikli].html
        assert "Tolga sesiyle" in sesli[icerikli].html

    def test_ses_hizi_olculmus_degerde(self) -> None:
        """1.0 çok yavaş (116 kelime/dk), 15 dakikayı zorluyor."""
        assert 1.1 <= SES_HIZI <= 1.35


class TestAdimEslemesi:
    """Altyazı "üçüncü adım" diyorsa solda demonun 3. adımı durmalı."""

    @pytest.mark.parametrize("cumle,beklenen", [
        ("Birinci adım: sentetik ekstre üretiliyor.", 1),
        ("İkinci adım: içe aktarma.", 2),
        ("Üçüncü adım — buraya dikkat: aynı dosya.", 3),
        ("Dokuzuncu adım: rapor PDF olarak yazılıyor.", 9),
        ("Şimdi çalışır halde göstereyim.", None),
        ("", None),
    ])
    def test_sira_sozcugu_okunuyor(self, cumle: str, beklenen) -> None:
        assert paragrafin_adimi(cumle) == beklenen

    def test_canli_demo_bolumunde_adimlar_ilerliyor(self) -> None:
        """4. bölümün sahnelerinde sol sütun sabit kalmamalı."""
        demo_sahneleri = [
            s.html for s in SAHNELER
            if '<span class="no">4</span>' in s.html
        ]
        assert len(demo_sahneleri) >= 5, "canlı demo bölümü bulunamadı."
        terminaller = {
            re.search(r"<pre>(.*?)</pre>", s, re.S).group(1)
            for s in demo_sahneleri
        }
        assert len(terminaller) > 1, (
            "Canlı demo bölümünde sol sütun hiç değişmiyor; altyazı "
            "adım adım ilerlerken ekranda tek bir adım duruyor."
        )


class TestHizVarsayimi:
    def test_hiz_anlatim_metniyle_ayni(self) -> None:
        """Telemetin ve video aynı konuşma hızını varsaymalı."""
        from tests.birim.test_telemetin import TestSureButcesi
        assert HIZ == TestSureButcesi.HIZ
