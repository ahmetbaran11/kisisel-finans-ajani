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

from araclar.video_rehber import (
    EN,
    BOY,
    HIZ,
    EN_KISA,
    paragrafin_adimi,
    sahneleri_kur,
)

SAHNELER = sahneleri_kur()


class TestSahneler:
    def test_sahne_uretildi(self) -> None:
        assert len(SAHNELER) > 40, f"yalnızca {len(SAHNELER)} sahne kuruldu."

    def test_her_sahne_gecerli_html(self) -> None:
        for sira, (sayfa, _) in enumerate(SAHNELER):
            assert sayfa.startswith("<!DOCTYPE html>"), f"{sira}. sahne"
            assert sayfa.rstrip().endswith("</html>"), f"{sira}. sahne"

    def test_sureler_makul(self) -> None:
        for sira, (_, saniye) in enumerate(SAHNELER):
            assert saniye >= EN_KISA, (
                f"{sira}. sahne {saniye:.1f} sn — okunamayacak kadar kısa."
            )
            assert saniye < 40, f"{sira}. sahne {saniye:.1f} sn — çok uzun."

    def test_toplam_sure_on_bes_dakikanin_altinda(self) -> None:
        toplam = sum(s for _, s in SAHNELER)
        assert toplam < 15 * 60, (
            f"Video {toplam / 60:.1f} dakika; anlatımın üst sınırı 15."
        )

    def test_kapak_ve_kapanis_var(self) -> None:
        assert "prova rehberi" in SAHNELER[0][0].lower()
        assert "TESLİM İÇİN DEĞİL" in SAHNELER[0][0]
        assert "Prova bitti" in SAHNELER[-1][0]

    def test_markdown_imleri_sizmiyor(self) -> None:
        """`**kalın**` ve `` `kod` `` HTML'e çevrilmeli, metinde kalmamalı.

        Yalnızca altyazıya ve EKRANDA şeridine bakılıyor. Terminal
        sütununa bakılamaz: demo çıktısında maskelenmiş kart numarası
        (`****1727`) geçiyor ve o, çevrilmemiş bir kalın imi değil.
        """
        for sira, (sayfa, _) in enumerate(SAHNELER):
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
        assert f"width:{EN}px" in SAHNELER[0][0]

    def test_ilerleme_cubugu_artiyor(self) -> None:
        oranlar = []
        for sayfa, _ in SAHNELER:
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
        stil = SAHNELER[1][0]
        assert ".dolu { display:block" in stil, (
            "`.dolu` display:block değil; width yüzdesi yok sayılır."
        )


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
            s for s, _ in SAHNELER
            if '<span class="no">4</span>' in s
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
