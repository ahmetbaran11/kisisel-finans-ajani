"""MaskeleyenSiniflandirici — Decorator kalıbı (İster 2 + İster 4).

Başka bir `Siniflandirici`yi sarar; arayüzünü değiştirmeden davranışına
gizlilik ekler. Sarılan nesne sarıldığını bilmez, çağıran da sarıldığını
bilmez — Decorator'ın tanımı budur.

NEREYE TAKILIR? YALNIZCA LLM HALKASININ ÜSTÜNE, zincirin tamamının üstüne
DEĞİL. Denetimde bulunan kusur buydu; iki sebebi var:

  1. ÖLÇÜM. Bütün zincir maskelenseydi kural tabanlı sınıflandırıcı da
     maskelenmiş metni görürdü. O zaman doğruluk karşılaştırması "iki
     sınıflandırıcı" değil, "maskeli metin ile maskesiz metin" farkını
     ölçerdi ve İster 4'ün sorusu cevapsız kalırdı.
  2. FAIL-CLOSED. Maskeleme başarısız olunca ne yapılacağı ancak LLM dalında
     anlamlıdır: model çağrılmaz, zincir bir sonraki halkaya devreder.
     Kural tabanlı halkanın maskeleme yüzünden durması saçma olurdu —
     o veriyi zaten dışarı çıkarmıyor.

Zincirdeki yeri: kural -> [maskeleyen(llm)] -> varsayilan
"""
from __future__ import annotations

from finans_ajani.uygulama.portlar.maskeleyici import (
    MaskelemeHatasi,
    Maskeleyici,
)
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaIstegi,
    SiniflandirmaSonucu,
    Siniflandirici,
    Yetenek,
)


class MaskeleyenSiniflandirici:
    def __init__(self, ic: Siniflandirici, maskeleyici: Maskeleyici) -> None:
        self._ic = ic
        self._maskeleyici = maskeleyici
        self.son_rapor = None  # yalnızca tanı amaçlı; değer TAŞIMAZ

    @property
    def ad(self) -> str:
        return f"maskeleyen({self._ic.ad})"

    @property
    def yetenek(self) -> Yetenek:
        """Sarılan nesnenin yeteneği AYNEN korunur.

        Decorator davranışa ekler, sözleşmeyi daraltmaz (LSP).
        """
        return self._ic.yetenek

    @property
    def sure_butcesi_sn(self) -> float:
        # Maskeleme düzenli ifade çalıştırır; küçük ama sıfır değil.
        return self._ic.sure_butcesi_sn + 0.05

    def siniflandir(self, istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu:
        # FAIL-CLOSED: maskeleme patlarsa `MaskelemeHatasi` yukarı çıkar ve
        # `self._ic.siniflandir` SATIRINA HİÇ GELİNMEZ. Gizlilik hatasında
        # varsayılan davranış "yine de gönder" değil, "gönderme"dir.
        rapor = self._maskeleyici.maskele(istek)
        self.son_rapor = rapor
        sonuc = self._ic.siniflandir(rapor.istek)

        if rapor.bir_sey_maskelendi:
            tur_listesi = ", ".join(rapor.bulunan_turler)
            from dataclasses import replace

            return replace(
                sonuc,
                gerekce=(
                    f"{sonuc.gerekce} [maskelendi: {rapor.maskelenen_sayisi} "
                    f"adet ({tur_listesi})]"
                ).strip(),
            )
        return sonuc

    @staticmethod
    def fail_closed_midir(hata: Exception) -> bool:
        """Belgeleme amaçlı: hangi hata türü modelin çağrılmadığını gösterir."""
        return isinstance(hata, MaskelemeHatasi)
