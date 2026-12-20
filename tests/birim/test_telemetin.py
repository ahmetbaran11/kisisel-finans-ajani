"""`araclar/telemetin.py` — anlatım metnini ayrıştıran kısım.

NEDEN VAR. Telemetin, video-metni.md'den ÜRETİLİYOR. Ayrıştırıcı bir
bölüm başlığını tanıyamazsa hata vermez — o bölümü sessizce atlar. Sonuç:
kayıt sırasında metnin ortasında bir bölümün eksik olduğu anlaşılır.
Kaydın ortası, bunu öğrenmek için en kötü an.

Bölümlerin SÜRE BÜTÇESİ de burada denetleniyor: bir bölümün konuşma
süresi kendisine ayrılan dakikayı aşıyorsa video 15 dakikayı aşar.
"""
from __future__ import annotations

import pytest

from araclar.telemetin import KAYNAK, bolumleri_oku

BOLUMLER = bolumleri_oku()


class TestAyristirma:
    def test_dokuz_bolum_okundu(self) -> None:
        assert len(BOLUMLER) == 9, (
            f"Anlatım metninde 9 bölüm olmalı; {len(BOLUMLER)} okundu. "
            "Başlık biçimi ('## N — Ad (M:SS–M:SS)') bozulmuş olabilir."
        )

    def test_bolum_numaralari_sirali(self) -> None:
        assert [b.no for b in BOLUMLER] == list(range(1, 10))

    def test_her_bolumun_ekran_yonergesi_var(self) -> None:
        """Ekranda ne gösterileceği yazmayan bölüm, kayıtta boş ekran."""
        eksik = [b.no for b in BOLUMLER if not b.ekran.strip()]
        assert not eksik, f"{eksik} numaralı bölümlerde [EKRAN] satırı yok."

    def test_her_bolumde_soylenecek_soz_var(self) -> None:
        bos = [b.no for b in BOLUMLER if not b.paragraflar]
        assert not bos, f"{bos} numaralı bölümlerde konuşma metni yok."

    def test_sureler_bitisik_ve_artan(self) -> None:
        """Bir bölüm bitince diğeri başlamalı; boşluk ya da çakışma olmasın."""
        for onceki, sonraki in zip(BOLUMLER, BOLUMLER[1:]):
            assert onceki.bitir == sonraki.basla, (
                f"{onceki.no}. bölüm {onceki.bitir}. saniyede bitiyor ama "
                f"{sonraki.no}. bölüm {sonraki.basla}. saniyede başlıyor."
            )

    def test_toplam_sure_on_bes_dakikayi_asmiyor(self) -> None:
        assert BOLUMLER[0].basla == 0
        assert BOLUMLER[-1].bitir <= 15 * 60, (
            f"Son bölüm {BOLUMLER[-1].bitir} saniyede bitiyor; "
            "üst sınır 900 saniye."
        )


class TestSureButcesi:
    """Her bölümün metni, kendisine ayrılan süreye sığıyor mu?"""

    HIZ = 135  # kelime/dakika — metnin kendi varsayımı

    @pytest.mark.parametrize("bolum", BOLUMLER, ids=lambda b: f"{b.no}")
    def test_bolum_metni_ayrilan_sureye_siginyor(self, bolum) -> None:
        konusma = bolum.kelime / self.HIZ * 60
        ayrilan = bolum.bitir - bolum.basla
        assert konusma <= ayrilan, (
            f"{bolum.no}. bölüm ({bolum.baslik}): {bolum.kelime} kelime = "
            f"{konusma:.0f} sn konuşma, ama {ayrilan} sn ayrılmış."
        )

    def test_toplam_konusma_butcenin_altinda(self) -> None:
        kelime = sum(b.kelime for b in BOLUMLER)
        dakika = kelime / self.HIZ
        assert dakika < 13, (
            f"{kelime} kelime = {dakika:.1f} dk konuşma. Demo ve "
            "duraklamalarla 15 dakikalık üst sınır aşılabilir."
        )


class TestBelgeIleTutarlilik:
    def test_kelime_sayisi_belgelerle_ayni(self) -> None:
        """Araç ve `tests/belgeler` aynı kuralla saymalı."""
        ham = KAYNAK.read_text(encoding="utf-8")
        belgelerin_saydigi = sum(
            len(satir.lstrip("> ").split())
            for satir in ham.splitlines()
            if satir.startswith(">")
        )
        aracin_saydigi = sum(b.kelime for b in BOLUMLER)
        assert aracin_saydigi == belgelerin_saydigi, (
            f"Araç {aracin_saydigi}, belge denetimi {belgelerin_saydigi} "
            "kelime sayıyor; iki kural ayrı düşmüş."
        )
