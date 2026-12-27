"""veri/ornek altındaki sunum ekstreleri web'e yüklenince ne oluyor?

Beklenen satırlar üretecin kendi listesidir. Model kapalıdır: kuralların
karar vermediği satır kabul edilir, YANLIŞ kategori kabul edilmez.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest

from araclar.cesitli_ekstre_uret import AYLAR, HEDEF, YIL, belgeler

KLASORLER: dict[str, list] = {}
for _b in belgeler():
    KLASORLER.setdefault(_b.yol.split("/")[0], []).append(_b)
TEKRAR = "7-ayni-ekstre-iki-bicim"


def yukle(t, klasor) -> list[dict]:
    for b in KLASORLER[klasor]:
        t.yukle((HEDEF / b.yol).read_bytes(), Path(b.yol).name)
    kotu = [(b["ad"], b.get("not")) for b in t.iste("GET", "/api/belgeler").json
            if b["durum"] != "TAMAMLANDI"]
    assert kotu == []
    return [i for ay in AYLAR for i in t.iste(
        "GET", "/api/islemler", sorgu={"donem": f"{YIL}-{ay:02d}"}
    ).json["islemler"]]


@pytest.mark.parametrize("klasor", [k for k in KLASORLER if k != TEKRAR])
def test_klasor_eksiksiz_okunur_ve_YANLIS_siniflandirilmaz(ali, klasor):
    islemler = yukle(ali, klasor)
    beklenen = [k for b in KLASORLER[klasor] for k in b.kalemler]
    assert Counter((i["tarih"], i["aciklama"], i["kurus"]) for i in islemler
                   ) == Counter((k.tarih.isoformat(), k.aciklama, k.kurus)
                                for k in beklenen)
    dogru = {(k.aciklama, k.kurus): k.kategori for k in beklenen}
    yanlis = {(i["aciklama"], i["kategori"], dogru[i["aciklama"], i["kurus"]])
              for i in islemler if i["kategori"]
              and i["kategori"] != dogru[i["aciklama"], i["kurus"]]}
    assert yanlis == set()
    bos = sum(not i["kategori"] for i in islemler)
    assert bos <= len(islemler) * .15


def test_ayni_ekstre_iki_bicimde_BIR_kez_sayilir(ali):
    assert len(yukle(ali, TEKRAR)) == len(KLASORLER[TEKRAR][0].kalemler)


@pytest.mark.parametrize("klasor", list(KLASORLER))
def test_daireye_tiklaninca_acilan_liste_dilimle_TUTAR(ali, klasor):
    """Penceredeki harcamaların adedi ve toplamı dilimin kendisidir."""
    yukle(ali, klasor)
    for ay in AYLAR:
        sorgu = {"donem": f"{YIL}-{ay:02d}"}
        toplam, adet = Counter(), Counter()
        for i in ali.iste("GET", "/api/islemler", sorgu=sorgu).json["islemler"]:
            if i["harcama"]:
                ad = i["kategori"] or "SINIFLANDIRILMAMIS"
                toplam[ad] -= i["kurus"]
                adet[ad] += 1
        dilimler = ali.iste("GET", "/api/pano", sorgu=sorgu).json["dilimler"]
        assert toplam == {d["kategori"]: d["kurus"] for d in dilimler}
        assert adet == {d["kategori"]: d["adet"] for d in dilimler}
