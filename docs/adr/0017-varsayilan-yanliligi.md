# ADR-0017 — Varsayılan yanlılığı taşıyan alanlar tek başına sinyal değildir

## Durum

**Kabul edildi** · 2026-12-16

> Bu ADR plandaki 16 maddenin parçası değildi. Gerçek banka dekontları
> incelendikten sonra yazıldı: ölçüm bir varsayımı çürüttüğü için karar
> güncellendi. Tarihi diğerlerinden sonradır ve bu kasıtlıdır.

## Bağlam

Projede iki kez, aynı türden bir hata yapıldı.

**Birinci kez.** Kural dosyası sürüm 1'de `kanal = EFT` tek başına
`TRANSFER` kategorisine işaret ediyordu ve **öncelik 80** ile bütün
kategori kurallarını eziyordu. Sonuç:

```
IGDAS DOGALGAZ ODEME   -> TRANSFER   (olması gereken: FATURA)
BEDAS ELEKTRIK FATURASI -> TRANSFER  (olması gereken: FATURA)
```

Kanal alanı "bu bir EFT'dir" diyordu, bu doğruydu; ama *parayı nasıl
gönderdiğiniz*, *neye harcadığınızı* söylemez.

**İkinci kez — ve asıl kanıt.** 10 gerçek banka dekontu incelendi
(4 Yapı Kredi, 6 Garanti BBVA). Yapı Kredi dekontlarında bir
`ÖDEME TÜRÜ` alanı var:

| Alan | Kaç dekontta var | Kaç farklı değer |
|---|---|---|
| `ÖDEME TÜRÜ` | 2 / 10 | **1** — hepsi "Bireysel Ödeme" |

Çeşitliliği **sıfır** olan bir alan, hiçbir ayrım üretemez. Sebebi
teknik değil, insani: banka uygulaması bu seçeneği varsayılan işaretli
getiriyor ve kullanıcı değiştirmekle uğraşmıyor. Alan dolu görünür,
otoriter görünür, bilgi taşımaz.

Aynı tuzak ödeme yolu öneklerinde de var: gerçek dekontlarda açıklamalar
`EPOS ...`, `QR ...`, `FAST ...` ile başlıyor. Bunlar **ödeme yoludur**,
kategori değil.

## Değerlendirilen seçenekler

| Seçenek | Değerlendirme |
|---|---|
| Alanı tamamen yok saymak | Kanal bazen gerçekten yararlı (`FAST` + boş açıklama → TRANSFER doğru). Bilgiyi tümden atmak gereksiz. |
| Önceliği düşürmek | İlk düzeltme buydu (80 → 45). Yetmez: öncelik yarışını kaybetse de tek başına karar verebiliyor. |
| **Açıklamadan gelen kanıtla birlikte zorunlu kılmak** | Seçildi. |
| Yalnızca yorum satırıyla uyarmak | İki kez aynı hatayı yapan bir ekip için yetersiz. Üçüncüsü de gelir. |

## Karar

**İlke:** Ödeme yolunu/türünü bildiren alanlar (kanal, "ödeme türü",
`EPOS`/`QR`/`FAST` önekleri) **tek başına** kategori sinyali olamaz;
açıklamadan gelen bir kanıtla birlikte kullanılır.

İlke **yoruma değil teste** bağlandı. `test_kanal_yaprigi_tek_basina_kural_kurmaz`
kural dosyasının Belirtim ağacını gezer; kanal yaprağı içeren her kuralda
yanında bir açıklama yaprağı arar. Yoksa test kırılır.

Yorum satırı olarak bırakılsaydı, bir sonraki kural eklemede yine
unutulurdu — nitekim iki kez unutuldu.

## Sonuçlar

**İyi.** Üçüncü tekrar yapısal olarak engellendi. Yeni kural ekleyen kişi
ilkeyi okumak zorunda değil; test ona söylüyor.

**İyi.** Aynı inceleme ikinci bir olgu ortaya çıkardı: banka açıklamayı
**36 karaktere kırpıyor** ve işyeri adını sözcük ortasından kesiyor
(`EPOS ADDAX TEKSTIL KONFE 6819 1112`). Bu, `AciklamaKesikIcerir`
yaprağını doğurdu — ayrıntısı ADR-0007'de.

**Kötü.** Test, kural dosyasının *yapısına* bağlı. Belirtim ağacının
düğüm sınıfları değişirse testin gezgini de güncellenmeli.

**Nötr.** İlke yalnızca kural tabanlı sınıflandırıcıyı bağlar. LLM
tabanlı gerçekleme istemde kanal bilgisini görür ve ona ne kadar
ağırlık vereceğine kendi karar verir; bu da ölçülebilen bir fark.

## Kanıt

- Bulgu notu: `docs/calisma-notlari/07-gercek-dekont-bulgulari.md`
- İlkeyi zorlayan test: `tests/birim/test_kural_dosyasi.py`,
  `TestVarsayilanYanliligi`
- Kural dosyası sürüm 3: `veri/kurallar.json`
- Dekontların kendisi `dekont_ornekleri/` altındadır ve **kişisel veri
  içerdiği için** `.gitignore` ile sürüm kontrolü dışındadır. Bulgulara
  yalnızca biçim bilgisi girmiştir; kişi adı, IBAN, TCKN alınmamıştır.
