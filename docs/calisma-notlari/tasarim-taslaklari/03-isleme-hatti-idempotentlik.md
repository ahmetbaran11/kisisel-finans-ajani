# İşleme Hattı, İdempotentlik, Dosya İzleme ve Bütçe Tetikleme

> Bu bölüm, Müfredat İsteri 3'ün (*"dosya izleme, içe aktarma, sınıflandırma ve rapor adımları ayrıdır; içe aktarma idempotenttir"*) mimari karşılığıdır. Kararlar hocanın h1–h12 sunumlarındaki kavramlara dayandırılmış, her dayanak parantez içinde belirtilmiştir.

---

## 1. İşleme Hattının Beş Adımı

### 1.1 Adımların ayrılma gerekçesi

Hat beş ayrı adımdan oluşur ve bu ayrım keyfi değil, **Tek Sorumluluk İlkesi'nin** (h2/h3, SRP) doğrudan uygulanmasıdır. Hocanın SRP ihlal belirtisi testi birebir uygulandı: *"Sınıfı tek cümleyle anlatırken 've' diyorsan, birden fazla sorumluluğu var."*

| Adım | Tek cümlelik sorumluluk ("ve" içermez) | Değişmek için tek nedeni |
|---|---|---|
| 1. Dosya İzleme | İzlenen klasörde işlenmeye hazır yeni dosyaları bildirir. | İzleme mekanizması (polling ↔ OS olayı) değişirse |
| 2. İçe Aktarma | Ekstre dosyasını işlem kayıtlarına çevirip kalıcılaştırır. | Ekstre biçimi veya yinelenen tespiti kuralı değişirse |
| 3. Sınıflandırma | Kategorisi olmayan işlemlere kategori atar. | Sınıflandırma stratejisi veya kategori şeması değişirse |
| 4. Bütçe Kontrolü | Dönem harcamalarını bütçe kurallarıyla karşılaştırıp durum değişikliği üretir. | Bütçe kuralı semantiği değişirse |
| 5. Raporlama | Bütçe durum değişikliğini okunabilir bir rapora dönüştürür. | Rapor biçimi veya çıktı kanalı değişirse |

Hocanın `parseDocumentAndCalculatePriceAndStoreInDB` karşı-örneği (h2/h3, Listing 2.36) ve h11'deki `NotEkrani.kaydetTiklandi()` karşı-örneği, bu beş adımı tek bir `EkstreIsleyici` sınıfına toplamamanın gerekçesi olarak ADR'ye yazılmıştır.

### 1.2 Hat akışı

```mermaid
flowchart LR
    subgraph GIRIS["Giris Adaptorleri"]
        W["1. Dosya Izleyici"]
    end

    subgraph CEKIRDEK["Cekirdek - Use-Case Katmani"]
        G["2.0 Kabul Kapisi<br/>(hash kisa devresi)"]
        I["2. Ice Aktarma<br/>(idempotent)"]
        S["3. Siniflandirma"]
        B["4. Butce Kontrolu<br/>(kenar tetikli)"]
        R["5. Raporlama"]
    end

    subgraph CIKIS["Cikis Adaptorleri"]
        D[("Islem Deposu")]
        K["Karantina"]
        O["Rapor Cikti"]
    end

    W -->|"EkstreAdayi"| G
    G -->|"YENI"| I
    G -.->|"ZATEN_ISLENDI"| X["Atla"]
    G -.->|"HATALI"| K
    I -->|"IceAktarmaRaporu"| S
    S -->|"Siniflandirilmis islemler"| B
    B -->|"ButceAsildi olayi"| R
    I <--> D
    S <--> D
    B <--> D
    R --> O
    I -.->|"ayristirma hatasi"| K
```

### 1.3 Adımların girdi/çıktı sözleşmeleri

Her adım bir **use-case sınıfıdır** ve sözleşmesi tip düzeyinde sabittir. Hocanın "açık arayüzler her zaman belgelenmelidir" kuralı (h4/h5, 3.1.1) gereği bu tablo dokümantasyonun zorunlu parçasıdır.

| # | Adım / Sınıf | Girdi (tip) | Çıktı (tip) | Yan etki | Portlar (DIP) | İdempotent? |
|---|---|---|---|---|---|---|
| 1 | `EkstreIzleyiciPort` (giriş adaptörü) | klasör yolu + izleme durumu | `EkstreAdayi{yol, boyut, mtime, icerikOzeti}` | yok — saf gözlem | — | **Evet**: aynı dosyayı iki kez bildirmek zararsızdır |
| 2.0 | `EkstreKabulUseCase` | `EkstreAdayi` | `KabulSonucu{YENI \| ZATEN_ISLENDI \| BICIM_HATASI}` | `IslenenEkstre` kaydı (durum=BEKLEMEDE) | `IslenenEkstreDeposu` | **Evet**: içerik özeti kısa devresi |
| 2 | `EkstreIceAktarUseCase` | `EkstreAdayi` (YENI) | `IceAktarmaRaporu{eklenen, atlanan, hatali, sure}` | `IslemDeposu`'na yazma (tek transaction) | `EkstreOkuyucuPort`, `IslemDeposu` | **Evet**: doğal anahtar + çok kümeli (multiset) fark |
| 3 | `SiniflandirmaUseCase` | `List<Islem>` (kategorisi boş olanlar) | `List<KategoriOnerisi{islemId, kategori, guven, kaynak}>` | `Islem.kategori` güncelleme | `SiniflandiriciPort`, `MaskelemePort` | **Evet**: yalnızca `kategori == null \| OTOMATIK` olanlara dokunur; kullanıcı düzeltmesini ezmez |
| 4 | `ButceDegerlendirUseCase` | `Donem`, `List<Islem>`, `List<ButceKurali>` | `List<ButceDurumDegisikligi{kategori, eski, yeni, oran}>` | `ButceDurumu` güncelleme | `ButceKuraliDeposu` | **Evet**: saf fonksiyon + kenar tetikleme |
| 5 | `RaporUretUseCase` | `ButceAsildi` olayı | `Rapor{donem, kategori, kalemler, uretimZamani}` | dosya/konsol çıktısı | `RaporCiktiPort` | **Evet**: `(donem, kategori, esikTipi)` üzerinde UNIQUE |

**Sözleşmenin sert kuralları (RFC 2119 dili, h4/h5):**

- Her adım, bir **önceki adımın çıktı tipinden başka hiçbir şeyi girdi olarak almamalıdır (MUST NOT)**. Adım 4, dosya yolunu veya ham CSV satırını görmez.
- Hiçbir adım bir sonraki adımı **doğrudan çağırmamalıdır (MUST NOT)**; adımlar arası geçiş olay kanalı veya hat orkestratörü (Facade) üzerinden olur.
- Her adım, girdisi değişmediğinde **aynı çıktıyı üretmelidir (MUST)**; LLM sınıflandırıcı bu kuralın bilinçli istisnasıdır ve bu yüzden önbellek + güven eşiği ile sarmalanır.

### 1.4 Adımların gerçekten ayrı olduğunun kanıtı: testler

Hocanın *"Testle kanıtla, tahmine bırakma"* ilkesi (h1) gereği ayrım sözle değil testle gösterilir:

| Test | Ne kanıtlar |
|---|---|
| `SiniflandirmaUseCaseTest` — veritabanı, dosya sistemi ve ağ olmadan çalışır | Sınıflandırma adımı diğer adımlara bağlı değil (h12, test edilebilirlik) |
| `ButceDegerlendirTest` — elle kurulmuş `List<Islem>` ile çalışır, hiç ekstre dosyası okumaz | Bütçe adımı içe aktarmadan bağımsız |
| `KatmanBagimliligiTesti` — `domain` ve `usecase` paketlerinin `infrastructure` paketini import etmediğini doğrular | Mimari erozyonun (h1, Erosion) önlenmesi |
| `IceAktarmaUseCaseTest` — `BellekIslemDeposu` + sahte okuyucu ile saniyeler içinde koşar | Hexagonal'ın "çekirdek, bellek deposuyla veritabanı olmadan test edilir" kazancı (h11) |

---

## 2. Mimari Stil Seçimi

### 2.1 Hocanın beş stiliyle karşılaştırma (h11 tablo formatı)

| Stil | Neye göre böler? | Neyi bir arada tutar? (Cohesion) | Bağımlılığı nasıl azaltır? (Coupling) | Bedeli | Bu proje için karar |
|---|---|---|---|---|---|
| **Layered** | Teknik göreve | Aynı teknik işi: arayüz, kural, veri | Her katman yalnızca bir altındakini tanır | Bir özellik bütün katmanlara dağılır; iş katmanı veri katmanına sıkı bağlı | **Reddedildi** (gerekçe §2.2) |
| **Modular Monolith** | İş alanına | Aynı iş alanını: ekstre, sınıflandırma, bütçe, rapor | Modüller yalnızca açık kapıdan (API) konuşur | Sınırı disiplin korur; ayrı ölçeklenemez | **Seçildi** (sınır ve dağıtım katmanı) |
| **Hexagonal (Ports & Adapters)** | Kural / teknoloji | İş kurallarını çekirdekte | Çekirdek yalnızca arayüzleri tanır; teknoloji dışarıda | Daha çok arayüz ve sınıf | **Seçildi** (iç yapı katmanı) |
| **Event-Driven** | Yayınlayan / dinleyen | Her dinleyici kendi işini | Yayınlayan, dinleyeni tanımaz | Akışı izlemek zorlaşır; veri bir süre eski kalır | **Kısmen seçildi** (yalnızca hat adımları ve bütçe bildirimi) |
| **Mikroservis** | İş alanına, ayrı dağıtımla | Bir iş alanını kendi verisiyle | Servisler yalnızca ağ üzerinden konuşur | Ağ hataları, işletme yükü, dağıtık veri | **Reddedildi** (gerekçe §2.2) |

**Karar:** Hocanın *"beş stil üç ayrı soruya cevap verir, bu yüzden birbirini dışlamaz"* ayrımı (h11) birebir uygulanır:

- **İç yapı:** Hexagonal / Clean Architecture
- **Sınır ve dağıtım:** Modular Monolith (tek uygulama, tek dağıtım)
- **İletişim:** Event-Driven (program içi `OlayKanali`, ayrı mesaj kuyruğu değil)

### 2.2 Seçilmeyen stiller ve reddetme gerekçeleri

**Layered — neden reddedildi**

Hocanın kendi "DİKKAT ET" maddeleri doğrudan projenin isterleriyle çelişiyor:

1. *"Bir iş alanının kodu üç katmana dağılır: yeni özellik çoğu zaman üçünü de değiştirir."* — Yeni banka ekstre biçimi eklemek, sunum/iş/veri katmanlarının üçüne de dokunmayı gerektirirdi. İsterimiz ise "yeni banka = yeni adaptör sınıfı, çekirdekte sıfır satır değişiklik".
2. *"İş katmanı veri katmanına sıkı bağlıdır: kuralı veritabanı olmadan denemek zordur."* — İster 4 (*iki sınıflandırıcının doğruluğu etiketli veriyle karşılaştırılır*) tam olarak bunu gerektiriyor: sınıflandırma kuralını veritabanı **ve** LLM olmadan ölçebilmeliyiz. Layered bunu engeller.

> Not: Layered tamamen atılmadı. Hexagonal'ın kendisi katmanlı bir düşüncedir; reddedilen, **bağımlılığın yalnızca aşağı aktığı klasik üç katmanlı yapıdır**. Hexagonal'da ok yönü tersine çevrilir (h11, "bağımlılığın yönünü çevirmek").

**Mikroservis — neden reddedildi**

Hocanın iki "DİKKAT ET" maddesi tek başına yeterli:

1. *"Ağ güvenilmezdir: her çağrı gecikebilir ya da başarısız olabilir; bunun kodu yazılmalıdır."* — h11'deki `MikroservisDemo` çıktısının `[3]` satırı bu projede aynen yaşanırdı: muhasebe/bütçe servisi kapalıyken ekstre içe aktarılamaz. Monolitte bu durum hiç yaşanmaz.
2. *"İşletme yükü büyüktür: küçük ekip için fazla gelir."* — Tek kişilik, tek kullanıcılı, yerel çalışan bir masaüstü ajanı için beş ayrı dağıtım, beş veritabanı ve servisler arası sözleşme yönetimi net bir kayıptır.
3. Bağımsız ölçekleme ihtiyacı **yok**: tek kullanıcının ekstreleri ayda birkaç dosyadır.

**Saf Event-Driven (her şeyin olayla yürüdüğü mimari) — neden kısmen alındı**

Hocanın bedeli: *"Akış tek yerde görünmez: 'not girilince ne olur?' sorusunun cevabı dinleyenlere dağılmıştır."* Bir final projesinde **hattın okunabilir olması** değerlendirme kriteridir. Bu yüzden:

- Hattın **ana ekseni** (adım 1→2→3→4) bir orkestratör Facade tarafından açıkça sıralanır — akış tek dosyada okunur.
- **Yan dallar** (bildirim, loglama, rapor tetikleme, ileride e-posta) olay tabanlıdır — yayınlayan dinleyeni tanımaz.

Bu melez karar ADR-0008'de "akış okunabilirliği ↔ genişletilebilirlik" trade-off'u olarak kayda geçer.

### 2.3 Pipes-and-Filters değerlendirmesi

**Stil neyi önerir:** Her adım bir *filtre*, adımlar arası veri aktarımı bir *boru*. Filtreler birbirini tanımaz; yalnızca ortak veri sözleşmesini tanır. Klasik örnek: Unix `cat dosya | grep | sort | uniq`.

| Ölçüt | Pipes-and-Filters'ın bu projeye katkısı | Bedeli / sınırı |
|---|---|---|
| Cohesion | Mükemmel uyum: her adım tek dönüşüm yapar, hocanın SRP testini geçer | — |
| Coupling | Filtreler yalnızca veri tipi üzerinden bağlı; adım 3 adım 2'nin sınıfını tanımaz | Veri sözleşmesi (`HamIslem`, `Islem`) tüm hat için ortak bir bağımlılık olur |
| Yeniden kullanılabilirlik | Filtre sırası değiştirilebilir; "sınıflandırmadan içe aktar" modu tek satırla kurulur | — |
| Test edilebilirlik | Her filtre izole test edilir — hocanın Hexagonal kazancıyla aynı | — |
| Yeniden çalıştırılabilirlik | **En büyük kazanç:** filtreler durumsuz olduğu için hat herhangi bir adımdan yeniden başlatılabilir (§3.6) | — |
| Hata yönetimi | — | **Zayıf nokta:** saf P&F'te hata yönetimi her filtreye dağılır; "bu dosya nerede takıldı?" sorusu zorlaşır (h11'in Event-Driven bedeline benzer) |
| Durum | — | **Saf değiliz:** klasik P&F filtreleri durumsuzdur ve veriyi akışta taşır. Bizim adım 2 ve 4 veritabanına yazar/okur |

**Dürüst karar:**

> Projede kullanılan şey **saf Pipes-and-Filters değil, "veri deposu aracılı hat" (pipeline with shared repository)** yapısıdır. Adımlar arasında ham veri akışı yerine, her adım kendi çıktısını `IslemDeposu`'na kalıcılaştırır ve bir sonraki adıma yalnızca bir **özet/komut nesnesi** (`IceAktarmaRaporu`, `ButceDurumDegisikligi`) geçer.
>
> Bunun gerekçesi: idempotentlik ve yeniden çalıştırılabilirlik, ancak her adımın sonucu kalıcı olduğunda mümkündür. Saf P&F'te hat ortasında çöken bir işlemin yarım çıktısı kaybolur.

**Müfredat uyarısı (dürüstlük notu):** Pipes-and-Filters hocanın saydığı dört stilde (h1, 1.3.2: Layered, Client-server, Microservices, Event-driven) ve beş stilde (h11) **yer almıyor**. Bu yüzden proje raporunda Pipes-and-Filters bir *mimari stil kararı* olarak değil, **hattın adlandırılmasında kullanılan bir metafor ve tasarım ilkesi** olarak sunulur; asıl stil kararı §2.1'deki üçlüdür. Hocanın h7'deki uyarısı burada geçerlidir: *"Gereksiz katmanı fark edip kaldırmak, katman eklemekten daha değerli bir karardır."*

---

## 3. İdempotentlik — Hattın Kalbi

> **Tanım (sözlükçeye girecek):** Bir işlemin bir kez mi yoksa n kez mi çalıştırıldığına bakılmaksızın sistemin son durumunun aynı olması. Projede: *aynı ekstre iki kez işlenirse işlem sayısı değişmez.*

İdempotentlik yalnızca bir "özellik" değil, **hattın güvenilirlik modelinin temelidir**. Çünkü idempotentlik sağlandığı an, yukarıdaki her adım korkusuzca yeniden çalıştırılabilir hale gelir ve bu, dosya izleyicinin, LLM çağrısının ve rapor üretiminin güvenilirlik gereksinimini **düşürür** (bkz. §4.1'deki hibrit izleme kararı). Bu tek cümle, bütün bölümün özüdür.

### 3.1 Üç seviyeli savunma

```mermaid
flowchart TD
    A["Dosya algilandi"] --> B{"Seviye 1:<br/>icerik ozeti (hash)<br/>daha once TAMAMLANDI mi?"}
    B -->|Evet| C["Atla - hic ayristirma yapma"]
    B -->|Hayir| D["Dosyayi ayristir"]
    D --> E{"Seviye 2:<br/>Her satir icin<br/>banka referans no var mi?"}
    E -->|Evet| F["Dogal anahtar = hash(hesapId + bankaRef)"]
    E -->|Hayir| G["Seviye 3:<br/>Dogal anahtar = hash(hesapId + tarih +<br/>tutarKurus + normAciklama + ordinal)"]
    F --> H["Cok kumeli (multiset) fark hesapla"]
    G --> H
    H --> I{"Gelen adet ><br/>DB'deki adet?"}
    I -->|Evet| J["Farki ekle - tek transaction"]
    I -->|Hayir| K["Hicbir sey ekleme"]
    J --> L["IslenenEkstre.durum = TAMAMLANDI<br/>AYNI transaction icinde"]
    K --> L
```

### 3.2 Seviye 1 — Dosya seviyesi: içerik özeti (hash)

**Kural:** Dosyanın **adı veya yolu asla kimlik olarak kullanılmaz**; yalnızca içeriği kullanılır.

```
icerikOzeti = SHA-256(dosyanin ham baytlari)
```

**Neden ham bayt, normalize edilmiş içerik değil?** Seviye 1'in tek amacı "tamamen aynı dosya" durumunu **ucuza** yakalamaktır (ayrıştırma bile yapılmaz). Normalize içerik hash'i hesaplamak dosyayı ayrıştırmayı gerektirir ki bu kısa devrenin faydasını yok eder. Normalize karşılaştırma zaten Seviye 3'te yapılır.

**`IslenenEkstre` tablosu:**

| Alan | Tip | Açıklama |
|---|---|---|
| `icerikOzeti` | TEXT, **PRIMARY KEY** | SHA-256 |
| `ilkGorulenAd` | TEXT | Tanı için; kimlik değil |
| `boyut` | INTEGER | Hızlı ön eleme |
| `kaynakBanka` | TEXT | Hangi adaptör ayrıştırdı |
| `durum` | TEXT | `BEKLEMEDE` \| `ISLENIYOR` \| `TAMAMLANDI` \| `KARANTINA` |
| `denemeSayisi` | INTEGER | Yeniden deneme politikası için |
| `sonIslenenSatir` | INTEGER | Parçalı commit için kontrol noktası (checkpoint) |
| `ilkIslemeZamani`, `sonIslemeZamani` | TIMESTAMP | — |

**Kritik kural:** Kısa devre **yalnızca `durum = TAMAMLANDI`** için yapılır. `KARANTINA` veya `ISLENIYOR` durumundaki bir hash tekrar görülürse dosya yeniden denenir. Aksi halde yarım kalmış bir içe aktarma sonsuza kadar engellenirdi — bu, sessiz veri kaybıdır ve hocanın "kırık camlar" uyarısına (h2/h3) tam uyan bir kusurdur.

**Seviye 1'in çözemedikleri (ve Seviye 2–3'ün var oluş nedeni):**

| Durum | Seviye 1 yeterli mi? |
|---|---|
| Kullanıcı aynı dosyayı tekrar klasöre atar | ✔ Evet |
| Kullanıcı dosyayı `ekstre.csv` → `ekstre_kopya.csv` olarak kopyalar | ✔ Evet (içerik aynı) |
| Banka aynı dönemi yeniden indirtir, dosyada "indirme zamanı" başlığı değişir | ✘ **Hayır** — hash değişir, içerik aynı |
| Kullanıcı Ocak ayını, sonra Ocak+Şubat'ı indirir (kısmi örtüşme) | ✘ **Hayır** |
| Kullanıcı CSV'yi Excel'de açıp kaydeder (satır sonu/kodlama değişir) | ✘ **Hayır** |

### 3.3 Seviye 2 — Banka referans numarası (altın anahtar)

Bazı bankalar/biçimler her işlem satırına benzersiz bir kimlik verir: OFX/QFX'te `<FITID>`, bazı CSV'lerde "İşlem Referans No", "Dekont No", "Fiş No".

```
EGER satirda bankaReferansNo VARSA VE boş değilse:
    dogalAnahtar = SHA-256(hesapId + "|" + bankaReferansNo)
    kimlikGuveni  = KESIN
```

**Neden mutlak öncelikli?** Çünkü bu, §3.5'teki sahte pozitif probleminin **tamamını** ortadan kaldırır: aynı gün aynı tutardaki iki kahvenin iki farklı referans numarası vardır. Tahmin yerine kanıt kullanılır.

**Uyarı (kalıp fişinin *Consequences* alanına yazılır):** Bazı bankalar referans numarasını **dönem içinde** benzersiz yapar, küresel değil. Bu yüzden anahtara `hesapId` mutlaka dahil edilir ve ilk içe aktarma sonrası bir doğrulama kontrolü çalışır: *"Aynı hesapta aynı referans numarasının farklı tarih veya tutarla tekrar etmesi"* → bu durumda ilgili banka adaptörü için Seviye 2 kapatılır ve Seviye 3'e düşülür. Bu kontrol `BankaAdaptoruYetenekleri` yapılandırmasında bayrak olarak tutulur.

### 3.4 Seviye 3 — Doğal anahtar (referans numarası yoksa)

**Doğal anahtarın bileşenleri:**

| Bileşen | Normalizasyon kuralı | Gerekçe |
|---|---|---|
| `hesapId` | IBAN'ın iç kimliğe eşlenmiş hali (ham IBAN saklanmaz — gizlilik, İster 4) | Farklı hesaplardaki aynı işlem ayrı olmalı |
| `tarih` | `YYYY-MM-DD`, yerel saat, saat bilgisi **atılır** | Banka valör/işlem saatini tutarsız verir |
| `tutarKurus` | `int`, işaretli (gider negatif), para birimi ayrı alan | Kayan nokta karşılaştırması yasak (h2/h3, "birim ismin parçası olmalı") |
| `normAciklama` | §3.4.1 | Bankanın eklediği değişken gürültü temizlenir |
| `ordinal` | §3.5 | Sahte pozitif koruması |

#### 3.4.1 Açıklama normalizasyonu

```
normalizeAciklama(ham):
    1. Türkçe duyarlı küçük harfe çevir (İ→i, I→ı tuzağına dikkat)
    2. Aksan/diakritik sadeleştir
    3. Noktalama → boşluk
    4. Çoklu boşluk → tek boşluk, baş/son kırp
    5. Bilinen gürültü kalıplarını sil (yapılandırma dosyasından, koda gömülmez):
         - saat damgası:        \d{2}:\d{2}(:\d{2})?
         - terminal/POS no:     TERM\s*\d+ | POS\s*\d+
         - taksit eki:          \(\d+/\d+\)
         - kart maskesi:        \*{4,}\d{4}
         - dekont/işlem no:     (DEKONT|ISL)\s*NO[: ]*\w+
    6. Sonucu döndür
```

> **Hocanın yorum kuralı burada devrede (h4/h5, "açıklayıcı yorum" meşru türlerden biri):** Bu regex bloğunun üstüne *neden* bu kalıpların silindiğini anlatan bir yorum yazılır — çünkü kodun kendisi "ne" yaptığını söyler, "neden"ini söylemez.

**Normalizasyonun dozu — kritik trade-off:**

| Normalizasyon | Risk | Sonuç |
|---|---|---|
| Çok zayıf (ham açıklama) | Banka saat damgasını değiştirince aynı işlem **yinelenir** | ❌ Mükerrer kayıt |
| Dengeli (yukarıdaki) | — | ✔ Seçilen |
| Çok agresif (açıklamayı tamamen at) | Aynı gün aynı tutardaki **farklı** işlemler tek gruba düşer | ⚠ Ordinal sayesinde veri kaybı olmaz, ama grup büyür ve kısmi örtüşmede hata riski artar |

**Önemli güvence:** §3.5'teki çok kümeli (multiset) sayım yaklaşımı sayesinde, aşırı normalizasyon bile **işlem kaybına yol açmaz** — yalnızca ayırt etme gücünü düşürür. Bu, tasarımın bilinçli bir savunma derinliği (defense in depth) özelliğidir.

### 3.5 SAHTE POZİTİF PROBLEMİ — Ayrıntılı Çözüm

**Problemin somut hali:**

> Ali 14 Mart'ta saat 09:15'te kampüs kafeteryasından 45,00 TL'ye kahve aldı. Aynı gün 16:40'ta tekrar aynı kafeteryadan 45,00 TL'ye kahve aldı. Banka ekstresinde iki satır:
>
> ```
> 14.03.2026 ; KAMPUS KAFE ; -45,00
> 14.03.2026 ; KAMPUS KAFE ; -45,00
> ```
>
> Saat bilgisi yok, referans numarası yok. Naif doğal anahtar `(hesap, tarih, tutar, normAciklama)` ikisi için de **aynı** değeri üretir. "Yinelenen var mı?" diye sorarsak ikinci satır **yanlışlıkla** elenir → kullanıcı 45 TL eksik harcama görür → bütçe raporu yanlış çıkar.

Bu, idempotentlik uğruna **gerçek veri kaybetmektir** ve mükerrer kayıttan daha tehlikelidir: mükerrer kayıt görünür ve düzeltilebilir, kayıp kayıt görünmez.

#### 3.5.1 Çözüm: Grup Ordinal'i + Çok Kümeli (Multiset) Fark

**Yanlış yaklaşım (kullanılmayacak):** Ordinal'i yalnızca *dosya içi* satır sırasına göre vermek. Bu, kısmi örtüşen ekstrelerde çöker.

**Doğru yaklaşım:** Ordinal, **veritabanındaki mevcut sayıya göre** atanır. Yani soru şu değildir: *"Bu satır daha önce var mı?"* Doğru soru şudur: ***"Bu (hesap, tarih, tutar, açıklama) kümesinden kaç tane olması gerekiyor, kaç tanesi zaten var?"***

#### 3.5.2 Somut algoritma

```
ALGORITMA: IdempotentIceAktar(ekstreAdayi)

GIRDI : ekstreAdayi (dosya yolu + icerik ozeti)
CIKTI : IceAktarmaRaporu{eklenen, atlanan, cakisma}

1.  // --- SEVIYE 1: dosya kisa devresi ---
    kayit <- islenenEkstreDeposu.bul(ekstreAdayi.icerikOzeti)
    EGER kayit VAR VE kayit.durum == TAMAMLANDI:
        DONDUR IceAktarmaRaporu{eklenen=0, atlanan=TUMU, sebep="AYNI_DOSYA"}

2.  // --- ayristirma (Adapter kalibi) ---
    okuyucu   <- ekstreOkuyucuFabrikasi.olustur(ekstreAdayi)   // Factory Method, h7
    hamSatirlar <- okuyucu.oku(ekstreAdayi.yol)                // dosya sirasi KORUNUR
    EGER ayristirma basarisiz:
        kayit.durum <- KARANTINA ; DONDUR hata

3.  islenenEkstreDeposu.kaydet(icerikOzeti, durum=ISLENIYOR)

4.  TRANSACTION BASLAT                                          // tek transaction, §3.6

5.    eklenenler <- bos liste
      // --- SEVIYE 2: banka referans numarasi olanlar ---
      refliler <- hamSatirlar.filtrele(s -> s.bankaRefNo bos degil)
      HER s IN refliler:
          anahtar <- SHA256(hesapId + "|" + s.bankaRefNo)
          EGER islemDeposu.varMi(anahtar) == HAYIR:
              eklenenler.ekle(Islem(s, anahtar, kimlikGuveni=KESIN))

6.    // --- SEVIYE 3: referanssizlar icin cok kumeli fark ---
      refsizler <- hamSatirlar.filtrele(s -> s.bankaRefNo bos)
      gruplar   <- refsizler.grupla( s -> GrupAnahtari(
                        hesapId,
                        s.tarih,
                        s.tutarKurus,
                        normalizeAciklama(s.aciklama) ) )

      HER (grupAnahtari, satirlar) IN gruplar:
          // satirlar DOSYADAKI SIRASINI korur  -- kritik
          mevcutAdet <- islemDeposu.say(grupAnahtari)     // DB'de bu gruptan kac tane var
          gelenAdet  <- satirlar.uzunluk

          EGER gelenAdet > mevcutAdet:
              // yalnizca FARKI ekle; ordinal, mevcut sayidan devam eder
              HER i FROM mevcutAdet TO gelenAdet - 1:
                  satir   <- satirlar[i]
                  ordinal <- i + 1
                  anahtar <- SHA256(grupAnahtari + "|#" + ordinal)
                  eklenenler.ekle(Islem(satir, anahtar,
                                        ordinal, kimlikGuveni=TAHMINI))
          DEGILSE:
              // gelenAdet <= mevcutAdet : hepsi zaten var, HICBIR SEY ekleme
              atlananlar += gelenAdet
              EGER gelenAdet < mevcutAdet:
                  uyariKaydet("Kismi ekstre veya veri tutarsizligi",
                              grupAnahtari, mevcutAdet, gelenAdet)

7.    islemDeposu.topluEkle(eklenenler)      // UNIQUE(dogalAnahtar) DB garantisi
      islenenEkstreDeposu.guncelle(icerikOzeti, durum=TAMAMLANDI,
                                   eklenen=eklenenler.uzunluk)
      gidenOlaylar.ekle(EkstreIceAktarildi{...})     // Outbox, §3.6.3

8.  TRANSACTION TAMAMLA

9.  DONDUR IceAktarmaRaporu{eklenen, atlanan, cakisma}
```

#### 3.5.3 Algoritmanın senaryo bazlı doğrulaması

| # | Senaryo | DB'deki mevcut | Gelen | Algoritmanın sonucu | Doğru mu? |
|---|---|---|---|---|---|
| 1 | Aynı gün iki gerçek kahve, ilk içe aktarma | 0 | 2 | ordinal 1 ve 2 eklenir → **2 işlem** | ✔ |
| 2 | Aynı ekstre ikinci kez (farklı dosya adıyla) | 2 | 2 | `gelen ≤ mevcut` → **0 ekleme** | ✔ |
| 3 | İlk ekstre Ocak'ı, ikinci ekstre Ocak+Şubat'ı kapsıyor | Ocak: 2 | Ocak: 2, Şubat: 5 | Ocak'tan 0, Şubat'tan 5 → **5 ekleme** | ✔ |
| 4 | İlk ekstrede o gün 1 kahve, ikinci ekstre düzeltilmiş ve 2 kahve içeriyor | 1 | 2 | ordinal 2 eklenir → **1 ekleme** | ✔ |
| 5 | İlk ekstrede 2 kahve, ikinci ekstre günün yalnızca yarısını kapsıyor (1 kahve) | 2 | 1 | `gelen < mevcut` → **0 ekleme + uyarı** | ✔ (uyarı doğru davranış) |
| 6 | Kullanıcı CSV'yi Excel'de açıp kaydetti (hash değişti, içerik aynı) | 12 | 12 | Seviye 1 kaçar, Seviye 3 yakalar → **0 ekleme** | ✔ |
| 7 | Banka her satıra referans no veriyor, aynı gün iki kahve | 0 | 2 (farklı ref) | Seviye 2 → **2 ekleme, KESIN güven** | ✔ |
| 8 | Aynı dosya iki iş parçacığı tarafından eşzamanlı işleniyor | — | — | `UNIQUE(dogalAnahtar)` + `IslenenEkstre` PK çatışması → ikinci transaction geri alınır | ✔ |

#### 3.5.4 Algoritmanın bilinçli sınırları (ADR'nin "Sonuçlar" bölümüne yazılır)

- **(−)** Senaryo 5'te sessizce 0 ekleme yapılır. Gerçekten silinen bir işlem (banka iptali) bu yolla fark edilmez; yalnızca uyarı loguna düşer. **Kabul edilen bedel:** otomatik silme yapmak, yanlış ekstre yüzünden veri kaybı riski taşır. Kullanıcı uyarıyı görüp elle karar verir.
- **(−)** Ordinal, grup içindeki satırların **dosyadaki sırasına** güvenir. Banka aynı grubu farklı ekstrelerde farklı sırada verirse, aynı işlem farklı ordinal alabilir — ancak sayım bazlı olduğu için **adet doğru kalır**, yalnızca hangi satırın hangi işlem olduğu karışabilir. Açıklama ve tutar zaten aynı olduğu için kullanıcıya etkisi yoktur.
- **(−)** `kimlikGuveni = TAHMINI` olan işlemler `KESIN` olanlardan ayrı işaretlenir ve raporda görünür. Kullanıcı, şüpheli grupları elle inceleyebilir.
- **(+)** Hiçbir senaryoda **gerçek işlem kaybı** yoktur; en kötü durumda uyarı üretilir.

### 3.6 Yeniden Çalıştırma ve Transaction Sınırları

#### 3.6.1 Transaction sınırı kuralı

> **Kural (MUST):** Bir ekstre dosyasının bütün işlemleri **ve** o dosyanın `IslenenEkstre` kaydı **aynı veritabanı transaction'ı içinde** yazılır. Ya hepsi, ya hiçbiri.

Bu kuralın iki yönlü gerekçesi:

| Hatalı tasarım | Sonuç |
|---|---|
| Önce `IslenenEkstre` yazılsa, sonra işlemler → çökme | Dosya "işlendi" görünür ama işlemler yok → **sessiz veri kaybı** (en tehlikeli hata) |
| Önce işlemler yazılsa, sonra `IslenenEkstre` → çökme | Dosya tekrar işlenir, ama Seviye 3 doğal anahtar yinelenenleri eler → **zararsız** |
| Aynı transaction | Tutarlı | ✔ |

İkinci satır önemli bir gözlemdir: **idempotentlik, transaction sınırının yanlış tarafında çökülse bile sistemi güvende tutar.** Bu, savunmada kullanılacak güçlü bir argümandır.

#### 3.6.2 Büyük dosyalar için kontrol noktası (checkpoint)

3.000+ satırlık bir ekstreyi tek transaction'da tutmak kilit süresini uzatır. Çözüm **parçalı commit**:

```
PARCA_BOYUTU = 500

HER parca IN satirlar.parcala(PARCA_BOYUTU):
    TRANSACTION BASLAT
        islemDeposu.topluEkle(parca_icin_hesaplanan_eklenenler)
        islenenEkstre.sonIslenenSatir <- parca.sonIndeks
        islenenEkstre.durum <- ISLENIYOR
    TRANSACTION TAMAMLA

TRANSACTION BASLAT
    islenenEkstre.durum <- TAMAMLANDI
    gidenOlaylar.ekle(EkstreIceAktarildi{...})
TRANSACTION TAMAMLA
```

**Yarım kalan içe aktarmanın kurtarılması:** Uygulama açılışında bir *kurtarma taraması* çalışır:

```
HER kayit IN islenenEkstreDeposu.bul(durum = ISLENIYOR):
    EGER kayit.sonGuncelleme < simdi - 10 dakika:        // asili kalmis
        LOGLA("Yarim kalan ice aktarma kurtariliyor", kayit)
        dosya <- bul(kayit.icerikOzeti)                   // karantina veya arsiv
        EGER dosya bulundu:
            IdempotentIceAktar(dosya)   // bastan calistirilir; idempotent oldugu
                                        // icin sonIslenenSatir'dan devam SART DEGIL
        DEGILSE:
            kayit.durum <- KARANTINA
            kayit.hataSebebi <- "Yarim kalmis, kaynak dosya bulunamadi"
```

> **Tasarım notu:** `sonIslenenSatir` bir **optimizasyondur, doğruluk şartı değildir.** İdempotentlik sayesinde dosyayı baştan işlemek de doğru sonucu verir. Bu, "idempotentlik güvenilirlik gereksinimini düşürür" tezinin ikinci kanıtıdır.

#### 3.6.3 Yan etkiler transaction içinde olmaz — Outbox deseni

Rapor üretimi, bildirim ve LLM çağrısı gibi **geri alınamayan yan etkiler** veritabanı transaction'ının içinde yapılmaz. Aksi halde transaction geri alınsa bile rapor gönderilmiş olur.

```mermaid
sequenceDiagram
    participant U as "Ice Aktarma UseCase"
    participant DB as "Islem Deposu"
    participant OB as "Giden Olaylar (Outbox)"
    participant Y as "Olay Yayinlayici"
    participant K as "Olay Kanali"

    U->>DB: TRANSACTION BASLAT
    U->>DB: islemleri yaz
    U->>DB: IslenenEkstre.durum = TAMAMLANDI
    U->>OB: EkstreIceAktarildi olayini YAZ (ayni transaction)
    U->>DB: TRANSACTION TAMAMLA
    Note over U,DB: Buraya kadar hicbir dis yan etki yok

    Y->>OB: islenmemis olaylari oku
    Y->>K: yayinla(EkstreIceAktarildi)
    K-->>Y: teslim edildi
    Y->>OB: olayi islendi olarak isaretle
```

**Teslim garantisi:** Bu yapı **"en az bir kez"** (at-least-once) teslim sağlar — yayın ile işaretleme arasında çökme olursa olay tekrar yayınlanır. Bu yüzden **bütün dinleyiciler de idempotent olmak zorundadır (MUST)**: rapor üretici `(donem, kategori, esikTipi)` üzerinde UNIQUE kısıtı kullanır, sınıflandırıcı yalnızca kategorisi boş işlemlere dokunur.

#### 3.6.4 İdempotentlik testleri (sözleşme testi olarak)

| Test adı | Ne doğrular |
|---|---|
| `ayniDosyaIkiKezIslenirseIslemSayisiDegismez` | Seviye 1 |
| `ayniIcerikFarkliAdlaGelirseIslemSayisiDegismez` | Dosya adının kimlik olmadığı |
| `ayniGunAyniTutardaIkiGercekIslemKorunur` | **Sahte pozitif koruması** (kritik test) |
| `kismiOrtusenEkstredeYalnizcaYeniSatirlarEklenir` | Çok kümeli fark |
| `bankaReferansNoVarsaDogalAnahtarKullanilmaz` | Seviye 2 önceliği |
| `transactionIcindeCokmeSonrasiYenidenCalistirmaTutarliBirakirsa` | Transaction sınırı |
| `ayniEkstreninEszamanliIkiIslemesindeUniqueIhlaliYakalanir` | Eşzamanlılık |
| `ikiKezYayinlananOlaydaRaporBirKezUretilir` | Outbox + dinleyici idempotentliği |

Bu testler, iki sınıflandırıcı için yazılan **sözleşme testiyle** (İster 1) aynı mantıkla kurulur: her `EkstreOkuyucu` adaptörü aynı idempotentlik sözleşme testini geçmek zorundadır (h2/h3, LSP: *"alt sınıf üst sınıfın sözünü tutsun"*).

---

## 4. Dosya İzleme

### 4.1 Periyodik tarama (polling) mı, işletim sistemi olayı mı?

| Ölçüt | Periyodik tarama (polling) | İşletim sistemi olayı (watchdog / FileSystemWatcher) |
|---|---|---|
| **Güncellik** | − Tarama aralığı kadar gecikme (ör. 30 sn) | + Neredeyse anında (ms) |
| **Basitlik** | + Tek döngü, tek zamanlayıcı; hata ayıklaması kolay | − Platforma özel API, geri çağrı (callback) iş parçacığı yönetimi |
| **Kaynak tüketimi** | − Klasör büyüdükçe her taramada N dosya `stat` çağrısı | + Olay gelmedikçe sıfır iş |
| **Güvenilirlik** | + Deterministik; hiçbir dosya kaçmaz | − **Olay kaçabilir**: olay kuyruğu taşması, ağ sürücüsü (SMB/NFS), OneDrive/Dropbox senkron klasörleri, kapsayıcı (container) bağlı birimler |
| **Uygulama kapalıyken gelen dosya** | + İlk taramada yakalanır | − Hiç bildirilmez |
| **Taşınabilirlik** | + Her platformda aynı | − Windows/macOS/Linux davranışları farklı |
| **Yarım yazılmış dosya** | + Doğal olarak boyut sabitlenmesi gözlenir | − "Oluşturuldu" olayı dosya **yazılmadan önce** gelir |

#### Karar: **Hibrit (OS olayı + güvenlik taraması)**

```
IZLEME_STRATEJISI:
  birincil : OS dosya olayi  (dusuk gecikme)
  ikincil  : periyodik mutabakat taramasi (reconciliation sweep)
             - uygulama acilisinda 1 kez
             - sonra her 5 dakikada bir
             - klasordeki tum uygun dosyalari listeler,
               IslenenEkstre'de TAMAMLANDI olmayanlari kuyruga koyar
```

**Gerekçe — ve bu bölümün ana tezi:**

> Hibrit yaklaşımın maliyeti normalde "aynı dosya iki kez bildirilebilir" riskidir. **Ancak hat idempotent olduğu için bu risk sıfır maliyetlidir.** İdempotentlik, dosya izleyicinin güvenilirlik gereksinimini "tam olarak bir kez bildir" seviyesinden "en az bir kez bildir" seviyesine düşürür — bu çok daha ucuz ve çok daha sağlam bir gereksinimdir.
>
> Yani §3'teki yatırım, §4'teki tasarımı basitleştirdi. Bu, hocanın *"mimari, kalite nitelikleri arasında bilinçli takas yapmaktır"* (h12) cümlesinin projedeki en net örneğidir ve ADR-0009'un çekirdek gerekçesidir.

**Reaktif programlama bağlantısı (h1, 1.1.4):** Dosya olayları bir **olay akışı (observable)** olarak modellenir. Hocanın `Listing 1.4` örneğindeki `debounce(300, MS)` operatörü burada doğrudan karşılığını bulur: aynı dosya için kısa süre içinde gelen birden çok `MODIFIED` olayı tek olaya indirgenir.

```
dosyaOlayAkisi
    .filtrele(o -> uygunUzanti(o.yol))
    .filtrele(o -> !geciciDosya(o.yol))
    .debounce(2000, MS)              // yazma bitene kadar bekle
    .gruplaAnahtara(o -> o.yol)       // ayni dosya icin tek akis
    .abone(yol -> kabulKuyrugu.ekle(yol))
```

### 4.2 Yarım yazılmış dosya problemi

**Problem:** Kullanıcı 8 MB'lık bir PDF ekstresini klasöre kopyalarken, işletim sistemi dosya oluşturulur oluşturulmaz `CREATED` olayı yayınlar. Dosya o anda 0 bayttır veya yarısı yazılmıştır. Ayrıştırıcı bozuk veri okur veya patlar.

Bu problem, hocanın "kırık camlar" uyarısına (h2/h3) tam uyar: ilk bakışta önemsiz görünen bir zamanlama hatası, veritabanına yarım işlem kümesi yazar ve sonradan bulması çok zor bir bozulma yaratır.

#### Beş katmanlı savunma

```mermaid
flowchart TD
    A["Dosya olayi geldi"] --> B{"1. Uzanti filtresi<br/>.part .tmp .crdownload<br/>~$ .filepart"}
    B -->|Gecici| Z["Yok say"]
    B -->|Uygun| C{"2. Uzanti beyaz listesi<br/>.csv .pdf .ofx .xlsx"}
    C -->|Hayir| Z
    C -->|Evet| D["3. Sessizlesme kontrolu<br/>(quiescence)"]
    D --> E{"boyut ve mtime<br/>3 ardisik olcumde<br/>(1 sn arayla) ayni mi?"}
    E -->|Hayir| F["Tekrar bekle<br/>(max 60 sn)"]
    F --> D
    E -->|Evet| G["4. Ozel erisim denemesi<br/>(kilit testi)"]
    G --> H{"Dosya acilabildi mi?"}
    H -->|Hayir - kilitli| F
    H -->|Evet| I["5. Ayristirma on dogrulamasi<br/>(ilk satir / PDF basligi)"]
    I --> J{"Gecerli mi?"}
    J -->|Hayir| K["Karantina"]
    J -->|Evet| L["Kabul kapisina gonder"]
```

**Katman 1–2 — Uzantı filtresi.** Tarayıcı ve senkron istemcileri geçici dosyalar üretir: `.crdownload` (Chrome), `.part` (Firefox), `.tmp`, `~$...` (Office), `.filepart`. Bunlar hiç kuyruğa alınmaz. Bu, en ucuz ve en etkili savunmadır.

**Katman 3 — Sessizleşme (quiescence) kontrolü.** Asıl mekanizma:

```
SESSIZLESME_OLCUM_SAYISI = 3
SESSIZLESME_ARALIK_MS    = 1000
MAKS_BEKLEME_MS          = 60000

sessizlesmeyiBekle(yol):
    baslangic <- simdi()
    oncekiBoyut <- -1 ; oncekiMtime <- -1 ; kararliSayac <- 0

    DONGU:
        EGER simdi() - baslangic > MAKS_BEKLEME_MS:
            DONDUR ZAMAN_ASIMI            // karantinaya gider

        bilgi <- dosyaBilgisiAl(yol)
        EGER dosya yok: DONDUR SILINDI

        EGER bilgi.boyut == oncekiBoyut VE bilgi.mtime == oncekiMtime:
            kararliSayac <- kararliSayac + 1
            EGER kararliSayac >= SESSIZLESME_OLCUM_SAYISI:
                DONDUR KARARLI
        DEGILSE:
            kararliSayac <- 0

        oncekiBoyut <- bilgi.boyut ; oncekiMtime <- bilgi.mtime
        bekle(SESSIZLESME_ARALIK_MS)
```

**Katman 4 — Özel erişim (kilit) testi.** Sessizleşme gerekli ama yeterli değil: yavaş bir ağ kopyalamasında boyut 3 saniye sabit kalabilir. İkinci kanıt olarak dosyayı **özel erişimle** açmayı dene:

| Platform | Yöntem | Güvenilirlik |
|---|---|---|
| Windows | `CreateFile` ile `dwShareMode = 0` (paylaşımsız) | **Yüksek** — yazan süreç dosyayı kilitlemişse açılmaz |
| Linux/macOS | `fcntl` tavsiye kilidi (advisory lock) | **Düşük** — çoğu kopyalama aracı kilit koymaz |

> **Dürüst not (ADR'ye yazılır):** POSIX'te kilit testi zayıf olduğundan asıl güvence sessizleşme kontrolüdür; kilit testi yalnızca Windows'ta ek güvence sağlar. Her ikisi de kesin değildir — son savunma hattı Katman 5 ve karantinadır.

**Katman 5 — Ayrıştırma ön doğrulaması.** Dosyanın ilk birkaç baytı/satırı okunur: PDF ise `%PDF-` başlığı, CSV ise beklenen kolon başlıkları, OFX ise `OFXHEADER`. Geçersizse ayrıştırmaya hiç girilmez.

**Tercih edilen çözüm (kullanıcıya önerilir, zorlanamaz):** Üretici tarafı atomik yeniden adlandırma yapsın — dosyayı `ekstre.csv.yazilıyor` olarak yazıp bitince `ekstre.csv` yapsın. İzleyici yalnızca `MOVED_TO`/`RENAMED` olayını dinlerse problem tamamen ortadan kalkar. Ancak banka indirme araçları bizim kontrolümüzde olmadığı için bu bir **iyileştirme**dir, dayanak değil.

### 4.3 Hata ve yeniden deneme politikası

#### 4.3.1 Hata sınıflandırması

Yeniden denemenin ilk kuralı: **ne zaman denememen gerektiğini bil.**

| Sınıf | Örnekler | Politika |
|---|---|---|
| **Geçici (transient)** | Dosya kilitli, I/O hatası, disk geçici dolu, ağ sürücüsü yanıtsız, LLM `429`/`5xx`, zaman aşımı | Üstel geri çekilme ile yeniden dene |
| **Kalıcı (permanent)** | Ayrıştırılamayan biçim, bilinmeyen banka şeması, bozuk PDF, zorunlu kolon eksik, kodlama çözülemedi | **Yeniden deneme yok** → doğrudan karantina |
| **Mantıksal (logical)** | Çok kümeli farkta `gelen < mevcut` tutarsızlığı | Yeniden deneme yok → uyarı + kullanıcı incelemesi |
| **Kritik (fatal)** | Veritabanı şeması uyumsuz, disk salt okunur | Hat durdurulur, kullanıcıya bildirilir |

> **Hocanın LSP/ISP uyarısıyla bağlantı:** Hiçbir `EkstreOkuyucu` adaptörü "desteklenmiyor" hatası fırlatmaz (h2/h3, LSP ihlal belirtisi). Adaptör seçimi önceden `destekliyorMu(dosya)` sorgusuyla yapılır; destekleyen adaptör yoksa bu bir **kalıcı hata**dır ve karantinaya gider.

#### 4.3.2 Üstel geri çekilme (exponential backoff) + sarsıntı (jitter)

```
MAKS_DENEME = 5
TEMEL_MS    = 1000

bekleSuresi(deneme):
    taban   <- TEMEL_MS * 2^(deneme - 1)      // 1s, 2s, 4s, 8s, 16s
    tavan   <- min(taban, 30000)              // ust sinir 30 sn
    sarsinti <- rastgele(0, tavan * 0.25)     // thundering herd onlemi
    DONDUR tavan + sarsinti
```

| Deneme | Bekleme (yaklaşık) | Kümülatif |
|---|---|---|
| 1 | hemen | 0 s |
| 2 | 1–1,25 s | ~1 s |
| 3 | 2–2,5 s | ~3,5 s |
| 4 | 4–5 s | ~8 s |
| 5 | 8–10 s | ~17 s |
| → | **Karantina** | — |

`denemeSayisi` `IslenenEkstre` tablosunda kalıcıdır; uygulama yeniden başlasa bile sayaç sıfırlanmaz. Böylece "uygulamayı kapat-aç" ile sonsuz döngüye girilmez.

#### 4.3.3 Karantina

**Dizin yapısı:**

```
izlenen-klasor/
├── ekstre_mart.csv
├── islendi/                      ← başarıyla işlenenler buraya taşınır (opsiyonel)
│   └── 2026-03/
│       └── ekstre_mart.csv
├── karantina/
│   └── 2026-03-14/
│       ├── bozuk_ekstre.pdf
│       └── bozuk_ekstre.pdf.hata.json
└── yeniden-dene/                 ← kullanıcı buraya taşırsa yeni deneme başlar
```

**`*.hata.json` içeriği:**

```json
{
  "dosyaAdi": "bozuk_ekstre.pdf",
  "icerikOzeti": "sha256:a3f1...",
  "boyut": 184320,
  "karantinaZamani": "2026-03-14T16:42:11+03:00",
  "basarisizAsama": "ICE_AKTARMA",
  "hataSinifi": "KALICI",
  "hataTuru": "BicimTanimlanamadi",
  "mesaj": "Hicbir EkstreOkuyucu adaptoru bu dosyayi destekledigini bildirmedi",
  "denenenAdaptorler": ["GarantiCsvAdaptoru", "IsBankasiCsvAdaptoru", "GenelPdfAdaptoru"],
  "denemeSayisi": 1,
  "onerilenEylem": "Dosyanin ilk 5 satirini kontrol edin; yeni bir banka adaptoru gerekebilir."
}
```

**Karantinadan kurtarma iki yolla olur:**

1. Kullanıcı dosyayı `yeniden-dene/` klasörüne taşır → `IslenenEkstre` kaydının durumu `BEKLEMEDE` yapılır, `denemeSayisi` sıfırlanır, hat baştan çalışır.
2. Yeni bir banka adaptörü eklendiğinde, açılışta `karantina/` klasöründeki `hataTuru = BicimTanimlanamadi` kayıtları otomatik yeniden denenir.

> **Kritik:** Karantinadaki dosyanın hash'i `IslenenEkstre`'de `KARANTINA` durumundadır — `TAMAMLANDI` değil. Bu yüzden Seviye 1 kısa devresi onu engellemez (§3.2).

#### 4.3.4 Ekstre dosyasının durum makinesi (State kalıbı, h10)

Durum geçişleri `if/else` zinciriyle değil, **State kalıbıyla** modellenir. Hocanın `StateDemo` örneğindeki kural birebir uygulanır: *geçiş kuralı durumun kendi içindedir* ve use-case sınıfında tek bir `if (durum == ...)` bulunmaz.

```mermaid
stateDiagram-v2
    [*] --> Algilandi
    Algilandi --> Bekleniyor : olay geldi
    Bekleniyor --> Bekleniyor : boyut degisti
    Bekleniyor --> Kararli : sessizlesme saglandi
    Bekleniyor --> Karantina : zaman asimi 60 sn
    Kararli --> ZatenIslendi : icerik ozeti TAMAMLANDI
    Kararli --> IceAktariliyor : yeni dosya
    IceAktariliyor --> Siniflandiriliyor : transaction tamamlandi
    IceAktariliyor --> YenidenDenenecek : gecici hata
    IceAktariliyor --> Karantina : kalici hata
    YenidenDenenecek --> IceAktariliyor : geri cekilme suresi doldu
    YenidenDenenecek --> Karantina : deneme sayisi 5 asildi
    Siniflandiriliyor --> Tamamlandi : siniflandirma bitti
    Siniflandiriliyor --> Tamamlandi : LLM hatasi, kural tabanliya dusuldu
    Karantina --> Bekleniyor : kullanici yeniden-dene klasorune tasidi
    ZatenIslendi --> [*]
    Tamamlandi --> [*]
```

**İdempotentlik ile State kalıbının buluşma noktası:** `Tamamlandi` ve `ZatenIslendi` durumlarının `isle()` metodu **hiçbir şey yapmaz** — çağrıyı sessizce yutar. Bu, idempotentliğin nesne yönelimli ifadesidir ve hocanın *"işleyebiliyorsa işler ve zincir orada durur"* ilkesiyle aynı düşünce ailesindendir.

---

## 5. Bütçe Aşımında Rapor Tetikleme

### 5.1 Observer uygun mu? — Gerekçeli değerlendirme

**Kısa cevap: Evet, ama tek başına yeterli değil.** Observer, "kim haber alacak?" sorusunu çözer; "ne zaman haber verilecek?" sorusunu çözmez. İkinci soruyu State kalıbı ve toplu (batch) değerlendirme çözer.

#### Observer lehine (hocanın h8/h9 "NE ZAMAN KULLANILIR?" maddeleri birebir)

| Hocanın maddesi | Projedeki karşılığı |
|---|---|
| *"Bir değişiklikten birden çok nesnenin haberi olmalıysa"* | Bütçe aşımında: rapor üretici, konsol bildirimi, log yazıcı, (ileride) e-posta, masaüstü bildirimi |
| *"Alıcı listesi çalışırken değişiyorsa"* | Kullanıcı bildirim kanallarını ayar dosyasından açıp kapatabilir |
| *"Yayıncı, alıcıların kim olduğunu bilmesin isteniyorsa"* | `ButceDegerlendirUseCase` içinde "rapor", "SMS", "e-posta" kelimeleri **hiç geçmez** — tıpkı hocanın `Kumanda` sınıfında `Projeksiyon` kelimesinin geçmemesi gibi |

**Kaçınılan karşı-örnek** (hocanın `NotSistemi` kötü örneğinin projedeki hali — ADR'de "reddedilen seçenek" olarak gösterilir):

```java
// BU KOD PROJEDE YOKTUR; yalnizca karsilastirma icindir.
class ButceKontrolu {
    private final RaporUretici rapor = new RaporUretici();
    private final KonsolBildirim konsol = new KonsolBildirim();
    private final LogYazici log = new LogYazici();

    void islemEklendi(Islem i) {
        if (asildi(i.kategori())) {
            rapor.uret(i.kategori());      // Bu sinif her yeni kanal icin yeniden acilir
            konsol.yaz(i.kategori());
            log.kaydet(i.kategori());
            // E-posta da istenirse? Buraya bir satir daha...
        }
    }
}
```

#### Observer'ın bedelleri ve projede nasıl karşılandıkları

| Hocanın "DİKKAT ET" maddesi | Projedeki karşı önlem |
|---|---|
| *"Aboneler hangi sırayla haber alır? Buna güvenme."* | Dinleyiciler birbirinden bağımsızdır; rapor üretici, log yazıcının çalışıp çalışmadığına bakmaz. Testler sıra bağımsız yazılır. |
| *"Abonelikten çıkmayı unutmak bellek sızıntısına yol açar."* | Dinleyici abonelikleri uygulama yaşam döngüsüne bağlanır; kapanışta `abonelikBitir()` çağrılır. İzleyici kapanırken dosya tanıtıcıları ve abonelikler birlikte serbest bırakılır. |
| *"Akış tek yerde görünmez"* (h11) | Olay akışı 4+1 **Süreç Görünümü**'nde sıra diyagramı olarak belgelenir (§5.4). Ayrıca her olay `olayId` ile loglanır; `grep olayId` ile uçtan uca iz sürülebilir. |
| *"Olay hemen işlenmeyebilir"* (h11) | Kabul edilen bedel: rapor birkaç saniye gecikebilir. Kalite senaryosunda sınır olarak yazılır (≤ 5 sn). |

### 5.2 Asıl zorluk: "ne zaman" tetiklenecek? — Kenar tetikleme

**Naif tasarımın problemi:**

> 120 işlemlik bir ekstre içe aktarıldı. 47. işlemde "Market" kategorisi aylık bütçeyi aştı. İşlem başına değerlendirme yapılırsa: **74 adet `ButceAsildi` olayı** → 74 rapor → 74 bildirim. Kullanıcı sistemi kapatır.

Bu, hocanın *"gereksiz olayı yayınlamak, olay yayınlamamak kadar kötüdür"* fikrinin somut hali. İki ayrı mekanizma gerekir:

#### Mekanizma 1 — Kenar tetikleme (edge-triggered), seviye tetikleme değil

Olay, **durum değiştiğinde** yayınlanır; durum "aşıldı" olduğu sürece değil. Bu tam olarak State kalıbıdır (h10):

```
interface ButceDurumu {
    String ad();
    ButceDurumu islemEklendi(ButceOzeti ozet);   // sonraki durumu dondurur
    boolean olayUretir();
}

class Normal        implements ButceDurumu { /* oran >= 0.80 -> EsigeYaklasti */ }
class EsigeYaklasti implements ButceDurumu { /* oran >= 1.00 -> Asildi        */ }
class Asildi        implements ButceDurumu { /* oran <  1.00 -> Normal (duzeltme sonrasi) */ }
```

```
degerlendir(kategori, donem):
    eskiDurum <- butceDurumDeposu.oku(kategori, donem)   // kalici
    ozet      <- hesapla(kategori, donem)
    yeniDurum <- eskiDurum.islemEklendi(ozet)

    EGER yeniDurum.ad() != eskiDurum.ad():               // KENAR
        butceDurumDeposu.yaz(kategori, donem, yeniDurum)
        DONDUR ButceDurumDegisikligi{kategori, eskiDurum, yeniDurum, ozet.oran}
    DEGILSE:
        DONDUR yok                                       // sessizlik
```

Böylece 120 işlemlik ekstre, "Market" için en fazla **2 olay** üretir: `ButceEsigineYaklasildi` ve `ButceAsildi`.

#### Mekanizma 2 — Parti sonu (batch-end) değerlendirme

| Seçenek | Güncellik | Gürültü | Basitlik | Karar |
|---|---|---|---|---|
| **A.** Her işlem eklendiğinde değerlendir | + Anında | − Hat ortasında ara durumlar olay üretir | o | − |
| **B.** Ekstre içe aktarma + sınıflandırma bitince bir kez değerlendir | o 1–5 sn gecikme | + Tek, doğru sonuç | + | **Seçildi** |
| **C.** Zamanlanmış (her gece) değerlendirme | − Saatler | + Sessiz | + | − (kullanıcı geç haberdar olur) |

**B'nin ek gerekçesi — doğruluk:** İşlem başına değerlendirme yapılırsa, henüz sınıflandırılmamış işlemler "Diğer" sayılır ve yanlış kategorinin bütçesi aşılmış görünür. Hat sonunda değerlendirme, tüm işlemler sınıflandırıldıktan sonra tek doğru fotoğrafı üretir.

#### Mekanizma 3 — Rapor idempotentliği

Outbox "en az bir kez" teslim ettiği için (§3.6.3), rapor üretici kendi idempotentliğini sağlamalıdır:

```sql
CREATE TABLE UretilenRapor (
    donem       TEXT    NOT NULL,
    kategori    TEXT    NOT NULL,
    esikTipi    TEXT    NOT NULL,   -- 'YAKLASTI' | 'ASILDI'
    tetikleyenOlayId TEXT NOT NULL,
    uretimZamani TIMESTAMP NOT NULL,
    PRIMARY KEY (donem, kategori, esikTipi)
);
```

Aynı dönem+kategori+eşik için ikinci bir rapor isteği sessizce yutulur. Kullanıcı kategori düzeltmesi yaptıktan sonra durum `Normal`'e dönüp tekrar `Asildi` olursa, kayıt silinip yeniden üretilir — bu, Command kalıbıyla (İster 2) yapılan "kategori düzeltme / geri alma" ile tutarlı çalışır.

### 5.3 Olay sözlüğü

Olaylar hocanın kuralına uyarak **geçmiş zamanla** adlandırılır (h11: *"'Şu oldu' bilgisi. Geçmiş zamanla adlandırılır: `NotGirildi`"*).

| Olay | Yayınlayan | Yük (payload) | Dinleyenler |
|---|---|---|---|
| `EkstreBulundu` | Dosya izleyici | `{yol, boyut, mtime}` | Kabul kapısı |
| `EkstreKabulEdildi` | Kabul kapısı | `{icerikOzeti, banka}` | İçe aktarma |
| `EkstreIceAktarildi` | İçe aktarma | `{icerikOzeti, eklenenIds, atlanan}` | Sınıflandırma, Log |
| `IslemlerSiniflandirildi` | Sınıflandırma | `{islemIds, kaynak, ortGuven}` | Bütçe değerlendirme, Doğruluk ölçer |
| `ButceEsigineYaklasildi` | Bütçe değerlendirme | `{donem, kategori, oran, limit}` | Rapor, Konsol |
| `ButceAsildi` | Bütçe değerlendirme | `{donem, kategori, oran, limit, asimKurus}` | **Rapor**, Konsol, Log |
| `ButceNormaleDondu` | Bütçe değerlendirme | `{donem, kategori, oran}` | Log, Rapor (kayıt temizleme) |
| `RaporUretildi` | Rapor üretici | `{raporId, yol}` | Konsol, Log |
| `EkstreKarantinayaAlindi` | Herhangi bir adım | `{icerikOzeti, asama, hataSinifi}` | Konsol, Log |

Tüm olaylar ortak bir zarf taşır: `{olayId: UUID, zaman: ISO-8601, korelasyonId: <ekstre icerikOzeti>}`. `korelasyonId` sayesinde bir ekstrenin hat boyunca izi tek sorguyla sürülebilir — bu, Event-Driven'ın "akışı izlemek zorlaşır" bedeline karşı somut önlemdir.

### 5.4 Olay akışı — Süreç görünümü (4+1)

```mermaid
sequenceDiagram
    autonumber
    participant FS as "Dosya Sistemi"
    participant W as "Dosya Izleyici"
    participant G as "Kabul Kapisi"
    participant I as "Ice Aktarma"
    participant S as "Siniflandirma"
    participant B as "Butce Degerlendirme"
    participant K as "Olay Kanali"
    participant R as "Rapor Uretici"
    participant L as "Log Yazici"

    FS-->>W: CREATED olayi
    W->>W: sessizlesme + kilit kontrolu
    W->>G: EkstreAdayi
    G->>G: icerik ozeti kontrolu
    G-->>I: KabulSonucu YENI

    I->>I: TRANSACTION: ayristir, cok kumeli fark, yaz
    I->>K: yayinla EkstreIceAktarildi
    K->>S: dinle
    K->>L: dinle

    S->>S: maskele ve siniflandir
    S->>K: yayinla IslemlerSiniflandirildi
    K->>B: dinle
    K->>L: dinle

    B->>B: parti sonu degerlendirme (kenar tetikli)
    Note over B: Durum Normal -> Asildi<br/>yalnizca GECISTE olay uretilir
    B->>K: yayinla ButceAsildi
    K->>R: dinle
    K->>L: dinle

    R->>R: UretilenRapor UNIQUE kontrolu
    R->>R: raporu uret
    R->>K: yayinla RaporUretildi
    K->>L: dinle

    Note over B,R: Butce Degerlendirme, Rapor Uretici'yi TANIMAZ.<br/>Yeni bir dinleyici eklemek B'yi degistirmez. (OCP)
```

**Okuma notu:** `B` ile `R` arasında doğrudan ok **yoktur** — ikisi de yalnızca `K`'yı (olay kanalı) tanır. Bu, hocanın h11'deki Event-Driven yapı şemasının birebir karşılığıdır ve diyagramın en önemli bilgisidir.

### 5.5 Specification kalıbıyla bağlantı

Bütçe kuralları Specification kalıbıyla ifade edilir (İster 2) ve bu, bütçe değerlendirme adımını **saf fonksiyon** yapar — yan etkisiz (h1, fonksiyonel programlama):

```java
interface ButceKurali {                      // Specification
    boolean saglandiMi(DonemOzeti ozet);
    String aciklama();                        // rapora girer
}

// Yaprak kurallar
class KategoriLimitiAsildi implements ButceKurali { ... }
class AylikToplamAsildi    implements ButceKurali { ... }
class OlagandisiHarcama    implements ButceKurali { ... }

// Bilesik kurallar (Composite, h10)
class VeKurali   implements ButceKurali { ... }
class VeyaKurali implements ButceKurali { ... }
class DegilKurali implements ButceKurali { ... }
```

Değerlendirme döngüsünde `if/else` yoktur — çok biçimlilik kullanılır (h2/h3):

```java
for (ButceKurali kural : kurallar) {
    if (kural.saglandiMi(ozet)) {
        ihlaller.add(kural);
    }
}
```

Yeni bir bütçe kuralı eklemek, `ButceDegerlendirUseCase`'in **tek satırını bile değiştirmez** (OCP). Kural tanımları yapılandırma dosyasından okunur, koda gömülmez (h2/h3, DRY'ın "Yapılandırmalar" maddesi).

---

## 6. Kalite Senaryoları (h12 üç parçalı şablon)

| # | Nitelik | Hangi durumda? | Ne oluyor? | Ne kadar iyi? |
|---|---|---|---|---|
| KS-1 | **Kararlılık (idempotentlik)** | Veritabanında 120 işlem varken | Kullanıcı aynı ekstre dosyasını klasöre ikinci kez bırakıyor | İşlem sayısı **120 olarak kalır**; log'da `atlanan=120, sebep=AYNI_DOSYA` satırı görünür |
| KS-2 | **Doğruluk (sahte pozitif)** | Aynı gün, aynı tutarda, aynı açıklamalı iki gerçek işlem içeren bir ekstre ilk kez işlenirken | İçe aktarma çalışıyor | **İki işlem de kaydedilir**; `ordinal` değerleri 1 ve 2 olur |
| KS-3 | **Kararlılık (kısmi örtüşme)** | Ocak ekstresi işlenmişken | Kullanıcı Ocak+Şubat'ı kapsayan yeni bir ekstre bırakıyor | Yalnızca **Şubat işlemleri** eklenir; Ocak'tan 0 ekleme yapılır |
| KS-4 | **Kararlılık (yarım dosya)** | 8 MB'lık bir PDF ağ üzerinden kopyalanırken | İzleyici `CREATED` olayı alıyor | Dosya **kopyalama bitene kadar işlenmez**; sessizleşme en geç 60 sn içinde sonuçlanır, aşarsa karantinaya alınır |
| KS-5 | **Kararlılık (çökme)** | 500 işlemin 300'ü yazılmışken uygulama zorla kapatılıyor | Uygulama yeniden başlatılıyor | Veritabanında **yarım kayıt kümesi bulunmaz**; dosya yeniden işlenir ve sonuçta tam 500 işlem olur |
| KS-6 | **Performans** | 3.000 satırlık bir CSV ekstresi, kural tabanlı sınıflandırıcıyla | İçe aktarma başlatılıyor | Hat **10 saniye içinde** tamamlanır (içe aktarma + sınıflandırma + bütçe + rapor) |
| KS-7 | **Güncellik** | Ekstre klasöre bırakıldığında | OS olayı tetikleniyor | Hat **3 saniye içinde** başlar; OS olayı kaçarsa en geç **5 dakikalık** güvenlik taramasında yakalanır |
| KS-8 | **Gürültüsüzlük** | 120 işlemlik bir ekstrede "Market" bütçesi 47. işlemde aşılıyor | Hat tamamlanıyor | "Market" için **tam 1 adet** `ButceAsildi` olayı ve **1 rapor** üretilir |
| KS-9 | **Değiştirilebilirlik** | Yeni bir banka CSV biçimi destekleneceğinde | Geliştirici değişikliği yapıyor | **En çok 3 dosya** değişir (yeni adaptör + fabrika kaydı + test); çekirdek ve use-case katmanında **0 satır** değişir |
| KS-10 | **Test edilebilirlik** | Geliştirici bütçe kurallarını denerken | Birim testi çalıştırılıyor | Test, **veritabanı, dosya sistemi ve LLM olmadan** 1 saniyenin altında tamamlanır |

---

## 7. Trade-off Tabloları (h12 formatı)

### Trade-off 1 — Dosya izleme stratejisi

| Seçenek | 1. Güvenilirlik | 2. Güncellik | 3. Basitlik | 4. Kaynak |
|---|---|---|---|---|
| **A.** Yalnızca periyodik tarama | + Hiçbir dosya kaçmaz | − 30 sn'ye kadar gecikme | + En basit | − Sürekli disk erişimi |
| **B.** Yalnızca OS olayı | − Olay kaçabilir (ağ/senkron klasör) | + Anında | o Platforma özel | + Boştayken sıfır iş |
| **C.** Hibrit: OS olayı + 5 dk güvenlik taraması | + Her iki kanal | + Anında (normal durumda) | − İki mekanizma | o Seyrek tarama |

> **KARAR: C.** Güvenilirlik birinci öncelik; "iki kez bildirim" riski §3'teki idempotentlik sayesinde **bedelsizdir.** B'nin tek başına yetmediği kanıt: OneDrive ile senkronlanan klasörler (kullanıcının gerçek kurulumu) olay kaçırabilir.

### Trade-off 2 — İşlem kimliği stratejisi

| Seçenek | 1. Doğruluk | 2. Basitlik | 3. Kapsam |
|---|---|---|---|
| **A.** Yalnızca dosya hash'i | − Yeniden indirilen/düzenlenen dosyalarda yinelenen üretir | + En basit | − Dar |
| **B.** `(hesap, tarih, tutar, açıklama)` doğal anahtar | − **Sahte pozitif:** gerçek işlem kaybı | + Basit | o |
| **C.** B + grup ordinal'i (çok kümeli fark) | + Sahte pozitif yok, yinelenen yok | − Grup sayımı gerekir | + Geniş |
| **D.** C + banka referans no önceliği | + En yüksek; tahmin yerine kanıt | − En karmaşık | + En geniş |

> **KARAR: D.** Ancak katmanlı uygulanır: referans numarası varsa Seviye 2, yoksa Seviye 3. Bu, karmaşıklığı yalnızca gerektiği yerde ödetir. Hocanın uyarısı geçerli: *"Basit çözüm yeterliyse basit çözüm doğru çözümdür"* (h7) — ama burada B'nin basitliği **veri kaybı** demektir ve bu kabul edilemez.

### Trade-off 3 — Bütçe değerlendirme zamanlaması

| Seçenek | 1. Doğruluk | 2. Gürültüsüzlük | 3. Güncellik | 4. Basitlik |
|---|---|---|---|---|
| **A.** İşlem başına, seviye tetikli | − Sınıflandırma bitmeden değerlendirir | − 74 rapor | + Anında | + Basit |
| **B.** İşlem başına, kenar tetikli | − Aynı sorun | + 1 rapor | + Anında | o State gerekir |
| **C.** Parti sonu, kenar tetikli | + Tam veriyle | + 1 rapor | o 1–5 sn | − State + batch |

> **KARAR: C.** Doğruluk birinci öncelik; 5 saniyelik gecikme kabul edilebilir (KS-7).

### Trade-off 4 — Rapor tetikleme mekanizması

| Seçenek | 1. Genişletilebilirlik | 2. Akış okunabilirliği | 3. Basitlik |
|---|---|---|---|
| **A.** Bütçe motoru rapor üreticiyi doğrudan çağırır | − Her yeni kanal motoru değiştirir | + Akış tek yerde | + En basit |
| **B.** Observer / program içi olay kanalı | + Yeni dinleyici = 1 satır | − Akış dağılır | o |
| **C.** Ayrı mesaj kuyruğu (RabbitMQ vb.) | + En esnek | − En dağınık | − İşletme yükü |

> **KARAR: B.** A, hocanın `NotSistemi` karşı-örneğidir. C, mikroservisle aynı gerekçeyle reddedilir (*"küçük sistemlerde program içi bir sınıf"*, h11). B'nin "akış dağılır" bedeli, §5.4'teki sıra diyagramı ve `korelasyonId` logları ile telafi edilir.

---

## 8. Bu Bölümden Doğan ADR'ler

| ADR | Başlık | Değerlendirilen seçenekler | Ana gerekçe |
|---|---|---|---|
| **ADR-0003** | İşleme hattı adımları ayrı use-case sınıflarıdır | A. Tek `EkstreIsleyici` sınıfı · B. Beş ayrı use-case · C. Katmanlı dağılım | SRP; sınıflandırma doğruluğunun veritabanısız ölçülebilmesi (İster 4) |
| **ADR-0008** | Hat ekseni orkestratörle, yan dallar olayla | A. Tamamen senkron çağrı zinciri · B. Tamamen olay güdümlü · C. Melez | Akış okunabilirliği ↔ genişletilebilirlik takası (h11) |
| **ADR-0009** | Hibrit dosya izleme (OS olayı + güvenlik taraması) | A. Polling · B. OS olayı · C. Hibrit | İdempotentlik, "en az bir kez bildirim"i yeterli kılar |
| **ADR-0010** | Üç seviyeli idempotentlik: hash → banka referansı → doğal anahtar + ordinal | A. Yalnızca hash · B. Naif doğal anahtar · C. + ordinal · D. + referans önceliği | Sahte pozitif = gerçek veri kaybı; mükerrerden daha tehlikeli |
| **ADR-0011** | Tek transaction + Outbox; yan etkiler transaction dışında | A. Yan etkiler transaction içinde · B. Outbox · C. İki aşamalı commit | Geri alınamayan yan etkinin geri alınan transaction'la eşleşmemesi |
| **ADR-0012** | Bütçe tetikleme: parti sonu + kenar tetikli + rapor UNIQUE | A/B/C (bkz. Trade-off 3) | Gürültü ve yanlış kategori raporu önleme |
| **ADR-0013** | Mikroservis ve klasik Layered reddedildi | A. Layered · B. Modular Monolith + Hexagonal · C. Mikroservis | h11'in "DİKKAT ET" maddeleri; tek kullanıcılı yerel ajan |

Her ADR, hocanın beş bölümlü şablonuyla yazılır (Başlık · Durum · Bağlam · Karar · Sonuçlar) ve **"Sonuçlar" bölümünde en az bir eksi (−) madde bulunur** (h12: *"bedel gizlenmiyor"*). Ayrıca her ADR'de "Ne zaman yeniden bakılır?" bölümü vardır — örneğin ADR-0009 için: *"İzlenen klasör 10.000 dosyayı aşarsa güvenlik taramasının maliyeti yeniden değerlendirilecek."*

---

## 9. Dokümantasyon Çıktıları (İster 5 bağlantısı)

| Görünüm (4+1) | Bu bölümden üretilen artefakt | Dosya |
|---|---|---|
| **Mantıksal** | `Islem`, `IslenenEkstre`, `ButceDurumu`, `ButceKurali` sınıf diyagramı; State hiyerarşisi | `docs/views/mantiksal-hat.puml` |
| **Geliştirme** | Modül/paket diyagramı: `ekstre`, `siniflandirma`, `butce`, `rapor`, `ortak`; oklar yalnızca içe | `docs/views/gelistirme-moduller.puml` |
| **Süreç** | §5.4 sıra diyagramı + idempotentlik karar akışı (§3.1) + yeniden deneme akışı | `docs/views/surec-hat.puml` |
| **Fiziksel** | İzlenen klasör, uygulama süreci, SQLite dosyası, LLM sağlayıcısı (HTTPS); zayıf nokta: LLM kesilirse kural tabanlıya düşülür | `docs/views/fizik-dagitim.puml` |
| **+1 Senaryolar** | "Ekstre bırakılır → bütçe aşım raporu üretilir" use-case diyagramı | `docs/views/senaryolar.puml` |
| **C4 L2 (Container)** | Dosya İzleyici, İçe Aktarma, Sınıflandırma, Bütçe Motoru, Rapor Üretici, Veri Deposu | `docs/c4/c2-container.dsl` |
| **C4 L3 (Component)** | İçe Aktarma konteynerinin içi: `EkstreOkuyucuPort` + adaptörler + `IdempotentlikKontrolu` + `IslenenEkstreDeposu` | `docs/c4/c3-ice-aktarma.dsl` |

**Tutarlılık kontrolü (h12 ölçütü):** *"Ekstre klasöre bırakılır ve bütçe aşım raporu üretilir"* senaryosu dört görünümde de izlenebilir olmalıdır. Bu izleme `docs/views/senaryo-izleme.md` dosyasında adım adım yazılır.

**Doc-as-code (h6):** Tüm diyagramlar PlantUML/Structurizr metin kaynağı olarak depoda tutulur, PNG olarak eklenmez. CI adımı her push'ta diyagramları üretir. Hocanın uyarısı geçerli: *"UML diyagramlarını PNG görsel olarak eklemeyin — üzerinde ortak çalışılamaz."*

---

## 10. Anti-Kalıp Öz Denetim Listesi (h10)

Teslim öncesi bu bölümün kodu şu kontrolden geçirilir:

| Anti-kalıp | Bu bölümdeki riski | Önlem |
|---|---|---|
| **God Object** | Hat orkestratörü Facade'ın iş mantığı toplaması | Facade yalnızca use-case'leri sırayla çağırır; içinde tek bir `if (tutar > ...)` bulunmaz |
| **Spaghetti Code** | İdempotentlik kontrolünün iç içe `if` yığınına dönüşmesi | Üç seviye ayrı metotlara çıkarılır; durum geçişleri State kalıbıyla |
| **Big Ball of Mud** | Dosya izleyicinin veritabanına doğrudan yazması | `KatmanBagimliligiTesti` bunu derleme/test aşamasında yakalar |
| **Reinventing the Wheel** | Kendi CSV/PDF ayrıştırıcımızı yazmak | Kanıtlanmış kütüphaneler adaptörün arkasına konur (h2/h3, crack stopper) |
| **Cargo Cult** | "Outbox deseni kulağa profesyonel geliyor" diye eklemek | ADR-0011'de Outbox'ın çözdüğü somut problem (geri alınan transaction + gönderilmiş rapor) yazılı |
| **Gereksiz karmaşıklık** (h7) | Tek gerçeklemeli port açmak | `EkstreIzleyiciPort` iki gerçeklemeye sahip (OS olayı, tarama) → meşru. Tek gerçeklemesi olan ve ikincisi gündemde olmayan adımlar için arayüz **açılmaz** |

> **Kapanış ölçütü (h10):** *"Kalıplar sorunu çözmez — doğru kalıbı doğru yerde seçmek çözer. Yanlış yerdeki kalıp bir anti-kalıptır."* Bu bölümde kullanılan her kalıp (State, Observer, Adapter, Specification, Composite, Facade) için "hangi somut problemi çözdüğü" ilgili ADR veya kalıp fişinde yazılıdır; yazılamayan kalıp koda girmez.