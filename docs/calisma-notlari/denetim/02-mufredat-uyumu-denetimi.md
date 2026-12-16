## EKSIKLER

### [kritik] UML durum (state) diyagramı teslim paketinde yok

**Nerede:** tasarim_dokuman.md §5.3 (4+1 görünüm tablosu, satır 462-466) ve §5.6 teslim ağacı (docs/views/01-mantiksal … 05-senaryolar)

**Sorun:** Hoca h4/h5'te "pratikte yeten beş diyagram" olarak use case, sınıf, sıra, DURUM ve bileşen diyagramını sayıyor. Altı tasarım dosyasında "stateDiagram" yalnızca 1 kez geçiyor (tasarim_hat.md §4.3.4, Ekstre için) ve bu diyagram 4+1 teslim listesinde yer almıyor. h4/h5'in projeye bağlantı maddesi ayrıca İşlem yaşam döngüsü için (İçeAktarıldı → Sınıflandırıldı → KullanıcıTarafındanDüzeltildi → Onaylandı) ayrı bir durum diyagramı bekliyor; bu hiç yok.

**Oneri:** docs/views/06-durum.md ekleyin: (a) İşlem yaşam döngüsü davranışsal durum diyagramı, (b) hat.md §4.3.4'teki Ekstre durum makinesini oraya taşıyın. Tek başlangıç, çerçeveli tek bitiş, yuvarlak köşeli dikdörtgen kuralına uyun.

### [kritik] Geliştirme görünümü UML bileşen diyagramı değil

**Nerede:** tasarim_dokuman.md §5.3.3 "Geliştirme Görünümü — Paket / Bileşen Diyagramı" (Mermaid flowchart TB + subgraph)

**Sorun:** h4/h5 bileşen diyagramının beş öğesini açıkça öğretiyor: Component, Package, Interface (sağlanan = çizgi ucunda daire, gerekli = yarım daire), Port (kare), Dependency. Tasarımda bunun yerine subgraph'lı bir akış şeması var; Mermaid'de sağlanan/gerekli arayüz ve port notasyonu yok. Hexagonal'ın "port" kavramını görsel olarak kanıtlayacak tek diyagram tam da budur; notasyon kaybolunca İsterge 1'in görsel kanıtı da kayboluyor.

**Oneri:** Yalnızca bu tek diyagramı PlantUML ile çizin (docs/views/03-gelistirme.puml). Her port için kare Port simgesi, her adaptör için yarım daire "gerekli arayüz", çekirdek için daire "sağlanan arayüz" kullanın. Gerisi Mermaid kalabilir.

### [kritik] Yalnızca iki ADR tam metin halinde yazılmış

**Nerede:** tasarim_kalite.md §4.3 — ADR-0001 ve ADR-0002 "(TAM METİN)", ADR-0003…ADR-0011 tek satırlık özet (satır 508-532)

**Sorun:** Hoca'nın slayt 26 ADR kontrol listesi her ADR için dört şart koyuyor: öncelik sırası yazılı, seçenekler yazılı, eksiler (bedel) yazılı, bir sayfayı geçmiyor. Tek satırlık özetler bu denetimden geçmez. İsterge "en az 4 ADR" diyor, tasarim_teknoloji.md kapsam listesi "≥ 6 ADR" taahhüt ediyor; teslim edilen tam metin sayısı 2.

**Oneri:** En az ADR-0004 (idempotentlik), ADR-0005 (maskeleme), ADR-0007 (Command/geri alma) ve ADR-0003 (Adapter) için tam metin yazın; her birinde '## Bağlam' içinde numaralı öncelik listesi, '## Değerlendirilen seçenekler' A/B/C, '## Sonuçlar' içinde en az bir − maddesi, '## Ne zaman yeniden bakılır?' bulunsun.

### [onemli] arc42 Bölüm 10'un kendi üç soruluk kalite şablonu hiç kullanılmamış

**Nerede:** tasarim_kalite.md §4.1.3 (KS-01…KS-12) ve §4.1.4 kalite ağacı

**Sorun:** h4/h5'te arc42 Bölüm 10 için ayrı bir şablon var: "01 Mimariyle hangi kalite özelliği ele alındı? 02 Bu zorluğu çözmek için hangi çözüm seçildi? 03 Bu çözüm kalite özelliğini neden güvence altına alıyor?". Altı dosyada "güvence altına" ifadesi hiç geçmiyor. Tasarım yalnızca h12'nin üç parçalı ölçülebilir senaryo şablonunu kullanıyor; bunlar iki ayrı şablon ve hoca ikisini de ayrı ayrı öğretiyor.

**Oneri:** §4.1.2 tablosuna dördüncü sütun ekleyin: "Hangi mimari çözüm? / Neden güvence altına alıyor?" — KN-1'de sözleşme testi + altın küme, KN-2'de fail-closed süsleyici, KN-5'te SHA-256 + işlem imzası gibi.

### [onemli] h4/h5'in beş kalite özelliğinden ikisi adıyla hiç geçmiyor

**Nerede:** tasarim_kalite.md §4.1.2 (KN-1…KN-9 tablosu)

**Sorun:** h4/h5 beş kalite özelliği sayıyor (Performans, Kararlılık, Güvenlik, Bakılabilirlik, Artımlı güncellenebilirlik) ve "beş kalite özelliğinin tamamı mimari tarafından ele alınmalı" diyor. Altı dosyada "bakılabilirlik" ve "artımlı" sıfır eşleşme veriyor. Tablo yalnızca h12'nin altısına yaslanıyor; KN-3 Değiştirilebilirlik bu ikisini içerik olarak kapsasa da hocanın adlarıyla eşlenmemiş.

**Oneri:** KN-3 satırının KAYNAK sütununa "h12 Değiştirilebilirlik + h4/h5 Bakılabilirlik ve Artımlı güncellenebilirlik" yazın; KS-05'i (yeni banka = 1 gün, 3 dosya) artımlı güncellenebilirlik senaryosu olarak da etiketleyin.

### [onemli] h1'in "mimariyi oluşturan üç yapı" çerçevesi hiç kullanılmamış

**Nerede:** tasarim_dokuman.md §5.3 (4+1 görünümleri) ve bütün tasarım dosyaları

**Sorun:** h1 mimariyi üç yapı türüyle tanımlıyor: Modül Yapıları, Bileşen ve Konnektör (C&C), Dağıtım (Allocation); görünüm adları Module view / C&C view / Allocation view. "C&C", "Modül Yapı", "Allocation" altı dosyada sıfır eşleşme. Hocanın kilit cümlesi: "Bir sistemin tek bir mimarisi yoktur; tek bir diyagramla 'mimariyi belgeledim' demek eksik sayılır." Bedava bonus puan kaçıyor.

**Oneri:** 4+1 tablosuna bir sütun ekleyin: Mantıksal + Geliştirme → Modül yapısı, Süreç → C&C yapısı, Fiziksel → Dağıtım (Allocation) yapısı. Tek cümlelik bir not bile hocanın h1 çerçevesine bağlanmayı gösterir.

### [onemli] Protokol durum diyagramı (Command / geri alma için) yok

**Nerede:** tasarim_kaliplar.md §3.3 Command ve §3.3.1 Undo yığını; tasarim_dokuman.md 4+1 teslim listesi

**Sorun:** h4/h5 iki tür durum diyagramı öğretiyor: davranışsal durum ve PROTOKOL durumu (hangi metot çağrılarına izin verildiğini gösterir). "protokol durum" altı dosyada sıfır eşleşme. KomutGecmisi tam bir protokol durumu örneğidir (boş yığın → geriAl çağrılamaz; düzelt sonrası geriAl bir kez geçerli; kalıcılaştırma sonrası geçersiz).

**Oneri:** KomutGecmisi için bir protokol durum diyagramı ekleyin; bu, hem Command kalıbının hem de h4/h5'in "iki tür durum diyagramı" maddesinin kanıtı olur.

### [onemli] Kullanım durumu (use case) diyagramı UML değil, taklit

**Nerede:** tasarim_dokuman.md §5.3.5, satır 1016 notasyon notu

**Sorun:** Tasarımın kendisi açıkça yazıyor: "Mermaid'in yerleşik bir use-case diyagram türü yoktur. Yukarıdaki diyagram UML use-case notasyonunu flowchart ile taklit eder." Oysa use case diyagramı hocanın "pratikte yeten beş" diyagramının ilkidir ve +1 Senaryolar görünümünün tek diyagramıdır. Dürüstçe not düşülmesi iyi ama diyagram hâlâ UML değil.

**Oneri:** Bu tek diyagramı da PlantUML ile çizin (aktör çöp adamı + oval kullanım durumları + sistem kutusu). h4/h5'in "use case diyagramları sıra bilgisi içermez" uyarısına uyun.

### [onemli] Hocanın terminolojisi yerine icat edilmiş kalite nitelik adları

**Nerede:** tasarim_hat.md §7 trade-off tabloları ("1. Güvenilirlik | 2. Güncellik | 3. Basitlik | 4. Kaynak") ve KS-8 "Gürültüsüzlük"

**Sorun:** "Güvenilirlik", "Kaynak" ve "Gürültüsüzlük" ne h12'nin altı niteliğinde ne h4/h5'in beşinde var. h2/h3 bunu doğrudan yasaklıyor: "var olan, yaygın terimleri kullanın; YENİ SÖZCÜK İCAT ETMEYİN". Ayrıca hoca trade-off tablosunda "en önemli iki-üç nitelik" diyor, tasarımda dört öncelik sütunu var.

**Oneri:** Güvenilirlik → Erişilebilirlik veya Kararlılık; Kaynak → Performans; Gürültüsüzlük → Kullanım kolaylığı (h12 tipik çatışmalar tablosundaki terim). Öncelik sütununu üçe indirin.

### [onemli] İster/İsterge/İsteri: aynı kavram beş ayrı adla anılıyor

**Nerede:** tasarim_katman.md ("isterge", 13 kez), tasarim_kaliplar.md ("İSTER"), tasarim_hat.md ve tasarim_teknoloji.md ("İster"), tasarim_dokuman.md ("İsteri")

**Sorun:** h2/h3'ün isimlendirme ölçütü: "her kavrama tam olarak bir ad". Üstelik bu adların hiçbiri hocanın terimi değil; h1 ve h12 "işlevsel gereksinim" ve "işlevsel olmayan gereksinim" diyor. Savunmada "isterge nedir?" sorusu gelir.

**Oneri:** Tek bir terim seçin (tercihen "gereksinim" / "proje gereksinimi") ve altı dosyada birleştirin; sözlükçeye (arc42 Bölüm 12) ekleyin.

### [onemli] Mermaid'e kayış: meşru ama h6'nın proje planına aykırı

**Nerede:** tasarim_dokuman.md satır 43 (PlantUML reddi) ve satır 1152-1157 (AsciiDoc reddi)

**Sorun:** Mermaid h6'da hocanın kendisi tarafından anılıyor ("bazı kullanıcılar Mermaid'i daha kullanıcı dostu bulur"), dolayısıyla kayış ilke olarak savunulabilir ve tasarım hocanın PlantUML eleştirisini ("oluşturulan modeller doğrulanmaz") gerekçe olarak kullanmış — bu zekice. Ancak h6'nın projeye bağlantı maddeleri açıkça docs/diagrams/*.puml, docs/*.adoc, CI'da PlantUML CLI + Asciidoctor diyor. Somut bedel: bileşen diyagramı ve use-case diyagramı Mermaid'de UML notasyonunu karşılayamıyor (yukarıdaki iki madde).

**Oneri:** Kararı koruyun ama (a) h6'nın önerdiği iki ADR'yi master indekse koyun ("Diyagram aracı: PlantUML vs Mermaid", "Belge biçimi: AsciiDoc vs Markdown"), (b) bileşen ve use-case diyagramlarını istisna olarak PlantUML'de tutun ve bu istisnayı ADR'nin "Sonuçlar" bölümünde − maddesi olarak yazın. Böylece kayış savunulabilir hale gelir.

### [kucuk] ADR "Önerildi" durumu hiç kullanılmamış

**Nerede:** tasarim_kalite.md §4.3.1 ADR indeksi (10 adet "Kabul edildi", 1 adet "Reddedildi")

**Sorun:** "önerildi" altı dosyada sıfır eşleşme (dokuman.md'deki yaşam döngüsü diyagramında kutu olarak var, ama hiçbir ADR bu durumda değil). Hocanın yaşam döngüsü dört durumlu: Önerildi → Kabul edildi → Yerini bıraktı, artı Reddedildi. Teslim anında hepsinin kabul edilmiş olması, "ADR karar verilirken yazılır" ilkesinin değil, sonradan toplu yazılmış olmanın işaretidir.

**Oneri:** Henüz kesinleşmemiş en az bir kararı (ör. ölçekleme, önbelleğin v2'de açılması) "Önerildi" durumunda bırakın.

### [kucuk] h12'nin görünüm slaytı şablonundaki "NASIL OKUNUR?" bölümü yok

**Nerede:** tasarim_dokuman.md §5.3.1–§5.3.5

**Sorun:** h12 her görünüm için üç bölüm istiyor: çizim + NASIL OKUNUR? (3 madde) + KİM BAKAR? (rol + sorduğu soru). Altı dosyada "Nasıl okunur" sıfır eşleşme; "Kim bakar" yalnızca 1 kez (4+1 tablosunun sütun başlığı olarak).

**Oneri:** Her 4+1 görünüm bölümünün altına üç maddelik "Nasıl okunur?" kutusu ekleyin (ok yönü ne demek, kutu ne demek, hangi kural kanıtlanıyor).

### [kucuk] C4 lejant şablonunun beşinci alanı öğe tablolarında yok

**Nerede:** tasarim_dokuman.md §5.2.1 ve §5.2.2 öğe tabloları; tasarim_katman.md'de lejant "dört alan" diye anılıyor

**Sorun:** h6 Şekil 3.24 lejant şablonu beş alan: 01 Name, 02 Element Type, 03 Description, 04 Technology, 05 Renk ve sınır. dokuman.md §5.2.0'da beş alan doğru sayılmış ama diyagram öğe tablolarında "Renk ve sınır" sütunu yok; katman.md ise lejantı dört alanlı diye anıyor. Hoca "C4 notasyon dayatmaz — ama lejant ister" diyor.

**Oneri:** Öğe tablolarına beşinci sütunu ekleyin veya lejantta renk/sınır sözlüğünü diyagram başına tekrarlayın; katman.md'deki "dört alan" ifadesini düzeltin.

### [kucuk] h2/h3'ün parametre refactoring adları kullanılmamış

**Nerede:** tasarim_katman.md §5.2 port imzaları (SiniflandirmaIstegi, EkstreIceAktarmaIstegi DTO'ları)

**Sorun:** "Introduce Parameter Object", "Replace Parameter with Method", "Preserve Whole Object" altı dosyada sıfır eşleşme. Oysa tasarım bu refactoring'i zaten uygulamış: çok parametreli imzaları istek DTO'suna çevirmiş. Hocanın öğrettiği adı koymamak, bilinçli bir karar yerine tesadüf izlenimi veriyor.

**Oneri:** Port imzası bölümüne tek cümle: "Çok parametreli imza yerine istek nesnesi kullanıldı (h2/h3: Introduce Parameter Object); h2/h3'ün yedi ön koşulundan 06 'uygun parametrelere sahip olmalı' maddesinin karşılığıdır."

### [kucuk] h1'in "Ne / Nasıl / Neden" mimari soyutlama şablonu adıyla anılmıyor

**Nerede:** tasarim_kalite.md §4.3 ADR bölümü

**Sorun:** h1 her mimari karar için üç soru koyuyor: Ne (What) gereksinimler, Nasıl (How) tasarım kararları, Neden (Why) gerekçe (rationale). "rationale" sıfır eşleşme. ADR'ler fiilen Neden'i veriyor ama hocanın çerçevesine bağlanmıyor.

**Oneri:** ADR bölümünün giriş paragrafına ekleyin: "ADR, h1'in Ne/Nasıl/Neden üçlüsünden Neden (rationale) ayağını kayda geçirir."

### [kucuk] h7/h1'in "yapay zeka çıktısını inceleme süzgeci" hiç kullanılmamış

**Nerede:** Altı tasarım dosyasının hiçbiri

**Sorun:** h7 EK bölümü beş soruluk bir süzgeç veriyor (Hangi kalıp burada? Bu kalıbın çözdüğü problem bende gerçekten var mı? Kaç yeni dosya/sınıf/arayüz geldi, karşılığı ne? Test edilebilir mi? Altı ay sonra okuyan anlar mı?) ve h1 "Anlamadığınız bir tasarımı teslim etmeyin" diyor. 13 kalıplı, 10 portlu bir tasarımda bu süzgeç savunmada mutlaka sorulur. kaliplar.md §3.14'te üç soruluk bir süzgeç var ama hocanın beş sorusu değil.

**Oneri:** kaliplar.md §3.14'teki süzgeci hocanın beş sorusuyla değiştirin veya yanına ekleyin; özellikle "kaç yeni dosya geldi, karşılığı ne?" sorusunun cevabını sayıyla verin.

### [kucuk] Composition (dolu elmas) hiç kullanılmamış

**Nerede:** tasarim_dokuman.md §5.3.1 ve tasarim_katman.md sınıf diyagramları (yalnızca o-- aggregation)

**Sorun:** h4/h5 ilişki türlerini öğretirken Composition (dolu elmas) ile Aggregation (boş elmas) ayrımını açıkça veriyor. Tasarımın sınıf diyagramlarında yalnızca o-- var. Oysa Ekstre–IslemSatiri ve Islem–Para yaşam döngüsü bağımlılıkları composition'dır (parça, bütün olmadan yaşamaz).

**Oneri:** Mantıksal görünüm sınıf diyagramında en az bir *-- (composition) kullanıp lejantta farkı tek cümleyle açıklayın.



## CELISKILER

- MASKELEME KAPSAMI — İki zıt karar: tasarim_kaliplar.md §3.7.1 (satır 892) "Maskeleyici, zincirin tamamını değil yalnızca LLM dalını sarar... tüm zinciri maskeleseydik kural tabanlının doğruluğunu kendi elimizle düşürür, sonra da onu LLM ile karşılaştırırdık — ölçüm geçersiz olurdu" diyor. Buna karşılık tasarim_katman.md kurulum/konteyner.py (satır 161, "SIRA KRİTİK: maskeleme EN DIŞTA"), tasarim_kalite.md ADR-0005 ("Süsleyici zincirinde maskeleme EN DIŞTA olmalıdır") ve tasarim_dokuman.md C3-b diyagramı + §5.3.2.1 sıra diyagramı maskelemeyi tüm zincirin dışına koyuyor. tasarim_teknoloji.md satır 67 (KuralTabanli → GeriDusen(Maskeleyen(Onbellekli(Llm)))) kaliplar.md tarafında. İsterge 4'ün iki ayağı (iki sınıflandırıcının etiketli veriyle karşılaştırılması + LLM'e giden veride maskeleme) doğrudan bu karara bağlı; 3'e 3 bölünmüş bir tasarım savunulamaz.

- LLM ÖNBELLEĞİ — tasarim_kalite.md ADR-0010 önbelleği "Reddedildi" olarak kaydediyor ("Önbellek v1'de kapalı"), ama OnbellekliSiniflandirici dört dosyada hâlâ canlı: tasarim_katman.md (satır 121 süsleyici listesi, 161 bileşim kökü, 271 dosya ağacı, 725 sınıf diyagramı), tasarim_kaliplar.md §3.7, tasarim_teknoloji.md (satır 67, 92, 513 testi, 634 akış şeması, 731 A5 aşaması, onbellek_gecerlilik_gun=30) ve tasarim_dokuman.md C3-b + workspace.dsl. Reddedilmiş bir kararın gerçeklemesi teslim paketinde duruyor.

- ADR NUMARALANDIRMASI — Beş uyumsuz şema: tasarim_kalite.md §4.3.1 (0001-0011; 0006=Specification, 0009=Singleton yerine DI, 0010=önbellek reddi, 0011=olay kanalı); tasarim_katman.md (0007=Singleton yerine DI, 0008=C4); tasarim_kaliplar.md (0005=Repository … 0011=sarma sırası, 0013=Builder, 0014=Facade); tasarim_hat.md (0009=hibrit izleme, 0010=idempotentlik, 0011=outbox, 0013=mikroservis reddi); tasarim_dokuman.md (0006=maskeleme+süsleyici sırası, 0009=Markdown/Mermaid, 0010=C4-code); tasarim_teknoloji.md (0006=maskeleme, 0009=anahtar yönetimi, 0010=ORM reddi, 0012=timeout). Örnek: ADR-0006 üç farklı karar, ADR-0009 üç farklı karar. tasarim_dokuman.md satır 1189'daki CI adımı 8 (scripts/adr_kontrol.py — "ADR numaraları benzersiz ve sıralı mı?") bu haliyle build'i kırar; ayrıca kaliplar.md ADR-0012/0013/0014'e atıf veriyor ama master indeks 0011'de bitiyor (ölü atıflar).

- STATE KALIBI — tasarim_kaliplar.md §3.13 ve §3.15 State'i gerekçesiyle reddediyor ("durumlar davranış değiştirmediği için State kullanılmadı"); buna karşılık tasarim_hat.md §4.3.4 Ekstre dosyasının durum makinesini State kalıbıyla kuruyor ("Hocanın StateDemo örneğindeki kural birebir uygulanır") ve §5.2'de ButceDurumu için State kullanıyor; tasarim_teknoloji.md satır 80 ise alan/ekstre.py içine "Ekstre, EkstreDurumu (State)" yazıp birim testini de tanımlıyor. Aynı kalıp bir dosyada reddedilip üç yerde kullanılıyor.

- DOKÜMAN ARAÇ ZİNCİRİ — tasarim_dokuman.md satır 43 PlantUML'i hocanın kendi cümlesiyle reddediyor ve satır 1152'de AsciiDoc'u reddedip Markdown + Mermaid + Pandoc seçiyor. Aynı anda tasarim_katman.md teslim ağacında docs/arc42/*.adoc ve docs/diagrams/*.puml var ve CI'da asciidoctor-pdf çalışıyor; tasarim_hat.md §9 "Tüm diyagramlar PlantUML/Structurizr metin kaynağı" diyor ve docs/views/*.puml listeliyor; tasarim_teknoloji.md §5.1.2 araç tablosunda "Diyagram: PlantUML + Structurizr, Belge: AsciiDoc + Asciidoctor" yazıyor. Teslim paketinde hangi uzantının olacağı belirsiz.

- PORTLARIN YERİ — tasarim_katman.md portları uygulama/portlar/ altına, tasarim_dokuman.md §5.3.3 finans_ajani.application/ports/ altına koyuyor; tasarim_kaliplar.md §3.0.4 ise domain/ports/ diyor ve bunu "Portların domain altında durması Hexagonal'ın kuralıdır" diye gerekçelendiriyor. Bu, bağımlılık yönü testinin (test_bagimlilik_yonu.py) hangi paketi denetleyeceğini de belirsiz bırakıyor.

- PAKET ADLARI — Dört farklı şema: domain/uygulama/altyapi/arayuz (tasarim_katman.md), domain/application/infrastructure/arayuz (tasarim_kaliplar.md), alan/uygulama/altyapi/arayuz (tasarim_teknoloji.md satır 80-92), domain/application/infrastructure/interface/ortak (tasarim_dokuman.md §5.3.3). Türkçe-İngilizce karışımı h2/h3'ün "her kavrama tam olarak bir ad, tutarlı isimlendirme" ölçütünü ihlal ediyor; import-linter setup.cfg sözleşmeleri de bu adlara bağlı.

- ALTIN KÜME VE EŞİK DEĞERLERİ — tasarim_kalite.md satır 713/825: 300 etiketli işlem, 12 kategori, 100 geliştirme / 200 kapalı değerlendirme; kural makro-F1 ≥ 0.60, LLM ≥ 0.80, hibrit ≥ 0.85. tasarim_teknoloji.md satır 521: "en az 150 etiketli işlem", 50 geliştirme / 100 değerlendirme; kural ≥ 0.70, LLM ≥ 0.85. KS-01 ve KS-02 ölçülebilir senaryolarının sayıları ile test dosyasının sayıları tutmuyor; İsterge 4'ün ölçüm ayağı iki farklı taahhüt veriyor.

- PORT İMZASI VE DTO ADLARI — tasarim_katman.md: siniflandir(SiniflandirmaIstegi) -> SiniflandirmaSonucu, KategoriKodu + GuvenSkoru, port adı Siniflandirici. tasarim_kaliplar.md ve tasarim_dokuman.md: siniflandir(islem) -> KategoriTahmini, Kategori + guven: float, port adı SiniflandiriciPort. tasarim_teknoloji.md: SiniflandirmaSonucu + Guven. İsterge 1'in çekirdeği olan ortak sözleşme testi tek bir imzaya bağlı olduğu için bu çelişki doğrudan birinci isterge riskidir.

- GERİ DÜŞME MEKANİZMASI — tasarim_katman.md, tasarim_kaliplar.md §3.6 ve tasarim_kalite.md ADR-0002 eşik tabanlı ZincirSiniflandirici (Chain of Responsibility) kullanıyor; tasarim_teknoloji.md ADR-0011 ise ayrı bir GeriDusenSiniflandirici sarmalayıcısı tanımlıyor ve satır 67'de zincir yerine onu kuruyor. İki mekanizma da şemalarda duruyor; KS-10 (LLM çökerse kurala düşme) senaryosunun hangisini sınayacağı belirsiz.

- USE-CASE SINIF ADLARI — tasarim_katman.md EkstreIceAktar / IslemleriSiniflandir; tasarim_hat.md EkstreIceAktarUseCase / SiniflandirmaUseCase / ButceDegerlendirUseCase; tasarim_dokuman.md ...UseCase son ekli. Aynı sınıf C3 diyagramında, sıra diyagramında ve klasör ağacında üç farklı adla geçiyor; h2/h3'ün "benzer kavramlar benzer adlandırılsın, her kavrama tek ad" kuralı ihlal ediliyor.

- OLAY KANALININ YERİ — tasarim_katman.md uygulama/portlar/olay_kanali.py; tasarim_kaliplar.md application/olay/; tasarim_dokuman.md finans_ajani.ortak/olay_kanali.py; tasarim_teknoloji.md paket ağacında hiç yok (yalnızca A8 yol haritası aşamasında ekleniyor). ADR-0011 (kalite.md) olay kanalını kabul edilmiş karar olarak gösterirken teknoloji.md onu v1 paket yapısına koymuyor.

- KALIP LİSTESİ — tasarim_kaliplar.md 13 kullanılan kalıp sayıyor (Iterator ve Builder dâhil), ancak tasarim_kalite.md §4.3.1 ADR indeksinde Iterator, Builder ve Observer için ADR yok; tasarim_dokuman.md C3 bileşen diyagramlarında Composite ve Builder hiç görünmüyor. "Her kalıbın bir ADR'si veya kalıp fişi var" (hat.md kapanış ölçütü) iddiası karşılanmıyor.



## ZORLAMAKALIPLAR

- ÖNBELLEK SÜSLEYİCİSİ — tasarim_kalite.md ADR-0010 ile reddedilmiş olmasına rağmen dört dosyada süsleyici zincirinde duruyor. h10'un Decorator uyarısı birebir gerçekleşiyor: "Çok sayıda küçük sınıf ve iç içe new'ler okumayı zorlaştırır; sarma sırası sonucu etkiliyorsa hata yapmak kolaydır." Zincir dört halkalı (Maskeleyen → Loglayan → Onbellekli → Zincir) ve sırası dosyadan dosyaya değişiyor. Çıkarın ya da ADR-0010'u "Kabul edildi"ye çevirin; ikisi birden olmaz.

- STATE — ButceDurumu (tasarim_hat.md §5.2): üç durum (Normal → EsigeYaklasti → Asildi) ve tek karar noktası. h10'un State uyarısı tam bu durumu tarif ediyor: "İki-üç basit durum ve tek metot varsa bir if yeterlidir; durum sayısı kadar sınıf oluşur." Üstelik tasarim_kaliplar.md §3.13 State'i zaten reddetmiş. Ekstre durum makinesi (hat.md §4.3.4) savunulabilir; ButceDurumu değil.

- COMPOSITE — İki ayrı yerde (tasarim_kaliplar.md §3.9): hem KategoriDugumu/KategoriGrubu kategori ağacı hem Specification birleşimi. Kategori ağacı tarafı zayıf: tasarim_kalite.md satır 713 ve 825 projenin 12 DÜZ kategoriyle çalıştığını söylüyor. 12 düz kategori için ağaç kurmak h10'un "Yaprak ve grubun ortak arayüzünü bulmak her zaman kolay değil; 'bu gruba yalnızca şube eklenebilir' gibi kısıtları koymak zorlaşır" uyarısına girer. Specification birleşimi (ve/veya/değil) savunulabilir, kategori ağacı değil.

- BUILDER — tasarim_kaliplar.md §3.11 iki Builder tanımlıyor. ButceRaporuBuilder (8 alan) h7'nin "kurucu 4-5 parametreyi geçiyorsa" eşiğini geçtiği için savunulabilir. Ancak KuralBuilder, YAML'dan okunan bütçe kuralları için kuruluyor (satır 342) — bu, h7'nin gereksiz karmaşıklık Belirti 3'ü: "Konfigürasyon için kalıp". Yapılandırma zaten YAML'da; araya ikinci bir kurucu sınıf girmesi gerekçesiz.

- ITERATOR — tasarim_kaliplar.md §3.12 Iterator'ü "sınırlı — yeni sınıf üretmez" diye listeliyor. Yeni sınıf üretmiyorsa ortada kalıp yok; dilin yerleşik yineleyicisi kullanılıyor demektir. h10 bunu açıkça söylüyor: "Basit bir liste için kendi yineleyicini yazmana gerek yok." Kalıp listesinde sayılması kalıp sayısını şişirme izlenimi verir — h7: "Kaç yeni dosya/sınıf/arayüz geldi? Karşılığı ne?"

- FACTORY — tasarim_kaliplar.md §3.10 (registry biçiminde) + tasarim_kalite.md ADR-0003 "Adapter + Factory Method". v1'de iki okuyucu var (CSV, PDF). h7'nin ölçütü net: "2 varyant var, 3.sü ufukta yok → düz if çoğu zaman daha dürüst bir çözümdür" ve "yaratma mantığı basitse kalıp fazladan dosya demektir". İsterge "farklı bankalar" dediği için üçüncü varyant ufukta sayılabilir, ama bu savunma ADR-0003'ün Bağlam bölümünde yazılı değil — yazın.

- FACADE — tasarim_kaliplar.md §3.14 FinansAjaniUygulamasi. CLI zaten giriş adaptörü; Facade ikinci bir giriş noktası ekliyor. h10'un uyarısı: "Ön yüz her işi üstlenip 'her şeyi bilen' dev bir sınıfa dönüşebilir (God Object)." 60 satır sınırı koymak iyi bir önlem ama Facade'ın hangi "karmaşık alt sistemi" sadeleştirdiği yazılı değil — beş use-case zaten ayrı ayrı çağrılabiliyor.

- OLAY KANALI / OBSERVER — Tek kullanıcılı, tek süreçli bir masaüstü aracında işleme hattı adımları arasında program içi olay kanalı (tasarim_hat.md, tasarim_kalite.md ADR-0011). İsterge yalnızca "adımlar ayrı olsun" diyor, "olay güdümlü olsun" demiyor. h11'in Event-Driven bedeli doğrudan geçerli: "Akış tek yerde görünmez: 'not girilince ne olur?' sorusunun cevabı dinleyenlere dağılmıştır." Bu bedel ADR-0011'in Sonuçlar bölümünde − maddesi olarak açıkça yazılmalı, aksi halde savunmada "neden doğrudan çağrı değil?" sorusuna cevap yok.

- TOPLAM 13 KALIP — h7'nin kapanış uyarısı: "Varyant azsa kalıp fayda değil yük getirir" ve "Yanlış kalıbı çok temiz biçimde uygulamış bir çıktı, doğru kalıbı dağınık uygulamış bir çıktıdan daha tehlikelidir." İsterge dört kalıp istiyor (Repository, Specification, Command, Adapter); tasarım dokuzunu daha ekliyor. tasarim_kaliplar.md §3.14'teki savunma bölümü doğru refleks, ama süzgeci hocanın h7 EK'teki beş sorusuyla yeniden kurun ve en az iki kalıbı (Iterator, kategori Composite'i) listeden düşürün — h7: "Gereksiz katmanı fark edip kaldırmak, katman eklemekten daha değerli bir karardır."



## KAPSAMUYARISI

- OUTBOX KALIBI, EN AZ BİR KEZ (at-least-once) TESLİMAT, SAKİNLEŞME (quiescence) ALGILAMA, ÜSTEL GERİ ÇEKİLME + JITTER, *.hata.json KARANTİNASI (tasarim_hat.md) — Bunların hiçbiri 12 haftalık müfredatta geçmiyor. Hoca'nın 23 GoF kalıbı yol haritasında da, h11'in beş mimari stilinde de yok. Savunmada "bunu nereden aldınız?" sorusuna "dağıtık sistem literatürü" demek, h7'nin cargo cult ölçütüne ("bir kodu açıklayamıyorsanız, o kod henüz sizin değildir") takılır. En az Outbox için tek paragraflık bir "neden gerekli" gerekçesi ve ders kavramlarına bağlanması (Command + kalıcılık, olay kanalı güvenilirliği) şart.

- ÜÇ SEVİYELİ İDEMPOTENTLİK — Dosya SHA-256 → banka referans no → doğal anahtar + grup sıra numarası + çoklu küme (multiset) farkı (tasarim_hat.md §3). İsterge yalnızca "içe aktarma idempotent olmalı" diyor. Üçüncü seviye (multiset farkı) müfredatta hiçbir karşılığı olmayan bir algoritma. Birinci seviye isterge için yeterli; ikinci ve üçüncü seviyeyi "gelecek sürüm" olarak işaretleyip kapsam dışına almak h7'nin "eklemek yerine eksiltmek" maddesine uyar.

- ÖLÇÜM METODOLOJİSİ — Makro-F1, kesinlik/anma, karışıklık matrisi, kapsam ve abstain oranı, tabakalı örnekleme, regresyon toleransı −0.03 (tasarim_kalite.md §4.5). İsterge 4 "doğruluk karşılaştırılsın" diyor ama hangi metrikle ölçüleceğini müfredat hiç anlatmıyor. Metrik seçimi bir trade-off kararıdır (makro-F1 nadir kategorileri eşit ağırlıklandırır); bunun ADR-0008'in Bağlam bölümünde tek cümleyle gerekçelendirilmesi gerekir, yoksa "neden doğruluk (accuracy) değil?" sorusu cevapsız kalır.

- MASKELEME ALGORİTMA DETAYI — Luhn / mod-97 / TCKN doğrulaması, MaskelemeOturumu, <IBAN_1> biçiminde yer tutucu jetonlar, fail-closed davranış (tasarim_kalite.md §4.4). Müfredat yalnızca "LLM'e giden veride kişisel bilgi maskelensin" diyor; kontrol basamağı algoritmaları ders dışı. Savunulabilir ama ayrıntı düzeyi diğer bölümlerle orantısız; raporda kısaltıp ekte bırakmak daha dengeli olur.

- ARAÇ SEÇİMLERİ — import-linter, AST tabanlı mimari test, typing.Protocol, @dataclass(frozen=True), pdfplumber, watchdog, httpx (tasarim_katman.md §5.4, tasarim_teknoloji.md). Müfredatın kod örnekleri Java ağırlıklı (yalnızca h7_py Python). Bu araçlar tasarımın en güçlü yanlarından birini (erozyon testi) taşıyor, ama ders diline bağlanmaları gerekiyor: import-linter = h1'in Drift/Erosion önlemi, Protocol = h2/h3'ün arayüz (sözleşme) kavramı, frozen dataclass = h7'nin immutable maddesi. Bu bağlar katman.md'de kısmen var, teknoloji.md'de yok.

- PIPES-AND-FILTERS — tasarim_hat.md işleme hattını bu adla anıyor ve dürüstçe "stil değil, metafor" diye işaretleyip hocanın beş stil listesinde olmadığını yazıyor; bu doğru refleks. Yine de savunmada "sizin mimari stiliniz nedir?" sorusunun tek ve net cevabı olmalı: Hexagonal (iç yapı) + Modüler Monolit (sınır/dağıtım) + Event-Driven (iletişim) — h11'in üç soru ayrımıyla. Bu cümle hiçbir dosyada bu netlikte yok.

- TIMEOUT DEĞERLERİ ADR'Sİ — tasarim_teknoloji.md ADR-0012 zaman aşımı sayılarını ADR konusu yapıyor. h12 bunu doğrudan uyarıyor: "Her küçük seçim ADR değildir; değişken adı için ADR yazılmaz" ve ADR'nin alanı "geri dönmesi pahalı kararlar: veritabanı, mimari stil, dış servis". Timeout değerleri geri dönmesi ucuz bir yapılandırma; ADR listesinden çıkarıp ayarlar tablosuna taşıyın — aksi halde ADR enflasyonu, hocanın kendi uyarısına düşmek olur.

- VERİ MODELİ DETAYI — UretilenRapor UNIQUE(donem, kategori, esikTipi) kısıtı, kenar tetikli bütçe değerlendirmesi, checkpoint / kısmi commit (tasarim_hat.md §5, §3). h1'in "Her ayrıntı mimari değildir; bir elemanın yalnızca kendi içinde kalan özel ayrıntıları mimari değildir. Diyagramları iç detayla doldurmak hata." uyarısı geçerli. Bu detaylar arc42 Bölüm 8 (Kesişen Kavramlar) veya eke taşınmalı, mimari görünümlerin içine değil.



## GUCLU

- h1'in Drift / Erosion ayrımı tasarımın dört dosyasında otomatik teste dönüştürülmüş: tasarim_katman.md satır 433 ve tests/mimari/test_bagimlilik_yonu.py, tasarim_teknoloji.md §5.3.5, tasarim_hat.md satır 86 (KatmanBagimliligiTesti), tasarim_kaliplar.md satır 82. Hocanın "Belgelenmemiş mimari sessizce erozyona uğrar" cümlesine yorum satırıyla değil testle cevap verilmiş — bu, P = D iddiasının kanıtlanabilir halidir ve müfredattaki en soyut kavramın en somut karşılığıdır.

- tasarim_kalite.md §4.1.3'teki KS-01…KS-12 h12'nin üç parçalı ölçülebilir senaryo şablonunu birebir uyguluyor (Hangi durumda? / Ne oluyor? / Ne kadar iyi?) ve her "Ne kadar iyi?" hücresi sayı içeriyor (makro-F1 ≥ 0.80, sızıntı = 0, 3.000 satır ≤ 10 sn). Hocanın "sıfat yerine senaryo yazın; ölçülemeyen nitelik test edilemez" ölçütü tam karşılanmış; senaryo kimlikleri testlerde ve ADR'lerde atıf olarak geçiyor.

- ADR-0001 ve ADR-0002 tam metinleri h12'deki örnek dosyanın başlık yapısını birebir taşıyor: '## Durum', '## Bağlam' (içinde numaralı "Öncelikler: 1. 2. 3." listesi), '## Değerlendirilen seçenekler' (A/B/C/D, her birine tek satır değerlendirme), '## Karar', '## Sonuçlar' (+ ve − maddeleri), '## Ne zaman yeniden bakılır?'. ADR-0002'de reddedilen D seçeneği ("use-case içinde if/else") hocanın OCP ihlal belirtisine dayandırılarak reddedilmiş.

- ADR-0010'un "Reddedildi" durumunda saklanması hocanın "Reddedilen öneri de saklanır: aynı fikir tekrar gündeme geldiğinde neden vazgeçildiği görülür" kuralına birebir uyuyor; tasarim_kalite.md §4.3.2'deki ADR yaşam döngüsü diyagramı dört durumu da (Önerildi / Kabul edildi / Yerini bıraktı / Reddedildi) doğru gösteriyor.

- tasarim_kaliplar.md §3.13 "Kullanılmayan kalıplar — kullanılmadı, çünkü..." bölümü 12 kalıbı gerekçeleriyle reddediyor ve §3.15 sık karıştırılan kalıp çiftlerini (Strategy ↔ State, Decorator ↔ Composite, Adapter ↔ Facade) ayırıyor. Hocanın h7 sınav ölçütü tam budur: "verilen bir problemde hangi kalıbın uygun olduğunu gerekçesiyle söylemeniz ve uygun olmayan bir öneriyi savunulabilir biçimde reddetmeniz beklenir."

- tasarim_dokuman.md §5.3'teki 4+1 tablosu hocanın görünüm adlarını, sorularını, UML diyagram tiplerini ve "KİM BAKAR?" sütununu birebir taşıyor; §5.3.6'da bir senaryonun (S-01) dört görünümde izlenmesi yapılmış — bu, h12'nin tutarlılık kontrolüdür: "Bir senaryoyu dört çizimde de izleyebiliyorsanız görünümler birbiriyle tutarlıdır."

- Sıra diyagramlarında h4/h5'in "dallanma veya karar söz dizimi öngörülmemiştir; her zaman bir sürecin tek bir varyantı gösterilir" kuralına bilinçli olarak uyulmuş: ana akış §5.3.2.1'de, yinelenen ekstre varyantı ayrı diyagramda §5.3.2.2'de (dokuman.md satır 663'te kural alıntılanarak gerekçelendirilmiş).

- C4 düzey adları birebir (C1 Sistem Bağlamı / C2 Konteyner / C3 Bileşen / C4 Kod), C3 diyagramları her zaman tek konteyneri gösteriyor (C3-a Uygulama Çekirdeği, C3-b Sınıflandırıcı Adaptörleri) ve C4-Kod düzeyi bilinçli olarak modellenmemiş — gerekçe hocanın "Kod düzeyini elle çizmeyin" maddesine dayandırılmış.

- Doc-as-code gerçek anlamda uygulanmış: tasarim_dokuman.md §5.4.3'te dokuz CI denetimi var; üretilmiş Mermaid dosyaları elle düzenlenemiyor ("ÜRETİLMİŞ DOSYA" başlığı + git diff --exit-code ile build kırma), her C4 bileşeninin konteynere atanması ve her ilişkide "neden/nasıl" etiketi denetleniyor. Hocanın "Dokümantasyonu ayrı araçlarla (PowerPoint, Word, Confluence) üretmeyin" ve "UML diyagramlarını PNG görsel olarak eklemeyin" uyarılarına tam uyum.

- SOLID eşlemesi h2/h3'ün "ihlal belirtisi" diliyle yazılmış (tasarim_katman.md §5.6) ve DIP sadece anlatılmakla kalmayıp zorlanmış: somut sınıf adı yalnızca kurulum/konteyner.py'de geçebilir, bu import-linter + mimari testle denetleniyor. Singleton'ın reddi h8/h9'un en sert uyarısına ("gizli küresel değişken, test etmek zor, en çok yanlış kullanılan kalıp") doğrudan atıfla gerekçelendirilmiş.

- Sözleşme testi tabanı (tasarim_katman.md SiniflandiriciSozlesmeTesti, S1–S7 sözleşme maddeleri, ~18 test metodu, beş gerçeklemeye parametreli uygulama) İsterge 1'i doğrudan karşılıyor ve LSP'nin "alt sınıf üst sınıfın yerine geçebilmeli" ölçütünü ölçülebilir hale getiriyor. Hata hiyerarşisi (SiniflandirmaHatasi → üç alt tür) ISP/LSP açısından da savunulabilir.

- Anti-kalıpların her biri projede somut bir riske bağlanmış (tasarim_hat.md §9: Spaghetti Code = idempotentlik kontrolünün iç içe if yığınına dönüşmesi; God Object = Facade'ın şişmesi) ve h10'un kapanış cümlesi ("Yanlış yerdeki kalıp bir anti-kalıptır") kabul ölçütü olarak kullanılmış: "yazılamayan kalıp koda girmez."

- tasarim_hat.md Pipes-and-Filters'ı "stil değil metafor" diye işaretleyip hocanın stil listelerinde bulunmadığını açıkça yazıyor; tasarim_hat.md'de mikroservisin reddi ayrı bir ADR'ye bağlanmış. Bu, h11'in "işletme yükü büyüktür; küçük ekip için fazla gelir" uyarısına ve h12'nin "en az iki seçenek karşılaştırın, vazgeçtiğinizi yazın" kuralına uyan dürüst kapsam yönetimidir.

