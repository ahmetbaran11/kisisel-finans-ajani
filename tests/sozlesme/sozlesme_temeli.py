"""Sınıflandırıcı sözleşmesi — Template Method ile paylaşılan test gövdesi.

Bu sınıf, PROJENİN MİMARİ TEZİNİN TESTİDİR. Kural tabanlı ve LLM tabanlı
gerçeklemeler aynı gövdeyi miras alır, yalnızca `siniflandirici` fikstürünü
doldurur. İkisi de AYNI maddelerden geçer; geçemeyen gerçekleme porta takılamaz.

h2/h3'teki LSP tanımının işletilmiş hâlidir: alt tür, üst türün sözleşmesini
daraltamaz. Burada "üst tür" bir sınıf değil, bir PORTTUR.

Sınıf adı bilerek `Test` ile başlamaz; pytest yalnızca alt sınıfları toplar.
"""
from __future__ import annotations

import dataclasses
import time

import pytest

from finans_ajani.alan.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.uygulama.portlar.siniflandirici import (
    SiniflandirmaHatasi,
    SiniflandirmaSonucu,
    Siniflandirici,
    SiniflandiriciKaynagi,
    Yetenek,
)

from tests.sozlesme.fiksturler import KARARLILIK_ISTEGI, ZOR_ISTEKLER

ETIKETLER = [e for e, _ in ZOR_ISTEKLER]
ISTEKLER = [i for _, i in ZOR_ISTEKLER]


class SiniflandiriciSozlesmesi:
    """Her gerçeklemenin geçmek zorunda olduğu davranış maddeleri."""

    #: Alt sınıf doldurur.
    @pytest.fixture
    def siniflandirici(self) -> Siniflandirici:
        raise NotImplementedError("Alt sınıf `siniflandirici` fikstürünü verir")

    #: S7 için beklenen kararlılık oranı. LLM alt sınıfı düşürebilir.
    kararlilik_esigi: float = 1.0

    # --- S0: yapısal uyum ---------------------------------------------
    def test_s0_porta_uyar(self, siniflandirici):
        assert isinstance(siniflandirici, Siniflandirici)
        assert isinstance(siniflandirici.ad, str) and siniflandirici.ad
        assert isinstance(siniflandirici.yetenek, Yetenek)
        assert siniflandirici.sure_butcesi_sn > 0

    # --- S1 -------------------------------------------------------------
    @pytest.mark.parametrize("istek", ISTEKLER, ids=ETIKETLER)
    def test_s1_kategori_sozluk_disina_cikmaz(self, siniflandirici, istek):
        sonuc = self._guvenli_cagir(siniflandirici, istek)
        if sonuc is None:
            return  # S8 gereği hata fırlatmak serbesttir
        assert sonuc.kategori in istek.sozluk, (
            f"Sözlük dışı kategori: {sonuc.kategori}. "
            f"Sözlük: {[k.value for k in istek.sozluk]}"
        )

    # --- S2 -------------------------------------------------------------
    @pytest.mark.parametrize("istek", ISTEKLER, ids=ETIKETLER)
    def test_s2_guven_kapali_aralikta(self, siniflandirici, istek):
        sonuc = self._guvenli_cagir(siniflandirici, istek)
        if sonuc is None:
            return
        assert 0.0 <= float(sonuc.guven) <= 1.0

    # --- S3 -------------------------------------------------------------
    @pytest.mark.parametrize("istek", ISTEKLER, ids=ETIKETLER)
    def test_s3_karar_verememe_hata_degildir(self, siniflandirici, istek):
        sonuc = self._guvenli_cagir(siniflandirici, istek)
        if sonuc is None:
            return
        assert sonuc is not None
        assert isinstance(sonuc, SiniflandirmaSonucu)
        if sonuc.kaynak is SiniflandiriciKaynagi.VARSAYILAN:
            assert sonuc.kategori is KategoriKodu.DIGER
            assert float(sonuc.guven) == 0.0

    # --- S4 -------------------------------------------------------------
    @pytest.mark.parametrize("istek", ISTEKLER, ids=ETIKETLER)
    def test_s4_sorgudur_girdiyi_degistirmez(self, siniflandirici, istek):
        once = dataclasses.asdict(istek)
        self._guvenli_cagir(siniflandirici, istek)
        assert dataclasses.asdict(istek) == once, (
            "Sınıflandırıcı girdiyi değiştirdi — CQS ihlali"
        )

    # --- S5 -------------------------------------------------------------
    @pytest.mark.parametrize("istek", ISTEKLER, ids=ETIKETLER)
    def test_s5_her_hata_siniflandirma_hatasi_soyundandir(
        self, siniflandirici, istek
    ):
        try:
            siniflandirici.siniflandir(istek)
        except SiniflandirmaHatasi:
            pass  # sözleşmeye uygun
        except Exception as hata:  # noqa: BLE001 - kasıtlı geniş yakalama
            pytest.fail(
                f"Sözleşme dışı istisna türü: {type(hata).__name__}: {hata}"
            )

    # --- S6 -------------------------------------------------------------
    @pytest.mark.parametrize("istek", ISTEKLER, ids=ETIKETLER)
    def test_s6_sure_butcesi_asilmaz(self, siniflandirici, istek):
        basla = time.perf_counter()
        self._guvenli_cagir(siniflandirici, istek)
        gecen = time.perf_counter() - basla
        assert gecen <= siniflandirici.sure_butcesi_sn, (
            f"{gecen:.3f}s > bütçe {siniflandirici.sure_butcesi_sn}s"
        )

    # --- S7 -------------------------------------------------------------
    def test_s7_kararlilik(self, siniflandirici):
        """Aynı istek N kez: kategori ne sıklıkla aynı çıkıyor?

        Deterministik gerçeklemede oran 1.0'dır. LLM için ölçülür ve alt
        sınıf eşiği düşürür — sözleşme bunu YASAKLAMAZ, GÖRÜNÜR KILAR.
        """
        n = 10
        kategoriler = []
        for _ in range(n):
            sonuc = self._guvenli_cagir(siniflandirici, KARARLILIK_ISTEGI)
            if sonuc is not None:
                kategoriler.append(sonuc.kategori)
        if not kategoriler:
            pytest.skip("Gerçekleme bu istekte hata fırlatıyor (S5 kapsamı)")
        en_sik = max(set(kategoriler), key=kategoriler.count)
        oran = kategoriler.count(en_sik) / len(kategoriler)
        assert oran >= self.kararlilik_esigi, (
            f"Kararlılık {oran:.2f} < eşik {self.kararlilik_esigi}"
        )

    # --- S9 -------------------------------------------------------------
    def test_s9_sinir_girdileri_coktrmez(self, siniflandirici):
        """S1-S6 zaten her zor istek üzerinde koşuyor; bu madde çökme
        olmadığını TOPLUCA ve açıkça iddia eder."""
        for etiket, istek in ZOR_ISTEKLER:
            try:
                siniflandirici.siniflandir(istek)
            except SiniflandirmaHatasi:
                pass
            except Exception as hata:  # noqa: BLE001
                pytest.fail(f"'{etiket}' çökertti: {type(hata).__name__}: {hata}")

    # --- S10 ------------------------------------------------------------
    def test_s10_yetenek_beyani_dogrudur(self, siniflandirici):
        """Beyan İKİ YÖNLÜ sınanır.

        DAIMA_KARAR_VERIR diyen hiçbir istekte devretmemeli;
        BAZEN_DEVREDER diyen EN AZ BİR istekte devretmelidir. Tek yönlü
        sınasaydık, "bazen devrederim" demek bedava bir beyan olurdu.
        """
        devretmeler = []
        for _etiket, istek in ZOR_ISTEKLER:
            sonuc = self._guvenli_cagir(siniflandirici, istek)
            if sonuc is not None:
                devretmeler.append(
                    sonuc.kaynak is SiniflandiriciKaynagi.VARSAYILAN
                )
        if not devretmeler:
            pytest.skip("Gerçekleme bütün isteklerde hata fırlatıyor")

        if siniflandirici.yetenek is Yetenek.DAIMA_KARAR_VERIR:
            assert not any(devretmeler), (
                "DAIMA_KARAR_VERIR beyanına rağmen devretti"
            )
        else:
            assert any(devretmeler), (
                "BAZEN_DEVREDER beyanına rağmen hiç devretmedi — "
                "beyan yanlış veya fikstürler yeterince zor değil"
            )

    # --- yardımcı -------------------------------------------------------
    @staticmethod
    def _guvenli_cagir(siniflandirici, istek):
        """S8: hata fırlatmak serbesttir, ama YALNIZCA SiniflandirmaHatasi."""
        try:
            return siniflandirici.siniflandir(istek)
        except SiniflandirmaHatasi:
            return None
