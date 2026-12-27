# ADR-0019 — Rapor PDF çıktısı: elde yazılan PDF, Courier ve cp1254

## Durum
**Kabul edildi** · 2026-12-19

## Bağlam
`rapor` komutu yalnızca ekrana yazıyordu. Raporun teslim edilebilir,
saklanabilir, yazdırılabilir bir dosya olarak da istenmesi üzerine
`rapor --pdf DOSYA` eklendi.

Üç ayrı karar gerekti ve üçü de ölçülerek verildi.

## Değerlendirilen seçenekler

### 1. PDF nasıl üretilecek?

| Seçenek | Artı | Eksi |
|---|---|---|
| **reportlab / fpdf2** | Hazır, zengin | Çalışma zamanı bağımlılığı; ADR-0002'yi bozar |
| **Chrome `--print-to-pdf`** | Mükemmel Türkçe, gömülü yazı tipi | Chrome'un kurulu ve bulunabilir olmasını şart koşar |
| **Elde yazma (seçilen)** | Sıfır bağımlılık, 2,7 KB çıktı | PDF'in alt kümesi elle kurulur; glif riski (aşağıda) |

Projenin tamamı stdlib ile çalışır (ADR-0002). Tek bir çıktı biçimi için
bu ilkeyi bozmak orantısızdı. Kullanılan PDF alt kümesi (düz metin, tek
yazı tipi, sayfalama) yaklaşık 150 satır.

Not: teslim belgeleri (`docs/teslim/*.pdf`) Chrome ile üretilir. Orası
**geliştirme aracıdır**, çalışma zamanı değil; ayrım bilinçlidir.

### 2. Hangi yazı tipi?
Rapor sütunlarını **boşlukla** hizalar ve bütçe doluluğunu `[####....]`
diye çizer. Orantılı bir yazı tipinde (Helvetica) `i` ile `W` aynı
genişlikte olmadığından tablo PDF'te eğrilir. **Courier** (eşaralıklı)
seçildi; ekrandaki görünüm birebir korunuyor.

### 3. Türkçe harfler
Standart yazı tiplerinin WinAnsi kodlamasında `ğ ı ş İ Ğ Ş` **yoktur**.
Metin cp1254 (Türkçe) ile kodlanıp, WinAnsi'den ayrıldığı **altı**
konum için `/Differences` dizisi yazılıyor.

## Karar
Rapor PDF'i **elde yazılır** (stdlib, sıfır bağımlılık), **Courier**
eşaralıklı yazı tipiyle dizilir ve metin **cp1254** ile kodlanıp altı
Türkçe glif için `/Differences` yazılır.

**İyi yanı:** çalışma zamanı bağımlılığı eklenmedi; çıktı 2,7 KB;
ekrandaki tablo hizası birebir korunuyor; üretim belirlenimci.

**Kötü yanı:** yazı tipi gömülmediği için `ğ` ve `Ğ` gliflerinin
çizilmesi görüntüleyiciye kalıyor — bazı çiziciler bu iki harfi boş
bırakıyor (ölçüm aşağıda). Ayrıca PDF'in alt kümesi elle kurulduğu için
bakım yükü bizdedir: bozuk bir çapraz başvuru tablosu dosyayı sessizce
açılamaz yapar, bu yüzden ayrı bir test o konumları doğrular.

## Ölçülen sonuç ve BİLİNEN SINIR

Aynı dosya iki çizici ile denendi:

| Çizici | `ı İ ş Ş ü Ü ö Ö ç Ç` | `ğ Ğ` |
|---|---|---|
| Chromium (Edge/Chrome PDF görüntüleyici) | çiziliyor | **çiziliyor** |
| Bu oturumda kullanılan ikinci çizici | çiziliyor | **boş** |

Yani bazı çiziciler `Eğlence` yerine `E lence` gösterebilir. Sebep PDF
değil, çizicinin yedek yazı tipinde `gbreve` glifinin bulunmaması.
**Metin katmanı her iki çizicide de doğrudur**: kopyalama, arama ve
metin çıkarma `Eğlence` verir.

Bu sınır kabul edildi, çünkü kaldırmanın tek yolu yazı tipi gömmekti:
her rapora ~400 KB ekler, yazı tipi lisansı sorusu doğurur ve çıktıyı
belirli bir sistem yazı tipinin varlığına bağlardı. 2,7 KB'lik bir rapor
için orantısız.

**Yeniden değerlendirme koşulu:** teslim edilecek bir PDF'te `ğ` boş
çıkarsa, karar yazı tipi gömme lehine değişmelidir.

## Mimari sonuç
İlk gerçeklemede (sonradan kaldırılan) CLI, PDF yazıcıyı **doğrudan** import etti.
`tests/mimari` bunu yakaladı: `arayuz -> altyapi` yasaktır. Bunun
üzerine `RaporYazari` portu (Y1-Y3 sözleşmesi) eklendi, gerçeklemeyi
bileşim kökü takıyor. Arayüz somut PDF kodunu tanımıyor.

Bu, mimari testinin kâğıt üzerinde kalmadığının kanıtıdır: kuralı
çiğneyen kod yazıldı ve test onu geçirmedi.

## Sonuçlar
- `rapor --pdf DOSYA` ekrana basar **ve** dosyaya yazar; satırlar tek
  kaynaktan üretilir (`_rapor_satirlari`), iki biçimleme yoktur.
- Yeni bir çıktı biçimi (HTML, CSV) aynı porta takılır ve aynı sözleşme
  testinden geçmek zorundadır.
- Çıktı belirlenimcidir: zaman damgası yoktur, aynı rapor aynı baytları
  verir.
