"""`araclar/demo.py` yardımcılarının testleri.

NEDEN VAR. Demo, hocanın teslim maddelerinden biri: "yazılım çalışır
halde" gösterilecek. Demo koşarken sessizce bozulursa bu sunum
sırasında anlaşılır — düzeltmek için en kötü an orasıdır.

Burada demonun tamamı koşturulmaz (dosya üretir, PDF yazar, dakikalar
sürer). Koşturulan şey, demonun KIRILGAN yeri: CLI çıktısından işlem
anahtarını ayıklayan ayrıştırıcı. 8. adım bu anahtarla `duzelt` ve
`geri-al` komutlarını gerçekten çağırıyor; ayrıştırıcı yanılırsa adım
sessizce atlanır ve demo "çalışır halde" olmayı bırakır.
"""
from __future__ import annotations

import pytest

from araclar.demo import ilk_anahtar

# `listele` komutunun gerçek çıktısı (demo koşusundan alınmıştır).
GERCEK_CIKTI = """Toplam 47 işlem. İlk 1:
ANAHTAR    TARIH              TUTAR KATEGORI  KAYNAK     AÇIKLAMA
0fb8c236   2026-03-01     81,89 TRY EGITIM    KURAL      KIRTASIYE AS TERM 2698 ****1727
"""


class TestIlkAnahtar:
    def test_gercek_ciktidan_okunur(self) -> None:
        assert ilk_anahtar(GERCEK_CIKTI) == "0fb8c236"

    def test_basliklar_anahtar_sanilmaz(self) -> None:
        """'ANAHTAR' başlığı sekiz harf ama onaltılık değil."""
        yalniz_baslik = (
            "Toplam 0 işlem. İlk 1:\n"
            "ANAHTAR    TARIH              TUTAR KATEGORI\n"
        )
        assert ilk_anahtar(yalniz_baslik) is None

    def test_ilk_satir_alinir(self) -> None:
        cok = GERCEK_CIKTI + (
            "7ab43661   2026-03-16     73,00 TRY -         -\n"
        )
        assert ilk_anahtar(cok) == "0fb8c236"

    def test_bos_cikti_cokmez(self) -> None:
        assert ilk_anahtar("") is None

    @pytest.mark.parametrize(
        "satir",
        [
            "0fb8c23    2026-03-01",      # yedi hane
            "0fb8c2360  2026-03-01",      # dokuz hane
            "0FB8C236   2026-03-01",      # büyük harf
            "0fb8c23g   2026-03-01",      # onaltılık olmayan harf
        ],
    )
    def test_bicime_uymayan_reddedilir(self, satir: str) -> None:
        assert ilk_anahtar(satir) is None


class TestDemoAdimlari:
    """Demo planı ile demonun kendisi aynı sayıda adım anlatmalı."""

    def test_plan_ve_arac_ayni_adim_sayisini_soyluyor(self) -> None:
        import re
        from pathlib import Path
        kok = Path(__file__).resolve().parents[2]
        plan = (kok / "docs" / "teslim" / "demo-plani.md").read_text(
            encoding="utf-8"
        )
        plandaki = {
            int(n) for n in re.findall(r"^\| \d+:\d\d \| (\d+) —", plan, re.M)
        }
        kaynak = (kok / "araclar" / "demo.py").read_text(encoding="utf-8")
        aractaki = kaynak.count("baslik(")  - 1   # tanımın kendisi hariç
        assert plandaki == set(range(1, aractaki + 1)), (
            f"Plan {sorted(plandaki)} adımdan söz ediyor; "
            f"demo.py {aractaki} adım basıyor."
        )
