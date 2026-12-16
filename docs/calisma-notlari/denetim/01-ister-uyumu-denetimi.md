## EKSIKLER

### [kritik] İster 1 — port tek değil: üç farklı ad, imza ve sözleşme listesi

**Sorun:** Hocanın isteri "use-case katmanı TEK bir sınıflandırıcı portuna bağlıdır" diyor; tasarımda port üç farklı biçimde tanımlanmış. Bölüm 5 §5.5.1: `Siniflandirici` (Protocol), `siniflandir(istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu`, istek içinde `kategori_sozlugu` var. Kalıp Haritası §3.5: `SiniflandiriciPort`, `siniflandir(islem) -> KategoriTahmini`, ek olarak `adi()` metodu. C4 bölümü §5.3.1 sınıf diyagramı: `SiniflandiriciPort.siniflandir(islem: Islem) -> KategoriTahmini`. Teknoloji bölümü §5.3.2: `siniflandir(islem) -> SiniflandirmaSonucu`. Buna bağlı olarak sözleşme testi de üç farklı listeyle verilmiş: §5.5.3'te S0–S8 + 4 LLM maddesi (18 vaka), §3.5'te 5 madde, §5.3.2'de 10 vaka. Yani "iki uygulamanın AYNI sözleşme testini geçmesi" iddiasının somut dayanağı yok: hangi sözleşme?

**Oneri:** Tek bir port dosyası ve tek bir sözleşme testi dosyası sabitle. Önerim Bölüm 5 §5.5.1'deki sürüm (DTO girdili `SiniflandirmaIstegi` + `kategori_sozlugu` kapalı sözlük), çünkü LLM halüsinasyonuna karşı tek savunma orada. `SiniflandiriciPort`/`KategoriTahmini`/`adi()` geçen tüm yerleri (§3.5, §3.6, §3.7, C4 §5.3.1 sınıf diyagramı, workspace.dsl, §5.3.2) bu imzaya çevir. Sözleşme maddelerini tek numaralı listeye (S0–S8 + LLM-E1..E4) indir ve her bölümde yalnızca bu listeye atıf yap.

### [kritik] İster 4 — maskeleme iki farklı mimariyle, iki farklı sarma sırasıyla anlatılmış

**Sorun:** Sarma sırası beş yerde anlatılıyor ve ikiye bölünüyor. (a) "Tüm zinciri sarar": Bölüm 5 §5.2 `konteyner.py` kodu `MaskeleyenSiniflandirici(LoglayanSiniflandirici(OnbellekliSiniflandirici(zincir)))` — kural tabanlı da maskeli veri görüyor; C4 §5.2.3 C3-b diyagramı da use-case'ten gelen ilk halkayı `MaskeleyenSiniflandirici` yapıyor ve altına "maskeleme EN DIŞTA olmak zorundadır" notu düşüyor. (b) "Yalnızca LLM dalını sarar": Kalıp Haritası §3.7.1 bunu açık gerekçeyle savunuyor ("tüm zinciri maskeleseydik kural tabanlının doğruluğunu kendi elimizle düşürür, ölçümü geçersiz kılardık"); Kalite bölümü ADR-0002 kurulum kodu `KuralTabanli.sonraki(MaskeleyenSiniflandirici(LlmSiniflandirici()))`; Teknoloji bölümü §5.4.2 akış diyagramı da kuralı ham veriyle çalıştırıyor. Üstüne iki ayrı maskeleme mekanizması var: Kalite §4.4.2 çalışma-anı Decorator + bellekte `MaskelemeOturumu` geri eşleme tablosu (oturum kapanınca silinir) ile Teknoloji §5.2.3 DDL'inde kalıcı `islem.aciklama_maskeli` kolonu ("LLM'e YALNIZCA bu gider") — ikisi aynı anda doğru olamaz, ve kolonu kimin doldurduğu hiçbir yerde yazmıyor. Bu belirsizlik yüzünden `test_maskeleyici_en_distaki_susleyicidir` (§5.3.6) ve `test_maskeleme_sirasi.py` (C4 §5.2.3) hangi kuralı doğrulayacağını bilmiyor.

**Oneri:** (b)'yi seç ve her yerde uygula: maskeleyici yalnızca LLM dalını sarar, ama LLM dalının en dışındadır (önbellek/log/ölçüm onun İÇİNDE kalır). Bölüm 5 §5.2 `konteyner.py` kodunu ve C4 C3-b diyagramını buna göre düzelt; C3-b'nin altındaki "en dışta" notunu "LLM dalının en dışında" diye netleştir. Testin adını `test_maskeleyici_llm_dalinin_en_disinda` yap ve iki şeyi birden doğrula: (1) kural halkasına ham açıklama gidiyor, (2) LLM istemcisine giden gövdede desen eşleşmesi 0. `islem.aciklama_maskeli` kolonunu şemadan çıkar (maskeleme çalışma anında, çıkış sınırında yapılır) ya da tam tersine Decorator'ı çıkar — ama ikisini birden tutma.

### [kritik] İdempotentlik — işlenmekte olan dosya ikinci kez işlenmeye başlayabilir

**Sorun:** İşleme Hattı §3.2'deki kural: "Kısa devre YALNIZCA `durum = TAMAMLANDI` için yapılır. `KARANTINA` veya `ISLENIYOR` durumundaki bir hash tekrar görülürse dosya yeniden denenir." Buna karşılık §4.1'deki hibrit izleme kararı her 5 dakikada bir mutabakat taraması yapıp "IslenenEkstre'de TAMAMLANDI olmayan" her dosyayı kuyruğa koyuyor. 3.000 satırlık bir PDF 5 dakikadan uzun sürerse, hâlâ `ISLENIYOR` olan dosya ikinci kez işlenmeye başlar. §3.6.2'deki kurtarma taraması bunu 10 dakikalık bayatlık eşiğiyle çözmüş, ama §3.2'deki kural koşulsuz; ikisi birbiriyle çelişiyor. Ayrıca o kurtarma taraması `kayit.sonGuncelleme` alanını okuyor, oysa §3.2'deki `IslenenEkstre` tablosunda böyle bir alan yok (`ilkIslemeZamani`, `sonIslemeZamani` var).

**Oneri:** §3.2'deki kuralı şöyle yaz: `TAMAMLANDI` → atla; `ISLENIYOR` ve `sonIslemeZamani` 10 dakikadan taze → atla (başka bir çalıştırma sürüyor); `ISLENIYOR` ve bayat → kurtarma, yeniden dene; `KARANTINA` → yalnızca kullanıcı `yeniden-dene/` klasörüne taşırsa. `IslenenEkstre` tablosuna `sonGuncelleme` alanını ekle (ya da kurtarma taramasını `sonIslemeZamani` üzerinden yaz) ve `test_islenmekte_olan_ekstre_ikinci_kez_baslatilmaz` testini §3.6.4 listesine ekle.

### [kritik] İdempotentlik — `--zorla` bayrağı tasarım gereği hiçbir şey yapmıyor

**Sorun:** Kalite bölümü T-6 ve ADR-0004: "Banka ekstreyi düzeltip yeniden yayınlarsa sistem onu 'zaten işlendi' sanar; elle `--zorla` bayrağı gerekir" ve Bölüm 5 §5.7.2'de `EkstreIceAktarmaIstegi(..., zorla_yeniden: bool = False)` alanı var. Ama `--zorla` yalnızca Seviye 1'i (dosya hash kısa devresi) atlar; İşleme Hattı §3.5.2'deki algoritma devam edip Seviye 3 çok kümeli farkı hesaplar ve `gelenAdet <= mevcutAdet` olduğu için **0 ekleme** yapar. Yani düzeltilmiş ekstre yeniden içe aktarılmak istendiğinde bayrak işe yaramaz; düzeltme yalnızca gerçekten yeni satır eklenmişse (senaryo 4) etkili olur, değişmiş satırlarda değil.

**Oneri:** `--zorla`nın semantiğini açıkça tanımla: ya (A) ilgili ekstreye bağlı işlemleri önce mantıksal olarak sil/arşivle sonra yeniden içe aktar (ve bu kararı bir ADR eksi maddesine yaz), ya da (B) bayrağı tasarımdan tamamen çıkar ve T-6'daki "elle `--zorla` gerekir" cümlesini "düzeltilmiş ekstre desteklenmez, kullanıcı etkilenen işlemleri elle düzeltir" olarak değiştir. Hangi yolu seçersen seç `zorla_yeniden` için bir kabul testi yaz; şu anki haliyle hoca "bu bayrak ne yapıyor?" diye sorarsa cevap yok.

### [kritik] İster 5 — ADR numaralandırması beş farklı şema, ADR-0008 dört ayrı karar

**Sorun:** Her bölüm kendi ADR numaralandırmasını kullanmış: Bölüm 5 §5.3.2 ağacı (0001 mimari stil, 0002 dil/Python, 0003 sınıflandırıcı portu, 0004 adapter, 0005 idempotent, 0006 maskeleme, 0007 singleton, 0008 C4-Code), Kalıp Haritası §3.0.1 (0005 Repository, 0006 Specification, 0007 Command, 0008 Adapter, 0009 Strategy ... 0014 Facade), İşleme Hattı §8 (0003 hat adımları, 0008 hat ekseni, 0009 hibrit izleme, 0010 idempotentlik, 0011 Outbox, 0012 bütçe tetikleme, 0013 mikroservis reddi), Kalite §4.3.1 (0002 sınıflandırıcı portu, 0003 Adapter, 0005 maskeleme, 0008 ölçüm stratejisi, 0010 önbellek reddi), C4 §5.5.1 teslim ağacı (0003 Repository+Specification, 0005 Adapter, 0007 idempotentlik, 0008 Structurizr, 0009 belge formatı, 0010 C4-Code), Teknoloji bölümü (0008 dil seçimi, 0009 anahtar yönetimi, 0010 ORM reddi, 0011 geri düşme, 0012 zaman aşımı sayıları). ADR-0008 tek başına "Adapter", "hat ekseni", "ölçüm stratejisi", "Structurizr" ve "dil seçimi" anlamlarına geliyor. İster 5'in "en az 4 ADR" maddesi sayıca karşılanıyor ama izlenebilirlik tabloları (§3.16, §4.6, §5.5.4) birbirine atıf yapamıyor.

**Oneri:** Tek bir `docs/adr/README.md` indeks tablosu yap, numaraları sıfırdan ve tek elden ver, sonra bütün bölümlerdeki her ADR atfını bu indekse göre düzelt. Mantıklı bir sıra: 0001 mimari stil, 0002 dil + mimari test, 0003 sınıflandırıcı portu ve DIP, 0004 hibrit zincir, 0005 Adapter + okuyucu seçici, 0006 Repository, 0007 Specification + Composite, 0008 Command + geri alma, 0009 idempotentlik (3 seviye), 0010 maskeleme ve süsleyici sırası, 0011 olay kanalı + hat ekseni, 0012 doğruluk ölçüm stratejisi, 0013 Singleton reddi, 0014 önbellek, 0015 dokümantasyon araç zinciri, 0016 C4-Code modellenmemesi. ADR sayısı iddiasını da tek yerde ("16 ADR") sabitle — şu anda metinde 11, 10, ≥6 ve 8 rakamları dolaşıyor.

### [kritik] İster 4 — örnek doğruluk raporundaki sayılar kendi içinde tutmuyor

**Sorun:** Kalite bölümü §4.5.5'teki örnek rapor: (1) Hibrit zincirin makro-F1'i 0.85 yazıyor, ama aynı raporun sınıf bazlı tablosundaki 12 F1 değerinin ortalaması (0.95+0.94+0.89+0.82+0.91+0.77+0.72+0.70+0.62+1.00+1.00+0.50)/12 = 0.82. (2) Sınıf bazlı `n` sütununun toplamı 212, oysa kapalı değerlendirme kümesi 200 ve 4'ü `Belirsiz` (yani 196 olmalı). (3) "Diğer" kategorisinde anma 0.46 ve sınıf tablosunda "✔" işaretli, ama eşik denetimi tablosunda aynı satır "⚠" ve eşik "hiçbir sınıfta anma < 0.50". (4) Tüm sayılar henüz ölçülmeden şablona yazılmış; hoca "testle kanıtla, tahmine bırakma" (h1) diyen biri olarak uydurma sayıyı yakalarsa savunmada en zayıf nokta burası olur.

**Oneri:** Rapor şablonundaki bütün sayısal hücreleri `—` yap ve başına "ÖRNEK BİÇİM — gerçek değerler `olcum dogruluk` komutuyla üretilir" notu koy. Hesaplanan değerleri (makro-F1, n toplamı, eşik denetimi) elle değil `DogrulukDegerlendirici` üretmeli; `test_dogruluk_raporu_tutarli` adlı bir test ekle: sınıf F1'lerinin ortalaması raporun makro-F1'ine eşit, n toplamı küme boyutuna eşit, ve eşik ihlali her iki tabloda aynı işareti alıyor.

### [kritik] Önbellek: ADR'de reddedilmiş, tasarımın altı ayrı yerinde kullanılıyor

**Sorun:** Kalite bölümü ADR-0010: "LLM yanıt önbelleği — **Reddedildi**, v1 için seçenek A (önbellek yok)" ve T-5 bunu "performans ↔ güncellik" takası olarak gerekçelendiriyor. Buna rağmen `OnbellekliSiniflandirici` şurada yaşıyor: Bölüm 5 §5.2 `konteyner.py` kodu (zincirin içinde), Bölüm 5 §5.3.2 dosya ağacı (`onbellekli_siniflandirici.py`), Kalıp Haritası §3.7 (Decorator'ın dört ilgisinden biri, süzgeci "geçti"), §3.8 olay tablosunda `OnbellekTemizleyici` dinleyicisi, Bölüm 5 UC-4'te "önbellek geçersizleştirilmelidir" trade-off'u, C4 §5.2.3 C3-b diyagramında bileşen (teknoloji: "dict + SQLite"), Teknoloji §5.4.2'de `onbellek_gecerlilik_gun = 30` ayarı ve A5 aşamasında "OnbellekliSiniflandirici yazılır".

**Oneri:** Karar ver ve tek yöne temizle. Önerim: ADR'yi "Kabul edildi — seçenek C" yap (anahtar maskelenmiş metinden üretilir, `KategoriDuzeltildi` olayında ilgili girdi silinir), çünkü bileşen zaten her yere yazılmış ve Decorator kalıbının en iyi örneği o. O zaman T-5'in "v1'de kapalı" cümlesini de güncelle. Reddetmeye devam edeceksen `onbellekli_siniflandirici.py`, `OnbellekTemizleyici`, `onbellek_gecerlilik_gun`, C3-b'deki kutu ve A5'teki madde tek tek silinmeli.

### [onemli] State kalıbı: "kullanılmadı" diye reddedilmiş, dört yerde kullanılıyor

**Sorun:** Kalıp Haritası §3.13 State'i gerekçeli olarak reddediyor: "Ekstre akışında davranış duruma göre değişmiyor... Durum bir `enum` alanı + idempotency kontrolüyle temsil edilir." Ama İşleme Hattı §4.3.4: "Durum geçişleri `if/else` zinciriyle değil, **State kalıbıyla** modellenir" + tam `stateDiagram-v2`; §5.2 bütçe tetiklemede `Normal`/`EsigeYaklasti`/`Asildi` sınıfları ve "Bu tam olarak State kalıbıdır"; §10 anti-kalıp tablosunda "durum geçişleri State kalıbıyla"; Teknoloji §5.1.4'te `alan/ekstre.py → EkstreDurumu (State)` ve §5.3.3'te `test_tamamlandi_durumunda_isle_cagrisi_yutulur` testi. Hocanın ölçütü "bir kalıbı ne zaman kullanmamak gerektiğini bilmek" olduğu için bu çelişki tam da savunmada sorulacak yerde.

**Oneri:** State'i **kullanılan** kalıplar listesine al (14. kalıp, ADR'si İşleme Hattı §4.3.4'e bağlansın) ve §3.13'ten çıkar; gerekçesi zaten §4.3.4'te hazır ("`Tamamlandi` ve `ZatenIslendi` durumlarının `isle()` metodu çağrıyı sessizce yutar — idempotentliğin nesne yönelimli ifadesi"). §3.0.1 tablosunu ve §3.14 süzgeç tablosunu buna göre güncelle. Bütçe durumu için State kullanmayı ise bırakabilirsin (orası gerçekten bir hesaplanan değer), ama o zaman §5.2'deki `ButceDurumu` arayüzünü de sadeleştir.

### [onemli] İster 3 — "hat ekseni orkestratör, yan dallar olay" kararı hiçbir diyagramda uygulanmamış

**Sorun:** İşleme Hattı §2.2 açık bir melez karar veriyor ve ADR'ye bağlıyor: "Hattın ana ekseni (adım 1→2→3→4) bir orkestratör Facade tarafından açıkça sıralanır — akış tek dosyada okunur. Yan dallar olay tabanlıdır." Ama hiçbir sıra diyagramında orkestratör yok: Bölüm 5 §5.7.3'te `KNL->UC1`, `KNL->UC2`, `KNL->UC5`, `KNL->UC6` — her adım olay kanalından tetikleniyor; İşleme Hattı §5.4 ve C4 §5.3.2.1 aynı şekilde saf olay zinciri. C2 konteyner diyagramında da Facade kutusu yok. Üstelik Facade'ın adı üç yerde üç farklı: `EkstreIslemeOnYuzu` (Bölüm 5 §5.2), `FinansAjaniUygulamasi` (§3.14), "hat orkestratörü Facade" (§10).

**Oneri:** Melez kararı gerçekten uygula: sıra diyagramlarında adım 1→2→3→4'ü `HatOrkestratoru` (tek ad seç) çağırsın, `ButceAsildi` → rapor/bildirim dalını olay kanalında bırak. C2'ye `Hat Orkestratörü` kutusunu ekle, workspace.dsl'e de. Alternatifi: §2.2'deki melez kararı iptal edip "tamamen olay güdümlü" de ve Facade'ı yalnızca CLI girişinde bırak — ama o zaman §2.2'nin "akış okunabilirliği" gerekçesi ve ilgili ADR düşer, bunu da yaz.

### [onemli] Paket/klasör şeması dört farklı; portların hangi katmanda yaşadığı çelişkili

**Sorun:** Bölüm 5 §5.3.2: `src/finans_ajani/{domain, uygulama, altyapi, arayuz, kurulum}`, portlar `uygulama/portlar/`. Kalıp Haritası §3.0.4: `src/finans_ajani/{domain, application, infrastructure, arayuz}`, portlar **`domain/ports/`** (gerekçe: "Hexagonal'ın kuralı: çekirdek, ihtiyacı olan arayüzü kendisi tanımlar"). C4 §5.3.3 ve §5.5.1: `finans_ajani/{domain, application, infrastructure, interface, ortak}`, portlar `application/ports/`. Teknoloji §5.1.4: `finans_ajani/{alan, uygulama, altyapi, arayuz}`, portlar `uygulama/portlar/`. İster 1'in kanıtı "use-case katmanı tek porta bağlıdır" olduğu için portun hangi katmanda olduğu tam da denetlenecek şey; dört şema aynı anda doğru olamaz, ayrıca `tests/mimari/test_bagimlilik_yonu.py`'deki `IZINLI_BAGIMLILIKLAR` sözlüğü yalnızca Bölüm 5 şemasına göre yazılmış, diğer üç şemada çalışmaz.

**Oneri:** Tek şema: `src/finans_ajani/{alan|domain, uygulama, altyapi, arayuz, ortak, kurulum}` (Türkçe/İngilizce karışımını da bitir — tasarımın geri kalanı Türkçe, `alan/uygulama/altyapi/arayuz` tutarlı olur). Portları `uygulama/portlar/` altında tut ve §3.0.4'teki `domain/ports` tercihini oraya taşı; gerekçeyi ADR'de tek cümleyle yaz ("portu kullanan katman tanımlar; domain hiçbir port bilmez, çünkü domain hiçbir dış kaynağa ihtiyaç duymaz"). Sonra dört ağacı, import-linter `setup.cfg` katman listesini, AST testini ve workspace.dsl'i aynı adlara çevir.

### [onemli] Dokümantasyon araç zinciri çelişkili: AsciiDoc mu Markdown mı, PlantUML mi Mermaid mi

**Sorun:** C4 bölümü §5.1.3 ve §5.4.2 gerekçeli bir karar veriyor: "Markdown + Mermaid + Pandoc; AsciiDoc reddedildi" (ADR-0009) ve "C4 diyagramlarının tek kaynağı workspace.dsl, CI Mermaid'e dışa aktarır; 4+1 görünümleri elle Mermaid". Ama Bölüm 5 §5.3.2 dosya ağacında `docs/arc42/01-giris-ve-hedefler.adoc` (AsciiDoc), `docs/diagrams/*.puml` (PlantUML) ve §5.4.4 CI adımında `asciidoctor-pdf docs/arc42/*.adoc` var. Teknoloji §5.1.2 tablosu da "Belge: AsciiDoc + Asciidoctor, Diyagram: PlantUML + Structurizr DSL" diyor. Üç bölüm üç farklı araç zinciri kuruyor; C4 bölümündeki 9 adımlı CI denetimi (mermaid-cli, markdown-link-check) diğer ikisinde çalışmaz.

**Oneri:** C4 bölümündeki kararı tek doğru kabul et (Markdown + Mermaid + Structurizr DSL + Pandoc) — gerekçesi en sağlam, GitHub'da ek araçsız görünüyor. Bölüm 5 §5.3.2 ağacındaki `.adoc` ve `.puml` uzantılarını `.md`/`.mmd` yap, §5.4.4 CI adımındaki `asciidoctor-pdf` satırını `pandoc` ile değiştir, Teknoloji §5.1.2 tablosunun son iki satırını düzelt.

### [onemli] Veri modeli üç farklı şema; Outbox ve rapor tabloları hiçbir DDL'de yok

**Sorun:** İşleme Hattı §3.2'deki `IslenenEkstre` tablosu (`icerikOzeti` PK, `durum`, `denemeSayisi`, `sonIslenenSatir`, `kaynakBanka`, `boyut`) ile Teknoloji §5.2.3'teki `ekstre` tablosu (`id` PK, `dosya_hash` UNIQUE, `durum`, `islem_sayisi`) aynı şeyin iki farklı hali; alan adları ve birincil anahtar bile farklı. §3.6.3'ün dayandığı `gidenOlaylar` (Outbox) tablosu ve §5.3'ün dayandığı `UretilenRapor` tablosu hiçbir DDL'de yok. Komut geçmişi §3.3.4'te `komut_gecmisi(komut_id, tip, zaman, durum, ust_komut_id, yuk_json)`, Teknoloji §5.2.3'te ise `KATEGORI_DUZELTMESI(id, islem_id, onceki_kategori, yeni_kategori, zaman, geri_alindi)` — ikisi farklı tasarım (biri jenerik komut, diğeri sadece kategori düzeltmesi; `MakroKomut` ikincisine sığmaz). `SINIFLANDIRMA_DENEMESI` ve `ALTIN_KUME` tabloları yalnızca Teknoloji bölümünde var.

**Oneri:** Tek bir `docs/arc42/08` veya `altyapi/depo/sema.sql` dosyasında birleşik DDL yaz: `ekstre` (içerik özeti UNIQUE + durum + denemeSayisi + sonIslenenSatir + sonGuncelleme), `islem` (imza UNIQUE), `kategori`, `butce`, `komut_gecmisi` (jenerik, `yuk_json` + `ust_komut_id` — `MakroKomut` bunu gerektiriyor), `giden_olay` (Outbox), `uretilen_rapor` (PK: donem+kategori+esikTipi), `siniflandirma_denemesi`, `altin_kume`. Sonra ERD'yi, §3.2 tablosunu ve §5.2.3 DDL'ini bu tek şemaya göre yeniden yaz.

### [onemli] İster 4 — etiketli veri boyutu ve doğruluk eşikleri iki farklı set

**Sorun:** Kalite §4.5.1: 300 etiketli işlem, 12 kategori, 100 geliştirme / 200 kapalı; eşikler §4.5.3'te kural ≥0.60, LLM ≥0.80, hibrit ≥0.85, regresyon toleransı −0.03, maskeleme bedeli ölçülen −0.03. Teknoloji §5.3.7: "en az 150 etiketli işlem", 50 geliştirme / 100 değerlendirme; `test_kural_tabanli_dogruluk_esigin_uzerinde >= 0.70`, `test_llm_dogruluk_esigin_uzerinde >= 0.85`, `test_maskeleme_dogrulugu_bes_puandan_fazla_dusurmez <= 0.05`. Hoca "etiketli veriyle karşılaştırma" isterinin kanıtını soracak ve iki farklı küme boyutu + iki farklı eşik seti bulacak. Ayrıca §4.5.3 kural için 0.60, §5.3.7 aynı test için 0.70 diyor — aynı testin iki eşiği var.

**Oneri:** Tek set sabitle. 300'ü koru ama bölmeyi tek yerde yaz (100 geliştirme / 200 kapalı); eşikleri §4.5.3'teki tabloyu tek kaynak yap ve Teknoloji §5.3.7'deki test adlarının yanına o eşikleri yaz. Maskeleme bedeli için tek ölçüt seç (önerim: "makro-F1 düşüşü ≤ 0.05" — hem test hem trade-off satırı aynı sayıyı kullanır).

### [onemli] `GeriDusenSiniflandirici` ile `ZincirSiniflandirici` aynı işi iki kez yapıyor; devretme mekanizması iki farklı

**Sorun:** Teknoloji §5.4.2, LLM hata/zaman aşımında kural tabanlıya düşmeyi `GeriDusenSiniflandirici(birincil, yedek)` sarmalayıcısıyla çözüyor ve bunu ayrı bir ADR'ye bağlıyor. Ama Bölüm 5 §5.5.1 port docstring'i zaten şunu söylüyor: `SiniflandiriciKullanilamazHatasi` → "Zincir bir sonraki halkaya devreder (Chain of Responsibility)". Yani `ZincirSiniflandirici` LLM çöktüğünde zaten `VarsayilanSiniflandirici`'ya (veya bir sonraki halkaya) devrediyor — `GeriDusenSiniflandirici` ikinci bir çözüm. Dahası iki farklı devretme ölçütü dolaşıyor: Kalıp Haritası §3.6 ve ADR-0002 güven eşiğiyle devrediyor (kural ≥0.90 durur, LLM ≥0.60 durur), Bölüm 5 §5.5.1 istisna ile devrediyor (S3'e göre "karar veremedim" hata değil, DIGER+0.0 döner — o zaman zincir neye bakıp devredecek?).

**Oneri:** `GeriDusenSiniflandirici`'yı sil; işini `ZincirSiniflandirici`'ya ver. Zincirin devretme kuralını tek cümleyle sabitle: "Bir halka `SiniflandiriciKullanilamazHatasi` soyundan hata atarsa VEYA `kaynak == VARSAYILAN` ise VEYA `guven < halkaEsigi` ise bir sonraki halkaya devredilir; son halka her zaman yakalar." Bu kuralı port docstring'ine ve §3.6'ya aynı sözlerle yaz; `kaynak` alanına `+geri-dusme` eklemesini zincirin kendisi yapsın (doğruluk raporunun ayrımı korunur).

### [onemli] Tutar işareti iki farklı konvansiyonla tanımlı — bütçe toplamlarını sessizce bozar

**Sorun:** Bölüm 5 §5.5.1 port DTO'su: `tutar_kurus: int # her zaman pozitif; yon ayri alanda` + `yon: IslemYonu(BORC/ALACAK)`. Kalıp Haritası §3.4.2 (Adapter normalizasyonu): "Gider **negatif**, gelir **pozitif**. Dört farklı gösterim tek kurala indirgenir" ve `tutarKurus: int` işaretli. Teknoloji §5.2.1-§5.2.3: `Para.kurus` işaretli, `test_negatif_tutar_harcama_olarak_kabul_edilir`, DDL `tutar_kurus INTEGER`. Üç bölüm iki farklı konvansiyon kullanıyor; adaptör negatif üretip port pozitif beklerse Specification toplamları ve bütçe aşımı yanlış hesaplanır — ve bu hata sessizdir.

**Oneri:** Tek konvansiyon: **işaretli tamsayı kuruş** (gider negatif, gelir pozitif), `yon` alanı yok. Bölüm 5 §5.5.1'deki `SiniflandirmaIstegi`'nden `yon: IslemYonu` alanını çıkar (ya da `yon`u türetilmiş bir özellik yap: `BORC if kurus < 0`), sözleşme testindeki `test_her_islem_yonu_desteklenir` ve `tutar_kurus=-500` ile `GecersizSiniflandirmaIstegiHatasi` bekleyen parametreyi buna göre düzelt — şu an negatif tutar "geçersiz istek" sayılıyor, oysa gider tam da negatif.

### [onemli] `EkstreyiGeriAlKomutu` ile içe aktarma idempotentliği birbirini kilitliyor

**Sorun:** Kalıp Haritası §3.3'te `EkstreyiGeriAlKomutu` ("bir içe aktarmanın tamamı") somut komutlar arasında listeli. Ama bir ekstrenin içe aktarması geri alındığında `IslenenEkstre.durum = TAMAMLANDI` kaydına ne olacağı hiçbir yerde yazmıyor. Kayıt kalırsa: kullanıcı aynı dosyayı tekrar bıraksa Seviye 1 kısa devresi "zaten işlendi" der, dosya bir daha asla içe aktarılamaz — yani geri alma geri alınamaz hale gelir. Kayıt silinirse: §3.6.1'deki transaction sınırı kuralıyla ve denetim izi ilkesiyle ("geri alınan komut silinmez") çelişir. Ayrıca işlemler silinirse Seviye 3'teki `mevcutAdet` düşer ve daha önce atanmış `ordinal` değerleri yeniden kullanılabilir hale gelir — aynı işlem için farklı imza üretilebilir.

**Oneri:** Ya `EkstreyiGeriAlKomutu`'nu kapsamdan çıkar (en ucuz yol — "düzeltmeler geri alınır, içe aktarma geri alınmaz" diye yaz), ya da şu üçlüyü tanımla: (1) geri alma işlemleri silmez, `iptal = 1` ile işaretler; (2) `IslenenEkstre.durum` → `GERI_ALINDI` olur ve kısa devre yalnızca `TAMAMLANDI`'da çalıştığı için dosya yeniden işlenebilir; (3) `mevcutAdet` sayımı `iptal = 0` olanları sayar. Hangi yolu seçersen `test_geri_alinan_ekstre_yeniden_ice_aktarilabilir` testini yaz.

### [onemli] İdempotentlik anahtarının bileşeni `hesapId` hiçbir yerde üretilmiyor

**Sorun:** İşleme Hattı §3.4 doğal anahtar tablosu: `hesapId` = "IBAN'ın iç kimliğe eşlenmiş hali (ham IBAN saklanmaz — gizlilik)" ve Seviye 2'de de `SHA256(hesapId + "|" + bankaRefNo)`. Ama Teknoloji §5.2.3 DDL'inde `islem` tablosunda yalnızca `hesap_maskeli` var; IBAN → iç kimlik eşlemesini tutan bir tablo yok, eşlemeyi kimin ürettiği (adaptör mü, use-case mi) yazılmamış. Maskeli IBAN'dan (`TR** **** 1326`) iç kimlik türetilirse son 4 hanesi aynı iki hesap çakışır ve iki farklı hesabın aynı tarih/tutar/açıklamalı işlemleri tek sayılır — gerçek veri kaybı.

**Oneri:** `hesap` tablosu ekle: `hesap_id (PK, UUID) | iban_hash (SHA-256, UNIQUE) | maskeli_gosterim | banka_kodu`. Ham IBAN hiç saklanmaz ama hash'i saklanır, böylece aynı IBAN hep aynı `hesap_id`'ye eşlenir. `HesapNo` değer nesnesine `kimlik_hash()` metodu ekle ve §3.4'teki tabloya "`hesapId`, `hesap` tablosundan `iban_hash` üzerinden bulunur veya oluşturulur" satırını yaz.

### [onemli] `VarsayilanSiniflandirici` sözleşme testinin bir maddesini yapısal olarak geçemez

**Sorun:** Bölüm 5 §5.5.3 sözleşme testinde S8 maddesi var: `test_cekirdek_ornekleri_dogru_siniflandirir` — "MIGROS MMM ANKARA TR" → MARKET, "ISTANBULKART DOLUM" → ULASIM, "ENERJISA..." → FATURA. Kalite bölümü ADR-0002 ise şunu yazıyor: "Sözleşme testi `KuralTabanli`, `Llm`, `Maskeleyen` ve **`VarsayilanSiniflandirici`** gerçeklemelerinin **hepsine** uygulanır." Ama `VarsayilanSiniflandirici` tanımı gereği her zaman `DIGER` döner → S8'i geçemez. §5.5.4'teki örnek test sınıfları `VarsayilanSiniflandirici`'yı listelemiyor, yani iki bölüm birbirini tekzip ediyor.

**Oneri:** Sözleşme testini ikiye ayır: `SiniflandiriciSozlesmeTesti` (S0–S7: tip, kapalı sözlük, güven aralığı, yan etkisizlik, hata soyu, kararlılık, aptal korumalı arayüz — her gerçekleme geçer) ve `IsleyenSiniflandiriciTesti(SiniflandiriciSozlesmeTesti)` (ek olarak S8 çekirdek örnekler — yalnızca kural, LLM, zincir ve süsleyiciler geçer). `VarsayilanSiniflandirici` birinciyi geçer. ADR-0002'deki cümleyi ve §5.5.5 özet tablosunu bu ayrıma göre düzelt — bu ayrım savunmada "LSP'yi gerçekten anlamış" izlenimi de verir.

### [onemli] S6 "aynı girdi aynı çıktı" MUST'ı gerçek LLM'de kanıtlanamıyor; LSP iddiası sahte istemciye dayanıyor

**Sorun:** Bölüm 5 §5.5.1 port sözleşmesi S6'yı MUST olarak yazıyor: "Aynı istek, aynı yapılandırmayla ayni oturumda ayni kategoriyi dondurur." Ama Kalite ADR-0002 kendi tablosunda LLM için "Determinizm: Yok (temperature=0 ile yaklaşık)" diyor; ADR-0008 de LLM çağrılarını CI'dan tamamen çıkarıyor. Yani İster 1'in kanıtı olan "iki uygulama aynı sözleşme testini geçer" cümlesi, LLM tarafında yalnızca `SahteLlmIstemcisi`/`KayitliYanitIstemcisi` ile doğrulanıyor; gerçek sağlayıcıyla sözleşme testi hiç koşmuyor (Bölüm 5 §5.5.5'te `@pytest.mark.canli` "yalnızca gecelik" deniyor ama ne CI'da ne yol haritasında yeri var). Hoca "LLM tabanlı sınıflandırıcınız bu sözleşmeyi gerçekten geçiyor mu?" diye sorarsa elde kanıt yok.

**Oneri:** İki şey yap: (1) S6'yı MUST'tan "SHOULD — `temperature=0` ve sabit istem sürümüyle; gerçeklemenin determinizm garantisi yoksa bu madde `canli` işaretli testte raporlanır, kırmızı yapmaz" diye yumuşat ve bunu açıkça ADR'de bedel olarak yaz. (2) Yol haritası A6'ya "`pytest -m canli` ile tam sözleşme testinin gerçek sağlayıcıda **bir kez** koşturulması ve çıktısının `docs/olcumler/canli-sozlesme-kosusu.md` olarak depoya commit edilmesi" maddesini ekle — teslimde elinde tek bir gerçek koşu kanıtı olsun.

### [onemli] Önbellek sözleşmenin CQS maddesini ihlal ediyor

**Sorun:** Bölüm 5 §5.5.3'te S4/S4b maddeleri: `siniflandir()` bir sorgudur, "hiçbir depoya yazmaz" ve bu `casus_depo.yazma_sayisi == 0` ile ölçülüyor. §5.5.4'te zincir ve süsleyiciler de aynı sözleşmeden geçiriliyor. Ama C4 §5.2.3 C3-b diyagramı `OnbellekliSiniflandirici`'nın teknolojisini "dict + **SQLite**" yazıyor ve Teknoloji §5.4.2'de `onbellek_gecerlilik_gun = 30` kalıcı bir önbellek ima ediyor. Kalıcı önbellek diske yazar → S4 ihlal edilir, `TestOnbellekliSiniflandirici` sözleşme testinden geçemez.

**Oneri:** S4'ü hassaslaştır: "Sınıflandırma sonucunu alan deposuna (`IslemDeposu`, `KategoriAtamaDeposu`) yazmaz; kendi iç önbelleği/ölçüm kaydı bu kuralın dışındadır ve çağıranın gördüğü sonucu değiştirmez." `casus_depo` yalnızca alan depolarını izlesin. Alternatifi: önbelleği salt bellek içi yap (`dict`, süreç ömrü) — o zaman C3-b'deki "SQLite" etiketini ve `onbellek_gecerlilik_gun` ayarını sil.

### [onemli] Performans eşiği KS-09 kendi gecikme sayılarıyla aritmetik olarak tutmuyor

**Sorun:** Kalite KS-09: 3.000 satırlık ekstre, LLM etkinken uçtan uca ≤ 180 saniye. Aynı bölümün §4.5.5 raporu LLM p50 gecikmesini 310 ms, hibrit zincirde LLM'e giden oranı ~%34 veriyor. 3.000 × 0,34 = ~1.020 çağrı × 0,31 sn ≈ 316 saniye — eşiğin iki katı. Teknoloji §5.4.2'de `llm_toplu_boyut = 20` (toplu istek) var ve bu süreyi düşürür, ama o zaman da "p50 310 ms / işlem" ölçüsü ve sözleşme testindeki tekil `siniflandir(istek)` imzası toplu istekle uyuşmuyor — port tekil, uygulama toplu.

**Oneri:** Porta toplu metodu resmen ekle (`siniflandir_hepsi(istekler) -> list[SiniflandirmaSonucu]`, varsayılan uygulaması tekili döngüyle çağırır; sözleşme testine "sıra korunur, uzunluk eşittir" maddesi zaten §5.3.2'de var). Sonra KS-09'un LLM eşiğini toplu boyutla tutarlı hesapla (3.000 × 0,34 ÷ 20 = ~51 istek × ~2 sn ≈ 100 sn → eşik 180 sn makul) ve bu hesabı senaryonun altına bir satır olarak yaz — hoca "bu 180 nereden geldi?" diye sorduğunda hazır cevap olur.

### [onemli] Repository `bul()` imzası üç farklı; reddedilen Specification→SQL çevirici dosya ağacında duruyor

**Sorun:** Kalıp Haritası §3.1: `bul(secici, donem) -> List<Islem>` ve §3.2'deki ayrıma göre `secici` bir `IslemSecici` (Specification). C4 §5.3.1 sınıf diyagramı: `bul(spec: ButceKurali) -> Iterable` — yanlış tip, `ButceKurali` limit+dönem taşıyan bir değerlendirici, seçici değil. Bölüm 5 §5.2'deki port listesinde `IslemDeposu`'nun imzası hiç verilmemiş. Ayrıca §3.1 açıkça "**Specification → SQL çevrimi yapmıyoruz**, dönem bazlı dar bir küme çekilip kural bellekte değerlendirilir" diyor, ama Bölüm 5 §5.3.2 dosya ağacında `altyapi/kalicilik/sqlite/specification_cevirici.py # ButceKurali -> WHERE` dosyası var.

**Oneri:** `IslemDeposu` portunun imzasını tek yerde sabitle: `bul(secici: IslemSecici, donem: Donem) -> Iterable[Islem]`. C4 sınıf diyagramındaki `ButceKurali` tipini `IslemSecici` yap. `specification_cevirici.py` dosyasını ağaçtan sil ve yerine §3.1'deki "bellekte değerlendirme" kararını ADR'nin eksi maddesi olarak koru ("aylık ~300-800 işlem için kural→SQL çevirici yazmak Reinventing the Wheel olurdu; veri büyürse yeniden bakılır").

### [onemli] Ordinal tanımı iki yerde çelişkili — üstelik tasarım kendi tanımını "yanlış yaklaşım" ilan ediyor

**Sorun:** Kalıp Haritası §3.4.2: "`gunIciSira`: adaptör, aynı `(tarih, tutar, açıklama)` üçlüsünü **dosya içinde** kaçıncı kez gördüğünü sayar." İşleme Hattı §3.5.1 ise birebir şunu yazıyor: "**Yanlış yaklaşım (kullanılmayacak):** Ordinal'i yalnızca *dosya içi* satır sırasına göre vermek. Bu, kısmi örtüşen ekstrelerde çöker." ve doğru yaklaşımı "ordinal veritabanındaki mevcut sayıya göre atanır" olarak tanımlıyor. Yani Adapter bölümündeki `dogalAnahtar` tanımı, idempotentlik bölümünün reddettiği yöntem. Buna bağlı bir mimari sonuç da var: ordinal DB sayımına bağlıysa doğal anahtar **adaptörde üretilemez** (adaptör depoyu tanımaz), use-case'te üretilmelidir — ama §3.4.2 tablosu `dogalAnahtar`ı adaptörün ürettiği `HamIslem` alanları arasında sayıyor.

**Oneri:** Sorumluluğu net ayır: adaptör `HamIslem` üretir ve **grup anahtarının bileşenlerini** (hesap, tarih, tutarKurus, normalizeAciklama, bankaRefNo) verir, `dogalAnahtar`ı **üretmez**. Doğal anahtar + ordinal, `EkstreIceAktarUseCase` içinde §3.5.2 algoritmasıyla hesaplanır (idempotentlik bir iş kuralıdır — zaten ADR-0004 böyle diyor). §3.4.2 tablosundan `dogalAnahtar` satırını çıkar, §3.4.1'deki `gunIciSira` cümlesini düzelt.

### [onemli] Parçalı commit, kendi "ya hepsi ya hiçbiri" MUST kuralını deliyor

**Sorun:** İşleme Hattı §3.6.1 MUST olarak yazıyor: "Bir ekstre dosyasının bütün işlemleri **ve** o dosyanın `IslenenEkstre` kaydı **aynı transaction içinde** yazılır. Ya hepsi, ya hiçbiri." Hemen ardından §3.6.2 bunu 500'lük parçalara bölüyor ve ara commit'ler yapıyor — yani kısmi durum kalıcı hale geliyor, MUST ihlal ediliyor. §3.6.2 bunu "`sonIslenenSatir` bir optimizasyondur, doğruluk şartı değildir" diye savuşturuyor ama kuralın kendisi hâlâ MUST yazılı.

**Oneri:** §3.6.1'in kuralını gerçeğe uyarla: "Bir **parça**nın işlemleri ve `IslenenEkstre` ilerleme kaydı aynı transaction içinde yazılır; `TAMAMLANDI` durumu ve Outbox olayı ayrı ve son transaction'dadır. Kısmi içe aktarma güvenlidir çünkü yeniden çalıştırma idempotenttir." Bu cümle aynı zamanda bölümün ana tezini (idempotentlik güvenilirlik gereksinimini düşürür) güçlendirir. Ayrıca `PARCA_BOYUTU = 500` seçiminin gerekçesini bir cümleyle yaz, yoksa hocanın "Neden 5 dakika? Bilmiyorum, DOKUNMAYIN" karşı-örneğine düşersin.

### [onemli] İster 4 — kural ve LLM aynı girdiyi görmüyor, "aynı etiketli veriyle karşılaştırma" bu haliyle adil değil

**Sorun:** Kalıp Haritası §3.7.1 doğru bir gözlemle maskelemeyi yalnızca LLM dalına koyuyor: kural tabanlı ham açıklamayı görür, LLM maskeli açıklamayı görür. Ama Kalite §4.5'teki karşılaştırma bunu bir ölçüm kısıtı olarak hiç yazmıyor; §4.5.5 tablosunda "Kural tabanlı 0.61" ile "LLM (maskeli) 0.81" sanki aynı girdi üzerinde ölçülmüş gibi yan yana duruyor. T-1 yalnızca "LLM maskeli vs LLM maskesiz" farkını ele alıyor, "kural(ham) vs LLM(maskeli)" asimetrisini değil.

**Oneri:** §4.5.3'teki deney kurulumuna bir satır ekle: "Kural tabanlı sınıflandırıcı ham açıklamayı, LLM tabanlı sınıflandırıcı maskelenmiş açıklamayı görür; bu bilinçli bir asimetridir (ADR-maskeleme). Karşılaştırmanın adil olması için her iki sınıflandırıcı **ayrıca** maskelenmiş girdiyle de koşturulur ve rapora dördüncü satır olarak eklenir: `Kural tabanlı (maskeli)`." Bu dört satırlık tablo hem adaleti kurar hem T-1'in bedelini iki sınıflandırıcı için ayrı ayrı gösterir — savunmada güçlü bir ayrıntı.

### [kucuk] "kural" kelimesi use-case'te yasak mı değil mi — mimari test iki yerde ters tanımlı

**Sorun:** Kalıp Haritası §3.5: "Kodda doğrulanacak kural: `IslemleriSiniflandir` içinde ne `"llm"` ne `"kural"` kelimesi geçer." Kalite ADR-0002 aynı şeyi tekrarlıyor: "Use-case kodunda 'llm' veya 'kural' kelimesi hiç geçmez." Ama Bölüm 5 §5.4.3'teki gerçek test kodu açık bir not düşüyor: `# NOT: "kural" yasak DEGILDIR - ButceKurali bir domain kavramidir.` ve `YASAK_TERIMLER` listesinde "kural" yok. İkisi aynı anda doğru olamaz; dahası "kural" yasaklanırsa `ButceKontrolEt` use-case'i (`kurallar: tuple[ButceKurali, ...]`) testi kıracak.

**Oneri:** Bölüm 5 §5.4.3'teki hali doğru — "kural" yasaklanamaz. §3.5 ve ADR-0002'deki cümleleri düzelt: "`IslemleriSiniflandir` içinde `llm`, `openai`, `anthropic`, `kural_tabanli` gibi somut gerçekleme adları geçmez; `ButceKurali` bir domain kavramı olduğu için `kural` sözcüğü serbesttir." Yasak terim listesini tek yerde (test dosyasında) tut, diğer bölümler ona atıf yapsın.

### [kucuk] Olay adları ve yükleri bölümler arasında tutmuyor

**Sorun:** Aynı olay üç ada sahip: `EkstreIceAktarildi` (Bölüm 5 §5.7.3, §3.8 tablosu, Kalite ADR-0011) vs `IslemlerIceAktarildi` (C4 §5.2.3 workspace.dsl'de yok ama §5.3.2.1 sıra diyagramında ve Teknoloji §5.1.4'te var). `ButceEsigeYaklasti` (§3.8) vs `ButceEsigineYaklasildi` (İşleme Hattı §5.3). `EkstreKabulEdildi` yalnızca İşleme Hattı §5.3'te. Yükler de farklı: §3.8'de `EkstreIceAktarildi{ekstreId, islemSayisi, yinelenenSayisi}`, §5.3'te `{icerikOzeti, eklenenIds, atlanan}`.

**Oneri:** Tek bir olay sözlüğü yap (İşleme Hattı §5.3'teki tablo en eksiksiz hali) ve adları geçmiş zamanlı tek biçime sabitle: `EkstreBulundu`, `EkstreKabulEdildi`, `EkstreIceAktarildi`, `IslemlerSiniflandirildi`, `ButceEsigineYaklasildi`, `ButceAsildi`, `ButceNormaleDondu`, `KategoriDuzeltildi`, `RaporUretildi`, `EkstreKarantinayaAlindi`. Tüm sıra diyagramlarını ve §3.8'deki tabloyu bu sözlüğe göre düzelt; ortak zarf (`olayId`, `zaman`, `korelasyonId`) her olayda görünsün.

### [kucuk] Dosya izleyici portu: "iki gerçekleme var, meşru" ile "ikinci gerçekleme yok, port açmadık" çelişkisi

**Sorun:** Kalıp Haritası §3.13 sonundaki "fazlalık reddi" maddesi: "`KlasorIzleyici`'nin ikinci bir gerçeklemesi gündemde olmadığı için arayüz açılmadı." Teknoloji §5.6.3 ve §5.1.2 ise tam tersini söylüyor: "`DosyaIzleyici` portu + `WatchdogIzleyici` / `TaramaliIzleyici`" ve §10 anti-kalıp tablosunda "`EkstreIzleyiciPort` iki gerçeklemeye sahip (OS olayı, tarama) → meşru". İşleme Hattı §4.1 de hibrit izlemeyi (OS olayı + periyodik tarama) zorunlu kılıyor, yani iki gerçekleme gerçekten var.

**Oneri:** §3.13'teki o maddeyi sil. Port meşru ve gerekçesi hazır: hibrit izleme kararı (ADR) iki gerçeklemeyi birden gerektiriyor, üstelik testlerde `TaramaliIzleyici` ağsız/OS-olaysız koşturmayı mümkün kılıyor. Bunun yerine §3.13'e gerçekten tek gerçeklemeli bir örnek koy (ör. `Saat` portu yerine doğrudan `datetime.now()` — hayır, `SabitSaat` test gerçeklemesi var; en iyi aday `RaporBicimlendirici` için ayrı sınıf hiyerarşisi kurmama kararı).

### [kucuk] Rapor numaralandırması: üç ayrı bölüm "Bölüm 5" adını taşıyor

**Sorun:** Teslim edilecek metinde "# Bölüm 5 — Clean Architecture Katmanları...", "# 5. Mimari Dokümantasyonu: C4, 4+1..." ve "# Bölüm 5 — Teknoloji Yığını, Veri Modeli..." başlıkları birlikte duruyor; ayrıca kalıplar bölümü "# 3.", kalite bölümü "# Bölüm 4" numarasını kullanıyor ve iç alt numaralar (§5.5, §4.5, §3.5) çakışıyor. Bölümler arası atıflar ("§5.4'te anlatıldığı gibi") hangi bölümün 5.4'ü olduğu belirsiz.

**Oneri:** Raporu tek bir numaralandırmayla birleştir. Önerim: 1 Giriş ve hedefler, 2 Kısıtlar ve kapsam, 3 Mimari stil ve katmanlar, 4 Tasarım kalıpları, 5 İşleme hattı ve idempotentlik, 6 Kalite nitelikleri ve trade-off, 7 Gizlilik ve doğruluk ölçümü, 8 ADR'ler, 9 C4 ve 4+1, 10 Teknoloji/veri modeli/test, 11 Yol haritası, 12 Sözlükçe. Tüm çapraz atıfları bu numaralara çevir; arc42 eşlemesini C4 bölümündeki tablodan al.

### [kucuk] Terim ve sınıf adları bölümler arasında dağınık

**Sorun:** `GuvenSkoru` (Bölüm 5 değer nesneleri) / `Guven` (Teknoloji §5.2.1); `SiniflandirmaSonucu` / `KategoriTahmini`; `KategoriKodu` / `Kategori`; `IslemImzasi` / `dogalAnahtar`; `EkstreParmakIzi` / `dosya_hash` / `icerikOzeti`; `KategoriAtamaDeposu` (Bölüm 5 port listesi) ile `KATEGORI_DUZELTMESI` tablosu arasında eşleme yok; `KomutGecmisiDeposu` portu §3.1'de var, Bölüm 5 port listesinde yok.

**Oneri:** `docs/sozlukce.md` dosyasını gerçekten doldur ve her terim için tek bir kanonik ad seç; sonra metinde geçen eş anlamlıları tek tek değiştir. En kritik üçü: `GuvenSkoru`, `SiniflandirmaSonucu`, `EkstreParmakIzi` (dosya) + `IslemImzasi` (satır). Port listesini de tek yerde topla (Bölüm 5 §5.2'deki tablo) ve `KomutGecmisiDeposu`'nu ekle.

### [kucuk] Kalıcı komut nesnesinin yeniden kurulumu (rehydration) tanımsız

**Sorun:** Kalıp Haritası §3.3.4: "Uygulama açılışında son 200 kayıt okunur ve `geriAlYigini` yeniden kurulur → uygulama kapansa bile geri alma yaşar." Ama §3.3'teki sınıf diyagramında `KategoriDuzeltKomutu` alıcı olarak `IslemDeposu` referansı tutuyor; `yuk_json`'dan okunan bir komutun depoyu nereden alacağı yazılmamış. Ayrıca `MakroKomut`'un alt komutları `ust_komut_id` ile bağlı ama yeniden kurulumda ağacın nasıl yeniden inşa edildiği yok.

**Oneri:** Bir `KomutFabrikasi(depo_kataloğu)` ekle: `yuk_json`'daki `tip` alanına bakıp doğru komut sınıfını üretir ve alıcı portunu bileşim kökünden alır. §3.3.4'e iki cümle: "Komut kalıcılığı yalnızca veriyi saklar; alıcılar yeniden kurulumda `KomutFabrikasi` tarafından enjekte edilir. `ust_komut_id` olan kayıtlar önce gruplanır, sonra `MakroKomut` olarak kurulur." `test_uygulama_yeniden_baslatildiktan_sonra_geri_al_calisir` testini ekle.



## CELISKILER

- Maskeleme sarma sırası: Bölüm 5 §5.2 `konteyner.py` kodu ve C4 §5.2.3 C3-b diyagramı maskeleyiciyi TÜM zincirin en dışına koyuyor; Kalıp Haritası §3.7.1, Kalite ADR-0002 kurulum kodu ve Teknoloji §5.4.2 akış diyagramı YALNIZCA LLM dalını sardırıyor ve "tüm zinciri maskeleseydik ölçüm geçersiz olurdu" diyor. İster 4'ün kalbindeki karar iki farklı yönde yazılmış.

- Maskeleme mekanizması: Kalite §4.4.2 çalışma-anı Decorator + bellekte tutulan ve oturum bitince silinen `MaskelemeOturumu`; Teknoloji §5.2.3 DDL'i ise kalıcı `islem.aciklama_maskeli` kolonu ("LLM'e YALNIZCA bu gider"). İkisi aynı anda geçerli olamaz ve kolonu kimin doldurduğu yazılmamış.

- Sınıflandırıcı portu: Bölüm 5 §5.5.1 `Siniflandirici.siniflandir(SiniflandirmaIstegi) -> SiniflandirmaSonucu`; Kalıp Haritası §3.5 ve C4 §5.3.1 `SiniflandiriciPort.siniflandir(Islem) -> KategoriTahmini` (+`adi()`); Teknoloji §5.3.2 `siniflandir(islem) -> SiniflandirmaSonucu`. Üç farklı port, dolayısıyla üç farklı sözleşme testi listesi (18 / 5 / 10 madde).

- Önbellek: Kalite ADR-0010 "Reddedildi, v1'de kapalı"; buna rağmen `OnbellekliSiniflandirici` Bölüm 5 §5.2 kurulum kodunda, §5.3.2 dosya ağacında, §3.7'de, §3.8 `OnbellekTemizleyici` dinleyicisinde, C4 C3-b diyagramında, Teknoloji `onbellek_gecerlilik_gun` ayarında ve yol haritası A5'te var.

- State kalıbı: Kalıp Haritası §3.13 "kullanılmadı, çünkü davranış duruma göre değişmiyor"; İşleme Hattı §4.3.4 "durum geçişleri State kalıbıyla modellenir" (+ tam durum diyagramı), §5.2 bütçe durumları için State sınıfları, §10 anti-kalıp tablosu ve Teknoloji §5.1.4 `EkstreDurumu (State)`.

- Ordinal: Kalıp Haritası §3.4.2 `gunIciSira`yı "dosya içinde kaçıncı kez görüldüğü" diye tanımlıyor; İşleme Hattı §3.5.1 aynı yöntemi birebir "Yanlış yaklaşım (kullanılmayacak)" diye ilan edip ordinal'i DB'deki mevcut sayıya bağlıyor.

- İdempotentlik kısa devresi: İşleme Hattı §3.2 "`ISLENIYOR` durumundaki bir hash tekrar görülürse dosya yeniden denenir" (koşulsuz); §3.6.2 kurtarma taraması ise aynı durum için 10 dakikalık bayatlık eşiği arıyor. §4.1'deki 5 dakikalık mutabakat taraması bu açığı aktif olarak tetikler.

- Transaction sınırı: §3.6.1 "bütün işlemler ve `IslenenEkstre` kaydı AYNI transaction'da — ya hepsi ya hiçbiri (MUST)"; §3.6.2 ise 500'lük parçalarla ara commit yapıyor.

- Hat akışı: İşleme Hattı §2.2 "ana eksen bir orkestratör Facade tarafından sıralanır, yan dallar olay tabanlı" (ADR'ye bağlı karar); ama Bölüm 5 §5.7.3, İşleme Hattı §5.4 ve C4 §5.3.2.1 sıra diyagramlarının üçü de her adımı olay kanalından tetikliyor, orkestratör hiçbirinde yok.

- Paket yapısı ve port katmanı: Bölüm 5 `uygulama/portlar`, Kalıp Haritası §3.0.4 `domain/ports`, C4 §5.3.3 `application/ports`, Teknoloji §5.1.4 `uygulama/portlar`; ayrıca katman adları `domain/uygulama/altyapi` ↔ `domain/application/infrastructure` ↔ `alan/uygulama/altyapi` olarak üç dilde.

- Belge araçları: C4 §5.1.3 ve ADR "Markdown + Mermaid + Pandoc, AsciiDoc reddedildi"; Bölüm 5 §5.3.2 ağacı `.adoc` + `.puml` ve §5.4.4 CI'da `asciidoctor-pdf`; Teknoloji §5.1.2 tablosu "AsciiDoc + Asciidoctor, PlantUML".

- ADR numaraları: ADR-0008 beş bölümde beş ayrı karara işaret ediyor (Adapter / hat ekseni / ölçüm stratejisi / Structurizr DSL / dil seçimi). ADR-0003, 0005, 0007, 0009, 0010 için de aynı durum geçerli. ADR toplam sayısı metinde 11, 10, 8 ve "≥6" olarak dört farklı veriliyor.

- Doğruluk ölçümü: Kalite §4.5.1'de 300 etiketli işlem (100/200), eşikler 0.60/0.80/0.85; Teknoloji §5.3.7'de 150 etiketli işlem (50/100), eşikler 0.70/0.85. Maskeleme bedeli "2-4 puan" (T-1), "−0.03" (§4.5.5) ve "≤0.05" (§5.3.7) olarak üç farklı.

- Örnek doğruluk raporu kendi içinde tutarsız (§4.5.5): hibrit makro-F1 0.85 yazıyor ama sınıf F1'lerinin ortalaması 0.82; sınıf `n` toplamı 212, oysa kapalı küme 200 (−4 Belirsiz); "Diğer" anma 0.46 sınıf tablosunda ✔, eşik tablosunda ⚠.

- Tutar işareti: Bölüm 5 §5.5.1 `tutar_kurus` "her zaman pozitif, yön ayrı alanda" ve negatif tutarı geçersiz istek sayıyor; Kalıp Haritası §3.4.2 ve Teknoloji §5.2.1 "gider negatif, gelir pozitif" işaretli tamsayı kullanıyor.

- Specification→SQL: §3.1 "Specification → SQL çevrimi YAPMIYORUZ"; Bölüm 5 §5.3.2 dosya ağacında `specification_cevirici.py # ButceKurali -> WHERE` duruyor.

- Repository `bul()` imzası: §3.1 `bul(secici: IslemSecici, donem)`; C4 §5.3.1 sınıf diyagramı `bul(spec: ButceKurali)`.

- Mimari test yasak terimleri: §3.5 ve ADR-0002 "use-case'te 'kural' kelimesi geçmez"; Bölüm 5 §5.4.3'teki gerçek test kodu `# NOT: "kural" yasak DEGILDIR` diyor ve listeye koymuyor.

- Dosya izleyici portu: §3.13 "ikinci gerçeklemesi gündemde olmadığı için arayüz açılmadı"; Teknoloji §5.6.3 ve §10 "iki gerçeklemeye sahip (OS olayı, tarama) → meşru".

- Sözleşme testi kapsamı: Kalite ADR-0002 testin `VarsayilanSiniflandirici` dahil "hepsine" uygulandığını yazıyor; ama Bölüm 5 §5.5.3'teki S8 maddesi (MIGROS→MARKET vb.) `VarsayilanSiniflandirici` tarafından yapısal olarak geçilemez ve §5.5.4 onu listelemiyor.

- Devretme mekanizması: §3.6 ve ADR-0002 güven eşiğiyle devrediyor (0.90 / 0.60); Bölüm 5 §5.5.1 port docstring'i istisna (`SiniflandiriciKullanilamazHatasi`) ile devrediyor ve "karar veremedim hata değildir" (S3) diyor — bu ikisi birlikte zincirin ne zaman devredeceğini belirsiz bırakıyor. Ayrıca Teknoloji §5.4.2 aynı işi üçüncü bir sınıfla (`GeriDusenSiniflandirici`) yapıyor.

- Olay adları: `EkstreIceAktarildi` ↔ `IslemlerIceAktarildi`, `ButceEsigeYaklasti` ↔ `ButceEsigineYaklasildi`; aynı olayın yükü §3.8'de `{ekstreId, islemSayisi, yinelenenSayisi}`, §5.3'te `{icerikOzeti, eklenenIds, atlanan}`.

- Veri şeması: `IslenenEkstre` (İşleme Hattı §3.2) ile `ekstre` (Teknoloji §5.2.3) aynı tablonun iki farklı hali (farklı PK, farklı alanlar); komut kalıcılığı `komut_gecmisi(yuk_json)` (§3.3.4) ile `KATEGORI_DUZELTMESI` (§5.2.3) iki farklı tasarım; `gidenOlaylar` (Outbox) ve `UretilenRapor` tabloları hiçbir DDL'de yok.

- C4 ilişkileri: C2 Mermaid diyagramında rapor üretimi `kanal -.-> raporAd` üzerinden tetikleniyor; aynı bölümün `workspace.dsl` dosyasında ise `cekirdek -> raporAd "RaporYayinlayici portu uzerinden yayinlar"` — tek model iddiasının kendi içinde iki farklı okla ihlali.

- Teslim ağacındaki ADR dosya adları (C4 §5.5.1: `0003-kalicilik-repository-ve-specification.md`, `0005-ekstre-bicimleri-icin-adapter.md`) ile Bölüm 5 §5.3.2 ağacındaki ADR dosya adları (`0003-siniflandirici-portu-ve-dip.md`, `0004-ekstre-bicimleri-icin-adapter.md`) aynı numaralarda farklı dosyalar.



## ZORLAMAKALIPLAR

- Iterator (§3.12): kendi ifadesiyle "yeni sınıf üretmez", dilin hazır `Iterable`'ı kullanılıyor. Kalıp listesinde 12. sıraya koymak hocanın "olduğundan büyük gösterilen kalıp" uyarısına denk düşüyor. Öneri: kalıp tablosundan çıkar, `EkstreOkuyucu` portunun sözleşmesinde "tembel akış" olarak kalsın.

- Outbox deseni (§3.6.3): tek süreç, tek SQLite, tek kullanıcı. Outbox'ın çözdüğü problem dağıtık teslim garantisidir; burada rapor üretici aynı süreçte, aynı veritabanıyla çalışıyor — commit sonrası doğrudan çağrı yeterdi. §10'daki "Cargo Cult" öz-denetim maddesi bunu savunuyor ama gerekçe ("geri alınan transaction + gönderilmiş rapor") `UretilenRapor` UNIQUE kısıtıyla zaten çözülüyor. Öneri: ya çıkar, ya da "tek süreçte Outbox aşırıdır; yan etkileri transaction'ın DIŞINDA, commit'ten sonra çağırıyoruz" diye sadeleştir.

- Builder (§3.11): "Director yok", `KuralBuilder` ve `RaporBuilder` iki yerde. 8 alanlı rapor için savunulabilir ama `@dataclass(frozen=True)` + anahtar kelimeli argüman Python'da aynı işi yapıyor ve Bölüm 5 §5.3.1 bunu zaten "Builder'ın amacını dilin kendisi sağlar" diye yazıyor. İki bölüm birbiriyle çelişiyor; birini seç.

- Factory (§3.10): kendi metni "GoF'un Factory Method'u değil, kayıt defteri / basit fabrika" diyor. Dürüst ama kalıp sayısını 13'e çıkaran dolgu. Öneri: Adapter kalıp fişinin içinde "okuyucu seçimi" alt başlığı olarak kalsın, ayrı kalıp sayılmasın.

- Facade (§3.14, Bölüm 5 §5.2): "60 satırı geçmez, iş mantığı yok" kısıtıyla kabul edilmiş, ama hiçbir sıra diyagramında görünmüyor (akış olay kanalından yürüyor). Kullanılmayan bir kalıbı listede tutmak risk. Ya orkestratör olarak gerçekten kullan (bkz. hat ekseni çelişkisi) ya da listeden çıkar.

- Composite'in kategori ağacı kullanımı (§3.9): ağaç derinliği "iki seviyeyle sınırlandırılır" deniyor. İki seviyeli bir ağaç için Composite, `ust_kategori` alanı + tek `GROUP BY` ile aynı sonucu verir. Specification tarafındaki Ve/Veya/Değil bileşimi gerçek ve güçlü; kategori ağacı tarafı zayıf. Öneri: Composite'i yalnızca Specification bileşimi üzerinden savun.

- Reaktif programlama dili (§4.1): `dosyaOlayAkisi.filtrele().debounce(2000).gruplaAnahtara().abone()` sözde kodu. `watchdog` + 2 saniyelik sessizleşme döngüsü için "observable / operatör zinciri" anlatımı gerçek uygulamayla uyuşmayacak; §4.2'deki 5 katmanlı savunma zaten imperatif bir döngü. Öneri: reaktif metaforu bir cümleye indir, asıl mekanizma olarak sessizleşme kontrolünü anlat.

- "Event-Driven mimari" iddiası: kanal süreç içi, senkron ve tek dinleyici sırası belirsiz. §3.8 bunu dürüstçe sınırlıyor ("mesaj kuyruğu yazılımı kullanılmaz") ama §2.1'deki stil tablosu Event-Driven'ı üç ana stilden biri olarak sunuyor. Öneri: "İletişim: program içi Observer (olay kanalı); dağıtık olay güdümlü mimari değildir" diye tek cümlede netleştir.

- 13 kalıp iddiası: Gerçekten yük taşıyan 9 kalıp var (Repository, Specification, Command, Adapter, Strategy, Chain, Decorator, Observer, Composite) + State (şu an çelişkili). Hocanın "yanlış yerdeki kalıp bir anti-kalıptır" ölçütü karşısında 13 sayısı kendi aleyhine çalışır. Öneri: tabloyu "10 kullanılan kalıp + 3 kalıp olarak iddia edilmeyen uygulama tekniği (tembel akış, kayıt defteri, akıcı kurucu)" diye yeniden düzenle.

- C4 "container" teriminin tek süreçte 10 kutuya dağıtılması (§5.2.2): tasarım bunu dipnotla kabul ediyor, ama hoca C4'ün tanımına (bağımsız çalıştırılabilir/dağıtılabilir birim) bakarsa 10 "container" fazla gelir. Öneri: C2'de gerçekten dağıtılabilir birimleri göster (CLI süreci, SQLite dosyası, yapılandırma dosyaları, izlenen klasör, LLM API) ve adaptörleri C3 seviyesine indir.

- `MakroKomut` + `EkstreyiGeriAlKomutu` + `KuralEkleKomutu` (§3.3): Command kalıbını kanıtlamak için `KategoriDuzeltKomutu` + `MakroKomut` yeter. Diğer ikisi hem kapsamı büyütüyor hem (EkstreyiGeriAl) idempotentlikle çözülmemiş bir etkileşim yaratıyor.

- `LoglayanSiniflandirici` + `OlcumKaydedenSiniflandirici` + `YenidenDeneyenSiniflandirici` (Bölüm 5 §5.2 / §3.7): dört süsleyici, aynı kalıbın dört örneği. İkisi (maskeleme + ölçüm) kalıbı kanıtlamaya yeter; yeniden deneme zaten LLM istemcisinin işi olabilir. Öneri: süsleyici sayısını 2-3'e indir, gerekçesini "kalıp enflasyonundan kaçınma" olarak yaz — bu hocaya karşı artı puan.



## KAPSAMUYARISI

- 79 saatlik tahmin (yol haritası §5.5) gerçekçi değil. Sayıma girmeyen kalemler: 300 işlemin elle etiketlenmesi + etiketleme kılavuzunun yazılması + bir hafta sonra 60 işlemin körlemesine yeniden etiketlenmesi (§4.5.1); 11-16 ADR'nin tam metni; 8-13 kalıp fişi; arc42'nin 12 bölümü (teslim tablosuna göre ~45-60 sayfa); 5 script (`mermaid_dogrula.py`, `c4_kontrol.py`, `adr_kontrol.py`, `sozlukce_kontrol.py`, `paket_uret.sh`). Gerçekçi tahmin 130-160 saat. Öneri: A6'daki "asla kırpılmaz" kararını koru ama etiketleme için ayrı 8-10 saat bütçele ve altın kümeyi 150'ye indir (eşikleri ona göre yeniden ayarla).

- "Üç farklı bankadan, altı aylık gerçek ekstreler" varsayımı (§4.5.1) ile Adapter bölümünün kendi uyarısı ("elimizde olmayan banka için adaptör yazılamaz; kapsam test verisi bulunabilen 2-3 banka ile sınırlanır", §3.4 Sonuçlar) çelişiyor. Öğrencinin gerçekte kaç bankadan ekstresi olduğu belli değil. Öneri: 1 gerçek banka + 2 sentetik profil ile başla, altın kümeyi tek bankadan üret, "çoklu banka" iddiasını fixture dosyalarıyla sınırla.

- Dokümantasyon araç zinciri tek başına bir kurulum projesi: Structurizr CLI (Java 21), mermaid-cli (Node 20), markdown-link-check, Pandoc, 9 adımlı CI iş akışı, GitHub Release asset üretimi. Teslim tarihine yakın bu zincirin bir halkası kırılırsa diyagramlar üretilemez. Öneri: diyagramları doğrudan Markdown içine gömülü Mermaid olarak yaz (GitHub render eder), Structurizr'ı yalnızca C1/C2/C3 için kullan ve `generated/` çıktılarını depoya commit et; CI denetimlerini 9'dan 4'e indir (model doğrulama, Mermaid parse, bağımlılık yönü testi, ADR numara benzersizliği).

- ~170 test hedefi (§5.3.1) + 18 maddelik sözleşme testi × 5 gerçekleme + 10 maskeleme testi + 8 idempotentlik testi + 6 mimari test + 5 uçtan uca test. Bunların hepsi yazılırsa yol haritasındaki test yazma süresi en az iki katına çıkar. Öneri: sözleşme testi (İster 1), idempotentlik testleri (İster 3), maskeleme sızıntı testi (İster 4) ve bağımlılık yönü testi (İster 1) tam yazılsın — bunlar isterlerin kanıtı; geri kalan birim testleri kapsamı %60 hedefiyle sınırlansın.

- PDF ekstre ayrıştırma (A7) en kırılgan iş kalemi ve isterlerin hiçbiri "PDF" demiyor — ister 2 yalnızca "ekstre biçimleri (CSV, PDF, farklı bankalar) için Adapter" diyor; Adapter kalıbı iki farklı CSV profiliyle de kanıtlanır. Süre daralırsa ilk kırpılacak yer burası (tasarım da §5.5'te bunu söylüyor, ama A7'yi tek blok olarak planlamış). Öneri: A7'yi ikiye böl — A7a Command/undo (kırpılamaz, İster 2), A7b PDF + 2. banka (kırpılabilir).

- İşletim özellikleri yığını kapsamı şişiriyor: karantina klasörü + `*.hata.json` + 5 denemeli üstel geri çekilme + sarsıntı + kurtarma taraması + parçalı commit + Outbox + durum makinesi + korelasyon kimliği logları. Hiçbiri doğrudan bir istere bağlı değil (İster 3 yalnızca "adımlar ayrı + idempotent içe aktarma" istiyor). Öneri: idempotentlik (3 seviye) ve basit karantina kalsın; geri çekilme/sarsıntı/Outbox/checkpoint "gelecek iş" olarak arc42 Bölüm 11'e (riskler ve teknik borç) taşınsın — hoca bunu kapsam disiplini olarak olumlu okur.

- Hoca "en az 2 ister zorunlu" demiş, öğrenci 5'ini birden yapıyor. Beşini de yüzeysel yapmaktansa, İster 1 (tek port + iki uygulama + sözleşme testi) ve İster 4 (doğruluk + maskeleme) derinleştirilip İster 3'ün idempotentlik çekirdeği sağlam tutulursa not daha yüksek olur. Şu anki tasarım hacmi tek dönemde kodlanamaz; teslimde "belgede var, kodda yok" durumu en ağır eleştiriyi getirir (h1: Drift/Erosion).



## GUCLU

- İster 1'in kanıt tasarımı güçlü: tek port + soyut sözleşme testi tabanı + beş gerçeklemeye (kural, LLM, zincir, maskeleyen, varsayılan) aynı testin uygulanması, üstüne `test_bagimlilik_yonu.py` ve `test_usecase_teknoloji_tanimaz.py` ile mimari kuralın otomatik zorlanması. Hocanın "belgelenmemiş mimari sessizce erozyona uğrar" uyarısına mekanik cevap verilmiş.

- Sahte pozitif analizi (İşleme Hattı §3.5): "aynı gün iki kez 45 TL kahve" örneği ve çok kümeli fark çözümü, idempotentlik konusunda gerçekten düşünülmüş bir tasarım. "Mükerrer kayıt görünür ve düzeltilebilir, kayıp kayıt görünmez" cümlesi savunmada çok iyi durur. §3.5.3'teki 8 senaryoluk doğrulama tablosu bu tezin kanıtı.

- "İdempotentlik, dosya izleyicinin güvenilirlik gereksinimini 'tam olarak bir kez' seviyesinden 'en az bir kez' seviyesine düşürür" tezi (§3 ve §4.1): bir mimari kararın başka bir kararı ucuzlattığını gösteren somut bir örnek — hocanın h12'deki trade-off anlatımının en iyi karşılığı.

- Kullanılmayan kalıpların gerekçeli reddi (§3.13) ve "Ne zaman yeniden bakılır?" bölümleri: hocanın "uygun olmayan bir öneriyi savunulabilir biçimde reddetmeniz beklenir" ölçütünü doğrudan karşılıyor. Özellikle Singleton, Interpreter, Proxy ve Memento redleri sağlam.

- Reddedilen ADR'nin silinmeyip saklanması (ADR-0010) ve her ADR'de en az bir eksi madde zorunluluğu: h12'nin "bedel gizlenmiyor" ilkesinin birebir uygulanması.

- Decorator sarma sırasının bir gizlilik sınırı olarak ele alınması ve bunun bir testle (`test_maskeleme_sinirlari.py` — giden istek gövdesi + önbellek + ölçüm tablosu taranır) zorlanması: h10'un "sarma sırası sonucu etkiliyorsa hata yapmak kolaydır" uyarısına somut önlem. (Sıranın hangi sıra olduğu netleştirilirse en güçlü bölüm bu olur.)

- Bütçe tetiklemede kenar tetikleme + parti sonu değerlendirme (§5.2): "120 işlemlik ekstrede 74 rapor" problemini önce tespit edip sonra çözmesi, tasarımın gerçekten çalıştırılmış gibi düşünüldüğünü gösteriyor.

- Specification'ın `IslemSecici` (seçim) + `ButceKurali` (eşik/dönem) olarak ikiye bölünmesi (§3.2): klasik Specification'ın toplulaştırılmış kurallarda yetmediğini fark edip SRP ile çözmek, ders ödevi seviyesinin üstünde bir ayrım.

- Kalite senaryolarının üç parçalı şablonla yazılıp her birinin bir teste bağlanması (§4.1.3 + §4.5.6 "sözleşme testi ile doğruluk ölçümünün ayrımı" tablosu): "ölçemediğimiz şeyi test edemeyiz" ilkesinin karşılığı; §4.5.7'deki ayrım tablosu savunmada sorulması muhtemel bir soruya hazır cevap.

