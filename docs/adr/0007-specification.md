# ADR-0007 — Bütçe kuralları ve sınıflandırma için Specification + Composite

## Durum
**Kabul edildi** · 2026-12-15, genişletildi 2026-12-16

## Bağlam
İster 2: *"bütçe kuralları için Specification."* İki ayrı yerde iş kuralı
var: sınıflandırma kuralları (hangi açıklama hangi kategori) ve bütçe
kapsamları (hangi işlem hangi bütçeye sayılır).

## Karar
Tek `Belirtim` soyutlaması, `&` `|` `~` ile birleşebilen Composite ağacı.
Kurallar **JSON'dan** okunur: yeni işyeri eklemek veya bütçe limiti
değiştirmek kod değişikliği değildir.

Aynı soyutlamanın iki yaşam evresi:
- **Sınıflandırma anında** işlemin kategorisi *yoktur*; atanacak olan odur.
- **Bütçe anında** kategori *vardır* ve kapsam ona bakar.

Bu yüzden kategori yaprakları (`kategori_esittir`, `kategori_icinde`)
kural dosyasına değil bütçe okuyucusuna eklendi; kural okuyucusuna bir
uzantı noktası (`ek_yaprak`) açıldı ki Composite özyinelemesi
kopyalanmasın.

**`AciklamaKesikIcerir`** (2026-12-16): gerçek dekontlarda banka
açıklamayı 36 karaktere kırpıp işyeri adını sözcük ortasından kesiyor
(`TEKSTIL KONFE`, `GIDA PAZA`). Yaprak, terimin bir **önekinin** metinde
**sözcük sınırında** bitmesini arar: `konfe` eşleşir, ama `market`
terimi `MARKA DEGISIKLIGI` metnine yapışmaz.

## Sonuçlar
**İyi.** "EGLENCE ama abonelikler hariç" isteği bütçe motorunu
değiştirmeden, yalnızca JSON ile karşılandı.
**Kötü.** Yapraklar **ördek tiplidir** (`getattr`): aynı yaprak hem
`SiniflandirmaIstegi` hem `Islem` üzerinde çalışır. Bedeli gerçek bir
hata oldu — `TutarAraliginda` `tutar_kurus` okuyor, `Islem`'de o ad
yoktu, yaprak **sessizce** `False` dönüyordu ve "Büyük harcamalar"
bütçesi 0,00 TL gösteriyordu. Düzeltme: `Islem`'e `tutar_kurus` eklendi
ve **zorunlu** alan eksikse yaprak artık `BelirtimUygulanamaz` atıyor.
İsteğe bağlı alanlarda (açıklama, kanal) `False` dönmek doğru kalıyor.

## Kanıt
`src/finans_ajani/alan/kurallar/belirtim.py` ·
`src/finans_ajani/alan/butce/butce_kalemi.py` · `veri/butce.json` ·
`tests/butce/test_butce_ve_rapor.py`
