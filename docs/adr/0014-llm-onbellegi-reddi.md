# ADR-0014 — LLM yanıt önbelleği (v1 için RED kaydı)

## Durum
**Reddedildi (v1)** · 2026-12-15 · Yeniden değerlendirilecek: v2

## Bağlam
Aynı açıklama (`MIGROS MMM ALISVERIS`) defalarca geçiyor. Yanıtı
önbelleğe alıp modele tekrar sormamak cazip: hız ve maliyet kazancı.

## Neden reddedildi
1. **Ölçüm kirlenir.** Önbellekli bir koşuda modelin kaç kez çağrıldığı
   ve ne kadar sürdüğü ölçülemez; ADR-0012'nin sayıları anlamını yitirir.
2. **Kararlılık yanılsaması.** Önbellek, sözleşmenin S7 (kararlılık)
   maddesini sahte biçimde 1.0'a çıkarır; oysa ölçülmek istenen tam da
   modelin kendi kararlılığı.
3. **Geçersizleştirme sorunu.** Model veya istem değişince önbellek
   bayatlar; sürümleme gerekir, bu da kod demek.
4. **Kural tabanlı halka zaten önbellek görevi görüyor:** sık geçen
   işyerleri modele hiç gitmiyor (ADR-0004).

## Karar
v1'de önbellek **yok**.

## Sonuçlar
**İyi (T-6).** Güncellik garantisi, sade kod, dürüst ölçüm.
**Kötü.** Aynı işlem yeniden sınıflandırılırsa model yeniden çağrılır.
**Koşul:** v2'de, ölçüm koşuları için kapatılabilir bir bayrakla
eklenebilir.

## Kanıt
`src/finans_ajani/altyapi/llm/ollama_istemcisi.py` (önbellek yok,
`temperature=0` ve sabit `seed` var)
