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
from finans_ajani.alan.deger_nesneleri.normalizasyon import (
    isyeri_anahtari,
    katla,
)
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

# Web'in istemi. Yukarıdaki istem doğruluk ölçümünün parçasıdır ve
# DEĞİŞTİRİLMEZ; yoksa belgelerdeki sayılar geçersiz kalır. Üç farkı var:
# model önce işyerinin ne sattığını yazar, bilmiyorsa bunu söyleyebilir ve
# yalnızca işyeri adını görür (şehir, terminal no ve tutar onu şaşırtıyordu:
# 193 TL'lik bir market harcamasına KIRA demişti).
ISYERI_ISTEMI = """Türkiye'deki bir işyerini sınıflandır. Ad, kart ekstresinden alındı ve Türkçe harfler eksik olabilir (SOK = ŞOK).

Kategoriler:
- MARKET: süpermarket zinciri, bakkal, manav, kasap, şarküteri, su bayii
- YEMEK: restoran, kafe, fast food, fırın, pastane, tatlıcı, çay evi, bar, paket yemek
- ULASIM: akaryakıt, toplu taşıma, taksi, otopark, otobüs firması, havayolu, oto servis, araç kiralama
- FATURA: elektrik, su, doğalgaz, telefon, internet
- EGLENCE: sinema, oyun, müzik ve video üyeliği, spor salonu, park, konser
- SAGLIK: eczane, hastane, doktor, diş, optik, psikolog
- GIYIM: giysi, ayakkabı, çanta, kumaş, terzi
- EGITIM: okul, kurs, akademi, kitapçı, kırtasiye
- DIGER: kozmetik, elektronik, mobilya, yapı market, her şeyi satan internet sitesi, çiçekçi, kuaför, otel, inşaat, tamirci, hizmet ve danışmanlık, bilinmeyen

İşyeri adı: {isyeri}

Önce bu işyerinin ne sattığını yaz: adı bir marka olarak tanıyorsan ya da adın içindeki bir sözcük işi anlatıyorsa onu kullan. İkisi de yoksa "bilinmiyor" yaz ve DIGER seç.
Yalnızca JSON döndür: {{"is": "<en çok 4 kelime>", "kategori": "<listeden biri>", "guven": <0.0-1.0>}}

Örnekler:
THY -> {{"is": "havayolu", "kategori": "ULASIM", "guven": 0.95}}
MAVI JEANS -> {{"is": "giysi mağazası", "kategori": "GIYIM", "guven": 0.95}}
VATAN BILGISAYAR -> {{"is": "elektronik mağazası", "kategori": "DIGER", "guven": 0.95}}
NETFLIX COM -> {{"is": "video üyeliği", "kategori": "EGLENCE", "guven": 0.95}}
BALIKCI KEMAL -> {{"is": "balık restoranı", "kategori": "YEMEK", "guven": 0.8}}
OZTURK TICARET -> {{"is": "bilinmiyor", "kategori": "DIGER", "guven": 0.2}}
"""

_JSON_BLOGU = re.compile(r"\{.*\}", re.DOTALL)


# Sonradan eklendiler ve modele SUNULMAZLAR: ikisini de ancak satırın kendi
# metni ya da kullanıcı söyler. İstem böylece ölçümdekiyle aynı kalır.
_MODELE_SUNULMAYAN = frozenset({KategoriKodu.KANTIN, KategoriKodu.TAKSIT})


def _sunulan(istek: SiniflandirmaIstegi) -> list[KategoriKodu]:
    return [k for k in istek.sozluk if k not in _MODELE_SUNULMAYAN]


class LlmSiniflandirici:
    def __init__(
        self, istemci: LlmIstemcisi, sure_butcesi_sn: float = 20.0,
        sablon: str = ISTEM_SABLONU,
    ) -> None:
        self._istemci = istemci
        self._butce = sure_butcesi_sn
        self._sablon = sablon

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
    def _istem_kur(self, istek: SiniflandirmaIstegi) -> str:
        return self._sablon.format(
            sozluk=", ".join(k.value for k in _sunulan(istek)),
            aciklama=(istek.aciklama or "(boş)")[:300],
            isyeri=isyeri_anahtari(istek.aciklama)[:100].upper() or "(boş)",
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
            gerekce=str(veri.get("gerekce") or veri.get("is") or "")[:200],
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
        for kod in _sunulan(istek):
            if katla(kod.value) == aranan:
                return kod
        raise LlmYanitHatasi(
            f"Model sözlük dışı kategori uydurdu: {ham!r}. "
            f"Sözlük: {[k.value for k in _sunulan(istek)]}"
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
