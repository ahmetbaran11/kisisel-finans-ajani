"""Alan nesnelerini JSON'a ve rapor satırlarına çevirir. Hesap YAPMAZ."""
from __future__ import annotations

from collections import Counter

from finans_ajani.alan.varliklar.ekstre import Ekstre
from finans_ajani.alan.varliklar.ekstre_durumu import Durum
from finans_ajani.alan.varliklar.islem import Islem
from finans_ajani.uygulama.kullanim_durumlari.maas import (
    MaasDurumu,
    MaasKaynagi,
)
from finans_ajani.uygulama.kullanim_durumlari.pano import Pano

_BELGE_DURUMU = {
    Durum.TAMAMLANDI: "TAMAMLANDI",
    Durum.MUTABAKAT_GEREKLI: "KONTROL",
    Durum.KARANTINA: "HATA",
    Durum.ISLENIYOR: "ANALIZ",
    Durum.BEKLEMEDE: "ANALIZ",
}

ADLAR = {
    "MARKET": "Market", "ULASIM": "Ulaşım", "FATURA": "Faturalar",
    "EGLENCE": "Eğlence", "SAGLIK": "Sağlık", "GIYIM": "Giyim",
    "EGITIM": "Eğitim", "YEMEK": "Yemek", "KIRA": "Kira", "KANTIN": "Kantin", "TAKSIT": "Taksitler",
    "GELIR": "Gelir",
    "TRANSFER": "Transfer", "DIGER": "Diğer",
    "SINIFLANDIRILMAMIS": "Sınıflandırılmamış",
}


def islem_json(islem: Islem | None) -> dict | None:
    if islem is None:
        return None
    return {
        "id": islem.islem_anahtari,
        "tarih": islem.tarih.isoformat(),
        "aciklama": islem.aciklama,
        "kurus": islem.isaretli_kurus,
        "kategori": islem.kategori.value if islem.kategori else None,
        "kaynak": islem.kategori_kaynagi,
        "hesap": islem.hesap_id,
    }


def ilerleme_json(islemler: list[Islem]) -> dict:
    """Bir belgenin işlemleri hangi adımda sınıflandı?"""
    say = Counter(i.kategori_kaynagi if i.kategori else None for i in islemler)
    return {"toplam": len(islemler), "kalan": say[None],
            "kural": say["KURAL"], "model": say["LLM"],
            "hafiza": say["HAFIZA"] + say["ELLE"]}


def maas_json(maas: MaasDurumu) -> dict:
    return {
        "ay": maas.ay,
        "kaynak": maas.kaynak.value,
        "kurus": maas.tutar.kurus,
        "sorulmali": maas.sorulmali,
        "adaylar": [islem_json(i) for i in maas.adaylar],
    }


def ekstre_json(ekstre: Ekstre) -> dict:
    return {
        "id": ekstre.icerik_ozeti,
        "ad": ekstre.ilk_gorulen_ad,
        "tur": ekstre.ilk_gorulen_ad.rpartition(".")[2].upper(),
        "zaman": ekstre.son_isleme_zamani.isoformat()
        if ekstre.son_isleme_zamani else None,
        "durum": _BELGE_DURUMU[ekstre.durum],
        "not": ekstre.not_metni,
        "hesap": ekstre.hesap_id,
    }


def pano_json(pano: Pano) -> dict:
    return {
        "donem": pano.donem.etiket,
        "islem_sayisi": pano.rapor.islem_sayisi,
        "gelir": pano.gelir_kurus,
        "gider": pano.gider_kurus,
        "net": pano.net_kurus,
        "gelir_degisimi": pano.gelir_degisimi,
        "gider_degisimi": pano.gider_degisimi,
        "limit": pano.limit_kurus,
        "dilimler": [
            {"kategori": d.kategori, "kurus": d.kurus, "adet": d.adet,
             "oran": d.oran} for d in pano.dilimler
        ],
        "maas": maas_json(pano.maas),
        "en_yuksek": islem_json(pano.en_yuksek),
        "en_dusuk": islem_json(pano.en_dusuk),
        "gunluk_ortalama": pano.gunluk_ortalama_kurus,
        "kendi_transferi": pano.rapor.kendi_transferi.kurus,
        "son_islemler": [islem_json(i) for i in pano.son_islemler],
        "butceler": [
            {"kategori": b.kalem.ad, "harcanan": b.harcanan.kurus,
             "limit": b.limit.kurus, "seviye": b.seviye.value}
            for b in pano.rapor.butceler
        ],
    }


def tl(kurus: int) -> str:
    """-123456 -> '-1.234,56 TL'. (PDF'in cp1254 kodlamasında ₺ yoktur.)"""
    tam, kesir = divmod(abs(kurus), 100)
    metin = f"{tam:,}".replace(",", ".")
    return f"{'-' if kurus < 0 else ''}{metin},{kesir:02d} TL"


def rapor_satirlari(pano: Pano, ad_soyad: str) -> list[str]:
    satirlar = [
        f"DÖNEM RAPORU — {pano.donem}", f"Hazırlanan kişi: {ad_soyad}",
        f"{pano.rapor.islem_sayisi} işlem", "",
        f"{'TOPLAM GELİR':<22}{tl(pano.gelir_kurus):>18}",
        f"{'TOPLAM GİDER':<22}{tl(pano.gider_kurus):>18}",
        f"{'NET':<22}{tl(pano.net_kurus):>18}", "",
    ]
    if pano.maas.gelire_eklenecek_kurus:
        satirlar += [
            "[i] Gelirin " + tl(pano.maas.gelire_eklenecek_kurus)
            + " kadarı elle girilen maaştır;", "    ekstrede yer almaz.", "",
        ]
    elif pano.maas.kaynak is MaasKaynagi.EKSIK:
        satirlar += ["[!] Bu ay için maaş bilgisi yok; gelir eksik olabilir.",
                     ""]
    satirlar += [f"{'KATEGORİ':<22}{'TUTAR':>18}{'ADET':>6}{'PAY':>7}",
                 "-" * 53]
    satirlar += [
        f"{ADLAR[d.kategori]:<22}{tl(d.kurus):>18}{d.adet:>6}"
        f"{'%' + str(round(d.oran * 100)):>7}" for d in pano.dilimler
    ]
    if pano.rapor.butceler:
        satirlar += ["", "BÜTÇE", "-" * 53]
        satirlar += [
            f"{ADLAR[b.kalem.ad]:<14}{tl(b.harcanan.kurus):>16} / "
            f"{tl(b.limit.kurus):>14}  {b.seviye}"
            for b in pano.rapor.butceler
        ]
    return satirlar
