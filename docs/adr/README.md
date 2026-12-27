# Mimari Karar Kayıtları (ADR)

Hocanın alt sınırı 4 ADR'dir; burada **24** var. Onu tam metin
(bağlam, değerlendirilen seçenekler, karar, sonuçlar, kanıt), gerisi
özettir — hepsinde **bedel** bölümü vardır. "Bedeli yok" yazan bir ADR
eksik yazılmış sayılır.

| No | Konu | Durum | Derinlik |
|---|---|---|---|
| [0001](0001-mimari-stil.md) | Mimari stil: Clean Architecture + modüler monolit | Kabul | **Tam** |
| [0002](0002-dil-ve-bagimlilik-denetimi.md) | Python; bağımlılık yönünün testle zorlanması | Kabul | Özet |
| [0003](0003-siniflandirici-portu.md) | Tek sınıflandırıcı portu ve DIP | Kabul | **Tam** |
| [0004](0004-hibrit-zincir.md) | Kural → LLM → varsayılan zinciri | Kabul | Özet |
| [0005](0005-adapter-ve-okuyucu-secici.md) | Ekstre biçimleri için Adapter + seçici | Kabul | Özet |
| [0006](0006-repository.md) | Kalıcılık için Repository (ORM yok) | Kabul | Özet |
| [0007](0007-specification.md) | Bütçe ve kurallar için Specification + Composite | Kabul | Özet |
| [0008](0008-command.md) | Kategori düzeltme/geri alma için Command | Kabul | Özet |
| [0009](0009-idempotentlik.md) | Üç seviyeli idempotentlik, çok kümeli fark | Kabul | **Tam** |
| [0010](0010-maskeleme.md) | Maskeleme ve süsleyici sarma sırası (fail-closed) | Kabul | **Tam** |
| [0011](0011-hat-ve-observer.md) | İşleme hattı: Observer + Facade | Kabul | Özet |
| [0012](0012-dogruluk-olcumu.md) | Doğruluk ölçüm stratejisi ve altın küme | Kabul | **Tam** |
| [0013](0013-singleton-reddi.md) | Singleton yerine bağımlılık enjeksiyonu | **Red** | Özet |
| [0014](0014-llm-onbellegi-reddi.md) | LLM yanıt önbelleği (v1) | **Red** | Özet |
| [0015](0015-diyagram-araclari.md) | Diyagram araçları: karma yaklaşım | Kabul | Özet |
| [0016](0016-c4-kod-duzeyi.md) | C4 Code düzeyi modellenmiyor | Kabul | Özet |
| [0017](0017-varsayilan-yanliligi.md) | Varsayılan yanlılığı taşıyan alanlar | Kabul | **Tam** |
| [0018](0018-profil-izolasyonu.md) | Kişi profilleri: profil başına ayrı veritabanı | Yerini 0024 aldı | **Tam** |
| [0019](0019-rapor-pdf-ciktisi.md) | Rapor PDF çıktısı: elde yazılan PDF, Courier ve cp1254 | Kabul | **Tam** |
| [0020](0020-web-arayuzu.md) | Web arayüzü: standart kütüphane WSGI, SSE, derlemesiz ön yüz | Kabul | **Tam** |
| [0021](0021-kimlik-ve-kullanici-veritabani.md) | Kimlik: ayrı kullanıcı veritabanı, scrypt, sunucu oturumu | Kabul | **Tam** |
| [0022](0022-kendiliginden-siniflandirma.md) | Web'de kendiliğinden sınıflandırma: ucuzdan pahalıya | Kabul | **Tam** |
| [0023](0023-ekstre-duzeyinde-mukerrer.md) | Başka hesaptaki aynı ekstre: idempotentliğin 4. seviyesi | Kabul | **Tam** |
| [0024](0024-komut-satirinin-kaldirilmasi.md) | Komut satırı kaldırıldı; klasör izleyici web'e bağlandı | Kabul | **Tam** |

## Neden iki "red" kaydı var?

Bir ADR'nin değeri, **reddedilen yolun neden reddedildiğini** saklamasıdır.
0013 ve 0014 hiç yazılmamış olsaydı, altı ay sonra biri "neden Singleton
yok?" ya da "neden önbellek yok?" diye sorup aynı tartışmayı baştan
yapardı.

## ADR-0017 neden sonradan yazıldı?

Plan 16 ADR öngörüyordu. 0017, gerçek banka dekontları incelendikten
sonra eklendi: ölçüm bir varsayımı çürüttü. Tarihinin diğerlerinden
sonra olması kasıtlıdır — ADR'ler kararın **ne zaman ve neden**
alındığını saklar, düzgün bir liste oluşturmaz.
