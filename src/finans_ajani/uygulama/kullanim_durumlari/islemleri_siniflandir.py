"""IslemleriSiniflandir — İster 1'in GÖRÜNÜR kanıtı.

Bu dosyada "kural" veya "LLM" kelimesi GEÇMEZ. Use-case elindeki
`Siniflandirici`nin hangisi olduğunu bilmez, bilmek de istemez. Hangisinin
takılacağına bileşim kökü karar verir.

Hocanın isteri aynen şöyle diyordu: "Use-case katmanı tek bir sınıflandırıcı
portuna bağlıdır." Bu dosya o cümlenin kodu.

Boru hattı ayrımı (İster 3): içe aktarma ile sınıflandırma AYRI kullanım
durumlarıdır. İçe aktarma sınıflandırma yapmaz; sınıflandırma dosya okumaz.
Biri çökerse diğeri çalışmaya devam eder, tekrar çalıştırılabilir.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.varliklar.islem import Islem
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaHatasi,
    SiniflandirmaIstegi,
    SiniflandirmaSonucu,
    Siniflandirici,
)


@dataclass
class SiniflandirmaOzeti:
    aday: int = 0
    siniflandirilan: int = 0
    karar_verilemeyen: int = 0
    hatali: int = 0
    kaynak_dagilimi: Counter = field(default_factory=Counter)
    kategori_dagilimi: Counter = field(default_factory=Counter)
    hatalar: list[str] = field(default_factory=list)
    _guven_toplami: float = 0.0

    @property
    def ortalama_guven(self) -> float:
        return (
            self._guven_toplami / self.siniflandirilan
            if self.siniflandirilan else 0.0
        )


def istek_kur(
    islem: Islem, sozluk: tuple[KategoriKodu, ...] = ()
) -> SiniflandirmaIstegi:
    """Islem varlığından sınıflandırma isteği türetir.

    `islem_anahtari`, `grup_anahtari`, `kaynak_ekstre_ozeti` gibi iç kimlik
    alanları BİLEREK dışarıda bırakılır: sınıflandırıcının bunlara ihtiyacı
    yoktur ve LLM'e giden veri yüzeyi ne kadar darsa gizlilik o kadar kolaydır.
    """
    return SiniflandirmaIstegi(
        islem_id=islem.islem_anahtari,
        tarih=islem.tarih,
        aciklama=islem.aciklama,
        tutar_kurus=islem.tutar.kurus,
        yon=islem.yon,
        karsi_taraf=islem.karsi_taraf,
        kanal=islem.kanal,
        kategori_sozlugu=sozluk or KategoriKodu.tum_kodlar(),
    )


class IslemleriSiniflandir:
    def __init__(
        self,
        siniflandirici: Siniflandirici,
        islem_deposu,
        transaction,
        sozluk: tuple[KategoriKodu, ...] = (),
    ) -> None:
        self._siniflandirici = siniflandirici
        self._depo = islem_deposu
        self._transaction = transaction
        self._sozluk = sozluk or KategoriKodu.tum_kodlar()

    @property
    def siniflandirici_adi(self) -> str:
        return self._siniflandirici.ad

    def calistir(self, hesap_id: str | None = None) -> SiniflandirmaOzeti:
        adaylar = self._depo.siniflandirilmamislar(hesap_id)
        ozet = SiniflandirmaOzeti(aday=len(adaylar))

        kararlar: list[tuple[Islem, SiniflandirmaSonucu]] = []
        for islem in adaylar:
            try:
                sonuc = self._siniflandirici.siniflandir(
                    istek_kur(islem, self._sozluk)
                )
            except SiniflandirmaHatasi as hata:
                # Tek bir işlemin hatası bütün koşuyu düşürmez; hat devam eder.
                ozet.hatali += 1
                if len(ozet.hatalar) < 10:
                    ozet.hatalar.append(f"{islem.islem_anahtari[:8]}: {hata}")
                continue

            self._dogrula(sonuc)
            kararlar.append((islem, sonuc))
            ozet.kaynak_dagilimi[sonuc.kaynak.value] += 1
            if sonuc.karar_verildi:
                ozet.siniflandirilan += 1
                ozet.kategori_dagilimi[sonuc.kategori.value] += 1
                ozet._guven_toplami += float(sonuc.guven)
            else:
                ozet.karar_verilemeyen += 1

        # Yazma TEK transaction'da: yarım kalan bir koşu kısmi kategori bırakmaz.
        with self._transaction():
            for islem, sonuc in kararlar:
                if not sonuc.karar_verildi:
                    continue
                self._depo.kategori_guncelle(
                    islem.islem_anahtari,
                    sonuc.kategori,
                    sonuc.guven,
                    sonuc.kaynak.value,
                )
        return ozet

    def _dogrula(self, sonuc: SiniflandirmaSonucu) -> None:
        """Sözleşmenin S1 maddesini ÇALIŞMA ANINDA da zorlar.

        Sözleşme testi geliştirme anındaki güvencedir; bu kontrol üretimdeki
        güvencedir. LLM gerçeklemesi sözlük dışına çıkan bir kategori
        uydurursa, bozuk veri veritabanına yazılmadan önce yakalanır.
        """
        if sonuc.kategori not in self._sozluk:
            raise SiniflandirmaHatasi(
                f"Sözlük dışı kategori döndü: {sonuc.kategori}. "
                f"Geçerli sözlük: {[k.value for k in self._sozluk]}"
            )
