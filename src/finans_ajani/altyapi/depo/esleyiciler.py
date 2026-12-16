"""Varlık modeli ile kalıcılık modeli arasındaki eşleyiciler.

ORM kullanılmıyor (ADR-0006): alan modeli veritabanı şemasından bağımsız kalsın
diye. Bedeli bu dosyadır — elle yazılır ve bakım ister.
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime

from finans_ajani.alan.deger_nesneleri.guven_skoru import GuvenSkoru
from finans_ajani.alan.deger_nesneleri.islem_yonu import IslemYonu
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.deger_nesneleri.para import Para
from finans_ajani.alan.varliklar.ekstre import Ekstre
from finans_ajani.alan.varliklar.ekstre_durumu import Durum
from finans_ajani.alan.varliklar.islem import Islem


def _tarih(metin: str | None) -> date | None:
    return date.fromisoformat(metin) if metin else None


def _zaman(metin: str | None) -> datetime | None:
    return datetime.fromisoformat(metin) if metin else None


def islem_satirina(islem: Islem) -> tuple:
    return (
        islem.islem_anahtari, islem.grup_anahtari, islem.ordinal,
        islem.anahtar_surumu, islem.banka_ref_anahtari, islem.banka_referans_no,
        islem.hesap_id, islem.tarih.isoformat(), islem.aciklama,
        islem.tutar.kurus, islem.tutar.birim, islem.yon.value,
        islem.karsi_taraf, islem.kanal,
        islem.kategori.value if islem.kategori else None,
        float(islem.guven) if islem.guven is not None else None,
        islem.kategori_kaynagi, islem.kaynak_ekstre_ozeti,
    )


def satirdan_islem(satir: sqlite3.Row) -> Islem:
    return Islem(
        islem_anahtari=satir["islem_anahtari"],
        grup_anahtari=satir["grup_anahtari"],
        ordinal=satir["ordinal"],
        anahtar_surumu=satir["anahtar_surumu"],
        banka_ref_anahtari=satir["banka_ref_anahtari"],
        banka_referans_no=satir["banka_referans_no"],
        hesap_id=satir["hesap_id"],
        tarih=date.fromisoformat(satir["tarih"]),
        aciklama=satir["aciklama"],
        tutar=Para(satir["tutar_kurus"], satir["para_birimi"]),
        yon=IslemYonu(satir["yon"]),
        karsi_taraf=satir["karsi_taraf"],
        kanal=satir["kanal"],
        kategori=KategoriKodu(satir["kategori"]) if satir["kategori"] else None,
        guven=GuvenSkoru(satir["guven"]) if satir["guven"] is not None else None,
        kategori_kaynagi=satir["kategori_kaynagi"],
        kaynak_ekstre_ozeti=satir["kaynak_ekstre_ozeti"],
    )


def ekstre_satirina(ekstre: Ekstre) -> tuple:
    return (
        ekstre.icerik_ozeti, ekstre.hesap_id, ekstre.ilk_gorulen_ad, ekstre.boyut,
        ekstre.kaynak_profil, ekstre.durum.value, ekstre.deneme_sayisi,
        ekstre.dosya_yolu,
        ekstre.ilk_isleme_zamani.isoformat() if ekstre.ilk_isleme_zamani else None,
        ekstre.son_isleme_zamani.isoformat() if ekstre.son_isleme_zamani else None,
        ekstre.donem_baslangic.isoformat() if ekstre.donem_baslangic else None,
        ekstre.donem_bitis.isoformat() if ekstre.donem_bitis else None,
        ekstre.not_metni,
    )


def satirdan_ekstre(satir: sqlite3.Row) -> Ekstre:
    return Ekstre(
        icerik_ozeti=satir["icerik_ozeti"],
        hesap_id=satir["hesap_id"],
        ilk_gorulen_ad=satir["ilk_gorulen_ad"],
        boyut=satir["boyut"],
        kaynak_profil=satir["kaynak_profil"],
        durum=Durum(satir["durum"]),
        deneme_sayisi=satir["deneme_sayisi"],
        dosya_yolu=satir["dosya_yolu"],
        ilk_isleme_zamani=_zaman(satir["ilk_isleme_zamani"]),
        son_isleme_zamani=_zaman(satir["son_isleme_zamani"]),
        donem_baslangic=_tarih(satir["donem_baslangic"]),
        donem_bitis=_tarih(satir["donem_bitis"]),
        not_metni=satir["not_metni"],
    )
