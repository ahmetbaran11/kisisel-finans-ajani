# Bölüm 4 — Kalite Nitelikleri, Trade-off, ADR, Gizlilik ve Doğruluk Ölçümü

> Bu bölüm İsterge 4'ün tamamını ve İsterge 5'in "trade-off tablosu + en az 4 ADR" kısmını karşılar. Yapı ve alan adları h12 sunumundaki şablonlarla birebir aynıdır; arc42 karşılığı **Bölüm 10 (Quality Requirements)** ve **Bölüm 9 (Architectural Decisions)**'dır (h4-h5).

---

## 4.1 Kalite Nitelikleri

### 4.1.1 İşlev mi, kalite mi? (h12, temel ayrım)

Hocanın ayrımı projeye birebir oturuyor: *"İşlev, sistemin ne yaptığını söyler. Kalite niteliği, bunu ne kadar iyi yaptığını söyler. Mimariyi asıl belirleyen ikincisidir."*

| İŞLEVSEL GEREKSİNİM (NE YAPAR?) | KALİTE NİTELİĞİ (NE KADAR İYİ YAPAR?) |
|---|---|
| Ekstre klasörünü izler, yeni dosyayı alır | Aynı ekstre iki kez işlenmez (idempotentlik) |
| İşlemleri kategorilere atar | Kategori ataması etiketli veride ne kadar doğru? |
| Bütçe aşımında rapor üretir | Rapor, ay sonu 3.000 satırlık ekstrede kaç saniyede çıkar? |
| LLM tabanlı sınıflandırıcı kullanır | LLM'e giden istekte IBAN/ad-soyad görünür mü? |
| Kategori düzeltilir ve geri alınır | Düzeltme kaç adımda geri alınabilir, iz kalır mı? |

Dikkat (h12): **"Hızlı olsun", "güvenli olsun" tek başına gereksinim değildir.** Bu yüzden 4.1.3'teki her nitelik üç parçalı ölçülebilir senaryoya çevrildi.

### 4.1.2 Öncelikli kalite nitelikleri ve modül bazlı öncelik sırası

Hocanın altı niteliğine (Performans, Ölçeklenebilirlik, Erişilebilirlik, Güvenlik, Değiştirilebilirlik, Test edilebilirlik) projeye özgü üç nitelik eklendi. Eklenen niteliklerin kaynağı açıkça belirtildi, çünkü hoca *"hepsi birden birinci olamaz; her modül için önce en önemli üç niteliği seçin"* diyor.

| # | KALİTE NİTELİĞİ | PROJEDEKİ SORUSU | KAYNAK |
|---|---|---|---|
| KN-1 | **Doğruluk (Accuracy)** | İşlem doğru kategoriye mi atandı? | İsterge 4 (müfredat); h12'nin altı niteliğinde yok, proje özel |
| KN-2 | **Gizlilik (Güvenlik'in alt niteliği)** | LLM'e giden veride kişisel bilgi kaldı mı? | İsterge 4 + h12 "Güvenlik" |
| KN-3 | **Değiştirilebilirlik (Modifiability)** | Yeni banka/format eklemek kaç dosya değiştirir? | h12, birebir |
| KN-4 | **Test edilebilirlik (Testability)** | Sınıflandırma, veritabanı ve LLM olmadan sınanabiliyor mu? | h12, birebir |
| KN-5 | **Kararlılık / İdempotentlik** | Aynı ekstre iki kez işlenirse ne olur? | İsterge 3 + h4-h5 "Kararlılık" |
| KN-6 | **Performans** | Ay sonu ekstresi ne kadar sürede işlenir? | h12, birebir |
| KN-7 | **Erişilebilirlik (Availability)** | LLM servisi çökerse sistem durur mu? | h12, birebir |
| KN-8 | **Denetlenebilirlik / İzlenebilirlik** | Bir kategori kararının kim/ne tarafından verildiği görülebiliyor mu? | Proje özel; İsterge 2 (Command/undo) + h11 Event-Driven'in "akış tek yerde görünmez" uyarısı |
| KN-9 | **Ölçeklenebilirlik** | Ekstre 3.000 yerine 50.000 satır olursa? | h12, birebir (projede düşük öncelikli) |

**Her modülün öncelikleri farklıdır** (h12, "hiçbir çizgi her köşede en dışta değil"). Ölçüt: her satırda yalnızca ilk üç sütun 1-2-3 ile işaretlenir.

| MODÜL / AKIŞ | 1. ÖNCELİK | 2. ÖNCELİK | 3. ÖNCELİK | BİLİNÇLİ OLARAK GERİ PLANDA |
|---|---|---|---|---|
| İçe aktarma (Watcher + Importer) | KN-5 İdempotentlik | KN-3 Değiştirilebilirlik | KN-6 Performans | KN-9 Ölçeklenebilirlik |
| Sınıflandırma (Classifier portu) | KN-1 Doğruluk | KN-2 Gizlilik | KN-4 Test edilebilirlik | KN-6 Performans |
| Bütçe + Rapor | KN-3 Değiştirilebilirlik | KN-6 Performans | KN-4 Test edilebilirlik | KN-7 Erişilebilirlik |
| Düzeltme / Geri alma (Command) | KN-8 Denetlenebilirlik | KN-5 Kararlılık | KN-4 Test edilebilirlik | KN-6 Performans |

### 4.1.3 Ölçülebilir kalite senaryoları

h12'nin üç parçalı şablonu birebir kullanıldı: **HANGİ DURUMDA? (koşul ve ortam) — NE OLUYOR? (olay) — NE KADAR İYİ? (ölçülebilir cevap)**. Her senaryonun bir kimliği var; kimlikler testlerde ve ADR'lerde atıf olarak geçer (h4-h5, "belirsizlikten kaçının"; gereksinim dili RFC 2119).

#### KS-01 — Doğruluk (KN-1)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | 300 işlemlik kapalı altın değerlendirme kümesi hazırken, LLM tabanlı sınıflandırıcı `temperature=0` ve sürümlenmiş istem dosyasıyla çalışırken |
| **Ne oluyor?** | `olcum dogruluk --siniflandirici llm` komutu çalıştırılıyor |
| **Ne kadar iyi?** | Makro-F1 **≥ 0.80** olmalıdır (MUST); hiçbir kategoride anma (recall) **< 0.50** olmamalıdır |

#### KS-02 — Doğruluk, temel çizgi (KN-1)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | Aynı kapalı altın küme, ağ bağlantısı kapalıyken |
| **Ne oluyor?** | Kural tabanlı sınıflandırıcı aynı küme üzerinde çalıştırılıyor |
| **Ne kadar iyi?** | Makro-F1 **≥ 0.60** olmalı; sonuç **deterministik** olmalı (aynı girdi, aynı çıktı, 3 tekrarda sapma 0) |

#### KS-03 — Gizlilik (KN-2)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | İçinde IBAN, 16 haneli kart numarası, ad-soyad, telefon ve adres geçen bir işlem açıklaması işlenirken |
| **Ne oluyor?** | İşlem LLM tabanlı sınıflandırıcıya gönderiliyor |
| **Ne kadar iyi?** | Giden isteğin gövdesinde, uygulama günlüğünde ve önbellek anahtarında yasaklı desen eşleşme sayısı **tam olarak 0** olmalıdır (MUST). Bir eşleşme bile testi kırmızıya çevirir ve sürüm yayınlanamaz |

#### KS-04 — Gizlilik, fail-closed davranışı (KN-2)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | Maskeleme bileşeni bir istisna fırlattığında veya yapılandırmada kapatılmaya çalışıldığında |
| **Ne oluyor?** | Use-case katmanı bir işlemi LLM'e göndermek istiyor |
| **Ne kadar iyi?** | İstek **gönderilmemeli** (MUST NOT); sistem kural tabanlı sınıflandırıcıya düşmeli ve olay günlüğüne `MASKELEME_BASARISIZ` kaydı yazmalıdır. Kullanıcı işlemi en çok 1 saniye gecikmeyle sonuçlanmalıdır |

#### KS-05 — Değiştirilebilirlik (KN-3)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | Mevcut üç banka adaptörü varken, dördüncü bir bankanın CSV ekstresi destekleneceğinde |
| **Ne oluyor?** | Bir geliştirici yeni biçimi sisteme ekliyor |
| **Ne kadar iyi?** | İş en çok **bir geliştirici-günü** sürmeli ve **en çok 3 dosya** değişmelidir: yeni `XBankasiCsvAdaptoru`, fabrikanın kayıt satırı, yeni test. `domain` ve `usecase` paketlerinde **sıfır satır** değişmelidir |

#### KS-06 — Test edilebilirlik (KN-4)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | Geliştirici makinesinde, veritabanı kurulu değilken ve ağ bağlantısı kapalıyken |
| **Ne oluyor?** | `pytest tests/usecase` (veya eşdeğeri) çalıştırılıyor |
| **Ne kadar iyi?** | Tüm use-case testleri **bellek içi depo** ve **sahte sınıflandırıcı** ile **10 saniyeden kısa** sürede yeşil olmalıdır |

#### KS-07 — Test edilebilirlik, sözleşme testi (KN-4, İsterge 1)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | `SiniflandiriciPort` arayüzünün iki gerçeklemesi (kural tabanlı, LLM tabanlı) ve bunların süslenmiş hâlleri kayıtlıyken |
| **Ne oluyor?** | Tek bir parametrik `SiniflandiriciSozlesmeTesti` sınıfı tüm gerçeklemelere uygulanıyor |
| **Ne kadar iyi?** | Her gerçekleme **aynı testi istisnasız geçmelidir**; hiçbir gerçekleme "desteklenmiyor" hatası fırlatmamalı (h2, LSP ihlal belirtisi), use-case kodunda `instanceof` / `isinstance` kontrolü bulunmamalıdır |

#### KS-08 — İdempotentlik (KN-5, İsterge 3)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | Daha önce başarıyla içe aktarılmış bir ekstre dosyası, izlenen klasöre yeniden kopyalandığında (ad değişmiş olsa bile) |
| **Ne oluyor?** | İzleyici dosyayı algılıyor ve içe aktarma başlatılıyor |
| **Ne kadar iyi?** | Veritabanındaki işlem sayısı **değişmemeli** (fark = 0); dosya `ZatenIslendi` durumuna geçmeli; LLM'e **hiçbir istek gitmemelidir** |

#### KS-09 — Performans (KN-6)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | Ay sonunda, 3.000 satırlık bir CSV ekstresi izlenen klasöre bırakıldığında, kural tabanlı sınıflandırıcı etkinken |
| **Ne oluyor?** | Dosya algılanıyor, içe aktarılıyor, sınıflandırılıyor, bütçe değerlendiriliyor |
| **Ne kadar iyi?** | Uçtan uca süre **≤ 10 saniye** (p95) olmalıdır. LLM etkinken aynı akış için eşik **≤ 180 saniye**'dir ve bu fark raporda açıkça gerekçelendirilir |

#### KS-10 — Erişilebilirlik (KN-7)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | LLM sağlayıcısı 503 döndürdüğünde veya 10 saniyede yanıt vermediğinde |
| **Ne oluyor?** | Sınıflandırma zinciri bir işlemi işliyor |
| **Ne kadar iyi?** | Sistem **durmamalı**; en çok 2 yeniden deneme sonrası kural tabanlı sınıflandırıcıya düşmeli, işlem `kaynak=KURAL_YEDEK` damgasıyla kaydedilmeli ve içe aktarma **tamamlanmalıdır** |

#### KS-11 — Denetlenebilirlik (KN-8)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | Bir kullanıcı geçmişe dönük olarak "bu market harcaması neden 'Eğlence' çıkmış?" diye sorduğunda |
| **Ne oluyor?** | İşlem kaydı açılıyor |
| **Ne kadar iyi?** | Her işlemde **kaynak** (`KURAL` / `LLM` / `ELLE`), **güven skoru**, **istem sürümü** ve **karar zamanı** kayıtlı olmalıdır; elle yapılmış düzeltme en çok **1 komutla geri alınabilmelidir** (Command geçmişi) |

#### KS-12 — Ölçeklenebilirlik (KN-9, bilinçli olarak düşük öncelikli)
| Alan | İçerik |
|---|---|
| **Hangi durumda?** | 50.000 satırlık bir yıllık dökümanın tek seferde içe aktarılması istendiğinde |
| **Ne oluyor?** | İçe aktarma başlatılıyor |
| **Ne kadar iyi?** | Süreç bellek hatası vermeden tamamlanmalıdır (akış/streaming okuma, Iterator); süre hedefi **yoktur**. Bu niteliğin düşük öncelikli olduğu ADR-0001'de kayıtlıdır |

### 4.1.4 Kalite ağacı (arc42 Bölüm 10 / ATAM)

```mermaid
graph TD
    ROOT["Kisisel Finans Otomasyon Ajani<br/>Kalite Hedefleri"]

    ROOT --> G1["Guvenilir siniflandirma"]
    ROOT --> G2["Gizlilik"]
    ROOT --> G3["Surdurulebilirlik"]
    ROOT --> G4["Kullanilabilir isleme hatti"]

    G1 --> KN1["KN-1 Dogruluk"]
    G1 --> KN8["KN-8 Denetlenebilirlik"]
    KN1 --> KS01["KS-01 LLM makro-F1 >= 0.80"]
    KN1 --> KS02["KS-02 Kural makro-F1 >= 0.60"]
    KN8 --> KS11["KS-11 Karar kaynagi ve geri alma"]

    G2 --> KN2["KN-2 Gizlilik"]
    KN2 --> KS03["KS-03 Sizinti sayisi = 0"]
    KN2 --> KS04["KS-04 Fail-closed davranis"]

    G3 --> KN3["KN-3 Degistirilebilirlik"]
    G3 --> KN4["KN-4 Test edilebilirlik"]
    KN3 --> KS05["KS-05 Yeni banka: 1 gun, 3 dosya"]
    KN4 --> KS06["KS-06 Agsiz ve veritabanisiz test < 10 sn"]
    KN4 --> KS07["KS-07 Ortak sozlesme testi"]

    G4 --> KN5["KN-5 Idempotentlik"]
    G4 --> KN6["KN-6 Performans"]
    G4 --> KN7["KN-7 Erisilebilirlik"]
    G4 --> KN9["KN-9 Olceklenebilirlik (dusuk oncelik)"]
    KN5 --> KS08["KS-08 Ayni ekstre: fark = 0"]
    KN6 --> KS09["KS-09 3.000 satir <= 10 sn"]
    KN7 --> KS10["KS-10 LLM cokerse kurala dusme"]
    KN9 --> KS12["KS-12 50.000 satir bellek hatasiz"]
```

---

## 4.2 Trade-off (Bilinçli Takas)

h12'nin ana cümlesi bu bölümün çerçevesidir: *"İyi mimar bedelsiz çözüm arayan değil, bedeli bilerek seçen kişidir."* Ayrıca her kalıbın "Consequences / Bedeli" alanı (h1, GoF dört bileşen; h7 kapanış tablosu) buraya beslenmiştir.

### 4.2.1 Ana trade-off tablosu

Sütunlar h12'nin iki şablonunun birleşimidir: *TIPIK ÇATIŞMALAR* tablosundan **BİR NİTELİK ↔ KARŞISINDAKİ** + **PROJEDE ÖRNEĞİ**, trade-off slaytından **KAZANILAN / VERİLEN**, h7 kapanış tablosundan **BEDELİ**.

| # | BİR NİTELİK ↔ KARŞISINDAKİ | PROJEDE NEREDE? | KAZANILAN | VERİLEN (BEDEL) | KARAR | ADR |
|---|---|---|---|---|---|---|
| T-1 | **Doğruluk ↔ Gizlilik** | LLM'e gönderilen işlem metninde IBAN, ad-soyad ve adres maskeleniyor | Kişisel veri üçüncü taraf sunucusuna hiç çıkmaz (KS-03) | Modelin bağlamı daralır; makro-F1'de ölçülen **2-4 puanlık** düşüş (ölçüm: 4.5.7) | **Maskeleme zorunlu, fail-closed.** Doğruluk kaybı kabul edilir | ADR-0005 |
| T-2 | **Doğruluk ↔ Maliyet / Gecikme** | Her işlemi LLM'e göndermek mi, önce kuralı denemek mi? | Hibrit zincirde LLM çağrısı **%60-75 azalır**; ay sonu akışı 180 sn yerine ~45 sn | Zincir iki gerçeklemeyi de bakmak zorunda; hata ayıklama iki yerde (h10, Chain "nerede takıldığını izlemek zorlaşır") | **Hibrit zincir:** kural → (eşiğin altındaysa) LLM → `Diger` | ADR-0002 |
| T-3 | **Esneklik ↔ Basitlik** | Her şeyi port arkasına almak (Classifier, Repository, EkstreOkuyucu, Maskeleyici, Rapor) | Çekirdek LLM ve veritabanı olmadan test edilir (KS-06); yeni banka 3 dosya (KS-05) | Sınıf/arayüz sayısı yaklaşık **iki katına** çıkar; okuma yükü artar (h7: "tek gerçeklemeli arayüz bir soyutlama değil, fazladan bir dosyadır") | **Yalnızca iki+ gerçeklemesi olan veya dış dünyaya açılan noktalarda port.** Tek gerçeklemeli adımlarda arayüz açılmaz | ADR-0001 |
| T-4 | **Otomasyon ↔ Denetlenebilirlik** | Ajan ekstreyi kendi görüp kendi sınıflandırıp kendi raporluyor | Kullanıcı hiçbir şey yapmadan ay sonu raporu hazır | Kararların kaynağı görünmezse yanlış kategori sessizce birikir; "Kırık Camlar" (h2) riski | **Her işlem `kaynak` + `guven` + `istemSurumu` ile damgalanır; LLM kararları rapora "gözden geçir" bölümü olarak düşer; Command ile tek komutta geri alınır** | ADR-0007 |
| T-5 | **Performans ↔ Güncellik** | LLM yanıtlarının önbelleğe alınması (aynı açıklama metni tekrar sorulmasın) | Tekrarlayan ödemelerde çağrı ~%40 azalır | Kullanıcı kategoriyi elle düzelttikten sonra önbellek **eski kategoriyi** döndürebilir; Command/undo ile doğrudan çelişir | **Önbellek v1'de kapalı** (ADR-0010 "Reddedildi"). Açılırsa düzeltme komutu önbelleği silmek zorundadır | ADR-0010 |
| T-6 | **Kararlılık (idempotentlik) ↔ Esneklik** | İçe aktarmada dosya hash'i + işlem imzası ile tekrar engeli | Aynı ekstre iki kez işlenmez (KS-08); çift kayıt riski sıfır | Banka ekstreyi düzeltip yeniden yayınlarsa sistem onu "zaten işlendi" sanar; elle `--zorla` bayrağı gerekir | **Hash tabanlı engel varsayılan; `--zorla` yalnızca açık kullanıcı komutuyla ve iz bırakarak** | ADR-0004 |
| T-7 | **Erişilebilirlik ↔ Doğruluk** | LLM çökünce kural tabanlıya düşme | İçe aktarma hiç durmaz (KS-10) | O partide doğruluk LLM seviyesinden kural seviyesine iner (≈0.80 → ≈0.60) | **Düşme otomatik; etkilenen işlemler `KURAL_YEDEK` damgalanır ve raporda ayrı listelenir** | ADR-0002 |
| T-8 | **Test edilebilirlik ↔ Gerçekçilik** | CI'da LLM çağrısı yapılmaması | CI hızlı, ücretsiz, deterministik; her push'ta yeşil/kırmızı net | Gerçek LLM davranışındaki bozulma **CI'da görünmez**; gecikmeli fark edilir | **CI: sözleşme + maskeleme + kural doğruluk regresyonu. LLM ölçümü ayrı komut + haftalık çalıştırma, rapor depoya commit edilir** | ADR-0008 |
| T-9 | **Basitlik ↔ İzlenebilirlik** | İşleme hattı adımlarının program içi olay kanalıyla gevşek bağlanması | Yeni dinleyici (ör. anomali uyarısı) eklenince yayınlayan değişmez (h11) | "Ekstre düşünce ne oluyor?" sorusunun cevabı dinleyicilere dağılır (h11 DİKKAT ET) | **Olay kanalı program içi kalır (mesaj kuyruğu yok); akış 4+1 Süreç görünümünde tek diyagramda belgelenir** | ADR-0011 |

### 4.2.2 Karar tabloları (h12 formatı, + / − / o)

h12'nin dört adımı uygulandı: **01 öncelikleri sırala → 02 seçenekleri yaz → 03 her seçeneği değerlendir → 04 seç ve nedenini yaz.**

#### Karar 1 — Sınıflandırıcı stratejisi

Öncelikler: **1. Doğruluk · 2. Gizlilik · 3. Maliyet/Gecikme**

| SEÇENEK | 1. DOĞRULUK | 2. GİZLİLİK | 3. MALİYET / GECİKME |
|---|---|---|---|
| **A** — Yalnızca kural tabanlı | − Makro-F1 ≈ 0.60; yeni satıcı adlarında kör | + Veri makineden hiç çıkmaz | + Ücretsiz, milisaniye |
| **B** — Yalnızca LLM tabanlı | + Makro-F1 ≈ 0.80 | − Her işlem dışarı çıkar (maskeli olsa da) | − Her işlem ücretli; 3.000 satır ≈ 3 dakika |
| **C** — Hibrit zincir (kural → LLM → Diger) | + Makro-F1 ≈ 0.85 (kuralın kesin eşleşmeleri + LLM'in esnekliği) | o Yalnızca eşleşmeyen %25-40 dışarı çıkar | o Çağrıların %60-75'i düşer |

**KARAR: C.** Doğruluk birinci öncelik; hibrit zincir hem en yüksek makro-F1'i verir hem de dışarı çıkan veri miktarını kendiliğinden azaltarak ikinci önceliği de iyileştirir. A, LLM servisi çöktüğünde devreye giren **yedek** olarak sistemde kalır (KS-10), dolayısıyla hiçbir seçenek boşa gitmez. (Zincir yapısı: h8-h9 Chain of Responsibility.)

#### Karar 2 — Maskelemenin katmanı

Öncelikler: **1. Gizlilik · 2. Clean Architecture uyumu (katman kuralı) · 3. Basitlik**

| SEÇENEK | 1. GİZLİLİK | 2. KATMAN UYUMU | 3. BASİTLİK |
|---|---|---|---|
| **A** — LLM adaptörünün içinde maskele | o Çalışır, ama kural yalnızca o adaptörde; ikinci bir dış servis eklenirse kural tekrar yazılır (DRY ihlali) | − Politika dış halkaya kaçar; iş kuralı altyapıya gömülür | + En az kod |
| **B** — Use-case katmanında `MaskelemePort` + `MaskeleyenSiniflandirici` süsleyicisi | + Kural tek yerde; her giden port için yeniden kullanılır | + Politika içeride, teknoloji dışarıda (h11 Hexagonal) | o Bir port, bir süsleyici, bir sahte gerçekleme |
| **C** — Domain'de: `Islem` nesnesi yalnızca maskeli görünüm versin | + En güçlü koruma (kapsülleme) | + Tam uyumlu | − Rapor ve kullanıcı arayüzü ham veriye hiç erişemez; proje işlevsiz kalır |

**KARAR: B + C'nin sınırlı hâli.** Maskeleme politikası use-case katmanında `MaskelemePort` olarak tanımlanır, `MaskeleyenSiniflandirici` süsleyicisiyle **her** giden sınıflandırıcıyı sarar. Ayrıca `Iban`, `HesapNo` gibi değer nesneleri `maskeliGorunum()` metodu sunar (h2: *"veri bütünlüğü nesnenin işidir"*), ama ham değere erişim repository ve rapor için açık kalır. A reddedildi: gizlilik bir **iş kuralıdır**, teknoloji ayrıntısı değildir. Ayrıntılı tartışma: 4.4.3.

#### Karar 3 — Doğruluk ölçümü nasıl çalışsın?

Öncelikler: **1. Test edilebilirlik · 2. Maliyet · 3. Gerçekçilik**

| SEÇENEK | 1. TEST EDİLEBİLİRLİK | 2. MALİYET | 3. GERÇEKÇİLİK |
|---|---|---|---|
| **A** — Her şey CI testi (LLM dahil) | − LLM deterministik değil; test rastgele kırmızı olur | − Her push ücretli | + En gerçekçi |
| **B** — Her şey ayrı komut, CI'da hiç ölçüm yok | − Kimse çalıştırmazsa regresyon fark edilmez | + Ücretsiz | o |
| **C** — İkiye böl: CI'da deterministik testler, LLM ölçümü ayrı komut + haftalık | + Her push'ta kural regresyonu, sözleşme ve maskeleme yakalanır | + CI ücretsiz | o LLM bozulması en geç 1 hafta gecikmeyle görünür |

**KARAR: C.** Ayrıntı: 4.5.6.

### 4.2.3 Üçgen: Doğruluk — Gizlilik — Maliyet

h12'nin kantin üçgeninin (Hızlı–Ucuz–Lezzetli) projedeki karşılığı:

```mermaid
graph TD
    D["DOGRULUK<br/>(dogru kategori)"]
    G["GIZLILIK<br/>(veri disari cikmasin)"]
    M["MALIYET / GECIKME<br/>(ucuz ve hizli)"]

    D --- G
    G --- M
    M --- D

    S1["Yalnizca LLM, maskesiz:<br/>Dogruluk + Hiz, Gizlilik yok"]
    S2["Yalnizca kural:<br/>Gizlilik + Ucuz, Dogruluk dusuk"]
    S3["SECILEN: Hibrit + maskeleme<br/>Gizlilik tam, Dogruluk yuksek,<br/>bedel: 2-4 puan F1 ve ucret"]

    D -.-> S1
    G -.-> S2
    M -.-> S3
```

**Üç köşeden ancak ikisini tam alabilirsiniz.** Projede gizlilik pazarlık dışıdır (İsterge 4), doğruluk birinci önceliktir; bedel **maliyet/gecikme** ve **2-4 puanlık F1 kaybı** olarak ödenir ve bu bedel ADR-0005'te açıkça yazılıdır.

---

## 4.3 Mimari Karar Kayıtları (ADR)

Biçim: Michael Nygard (2011), h12'de verilen beş bölüm — **Başlık · Durum · Bağlam · Karar · Sonuçlar** — artı arc42 Bölüm 9'un zorunlu kıldığı **Değerlendirilen seçenekler** ve h12 örnek dosyasındaki **Ne zaman yeniden bakılır?**

Dört kural uygulanır (h12): kodla aynı depoda (`docs/adr/`), kısa (bir sayfa), değiştirilmez (karar değişirse yeni ADR yazılır, eskisi "Yerini bıraktı" olur), yalnızca önemli kararlar.

### 4.3.1 ADR indeksi

| NO | BAŞLIK | DURUM | İLGİLİ KALİTE NİTELİĞİ | İLGİLİ TRADE-OFF |
|---|---|---|---|---|
| ADR-0001 | Mimari stil: Clean Architecture (Hexagonal) + Modüler Monolit | Kabul edildi | KN-3, KN-4 | T-3 |
| ADR-0002 | Tek sınıflandırıcı portu, DIP ve hibrit zincir | Kabul edildi | KN-1, KN-4, KN-7 | T-2, T-7 |
| ADR-0003 | Ekstre biçimleri için Adapter + Factory Method | Kabul edildi | KN-3 | T-3 |
| ADR-0004 | İdempotent içe aktarma: dosya hash'i + işlem imzası | Kabul edildi | KN-5 | T-6 |
| ADR-0005 | LLM'e giden veride zorunlu maskeleme (fail-closed) | Kabul edildi | KN-2, KN-1 | T-1 |
| ADR-0006 | Bütçe kuralları için Specification (+ Composite birleşim) | Kabul edildi | KN-3 | T-3 |
| ADR-0007 | Kategori düzeltme ve geri alma için Command + komut geçmişi | Kabul edildi | KN-8, KN-5 | T-4 |
| ADR-0008 | Doğruluk ölçümü ayrı komut; sözleşme ve maskeleme testleri CI'da | Kabul edildi | KN-1, KN-4 | T-8 |
| ADR-0009 | Singleton yerine bağımlılık enjeksiyonu | Kabul edildi | KN-4 | T-3 |
| ADR-0010 | LLM yanıt önbelleği | **Reddedildi** | KN-6, KN-8 | T-5 |
| ADR-0011 | İşleme hattı adımları arasında program içi olay kanalı | Kabul edildi | KN-3, KN-8 | T-9 |

### 4.3.2 ADR yaşam döngüsü

```mermaid
flowchart LR
    A["Onerildi"] --> B["Kabul edildi"]
    A --> C["Reddedildi<br/>(ADR-0010 burada, silinmez)"]
    B --> D["Yerini birakti<br/>(yeni ADR'ye atif)"]
    C -.->|"ayni fikir tekrar gelirse<br/>neden vazgecildigi gorulur"| C
```

---

### ADR-0001 (TAM METİN)

```markdown
# ADR-0001: Mimari stil — Clean Architecture (Hexagonal) + Modüler Monolit

## Durum
Kabul edildi — 2025-12-15

## Bağlam
Kişisel Finans Otomasyon Ajanı; izlenen bir klasöre düşen banka ekstrelerini
(CSV, PDF, farklı bankalar) içe aktarır, işlemleri kategorilendirir, bütçe
aşımında rapor üretir. Sistemin iki ayrı sınıflandırıcısı olacak: kural
tabanlı ve LLM tabanlı. Müfredat isterleri bu ikisinin use-case katmanına
*aynı* şekilde bağlanmasını (DIP) ve aynı sözleşme testini geçmesini
istiyor.

Proje tek geliştirici tarafından, bir dönemde geliştirilecek; tek kullanıcılı
ve yerel makinede çalışacak.

Öncelikler (h12, karar tablosu adım 01):
1. Test edilebilirlik — sınıflandırma ve bütçe kuralları, veritabanı ve LLM
   olmadan sınanabilmeli (KS-06, KS-07).
2. Değiştirilebilirlik — yeni banka biçimi ve ikinci bir sınıflandırıcı,
   iş kurallarına dokunmadan eklenebilmeli (KS-05).
3. Basitlik — tek kişilik ekibin taşıyabileceği işletme yükü.

Ölçeklenebilirlik (KN-9) bilinçli olarak düşük önceliklidir: tek kullanıcı,
ayda birkaç ekstre.

## Değerlendirilen seçenekler
A. **Layered (katmanlı) mimari** — En basit başlangıç; ekip mimariye
   yeniyse uygundur (h11). Ancak iş katmanı veri erişim katmanına doğrudan
   bağlıdır: "kuralı veritabanı olmadan denemek zordur" (h11, DİKKAT ET).
   Bu, 1. önceliğimizle doğrudan çelişir.
B. **Clean Architecture / Hexagonal (Ports & Adapters)** — İş kuralları
   merkezde; veritabanı, dosya sistemi, LLM ve rapor çıktısı portların
   arkasında. Bağımlılık hep dışarıdan içeriye bakar. Bedeli: daha çok
   arayüz ve sınıf (h11).
C. **Mikroservis** — Kesin sınırlar ve bağımsız ölçekleme sağlar; ancak
   "ağ güvenilmezdir" ve "işletme yükü büyüktür: küçük ekip için fazla
   gelir" (h11, DİKKAT ET). Tek kullanıcılı masaüstü bir ajan için ağ
   hataları ve dağıtık veri, karşılığı olmayan bir bedeldir.

## Karar
Sistem **tek uygulama** olarak geliştirilecek; iç yapısı **Clean
Architecture / Hexagonal** olacak, modüllere bölünmesi ise **iş alanlarına
göre (Modüler Monolit)** yapılacaktır.

Katmanlar ve bağımlılık yönü:

    adapters (csv, pdf, sqlite, llm, cli)  ──┐
                                             ├──► usecase (application)  ──► domain
    arayuz / cli / dosya izleyici           ──┘

- `domain`: Islem, Kategori, Para, Butce, ButceKurali. Hiçbir teknolojiyi
  tanımaz.
- `usecase`: EkstreIceAktar, IslemleriSiniflandir, ButceKontrolEt,
  RaporUret, KategoriDuzelt. Yalnızca port arayüzlerine bağlıdır.
- Portlar (usecase'in tanımladığı arayüzler): SiniflandiriciPort,
  IslemDeposu, EkstreOkuyucu, MaskelemePort, RaporCikti.
- `adapters`: Bu portların teknolojiye bağlı gerçeklemeleri.

Modüller (iş alanına göre, teknik katmana göre değil): `ekstre`,
`siniflandirma`, `butce`, `raporlama`, `ortak`. Her modül dışarıya tek bir
API açar; modül içi sınıflar dışarıdan kullanılmaz.

Mikroservis **reddedilmiştir**.

Erozyonu önlemek için (h1: "Belgelenmemiş mimari sessizce erozyona uğrar"):
bağımlılık yönünü doğrulayan otomatik bir test yazılacaktır — `domain` ve
`usecase` paketleri `adapters` paketlerini import ediyorsa test kırmızı olur.

## Sonuçlar
+ Çekirdek, bellek içi depo ve sahte sınıflandırıcı ile veritabanı ve ağ
  olmadan test edilir (KS-06, 10 saniyeden kısa).
+ LLM sağlayıcısı veya veritabanı değişirse yalnızca ilgili adaptör
  değişir; `domain` ve `usecase` sıfır satır değişir (KS-05).
+ İki sınıflandırıcı aynı porta takılabildiği için İsterge 1 doğrudan
  karşılanır (bkz. ADR-0002).
+ Tek uygulama: kurulumu ve işletmesi kolaydır, ağ hatası sınıfı hiç
  oluşmaz.
− Sınıf ve arayüz sayısı yaklaşık iki katına çıkar; basit bir
  "oku-kaydet" akışı için fazla gelir (T-3). Bu yüzden port yalnızca iki+
  gerçeklemesi olan veya dış dünyaya açılan noktalarda açılır; tek
  gerçeklemeli adımlar için arayüz yazılmaz (h7: "tek gerçeklemeli arayüz
  bir soyutlama değil, fazladan bir dosyadır").
− Modül sınırını araç değil disiplin korur (h11); bu yüzden bağımlılık
  yönü testi ve kod incelemesi zorunlu kılındı.
− Modüller ayrı ayrı ölçeklenemez. Bu bedel, KN-9'un düşük öncelikli
  olması nedeniyle kabul edilmiştir.

## Ne zaman yeniden bakılır?
(a) Sistem çok kullanıcılı hale gelir ve içe aktarma ile raporlama ayrı
ölçeklenmek zorunda kalırsa; (b) aylık işlem sayısı 50.000'i geçer ve
içe aktarma ayrı bir sürece çıkarılması gerekirse, Modüler Monolit'ten
ayrı servislere geçiş yeniden değerlendirilecektir.
```

---

### ADR-0002 (TAM METİN)

```markdown
# ADR-0002: Tek sınıflandırıcı portu, DIP ve hibrit zincir

## Durum
Kabul edildi — 2025-12-15

## Bağlam
Müfredat isteri açıkça şunu söylüyor: *"Use-case katmanı tek bir
sınıflandırıcı portuna bağlıdır; kural tabanlı ve LLM tabanlı
sınıflandırıcılar aynı sözleşme testini geçer (DIP)."*

İki gerçeklemenin nitelikleri farklıdır:

| | Kural tabanlı | LLM tabanlı |
|---|---|---|
| Doğruluk (altın küme) | makro-F1 ≈ 0.60 | makro-F1 ≈ 0.80 |
| Gecikme | < 1 ms | 150–800 ms / istek |
| Maliyet | 0 | istek başına ücret |
| Determinizm | Tam | Yok (temperature=0 ile yaklaşık) |
| Ağ gerektirir mi? | Hayır | Evet |
| Yeni satıcı adı | Kör (kural yazılmalı) | Genelleştirir |

Öncelikler: 1. Doğruluk · 2. Gizlilik · 3. Maliyet/Gecikme (bkz. 4.2.2,
Karar 1).

Ek kısıt: LLM sağlayıcısı kesintiye girdiğinde sistemin durmaması
gerekiyor (KS-10).

## Değerlendirilen seçenekler
A. **Yalnızca kural tabanlı.** Ücretsiz, deterministik, veri hiç dışarı
   çıkmaz. Ancak makro-F1 ≈ 0.60; yeni satıcı adlarında kör kalır ve
   müfredatın "iki sınıflandırıcıyı karşılaştır" isterini karşılamaz.
B. **Yalnızca LLM tabanlı.** En esnek, ama her işlem ücretli ve dışarı
   çıkar; LLM çöktüğünde sistem tamamen durur.
C. **Hibrit zincir (Chain of Responsibility):** istek önce
   `KuralTabanliSiniflandirici` halkasına gider; eşleşme yoksa veya güven
   skoru eşiğin altındaysa `LlmSiniflandirici` halkasına devreder; o da
   emin değilse `VarsayilanSiniflandirici` ("Diger") halkası yakalar.
D. **Use-case içinde `if (ayar == "llm") ... else ...`.** Reddedildi: bu,
   hocanın OCP ihlal belirtisi olarak saydığı tip kontrolü yapan if/else
   zinciridir (h2) ve DIP isterini doğrudan ihlal eder.

## Karar
`usecase` katmanı **tek bir port** tanımlar:

    SiniflandiriciPort:
        siniflandir(MaskeliIslem) -> SiniflandirmaSonucu
        # SiniflandirmaSonucu: kategori, guven (0..1), kaynak, istemSurumu

Use-case sınıfı bu porta **kurucudan** bağımlılık enjeksiyonuyla bağlanır;
içinde asla `new LlmSiniflandirici()` yazılmaz (h2, DIP ihlal belirtisi) ve
`instanceof` / `isinstance` kontrolü bulunmaz (h2, LSP ihlal belirtisi).
Use-case kodunda "llm" veya "kural" kelimesi hiç geçmez — bu, kod
incelemesinde kontrol listesi maddesidir (h8-h9: *"Kumanda sınıfında
Projeksiyon ya da Isik kelimesi hiç geçmiyor"*).

Seçenek **C** benimsenir: zincir **composition root'ta** (bağımlılık
kurulumunda) tek satırda kurulur, use-case yalnızca ilk halkayı tanır:

    ilkHalka = KuralTabanliSiniflandirici(esik=0.75)
    ilkHalka.sonraki(MaskeleyenSiniflandirici(LlmSiniflandirici()))
            .sonraki(VarsayilanSiniflandirici())

Zincirin sonunda **her zaman yakalayan bir varsayılan halka** bulunur
(h8-h9 DİKKAT ET: "zincirin sonunda kimse işlemezse istek sahipsiz
kalabilir").

LLM halkası hata verirse veya 10 saniyede yanıt vermezse en çok 2 yeniden
denemeden sonra zincir kural tabanlı sonucu `KURAL_YEDEK` damgasıyla
kullanır (KS-10).

**Sözleşme testi:** Tek bir parametrik `SiniflandiriciSozlesmeTesti` sınıfı
yazılır ve `KuralTabanliSiniflandirici`, `LlmSiniflandirici` (sahte LLM
istemcisiyle), `MaskeleyenSiniflandirici` ve `VarsayilanSiniflandirici`
gerçeklemelerinin **hepsine** uygulanır. Test ettiği sözleşme maddeleri:
1. Her zaman geçerli bir `SiniflandirmaSonucu` döner; `null` dönmez.
2. `guven` değeri her zaman 0..1 aralığındadır.
3. Boş veya anlamsız açıklama verildiğinde istisna fırlatmaz, düşük
   güvenli bir sonuç döner.
4. Aynı girdi iki kez verildiğinde kategori değişmez (LLM için
   `temperature=0` ve sahte istemci ile).
5. Hiçbir gerçekleme "desteklenmiyor" hatası fırlatmaz.

## Sonuçlar
+ İsterge 1 doğrudan karşılanır; use-case iki gerçeklemeyle **hiç
  değişmeden** iki kez kurulur (h11, HexagonalDemo'nun projedeki karşılığı).
+ Doğruluk karşılaştırması (4.5) aynı port üzerinden, veritabanı ve dosya
  izleyici kurmadan yapılabilir (KS-07).
+ Hibrit zincirde LLM çağrısı %60-75 azalır; hem maliyet hem gecikme hem
  de dışarı çıkan veri miktarı düşer (T-2).
+ Yeni bir sınıflandırıcı (ör. yerel küçük model) eklemek yalnızca yeni bir
  halka + composition root'ta bir satır demektir (OCP).
− İstemci (composition root) tüm gerçeklemeleri tanımak ve doğru sırayı
  kurmak zorundadır; seçim yükü oraya geçer (h7, Strategy'nin bedeli).
− Zincirde bir işlemin hangi halkada karara bağlandığını izlemek zorlaşır
  (h8-h9 DİKKAT ET). Karşı önlem: her halka karar logu üretir ve sonuçta
  `kaynak` alanı zorunludur (KS-11).
− LLM halkası ücretli ve yavaştır; kural eşiği (0.75) yanlış ayarlanırsa ya
  doğruluk ya maliyet bozulur. Eşik, altın küme üzerinde kalibre edilir ve
  ölçüm raporunda belgelenir.

## Ne zaman yeniden bakılır?
(a) Kural tabanlı sınıflandırıcının makro-F1'i 0.75'i geçerse, LLM
halkasının maliyet/fayda dengesi yeniden değerlendirilecektir;
(b) yerel (makinede çalışan) bir model kullanılabilir hale gelirse,
maskeleme bedelinin (T-1) ortadan kalkıp kalkmadığı yeniden ölçülecektir.
```

---

### ADR-0003 — Ekstre biçimleri için Adapter + Factory Method
**Durum:** Kabul edildi. **Bağlam:** CSV, PDF ve farklı bankaların kolon düzenleri birbirinden bağımsız değişir; `if (banka == "garanti") ... else if ...` zinciri hem OCP ihlalidir (h2) hem de KS-05'i imkânsız kılar. **Değerlendirilen seçenekler:** (A) tek parametrik ayrıştırıcı + yapılandırma dosyası — basit ama PDF ve CSV'nin ortak parametre kümesi yok, (B) her biçim için ayrı `EkstreOkuyucu` adaptörü + biçimi seçen bir fabrika metodu, (C) zincir (her okuyucuya "destekliyor musun?" sor). **Karar:** B seçildi; ortak CSV normalizasyonu bir `AbstractCsvEkstreOkuyucu` soyut sınıfında paylaşılır (h2: ortak kod paylaşılacaksa abstract class), fabrika `EkstreOkuyucuFabrikasi.olustur(dosya)` ile tek noktada seçim yapar. **Sonuçlar:** + Yeni banka = yeni sınıf + bir kayıt satırı, use-case sıfır değişiklik (KS-05); + ayrıştırma hataları tek sınıfta izole; − sınıf sayısı banka sayısıyla doğrusal artar (h10, Adapter'ın bedeli); − PDF ayrıştırma kırılgandır ve riskler listesine (arc42 Bölüm 11) yazılır. **Ne zaman yeniden bakılır?** Beşten fazla banka desteklenmesi gerekirse yapılandırma tabanlı kolon eşlemesi (seçenek A) yeniden değerlendirilecektir.

### ADR-0004 — İdempotent içe aktarma: dosya hash'i + işlem imzası
**Durum:** Kabul edildi. **Bağlam:** İsterge 3 "aynı ekstre iki kez işlenmez" diyor; kullanıcı aynı dosyayı yanlışlıkla iki kez kopyalayabilir, dosya adı da değişmiş olabilir. **Değerlendirilen seçenekler:** (A) dosya adına göre engelleme — ad değişirse çalışmaz, (B) dosya içeriğinin SHA-256 hash'i, (C) hash + işlem düzeyinde imza (tarih+tutar+normalize açıklama+hesap). **Karar:** C; dosya hash'i `IslenmisEkstre` tablosunda tutulur, ayrıca her işlem için imza benzersiz kısıt olarak tanımlanır — böylece kısmen örtüşen ekstrelerde de çift kayıt oluşmaz. İdempotentlik **bir iş kuralıdır**, bu yüzden use-case katmanında yaşar; depo adaptörü yalnızca saklar ve getirir (h11: "veri erişim kural bilmez"). **Sonuçlar:** + KS-08 karşılanır, LLM'e gereksiz ücretli istek gitmez; + yeniden işleme güvenli hale gelir; − banka ekstreyi düzeltip yeniden yayınlarsa sistem onu "zaten işlendi" sanar, `--zorla` bayrağı gerekir (T-6); − imza normalizasyonu yanlışsa farklı işlemler aynı sanılabilir, bu yüzden normalizasyon fonksiyonu ayrı birim testine sahiptir. **Ne zaman yeniden bakılır?** Bankalar aynı işlem için kararlı bir referans numarası sağlamaya başlarsa, imza yerine o kullanılacaktır.

### ADR-0005 — LLM'e giden veride zorunlu maskeleme (fail-closed)
**Durum:** Kabul edildi. **Bağlam:** İsterge 4 gizliliği açık bir kalite niteliği olarak koyuyor; ekstre satırları IBAN, kart numarası, ad-soyad, adres ve telefon içerebilir ve LLM sağlayıcısı üçüncü bir taraftır. **Değerlendirilen seçenekler:** (A) maskelemeyi LLM adaptörünün içine koymak, (B) use-case katmanında `MaskelemePort` + `MaskeleyenSiniflandirici` süsleyicisi, (C) hiç maskelememek ve kullanıcıyı uyarmak. **Karar:** B (ayrıntılı gerekçe 4.4.3). Maskeleme **fail-closed** çalışır: maskeleme başarısız olursa istek gönderilmez, kural tabanlıya düşülür (KS-04). Süsleyici zincirinde maskeleme **en dışta** olmalıdır; aksi hâlde maskelenmemiş veri önbelleğe veya loga düşebilir (h10, Decorator sıra uyarısı). **Sonuçlar:** + Kişisel veri dışarı hiç çıkmaz (KS-03); + politika tek yerde, her giden port için yeniden kullanılabilir; − doğruluk 2-4 puan düşer (T-1); − maskeleme bir süzgeçtir, %100 kesin değildir, bu yüzden "riskler ve teknik borç" bölümünde kalıcı bir risk olarak listelenir. **Ne zaman yeniden bakılır?** Yerel bir model kullanılabilir hâle gelirse maskeleme zorunluluğu (ve doğruluk bedeli) yeniden değerlendirilecektir.

### ADR-0006 — Bütçe kuralları için Specification (+ Composite birleşim)
**Durum:** Kabul edildi. **Bağlam:** Bütçe kuralları ("market kategorisinde aylık 5.000 TL'yi aşarsa", "aylık toplam gelirin %40'ını aşarsa") çoğalacak ve birleşecek; rapor üreticide büyüyen if/else zinciri OCP ihlalidir. **Değerlendirilen seçenekler:** (A) rapor üreticide doğrudan koşullar, (B) her kural için ayrı `ButceKurali` nesnesi (Specification) + `VeKurali`/`VeyaKurali`/`DegilKurali` bileşimleri (Composite), (C) kuralları bir ifade dilinde yazıp yorumlamak (Interpreter) — küçük proje için aşırı. **Karar:** B; kurallar yan etkisiz saf fonksiyonlar gibi davranır (h1, fonksiyonel paradigma) ve `ButceKuraliBuilder` ile zincirleme kurulur, böylece 7 parametreli teleskop kurucudan kaçınılır (h7). **Sonuçlar:** + Yeni kural = yeni sınıf, rapor üretici değişmez; + her kural ayrı ayrı test edilir; − arayüzler soyutlaşır, basit bir eşik kontrolü için sınıf açmak fazla gelebilir (h10, Composite'in bedeli). **Ne zaman yeniden bakılır?** Kullanıcının kendi kurallarını metin olarak yazması istenirse Interpreter (seçenek C) yeniden gündeme gelecektir.

### ADR-0007 — Kategori düzeltme ve geri alma için Command + komut geçmişi
**Durum:** Kabul edildi. **Bağlam:** Otomasyonun denetlenebilir kalması gerekiyor (T-4); kullanıcı yanlış kategoriyi düzeltebilmeli ve düzeltmeyi geri alabilmelidir. **Değerlendirilen seçenekler:** (A) doğrudan `repo.kategoriGuncelle(...)` çağrısı — geri alınamaz, iz bırakmaz, (B) `Komut` arayüzü (`calistir()` / `geriAl()`) + `KomutGecmisi` yığını, (C) tam olay kaynaklı (event sourcing) model — bu ölçek için aşırı. **Karar:** B; `KategoriDuzeltKomutu` eski kategoriyi saklayıp `geriAl()`'da geri yazar, toplu düzeltmeler `MakroKomut` ile ters sırada geri alınır. Komut geçmişi kalıcı olarak loglanır, böylece her işlemin `kaynak` alanı (KURAL / LLM / ELLE) ile birlikte KS-11 karşılanır. Komut çalıştırıcı sınıfta somut depo adı geçmez; yalnızca `Komut` arayüzü tanınır (h8-h9 DİKKAT). **Sonuçlar:** + Geri alma ve denetim izi; + elle etiketlenen işlemler altın kümeyi büyütmek için doğal bir kaynak olur (4.5.1); − her küçük işlem için ayrı sınıf (h8-h9 bedeli); − komut geçmişi LLM önbelleğiyle doğrudan çelişir (T-5, ADR-0010'un reddedilme gerekçelerinden biri). **Ne zaman yeniden bakılır?** Kullanıcı "son 10 düzeltmeyi topluca geri al" gibi istekler yaparsa geçmişin kalıcı ve dallanabilir hâli değerlendirilecektir.

### ADR-0008 — Doğruluk ölçümü ayrı komut; sözleşme ve maskeleme testleri CI'da
**Durum:** Kabul edildi. **Bağlam:** LLM çağrıları ücretli, yavaş ve tam deterministik değil; buna rağmen İsterge 4 "iki sınıflandırıcının doğruluğu etiketli veriyle karşılaştırılır" diyor ve ölçüm tekrarlanabilir olmalı. **Değerlendirilen seçenekler:** (A) LLM dahil her ölçümü CI testi yapmak, (B) her şeyi elle çalıştırılan komuta bırakmak, (C) ikiye bölmek. **Karar:** C — CI'da her push'ta çalışanlar: sözleşme testi (KS-07), maskeleme sızıntı testleri (KS-03/KS-04), idempotentlik testi (KS-08), bağımlılık yönü testi ve **kural tabanlı doğruluk regresyon testi** (deterministik, ağsız; eşik: makro-F1 ≥ 0.60 ve önceki sürümden 0.03'ten fazla düşmemek). LLM ölçümü `olcum dogruluk` komutuyla haftalık/manuel çalışır, çıktısı `docs/kalite/dogruluk-raporu.md` olarak depoya commit edilir (h6, doc-as-code). **Sonuçlar:** + CI hızlı, ücretsiz, rastgele kırmızı olmaz; + ölçüm sonuçları sürümlenir ve karşılaştırılabilir; − gerçek LLM davranışındaki bozulma en geç bir hafta gecikmeyle görünür (T-8). **Ne zaman yeniden bakılır?** Ücretsiz/yerel bir model ile ölçüm mümkün olursa LLM ölçümü de CI'a alınacaktır.

### ADR-0009 — Singleton yerine bağımlılık enjeksiyonu
**Durum:** Kabul edildi. **Bağlam:** Depo, sınıflandırıcı, LLM istemcisi ve yapılandırma gibi nesnelerin uygulama boyunca tek örnek olması isteniyor; akla gelen ilk çözüm Singleton. **Değerlendirilen seçenekler:** (A) `getInstance()` ile Singleton, (B) composition root'ta tek örnek yaratıp kurucudan enjekte etmek, (C) karışık kullanım. **Karar:** B. Hocanın üç uyarısı doğrudan gerekçedir (h8-h9): Singleton gizli küresel değişkendir, testler birbirinin bıraktığı durumu görür ve "en çok yanlış kullanılan kalıptır; kolay erişim için kullanma". Singleton yalnızca gerçekten tek olması gereken ve durum taşımayan tek bir yerde — uygulama ayarlarını okuyan bileşen — düşünülmüş, o da enjekte edilebilir bırakılmıştır. **Sonuçlar:** + Testlerde sahte depo ve sahte sınıflandırıcı sorunsuz takılır (KS-06); + maskeleme davranışı sahte LLM istemcisiyle doğrulanabilir; − composition root büyür ve okunması bir noktada zorlaşır; − her bağımlılığı elle geçirmek biraz tören gerektirir. **Ne zaman yeniden bakılır?** Composition root 150 satırı geçerse hafif bir DI konteyneri değerlendirilecektir.

### ADR-0010 — LLM yanıt önbelleği
**Durum:** **Reddedildi** (silinmez; aynı fikir tekrar gündeme geldiğinde neden vazgeçildiği görülsün diye saklanır — h12). **Bağlam:** Tekrarlayan ödemelerde (aynı market, aynı abonelik) LLM'e aynı metin defalarca gidiyor; bir `OnbellekliSiniflandirici` süsleyicisi çağrıların ~%40'ını eleyebilir. **Değerlendirilen seçenekler:** (A) önbellek yok, (B) süreli (TTL) önbellek, (C) önbellek + kategori düzeltildiğinde ilgili anahtarı silme. **Karar:** v1 için **A**. Gerekçe: önbellek, kullanıcı kategoriyi Command ile düzelttikten sonra eski kategoriyi döndürerek ADR-0007'nin denetlenebilirlik kazanımını bozar (T-5); ayrıca önbellek anahtarı maskelenmemiş metinden üretilirse ham kişisel veri diske yazılır — doğrudan KS-03 ihlali. Performans birinci öncelik olmadığı için kazanç bedeli karşılamıyor. **Sonuçlar:** + Basitlik ve gizlilik korunur, düzeltmeler anında etkili olur; − ay sonu LLM akışı daha yavaş ve daha pahalı kalır. **Ne zaman yeniden bakılır?** Aylık işlem sayısı 2.000'i geçer veya LLM maliyeti rahatsız edici olursa, **yalnızca seçenek C** (düzeltmede anahtarı silen, anahtarı maskeli metinden üreten önbellek) yeniden değerlendirilecektir.

### ADR-0011 — İşleme hattı adımları arasında program içi olay kanalı
**Durum:** Kabul edildi. **Bağlam:** İsterge 3 adımların ayrı olmasını istiyor; adımlar birbirini doğrudan çağırırsa yeni bir dinleyici (ör. anomali uyarısı) eklemek mevcut sınıfları değiştirmeyi gerektirir (h11, Observer kötü örneği). **Değerlendirilen seçenekler:** (A) doğrudan çağrı zinciri, (B) program içi `OlayKanali` sınıfı, (C) gerçek mesaj kuyruğu (RabbitMQ vb.). **Karar:** B. Olaylar geçmiş zamanla adlandırılır: `EkstreBulundu`, `EkstreIceAktarildi`, `IslemlerSiniflandirildi`, `ButceAsildi`. C reddedildi: tek kullanıcılı yerel bir ajan için işletme yükü karşılıksız (h11). **Sonuçlar:** + Yeni dinleyici eklenince yayınlayan sınıf değişmez; + yavaş raporlama içe aktarmayı bekletmez; − "ekstre düşünce ne oluyor?" sorusunun cevabı dinleyicilere dağılır (T-9), karşı önlem olarak akış 4+1 Süreç görünümünde tek bir sıra diyagramıyla belgelenir; − abonelikler kapanışta sonlandırılmazsa kaynak sızar (h8-h9 DİKKAT ET), bu da teste bağlanmıştır. **Ne zaman yeniden bakılır?** Adımların ayrı süreçlerde çalışması gerekirse gerçek bir kuyruk değerlendirilecektir (ADR-0001'in yeniden bakma koşuluyla birlikte).

---

## 4.4 Gizlilik ve Maskeleme (İsterge 4)

### 4.4.1 Ne maskelenir?

Maskeleme kapsamı, bir banka ekstresi satırında gerçekten bulunabilecek alanlara göre belirlendi. Kapsam dışı bırakılanlar da **açıkça** yazıldı; çünkü aşırı maskeleme doğruluğu gereksiz yere düşürür (T-1).

| # | ALAN | ÖRNEK (sentetik) | YER TUTUCU | NEDEN RİSKLİ? | TESPİT YÖNTEMİ |
|---|---|---|---|---|---|
| 1 | **IBAN** | `TR33 0006 1005 1978 6457 8413 26` | `<IBAN_1>` | Hesabı ve bankayı doğrudan kimliklendirir | Düzenli ifade: `TR` + 24 rakam, boşluklu/boşluksuz; mod-97 doğrulaması |
| 2 | **Kart numarası** | `5406 6701 2345 6789` | `<KART_1>` | Ödeme aracı; sızarsa doğrudan zarar | 13-19 haneli dizi + **Luhn** kontrolü (yanlış pozitifi azaltır) |
| 3 | **Ad-soyad** | `AHMET BARAN UCAR` | `<AD_1>` | Kimlik | Havale/EFT açıklamalarındaki `ALICI:` / `GONDEREN:` anahtar sözcükleri + ad-soyad sözlüğü + büyük harf desen kuralı |
| 4 | **Telefon** | `+90 532 111 22 33`, `0532 1112233` | `<TEL_1>` | Kimlik + iletişim | Düzenli ifade: `+90`/`0` + 10 hane, ayraç toleranslı |
| 5 | **Adres** | `ATATURK MAH. 15. SOK NO:7 KECIOREN` | `<ADRES_1>` | Konum | Anahtar sözcük listesi (`MAH.`, `SOK`, `CAD`, `NO:`, `DAIRE`, il/ilçe sözlüğü) |
| 6 | **Hesap / müşteri no** | `1234567-350`, `MUSTERI NO: 88211` | `<HESAP_1>` | Kimliklendirir | Anahtar sözcük + 6-12 haneli dizi |
| 7 | **TCKN / VKN** | `12345678901` | `<KIMLIK_1>` | En hassas kimlik | 11 hane + TCKN sağlama algoritması; 10 hane + VKN deseni |
| 8 | **E-posta** | `ad.soyad@ornek.com` | `<EPOSTA_1>` | Kimlik | Standart e-posta düzenli ifadesi |

**Bilinçli olarak maskelenmeyenler ve gerekçesi:**

| ALAN | NEDEN MASKELENMİYOR? |
|---|---|
| Satıcı / işyeri adı (`MIGROS`, `SHELL`, `NETFLIX`) | Sınıflandırmanın **asıl sinyali** budur; maskelenirse LLM'in işi kalmaz. Kişisel veri değildir |
| Tutar | Kategori tahmininde güçlü yardımcı sinyal (3 TL ≠ 3.000 TL); tek başına kimliklendirmez |
| Tarih (gün/ay) | Periyodik ödeme tespiti için gerekli; yıl ve gün birleşimi hassas değil |
| Para birimi, işlem tipi (POS/EFT/Otomatik ödeme) | Kimliklendirmez, doğruluğa katkısı yüksek |

> **Not (arc42 Bölüm 11'e gidecek risk):** Satıcı adı maskelenmediği için, nadir de olsa bir şahsın adını taşıyan bir işyeri (`AHMET USTA KEBAP`) adı dışarı çıkabilir. Bu kabul edilen bir artık risktir ve riskler listesinde yazılıdır.

### 4.4.2 Nasıl maskelenir? — Düzenli ifade + yer tutucu token + geri eşleme tablosu

Üç adımlı bir boru hattı:

**1. Tespit (düzenli ifade + doğrulama).** Her alan türü için bir `Dedektor` nesnesi vardır (yine Specification benzeri, yan etkisiz saf fonksiyon — h1). Yalnızca düzenli ifade yeterli değildir: IBAN için mod-97, kart için Luhn, TCKN için sağlama algoritması çalıştırılır. Bu, "16 haneli sipariş numarası"nın kart sanılmasını engeller.

**2. Yer tutucu token ataması.** Her tespit, türüne göre `<TUR_n>` biçiminde bir token ile değiştirilir. `n`, **parti (batch) içinde tür bazlı artan sayaçtır** ve aynı ham değer aynı parti içinde **aynı** token'ı alır. Bu kritik: model "bu iki işlem aynı kişiye gitmiş" ilişkisini kurabilsin diye tutarlılık korunur, ama kişinin kim olduğu dışarı çıkmaz.

**3. Geri eşleme tablosu (`MaskelemeOturumu`).** `token → ham değer` eşlemesi **yalnızca bellekte**, tek bir istek/parti ömrü boyunca tutulur. Kurallar (hepsi test edilir):
- Diske **yazılmaz**, veritabanına **kaydedilmez**, loga **basılmaz**.
- Oturum nesnesi `with` bloğu / `try-finally` ile kapatılır ve kapanışta tablo temizlenir.
- Demaskeleme yalnızca **LLM'den dönen yanıtın** kullanıcıya gösterilecek kısmında ve yalnızca aynı oturum içinde yapılır. LLM yanıtında beklenmeyen bir token varsa demaskeleme yapılmaz, hata loglanır.

```mermaid
sequenceDiagram
    participant UC as "Use-Case: IslemleriSiniflandir"
    participant MS as "MaskeleyenSiniflandirici (Decorator)"
    participant MP as "MaskelemePort gerceklemesi"
    participant OT as "MaskelemeOturumu (bellek)"
    participant LA as "LlmSiniflandirici (Adapter)"
    participant LLM as "LLM Saglayicisi (HTTPS)"

    UC->>MS: siniflandir(islem)
    MS->>MP: maskele(islem.aciklama)
    MP->>OT: token uret ve esle
    OT-->>MP: "<AD_1> hesabina <IBAN_1> EFT"
    MP-->>MS: MaskeliIslem
    Note over MS: Maskeleme basarisizsa<br/>BURADA DURULUR (fail-closed)
    MS->>LA: siniflandir(MaskeliIslem)
    LA->>LLM: istek (yalnizca maskeli metin)
    LLM-->>LA: {"kategori": "Transfer", "guven": 0.82}
    LA-->>MS: SiniflandirmaSonucu
    MS->>OT: (gerekirse) yanitta token demaskele
    MS-->>UC: SiniflandirmaSonucu
    Note over OT: Oturum kapanir,<br/>geri esleme tablosu silinir
```

Sözde kod (arayüz sözleşmesi, h4-h5: açık arayüzler belgelenir):

```
# usecase/portlar/maskeleme.py  -- PORT (iş kuralı tarafında yaşar)
class MaskelemePort(Protocol):
    def maskele(self, metin: str, oturum: MaskelemeOturumu) -> str: ...
    def demaskele(self, metin: str, oturum: MaskelemeOturumu) -> str: ...
    # SÖZLEŞME:
    #  - Dönen metinde hiçbir dedektörün deseni eşleşmemelidir (MUST).
    #  - Aynı ham değer, aynı oturumda aynı token'ı almalıdır (MUST).
    #  - demaskele(maskele(x)) == x olmalıdır (round-trip, MUST).
    #  - Oturum kapandıktan sonra demaskele çağrısı hata vermelidir (MUST).
```

### 4.4.3 Bu bileşen hangi katmanda yaşar? (Tartışma)

Bu, bölümün en çok tartışılması gereken mimari kararıdır. Üç aday:

**Seçenek A — Maskeleme LLM adaptörünün içinde.**
Savunma: "Maskeleme yalnızca LLM'e giderken gerekli; dolayısıyla LLM'e özgü bir ayrıntıdır, dış halkada yaşamalı." Bu görüş, Clean Architecture'ın "teknolojiye özgü şeyler dışarıda" kuralına ilk bakışta uyuyor.
Karşı argümanlar:
1. **Gizlilik bir politikadır, bir teknoloji ayrıntısı değildir.** Hoca mimariyi "Ne / Nasıl / Neden" üçlüsüyle tanımlıyor (h1). Maskeleme "Ne"ye aittir: *sistem kişisel veriyi dışarı çıkarmamalıdır*. Politikalar Clean Architecture'da **içeride** yaşar.
2. **DRY ihlali ve tekrarlanan risk.** Yarın bir "rapor e-postayla gönderilsin" adaptörü veya bir bulut yedekleme adaptörü eklenirse, aynı kuralı sıfırdan yeniden yazmak gerekir — ve biri unutulur. Hocanın DRY altı yolundan "nesneler ve soyutlama" maddesi tam buraya oturur (h2).
3. **Test edilebilirlik.** Maskeleme adaptörün içinde olursa, maskelemeyi test etmek gerçek LLM istemcisini ayağa kaldırmayı gerektirir — KS-06 ile çelişir.
4. **Sözleşme testi kapsamı.** Maskeleme adaptörün özel bir ayrıntısı olursa, "her sınıflandırıcı aynı sözleşmeyi geçer" testinde maskeleme davranışı sınanamaz.

**Seçenek C — Domain'de: `Islem` nesnesi yalnızca maskeli görünüm versin.**
Savunma: En güçlü kapsülleme; hocanın `private yas + setYas()` örneğindeki "veri bütünlüğü nesnenin işidir" ilkesinin en saf hâli (h2).
Karşı argüman: Rapor ekranı, kullanıcı düzeltme akışı ve yerel veritabanı **ham veriye ihtiyaç duyar**. Domain nesnesi ham değeri hiç vermezse sistem kendi kullanıcısına da körleşir. Maskeleme, verinin kendi doğasına ait bir özellik değil, **belirli bir dışa akışa** uygulanan bir politikadır.

**Seçenek B (SEÇİLEN) — Use-case katmanında `MaskelemePort`, uygulaması `MaskeleyenSiniflandirici` süsleyicisiyle takılır.**

- Port arayüzü (`MaskelemePort`) ve politika kararı (`hangi alanlar maskelenir`, `fail-closed`) **`usecase` katmanında** tanımlanır — çünkü bu bir iş kuralıdır.
- Düzenli ifadelerin ve algoritmaların somut gerçeklemesi (`TurkceFinansMaskeleyici`) **`adapters` katmanındadır** — çünkü bunlar değişebilir teknik ayrıntılardır (yeni bir banka yeni bir hesap no biçimi getirebilir).
- Uygulanış biçimi bir **Decorator**'dır (h10): `MaskeleyenSiniflandirici`, `SiniflandiriciPort`'u gerçekler ve sardığı herhangi bir sınıflandırıcıya yalnızca maskeli veri geçirir. Böylece **use-case hiçbir şey bilmez**: o sadece porta konuşur, DIP korunur (ADR-0002).
- Zincirdeki yeri composition root'ta kurulur ve **en dışta** olmalıdır (h10 DİKKAT ET: "sarma sırası sonucu etkiliyorsa hata yapmak kolaydır").

```mermaid
flowchart LR
    subgraph DOM["domain (teknolojisiz)"]
        VO["Islem, Iban, HesapNo<br/>maskeliGorunum()"]
    end
    subgraph UC["usecase (politika)"]
        U1["IslemleriSiniflandir"]
        P1["SiniflandiriciPort"]
        P2["MaskelemePort<br/>(POLITIKA BURADA)"]
        D1["MaskeleyenSiniflandirici<br/>(Decorator)"]
    end
    subgraph AD["adapters (teknoloji)"]
        A1["TurkceFinansMaskeleyici<br/>(duzenli ifadeler)"]
        A2["LlmSiniflandirici"]
        A3["KuralTabanliSiniflandirici"]
    end

    U1 --> P1
    D1 -.->|"gerceklestirir"| P1
    D1 --> P2
    D1 --> P1
    A1 -.->|"gerceklestirir"| P2
    A2 -.->|"gerceklestirir"| P1
    A3 -.->|"gerceklestirir"| P1
    U1 --> VO

    AD -->|"bagimlilik ICERI bakar"| UC
    UC --> DOM
```

**Kararın tek cümlelik gerekçesi (ADR-0005'e giden):** *Maskeleme politikası use-case katmanında, maskeleme tekniği adaptör katmanında yaşar; böylece gizlilik kuralı tek yerde tanımlanır, teknolojiden bağımsız test edilir ve her yeni dış servis adaptörü kuralı otomatik olarak devralır.*

### 4.4.4 Maskelemenin doğruluğu nasıl test edilir?

| # | TEST | TÜR | NE YAPAR? | GEÇME ÖLÇÜTÜ |
|---|---|---|---|---|
| M-01 | Altın desen testi | Birim | 60+ sentetik örnek (boşluklu/boşluksuz IBAN, +90/0 telefon, Luhn geçen/geçmeyen 16 hane, `ALICI: AD SOYAD`, adres) üzerinde maskeleme | Her örnekte beklenen token üretilir; **yanlış negatif = 0** |
| M-02 | Yanlış pozitif testi | Birim | Maskelenmemesi gerekenler (satıcı adı, tutar, tarih, sipariş no) | Hiçbiri maskelenmez; yanlış pozitif oranı **< %2** |
| M-03 | Özellik tabanlı (property-based) test | Birim | Rastgele geçerli IBAN/TCKN/kart üretilip metne gömülür (1.000 tekrar) | Hepsi yakalanır; çıktıda ham değer **hiç yok** |
| M-04 | **Sızıntı tarayıcı testi** (en kritik) | Entegrasyon | Sahte LLM istemcisi (`CasusSiniflandirici`) giden isteğin **tam gövdesini** yakalar; ayrıca uygulama günlüğü ve (varsa) önbellek anahtarı taranır | Tüm dedektör desenlerinin eşleşme sayısı **tam olarak 0** (KS-03) |
| M-05 | Round-trip / tutarlılık testi | Birim | `demaskele(maskele(x)) == x`; aynı ham değer parti içinde aynı token | Her ikisi de doğru |
| M-06 | Oturum ömrü testi | Birim | Oturum kapandıktan sonra `demaskele` çağrısı | Hata fırlatır; bellekteki tablo boş |
| M-07 | **Fail-closed testi** | Entegrasyon | Maskeleyici istisna fırlatacak şekilde ayarlanır | LLM'e **hiç istek gitmez**, kural tabanlıya düşülür, `MASKELEME_BASARISIZ` loglanır (KS-04) |
| M-08 | Süsleyici sırası testi | Entegrasyon | Zincirde maskeleme en dışta mı? | Maskeleyici dışta değilse test kırmızı (h10 uyarısı koda bağlandı) |
| M-09 | Sözleşme testi uzantısı | Entegrasyon | `MaskeleyenSiniflandirici` da `SiniflandiriciSozlesmeTesti`'ni geçer | Geçer (KS-07) |
| M-10 | Doğruluk etkisi ölçümü | Ölçüm (test değil) | Aynı **sentetik** altın küme maskeli ve maskesiz çalıştırılır | Fark raporlanır; eşik yok, ama T-1'de belgelenir |

**Önemli kural:** M-10'da "maskesiz" çalıştırma **yalnızca sentetik/anonimleştirilmiş veri** üzerinde yapılır. Gerçek ekstre verisi hiçbir koşulda maskelenmeden dışarı gönderilmez — bu, testlerde bir bayrakla değil, kod düzeyinde yasaklanır (gerçek veri kaynağı `maskesiz=True` ile çağrıldığında istisna fırlatır).

M-01…M-09 **CI'da her push'ta** çalışır (ADR-0008). Kırmızı test = sürüm yayınlanamaz.

### 4.4.5 Maskeleme bozulursa ne olur?

| BOZULMA BİÇİMİ | NASIL FARK EDİLİR? | ETKİSİ | ÖNLEM / TELAFİ |
|---|---|---|---|
| Yeni bir banka, tanınmayan bir hesap no biçimi getirir (yanlış negatif) | M-04 yeni örneklerle güncellenmezse **fark edilmez** | Hesap no LLM sağlayıcısına gider; sağlayıcı loglarında kalıcı olabilir, **geri alınamaz** | Her yeni banka adaptörü ile birlikte M-01/M-04'e o bankadan sentetik örnek eklemek **zorunlu**; PR kontrol listesinde madde |
| Maskeleyici istisna fırlatır | M-07 ve çalışma anı logu | Yok — fail-closed devreye girer | Kural tabanlıya düşülür; kullanıcıya "bu parti LLM'siz sınıflandırıldı" notu raporda görünür |
| Süsleyici sırası yanlış kurulur (önbellek/log maskelemeden önce) | M-08 | Ham veri önbelleğe veya log dosyasına **diske** yazılır | M-08 CI'da; ayrıca önbellek v1'de kapalı (ADR-0010) |
| Geri eşleme tablosu yanlışlıkla loglanır/kaydedilir | M-04 (log taraması) + kod incelemesi | Maskeleme tamamen anlamsızlaşır | `MaskelemeOturumu` sınıfının `__repr__`/`toString` metodu bilinçli olarak içeriği gizler; birim testi bunu doğrular |
| Yanlış pozitif artar (satıcı adı maskelenir) | M-02 + doğruluk raporunda makro-F1 düşüşü | Gizlilik güvende, ama **doğruluk düşer** | Doğruluk regresyon eşiği (−0.03) bunu yakalar; dedektör gevşetilir |
| Yanlış demaskeleme (LLM yanıtındaki token kullanıcıya yanlış eşlenir) | M-05 | Kullanıcıya yanlış kişi adı gösterilir | Bilinmeyen token görülürse demaskeleme yapılmaz, token olduğu gibi bırakılır ve uyarı loglanır |

**Mimari gerekçe (h2, Kırık Camlar):** Maskelemede "bir seferlik" bir atlama, kalitenin önemsenmediği izlenimini yaratır ve zamanla sistematik sızıntıya döner. Bu yüzden maskeleme kuralı **isteğe bağlı bir ayar değildir**: kapatma bayrağı yoktur, yalnızca fail-closed davranışı vardır.

---

## 4.5 Doğruluk Ölçümü (İsterge 4)

### 4.5.1 Altın kümenin oluşturulması

**Kaynak.** Üç farklı bankadan, altı aylık gerçek ekstreler. Altın küme **anonimleştirilerek** hazırlanır: IBAN, ad-soyad ve hesap numaraları sentetik ama biçimsel olarak geçerli değerlerle değiştirilir. Gerçek ekstre dosyaları `.gitignore`'dadır; depoya yalnızca anonimleştirilmiş altın küme girer.

**Örnekleme (stratified).** Rastgele örnekleme nadir kategorileri kaçırır. Bu yüzden tabakalı örnekleme yapılır: her kategoriden en az **20** işlem, en sık üç kategoriden (Market, Fatura, Ulaşım) en az **40** işlem.

**Boyut.** Toplam **300 etiketli işlem**, 12 kategori:

| KATEGORİ | HEDEF ÖRNEK SAYISI |
|---|---|
| Market | 45 |
| Fatura (elektrik/su/doğalgaz/internet) | 40 |
| Ulaşım (akaryakıt, toplu taşıma) | 40 |
| Yeme-içme | 30 |
| Abonelik (dijital servisler) | 25 |
| Sağlık | 20 |
| Giyim | 20 |
| Eğitim | 20 |
| Eğlence | 20 |
| Transfer / Havale (kategori dışı para hareketi) | 20 |
| Gelir / Maaş | 20 |
| Diğer | 20 |
| **TOPLAM** | **300** |

> Gerekçe (neden 300?): Sınıf başına ~20 örnek, F1 için kabaca ±0.10 genişlikte bir belirsizlik bandı verir — bir dönemlik öğrenci projesinde elle etiketlenebilecek üst sınıra yakın ve iki sınıflandırıcı arasındaki 0.20'lik bir farkı rahatça ayırt edebilecek büyüklüktedir. Bu gerekçe raporda açıkça yazılır; "300 seçtik" demek yeterli değildir.

**İkiye bölme (aşırı uyumu / overfitting önlemek için):**

| ALT KÜME | BOYUT | KULLANIM |
|---|---|---|
| **Geliştirme kümesi** | 100 | Kurallar yazılırken ve istem (prompt) ayarlanırken bakılır |
| **Kapalı değerlendirme kümesi** | 200 | Raporlanan sayılar **yalnızca** buradan gelir; kural yazarken **bakılmaz** |

Bu ayrım kritiktir: kural tabanlı sınıflandırıcıyı altın kümeye bakarak yazmak, ölçümü anlamsızlaştırır — kendi sınavını kendi sorularıyla hazırlamak olur.

**Etiketleme süreci.**
1. `docs/kalite/etiketleme-kilavuzu.md` yazılır: her kategorinin tanımı + sınır kuralları (ör. *"market zinciri benzin istasyonundaysa → Ulaşım değil, Market"*; *"kendi hesapları arası transfer → Transfer, harcama değil"*).
2. Birinci tur etiketleme yapılır.
3. **Bir hafta sonra** 60 işlemlik rastgele alt küme körlemesine yeniden etiketlenir. İki turun uyum oranı (**öz-tutarlılık**) raporlanır; **%90'ın altındaysa kılavuz yetersizdir** ve kategori tanımları netleştirilip tüm küme gözden geçirilir.
4. Gerçekten kararsız kalınan işlemler `Belirsiz` etiketiyle işaretlenir ve **ölçüm dışı** bırakılır; sayıları raporda açıkça belirtilir (gizlenmez).

**Küme zamanla büyür:** Kullanıcının `KategoriDuzeltKomutu` ile yaptığı her düzeltme (ADR-0007) doğal bir etiket kaynağıdır; dönem sonunda bu düzeltmelerden anonimleştirilmiş yeni örnekler altın kümeye eklenir.

**Dosya biçimi** — `tests/veri/altin-kume.csv` (doc-as-code, metin, sürümlenebilir):

```csv
id,tarih,tutar_kurus,aciklama,banka,gercek_kategori,alt_kume,not
A001,2025-03-04,-24750,"MIGROS JET KECIOREN","BankaA","Market","kapali",""
A002,2025-03-05,-89900,"OPET AKARYAKIT A.S.","BankaA","Ulasim","kapali",""
A003,2025-03-07,-5499,"SPOTIFY AB","BankaB","Abonelik","gelistirme",""
A004,2025-03-09,-150000,"<AD_1> HESABINA EFT","BankaC","Transfer","kapali","anonimlestirildi"
```

### 4.5.2 Metrikler

| METRİK | TANIM | NEDEN PROJEDE GEREKLİ? |
|---|---|---|
| **Doğruluk (Accuracy)** | Doğru sınıflandırılan / toplam | Genel resim; ama sınıflar dengesiz olduğu için **tek başına yanıltıcı** (hepsine "Market" diyen bir sınıflandırıcı %15 alır) |
| **Kesinlik (Precision)** — sınıf bazlı | Bu kategoriye atananların kaçı gerçekten o kategoride? | "Market dedi ama değildi" hatasını ölçer; bütçe raporunu şişirir |
| **Anma (Recall)** — sınıf bazlı | Gerçekten o kategoride olanların kaçı yakalandı? | "Market harcamasını kaçırdı" hatasını ölçer; bütçe aşımı **görünmez** kalır — projede daha tehlikeli olan hata |
| **F1 (sınıf bazlı)** | Kesinlik ve anmanın harmonik ortalaması | İki hata türünü tek sayıda dengeler |
| **Makro-F1** | Sınıfların F1 ortalaması (her sınıf eşit ağırlıkta) | **Birincil metrik.** Nadir kategoriler (Sağlık, Eğitim) kayıtsız kalmasın diye |
| **Mikro-F1** | Tüm kararlar üzerinden; çok sınıflı tek etikette **doğruluğa eşittir** | Karşılaştırma kolaylığı için raporlanır, karar metriği değildir |
| **Karmaşıklık matrisi (confusion matrix)** | 12×12 sınıf bazlı hata tablosu | **En öğretici çıktı:** hangi kategori hangisiyle karışıyor? Kural yazmanın yol haritası |
| **Kapsama (Coverage)** | `Diger`/`Bilinmiyor` dışında etiket verilen oran | Kural tabanlı sınıflandırıcı "bilmiyorum" diyerek F1'i yapay olarak yükseltemesin |
| **Çekimserlik (Abstain) oranı** | Güven eşiğinin altında kalan oran | Hibrit zincirde LLM'e devredilen iş yükünü gösterir |
| **Gecikme (p50 / p95)** | İşlem başına milisaniye | T-2'deki maliyet/gecikme bedelini sayısallaştırır |
| **Maliyet** | Toplam token / tahmini ücret | T-2'nin diğer yarısı |

**Dengesiz sınıf uyarısı (rapora yazılacak):** Makro-F1 birincil metriktir. Doğruluk tek başına raporlanmaz; her zaman makro-F1 ve karmaşıklık matrisiyle birlikte verilir.

### 4.5.3 Eşik değerleri

| EŞİK | DEĞER | NEREDE ZORLANIR? |
|---|---|---|
| Kural tabanlı makro-F1 (alt sınır) | **≥ 0.60** | CI regresyon testi (deterministik) |
| Kural tabanlı regresyon toleransı | Önceki sürümden **en çok −0.03** | CI; aşılırsa kırmızı |
| LLM tabanlı makro-F1 (alt sınır) | **≥ 0.80** | Haftalık ölçüm komutu |
| Hibrit zincir makro-F1 (hedef) | **≥ 0.85** | Haftalık ölçüm komutu |
| Sınıf bazlı anma (hiçbir sınıfta altına inilmez) | **≥ 0.50** | Ölçüm raporu; ihlal eden sınıf "dikkat" olarak işaretlenir |
| Kapsama (kural tabanlı) | **≥ 0.60** | Ölçüm raporu |
| Zincirde LLM'e devretme güven eşiği | **0.75** | Çalışma anı yapılandırması; altın küme üzerinde kalibre edilir |
| Maskeleme sızıntısı | **= 0** (tolerans yok) | CI, M-04 |

**Eşiklerin gerekçesi raporda yazılır:** 0.60 ve 0.80 keyfi sayılar değildir; 0.60, "en sık kategoriyi tahmin et" basit temel çizgisinin (≈0.15 makro-F1) çok üstünde anlamlı bir kural seti demektir; 0.80, LLM'in kural setine karşı **açık bir üstünlük** gösterdiğini kanıtlayacak eşiktir. Eşik aşılamazsa karar değişir, eşik değişmez — bu da ayrı bir ADR konusu olur.

### 4.5.4 Ölçüm hattı

```mermaid
flowchart TD
    A["altin-kume.csv<br/>(300 islem, 12 kategori)"] --> B{"Alt kume secimi"}
    B -->|"gelistirme (100)"| C["Kural yazimi ve<br/>istem ayari"]
    B -->|"kapali (200)"| D["Olcum kosusu"]

    D --> E1["Kural tabanli siniflandirici"]
    D --> E2["LLM tabanli siniflandirici<br/>(maskelenmis girdi)"]
    D --> E3["Hibrit zincir"]

    E1 --> F["Metrik hesaplayici"]
    E2 --> F
    E3 --> F

    F --> G1["dogruluk-raporu.md<br/>(ozet + karmasiklik matrisi)"]
    F --> G2["sonuclar/*.csv<br/>(islem bazli ham sonuc)"]
    F --> H{"Esikler saglandi mi?"}
    H -->|"Evet"| I["Rapor depoya commit edilir"]
    H -->|"Hayir"| J["Kirmizi: ADR'ye geri don,<br/>kural/istem revize edilir"]
```

### 4.5.5 Rapor formatı

Çıktı iki parçalıdır: insan okuyacak **Markdown özet** (`docs/kalite/dogruluk-raporu.md`) ve makine okuyacak **CSV ham sonuç** (`docs/kalite/sonuclar/<tarih>-<siniflandirici>.csv`). Her ikisi de depoya commit edilir (h6, continuous documentation).

```markdown
# Doğruluk Raporu — 2025-12-15

| Alan | Değer |
|---|---|
| Altın küme | kapalı değerlendirme kümesi, 200 işlem, 12 kategori |
| `Belirsiz` etiketli (ölçüm dışı) | 4 işlem |
| İstem sürümü | `prompts/siniflandirici-v3.md` (sha: a91c4f) |
| Model | <model-adı>, temperature=0 |
| Maskeleme | Etkin (zorunlu, fail-closed) |
| Çalıştıran komut | `olcum dogruluk --siniflandirici tumu --kume kapali` |

## 1. Özet karşılaştırma

| SINIFLANDIRICI | DOĞRULUK | MAKRO-F1 | KAPSAMA | p50 GECİKME | p95 GECİKME | TAHMİNİ MALİYET |
|---|---|---|---|---|---|---|
| Kural tabanlı        | 0.64 | 0.61 | 0.68 | 0.4 ms | 1 ms  | 0,00 ₺ |
| LLM tabanlı (maskeli)| 0.83 | 0.81 | 0.99 | 310 ms | 740 ms | 1,85 ₺ |
| LLM tabanlı (maskesiz, yalnızca sentetik veri) | 0.86 | 0.84 | 0.99 | 305 ms | 720 ms | 1,85 ₺ |
| **Hibrit zincir**    | **0.87** | **0.85** | 1.00 | 95 ms | 610 ms | 0,62 ₺ |

> **Maskelemenin bedeli (T-1):** makro-F1'de **−0.03**. Bu kayıp, ADR-0005'te
> bilinçli olarak kabul edilmiştir.
> **Hibrit zincirin kazancı (T-2):** LLM çağrısı %66 azaldı, maliyet
> 1,85 ₺ → 0,62 ₺, p50 gecikme 310 ms → 95 ms.

## 2. Sınıf bazlı sonuçlar (hibrit zincir)

| KATEGORİ | n | KESİNLİK | ANMA | F1 | DURUM |
|---|---|---|---|---|---|
| Market     | 30 | 0.93 | 0.97 | 0.95 | ✔ |
| Fatura     | 27 | 0.96 | 0.93 | 0.94 | ✔ |
| Ulaşım     | 27 | 0.89 | 0.89 | 0.89 | ✔ |
| Yeme-içme  | 20 | 0.80 | 0.85 | 0.82 | ✔ |
| Abonelik   | 17 | 0.94 | 0.88 | 0.91 | ✔ |
| Sağlık     | 13 | 0.77 | 0.77 | 0.77 | ✔ |
| Giyim      | 13 | 0.75 | 0.69 | 0.72 | ✔ |
| Eğitim     | 13 | 0.80 | 0.62 | 0.70 | ✔ |
| Eğlence    | 13 | 0.62 | 0.62 | 0.62 | ✔ |
| Transfer   | 13 | 1.00 | 1.00 | 1.00 | ✔ |
| Gelir      | 13 | 1.00 | 1.00 | 1.00 | ✔ |
| Diğer      | 13 | 0.55 | 0.46 | 0.50 | ⚠ anma < 0.50 sınırında |

## 3. Karmaşıklık matrisi (kısaltılmış, en çok karışan dört sınıf)

| GERÇEK \ TAHMİN | Yeme-içme | Eğlence | Market | Diğer |
|---|---|---|---|---|
| **Yeme-içme** | 17 | 2 | 1 | 0 |
| **Eğlence**   | 3  | 8 | 0 | 2 |
| **Market**    | 0  | 0 | 29| 1 |
| **Diğer**     | 1  | 3 | 2 | 6 |

**Okuma:** En büyük karışıklık **Eğlence ↔ Yeme-içme** (kafe/bar işlemleri)
ve **Diğer ↔ Eğlence**. Eylem: etiketleme kılavuzunda sınır kuralı
netleştirilecek ve kural tabanlı sınıflandırıcıya "bar/kafe/sinema"
anahtar sözcükleri eklenecek.

## 4. Eşik denetimi

| EŞİK | HEDEF | GERÇEKLEŞEN | SONUÇ |
|---|---|---|---|
| Kural makro-F1 | ≥ 0.60 | 0.61 | ✔ |
| Kural regresyon | ≥ önceki − 0.03 (0.60) | 0.61 | ✔ |
| LLM makro-F1 | ≥ 0.80 | 0.81 | ✔ |
| Hibrit makro-F1 | ≥ 0.85 | 0.85 | ✔ |
| Hiçbir sınıfta anma < 0.50 | — | min 0.46 (Diğer) | ⚠ |
| Maskeleme sızıntısı | = 0 | 0 | ✔ |
```

İşlem bazlı CSV (hata analizini mümkün kılar, h1: *"testle kanıtla, tahmine bırakma"*):

```csv
id,gercek_kategori,tahmin,guven,kaynak,dogru_mu,gecikme_ms
A001,Market,Market,0.98,KURAL,1,0.4
A004,Transfer,Transfer,0.91,LLM,1,318
A117,Eglence,Yeme-icme,0.54,LLM,0,402
```

### 4.5.6 Test olarak mı, ayrı komut olarak mı çalışır? (Tartışma ve karar)

**Sorun:** LLM çağrısı (a) ücretlidir, (b) ağ gerektirir, (c) tam deterministik değildir. Bunu her push'ta çalışan bir CI testi yapmak, testi **ara sıra kırmızı** hale getirir — ve hocanın deyimiyle güvenilmeyen test, okunmayan belge gibidir: kimse bakmaz.

**Karar (ADR-0008): İkiye bölünür.**

| ÇALIŞMA BİÇİMİ | NE ÇALIŞIR? | NE ZAMAN? | DETERMİNİSTİK Mİ? |
|---|---|---|---|
| **CI testi** (`pytest`, her push) | Sözleşme testi (KS-07), maskeleme testleri M-01…M-09 (KS-03/04), idempotentlik testi (KS-08), bağımlılık yönü testi, **kural tabanlı doğruluk regresyon testi** | Her push | Evet (ağ yok, LLM yok) |
| **Ayrı ölçüm komutu** | `olcum dogruluk --siniflandirici kural\|llm\|hibrit --kume kapali\|gelistirme` | Haftalık + istem/kural değişince elle | Yaklaşık (temperature=0, sabit istem sürümü) |

Ayrı komutun gereksinimleri:
- Çıktı **her zaman** `docs/kalite/dogruluk-raporu.md` olarak yazılır ve depoya commit edilir → sonuçlar sürümlenir, iki ölçüm karşılaştırılabilir (h6, doc-as-code).
- Rapor başlığında **model adı, istem dosyası sha'sı, tarih ve küme adı** bulunur; bunlar olmadan sayı anlamsızdır.
- Komut `--kume gelistirme` ile çalıştırıldığında rapora **"GELİŞTİRME KÜMESİ — teslim raporuna yazılmaz"** uyarısı basar.
- `--maskeleme kapali` seçeneği **yalnızca** sentetik veri kaynağıyla birlikte çalışır; gerçek veri ile çağrılırsa istisna fırlatır.

**Neden kural tabanlı ölçüm CI'da?** Çünkü deterministik, ağsız ve milisaniyelik. Bu sayede "biri kuralı değiştirdi ve Ulaşım'ı bozdu" durumu **aynı push'ta** yakalanır. Bu, h12'nin "ölçemediğimiz şeyi test edemeyiz" ilkesinin projedeki en somut karşılığıdır.

### 4.5.7 Sözleşme testi ile doğruluk ölçümünün ayrımı

İki şey sık karıştırılır; raporda ayrımın yazılı olması beklenir:

| | SÖZLEŞME TESTİ (KS-07) | DOĞRULUK ÖLÇÜMÜ (KS-01/02) |
|---|---|---|
| **Sorusu** | Bu gerçekleme portun kurallarına uyuyor mu? | Bu gerçekleme ne kadar iyi tahmin ediyor? |
| **Geçme ölçütü** | İkili: geçer / kalır | Sürekli: bir skor ve bir eşik |
| **Nereden gelir?** | h2, LSP: *"alt sınıf üst sınıfın yerine sorunsuz geçebilmeli"* | İsterge 4 |
| **Ağ gerektirir mi?** | Hayır (sahte istemci) | LLM için evet |
| **Nerede çalışır?** | CI, her push | Ayrı komut, haftalık |
| **Hangi hatayı yakalar?** | "LLM sınıflandırıcı `null` döndü", "güven 1.4 geldi" | "LLM, Eğlence'yi Yeme-içme sanıyor" |

İkisi birlikte, İsterge 1 ve İsterge 4'ü tamamlar: **sözleşme testi iki sınıflandırıcının birbirinin yerine geçebileceğini kanıtlar; doğruluk ölçümü hangisinin daha iyi olduğunu söyler.**

---

## 4.6 Bu bölümün müfredat isterlerini karşılama izleme tablosu

| İSTER | NEREDE KARŞILANDI? |
|---|---|
| **1** — Clean Architecture; tek sınıflandırıcı portu; iki gerçekleme aynı sözleşme testini geçer (DIP) | ADR-0001, ADR-0002, KS-06, KS-07, 4.5.7 |
| **2** — Repository, Specification, Command, Adapter | ADR-0003 (Adapter), ADR-0006 (Specification), ADR-0007 (Command), ADR-0001 (Repository portu); ayrıca Decorator (ADR-0005), Chain (ADR-0002) |
| **3** — Hat adımları ayrı; içe aktarma idempotent | ADR-0004, ADR-0011, KS-08, T-6 |
| **4** — İki sınıflandırıcı etiketli veriyle karşılaştırılır; LLM'e giden veri maskelenir | **4.4 (tamamı)**, **4.5 (tamamı)**, KS-01, KS-02, KS-03, KS-04, ADR-0005, ADR-0008, T-1 |
| **5** — C4, 4+1, trade-off tablosu, en az 4 ADR | **4.2 (9 satırlık trade-off tablosu + 3 karar tablosu)**, **4.3 (11 ADR)**; C4 ve 4+1 diğer bölümlerde |

**Kapanış ölçütü (h12):** *En iyi mimari yoktur; bağlama uygun mimari vardır.* Bu bölümdeki her karar, bir kalite önceliğine dayandırılmış, en az iki alternatifle karşılaştırılmış, bedeli açıkça yazılmış ve bir ADR'ye bağlanmıştır.