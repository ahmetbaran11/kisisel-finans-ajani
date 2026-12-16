# 5. Mimari Dokümantasyonu: C4, 4+1 Görünümleri, Doc-as-Code ve Teslim Paketi

> **Bu bölümün müfredat dayanağı:** h4/h5 (Mimari Dokümantasyonu ve UML — arc42, iyi dokümantasyonun yedi kuralı, UML diyagram türleri), h6 (C4 Modeli ve Doc-as-Code — dört düzey, lejant zorunluluğu, Structurizr DSL, continuous documentation), h12 (4+1 görünümleri, ADR, trade-off tablosu).
>
> **Karşılanan ister:** Müfredat İsteri 5 — *"Dokümantasyon: C4, 4+1 görünümleri, trade-off tablosu ve en az 4 ADR."*
>
> **Varsayılan teknoloji yığını (önceki bölümlerle tutarlı):** Python 3.12, SQLite, `watchdog` (dosya izleme), `pytest`, LLM sağlayıcısı HTTPS API. Diyagramlardaki teknoloji etiketleri bu yığına göre yazılmıştır.

---

## 5.1 Notasyon ve Araç Kararı

### 5.1.1 Neden bir karar gerekiyor?

Hoca h6'da kutu-ve-çizgi diyagramlarını üç maddeyle eleştiriyor: *notasyon belirsiz, ayrıntı düzeyleri karışık, bilgi tutarsız* → *"Birçok diyagram ek bağlam olmadan anlaşılamaz."* (h6, kutu-ve-çizgi eleştirisi). h4/h5'teki Kural 3 (*Belirsizlikten kaçının*) de aynı yere çıkıyor: çözüm ya **standart formülasyon** (RFC 2119: must / should / may) ya da **standart gösterim** (UML veya C4).

Bu yüzden projede **hiçbir diyagram serbest kutu-ve-çizgi olmayacak**. Her diyagram ya C4 notasyonunda ya da bir UML diyagram türünde olacak, ve her C4 diyagramının yanında lejant bulunacak.

### 5.1.2 Değerlendirilen araçlar

Hocanın sunumlarında geçen üç araç var; üçü de h6'da (PlantUML, Mermaid, Structurizr), PlantUML ayrıca h4/h5'te.

| Araç | Hangi haftada? | Güçlü yanı | Zayıf yanı (bu proje için) |
|---|---|---|---|
| **Structurizr DSL** | h6, 3.5.3 | C4'ün resmî DSL'i. **Tek model, çok görünüm** — C1/C2/C3 tek `workspace.dsl`'den üretilir, tutarsızlık imkânsız | Java + Structurizr CLI gerekir; GitHub `.dsl` dosyasını önizlemez |
| **PlantUML** | h4/h5 (3.3, araç), h6 (3.5.2) | Tüm UML diyagram türleri; hocanın Listing 3.22–3.23 örnekleri | Java + GraphViz gerekir; *"oluşturulan modeller doğrulanmaz ve tutarlılık açısından denetlenmez"* (h6) |
| **Mermaid** | h6, 3.5.2 (alternatif) | GitHub/VS Code'da **ek araç olmadan** render edilir; *"bazı kullanıcılar daha kullanıcı dostu ve öğrenmesi daha kolay bulur"* (h6) | C4'ün resmî notasyonu değil; lejant ve renkleri elle tanımlamak gerekir |

### 5.1.3 Verilen karar (ADR-0008 ve ADR-0009'un özeti)

**İki kaynaklı değil, iki aşamalı bir kurulum seçiyoruz:**

1. **C4 diyagramlarının TEK KAYNAĞI `docs/c4/workspace.dsl` (Structurizr DSL) olacak.**
   Gerekçe: hocanın "tek model, çok görünüm" ilkesi (h6, Structurizr). C1, C2 ve C3 aynı modelden türediği için "bilgi diyagramdan diyagrama değişir" eleştirisi yapısal olarak imkânsız hale gelir. Bir bileşen modelden silinince üç diyagramdan birden düşer.

2. **Structurizr CLI, CI'da bu modeli Mermaid'e dışa aktaracak** (`structurizr-cli export -workspace docs/c4/workspace.dsl -format mermaid`). Üretilen `.mmd` dosyaları `docs/c4/generated/` altına yazılır ve Markdown içine gömülür.
   Gerekçe: Hoca Kural 1'de *"okurun bakış açısından yazın"* diyor. Bu projenin okuru hoca ve projeye sonradan bakacak geliştirici; ikisi de depoyu tarayıcıdan açacak. Mermaid çıktısı GitHub'da tıklamadan görünür.
   **DRY uyarısı (h2/h3):** Mermaid dosyaları **elle düzenlenmez**; başlarında `<!-- ÜRETİLMİŞ DOSYA — elle düzenlemeyin, kaynak: workspace.dsl -->` satırı bulunur ve CI, üretilen çıktı ile depodakinin farklı olması halinde build'i kırar.

3. **C4 kapsamına girmeyen UML diyagramları** (sınıf, sıra, paket, dağıtım, use-case — yani 4+1 görünümlerinin omurgası) **doğrudan Mermaid ile elle yazılacak**, `docs/views/*.md` içinde.
   Gerekçe: Structurizr bu diyagram türlerini üretmez; PlantUML üretir ama Java+GraphViz bağımlılığı tek kişilik bir öğrenci projesi için fazladan işletme yüküdür (h11'in "işletme yükü" argümanının dokümantasyona uygulanmış hali).

**Reddedilen seçenek — PlantUML'i her şey için kullanmak:** Hocanın kendi uyarısı gerekçe olarak yazılacak: *"PlantUML bir çizim aracıdır: oluşturulan modeller veya çizimler doğrulanmaz ve tutarlılık açısından denetlenmez."* (h6). C4'ün tutarlılığını araçtan değil disiplinden beklemek istemiyoruz.

**Reddedilen seçenek — diyagramları PNG olarak eklemek:** h6'nın "işbirliği engeli" maddesi; *"UML diyagramlarını PNG görsel olarak eklemeyin — üzerinde ortak çalışılamaz."*

---

## 5.2 C4 Modeli

### 5.2.0 Lejant (zorunlu)

Hocanın h6'daki kuralı birebir: *"C4 notasyon dayatmaz — ama lejant ister."* Aşağıdaki lejant `docs/c4/legend.md` dosyasında durur ve her C4 diyagramının altına bağlantı verilir.

**Figure 3.24 şablonuna göre her öğenin beş alanı:**

| Alan | Bu projedeki karşılığı |
|---|---|
| **Name** | Öğenin adı (ör. *Sınıflandırma Servisi*) |
| **Element Type** | `Person` · `Software System` · `Container` · `Component` |
| **Description** | Öğenin ne yaptığını anlatan tek cümle |
| **Technology** | Python 3.12, SQLite, HTTPS/REST, watchdog... |
| **Renk ve sınır** | **Mavi dolgu** = bizim sistemimiz · **Gri dolgu** = dış sistem · **Kesikli sınır** = isteğe bağlı / sonradan eklenebilir bileşen |

**İlişki okları (hocanın Figure 3.24 notundaki eksiği bilinçli olarak gideriyoruz):**

| Ok | Anlamı |
|---|---|
| `──▶` düz çizgi | Senkron çağrı (çağıran cevabı bekler) |
| `╌╌▶` kesikli çizgi | Asenkron / olay tabanlı iletişim (çağıran beklemez) |
| Ok üstündeki etiket | **Zorunlu**: iletişimin *neden* ve *nasıl* gerçekleştiği (h6: *"ideal olarak her ilişkiye kısa bir bilgi eklenir"*) |

```mermaid
flowchart LR
    legA["Bizim sistemimiz<br/>Person · System · Container · Component"]
    legB["Dış sistem<br/>Değiştiremediğimiz, bize ait olmayan"]
    legC["İsteğe bağlı bileşen<br/>Sonraki sürümde eklenebilir"]
    legS1["A"] -->|"senkron çağrı · gerekçe"| legS2["B"]
    legS3["C"] -.->|"asenkron olay · gerekçe"| legS4["D"]

    classDef ic fill:#1168bd,stroke:#0b4884,color:#ffffff
    classDef dis fill:#999999,stroke:#6b6b6b,color:#ffffff
    classDef opsiyonel fill:#1168bd,stroke:#0b4884,color:#ffffff,stroke-dasharray: 5 5
    class legA,legS1,legS2,legS3,legS4 ic
    class legB dis
    class legC opsiyonel
```

---

### 5.2.1 C1 — System Context (Sistem Bağlamı)

**Bu diyagramın cevapladığı üç soru (h6):**

1. *Oluşturulacak yazılım sistemi nedir?* → Kişisel Finans Otomasyon Ajanı: izlenen bir klasöre düşen banka ekstrelerini otomatik içe aktarır, işlemleri kategorilendirir ve bütçe aşımında rapor üretir.
2. *Sistemi kim kullanıyor?* → Tek bir son kullanıcı (kişisel finansını takip eden kişi).
3. *Sistem manzarasına nasıl oturuyor?* → Kullanıcının kendi bilgisayarında çalışır; dışarıdaki tek bağımlılığı LLM sağlayıcısıdır ve bu bağımlılık **isteğe bağlıdır** (kural tabanlı sınıflandırıcı tek başına çalışabilir).

**Ayrıntı düzeyi uyarısı (h4/h5, Kural: "Bağlam görünümü uygulamanın içindeki sınıfları veya kodları GÖSTERMEZ"):** Bu diyagramda Repository, Specification, Adapter gibi hiçbir iç yapı yer almaz.

```mermaid
flowchart TB
    kullanici["<b>Kullanıcı</b><br/>Person<br/>Banka ekstrelerini izlenen klasöre bırakır,<br/>bütçe raporlarını okur,<br/>yanlış kategorileri düzeltir"]

    subgraph sinir[" "]
        ajan["<b>Kişisel Finans Otomasyon Ajanı</b><br/>Software System<br/>Ekstre dosyalarını izler, işlemleri içe aktarır,<br/>kategorilendirir ve bütçe aşımında rapor üretir<br/>Teknoloji: Python 3.12"]
    end

    banka["<b>Banka Ekstre Kaynağı</b><br/>Software System · dış<br/>Kullanıcının bankalarından indirdiği<br/>CSV ve PDF ekstre dosyaları<br/>Teknoloji: Yerel dosya sistemi"]

    llm["<b>LLM Sağlayıcısı</b><br/>Software System · dış<br/>Serbest metin işlem açıklamasını<br/>kategoriye eşler<br/>Teknoloji: HTTPS REST API"]

    banka -->|"Kullanıcı ekstreyi indirip izlenen klasöre kopyalar · dosya sistemi"| ajan
    kullanici -->|"Bütçe tanımlar, kategori düzeltir, geri alır · yerel CLI"| ajan
    ajan -->|"Bütçe aşım raporunu ve aylık özeti sunar · Markdown dosyası ve konsol"| kullanici
    ajan -.->|"KİŞİSEL BİLGİLERİ MASKELENMİŞ işlem açıklamasını sınıflandırmak için gönderir · HTTPS, isteğe bağlı"| llm

    classDef ic fill:#1168bd,stroke:#0b4884,color:#ffffff
    classDef dis fill:#999999,stroke:#6b6b6b,color:#ffffff
    classDef bos fill:none,stroke:none
    class ajan ic
    class kullanici ic
    class banka,llm dis
    class sinir bos
```

**Öğe tablosu (Figure 3.24 beş alanı):**

| Name | Element Type | Description | Technology |
|---|---|---|---|
| Kullanıcı | Person | Ekstreyi klasöre bırakır, raporu okur, kategori düzeltir ve düzeltmeyi geri alır | — |
| Kişisel Finans Otomasyon Ajanı | Software System | Ekstre izleme → içe aktarma → sınıflandırma → raporlama hattını yürütür | Python 3.12 |
| Banka Ekstre Kaynağı | Software System *(dış)* | Farklı bankaların farklı kolon düzenli CSV ve PDF ekstreleri | Yerel dosya sistemi |
| LLM Sağlayıcısı | Software System *(dış)* | Kural tabanlı sınıflandırıcının eşleyemediği işlemleri kategorilendirir | HTTPS REST API |

**Gizlilik kararının diyagramdan okunabilmesi:** LLM'e giden okun etiketinde *"KİŞİSEL BİLGİLERİ MASKELENMİŞ"* ifadesi bilinçli olarak büyük harfle yazılmıştır — müfredat İsteri 4'teki gizlilik niteliği C1 düzeyinde bile görünür olmalıdır.

---

### 5.2.2 C2 — Container (Konteyner)

**Bu diyagramın cevapladığı beş soru (h6):**

1. *Yazılım mimarisi nasıl yapılandırılmış?* → Hexagonal/Clean Architecture çekirdeği + onu saran adaptörler; tek süreçte çalışan **modüler monolit**.
2. *Yüksek soyutlama düzeyinde hangi teknoloji kararları alındı?* → Python 3.12, kalıcılık SQLite, dosya izleme `watchdog`, olay kanalı süreç içi bir sınıf (ayrı mesaj kuyruğu **değil**).
3. *Sorumluluklar bileşenlere nasıl dağıtılmış?* → İsteri 3'ün dört adımı (izleme / içe aktarma / sınıflandırma / rapor) dört ayrı konteyner-içi modül olarak ayrılmıştır.
4. *Konteynerler birbiriyle nasıl iletişiyor?* → Uygulama çekirdeği içinde senkron metot çağrısı; hat adımları arasında süreç içi **olay kanalı** (asenkron, kesikli ok).
5. *Geliştirme ekibi işlevi hangi konteynerde gerçeklemeli?* → İş kuralı her zaman **Uygulama Çekirdeği**'nde; teknoloji her zaman bir adaptör konteynerinde.

> **Dürüst not (h11'e atıf):** Bu uygulama tek süreçte çalışan bir monolittir. C4'ün "container" terimi burada *ayrı dağıtılan birim* değil, *kendi başına dağıtılabilir olabilecek teknik birim* anlamında kullanılmıştır. Mikroservis bilinçli olarak reddedildiği için (ADR-0001) konteynerler ayrı süreç değildir; bu, diyagramın altına not olarak düşülür. Belirsizlikten kaçınma kuralı (h4/h5 Kural 3) bunu gerektirir.

```mermaid
flowchart TB
    kullanici["<b>Kullanıcı</b><br/>Person"]
    banka["<b>Banka Ekstre Kaynağı</b><br/>Dış · izlenen klasördeki CSV/PDF dosyaları"]
    llm["<b>LLM Sağlayıcısı</b><br/>Dış · HTTPS REST API"]

    subgraph sistem["Kişisel Finans Otomasyon Ajanı — tek işletim sistemi süreci"]
        cli["<b>Komut Satırı Arayüzü</b><br/>Container<br/>Bütçe tanımlama, kategori düzeltme,<br/>geri alma ve rapor görüntüleme<br/>Teknoloji: Python, argparse"]

        izleyici["<b>Dosya İzleyici</b><br/>Container<br/>İzlenen klasöre düşen ekstre dosyasını<br/>algılar, yazımı bitene dek bekler<br/>Teknoloji: Python, watchdog"]

        cekirdek["<b>Uygulama Çekirdeği</b><br/>Container<br/>Use-case ve alan kuralları:<br/>içe aktarma, sınıflandırma, bütçe, rapor<br/>Teknoloji: Saf Python, dış bağımlılık yok"]

        kanal["<b>Olay Kanalı</b><br/>Container<br/>EkstreBulundu, IslemlerIceAktarildi,<br/>IslemlerSiniflandirildi, ButceAsildi<br/>Teknoloji: Süreç içi Python sınıfı"]

        ekstreAd["<b>Ekstre Okuyucu Adaptörleri</b><br/>Container<br/>CSV, PDF ve banka özel biçimlerini<br/>ortak HamIslem modeline çevirir<br/>Teknoloji: Python, csv, pdfplumber"]

        sinifAd["<b>Sınıflandırıcı Adaptörleri</b><br/>Container<br/>Kural tabanlı ve LLM tabanlı sınıflandırıcı;<br/>maskeleme ve önbellek süsleyicileri<br/>Teknoloji: Python, httpx"]

        depo["<b>Kalıcılık Adaptörü</b><br/>Container<br/>Repository port gerçeklemesi;<br/>ekstre karması ile idempotentlik kaydı<br/>Teknoloji: Python, sqlite3"]

        raporAd["<b>Rapor Çıktı Adaptörü</b><br/>Container<br/>Bütçe aşım raporunu Markdown ve<br/>konsol biçiminde yayınlar<br/>Teknoloji: Python"]

        db[("<b>Yerel Veritabanı</b><br/>Container · veri deposu<br/>İşlemler, kategoriler, bütçe kuralları,<br/>işlenmiş ekstre karmaları, komut geçmişi<br/>Teknoloji: SQLite dosyası")]

        ayar["<b>Yapılandırma Dosyaları</b><br/>Container · veri deposu<br/>Kategori anahtar kelimeleri, bütçe limitleri,<br/>banka kolon eşlemeleri, LLM istemi<br/>Teknoloji: YAML"]
    end

    kullanici -->|"Komut verir · terminal"| cli
    banka -->|"Dosya izlenen klasöre düşer"| izleyici
    izleyici -.->|"EkstreBulundu olayını yayınlar"| kanal
    kanal -.->|"Hat adımlarını tetikler"| cekirdek
    cli -->|"Use-case çağırır · metot çağrısı"| cekirdek
    cekirdek -->|"EkstreOkuyucu portu üzerinden okur"| ekstreAd
    cekirdek -->|"Siniflandirici portu üzerinden sınıflandırır"| sinifAd
    cekirdek -->|"Repository portu üzerinden saklar ve sorgular"| depo
    cekirdek -.->|"ButceAsildi olayını yayınlar"| kanal
    kanal -.->|"Raporu tetikler"| raporAd
    ekstreAd -->|"Kolon eşlemesini okur"| ayar
    cekirdek -->|"Kategori kuralı ve bütçe limitini okur"| ayar
    depo -->|"Okur ve yazar · SQL"| db
    sinifAd -.->|"Maskelenmiş açıklamayı gönderir · HTTPS"| llm
    raporAd -->|"Raporu sunar · Markdown dosyası ve konsol"| kullanici

    classDef ic fill:#1168bd,stroke:#0b4884,color:#ffffff
    classDef dis fill:#999999,stroke:#6b6b6b,color:#ffffff
    classDef veri fill:#2d7dd2,stroke:#0b4884,color:#ffffff
    class cli,izleyici,cekirdek,kanal,ekstreAd,sinifAd,depo,raporAd ic
    class kullanici ic
    class banka,llm dis
    class db,ayar veri
```

**Konteyner sorumluluk tablosu** (h4/h5: *"Kutular ve arayüzler, görevleriyle birlikte tablo halinde açıklanır"*):

| Name | Element Type | Description | Technology | Değişmek için tek nedeni |
|---|---|---|---|---|
| Komut Satırı Arayüzü | Container | Kullanıcı komutlarını use-case çağrısına çevirir | Python, argparse | Kullanıcı etkileşimi değişirse |
| Dosya İzleyici | Container | Klasör olaylarını `EkstreBulundu` olayına çevirir | Python, watchdog | İzleme teknolojisi değişirse |
| Uygulama Çekirdeği | Container | Tüm iş kuralları; **hiçbir teknolojiyi tanımaz** | Saf Python | İş kuralı değişirse |
| Olay Kanalı | Container | Yayınlayan ile dinleyeni birbirinden ayırır | Süreç içi sınıf | İletişim biçimi değişirse |
| Ekstre Okuyucu Adaptörleri | Container | Banka/biçim farklarını tek modele indirger | csv, pdfplumber | Yeni banka veya biçim gelirse |
| Sınıflandırıcı Adaptörleri | Container | Port sözleşmesini iki farklı yolla gerçekler | httpx | Sınıflandırma teknolojisi değişirse |
| Kalıcılık Adaptörü | Container | Repository portunu SQLite ile gerçekler | sqlite3 | Depolama teknolojisi değişirse |
| Rapor Çıktı Adaptörü | Container | Rapor biçimlendirme ve yayınlama | Python | Rapor çıktı biçimi değişirse |
| Yerel Veritabanı | Container *(veri)* | Kalıcı durum | SQLite | Şema değişirse |
| Yapılandırma Dosyaları | Container *(veri)* | Koddan çıkarılmış kurallar (DRY, h2/h3) | YAML | Kullanıcı kuralı değişirse |

---

### 5.2.3 C3 — Component (Bileşen)

**Kritik kural (h6):** *"C3 diyagramı HER ZAMAN tek bir konteyneri gösterir."* Bu yüzden iki ayrı C3 diyagramı çiziyoruz ve bunları aynı diyagrama koymuyoruz.

#### C3-a — Uygulama Çekirdeği konteynerinin içi

Bu diyagram, **müfredat İsteri 1'in (DIP) görsel kanıtıdır**: use-case bileşenlerinden çıkan tüm oklar *port* kutularına gider, hiçbir ok somut bir adaptöre gitmez.

```mermaid
flowchart TB
    cli_dis["<b>Komut Satırı Arayüzü</b><br/>Container · dış"]
    kanal_dis["<b>Olay Kanalı</b><br/>Container · dış"]

    subgraph cekirdek["Uygulama Çekirdeği — Container"]
        ucIce["<b>EkstreIceAktarUseCase</b><br/>Component<br/>Ekstreyi okur, ekstre karmasıyla<br/>idempotentliği denetler, işlemleri kaydeder"]
        ucSinif["<b>IslemleriSiniflandirUseCase</b><br/>Component<br/>Sınıflandırılmamış işlemleri port üzerinden<br/>kategorilendirir ve sonucu kaydeder"]
        ucButce["<b>ButceKontrolUseCase</b><br/>Component<br/>Specification kurallarını dönem verisine<br/>uygular, aşım varsa olay yayınlar"]
        ucRapor["<b>RaporUretUseCase</b><br/>Component<br/>Bütçe aşım raporunu ve aylık özeti<br/>Builder ile kurar"]
        ucDuzelt["<b>KategoriDuzeltUseCase</b><br/>Component<br/>Düzeltme ve geri alma komutlarını<br/>KomutGecmisi üzerinden yürütür"]

        domain["<b>Alan Modeli</b><br/>Component<br/>Islem, Kategori, Ekstre, Butce, Tutar;<br/>değer nesneleri kapsüllenmiştir"]
        spec["<b>Butce Kural Motoru</b><br/>Component<br/>Specification ve bileşik Ve/Veya/Degil<br/>kuralları; yan etkisiz saf fonksiyonlar"]
        komut["<b>KomutGecmisi</b><br/>Component<br/>Command yığını; geri alma sırasını tutar"]

        pSinif["<b>SiniflandiriciPort</b><br/>Component · arayüz<br/>siniflandir islem → KategoriTahmini"]
        pEkstre["<b>EkstreOkuyucuPort</b><br/>Component · arayüz<br/>destekliyorMu dosya, islemleriOku dosya"]
        pDepo["<b>IslemDeposuPort</b><br/>Component · arayüz<br/>kaydet, bul spec, ekstreIslendiMi karma"]
        pRapor["<b>RaporYayinlayiciPort</b><br/>Component · arayüz<br/>yayinla rapor"]
    end

    ekstreAd_dis["<b>Ekstre Okuyucu Adaptörleri</b><br/>Container · dış"]
    sinifAd_dis["<b>Sınıflandırıcı Adaptörleri</b><br/>Container · dış"]
    depo_dis["<b>Kalıcılık Adaptörü</b><br/>Container · dış"]
    raporAd_dis["<b>Rapor Çıktı Adaptörü</b><br/>Container · dış"]

    cli_dis -->|"Komutu use-case'e çevirir"| ucDuzelt
    cli_dis -->|"Rapor ister"| ucRapor
    kanal_dis -.->|"EkstreBulundu olayı"| ucIce
    kanal_dis -.->|"IslemlerIceAktarildi olayı"| ucSinif
    kanal_dis -.->|"IslemlerSiniflandirildi olayı"| ucButce

    ucIce -->|"kullanır"| pEkstre
    ucIce -->|"kullanır"| pDepo
    ucIce -->|"kullanır"| domain
    ucSinif -->|"kullanır · SADECE port"| pSinif
    ucSinif -->|"kullanır"| pDepo
    ucButce -->|"kuralları değerlendirir"| spec
    ucButce -->|"kullanır"| pDepo
    ucRapor -->|"kullanır"| pDepo
    ucRapor -->|"kullanır"| pRapor
    ucDuzelt -->|"komutu yığına iter"| komut
    ucDuzelt -->|"kullanır"| pDepo
    spec -->|"üzerinde çalışır"| domain
    komut -->|"üzerinde çalışır"| domain

    pEkstre -.->|"gerçeklenir"| ekstreAd_dis
    pSinif -.->|"gerçeklenir"| sinifAd_dis
    pDepo -.->|"gerçeklenir"| depo_dis
    pRapor -.->|"gerçeklenir"| raporAd_dis

    classDef ic fill:#1168bd,stroke:#0b4884,color:#ffffff
    classDef port fill:#f4a259,stroke:#b5702b,color:#1a1a1a
    classDef dis fill:#999999,stroke:#6b6b6b,color:#ffffff
    class ucIce,ucSinif,ucButce,ucRapor,ucDuzelt,domain,spec,komut ic
    class pSinif,pEkstre,pDepo,pRapor port
    class cli_dis,kanal_dis,ekstreAd_dis,sinifAd_dis,depo_dis,raporAd_dis dis
```

> **Bu diyagramdan okunması gereken tek cümle:** `IslemleriSiniflandirUseCase` kutusundan çıkan ok **`SiniflandiriciPort`'a** gider; `KuralTabanliSiniflandirici` veya `LlmSiniflandirici` kutularına giden hiçbir ok yoktur. Müfredat İsteri 1 budur.

#### C3-b — Sınıflandırıcı Adaptörleri konteynerinin içi

Burada **gizlilik kararı (İsteri 4) ve Decorator sarma sırası** görünür hale gelir.

```mermaid
flowchart TB
    cekirdek_dis["<b>Uygulama Çekirdeği</b><br/>Container · dış<br/>SiniflandiriciPort'u çağırır"]

    subgraph sinifK["Sınıflandırıcı Adaptörleri — Container"]
        maske["<b>MaskeleyenSiniflandirici</b><br/>Component · Decorator<br/>EN DIŞTAKİ halka. IBAN, kart numarası,<br/>ad-soyad alanlarını maskeler, sonra devreder<br/>Teknoloji: Python, regex"]
        onbellek["<b>OnbellekliSiniflandirici</b><br/>Component · Decorator<br/>Aynı maskelenmiş açıklama için<br/>önceki tahmini döndürür<br/>Teknoloji: Python, dict + SQLite"]
        zincir["<b>SiniflandiriciZinciri</b><br/>Component · Chain of Responsibility<br/>Önce kural tabanlıya sorar; eşleşme yoksa<br/>LLM'e devreder; o da emin değilse Diger"]
        kural["<b>KuralTabanliSiniflandirici</b><br/>Component<br/>Anahtar kelime eşlemesiyle kategori atar<br/>Teknoloji: Python, YAML kuralları"]
        llmAd["<b>LlmSiniflandirici</b><br/>Component · Adapter<br/>Sağlayıcı API'sini porta uyarlar;<br/>istem dosyadan okunur ve sürümlenir<br/>Teknoloji: Python, httpx"]
        varsayilan["<b>VarsayilanSiniflandirici</b><br/>Component<br/>Zincirin sonundaki yakalayıcı halka:<br/>her zaman Diger döndürür, istek sahipsiz kalmaz"]
    end

    ayar_dis["<b>Yapılandırma Dosyaları</b><br/>Container · dış<br/>kategori-kurallari.yaml, llm-istem.md"]
    llm_dis["<b>LLM Sağlayıcısı</b><br/>Software System · dış"]

    cekirdek_dis -->|"siniflandir islem"| maske
    maske -->|"maskelenmiş işlemi devreder"| onbellek
    onbellek -->|"önbellekte yoksa devreder"| zincir
    zincir -->|"1. halka"| kural
    zincir -->|"2. halka · kural eşleşmezse"| llmAd
    zincir -->|"3. halka · hiçbiri işlemezse"| varsayilan
    kural -->|"anahtar kelimeleri okur"| ayar_dis
    llmAd -->|"istem metnini okur"| ayar_dis
    llmAd -.->|"maskelenmiş açıklamayı gönderir · HTTPS"| llm_dis

    classDef ic fill:#1168bd,stroke:#0b4884,color:#ffffff
    classDef dis fill:#999999,stroke:#6b6b6b,color:#ffffff
    class maske,onbellek,zincir,kural,llmAd,varsayilan ic
    class cekirdek_dis,ayar_dis,llm_dis dis
```

> **Sıraya dikkat (h10, Decorator "DİKKAT ET"):** Maskeleme **en dışta** olmak zorundadır. Önbellek dışta olsaydı, maskelenmemiş ham açıklama önbellek anahtarı olarak diske yazılırdı. Bu kural ADR-0006'da yazılı ve `test_maskeleme_sirasi.py` ile otomatik denetleniyor.

#### C3 kontrol listesi (h6)

| Soru | Cevap |
|---|---|
| Bir konteyner hangi bileşenlerden oluşur? | C3-a ve C3-b diyagramlarında tek tek listelendi |
| **Tüm bileşenler bir konteynere atanmış mı?** | Evet — `docs/c4/bilesenler.md` dosyasındaki tablo her bileşeni bir konteynere eşler; eşlenmemiş bileşen CI'da hata üretir |
| Yazılımın nasıl çalıştığı soyut düzeyde net mi? | Evet, 4+1 Süreç görünümündeki sıra diyagramıyla birlikte okunur |
| Her diyagram tek bir konteyneri mi gösteriyor? | Evet — bu yüzden iki ayrı diyagram |

---

### 5.2.4 C4 — Code düzeyi: gerekçeli karar

**Karar: C4 (Code) düzeyi C4 modelinin parçası olarak elle MODELLENMEYECEK.**

**Gerekçe (hocanın kendi önerisi, h6):** *"Simon Brown bu düzeyi modele dahil etmemeyi önerir — içerik büyük ölçüde araçlarla kaynak koddan otomatik üretilebilir; düzeyi elle oluşturmanın maliyeti faydasına kıyasla çok yüksektir."* Ayrıca h4/h5'teki *"Mimari bir soyutlamadır — her ayrıntı mimari değildir; bir elemanın yalnızca kendi içinde kalan özel (private) ayrıntıları mimari değildir"* ilkesi aynı yere çıkar: CSV ayrıştırıcının içindeki regex detayı diyagrama girmez.

**Ancak tamamen boş bırakılmıyor — iki istisna, ikisi de gerekçeli:**

| İstisna | Ne üretilecek? | Neden? | Nasıl? |
|---|---|---|---|
| **Mantıksal görünüm sınıf diyagramı** | Port arayüzleri + alan modeli + kalıp rolleri | Müfredat İsteri 5 "4+1 görünümleri" diyor; Mantıksal görünüm sınıf diyagramı ister (h12). Bu, C4-Code değil **4+1-Mantıksal**'dır; kapsamı port ve alan sınıflarıyla sınırlıdır | Elle Mermaid `classDiagram` (§5.3.1) |
| **Kalıp fişleri** | Repository, Specification, Command, Adapter için `Name / Problem / Solution / Consequences` | h1: bir desen tanımının dört asgari bileşeni. Diyagram değil, **metin**; bu yüzden C4-Code sayılmaz | `docs/patterns/*.md` |

**ADR-0010'a yazılacak cümle:** *"C4 Code düzeyi elle modellenmiyor. Gerekçe: Brown'ın maliyet/fayda önerisi ve 'her ayrıntı mimari değildir' ilkesi. Bunun yerine port arayüzleri 4+1 Mantıksal görünümde sınıf diyagramı olarak, kalıplar ise metinsel kalıp fişleriyle belgelenir. Sonuç (−): sınıf düzeyi ayrıntı için okur doğrudan kaynak koda ve docstring'lere bakmak zorundadır; bu yüzden tüm portların docstring'i zorunludur."*

---

### 5.2.5 Structurizr DSL kaynağı (`docs/c4/workspace.dsl`)

C1–C2–C3'ün tek kaynağı. Aşağıdaki iskelet depoda bulunur:

```
workspace "Kisisel Finans Otomasyon Ajani" "C4 modeli - tek model, cok gorunum" {

    model {
        kullanici = person "Kullanici" "Ekstreyi klasore birakir, raporu okur, kategori duzeltir"

        banka = softwareSystem "Banka Ekstre Kaynagi" "CSV ve PDF ekstre dosyalari" "Dis"
        llm   = softwareSystem "LLM Saglayicisi" "Serbest metni kategoriye esler" "Dis"

        ajan = softwareSystem "Kisisel Finans Otomasyon Ajani" "Ekstre izler, siniflandirir, rapor uretir" {

            cli        = container "Komut Satiri Arayuzu" "Kullanici komutlari" "Python, argparse"
            izleyici   = container "Dosya Izleyici" "Klasor olaylarini algilar" "Python, watchdog"
            kanal      = container "Olay Kanali" "Yayinlayan ile dinleyeni ayirir" "Surec ici sinif"

            cekirdek = container "Uygulama Cekirdegi" "Use-case ve alan kurallari" "Saf Python" {
                ucIce    = component "EkstreIceAktarUseCase" "Idempotent ice aktarma"
                ucSinif  = component "IslemleriSiniflandirUseCase" "Port uzerinden siniflandirir"
                ucButce  = component "ButceKontrolUseCase" "Specification kurallarini uygular"
                ucRapor  = component "RaporUretUseCase" "Raporu Builder ile kurar"
                ucDuzelt = component "KategoriDuzeltUseCase" "Command ve geri alma"
                domain   = component "Alan Modeli" "Islem, Kategori, Butce, Tutar"
                spec     = component "Butce Kural Motoru" "Specification bilesimleri"
                komut    = component "KomutGecmisi" "Geri alma yigini"
                pSinif   = component "SiniflandiriciPort" "Arayuz" "Port"
                pEkstre  = component "EkstreOkuyucuPort" "Arayuz" "Port"
                pDepo    = component "IslemDeposuPort" "Arayuz" "Port"
                pRapor   = component "RaporYayinlayiciPort" "Arayuz" "Port"
            }

            ekstreAd = container "Ekstre Okuyucu Adaptorleri" "CSV, PDF, banka bicimleri" "Python, pdfplumber" {
                csvAd  = component "CsvEkstreAdaptoru" "Genel CSV"
                pdfAd  = component "PdfEkstreAdaptoru" "PDF tablosu"
                bankaA = component "BankaACsvAdaptoru" "Banka A kolon eslemesi"
            }

            sinifAd = container "Siniflandirici Adaptorleri" "Kural ve LLM" "Python, httpx" {
                maske      = component "MaskeleyenSiniflandirici" "Decorator - en disda"
                onbellek   = component "OnbellekliSiniflandirici" "Decorator"
                zincir     = component "SiniflandiriciZinciri" "Chain of Responsibility"
                kural      = component "KuralTabanliSiniflandirici" "Anahtar kelime"
                llmAd      = component "LlmSiniflandirici" "Adapter"
                varsayilan = component "VarsayilanSiniflandirici" "Yakalayici halka"
            }

            depo    = container "Kalicilik Adaptoru" "Repository gerceklemesi" "Python, sqlite3"
            raporAd = container "Rapor Cikti Adaptoru" "Markdown ve konsol" "Python"
            db      = container "Yerel Veritabani" "Islemler, butce, ekstre karmalari" "SQLite" "VeriDeposu"
            ayar    = container "Yapilandirma Dosyalari" "Kural, limit, istem" "YAML" "VeriDeposu"
        }

        # --- Iliskiler: her birinde NEDEN ve NASIL bilgisi var ---
        kullanici -> cli      "Butce tanimlar, kategori duzeltir" "terminal"
        banka     -> izleyici "Ekstre izlenen klasore dusurulur" "dosya sistemi"
        izleyici  -> kanal    "EkstreBulundu olayini yayinlar" "surec ici"
        kanal     -> cekirdek "Hat adimlarini tetikler" "surec ici"
        cli       -> cekirdek "Use-case cagirir" "metot cagrisi"
        cekirdek  -> ekstreAd "EkstreOkuyucu portu uzerinden okur"
        cekirdek  -> sinifAd  "Siniflandirici portu uzerinden siniflandirir"
        cekirdek  -> depo     "Repository portu uzerinden saklar"
        cekirdek  -> raporAd  "RaporYayinlayici portu uzerinden yayinlar"
        depo      -> db       "Okur ve yazar" "SQL"
        sinifAd   -> llm      "MASKELENMIS aciklamayi gonderir" "HTTPS"
        raporAd   -> kullanici "Raporu sunar" "Markdown ve konsol"

        ucSinif -> pSinif  "SADECE port uzerinden"
        ucIce   -> pEkstre
        ucIce   -> pDepo
        ucButce -> spec
        ucRapor -> pRapor
        pSinif  -> sinifAd "gerceklenir"
        pEkstre -> ekstreAd "gerceklenir"
        pDepo   -> depo    "gerceklenir"
    }

    views {
        systemContext ajan "C1-Baglam" { include * autolayout tb }
        container     ajan "C2-Konteyner" { include * autolayout tb }
        component     cekirdek "C3-Cekirdek" { include * autolayout tb }
        component     sinifAd  "C3-Siniflandirici" { include * autolayout tb }
        component     ekstreAd "C3-EkstreOkuyucu" { include * autolayout tb }

        styles {
            element "Person"      { shape Person background #1168bd color #ffffff }
            element "Dis"         { background #999999 color #ffffff }
            element "VeriDeposu"  { shape Cylinder background #2d7dd2 color #ffffff }
            element "Port"        { background #f4a259 color #1a1a1a }
        }
    }
}
```

---

## 5.3 4+1 Görünümleri

Hocanın h12'deki tanımları birebir kullanılıyor. Beş görünüm, beş farklı okur, beş farklı UML diyagram türü.

| Görünüm | Soru | UML diyagramı | Kim bakar? | Dosya |
|---|---|---|---|---|
| **Mantıksal** (Logical) | *Hangi kavramlar var?* | Sınıf diyagramı | Analist, tasarımcı | `docs/views/01-mantiksal.md` |
| **Süreç** (Process) | *Çalışırken ne oluyor?* | Sıra (sequence) diyagramı | Performans ve entegrasyon sorumlusu | `docs/views/02-surec.md` |
| **Geliştirme** (Development) | *Kod nasıl bölünmüş?* | Paket / bileşen diyagramı | Geliştirici, takım lideri | `docs/views/03-gelistirme.md` |
| **Fiziksel** (Physical) | *Hangi makinede çalışıyor?* | Dağıtım (deployment) diyagramı | Sistem yöneticisi | `docs/views/04-fiziksel.md` |
| **+1 Senaryolar** | *Dördünü birbirine bağlar* | Kullanım durumu (use case) diyagramı | Herkes | `docs/views/05-senaryolar.md` |

---

### 5.3.1 Mantıksal Görünüm — Sınıf Diyagramı

**Ne anlatıyor:** Sistemin kavramları (alan modeli), portlar ve bunların iki gerçeklemesi, kullanılan tasarım kalıplarının sınıf düzeyindeki yapısı.

**Kapsam sınırı (h4/h5, "mimari bir soyutlamadır"):** Yalnızca port arayüzleri, alan nesneleri ve kalıp rolleri gösterilir. CSV ayrıştırıcının iç metotları, regex'ler ve yardımcı fonksiyonlar diyagrama **girmez**.

```mermaid
classDiagram
    direction TB

    class Islem {
        <<entity>>
        -islemId: str
        -tarih: date
        -tutarKurus: int
        -hamAciklama: str
        -kategori: Kategori
        -ekstreKarmasi: str
        +maskeliAciklama() str
        +kategoriAta(k: Kategori) void
        +kategorisiVarMi() bool
    }

    class Kategori {
        <<entity>>
        -ad: str
        -ustKategori: Kategori
        +tamYol() str
    }

    class Ekstre {
        <<entity>>
        -dosyaYolu: str
        -banka: str
        -karma: str
        +karmaHesapla() str
    }

    class Butce {
        <<entity>>
        -donem: str
        -kategori: Kategori
        -limitKurus: int
    }

    class KategoriTahmini {
        <<value object>>
        -kategori: Kategori
        -guvenSkoru: float
        -kaynak: str
        +eminMi(esik: float) bool
    }

    class SiniflandiriciPort {
        <<interface>>
        +siniflandir(islem: Islem) KategoriTahmini
    }

    class EkstreOkuyucuPort {
        <<interface>>
        +destekliyorMu(dosya: str) bool
        +islemleriOku(dosya: str) Iterable
    }

    class IslemDeposuPort {
        <<interface>>
        +kaydet(islem: Islem) void
        +bul(spec: ButceKurali) Iterable
        +ekstreIslendiMi(karma: str) bool
        +ekstreyiIsaretle(karma: str) void
    }

    class RaporYayinlayiciPort {
        <<interface>>
        +yayinla(rapor: ButceRaporu) void
    }

    class KuralTabanliSiniflandirici {
        +siniflandir(islem: Islem) KategoriTahmini
    }

    class LlmSiniflandirici {
        -istemMetni: str
        -llmZamanAsimiMs: int
        +siniflandir(islem: Islem) KategoriTahmini
    }

    class MaskeleyenSiniflandirici {
        <<decorator>>
        -ic: SiniflandiriciPort
        +siniflandir(islem: Islem) KategoriTahmini
    }

    class SqliteIslemDeposu {
        +kaydet(islem: Islem) void
        +bul(spec: ButceKurali) Iterable
    }

    class BellekIslemDeposu {
        +kaydet(islem: Islem) void
        +bul(spec: ButceKurali) Iterable
    }

    class CsvEkstreAdaptoru {
        +destekliyorMu(dosya: str) bool
        +islemleriOku(dosya: str) Iterable
    }

    class PdfEkstreAdaptoru {
        +destekliyorMu(dosya: str) bool
        +islemleriOku(dosya: str) Iterable
    }

    class ButceKurali {
        <<interface>>
        +saglaniyorMu(islem: Islem) bool
    }

    class KategoriLimitiKurali {
        +saglaniyorMu(islem: Islem) bool
    }

    class VeKurali {
        <<composite>>
        -sol: ButceKurali
        -sag: ButceKurali
        +saglaniyorMu(islem: Islem) bool
    }

    class Komut {
        <<interface>>
        +calistir() void
        +geriAl() void
    }

    class KategoriDuzeltKomutu {
        -eskiKategori: Kategori
        -yeniKategori: Kategori
        +calistir() void
        +geriAl() void
    }

    class KomutGecmisi {
        -yigin: Deque
        +yurut(k: Komut) void
        +geriAl() void
    }

    class IslemleriSiniflandirUseCase {
        -siniflandirici: SiniflandiriciPort
        -depo: IslemDeposuPort
        +calistir(donem: str) void
    }

    SiniflandiriciPort <|.. KuralTabanliSiniflandirici
    SiniflandiriciPort <|.. LlmSiniflandirici
    SiniflandiriciPort <|.. MaskeleyenSiniflandirici
    MaskeleyenSiniflandirici o-- SiniflandiriciPort : sarar

    IslemDeposuPort <|.. SqliteIslemDeposu
    IslemDeposuPort <|.. BellekIslemDeposu
    EkstreOkuyucuPort <|.. CsvEkstreAdaptoru
    EkstreOkuyucuPort <|.. PdfEkstreAdaptoru

    ButceKurali <|.. KategoriLimitiKurali
    ButceKurali <|.. VeKurali
    VeKurali o-- ButceKurali : birlestirir

    Komut <|.. KategoriDuzeltKomutu
    KomutGecmisi o-- Komut : tutar

    IslemleriSiniflandirUseCase --> SiniflandiriciPort : 1
    IslemleriSiniflandirUseCase --> IslemDeposuPort : 1

    Islem --> Kategori : 1
    Islem --> Ekstre : ait olduğu
    Butce --> Kategori : 1
    KategoriTahmini --> Kategori : 1
    Kategori o-- Kategori : alt kategoriler
```

**Diyagramdan okunacak üç şey:**

1. `IslemleriSiniflandirUseCase` → yalnızca **port** sınıflarına ok çizer (DIP, İsteri 1).
2. `SiniflandiriciPort`'un üç gerçeklemesi var; üçü de **aynı sözleşme testini** geçer (LSP, h2/h3).
3. `VeKurali` hem `ButceKurali`'nı gerçekler hem içinde tutar → Composite (h10) ile Specification (İsteri 2) aynı yapıda buluşur.

---

### 5.3.2 Süreç Görünümü — Sıra Diyagramı (TAM)

**Ne anlatıyor:** *"Ekstre dosyası klasöre düşüyor → bütçe aşım raporu üretiliyor"* senaryosunun uçtan uca çalışma zamanı akışı. İdempotentlik denetimi, maskeleme, Chain of Responsibility devri ve asenkron rapor üretimi bu diyagramda görünür.

**h4/h5 kuralı:** *"Sıra diyagramlarında dallanma veya karar sözdizimi öngörülmemiştir; her zaman bir sürecin tek bir varyantı gösterilir."* Mermaid `alt/opt` bloklarını destekler; yine de ana akışı **tek** diyagramda, yinelenen ekstre varyantını **ayrı** diyagramda (§5.3.2.2) gösteriyoruz.

#### 5.3.2.1 Ana akış — yeni ekstre, bütçe aşımı var

```mermaid
sequenceDiagram
    autonumber
    actor K as Kullanici
    participant FW as Dosya Izleyici
    participant OK as Olay Kanali
    participant UI as EkstreIceAktarUseCase
    participant EA as CsvEkstreAdaptoru
    participant DP as SqliteIslemDeposu
    participant US as IslemleriSiniflandirUseCase
    participant MS as MaskeleyenSiniflandirici
    participant ZN as SiniflandiriciZinciri
    participant KT as KuralTabanliSiniflandirici
    participant LL as LlmSiniflandirici
    participant API as LLM Saglayicisi
    participant UB as ButceKontrolUseCase
    participant UR as RaporUretUseCase
    participant RA as Rapor Cikti Adaptoru

    K->>FW: ekstre-2026-11.csv dosyasini izlenen klasore kopyalar
    activate FW
    Note over FW: Dosya yazimi bitene kadar bekle<br/>reaktif debounce - yarim dosya islenmez
    FW-)OK: yayinla EkstreBulundu
    deactivate FW

    OK-)UI: EkstreBulundu olayini ilet
    activate UI

    UI->>UI: karma = SHA256 dosya icerigi
    UI->>DP: ekstreIslendiMi karma
    activate DP
    DP-->>UI: false - yeni ekstre
    deactivate DP

    UI->>EA: destekliyorMu ekstre-2026-11.csv
    activate EA
    EA-->>UI: true
    UI->>EA: islemleriOku dosya
    EA-->>UI: 142 HamIslem akisi - Iterator
    deactivate EA

    UI->>UI: HamIslem kayitlarini Islem alan nesnesine donustur
    UI->>DP: kaydet 142 islem - kategori bos
    activate DP
    DP-->>UI: tamam
    UI->>DP: ekstreyiIsaretle karma
    DP-->>UI: tamam
    deactivate DP

    UI-)OK: yayinla IslemlerIceAktarildi - 142 adet
    deactivate UI

    OK-)US: IslemlerIceAktarildi olayini ilet
    activate US
    US->>DP: bul kategorisi olmayan islemler
    activate DP
    DP-->>US: 142 islem
    deactivate DP

    loop Her islem icin
        US->>MS: siniflandir islem
        activate MS
        MS->>MS: IBAN, kart no, ad-soyad alanlarini maskele
        MS->>ZN: siniflandir maskelenmis islem
        activate ZN

        ZN->>KT: siniflandir
        activate KT
        KT-->>ZN: eslesme yok - devret
        deactivate KT

        ZN->>LL: siniflandir
        activate LL
        LL->>API: POST sınıflandırma istegi - maskelenmis aciklama
        activate API
        API-->>LL: kategori ve guven skoru
        deactivate API
        LL-->>ZN: KategoriTahmini market 0.92
        deactivate LL

        ZN-->>MS: KategoriTahmini
        deactivate ZN
        MS-->>US: KategoriTahmini
        deactivate MS

        US->>DP: kaydet islem kategorisiyle
    end

    US-)OK: yayinla IslemlerSiniflandirildi
    deactivate US

    OK-)UB: IslemlerSiniflandirildi olayini ilet
    activate UB
    UB->>DP: bul 2026-11 donemi islemleri
    activate DP
    DP-->>UB: donem islemleri
    deactivate DP
    UB->>UB: ButceKurali.saglaniyorMu her kural icin - Specification
    Note over UB: market kategorisi limiti 5000 TL<br/>gerceklesen 6340 TL - ASIM VAR
    UB-)OK: yayinla ButceAsildi - market, 6340, 5000
    deactivate UB

    OK-)UR: ButceAsildi olayini ilet
    activate UR
    UR->>DP: bul asim detayi icin islemler
    activate DP
    DP-->>UR: market kategorisindeki 38 islem
    deactivate DP
    UR->>UR: ButceRaporuBuilder ile raporu kur - immutable
    UR->>RA: yayinla rapor
    activate RA
    RA->>RA: Markdown bicimlendir
    RA-->>K: raporlar/2026-11-butce-asimi.md yazildi + konsol uyarisi
    deactivate RA
    deactivate UR
```

**Diyagramdan okunacak dört mimari karar:**

| Adım | Hangi isteri / kalıbı kanıtlıyor? |
|---|---|
| `ekstreIslendiMi karma` → `ekstreyiIsaretle karma` | İsteri 3 — idempotent içe aktarma |
| `MaskeleyenSiniflandirici` LLM'den **önce** çağrılıyor | İsteri 4 — gizlilik; maskeleme en dıştaki halka |
| `SiniflandiriciZinciri` kural → LLM → varsayılan | Chain of Responsibility (h8/h9) |
| Olay okları (`-)`) asenkron, use-case'ler birbirini **tanımıyor** | İsteri 3 — adımlar ayrı; Event-Driven (h11) |

#### 5.3.2.2 Varyant akışı — aynı ekstre ikinci kez (idempotentlik)

```mermaid
sequenceDiagram
    autonumber
    actor K as Kullanici
    participant FW as Dosya Izleyici
    participant OK as Olay Kanali
    participant UI as EkstreIceAktarUseCase
    participant DP as SqliteIslemDeposu

    K->>FW: ayni ekstre-2026-11.csv dosyasini tekrar kopyalar
    FW-)OK: yayinla EkstreBulundu
    OK-)UI: EkstreBulundu olayini ilet
    activate UI
    UI->>UI: karma = SHA256 dosya icerigi
    UI->>DP: ekstreIslendiMi karma
    activate DP
    DP-->>UI: true - bu ekstre daha once islendi
    deactivate DP
    Note over UI: Hicbir islem olusturulmaz,<br/>hicbir siniflandirma yapilmaz,<br/>hicbir olay yayinlanmaz.<br/>Toplam islem sayisi degismez.
    UI->>UI: logla "Yinelenen ekstre atlandi: ekstre-2026-11.csv"
    deactivate UI
```

---

### 5.3.3 Geliştirme Görünümü — Paket / Bileşen Diyagramı

**Ne anlatıyor:** Kodun fiziksel klasör ve paket yapısı ile paketler arasındaki bağımlılık yönü. Bu diyagram **Clean Architecture bağımlılık kuralının görsel kanıtıdır**: tüm oklar içeri doğru bakar, `domain` paketine giden ok vardır ama ondan çıkan ok yoktur.

> h12: *"Ok almayan paket özgürdür — kimseye bağlı değilse tek başına değişir."* Bizde ok **çıkarmayan** paket `domain`'dir; bu, çekirdeğin özgürlüğünün kanıtıdır.

```mermaid
flowchart TB
    subgraph ic["finans_ajani/ — uygulama kaynak kodu"]
        direction TB

        subgraph dom["finans_ajani.domain"]
            dom_i["islem.py · kategori.py<br/>ekstre.py · butce.py · tutar.py<br/>Hiçbir dış kütüphane import etmez"]
        end

        subgraph app["finans_ajani.application"]
            app_p["ports/<br/>siniflandirici_port.py<br/>ekstre_okuyucu_port.py<br/>islem_deposu_port.py<br/>rapor_yayinlayici_port.py"]
            app_u["usecases/<br/>ekstre_ice_aktar.py<br/>islemleri_siniflandir.py<br/>butce_kontrol.py<br/>rapor_uret.py<br/>kategori_duzelt.py"]
            app_s["specification/<br/>butce_kurali.py · bilesik_kurallar.py"]
            app_c["commands/<br/>komut.py · komut_gecmisi.py"]
        end

        subgraph inf["finans_ajani.infrastructure"]
            inf_e["ekstre/<br/>csv_adaptoru.py · pdf_adaptoru.py<br/>banka_a_adaptoru.py"]
            inf_s["siniflandirici/<br/>kural_tabanli.py · llm_siniflandirici.py<br/>maskeleyen.py · onbellekli.py · zincir.py"]
            inf_d["depo/<br/>sqlite_islem_deposu.py<br/>bellek_islem_deposu.py"]
            inf_r["rapor/<br/>markdown_yayinlayici.py · konsol_yayinlayici.py"]
            inf_w["izleyici/<br/>watchdog_izleyici.py"]
        end

        subgraph arayuz["finans_ajani.interface"]
            arayuz_c["cli.py · komut_ayristirici.py"]
        end

        subgraph ortak["finans_ajani.ortak"]
            ortak_o["olay_kanali.py · olaylar.py<br/>yapilandirma.py · loglama.py"]
        end

        kok["kurulum.py<br/>Composition Root<br/>Tüm bağımlılıkları burada bağlar;<br/>tek 'new' yığını"]
    end

    subgraph test["tests/ — test paketi"]
        t1["sozlesme/<br/>test_siniflandirici_sozlesmesi.py<br/>İKİ gerçeklemeye de uygulanır"]
        t2["birim/ · entegrasyon/"]
        t3["mimari/<br/>test_bagimlilik_yonu.py<br/>domain ve application<br/>infrastructure import ETMEZ"]
        t4["dogruluk/<br/>test_etiketli_veri_karsilastirma.py"]
    end

    app_u -.->|"kullanır"| dom_i
    app_u -.->|"kullanır"| app_p
    app_u -.->|"kullanır"| app_s
    app_u -.->|"kullanır"| app_c
    app_s -.->|"kullanır"| dom_i
    app_c -.->|"kullanır"| dom_i
    app_p -.->|"kullanır"| dom_i

    inf_e -.->|"gerçekler"| app_p
    inf_s -.->|"gerçekler"| app_p
    inf_d -.->|"gerçekler"| app_p
    inf_r -.->|"gerçekler"| app_p
    inf_w -.->|"olay yayınlar"| ortak_o

    arayuz_c -.->|"çağırır"| app_u
    kok -.->|"bağlar"| inf_e
    kok -.->|"bağlar"| inf_s
    kok -.->|"bağlar"| inf_d
    kok -.->|"bağlar"| arayuz_c

    t1 -.->|"test eder"| inf_s
    t3 -.->|"denetler"| app_u
    t4 -.->|"ölçer"| inf_s

    classDef domain fill:#f9c74f,stroke:#b58900,color:#1a1a1a
    classDef uygulama fill:#90be6d,stroke:#43711f,color:#1a1a1a
    classDef altyapi fill:#577590,stroke:#2d3e50,color:#ffffff
    classDef arayuzS fill:#f8961e,stroke:#b5702b,color:#1a1a1a
    classDef testS fill:#d9d9d9,stroke:#8a8a8a,color:#1a1a1a
    class dom_i domain
    class app_p,app_u,app_s,app_c uygulama
    class inf_e,inf_s,inf_d,inf_r,inf_w altyapi
    class arayuz_c,kok arayuzS
    class t1,t2,t3,t4 testS
```

**Bağımlılık kuralı tablosu (CI tarafından `test_bagimlilik_yonu.py` ile denetlenir):**

| Paket | Import edebileceği paketler | Import ETMESİ YASAK |
|---|---|---|
| `domain` | *(yok — standart kütüphane hariç)* | `application`, `infrastructure`, `interface`, üçüncü taraf kütüphaneler |
| `application` | `domain`, `ortak` | `infrastructure`, `interface` |
| `infrastructure` | `domain`, `application.ports`, `ortak` | `application.usecases`, `interface` |
| `interface` | `application`, `domain` | `infrastructure` *(adaptörleri `kurulum.py` enjekte eder)* |
| `kurulum.py` | hepsi | — *(Composition Root istisnası)* |

> **Drift/Erosion savunması (h1):** Tasarlanan mimari (P) "use-case katmanı yalnızca port arayüzlerine bağlıdır" der. Bu kuralın gerçekte inşa edilen mimaride (D) de geçerli olduğunu **otomatik test** kanıtlar. Hocanın *"Belgelenmemiş mimari sessizce erozyona uğrar"* uyarısına verilen somut cevap budur.

---

### 5.3.4 Fiziksel Görünüm — Dağıtım Diyagramı

**Ne anlatıyor:** Yazılımın hangi donanım/çalışma ortamına yerleştiği ve ağ sınırının nerede olduğu. h12: *"Zayıf nokta burada görünür — bir kutu çökerse kimler etkilenir?"*

```mermaid
flowchart TB
    subgraph pc["Kullanıcının Bilgisayarı — Windows 11 / Linux"]
        direction TB

        subgraph os["İşletim Sistemi Dosya Sistemi"]
            klasor[("İzlenen Klasör<br/>~/finans/ekstreler/<br/>CSV ve PDF dosyaları")]
            dbf[("finans.db<br/>SQLite dosyası<br/>İşlemler, bütçeler,<br/>ekstre karmaları, komut geçmişi")]
            cfg[("config/<br/>kategori-kurallari.yaml<br/>butce-limitleri.yaml<br/>banka-kolon-eslemeleri.yaml<br/>llm-istem.md")]
            rap[("raporlar/<br/>2026-11-butce-asimi.md")]
        end

        subgraph runtime["Python 3.12 Çalışma Zamanı — tek süreç"]
            proc["<b>finans-ajani</b><br/>Execution Environment<br/>Dosya izleyici + uygulama çekirdeği<br/>+ tüm adaptörler tek süreçte<br/>Teknoloji: Python 3.12, watchdog, httpx"]
        end

        term["Terminal<br/>Kullanıcı komutları ve konsol uyarıları"]
    end

    subgraph bulut["Dış Ağ — İnternet"]
        apiS["<b>LLM Sağlayıcısı API</b><br/>Software System · dış<br/>Teknoloji: HTTPS REST<br/>API anahtarı ortam değişkeninden okunur"]
    end

    klasor -->|"dosya olayı · inotify / ReadDirectoryChangesW"| proc
    proc -->|"okur ve yazar · sqlite3, yerel dosya"| dbf
    proc -->|"okur · YAML"| cfg
    proc -->|"yazar · Markdown"| rap
    term -->|"komut · stdin"| proc
    proc -->|"uyarı · stdout"| term
    proc -.->|"TLS 1.3 üzerinden maskelenmiş istek · AĞ SINIRI"| apiS

    classDef ic fill:#1168bd,stroke:#0b4884,color:#ffffff
    classDef veri fill:#2d7dd2,stroke:#0b4884,color:#ffffff
    classDef dis fill:#999999,stroke:#6b6b6b,color:#ffffff
    class proc,term ic
    class klasor,dbf,cfg,rap veri
    class apiS dis
```

**Zayıf nokta analizi (bu diyagramın asıl amacı):**

| Çöken / erişilemeyen öğe | Kim etkilenir? | Sistem ne yapar? |
|---|---|---|
| **LLM Sağlayıcısı API** | Yalnızca sınıflandırma kalitesi | Chain of Responsibility zinciri kural tabanlı halkaya düşer; hat durmaz, işlemler `Diger` kategorisiyle kaydedilir ve işaretlenir |
| **İnternet bağlantısı** | Aynı | Aynı — sistem **çevrimdışı çalışabilir** |
| `finans.db` dosyası | Tüm sistem | İçe aktarma durur; kullanıcıya açık hata mesajı |
| İzlenen klasör silinirse | Dosya izleyici | İzleyici yeniden kurulur, elle içe aktarma CLI'dan yapılabilir |
| `config/` dosyaları bozuksa | Sınıflandırma ve bütçe | Başlangıçta şema doğrulaması yapılır, hatalı yapılandırmada uygulama başlamaz (hızlı başarısızlık) |

**Güvenlik notu (ağ sınırı):** Tek ağ sınırını geçen veri, `MaskeleyenSiniflandirici`'den geçmiş işlem açıklamasıdır. API anahtarı **koda gömülmez**, `FINANS_AJANI_LLM_API_KEY` ortam değişkeninden okunur (h12'nin *"Sunucu adresi ve şifre kodun içinde açıkça yazıyor"* karşı-örneğine verilen cevap).

---

### 5.3.5 +1 Senaryolar — Use Case Diyagramı ve İki Ayrıntılı Senaryo

**h4/h5 uyarısı:** *"Use case diyagramları etkileşimlerin hangi sırayla yapılacağı gibi ayrıntılar İÇERMEZ; metinsel betimlemeyle tamamlanmalıdır."* Bu yüzden diyagramın ardından iki senaryo metni geliyor.

```mermaid
flowchart LR
    kullanici(["Kullanıcı"])
    izleyiciAktor(["Dosya İzleyici<br/>zaman / olay aktörü"])
    llmAktor(["LLM Sağlayıcısı<br/>dış sistem aktörü"])

    subgraph sistem["Kişisel Finans Otomasyon Ajanı"]
        uc1("Ekstre içe aktar")
        uc2("İşlemleri kategorilendir")
        uc3("Kategoriyi düzelt")
        uc4("Düzeltmeyi geri al")
        uc5("Bütçe kuralı tanımla")
        uc6("Bütçe aşım raporu al")
        uc7("Aylık özet raporu al")
        uc8("Sınıflandırıcı doğruluğunu ölç")
    end

    izleyiciAktor --- uc1
    kullanici --- uc1
    kullanici --- uc3
    kullanici --- uc4
    kullanici --- uc5
    kullanici --- uc6
    kullanici --- uc7
    kullanici --- uc8
    uc2 --- llmAktor

    uc1 -.->|"«include»"| uc2
    uc2 -.->|"«include»"| uc6
    uc4 -.->|"«extend»"| uc3

    classDef aktor fill:#ffffff,stroke:#333333,color:#1a1a1a
    classDef uc fill:#cfe8ff,stroke:#1168bd,color:#1a1a1a
    class kullanici,izleyiciAktor,llmAktor aktor
    class uc1,uc2,uc3,uc4,uc5,uc6,uc7,uc8 uc
```

> **Notasyon notu:** Mermaid'in yerleşik bir use-case diyagram türü yoktur. Yukarıdaki diyagram, UML use-case notasyonunu `flowchart` ile taklit eder: **yuvarlak uçlu kutular aktörler** (UML çöp adamı yerine), **oval kutular kullanım durumları**, **kesikli oklar `«include»` / `«extend»` ilişkileri**. Bu sapma lejantta belirtilmiştir (h6: *"kendi öğelerinizi yaratıyorsanız lejant oluşturmalısınız"*).

---

#### Senaryo 1 — "Ay sonu ekstresi düşüyor, market bütçesi aşılıyor"

| Alan | İçerik |
|---|---|
| **Ad** | S-01 — Otomatik içe aktarma ve bütçe aşım raporu |
| **Birincil aktör** | Dosya İzleyici (olay aktörü) |
| **İkincil aktörler** | Kullanıcı, LLM Sağlayıcısı |
| **Ön koşul** | Ajan çalışıyor; izlenen klasör tanımlı; `market` kategorisi için 2026-11 dönemine 5.000 TL limit tanımlı |
| **Tetikleyici** | Kullanıcı bankadan indirdiği `ekstre-2026-11.csv` dosyasını izlenen klasöre kopyalar |

**Ana akış:**

1. Dosya İzleyici dosyayı algılar ve yazımın bitmesini bekler *(reaktif debounce — yarım yazılmış dosya işlenmez, h1 reaktif programlama)*.
2. İzleyici `EkstreBulundu` olayını yayınlar; **kimin dinlediğini bilmez** (Observer, h8/h9).
3. `EkstreIceAktarUseCase` olayı alır, dosyanın SHA-256 karmasını hesaplar ve `ekstreIslendiMi` sorgusunu yapar → `false`.
4. Use-case, `EkstreOkuyucuPort` üzerinden uygun adaptörü bulur (`CsvEkstreAdaptoru.destekliyorMu` → `true`) ve 142 ham işlemi **akış halinde** okur (Iterator — dosyanın tamamı belleğe alınmaz).
5. Ham işlemler `Islem` alan nesnelerine dönüştürülür ve kategorisiz olarak kaydedilir; ekstre karması işlenmiş olarak işaretlenir.
6. `IslemlerIceAktarildi` olayı yayınlanır.
7. `IslemleriSiniflandirUseCase` kategorisiz işlemleri çeker ve her biri için `SiniflandiriciPort.siniflandir` çağırır. Use-case **hangi sınıflandırıcının takılı olduğunu bilmez** (DIP, İsteri 1).
8. `MaskeleyenSiniflandirici` IBAN, kart numarası ve ad-soyad alanlarını maskeler, sonra sarmaladığı nesneye devreder.
9. `OnbellekliSiniflandirici` maskelenmiş açıklama için daha önce tahmin var mı diye bakar; yoksa devreder.
10. `SiniflandiriciZinciri` önce `KuralTabanliSiniflandirici`'ya sorar; eşleşme yoksa `LlmSiniflandirici`'ya devreder; o da `guvenSkoru < 0.6` döndürürse `VarsayilanSiniflandirici` `Diger` kategorisini verir *(istek asla sahipsiz kalmaz — h8/h9 Chain "DİKKAT ET" maddesine karşı önlem)*.
11. Sonuçlar kaydedilir; `IslemlerSiniflandirildi` olayı yayınlanır.
12. `ButceKontrolUseCase` dönem işlemlerini çeker ve tüm `ButceKurali` nesnelerini `saglaniyorMu` döngüsüyle değerlendirir *(Specification + çok biçimlilik; yeni kural eklenince döngüye dokunulmaz)*.
13. `market` kategorisinde 6.340 TL / 5.000 TL aşım bulunur → `ButceAsildi` olayı yayınlanır.
14. `RaporUretUseCase` raporu `ButceRaporuBuilder` ile kurar *(zorunlu alanlar kurucuda, isteğe bağlı alanlar zincirleme metotlarda; sonuç immutable)*.
15. `MarkdownYayinlayici` raporu `raporlar/2026-11-butce-asimi.md` dosyasına yazar ve konsola tek satırlık uyarı basar.

**Alternatif akışlar:**

| Kod | Koşul | Davranış |
|---|---|---|
| A1 | Adım 3'te karma zaten kayıtlı | Hiçbir işlem oluşturulmaz, hiçbir olay yayınlanmaz, log'a "Yinelenen ekstre atlandı" yazılır *(İsteri 3)* |
| A2 | Adım 4'te hiçbir adaptör `destekliyorMu` → `true` demezse | `DesteklenmeyenEkstreBicimi` hatası; dosya `ekstreler/hatali/` klasörüne taşınır; kullanıcıya hangi biçimlerin desteklendiği bildirilir |
| A3 | Adım 10'da LLM API'si erişilemiyorsa | Zincir `VarsayilanSiniflandirici`'ya düşer; işlemler `Diger` + `kaynak="llm_erisilemedi"` ile işaretlenir; hat durmaz |
| A4 | Adım 13'te hiçbir kural aşım bulmazsa | `ButceAsildi` yayınlanmaz; rapor üretilmez; akış sessizce biter |

**Son koşul:** 142 işlem kalıcı; ekstre karması kayıtlı; aşım raporu diskte; kullanıcı konsolda uyarılmış.

**Hangi kalite niteliğini sınıyor?** Doğruluk (İsteri 4), idempotentlik (İsteri 3), gizlilik (İsteri 4), kararlılık (A3 — LLM çöktüğünde geri düşme).

---

#### Senaryo 2 — "Yanlış kategoriyi düzelt, sonra fikrini değiştir"

| Alan | İçerik |
|---|---|
| **Ad** | S-02 — Kategori düzeltme ve geri alma |
| **Birincil aktör** | Kullanıcı |
| **Ön koşul** | En az bir işlem sınıflandırılmış durumda |
| **Tetikleyici** | Kullanıcı raporu okurken `A101 ...` açıklamalı işlemin `eglence` yerine `market` olması gerektiğini fark eder |

**Ana akış:**

1. Kullanıcı CLI'da `finans-ajani kategori-duzelt --islem TX-2026-11-0077 --kategori market` komutunu çalıştırır.
2. `cli.py` komutu ayrıştırır ve `KategoriDuzeltUseCase.calistir` çağırır. **CLI'da hiçbir iş kuralı yoktur.**
3. Use-case ilgili işlemi `IslemDeposuPort` üzerinden çeker ve **eski kategoriyi okur** (`eglence`).
4. Use-case bir `KategoriDuzeltKomutu(islemId, eskiKategori=eglence, yeniKategori=market)` nesnesi oluşturur.
5. Komut `KomutGecmisi.yurut(komut)` ile yürütülür: `komut.calistir()` çağrılır ve komut geçmiş yığınına itilir.
6. `calistir()` işlemin kategorisini `market` yapar ve depoya kaydeder. **Yalnızca durum değiştirir, hiçbir şey döndürmez** (Command Query Separation, h2/h3).
7. Komut ayrıca kalıcı komut geçmişi tablosuna yazılır — uygulama kapanıp açılsa bile geri alınabilir.
8. CLI "İşlem TX-2026-11-0077 kategorisi `market` olarak güncellendi. Geri almak için: `finans-ajani geri-al`" mesajını basar.
9. Kullanıcı fikrini değiştirir ve `finans-ajani geri-al` komutunu çalıştırır.
10. `KomutGecmisi.geriAl()` yığının tepesindeki komutu çeker ve `komut.geriAl()` çağırır.
11. `geriAl()` işlemin kategorisini `eglence`'ye geri yazar ve kaydeder.
12. CLI "Son düzeltme geri alındı: TX-2026-11-0077 → `eglence`" mesajını basar.

**Alternatif akışlar:**

| Kod | Koşul | Davranış |
|---|---|---|
| B1 | Adım 3'te işlem bulunamazsa | `IslemBulunamadi` hatası; komut oluşturulmaz, yığın değişmez |
| B2 | Adım 1'de verilen kategori tanımlı değilse | `GecersizKategori` hatası; `config/kategori-kurallari.yaml` içindeki geçerli kategoriler listelenir |
| B3 | Adım 10'da geçmiş yığını boşsa | "Geri alınacak işlem yok" bilgisi; hata değil |
| B4 | Kullanıcı önce toplu düzeltme yaptıysa (`MakroKomut`) | `geriAl()` alt komutları **ters sırada** geri alır; toplu düzeltme tek adımda geri döner |

**Son koşul:** İşlemin kategorisi düzeltme öncesi haline dönmüş; komut geçmişinde kayıt tutuluyor.

**Hangi kalite niteliğini sınıyor?** Değiştirilebilirlik, kullanıcı hatasından kurtarılabilirlik; Command kalıbının (İsteri 2) gerçek karşılığı.

---

### 5.3.6 Görünüm tutarlılık kontrolü

h12 ölçütü: *"Bir senaryoyu dört çizimde de izleyebiliyorsanız görünümler birbiriyle tutarlıdır."*

**S-01 senaryosunun dört görünümde izlenişi** (`docs/views/senaryo-izleme.md`):

| Görünüm | S-01 bu görünümde nasıl görünür? |
|---|---|
| **Mantıksal** | `Ekstre` → `Islem` → `Kategori` → `Butce` sınıfları ve `SiniflandiriciPort`, `IslemDeposuPort`, `ButceKurali` arayüzleri kullanılır |
| **Geliştirme** | `infrastructure.izleyici` → `ortak.olay_kanali` → `application.usecases` → `infrastructure.ekstre` / `infrastructure.siniflandirici` / `infrastructure.depo` → `infrastructure.rapor` paketleri sırayla çalışır |
| **Süreç** | §5.3.2.1'deki sıra diyagramının tamamı; asenkron olay okları ve senkron port çağrıları ayrışır |
| **Fiziksel** | İzlenen Klasör → `finans-ajani` süreci → `finans.db` ve `config/`; tek ağ çağrısı → LLM Sağlayıcısı; çıktı → `raporlar/` |

**C4 ↔ 4+1 ↔ arc42 eşleme tablosu** (üç çerçeveyi birbirine bağlar, tekrardan kaçınmak için — h4/h5 Kural 2):

| Konu | C4 düzeyi | 4+1 görünümü | arc42 bölümü |
|---|---|---|---|
| Sistem sınırı ve dış aktörler | C1 Context | +1 Senaryolar | 3 — Bağlam ve Kapsam |
| Konteynerler ve teknoloji kararları | C2 Container | Geliştirme + Fiziksel | 4, 5, 7 |
| Bileşenler, portlar ve kalıplar | C3 Component | Mantıksal + Geliştirme | 5 (Level 2), 8 |
| Çalışma zamanı akışı | *(C4 kapsamı dışı)* | Süreç | 6 — Çalışma Zamanı Görünümü |
| Kararlar ve gerekçeler | *(C4 kapsamı dışı)* | *(görünüm değil)* | 9 — Mimari Kararlar (ADR) |
| Kalite nitelikleri ve trade-off | *(C4 kapsamı dışı)* | *(görünüm değil)* | 10 — Kalite Gereksinimleri |

---

## 5.4 Doc-as-Code

### 5.4.1 İlke

h6: *"Doc-as-code, dokümantasyonu kaynak kod olarak görüp buna göre oluşturma, düzenleme ve yönetme yaklaşımını benimser."* Kapanış uyarısı: *"Dokümantasyon, geliştirme sürecinin dışında kaldığı anda eskimeye başlar."*

Bu projede dokümantasyon **ayrı bir araçta tutulmaz** (Word, PowerPoint, Confluence yok), **PNG olarak eklenmez**, ve **kodla aynı depoda, aynı pull request'te** değişir.

### 5.4.2 Doküman nerede, hangi formatta?

| Doküman türü | Konum | Format | Neden bu format? |
|---|---|---|---|
| Mimari doküman (arc42 bölümleri) | `docs/arc42/*.md` | Markdown + gömülü Mermaid | GitHub'da ek araçsız render edilir; hocanın okuru depoya tarayıcıdan bakar |
| C4 modeli | `docs/c4/workspace.dsl` | Structurizr DSL | Tek model, çok görünüm; tutarsızlık yapısal olarak imkânsız |
| C4 diyagram çıktıları | `docs/c4/generated/*.mmd` | Mermaid *(ÜRETİLMİŞ)* | CI üretir; elle düzenlenmez |
| 4+1 görünümleri | `docs/views/0X-*.md` | Markdown + gömülü Mermaid | Diyagram ve açıklayıcı metin aynı dosyada yaşar |
| ADR'ler | `docs/adr/NNNN-*.md` | Markdown, Nygard şablonu | h12: kodla aynı depoda, kısa, değiştirilmez |
| Kalite senaryoları | `docs/quality/kalite-senaryolari.md` | Markdown tablo | Her senaryo bir teste bağlanır |
| Trade-off tabloları | `docs/quality/tradeoff.md` | Markdown tablo | h12 sütun yapısıyla |
| Kalıp fişleri | `docs/patterns/*.md` | Markdown, GoF dört alanı | h1: Name / Problem / Solution / Consequences |
| Sözlükçe | `docs/sozlukce.md` | Markdown tablo | arc42 Bölüm 12 |
| Değerlendirme raporu | `docs/evaluation/siniflandirici-karsilastirma.md` | Markdown + CI'dan gelen sayılar | İsteri 4 ölçümü |
| Teslim raporu (PDF) | `dist/mimari-rapor.pdf` | PDF *(ÜRETİLMİŞ)* | Pandoc ile `docs/`'tan üretilir; depoya commit edilmez, release asset'i olur |

**Neden AsciiDoc değil?**
Hoca AsciiDoc'u h6'da altı avantajıyla anlatıyor (tanımlı tek sözdizimi, çoklu çıktı, `include::`, değişkenler). Bunlar gerçek avantajlar. Ancak:

| Kriter | AsciiDoc + Asciidoctor | Markdown + Pandoc |
|---|---|---|
| GitHub'da diyagramla birlikte önizleme | Kısmi *(Mermaid render edilmez)* | **Tam** |
| Mermaid desteği | Eklenti gerektirir | Yerleşik |
| PDF üretimi | Asciidoctor-PDF (Ruby) | Pandoc |
| `include::` ve değişken | **Var** | Pandoc ile kısmen |
| Ek bağımlılık | Ruby + gem | Pandoc tek ikili |

**Karar:** Markdown + Mermaid + Pandoc. **Verilen:** AsciiDoc'un `include::` ve değişken kolaylığı; bunun yerine bölüm dosyaları Pandoc'a sırayla verilerek birleştirilir ve sürüm numarası `docs/metadata.yaml` içinde tek yerden yönetilir. Bu karar ve bedeli **ADR-0009**'da yazılıdır.

### 5.4.3 Diyagramlar nasıl üretilir ve doğrulanır?

**Üretim zinciri:**

```
docs/c4/workspace.dsl
        │ structurizr-cli export -format mermaid
        ▼
docs/c4/generated/*.mmd          ──┐
                                   ├──► docs/arc42/*.md  ──pandoc──►  dist/mimari-rapor.pdf
docs/views/*.md (elle Mermaid)   ──┘                                 dist/mimari-rapor.html
```

**Doğrulama adımları (CI'da, her push'ta):**

| # | Adım | Araç | Başarısız olursa |
|---|---|---|---|
| 1 | Structurizr modeli geçerli mi? | `structurizr-cli validate -workspace docs/c4/workspace.dsl` | Build kırılır |
| 2 | Üretilen Mermaid dosyaları depodakiyle aynı mı? | `structurizr-cli export` + `git diff --exit-code` | Build kırılır — *"workspace.dsl değişmiş ama diyagramlar yenilenmemiş"* |
| 3 | **Tüm Mermaid blokları sözdizimsel olarak geçerli mi?** | `mmdc` (mermaid-cli) ile her bloğu parse et | Build kırılır |
| 4 | Her C4 bileşeni bir konteynere atanmış mı? | `scripts/c4_kontrol.py` | Build kırılır *(h6 kontrol listesi maddesi)* |
| 5 | Her ilişkide "neden/nasıl" etiketi var mı? | `scripts/c4_kontrol.py` | Uyarı → PR yorumu |
| 6 | Doküman içi bağlantılar kırık mı? | `markdown-link-check` | Build kırılır |
| 7 | Mimari bağımlılık yönü korunmuş mu? | `pytest tests/mimari/` | Build kırılır |
| 8 | ADR numaraları benzersiz ve sıralı mı? | `scripts/adr_kontrol.py` | Build kırılır |
| 9 | Sözlükçede tanımsız proje terimi kullanılmış mı? | `scripts/sozlukce_kontrol.py` | Uyarı |

**CI yapılandırması (`.github/workflows/dokumantasyon.yml`):**

```yaml
name: Dokumantasyon

on: [push, pull_request]

jobs:
  dokuman:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Java kur (Structurizr CLI icin)
        uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: '21' }

      - name: Node kur (mermaid-cli icin)
        uses: actions/setup-node@v4
        with: { node-version: '20' }

      - name: Araclari kur
        run: |
          npm install -g @mermaid-js/mermaid-cli markdown-link-check
          curl -sL -o /tmp/structurizr.zip \
            https://github.com/structurizr/cli/releases/latest/download/structurizr-cli.zip
          mkdir -p /opt/structurizr && unzip -q /tmp/structurizr.zip -d /opt/structurizr

      - name: 1 - C4 modelini dogrula
        run: /opt/structurizr/structurizr.sh validate -workspace docs/c4/workspace.dsl

      - name: 2 - Diyagramlari uret ve guncelligi denetle
        run: |
          /opt/structurizr/structurizr.sh export \
            -workspace docs/c4/workspace.dsl -format mermaid -output docs/c4/generated
          git diff --exit-code docs/c4/generated \
            || { echo "HATA: workspace.dsl degismis ama diyagramlar yenilenmemis."; exit 1; }

      - name: 3 - Tum Mermaid bloklarini parse et
        run: python scripts/mermaid_dogrula.py docs/

      - name: 4-5 - C4 butunluk denetimi
        run: python scripts/c4_kontrol.py docs/c4/workspace.dsl

      - name: 6 - Kirik baglanti denetimi
        run: find docs -name '*.md' -exec markdown-link-check -q {} +

      - name: 8 - ADR numara denetimi
        run: python scripts/adr_kontrol.py docs/adr/

      - name: Teslim paketini uret
        if: startsWith(github.ref, 'refs/tags/')
        run: bash scripts/paket_uret.sh

      - name: Release'e ekle
        if: startsWith(github.ref, 'refs/tags/')
        uses: softprops/action-gh-release@v2
        with:
          files: |
            dist/mimari-rapor.pdf
            dist/mimari-rapor.html
```

> **Continuous documentation (h6):** Bu yapılandırmayla dokümantasyon *"teslim edilecek bir artefakta dönüşür"*. Her sürüm etiketinde PDF ve HTML otomatik üretilip release'e eklenir. Hocanın *"geliştirme sürecinin dışında kalan dokümantasyon eskir"* uyarısına verilen mekanik cevap budur.

### 5.4.4 Sürüm kontrolü ile ilişki

| Kural | Uygulama |
|---|---|
| **Diyagram ve ADR, kodla aynı PR'da gider** | Yeni bir banka adaptörü eklenen PR, aynı anda `workspace.dsl`'deki `component` satırını ve ilgili ADR'yi de içerir. İçermiyorsa PR şablonundaki kontrol listesi işaretlenemez |
| **ADR'ler değiştirilmez** | Karar değişirse eski ADR `Durum: Yerini bırakti` yapılıp `Bkz. ADR-00XX` atfı eklenir; **silinmez** (h12) |
| **Üretilmiş dosyalar işaretlidir** | `docs/c4/generated/` içindeki dosyaların başında `<!-- ÜRETİLMİŞ — elle düzenlemeyin -->` satırı; ayrıca `.gitattributes` içinde `docs/c4/generated/** linguist-generated=true` |
| **Pull request şablonu** | `.github/pull_request_template.md` içinde Definition of Done listesi |
| **Dokümantasyon commit'leri ayırt edilir** | `docs:` önekli conventional commit; `feat:` ile gelen her değişiklik `docs:` eşlikçisi gerektirir |

### 5.4.5 Definition of Done — dokümantasyon maddeleri

h4/h5 Kural 6: *"Listedeki maddelerden biri dokümantasyonun güncellenmesi olmalıdır."* PR şablonuna giren liste:

- [ ] İlgili arc42 bölümü güncellendi
- [ ] Yeni/değişen bileşen `workspace.dsl`'e yansıdı ve diyagramlar yenilendi
- [ ] Mimari etkisi olan bir karar verildiyse ADR yazıldı (veya eskisi "Yerini bıraktı" olarak işaretlendi)
- [ ] Yeni port eklendiyse docstring'i yazıldı ve sözleşme testi genişletildi
- [ ] Yeni proje terimi girdiyse sözlükçeye eklendi
- [ ] Kalite niteliğini etkileyen bir değişiklikse kalite senaryosu ve trade-off tablosu güncellendi
- [ ] CI'daki 9 dokümantasyon denetiminin hepsi yeşil

### 5.4.6 Kutu-ve-çizgi tuzağından kaçınma kontrol listesi (teslim öncesi)

h6'dan türetilen, teslimden önce elle uygulanacak beş soru:

| # | Soru | Nerede denetlenir? |
|---|---|---|
| 1 | Her C4 diyagramında lejant bağlantısı var mı? | Elle + `c4_kontrol.py` |
| 2 | Tek diyagramda birden çok ayrıntı düzeyi karışmış mı? | Elle gözden geçirme |
| 3 | Teknoloji bilgisi diyagramlar arasında tutarlı mı? | Structurizr tek model garantisi |
| 4 | Her bileşen bir konteynere atanmış mı? | `c4_kontrol.py` |
| 5 | Her ilişki okunda neden/nasıl notu var mı? | `c4_kontrol.py` (uyarı) |

---

## 5.5 Teslim Paketi

### 5.5.1 Depo ağacı

```
yazilimtasarim_finans-ajani_proje/
│
├── README.md                             ← Giriş kapısı: 1 sayfa
├── TESLIM.md                             ← Hocaya özel yol haritası: hangi ister nerede
├── LICENSE
├── pyproject.toml                        ← Bağımlılıklar, araç yapılandırması
├── .gitattributes                        ← Üretilmiş dosyaların işaretlenmesi
│
├── .github/
│   ├── workflows/
│   │   ├── dokumantasyon.yml             ← §5.4.3'teki 9 denetim + paket üretimi
│   │   └── test.yml                       ← pytest, kapsam raporu, mimari testler
│   └── pull_request_template.md          ← Definition of Done kontrol listesi
│
├── docs/
│   ├── metadata.yaml                     ← Sürüm no, proje adı, öğrenci adı (Pandoc değişkenleri)
│   ├── sozlukce.md                       ← arc42 Böl. 12
│   │
│   ├── arc42/                            ← Mimari dokümanın omurgası (12 bölüm)
│   │   ├── 00-ozet.md
│   │   ├── 01-giris-ve-hedefler.md
│   │   ├── 02-kisitlar.md
│   │   ├── 03-baglam-ve-kapsam.md        ← C1 diyagramını gömer
│   │   ├── 04-cozum-stratejisi.md
│   │   ├── 05-yapi-tasi-gorunumu.md      ← C2 ve C3 diyagramlarını gömer
│   │   ├── 06-calisma-zamani-gorunumu.md ← Süreç görünümü sıra diyagramları
│   │   ├── 07-dagitim-gorunumu.md        ← Fiziksel görünüm
│   │   ├── 08-kesisen-kavramlar.md       ← Maskeleme, idempotentlik, loglama, hata yönetimi
│   │   ├── 09-mimari-kararlar.md         ← ADR dizini (ADR'lere bağlantı)
│   │   ├── 10-kalite-gereksinimleri.md   ← Kalite ağacı + senaryolar + trade-off
│   │   ├── 11-riskler-ve-teknik-borc.md
│   │   └── 12-sozlukce.md                ← sozlukce.md'ye yönlendirir
│   │
│   ├── c4/
│   │   ├── workspace.dsl                 ← TEK KAYNAK — C1, C2, C3
│   │   ├── legend.md                     ← Zorunlu lejant (§5.2.0)
│   │   ├── bilesenler.md                 ← Bileşen→konteyner eşleme tablosu
│   │   ├── c4-kod-duzeyi-karari.md       ← Neden C4-Code çizilmiyor (Brown gerekçesi)
│   │   └── generated/                    ← ÜRETİLMİŞ — elle düzenlenmez
│   │       ├── C1-Baglam.mmd
│   │       ├── C2-Konteyner.mmd
│   │       ├── C3-Cekirdek.mmd
│   │       ├── C3-Siniflandirici.mmd
│   │       └── C3-EkstreOkuyucu.mmd
│   │
│   ├── views/                            ← 4+1 görünümleri
│   │   ├── 00-genel-bakis.md             ← 4+1 ↔ C4 ↔ arc42 eşleme tablosu
│   │   ├── 01-mantiksal.md               ← Sınıf diyagramı
│   │   ├── 02-surec.md                   ← Sıra diyagramları (ana akış + 3 varyant)
│   │   ├── 03-gelistirme.md              ← Paket/bileşen diyagramı + bağımlılık kuralı tablosu
│   │   ├── 04-fiziksel.md                ← Dağıtım diyagramı + zayıf nokta analizi
│   │   ├── 05-senaryolar.md              ← Use-case diyagramı + S-01..S-06 senaryo metinleri
│   │   └── senaryo-izleme.md             ← Tutarlılık kontrolü: S-01 dört görünümde
│   │
│   ├── adr/                              ← En az 4 isteniyor; 10 yazılıyor
│   │   ├── README.md                     ← ADR dizini, durum sütunlu tablo
│   │   ├── 0000-sablon.md                ← Nygard 5 bölüm + "Ne zaman yeniden bakılır?"
│   │   ├── 0001-mimari-stil-clean-architecture.md
│   │   ├── 0002-siniflandirici-portu-ve-dip.md
│   │   ├── 0003-kalicilik-repository-ve-specification.md
│   │   ├── 0004-kategori-duzeltme-command-ve-geri-alma.md
│   │   ├── 0005-ekstre-bicimleri-icin-adapter.md
│   │   ├── 0006-llm-verisinde-maskeleme-ve-decorator-sirasi.md
│   │   ├── 0007-idempotent-ice-aktarma-ekstre-karmasi.md
│   │   ├── 0008-c4-notasyonu-ve-structurizr-dsl.md
│   │   ├── 0009-belge-formati-markdown-mermaid.md
│   │   └── 0010-c4-kod-duzeyi-modellenmemesi.md
│   │
│   ├── patterns/                         ← GoF dört alanı: Name/Problem/Solution/Consequences
│   │   ├── repository.md
│   │   ├── specification.md
│   │   ├── command.md
│   │   ├── adapter.md
│   │   ├── decorator.md
│   │   ├── chain-of-responsibility.md
│   │   ├── observer.md
│   │   └── builder.md
│   │
│   ├── quality/
│   │   ├── kalite-senaryolari.md         ← h12 üç parçalı şablon + her senaryo → test eşlemesi
│   │   ├── kalite-agaci.md               ← ATAM kalite ağacı
│   │   └── tradeoff.md                   ← h12 sütun yapısında 4 trade-off tablosu
│   │
│   └── evaluation/
│       ├── siniflandirici-karsilastirma.md  ← İsteri 4 ölçümü, CI'dan gelen sayılar
│       ├── maskeleme-dogrulama.md           ← Gizlilik testinin sonucu
│       ├── etiketli-veri/
│       │   ├── README.md                    ← Veri nasıl toplandı, kaç örnek, nasıl etiketlendi
│       │   └── ornek-veri-sentetik.csv      ← ANONİM/SENTETİK — gerçek banka verisi YOK
│       └── oz-degerlendirme.md              ← Anti-kalıp kontrol listesi + öz eleştiri
│
├── finans_ajani/                         ← Kaynak kod (§5.3.3'teki paket yapısı)
│   ├── domain/
│   ├── application/{ports,usecases,specification,commands}/
│   ├── infrastructure/{ekstre,siniflandirici,depo,rapor,izleyici}/
│   ├── interface/
│   ├── ortak/
│   └── kurulum.py                        ← Composition Root
│
├── config/
│   ├── kategori-kurallari.yaml
│   ├── butce-limitleri.yaml
│   ├── banka-kolon-eslemeleri.yaml
│   └── llm-istem.md                      ← "İstem = program" (h1, Software 3.0): sürümlenir
│
├── tests/
│   ├── sozlesme/test_siniflandirici_sozlesmesi.py   ← İKİ gerçekleme, TEK test
│   ├── mimari/test_bagimlilik_yonu.py               ← Drift/Erosion önlemi
│   ├── birim/ · entegrasyon/
│   └── dogruluk/test_etiketli_veri_karsilastirma.py ← İsteri 4 ölçümü
│
├── scripts/
│   ├── mermaid_dogrula.py · c4_kontrol.py
│   ├── adr_kontrol.py · sozlukce_kontrol.py
│   └── paket_uret.sh                     ← Pandoc ile PDF/HTML
│
└── dist/                                 ← .gitignore'da; CI release asset'i olarak üretir
    ├── mimari-rapor.pdf
    └── mimari-rapor.html
```

### 5.5.2 Her dosyanın içeriği (teslim tablosu)

| Dosya | İçeriği | Tahmini uzunluk |
|---|---|---|
| **README.md** | Proje tek cümleyle; kurulum ve çalıştırma (3 komut); testleri çalıştırma; **dokümantasyona giriş haritası** (hangi soru için hangi dosya); ekran çıktısı örneği | 1–2 sayfa |
| **TESLIM.md** | Hoca için yol haritası: beş müfredat isterini dosya ve satır düzeyinde eşleyen tablo + "nereden okumaya başlayın" sırası | 1 sayfa |
| `arc42/01-giris-ve-hedefler.md` | İşlevsel gereksinimler, iş hedefleri, en önemli üç kalite niteliği, paydaşlar ve beklentileri | 2 sayfa |
| `arc42/02-kisitlar.md` | Teknik / örgütsel / politik kısıtlar: LLM sağlayıcısına bağımlılık, veri gizliliği, yerel çalışma zorunluluğu, tek geliştirici | 1 sayfa |
| `arc42/03-baglam-ve-kapsam.md` | **C1 diyagramı** + öğe tablosu + iş perspektifi açıklaması. İç sınıf yok | 2 sayfa |
| `arc42/04-cozum-stratejisi.md` | Clean Architecture seçimi, teknoloji yığını, en üst düzey modülleştirme, kalıp seçimleri — tek sayfalık özet | 1 sayfa |
| `arc42/05-yapi-tasi-gorunumu.md` | **C2 + iki C3 diyagramı** + her kutu için sorumluluk ve "değişmek için tek neden" tablosu | 4 sayfa |
| `arc42/06-calisma-zamani-gorunumu.md` | **4 sıra diyagramı**: ana akış, idempotentlik varyantı, LLM erişilemediğinde geri düşme, Command geri alma | 4 sayfa |
| `arc42/07-dagitim-gorunumu.md` | **Dağıtım diyagramı** + zayıf nokta tablosu + ağ sınırı / sır yönetimi notu | 2 sayfa |
| `arc42/08-kesisen-kavramlar.md` | Maskeleme kuralı, idempotentlik kuralı, hata yönetimi stratejisi, loglama, yapılandırma yönetimi, isimlendirme kuralları | 3 sayfa |
| `arc42/09-mimari-kararlar.md` | ADR dizini tablosu: numara, başlık, durum, tarih, etkilenen kalite niteliği | 1 sayfa |
| `arc42/10-kalite-gereksinimleri.md` | Kalite ağacı + ölçülebilir senaryolar + **trade-off tabloları** + ATAM notu | 4 sayfa |
| `arc42/11-riskler-ve-teknik-borc.md` | Öncelikli liste: LLM çıktı kararsızlığı, PDF ayrıştırma kırılganlığı, etiketli veri setinin küçüklüğü, maskeleme kaçakları — her birine çözüm önerisi | 1 sayfa |
| `docs/sozlukce.md` | Proje terimleri: ekstre, işlem, kategori, bütçe aşımı, idempotentlik, maskeleme, port, adaptör, sözleşme testi, ADR, DIP, LLM. **HTTPS/REST gibi genel kısaltmalar yok** | 1 sayfa |
| `c4/workspace.dsl` | Tüm C4 modelinin tek kaynağı (§5.2.5) | ~120 satır |
| `c4/legend.md` | Lejant: beş alan, renk kodları, ok tipleri | 1 sayfa |
| `c4/bilesenler.md` | Bileşen → konteyner eşleme tablosu (h6 kontrol listesi maddesi) | 1 sayfa |
| `c4/c4-kod-duzeyi-karari.md` | Brown gerekçesi; bunun yerine ne yapıldığı | ½ sayfa |
| `views/01-mantiksal.md` | **Sınıf diyagramı** + kapsam sınırı açıklaması + "bu diyagramdan okunacak üç şey" | 2 sayfa |
| `views/02-surec.md` | Sıra diyagramları + her adımın hangi isteri/kalıbı kanıtladığı tablosu | 4 sayfa |
| `views/03-gelistirme.md` | **Paket diyagramı** + bağımlılık kuralı tablosu + Drift/Erosion savunması | 2 sayfa |
| `views/04-fiziksel.md` | **Dağıtım diyagramı** + zayıf nokta analizi | 2 sayfa |
| `views/05-senaryolar.md` | **Use-case diyagramı** + S-01…S-06 ayrıntılı senaryo metinleri (ön koşul, ana akış, alternatif akışlar, son koşul, sınanan kalite niteliği) | 5 sayfa |
| `views/senaryo-izleme.md` | S-01'in dört görünümde izlenişi — tutarlılık kanıtı | 1 sayfa |
| `adr/0000-sablon.md` | Başlık / Durum / Bağlam / **Değerlendirilen Seçenekler** / Karar / Sonuçlar (+ ve −) / Ne zaman yeniden bakılır | — |
| `adr/0001…0010` | Her biri **bir sayfa**; her birinde en az üç seçenek (A/B/C), her birinde en az bir eksi madde | 10 × 1 sayfa |
| `patterns/*.md` | Her kalıp için GoF dört alanı + projedeki somut sınıf adları + "bu kalıp neden gerekli" gerekçesi. **Consequences alanı trade-off tablosunu besler** | 8 × ½ sayfa |
| `quality/kalite-senaryolari.md` | Her senaryo h12 üç parçalı şablonda + **hangi testin kanıtladığı** sütunu | 2 sayfa |
| `quality/tradeoff.md` | 4 trade-off tablosu: sınıflandırıcı seçimi, önbellek vs güncellik, mimari stil, maskeleme vs gözlemlenebilirlik | 3 sayfa |
| **`evaluation/siniflandirici-karsilastirma.md`** | **İsteri 4'ün kanıtı.** Aşağıda ayrıntılı | 3 sayfa |
| `evaluation/maskeleme-dogrulama.md` | Maskeleme testinin tasarımı ve sonucu: LLM'e giden isteklerde ham IBAN/kart/ad bulunursa test kırmızı | 1 sayfa |
| `evaluation/etiketli-veri/README.md` | Veri seti: kaç işlem, kaç kategori, nasıl etiketlendi, **sentetik/anonimleştirilmiş olduğu notu** | ½ sayfa |
| `evaluation/oz-degerlendirme.md` | Anti-kalıp kontrol listesi (God Object, Big Ball of Mud, Spaghetti, Reinventing the Wheel, Cargo Cult) + her birine "bizde var mı?" cevabı + yapay zeka kullanımının dürüst beyanı | 2 sayfa |

### 5.5.3 Değerlendirme raporu — `evaluation/siniflandirici-karsilastirma.md` içeriği

Müfredat İsteri 4: *"iki sınıflandırıcının doğruluğu etiketli veriyle karşılaştırılır."* Bu dosya o ölçümün tek yeridir ve sayıları **elle değil CI'dan** alır.

| Bölüm | İçerik |
|---|---|
| **1. Ölçümün amacı** | Hangi soruyu cevaplıyoruz: "Kural tabanlı mı LLM tabanlı mı, hangi koşulda?" |
| **2. Veri seti** | N işlem, K kategori, dağılım tablosu, etiketleme yöntemi, sentetik/anonim olduğu beyanı |
| **3. Deney kurulumu** | Her iki sınıflandırıcı da **aynı sözleşme testini geçer**; ölçüm port üzerinden, veritabanı ve dosya izleme kurulmadan yapılır (SRP'nin somut faydası) |
| **4. Metrikler** | Kategori başına doğruluk (accuracy), makro-F1, kapsama oranı (kaç işlem `Diger`'e düştü), ortalama gecikme (ms), istek başına maliyet |
| **5. Sonuç tablosu** | ↓ aşağıdaki şablon |
| **6. Maskelemenin doğruluğa etkisi** | Maskelenmiş vs maskelenmemiş girdiyle LLM doğruluğu farkı → **gizlilik için ödenen bedelin sayısı** |
| **7. Hata analizi** | En çok karıştırılan kategori çiftleri; kural tabanlının kaçırdıkları; LLM'in uydurdukları |
| **8. Mimari sonuç** | Neden zincir (kural → LLM → varsayılan) seçildi; sayılarla gerekçe |
| **9. Literatür bağı** | Stack Overflow 2025 (%66 "neredeyse doğru ama tam değil") ve DORA 2025 "yükselteç" bulguları → *"testle kanıtla, tahmine bırakma"* (h1) |

**Sonuç tablosu şablonu:**

| Sınıflandırıcı | Doğruluk | Makro-F1 | Kapsama | Ort. gecikme | Maliyet | Çevrimdışı çalışır mı? |
|---|---|---|---|---|---|---|
| Kural tabanlı | — | — | — | ~1 ms | 0 | Evet |
| LLM tabanlı (maskelenmiş) | — | — | — | ~800 ms | ücretli | Hayır |
| LLM tabanlı (maskelenmemiş) *[yalnızca referans, üretimde KULLANILMAZ]* | — | — | — | ~800 ms | ücretli | Hayır |
| **Zincir: kural → LLM → varsayılan** | — | — | **%100** | ~250 ms | kısmi | Kısmen |

### 5.5.4 İster → dosya eşlemesi (`TESLIM.md`'nin özü)

| # | Müfredat isteri | Nerede kanıtlanıyor? |
|---|---|---|
| 1 | Clean Architecture; use-case tek sınıflandırıcı portuna bağlı; iki gerçekleme aynı sözleşme testini geçer (DIP) | `docs/views/03-gelistirme.md` (bağımlılık diyagramı) · `docs/c4/generated/C3-Cekirdek.mmd` · `tests/sozlesme/test_siniflandirici_sozlesmesi.py` · `tests/mimari/test_bagimlilik_yonu.py` · ADR-0001, ADR-0002 |
| 2 | Repository, Specification, Command, Adapter | `docs/patterns/*.md` (GoF dört alanı) · `docs/views/01-mantiksal.md` (sınıf diyagramı) · ADR-0003, ADR-0004, ADR-0005 |
| 3 | Hat adımları ayrı; içe aktarma idempotent | `docs/views/02-surec.md` (ana akış + idempotentlik varyantı) · `docs/c4/generated/C2-Konteyner.mmd` · ADR-0007 · `tests/entegrasyon/test_idempotentlik.py` |
| 4 | Doğruluk etiketli veriyle karşılaştırılır; LLM'e giden veri maskelenir | `docs/evaluation/siniflandirici-karsilastirma.md` · `docs/evaluation/maskeleme-dogrulama.md` · ADR-0006 · `tests/dogruluk/` |
| 5 | C4, 4+1, trade-off tablosu, ≥4 ADR | `docs/c4/` (C1+C2+2×C3) · `docs/views/01..05` (4+1) · `docs/quality/tradeoff.md` · `docs/adr/` (**10 ADR**) |

### 5.5.5 Teslim öncesi son kontrol listesi

**Dokümantasyon:**
- [ ] C1, C2 ve en az iki C3 diyagramı render ediliyor ve lejant bağlantısı var
- [ ] C4-Code düzeyinin neden çizilmediği gerekçeli olarak yazılı
- [ ] Beş 4+1 görünümünün hepsi var ve her birinin UML diyagram türü doğru
- [ ] S-01 senaryosu dört görünümde de izlenebiliyor (tutarlılık kanıtı yazılı)
- [ ] En az 4 ADR var *(hedef: 10)*; her birinde en az iki seçenek ve en az bir eksi madde
- [ ] Trade-off tabloları h12 sütun yapısında; her tablonun altında "KARAR: X" ve gerekçe
- [ ] Sözlükçede proje terimleri tanımlı, genel kısaltmalar yok
- [ ] Hiçbir diyagram serbest kutu-ve-çizgi değil
- [ ] Hiçbir diyagram PNG olarak eklenmemiş
- [ ] Beş maddelik kutu-ve-çizgi kontrol listesi (§5.4.6) uygulandı

**Kod ve süreç:**
- [ ] `tests/mimari/test_bagimlilik_yonu.py` yeşil (Erozyon önlemi)
- [ ] Sözleşme testi iki sınıflandırıcıya da uygulanıyor ve yeşil
- [ ] Use-case kodunda `LLM`, `sqlite`, `csv` gibi hiçbir teknoloji adı geçmiyor
- [ ] API anahtarı koda gömülü değil
- [ ] 9 CI dokümantasyon denetiminin hepsi yeşil
- [ ] `dist/mimari-rapor.pdf` üretildi ve açılıyor

**Dürüstlük:**
- [ ] `oz-degerlendirme.md` içinde yapay zeka kullanımı açıkça beyan edildi
- [ ] Kodda anlaşılmayan tek satır yok *(h1: "Anlamadığınız bir tasarımı teslim etmeyin")*
- [ ] Gereksiz kalıp kullanılmadı; her kalıbın "neden gerekli" gerekçesi kalıp fişinde yazılı *(h7: "Yanlış yerdeki kalıp bir anti-kalıptır")*