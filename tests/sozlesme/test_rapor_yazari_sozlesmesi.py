"""`RaporYazari` portunun sözleşme testi (Y1-Y3).

Sınıflandırıcı sözleşmesiyle aynı mantık: test gerçeklemeyi DEĞİL, portu
sınar. Bugün tek gerçekleme var (PDF); yarın bir HTML ya da CSV yazarı
eklenirse `GERCEKLEMELER` listesine girer ve AYNI maddelerden geçmek
zorunda kalır. Sözleşme bir sınıfın değil, portun özelliğidir.
"""

from __future__ import annotations

import pytest

from finans_ajani.altyapi.yazici.pdf_yazici import PdfRaporYazari

GERCEKLEMELER = [PdfRaporYazari]


@pytest.fixture(params=GERCEKLEMELER, ids=lambda s: s.__name__)
def yazar(request):
    return request.param()


class TestRaporYazariSozlesmesi:
    def test_y1_sorgudur_diske_dokunmaz(self, yazar, tmp_path, monkeypatch):
        """Y1: `yaz` dosya açmaz; nereye yazılacağına çağıran karar verir."""
        monkeypatch.chdir(tmp_path)
        oncesi = set(tmp_path.rglob("*"))
        yazar.yaz(["bir", "iki"], "başlık")
        assert set(tmp_path.rglob("*")) == oncesi, "yaz() diske yazdı"

    def test_y1_girdiyi_degistirmez(self, yazar):
        """Y1'in ikinci yüzü: verilen liste bozulmadan kalmalı."""
        satirlar = ["bir", "iki"]
        kopya = list(satirlar)
        yazar.yaz(satirlar, "x")
        assert satirlar == kopya

    def test_y2_bos_liste_cokmez(self, yazar):
        """Y2: işlemsiz dönem de geçerli bir belge üretmeli."""
        ham = yazar.yaz([], "boş")
        assert isinstance(ham, bytes) and len(ham) > 0

    def test_y2_tek_bos_satir_cokmez(self, yazar):
        assert len(yazar.yaz([""], "")) > 0

    def test_y3_satirlar_oldugu_gibi_gecer(self, yazar):
        """Y3: hizalama boşlukları korunmalı; sarma/kırpma yapılmamalı.

        Rapor sütunlarını boşlukla hizalar. Gerçekleme satırı yeniden
        biçimlerse tablo PDF'te eğrilir.
        """
        satir = "MARKET" + " " * 8 + "2940,72 TRY" + "   12" + "   9%"
        ham = yazar.yaz([satir], "")
        assert satir.encode("cp1254") in ham

    def test_y3_uzun_satir_kirpilmaz(self, yazar):
        uzun = "A" * 200
        assert uzun.encode("cp1254") in yazar.yaz([uzun], "")

    def test_uzanti_nokta_ile_baslar(self, yazar):
        assert yazar.uzanti.startswith(".") and len(yazar.uzanti) > 1

    def test_ayni_girdi_ayni_cikti(self, yazar):
        """Belge üretimi belirlenimci olmalı: rastgelelik ya da zaman damgası yok.

        Zaman damgası eklenseydi aynı rapor her koşuda farklı bayt
        üretirdi; bu, çıktıyı karşılaştırılamaz yapardı.
        """
        a = yazar.yaz(["x", "y"], "b")
        b = yazar.yaz(["x", "y"], "b")
        assert a == b
