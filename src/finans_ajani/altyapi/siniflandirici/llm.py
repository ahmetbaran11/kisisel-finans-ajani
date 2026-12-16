"""LlmSiniflandirici — portun İKİNCİ gerçeklemesi (İster 1).

Kural tabanlı gerçeklemeyle AYNI sözleşmeyi imzalar ve AYNI testten geçer.
Farkları sözleşmenin İÇİNDE kalır:

  * `yetenek = DAIMA_KARAR_VERIR`: sözlükten her zaman birini seçer, asla
    "bilmiyorum" demez. Bu bir ÜSTÜNLÜK DEĞİL, bir TAVIRDIR — bilmediğinde
    de tahmin eder. İster 4'ün ölçümü tam olarak bu tavrın bedelini sayar.
  * Kararlılığı 1.0 değildir; `temperature=0` ile yükselir ama garanti olmaz.
  * Süre bütçesi saniyeler mertebesindedir, milisaniyeler değil.

Modelin sözlük dışı bir kategori uydurması bir AĞ HATASI DEĞİLDİR; bu yüzden
`LlmYanitHatasi` olarak ayrı ele alınır ve sessizce DIGER'e çevrilmez.
Çevirseydik halüsinasyon oranı ölçülemez hâle gelirdi.
"""
from __future__ import annotations

import json
import re

from finans_ajani.alan.deger_nesneleri.guven_skoru import GuvenSkoru
from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.alan.deger_nesneleri.normalizasyon import katla
from finans_ajani.uygulama.portlar.llm_istemcisi import (
    LlmIstemcisi,
    LlmYanitHatasi,
)
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaIstegi,
    SiniflandirmaSonucu,
    SiniflandiriciKaynagi,
    Yetenek,
)

ISTEM_SABLONU = """Sen bir banka ekstresi kategorilendirme aracısın.
Aşağıdaki işlemi SADECE verilen kategori listesinden birine ata.

Kategori listesi: {sozluk}

İşlem:
- açıklama: {aciklama}
- tutar: {tutar} TL
- yön: {yon}
- kanal: {kanal}

Kurallar:
1. Kategori MUTLAKA listeden olmalı. Liste dışı bir şey yazma.
2. Emin değilsen DIGER yaz ve güveni düşük ver.
3. Yalnızca JSON döndür, başka hiçbir şey yazma.

JSON biçimi:
{{"kategori": "<liste_elemani>", "guven": <0.0-1.0 arası sayı>, "gerekce": "<kısa>"}}
"""

_JSON_BLOGU = re.compile(r"\{.*\}", re.DOTALL)


class LlmSiniflandirici:
    def __init__(
        self, istemci: LlmIstemcisi, sure_butcesi_sn: float = 20.0
    ) -> None:
        self._istemci = istemci
        self._butce = sure_butcesi_sn

    @property
    def ad(self) -> str:
        return f"llm({self._istemci.model_adi})"

    @property
    def yetenek(self) -> Yetenek:
        return Yetenek.DAIMA_KARAR_VERIR

    @property
    def sure_butcesi_sn(self) -> float:
        return self._butce

    # ------------------------------------------------------------------
    def siniflandir(self, istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu:
        istem = self._istem_kur(istek)
        ham = self._istemci.uret(istem, self._butce)
        return self._yaniti_coz(ham, istek)

    # ------------------------------------------------------------------
    @staticmethod
    def _istem_kur(istek: SiniflandirmaIstegi) -> str:
        return ISTEM_SABLONU.format(
            sozluk=", ".join(k.value for k in istek.sozluk),
            aciklama=(istek.aciklama or "(boş)")[:300],
            tutar=f"{istek.tutar_kurus // 100},{istek.tutar_kurus % 100:02d}",
            yon=istek.yon.value,
            kanal=istek.kanal or "(bilinmiyor)",
        )

    def _yaniti_coz(
        self, ham: str, istek: SiniflandirmaIstegi
    ) -> SiniflandirmaSonucu:
        eslesme = _JSON_BLOGU.search(ham or "")
        if eslesme is None:
            raise LlmYanitHatasi(
                f"Yanıtta JSON bulunamadı: {(ham or '')[:120]!r}"
            )
        try:
            veri = json.loads(eslesme.group(0))
        except json.JSONDecodeError as hata:
            raise LlmYanitHatasi(
                f"Yanıt geçerli JSON değil: {hata}"
            ) from hata
        if not isinstance(veri, dict):
            raise LlmYanitHatasi(f"Yanıt nesne değil: {type(veri).__name__}")

        kategori = self._kategoriyi_coz(veri.get("kategori"), istek)
        return SiniflandirmaSonucu(
            kategori=kategori,
            guven=self._guveni_coz(veri.get("guven")),
            kaynak=SiniflandiriciKaynagi.LLM,
            gerekce=str(veri.get("gerekce", ""))[:200],
        )

    @staticmethod
    def _kategoriyi_coz(ham, istek: SiniflandirmaIstegi) -> KategoriKodu:
        """Sözlük dışı cevap HATADIR, sessizce DIGER'e çevrilmez.

        Küçük yerel modeller "Market" veya "market " gibi biçimsel sapmalar
        üretir; bunlar hoşgörülür. Uydurulmuş bir KATEGORİ ise hoşgörülmez —
        aradaki fark, biçim hatası ile halüsinasyon arasındaki farktır.
        """
        if not isinstance(ham, str) or not ham.strip():
            raise LlmYanitHatasi(f"Kategori alanı yok veya boş: {ham!r}")
        aranan = katla(ham.strip())
        for kod in istek.sozluk:
            if katla(kod.value) == aranan:
                return kod
        raise LlmYanitHatasi(
            f"Model sözlük dışı kategori uydurdu: {ham!r}. "
            f"Sözlük: {[k.value for k in istek.sozluk]}"
        )

    @staticmethod
    def _guveni_coz(ham) -> GuvenSkoru:
        """Aralık dışı güven KIRPILIR, hata sayılmaz.

        Model 1.5 veya -0.2 verebilir; bu bir ölçek hatasıdır, kategori
        uydurmak gibi anlam hatası değildir. Sözleşmenin S2 maddesi burada
        zorlanır.
        """
        try:
            deger = float(ham)
        except (TypeError, ValueError):
            deger = 0.5
        return GuvenSkoru(min(1.0, max(0.0, deger)))
