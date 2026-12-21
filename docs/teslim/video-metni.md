# 15 dakikalık video — anlatım metni

Bu, [demo-plani.md](demo-plani.md) içindeki dokuz bölümün **söz** karşılığıdır.
`[EKRAN]` satırları o sırada ne gösterileceğini, `[SÖYLE]` blokları ne
söyleneceğini verir.

**Metin ezberlenmek için değil, konuşulmak için yazıldı.** Kendi
cümlelerinizle söyleyin; önemli olan sıra ve içindeki sayılardır. Her
sayı projede ölçülmüştür — uydurma yoktur, o yüzden hiçbirini
yuvarlamayın ya da büyütmeyin.

**Kayıt sırasında okumak için telemetin var.** Bu metni kâğıttan
okumak yerine `python araclar/telemetin.py` ile üretilen
`docs/teslim/telemetin.html` sayfasını açın: büyük punto, bölüm bölüm
sayaç, 15 dakikalık üst sınır çubuğu ve her bölümde ekranda ne olacağını
gösteren şerit. Boşluk tuşu başlatır/duraklatır. Sayfa bu dosyadan
üretiliyor; metni değiştirirseniz telemetni yeniden basın.

**Süre.** Söylenecek metin 1423 kelime (`>` ile başlayan satırlar).
Normal konuşma hızında — dakikada ~135 kelime — bu 10.5 dakikalık
**konuşma** demektir. Üstüne demonun kendi koşma süresi, ekran değiştirme
ve duraklamalar binince 12–13 dakikayı bulur. Üst sınır 15 dakika; payı
bilerek bıraktım. Bu sayı `tests/belgeler` tarafından denetleniyor:
metin uzarsa belgedeki süre iddiası da güncellenmek zorunda.

---

## 1 — Problem (0:00–1:30)

[EKRAN] `demo-sunumu.pdf` slayt 1, sonra slayt 2'nin üstündeki üç satırlık ekstre.

[SÖYLE]

> Merhaba, ben Ahmet Baran Uçar. Yazılım Tasarımı ve Mimarisi dersi için
> yaptığım projenin adı Kişisel Finans Otomasyon Ajanı.
>
> Problemi bir ekstre satırıyla anlatayım. Ekranda gördüğünüz satır şu:
> "EPOS ADDAX TEKSTIL KONFE 6819, eksi 849 lira 90 kuruş". Bu satır
> okunabilir ama anlaşılmaz. Burada yazan şey **ne harcandığı değil,
> nereye para gittiğidir**. Bunun giyim harcaması olduğunu anlamak için
> ya tek tek bakmanız ya da birinin sizin yerinize sınıflandırması
> gerekir.
>
> Projenin işi bu: banka ekstresini okumak, her satırı bir kategoriye
> koymak, bütçeye göre rapor çıkarmak.
>
> Ama projenin asıl sorusu bu değil. Asıl soru şu: **aynı işi kural mı
> daha iyi yapar, yapay zekâ mı?** Ben bu soruyu cevaplamadım — cevabı
> ölçülebilir hale getirdim. Mimarinin tamamı bu ölçümü mümkün kılmak
> için kuruldu. Birazdan hem mimariyi hem de ölçümün sonucunu
> göstereceğim.

---

## 2 — Mimari (1:30–3:30)

[EKRAN] `docs/gorunumler/gorseller/02-gelistirme.svg`, sonra `c2-konteyner.svg`.
(İkisi de `diyagramlar.pdf` içinde var; oradan da gösterebilirsiniz.)

[SÖYLE]

> Mimari Clean Architecture. Dört katman var.
>
> En içte **alan** katmanı: işlemler, kategoriler, bütçe kuralları. Bu
> katman hiçbir şeye bağlı değil — veritabanını da bilmez, yapay zekâyı
> da.
>
> Burada bir şeyin altını çizmek istiyorum. Katmanlı mimari anlatan her
> projede bu ok şeması vardır. Soru şu: **oklar gerçekten o yöne mi
> bakıyor, yoksa yalnızca diyagramda mı?** Bende bunun bir cevabı var:
> bağımlılık yönü bir testle zorlanıyor. Arayüz katmanının altyapıyı
> import etmesi yasak; yalnızca bileşim kökü her şeyi görebiliyor. Bu
> kural her koşuda denetleniyor. Yani mimari bir belge değil, **kırılabilen
> bir kural**.
>
> Onun dışında **uygulama** katmanı: kullanım durumları ve **portlar**.
> Port, "bu işi birisi yapacak ama kimin yapacağı beni ilgilendirmiyor"
> demenin yoludur.
>
> Üçüncüsü **altyapı**: SQLite, CSV ve PDF okuyucuları, Ollama istemcisi.
> Yani dış dünya burada.
>
> Dördüncüsü **arayüz**: komut satırı ve klasör izleyici.
>
> Kritik kural şu: **oklar yalnızca içeri bakar.** Dıştaki katman içtekini
> çağırabilir, içteki dıştakini çağıramaz. Bu bir temenni değil, denetlenen
> bir kuraldır: `tests/mimari/test_bagimlilik_yonu.py` dosyası her modülün
> `import` satırlarını okur ve yanlış yöne giden bir bağımlılık bulursa
> süiti kırar.
>
> Bir tanesini özellikle söyleyeyim: **arayüz katmanının altyapıya
> bakması yasak.** Komut satırı kodu doğrudan SQLite'a dokunamaz. Buna
> ihtiyaç duyarsanız bir port açmanız gerekir. Bu kural yazılı değil,
> test edilmiş bir kuraldır — unutulduğunda kimse hatırlatmaz, test
> kırılır.

---

## 3 — Mimari tez (3:30–5:00)

[EKRAN] `src/finans_ajani/uygulama/portlar/siniflandirici.py`, sonra
`tests/sozlesme/sozlesme_temeli.py` içindeki S1–S10 listesi.

[SÖYLE]

> Şimdi projenin tezine geliyorum. Hocanın birinci isteri şuydu:
> kullanım durumu tek bir sınıflandırıcı portuna bağlı olsun, kural
> tabanlı ve yapay zekâ tabanlı sınıflandırıcı **aynı sözleşme testini**
> geçsin.
>
> Ekranda gördüğünüz port bir `Protocol`. Tek bir metodu var:
> `siniflandir`. Bir işlem alır, bir sonuç döndürür.
>
> Soyut taban sınıf yerine `Protocol` seçtim, çünkü gerçeklemelerin
> porttan **miras almasını istemedim**. Miras alsalardı, sınıflandırıcıyı
> yazan kod portun varlığını bilmek zorunda kalırdı; ok yine içeriye
> bakardı. Bedeli de var: `Protocol` ile uyumsuzluk çalışma zamanında
> değil, tip denetiminde ya da testte görünür. Benim karşılığım o yüzden
> sözleşme testi.
>
> Sözleşme testi on maddeden oluşuyor; S1'den S10'a. Örnekleri: dönen
> kategori **kapalı bir sözlükten** gelmeli, güven değeri sıfır ile bir
> arasında olmalı, sonuç hangi kaynaktan geldiğini damgalamalı, aynı
> girdiye aynı cevabı vermeli, karar veremiyorsa bunu açıkça söylemeli.
>
> Bu testi **beş gerçekleme** geçiyor: kural tabanlı, yapay zekâ tabanlı,
> zincir, maskeleyen sarmalayıcı ve varsayılan. Beşi de aynı testten
> geçiyor, çünkü beşi de aynı sözleşmeyi imzalıyor.
>
> Sonucu şudur: kullanım durumu kodunda "hangisi takılı?" diye soran tek
> bir satır yoktur. Hangi sınıflandırıcının çalışacağı komut satırından
> seçilir, bileşim kökünde kurulur. Bağımlılığı Tersine Çevirme ilkesi
> teorik bir laf değil; burada **değiştirilebilirlik** olarak karşılığı
> var.

---

## 4 — Canlı demo (5:00–7:30)

[EKRAN] Terminal. `python araclar/demo.py` — dokuz adım.

[SÖYLE] (Akış hızlı; her adımda tek cümle yeter.)

> Şimdi çalışır halde göstereyim. Tek komut: `python araclar/demo.py`.
>
> Birinci adım: sentetik ekstre üretiliyor. **Gerçek banka dekontu
> kullanmıyorum** — veri üretiliyor, kişisel veri yok.
>
> İkinci adım: içe aktarma. 47 satır okundu, 47'si eklendi.
>
> Üçüncü adım — buraya dikkat: **aynı dosyayı ikinci kez yüklüyorum.**
> Eklenen sıfır. Aynı ekstreyi iki kez saymıyor.
>
> Dördüncü adım: sınıflandırma. 47 aday vardı, 45'ine karar verdi,
> 2'sinde "bilmiyorum" dedi. **Tahmin etmiyor** — bilmediğinde
> bilmediğini söylüyor, ortalama güven 0,91.
>
> Beşinci adım: aynı port, iki gerçekleme. Çağıran kod değişmedi,
> yalnızca takılan sınıflandırıcı değişti.
>
> Altıncı adım: maskeleme. IBAN ve TC kimlik numarası modele gitmeden
> siliniyor.
>
> Yedinci adım: dönem raporu — kategori dağılımı ve aşılan bütçeler.
>
> Sekizinci adım: bir kategoriyi elle düzeltiyorum, sonra geri alıyorum.
> Command kalıbı.
>
> Dokuzuncu adım: rapor PDF olarak da yazılıyor; `ciktilar/` klasöründe
> kalıyor.

---

## 5 — İdempotentlik (7:30–9:00)

[EKRAN] `docs/gorunumler/gorseller/07-akis-1.svg` — içe aktarma akış diyagramı.

[SÖYLE]

> Demoda "aynı dosyayı ikinci kez yükledim, hiçbir şey eklenmedi" dedim.
> Nasıl olduğunu göstereyim; çünkü hocanın üçüncü isteri içe aktarmanın
> **idempotent** olmasıydı.
>
> Ekrandaki akış diyagramındaki her elmas, koddaki gerçek bir `if`e
> karşılık geliyor. Üç tane savunma var.
>
> **Birinci seviye: dosyanın kendisi.** Dosyanın SHA-256 özeti alınıyor.
> Aynı özet daha önce girdiyse dosya hiç açılmıyor bile.
>
> **İkinci seviye: banka referans numarası.** Dosya farklı olabilir ama
> içindeki işlem aynı olabilir — tarih aralığı değişince ekstre yeniden
> indirilir mesela. Banka bir referans numarası veriyorsa o anahtar
> kullanılıyor.
>
> **Üçüncü seviye: doğal anahtar.** Referans numarası yoksa tarih, tutar
> ve açıklama birleştiriliyor. Ama aynı gün aynı yerde aynı tutarda iki
> kez harcama yapmış olabilirsiniz — bu gerçek bir durumdur. O yüzden bir
> de sıra numarası tutuluyor: ikinci kahve kaybolmuyor.
>
> Üç seviye de ayrı ayrı test ediliyor: `tests/idempotentlik/` klasörü.

---

## 6 — Gizlilik (9:00–10:30)

[EKRAN] `07-akis-3.svg`, sonra `tests/gizlilik/test_maskeleme.py` içinde
`TestFailClosed` sınıfı.

[SÖYLE]

> Dördüncü isterin ikinci yarısı: yapay zekâya giden veride kişisel bilgi
> maskelenmeli.
>
> Maskeleme bir Decorator olarak yazıldı. Yani yapay zekâ sınıflandırıcısı
> maskelemeyi bilmiyor; dışına sarılmış bir katman metni temizleyip
> veriyor. IBAN, TC kimlik numarası, kart numarası ve telefon siliniyor.
>
> Ama asıl söylemek istediğim şey tasarımın şu ayrıntısı: **maskeleme bir
> kapıdır.** Eğer maskeleme bir nedenle patlarsa — diyelim bir desen
> çöktü — sistem "maskeleyemedim, maskesiz göndereyim" demiyor.
> `MaskelemeHatasi` fırlatılıyor ve içteki sınıflandırıcıyı çağıran satıra
> **hiç gelinmiyor.** Zincir bir sonraki halkaya geçiyor.
>
> Buna "fail-closed" deniyor: hata durumunda kapalı kal. Tersi
> "fail-open" olurdu ve maskesiz veri modele giderdi.
>
> Bunun testi `TestFailClosed` sınıfında. Orada maskeleyiciyi bilerek
> patlatıyorum ve modelin **hiç çağrılmadığını** doğruluyorum. Yani
> "maskeleniyor" demiyorum, "maskelenmezse gönderilmiyor" diyorum —
> ölçtüğüm şey bu.
>
> Bir de sınırını söyleyeyim: model yerelde, kendi bilgisayarımda
> çalışıyor. Maskeleme yine de uygulanıyor. Çünkü bu bir ağ sınırı değil,
> **port sınırı**.

---

## 7 — Ölçüm (10:30–12:00)

[EKRAN] `araclar/dogruluk_olc.py` çıktısı; TESLIM.md'nin 4a ve tuzak bandı bölümü.

[SÖYLE]

> Şimdi başta sorduğum soruya dönüyorum: kural mı, yapay zekâ mı?
>
> 66 işlemi elle etiketledim, beş zorluk bandına ayırdım, geliştirme ve
> değerlendirme bölümlerini ayrı tuttum. Değerlendirme bölümü 43 işlem,
> gerçek model `qwen2.5:7b`.
>
> Sonuç şu: yalnız kural %60 kapsam, %72 doğruluk. Yalnız yapay zekâ %100
> kapsam, %65 doğruluk. Hibrit %100 kapsam, %79 doğruluk.
>
> Ama asıl ilginç olan tuzak bandı. Orada **kural %100 isabetli
> görünüyor**, hibrit %40. Yapay zekâ eklemek zarar vermiş gibi duruyor.
>
> Gerçek şu: tuzak bandının doğru cevabı `DIGER`. Boş açıklama,
> `XXXXXXXX`, bir de "market alışverişi **iade**" — iade harcama değil.
> Kural bunların hepsinde **karar veremiyor**, devrediyor, varsayılan
> halka `DIGER` diyor ve **tesadüfen tutturuyor.**
>
> Bunu ancak dört ölçüyü birlikte raporladığım için görebildim. Tabloda
> bir "tesadüfi isabet" sütunu var: kuralın beş tesadüfi isabeti var,
> hibritin sıfır.
>
> Yani kuralın o "%100"ü **şanstır**. Tek bir doğruluk sayısına
> bakılsaydı bu görünmezdi. Dört ölçüyü birlikte raporlama kararı
> ADR-0012'de; somut kazancı bu.
>
> Son olarak dürüst bir uyarı: 43 işlemde 7 puanlık fark üç işlem
> demektir. Üç işlem gürültüdür. Bu veriden **doğruluk sıralaması iddia
> etmiyorum.** Güvenilir olan kapsam farkı: %60'tan %100'e, yani 17
> işlem. Kapsam sayma işidir, tahmin değil.

---

## 8 — Kararlar (12:00–13:30)

[EKRAN] `docs/adr/` klasörü; ADR-0010 ve ADR-0015.

[SÖYLE]

> 19 mimari karar kaydı var; hocanın alt sınırı dörttü. Ama sayı önemli
> değil — içinde ne yazdığı önemli. İkisini açayım.
>
> **ADR-0006: kalıcılık için Repository, ORM yok.** Bunu seçtim çünkü
> alan modelinin veritabanını bilmesini istemedim. Ama asıl söylemek
> istediğim kararın kendisi değil, **bedelinin yazılı olması**:
> eşleyiciyi elle yazıyorum, şema değişirse eşleyiciyi de elle
> güncellemem gerekiyor. Bu takas tabloda T-4 numarasıyla duruyor.
> Her kararın yanında böyle bir bedel satırı var — bedeli olmayan karar,
> yeterince düşünülmemiş karar demektir.
>
> **ADR-0015: diyagramları hangi araçla çizeceğim.** Bu kaydın altında
> bir **düzeltme notu** var. Başta "diyagramları görsel olarak basmaya
> gerek yok, Java ve Graphviz kurulumu gerektiriyor" demiştim. Sonradan
> gördüm ki bu gerekçe Mermaid için geçerli değil — tarayıcıyla
> basılabiliyordu. Kararı değiştirdim ve 14 diyagramı SVG olarak bastım.
>
> Bu düzeltmeyi **silmedim, üstüne yazdım.** Çünkü bir ADR'nin değeri
> doğru çıkmasında değil, neyin neden seçildiğini ve sonradan ne
> öğrenildiğini göstermesinde.
>
> Aynı dürüstlük iki red kaydında da var: ADR-0013 ve ADR-0014 "bunu
> yapmayacağım" diyen kararlar. Yapılmayan şeyin de kaydı tutulur.

---

## 9 — Kapanış (13:30–15:00)

[EKRAN] `demo-sunumu.pdf` slayt 3; sonra TESLIM.md'nin "neler yapılmadı" bölümü.

[SÖYLE]

> Toparlayayım. Sayılar: 2316 test geçiyor, satır kapsamı %89, 12 tasarım
> kalıbı, 19 mimari karar kaydı, 14 diyagram. **Harici çalışma-zamanı
> bağımlılığı yok** — yalnızca Python standart kütüphanesi.
>
> Şimdi yapılmayanları söyleyeyim, çünkü bence bir teslimin en değerli
> kısmı burasıdır.
>
> **Bir:** model bazı kolay işyerlerini tanımıyor. `MIGROS` için `GIYIM`
> diyebiliyor. Bunu düzeltmedim; süitte `xfail` olarak **duruyor**.
> Silseydim bilgi kaybolurdu. Model değişip doğru cevap verirse test
> `xpass` ile haber verecek.
>
> **İki:** ölçüm aracı bir süre sessizce yanlış ölçtü. Varsayılan model
> adı araca sabitlenmişti; bileşim kökü başka bir modele geçince araç
> inmemiş bir modeli istemeye devam etti ve tabloyu %0 kapsamla gösterdi.
> Yani "ölçemedim" demedi, **yanlış ölçtü**. Sabit artık bileşim kökünden
> okunuyor.
>
> **Üç:** doğruluk sonuçları gerçek banka verisine genellenemez. Veri
> sentetik ve kendi ürettiğim biçimi okuyor. Ölçümün amacı mutlak doğruluk
> ilan etmek değil, iki yaklaşımı **aynı koşulda** karşılaştırmaktı.
>
> Projenin tezi şuydu: aynı işi iki farklı yöntemle yaptırabilmek bir
> mimari tercihtir, ve o tercih ölçümü mümkün kılar. Kural mı iyi, yapay
> zekâ mı — bu projede cevap "duruma göre" çıktı. Mimari o "duruma göre"yi
> ölçebilmek için kuruldu.
>
> Teşekkür ederim.

---

## Kayıttan önce son kontrol

| Kontrol | Nasıl |
|---|---|
| Ollama açık mı | `ollama list` — `qwen2.5:7b` görünmeli |
| Demo temiz koşuyor mu | `python araclar/demo.py` — çıkış kodu 0 |
| `ciktilar/` boş mu | Kayıt sırasında PDF'in **o an** oluştuğu görünsün |
| Terminal yazısı büyük mü | En az 16 punto; ekran kaydında küçük yazı okunmaz |
| Diyagramlar açık mı | `docs/teslim/diyagramlar.pdf` ayrı pencerede hazır |
| Süre | Prova edin; 15 dakika **üst sınır**, 14'te bitirmeyi hedefleyin |

### Videoda mutlaka geçmesi gereken üç cümle

1. "Gerçek banka verisi kullanmıyorum; veri sentetik."
2. "Maskeleme patlarsa model çağrılmıyor — fail-closed."
3. "Kuralın tuzak bandındaki %100'ü şanstı; tesadüfi isabet sütunu bunu gösteriyor."
