from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from finans_ajani.alan.varliklar.ekstre_durumu import (
    BAYATLIK_ESIGI,
    Durum,
    EkstreDurumu,
    Karar,
)

AN = datetime(2026, 3, 20, 12, 0, 0)


class TestEkstreDurumu:
    def test_tamamlandi_atlanir(self):
        assert EkstreDurumu(Durum.TAMAMLANDI, AN).isle(AN) is Karar.ATLA

    def test_tamamlandi_zorlanirsa_baslar(self):
        assert (
            EkstreDurumu(Durum.TAMAMLANDI, AN).isle(AN, zorla=True) is Karar.BASLAT
        )

    def test_taze_isleniyor_atlanir(self):
        """Başka bir çalıştırma sürüyor; ikinci kez başlamak satır kaybettirir."""
        durum = EkstreDurumu(Durum.ISLENIYOR, AN - timedelta(minutes=1))
        assert durum.isle(AN) is Karar.ATLA

    def test_bayat_isleniyor_kurtarilir(self):
        durum = EkstreDurumu(Durum.ISLENIYOR, AN - BAYATLIK_ESIGI - timedelta(seconds=1))
        assert durum.isle(AN) is Karar.KURTAR

    def test_zamansiz_isleniyor_kurtarilir(self):
        assert EkstreDurumu(Durum.ISLENIYOR, None).isle(AN) is Karar.KURTAR

    @pytest.mark.parametrize(
        "durum", [Durum.KARANTINA, Durum.MUTABAKAT_GEREKLI]
    )
    def test_kullanici_karari_bekleyen_durumlar(self, durum):
        assert EkstreDurumu(durum, AN).isle(AN) is Karar.ELLE_MUDAHALE
        assert EkstreDurumu(durum, AN).isle(AN, zorla=True) is Karar.BASLAT

    def test_beklemede_baslar(self):
        assert EkstreDurumu(Durum.BEKLEMEDE, None).isle(AN) is Karar.BASLAT
