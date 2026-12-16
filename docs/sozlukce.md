# Sözlükçe

Kod Türkçe yazıldı. Bu sözlükçe hem alan terimlerini hem de Türkçe
karşılıkların İngilizce asıllarını verir — hocanın literatürdeki terimle
eşleştirebilmesi için.

## Alan terimleri

| Terim | Anlamı |
|---|---|
| **Ekstre** | Bankadan inen dosya; içinde birçok işlem vardır |
| **Dekont** | Tek işlemlik makbuz. Ekstre ile karıştırılmamalı |
| **İşlem** | Tek bir para hareketi; sistemin çekirdek varlığı |
| **Doğal anahtar** | (hesap, tarih, tutar, yön, normalize açıklama) beşlisi |
| **Grup anahtarı** | Doğal anahtarın SHA-256 özeti |
| **Ordinal** | Aynı grup anahtarına sahip satırların dosya içi sırası. İki gerçek kahveyi ayıran şey |
| **Anahtar sürümü** | Normalizasyon kuralı değişince artan sayaç (şu an 2) |
| **Çok kümeli fark** | "Bu gruptan kaç tane var?" sorusu; "var mı?" değil |
| **Dönem mutabakatı** | Dönem toplamının tutup tutmadığı kontrolü |
| **Bayatlık eşiği** | `ISLENIYOR` durumunda takılı kalmış ekstrenin yeniden denenebilir sayıldığı süre (10 dk) |
| **Durulma** | Dosyanın boyutu N saniye değişmezse "hazır" sayılması |
| **Katlama** | Türkçe harfleri ASCII'ye indirgeme (ı→i, ş→s, ğ→g). Kimlik karşılaştırması için |
| **Altın küme** | Elle etiketlenmiş 66 işlem; doğruluk ölçümünün referansı |
| **Bant** | Altın kümenin zorluk dilimi: kolay, kural-kor, ikisi-kor, tuzak, kesik |
| **Tesadüfi isabet** | Devredip `DIGER` döndüren sınıflandırıcının gerçek etiket de `DIGER` olduğu için doğru çıkması |
| **Varsayılan yanlılığı** | Bir alanın, kullanıcılar varsayılanı değiştirmediği için bilgi taşımaması |

## Türkçe ↔ İngilizce

| Türkçe (kodda) | İngilizce (literatürde) |
|---|---|
| `alan/` | domain |
| `uygulama/` | application |
| `altyapi/` | infrastructure |
| `arayuz/` | interface / presentation |
| `kurulum/` | composition root |
| `port` | port |
| `Belirtim` | Specification |
| `Ve` · `Veya` · `Degil` | And · Or · Not |
| `Komut` · `KomutGecmisi` | Command · CommandHistory |
| `EkstreOkuyucu` | StatementReader (Adapter) |
| `IslemDeposu` | TransactionRepository |
| `Siniflandirici` | Classifier |
| `SiniflandiriciZinciri` | Chain of Responsibility |
| `MaskeleyenSiniflandirici` | Masking Decorator |
| `VarsayilanSiniflandirici` | Null Object |
| `KlasorIzleyici` | FolderWatcher (Observer subject) |
| `OlayDinleyicisi` | EventListener (Observer) |
| `FinansAjani` | Facade |
| `Saat` | Clock |
| `SabitSaat` | FixedClock / FakeClock |
| `GuvenSkoru` | ConfidenceScore |
| `KategoriKodu` | CategoryCode |
| `HamSatir` | RawRow (canonical row) |
| `Dizilim` | Arrangement / wiring |
| `Kapsam` · `İsabet` | Coverage · Precision |

## Sınıflandırma sözleşmesi maddeleri

| Madde | Söz |
|---|---|
| S1 | Dönen kategori **daima** kapalı sözlükten |
| S2 | Güven skoru [0.0, 1.0] aralığında |
| S3 | "Karar veremedim" geçerli bir cevaptır |
| S4 | Boş açıklama çökertmez |
| S5 | Yapılandırma hatası `SiniflandiriciYapilandirmaHatasi` |
| S6 | Erişim hatası `SiniflandiriciErisimHatasi` |
| S7 | Kararlılık: aynı girdi, aynı çıktı — **eşik** olarak sorulur |
| S8 | Gerçekleme kendi `yetenek` beyanına uyar |
| S9 | Sonuç `kaynak` ve `gerekce` taşır |
| S10 | Süre bütçesi aşılırsa devredilir, çökülmez |

## Maskeleme sözleşmesi

| Madde | Söz |
|---|---|
| M1 | Rapor **ham değer taşımaz**, yalnızca sayı ve tür |
| M2 | Maskeleme sonrası **denetim** yapılır; kaçan desen varsa hata |
| M3 | Hata hâlinde model **çağrılmaz** (fail-closed) |
