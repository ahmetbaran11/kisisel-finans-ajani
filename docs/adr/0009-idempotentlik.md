# ADR-0009 — Üç seviyeli idempotentlik ve çok kümeli fark

## Durum

**Kabul edildi** · 2026-12-15

## Bağlam

İster 3: *"içe aktarma idempotent olmalı."* Yani aynı ekstre iki kez
işlenirse veritabanında iki kat kayıt olmamalı.

Naif çözüm — "aynı dosyayı bir daha okuma" — üç gerçek durumda yetmiyor:

1. **Aynı içerik, farklı ad.** Tarayıcı `ekstre(1).csv` diye indirir.
2. **Örtüşen dönemler.** Şubat-Mart ekstresi, daha önce alınmış Mart
   ekstresiyle 47 satır örtüşür.
3. **Aynı banka, farklı dosya biçimi.** Aynı işlemler hem CSV hem PDF
   olarak gelir.

Ve bir tuzak: **gerçek mükerrer harcama vardır.** Aynı gün, aynı kafede,
aynı tutarda iki kahve içmek mümkündür. Tekilleştirme bunu silmemelidir.
"Aynı görünen satırları birleştir" yaklaşımı burada veri kaybettirir.

## Değerlendirilen seçenekler

| Seçenek | Değerlendirme |
|---|---|
| Dosya adını kaydet | Ad değişince çöker (durum 1). |
| Dosya özetini (hash) kaydet | 1'i çözer, 2 ve 3'ü çözmez. |
| Satır bazında `DISTINCT` | Gerçek mükerrer harcamayı siler. **Kabul edilemez.** |
| **Üç seviye + çok kümeli fark** | Seçildi. |

## Karar

Üç seviye, sırayla:

| Seviye | Anahtar | Neyi çözer |
|---|---|---|
| 1 | Dosya içeriğinin SHA-256 özeti | Aynı dosya, farklı ad |
| 2 | Banka referans numarası (varsa) | Biçimden bağımsız kimlik |
| 3 | Doğal anahtar + **ordinal** | Referans vermeyen bankalar |

**Doğal anahtar** = normalize edilmiş (hesap, tarih, tutar, yön, açıklama).
**Ordinal**, aynı doğal anahtara sahip satırların dosya içindeki sırasıdır.
İki kahve → aynı grup anahtarı, ordinal 1 ve 2 → **iki ayrı kayıt**.

**Çok kümeli (multiset) fark:** içe aktarmada "bu gruptan kaç tane zaten
var?" sorulur, "var mı?" değil. Dosyada 2, veritabanında 1 varsa 1 tane
eklenir. Bu, mükerrer harcamayı korurken tekrarı engeller.

**Anahtar sürümleme.** Normalizasyon kuralı değişirse eski anahtarlar
geçersizleşir; `ANAHTAR_SURUMU` sabiti bunu görünür kılar. Türkçe
büyük/küçük harf hatası düzeltildiğinde sürüm 1 → 2 oldu.

**Eşzamanlılık kapsam dışı.** Tek kullanıcı, tek süreç varsayılıyor.
İki içe aktarmanın aynı anda koşması desteklenmiyor; `UNIQUE` kısıtı
veritabanı düzeyinde son savunma olarak duruyor.

## Sonuçlar

**İyi.** Beş senaryo da ölçüldü: aynı dosya → ATLANDI; kopya ad → ATLANDI;
örtüşen dönem → 79 okundu, 32 eklendi; farklı banka aynı işlemler →
0 eklendi; iki kahve → ikisi de korundu.

**Kötü (T-3).** **Düzeltilmiş ekstre yakalanmıyor.** Banka bir tutarı
düzeltip aynı dosyayı yeniden yayınlarsa, doğal anahtar değiştiği için
yeni satır *yeni işlem* sayılır. Bu bilinen bir sınırdır ve sessiz
kalmaması için **dönem mutabakatı** eklendi: dönem toplamı tutmuyorsa
içe aktarma `MUTABAKAT_GEREKLI` durumuyla biter, satır silinmez,
kullanıcıya fark bildirilir (ölçülen örnek: −782,13 TL).

**Nötr.** Üç seviye, tek seviyeden daha çok kod demek. Her seviyenin
ayrı testi var.

## Kanıt

- `src/finans_ajani/alan/deger_nesneleri/dogal_anahtar.py`
- `src/finans_ajani/uygulama/kullanim_durumlari/ekstreyi_ice_aktar.py` (`_fark_hesapla`)
- `tests/idempotentlik/test_ice_aktarma_idempotenttir.py`
- Şema kısıtları: `UNIQUE(grup_anahtari, ordinal)` ve banka referansı için
  kısmi `UNIQUE INDEX` — `src/finans_ajani/altyapi/depo/sema.py`
