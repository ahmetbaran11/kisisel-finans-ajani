## CELISKILER

- ADR NUMARALARI BES DOSYADA BES FARKLI SEMA: ADR-0005 = 'idempotent ice aktarma' (tasarim_katman 5.3.2 agac), 'Repository' (tasarim_kaliplar 3.0.1 tablosu), 'LLM maskeleme' (tasarim_kalite 4.3.1), 'Command' (tasarim_teknoloji A7). ADR-0008 = 'C4 code duzeyi' (katman), 'Adapter' (kaliplar), 'hat ekseni orkestratorle' (hat 8. bolum), 'dogruluk olcumu CI' (kalite), 'dil secimi Python' (teknoloji), 'notasyon karari' (dokuman 5.1.3). Teslim edilen docs/adr/ klasoru bu haliyle kendi icinde capraz atif veremez.

- KLASOR/PAKET YAPISI DORT FARKLI: tasarim_katman 5.3.2 = domain/uygulama/altyapi/arayuz + portlar 'uygulama/portlar'; tasarim_kaliplar 3.0.4 = domain/application/infrastructure + portlar 'domain/ports'; tasarim_teknoloji 5.1.4 = alan/uygulama/altyapi; tasarim_dokuman 5.3.6 = infrastructure.*/application.*. Portun hangi katmanda yasadigi (uygulama mi domain mi) savunmada ilk sorulacak sorudur ve iki dosya birbirine zit cevap veriyor.

- SINIFLANDIRICI PORT IMZASI UC FARKLI: katman 5.5.1 = siniflandir(SiniflandirmaIstegi) -> SiniflandirmaSonucu (kategori_sozlugu istegin icinde); kaliplar 3.5 = siniflandir(islem) -> KategoriTahmini + adi(); kalite ADR-0002 = siniflandir(MaskeliIslem) -> SiniflandirmaSonucu. Ayrica katman 5.6 'port tek metottur, bu yuzden ISP ihlali imkansiz' diyor, kaliplar ayni porta adi() metodunu ekliyor.

- MASKELEME SARMA SIRASI UC FARKLI VE BIRI DIGERINI ACIKCA YASAKLIYOR: kaliplar 3.7.1 'maskeleyici zincirin tamamini degil YALNIZCA LLM dalini sarar; aksi halde kural tabanlinin dogrulugunu kendi elimizle dusurur, olcum gecersiz olur' diyor. katman 5.2 konteyner.py ise MaskeleyenSiniflandirici(Loglayan(Onbellekli(zincir))) ile TUM zinciri (kural dahil) sariyor. teknoloji 5.1.3 ise GeriDusen(Maskeleyen(Onbellekli(Llm))) yaziyor - burada maskeleyici en dista DEGIL, ama ayni dosyadaki test_maskeleyici_en_distaki_susleyicidir testi bunu kirmiziya dusurur.

- ONBELLEK VAR MI YOK MU: tasarim_kalite ADR-0010 onbellegi acikca REDDEDIYOR ('v1 icin A: onbellek yok'). Buna ragmen katman 5.2 konteyner.py'de OnbellekliSiniflandirici kurulu, katman UC-4'te onbellek gecersizlestirme tartisiliyor, kaliplar 3.7 onbellegi dort susleyiciden biri sayiyor, teknoloji 5.4.2'de onbellek_gecerlilik_gun=30 ayari var, dokuman C3 bilesen listesinde onbellek kutusu ciziliyor. Reddedilen bir ADR dort dosyada uygulanmis durumda.

- STATE KALIBI: kaliplar 3.13 State'i gerekceli olarak REDDEDIYOR ('ekstre akisinda davranis duruma gore degismiyor', 'butce durumu davranis tasimaz'). hat 4.3.4 ekstre yasam dongusunu State ile, hat 5.2 butce durumunu State ile modelliyor; teknoloji 5.1.4'te alan/ekstre.py yaninda '(State)' notu var. Ayni iki yer icin bir dosya 'kullanmayin', iki dosya 'kullandik' diyor.

- IDEMPOTENTLIK ANAHTARI: hat 3.5.1 'ordinal'i dosya ici satir sirasina gore vermek YANLIS yaklasimdir, veritabanindaki mevcut sayiya gore verilir' diyor. kaliplar 3.4.2 ise dogalAnahtar'i 'sha256(... | gunIciSira)' olarak tanimliyor ve gunIciSira'yi 'adaptorun ayni ucluyu DOSYA ICINDE kacinci kez gordugu' diye aciklayarak tam da reddedilen yontemi secmis oluyor. teknoloji 5.2.3'teki imza formulunde ise ordinal/gunIciSira HIC YOK.

- ALTIN KUME BOYUTU VE ESIKLER: kalite 4.5.1 = 300 islem (100 gelistirme / 200 kapali), esikler kural >= 0.60, LLM >= 0.80, hibrit >= 0.85, maskeleme bedeli 2-4 puan. teknoloji 5.3.7 = 150 islem (50/100), esikler kural >= 0.70, LLM >= 0.85, maskeleme bedeli <= 0.05. Iki dosyadaki sayilar hem kume hem esik hem bedel icin uyusmuyor.

- LLM DOGRULUK OLCUMU CI'DA MI DEGIL MI: kalite ADR-0008 'LLM olcumu CI'da CALISMAZ, haftalik ayri komut' diyor; teknoloji 5.3.7 test_llm_dogruluk_esigin_uzerinde'yi (kayitli yanitla) pytest takiminin icine koyuyor ve 5.3.1 piramidinde sayiyor.

- YAPILANDIRMA FORMATI: teknoloji 5.1.2 tomllib/ayarlar.toml diyor; katman 5.3.2 kategori_kurallari.yaml / butce_limitleri.yaml / banka_kolon_eslemeleri.yaml diyor; dokuman C2 konteyner tablosunda 'Yapilandirma Dosyalari ... Teknoloji: YAML' yaziyor. Ayrica hat 3.4.1 gurultu desenlerini de yapilandirmaya koyuyor.

- DIYAGRAM VE BELGE ARACI: dokuman 5.1.3 'C4 tek kaynak Structurizr DSL -> Mermaid export; PlantUML reddedildi' diyor ve arc42'yi Markdown+Pandoc ile uretiyor. katman 5.4.4 CI adimi 'structurizr-cli export -f plantuml' ve 'asciidoctor-pdf docs/arc42/*.adoc' calistiriyor; teknoloji 5.1.2 de AsciiDoc+Asciidoctor ve PlantUML diyor; katman 5.3.2 agacinda docs/diagrams/*.puml var. Reddedilen arac iki dosyada CI adimi olarak duruyor.

- ISLEM DEGISMEZ MI, COMMAND GEREKLI MI: teknoloji 5.2.2 'Islem degismezdir; bu, Command kalibinin geriAl() metodunu onemsizlestirir - eski nesne zaten elimizdedir' diyor. kaliplar 3.3 ise geri alma icin UUID'li, kalici, cakisma kontrollu, MakroKomut telafili tam bir Command altyapisi kuruyor. Ayni mekanizma bir dosyada 'onemsiz', digerinde zorunlu ister.

- PORT BUYUKLUGU KURALI KENDI TASARIMINI KIRIYOR: teknoloji 5.3.5 test_portlar_kucuk_kalir 'hicbir port 4 metottan fazlasini tanimlamaz' diyor; kaliplar 3.1'deki IslemDeposu 5 metot (kaydet, topluKaydet, bul, kategoriGuncelle, dogalAnahtarVarMi) + hat 3.5.2 algoritmasinin ihtiyac duydugu say() ile 6 metot.

- BANKA DUZELTILMIS EKSTRE YAYINLARSA: kalite T-6 ve ADR-0004 'sistem onu zaten islendi sanir, --zorla bayragi gerekir' diyor. hat 3.2 ise hash'in dosya icerigi degisince degisecegini, dolayisiyla Seviye 1'in bu dosyayi hic engellemeyecegini soyluyor. Iki dosya ayni senaryo icin birbirinin tersini iddia ediyor (ve asil risk ikisinin de yazmadigi sey: cift kayit).

- ARAYUZ KATMANI ALTYAPIYI IMPORT EDEBILIR MI: katman 5.4.2 import-linter 'layers' sirasi (arayuz > altyapi > uygulama > domain) arayuz -> altyapi importunu SERBEST birakir; ayni bolumdeki 5.4.3 AST testinin IZINLI_BAGIMLILIKLAR sozlugu arayuz icin yalnizca {domain, uygulama} izni verir. Iki otomatik kapi ayni ihlal icin farkli karar uretir.



## EKSIKLER

### [kritik] Idempotentlik - veritabani semasi, savunulan algoritmanin tam tersini yapiyor

**Nerede:** tasarim_teknoloji.md 5.2.3 (islem tablosu, imza UNIQUE + INSERT ON CONFLICT(imza) DO NOTHING) ve 5.2.1 (IslemImzasi) <-> tasarim_hat.md 3.5 (grup ordinali / cok kumeli fark)

**Sorun:** hat dosyasi sayfalarca 'ayni gun ayni tutarda iki gercek kahve' sahte pozitifini cozuyor ve cozumu ordinal'e dayandiriyor. Ama teknoloji dosyasindaki IslemImzasi formulu 'tarih + tutar + normalize(aciklama) + hesap'; ordinal YOK. Somut karsi ornek: 14.03.2026 KAMPUS KAFE -45,00 satiri dosyada iki kez. Iki satir icin de ayni imza uretilir; UNIQUE(imza) + ON CONFLICT DO NOTHING ikinci satiri SESSIZCE dusurur. Kullanici 45 TL eksik harcama gorur, butce raporu yanlis cikar - yani dokumanin 'mukerrer kayittan daha tehlikeli' dedigi veri kaybi, kendi semasinda gerceklesiyor.

**Oneri:** imza = sha256(hesapId | tarih | tutar_kurus | normAciklama | ordinal | anahtar_surumu) olarak duzeltin; ordinal'i hat 3.5.2'deki gibi DB'deki mevcut grup sayisindan turetin. UNIQUE kisitini bu genisletilmis anahtar uzerine kurun ve ON CONFLICT DO NOTHING'i yalnizca yarislarda son savunma olarak birakin, birincil kontrol olarak degil.

### [kritik] Idempotentlik - iki anahtar uzayi arasinda gecis mukerrer kayit uretir

**Nerede:** tasarim_hat.md 3.3 (Seviye 2: banka referans no) ve 3.5.2 adim 5-6 (refliler/refsizler ayrimi)

**Sorun:** Algoritma satirlari 'ref'li' ve 'ref'siz' diye ikiye ayirip iki FARKLI anahtar uzayinda calistiriyor; ama Seviye 3'teki islemDeposu.say(grupAnahtari) sorgusu, ayni islemin daha once Seviye 2 anahtariyla yazilmis olabilecegini bilmiyor. Somut karsi ornek: kullanici Mart ekstresini once bankanin 'Fis No' sutunlu CSV'si olarak aliyor (kaliplar 3.4.1 Profil B) - tum satirlar KESIN anahtarla yaziliyor. Ay sonunda ayni donemi PDF olarak da indiriyor (Profil D, referans numarasi yok). PDF'teki her satir icin say(grupAnahtari) = 0 doner (cunku mevcut kayitlar ref anahtariyla yazildi) ve BUTUN AY ikinci kez eklenir. Butce tam iki katina cikar. Ayni hata ters yonde de (once ref'siz, sonra ref'li) olusur.

**Oneri:** Her islem kaydina HEM ref anahtarini HEM grup anahtarini ayri kolonlar olarak yazin (bank_ref_anahtari NULL olabilir, grup_anahtari her zaman dolu). say() daima grup_anahtari uzerinden calissin; ref anahtari yalnizca ek bir UNIQUE kisit olsun. Boylece iki seviye ayni uzayda bulusur.

### [kritik] Idempotentlik - normalizasyon kurali degisince tum gecmis anahtarlar gecersizlesir

**Nerede:** tasarim_hat.md 3.4.1 (gurultu kaliplari 'yapilandirma dosyasindan, koda gomulmez') + 3.5.2 adim 6 (anahtar = SHA256(grupAnahtari...))

**Sorun:** Dogal anahtar, calisma aninda okunan bir regex listesinin ciktisindan turetilip KALICI olarak saklaniyor; ama kayitta hangi normalizasyon surumuyle uretildigi yazmiyor. Somut karsi ornek: ogrenci dorduncu bankayi eklerken gurultu desenlerine 'ISL\s*NO' satirini ekliyor. Bu andan itibaren eski kayitlarin anahtarlari yeniden uretilemez; bir sonraki ortusen ekstrede say(grupAnahtari) = 0 doner ve gecmis aylarin TAMAMI yeniden eklenir. Hata, degisiklikten haftalar sonra butce raporunda ortaya cikar.

**Oneri:** islem tablosuna anahtar_surumu kolonu ekleyin; say() sorgusu yalnizca ayni surumun anahtarlariyla eslessin. Surum degisince kalkisi engelleyen bir migrasyon adimi yazin (tum satirlarin ham_satir/aciklama_ham alanindan anahtar yeniden hesaplanir). Bu bir ADR konusudur ('normalizasyon degisikligi kirilgan bir semadir').

### [kritik] Idempotentlik - duzeltilmis/yeniden yayinlanan ekstre cift sayim uretiyor

**Nerede:** tasarim_hat.md 3.5.3 senaryo tablosu (8 senaryonun hicbiri bu degil) ve 3.5.4 'bilincli sinirlar'

**Sorun:** Bilincli sinirlar yalnizca 'gelen < mevcut' (ayni grupta eksilme) durumunu ele aliyor. Oysa en sik gercek senaryo gruplar ARASI kaymadir. Somut karsi ornek: banka 14.03 tarihli 450,00 TL'lik POS islemini once 45,00 TL yaziyor, bir hafta sonra duzeltilmis ekstreyi yayinliyor. Dosya hash'i farkli (Seviye 1 gecer), tutar farkli oldugu icin yeni bir grup anahtari olusur, mevcutAdet=0 -> satir EKLENIR. Eski 45,00 TL'lik kayit silinmez. Artik ayni islem iki kez, iki farkli tutarla duruyor; hicbir uyari uretilmiyor cunku her iki grup da kendi icinde tutarli. Ayni sey aciklama duzeltmesi, valor tarihi duzeltmesi ve iptal edilen islem icin de gecerli.

**Oneri:** Dosya duzeyinde bir 'donem mutabakati' adimi ekleyin: ekstrenin kapsadigi tarih araligi icin DB toplami ile dosya toplami karsilastirilsin; fark varsa islem KARANTINA degil 'MUTABAKAT_GEREKLI' durumuna alinip kullaniciya satir bazli fark listesi gosterilsin. Otomatik silme yapmayin; ama sessiz cift sayima da izin vermeyin. Bunu KS-02'nin yanina ayri bir kalite senaryosu olarak yazin.

### [onemli] Idempotentlik - say-sonra-yaz yarisi gercek satir kaybettirir

**Nerede:** tasarim_hat.md 3.5.3 senaryo 8 ('UNIQUE ihlali -> ikinci transaction geri alinir, dogru mu? ✔')

**Sorun:** Senaryo 8 bu davranisi 'dogru' isaretliyor ama degil. Iki ekstre eszamanli islenirken ikisi de mevcutAdet'i 0 okur, ikisi de ordinal 1-2 uretir; UNIQUE catismasinda ikinci transaction TAMAMEN geri alinir - icindeki gercekten yeni (ortusmeyen) satirlar da gider. Yeniden deneme mekanizmasi tanimli degil, dolayisiyla o dosya 'islendi' sayilmadan kalirsa kurtarma taramasi 10 dakika sonra devreye girer; sayilmissa satirlar kalici olarak kaybolur.

**Oneri:** Ya tek bir ice aktarma kuyrugu (seri islem) kurun - tek kullanicili masaustu ajanda en ucuz ve en durust cozum, ADR'ye 'eszamanlilik kapsam disi' olarak yazin - ya da catisma halinde transaction'i geri alip BASTAN calistiran bir yeniden deneme dongusu ekleyin ve testini yazin.

### [onemli] Transaction sinirinin MUST kurali kendi optimizasyonuyla cakisiyor; kurtarma adimi eksik

**Nerede:** tasarim_hat.md 3.6.1 ('Kural MUST: hepsi ya hicbiri, ayni transaction') ve 3.6.2 (500'luk parcali commit) ve 4.3.3 (basarili dosya islendi/ klasorune tasinir)

**Sorun:** 3.6.1 tek transaction'i MUST olarak yaziyor, 3.6.2 onu 500'luk parcalara boluyor. Dahasi 3.6.2'deki kurtarma taramasi 'dosya <- bul(kayit.icerikOzeti)' diyor ama hash'ten dosya bulma diye bir mekanizma tanimli degil ve dosya basarili islemde islendi/<yil-ay>/ altina tasinmis olabilir. Yarim kalan ice aktarma pratikte kurtarilamaz, KARANTINA'ya duser.

**Oneri:** MUST ifadesini 'bir parca ve o parcanin kontrol noktasi ayni transaction'da yazilir' seklinde duzeltin (iddia ile tasarim ortusur). IslenenEkstre tablosuna mutlak dosya_yolu + tasinmis_yolu kolonlari ekleyin, kurtarma bu kolondan okusun.

### [onemli] hesapId tanimsiz kaldiginda idempotentlik tamamen cokuyor

**Nerede:** tasarim_hat.md 3.4 (bilesen tablosu: 'hesapId = IBAN'in ic kimlige eslenmis hali') <-> tasarim_kaliplar.md 3.4.1 (Profil B 'Karsi taraf yok', Profil C'de bakiye/hesap sutunu yok, Profil D'de baslikta)

**Sorun:** Dogal anahtarin birinci bileseni hesapId; ama ekstre bicim tablosuna gore bazi bicimlerde hesap numarasi dosyada hic yok ya da yalnizca onsoz satirlarinda/PDF basliginda var. hesapId cikarilamadiginda ne olacagi hicbir yerde yazmiyor. Iki olasi sonuc da kotu: sabit bir 'BILINMEYEN' degeri kullanilirsa iki farkli hesabin ayni gun ayni tutardaki islemleri tek gruba duser (sahte pozitif, veri kaybi); dosya adindan/ice aktarma id'sinden turetilirse her dosya ayri grup olur (mukerrer kayit).

**Oneri:** hesapId'yi dosyadan degil, CLI/ayar dosyasindaki 'hesap profili'nden alin (ice-aktar --hesap ev-vakifbank gibi); dosyadan cikarilabiliyorsa yalnizca dogrulama icin kullanin. Hesap belirtilmeden ice aktarmayi REDDEDIN - sessiz varsayim yapmayin. Bu karar ADR-0004'un 'Sonuclar' bolumune eksi madde olarak girer.

### [kritik] Maskeleme - karsi taraf (alici/gonderen adi) hic maskelenmiyor, dogrudan LLM'e gidiyor

**Nerede:** tasarim_katman.md 5.5.1 SiniflandirmaIstegi.karsi_taraf alani <-> tasarim_kalite.md 4.4.2 MaskelemePort imzasi (maskele(metin: str, oturum) -> str)

**Sorun:** Port, istegi dort ayri alanla tasiyor (aciklama, karsi_taraf, kanal, islem_id) ama MaskelemePort yalnizca TEK bir metin alip donduruyor. kaliplar 3.4.1'e gore Profil B'de 'Alici/Gonderen' AYRI BIR SUTUN ve karsi_taraf oradan dolduruluyor. Somut sizinti: 'AYSE YILMAZ' EFT alicisi aciklama alaninda degil karsi_taraf alaninda durdugu icin maskelenmeden LLM saglayicisina gider ve KS-03'un 'eslesme sayisi tam olarak 0' iddiasi kagit uzerinde kalir. Sizinti tarayici testi (M-04) istegin tam govdesini tarasa bile, maskeleyici o alana hic dokunmadigi icin test ya kirmizi olur ya da (daha olasi) testteki ornek yalnizca aciklama alanini doldurdugu icin yesil gorunur.

**Oneri:** MaskelemePort'u metin degil NESNE alacak sekilde tanimlayin: maskele(istek: SiniflandirmaIstegi) -> SiniflandirmaIstegi. Maskelenecek alanlarin listesi portun sozlesmesinde yazili olsun ve yeni bir alan eklendiginde testi kiran bir 'alan kapsamı' testi yazin (dataclasses.fields uzerinde donup her str alanin maskeleyiciden gectigini dogrulayan test).

### [kritik] Maskeleyicinin tum zinciri sarmasi, hem olcumu hem fail-closed'i imkansiz kiliyor

**Nerede:** tasarim_katman.md 5.2 (kurulum/konteyner.py ozeti) <-> tasarim_kaliplar.md 3.7.1 kural 1 <-> tasarim_kalite.md KS-04

**Sorun:** konteyner.py'de MaskeleyenSiniflandirici butun zinciri (KuralTabanli dahil) sariyor. Iki somut sonuc: (1) KuralTabanliSiniflandirici maskeli metin gorur; '<AD_1> HESABINA EFT' metninde anahtar kelime eslesmesi duser, yani Ister 4'teki 'iki siniflandiriciyi ayni veriyle karsilastir' olcumunun kural tarafi kendi elimizle sakatlanmis olur (kaliplar 3.7.1 tam bunu yasakliyor). (2) KS-04 'maskeleme hata verirse kural tabanliya dusulur' diyor; ama kural tabanli maskeleyicinin ICINDE oldugu icin maskeleme fail-closed olunca dusulecek bir yedek kalmaz.

**Oneri:** konteyner.py'yi kaliplar 3.7.1'e gore duzeltin: zincir = Zincir([KuralTabanli, Maskeleyen(Loglayan(YenidenDeneyen(Llm))), Varsayilan]). Maskeleyici YALNIZCA dis dunyaya cikan dali sarsin. 'Maskeleyici en dista' kuralini 'maskeleyici dis dunyaya cikan her dalin en disinda' diye yeniden yazin ve M-08 testini bu ifadeye gore kurun (zincirin kok tipini degil, LLM'e giden yolu dogrulayin).

### [kritik] Ham ve maskeli aciklamanin ayni tabloda yan yana saklanmasi, maskeleme modelini gecersiz kiliyor

**Nerede:** tasarim_teknoloji.md 5.2.3 islem tablosu (aciklama_ham + aciklama_maskeli kolonlari) <-> tasarim_kalite.md 4.4.2 ('geri esleme tablosu yalnizca bellekte, diske yazilmaz, veritabanina kaydedilmez')

**Sorun:** Sema, maskeli metni kalici olarak sakliyor; yani maskeleme ice aktarma aninda yapiliyor. Bu iki seyi birden bozuyor: (a) maskeleme artik bir siniflandirici susleyicisi degil, ice aktarma use-case'inin isi - ADR-0005'in 'Decorator ile cozduk' iddiasi kodla ortusmez; (b) ayni satirda <AD_1> ile AHMET BARAN UCAR yan yana durdugu icin token->ham eslemesi fiilen diske yazilmis olur, 'oturum kapaninca tablo silinir' guvencesi anlamsizlasir.

**Oneri:** aciklama_maskeli kolonunu kaldirin. Maskeleme calisma aninda, LLM dalinda, MaskelemeOturumu ile yapilsin; yalnizca 'bu islem icin LLM'e maskeli metin gonderildi' seklinde bir bayrak ve istem_surumu saklansin. Hata ayiklama icin maskeli metin gerekiyorsa ayri bir ucucu log seviyesinde tutun.

### [kritik] Sozlesme testi, LLM'in zor davranislarini sozlesme disina kacirmis

**Nerede:** tasarim_katman.md 5.5.4 (TestLlmSiniflandirici'nin 'yalnizca LLM gerceklemesine ozgu EK sozlesme maddeleri') ve 5.5.5 tablosu (LLM-E1..E4 satirlari 'ek test' olarak isaretli)

**Sorun:** Hocanin isteri 'AYNI sozlesme testini gecer'. Tasarimda ortak sinif S0-S8'i, LLM'e ozgu dort madde (servis kapali, zaman asimi, sozluk disi cevap, bozuk JSON) AYRI testleri olusturuyor. Yani iki gercekleme ayni cubuktan gecmiyor: LLM'in gercek dogasi (belirsizlik, ag hatasi, zaman asimi, halusinasyon) ortak cubugun disinda birakilmis. Ustelik LLM tarafi yalnizca SahteLlmIstemcisi/KayitliYanitIstemcisi ile sinaniyor; S6 'ayni istek ayni sonuc' maddesi gercek adaptor icin hic dogrulanmiyor.

**Oneri:** Sozlesmeyi DAVRANIS uzerinden yazin ve her iki gerceklemeye de ayni maddeleri uygulayin: (1) 'Girdi ne olursa olsun kapali sozluk disina cikmaz'; (2) 'Firlatilan her hata SiniflandirmaHatasi soyundandir' - kural tabanli icin de gecerlidir, cunku kural dosyasi bozuksa o da patlar; (3) 'Yapilandirilmis sure butcesini asmaz' (kural icin trivial, LLM icin anlamli - ikisi de ayni maddeden gecer); (4) 'Ayni istek N kez verildiginde kategori kararliligi >= k' - deterministik gerceklemede k=1, LLM icin k yapilandirilabilir ve olculur; (5) 'Alt bilesen hata/gecikme/bozuk cikti uretirse yine de gecerli bir sonuc doner'. Kritik ekleme: sahte istemci yaninda bir KAOTIK ISTEMCI (rastgele 429, zaman asimi, bozuk JSON, sozluk disi kategori, bos yanit) kurun ve LLM gerceklemesini sozlesme testinden BU istemciyle de gecirin. Kural tabanli icin ayni rolu 'bozuk kural dosyasi' fixture'i oynar.

### [onemli] Sozlesme testine dogruluk maddesi sizmis; bu, bazi gerceklemeleri matematiksel olarak basarisiz kiliyor

**Nerede:** tasarim_katman.md 5.5.3 test_cekirdek_ornekleri_dogru_siniflandirir (MIGROS->MARKET, ISTANBULKART->ULASIM) ve S6 test_ayni_istek_ayni_sonucu_verir <-> tasarim_kalite.md ADR-0002 ('sozlesme testi VarsayilanSiniflandirici'ye de uygulanir') ve 4.5.7 (sozlesme ile olcumun ayrimi)

**Sorun:** kalite 4.5.7'de ayrim dogru yapilmis ('sozlesme ikili gecer/kalir, dogruluk bir orandir'), ama katman'daki ortak sinifta S8 olarak dogruluk maddesi var. Sonuc: VarsayilanSiniflandirici (daima DIGER doner) ve ADR-0002'nin listesindeki MaskeleyenSiniflandirici bu testi kesin olarak KALIR. Yani teslimde ya o parametreler listeden sessizce cikarilacak (iddia zayiflar) ya da testler kirmizi kalacak.

**Oneri:** S8'i ortak sozlesmeden cikarip tests/dogruluk/ altina tasiyin. Ortak sozlesmede kalacak olan 'yetenek' maddesi su olmali: 'Gercekleme, kendi bildirdigi yetenek seviyesini (daima_karar_verir / bazen_devreder) dogru bildirir' - boylece Varsayilan da Kural da LLM de ayni cubuktan gecer.

### [onemli] Teslim edilecek C4 diyagramlarinda bagimlilik oklari DISA bakiyor - Ister 1'in gorsel kaniti kendi iddiasini curutuyor

**Nerede:** tasarim_dokuman.md 5.2.5 workspace.dsl: 'cekirdek -> sinifAd', 'cekirdek -> depo', 'cekirdek -> ekstreAd', 'pSinif -> sinifAd "gerceklenir"'

**Sorun:** Structurizr'da iliski oku = bagimlilik yonudur; 'gerceklenir' diye bir iliski turu yoktur. Uretilen C2 ve C3 diyagramlarinda cekirdekten adaptorlere giden duz oklar gorunecek - yani teslim edilen resmi diyagram 'cekirdek adaptorlere bagimli' der, oysa butun rapor bunun tersini iddia ediyor. dokuman 5.5.4 bu diyagrami Ister 1'in kaniti olarak gosterdigi icin hata tam da en kritik yerde.

**Oneri:** Iliskileri tersine cevirin: 'sinifAd -> cekirdek "SiniflandiriciPort'u gerceklestirir"', 'depo -> cekirdek "IslemDeposu portunu gerceklestirir"'. Cekirdekten disa cikan tek ok kalmasin. Lejanta (5.2.0) 'gerceklestirir' iliskisi icin ayri bir stil/etiket kurali ekleyin ve CI denetimlerine 'cekirdek konteynerinden cikan iliski sayisi = 0' kontrolunu koyun - bu, mimari iddiayi otomatik olarak koruyan en ucuz tek kontroldur.

### [kucuk] Mimari metin taramasi testi kirilgan ve yanlis pozitif uretecek

**Nerede:** tasarim_katman.md 5.4.3 test_usecase_teknoloji_tanimaz (dosyanin tum metnini lower() yapip 'csv', 'pdf', 'llm', 'select ' substring'i ariyor)

**Sorun:** Test kodu degil DOSYA METNINI tariyor; docstring ve yorumlar dahil. Ayni dokuman use-case'lerin basina 'bu use-case CSV/PDF bilmez' turu aciklayici yorumlar koymayi oneriyor (h4/h5 'aciklayici yorum' maddesi) - bu yorum testi kirmiziya dusurur ve gelistirici cozumu yorumu silmekte bulur, yani test yanlis davranisi odullendirir. Ayrica substring taramasi tur adlarini, degisken adlarini ve Turkce metinleri ayirt edemez.

**Oneri:** AST tabanli yazin: yalnizca ast.Import/ast.ImportFrom modul adlari ve ast.Name/ast.Attribute tanimlayicilari uzerinde kontrol yapin; string literal ve docstring'leri kapsam disi birakin. Yasakli listeyi 'kelime' degil 'modul yolu' olarak tanimlayin (finans_ajani.altyapi.*, sqlite3, httpx ...).

### [onemli] LLM performans hedefi ile port imzasi matematiksel olarak uyusmuyor

**Nerede:** tasarim_kalite.md KS-09 ('LLM etkinken 3.000 satir icin esik <= 180 saniye') + ADR-0002 gecikme tablosu (150-800 ms/istek) <-> tasarim_katman.md 5.5.1 (port tek islem alir) <-> tasarim_teknoloji.md 5.4.2 (llm_toplu_boyut = 20 islem/istek)

**Sorun:** Zincirin LLM'e dusurdugu oran %25-40 olarak veriliyor; 3.000 satirin %30'u = 900 cagri. 900 x 300 ms = 270 saniye, p95 ile 700 saniye. 180 saniyelik esik ancak toplu (batch) istekle tutar - ama port imzasi TEK islem aliyor, dolayisiyla toplu istek portla uyumsuz. llm_toplu_boyut ayari var ama hicbir yerde porta nasil baglandigi yazmiyor.

**Oneri:** Ya esigi duzeltin (gercekci sayiyi yazin ve ADR'ye bedel olarak koyun), ya porta ikinci bir metot ekleyin - ama o zaman ISP tartismasini yeniden yapin: siniflandir_hepsi(istekler) -> sonuclar tek metot olsun, tek islem onun ozel hali olsun. Ucuncu ve en basit secenek: LLM adaptoru icinde kuyruklama/gruplama yapsin, port tek islem gormeye devam etsin (adaptor ayrintisi); bunu ADR olarak yazin.

### [onemli] Kayitli yanitla (fixture) 'LLM dogrulugu' olcmek dongusel ve kirilgan

**Nerede:** tasarim_teknoloji.md 5.3.7 test_llm_dogruluk_esigin_uzerinde + 5.4.1 (fixture anahtari = sha256(model|istem_surumu|istem))

**Sorun:** Olculen sey modelin dogrulugu degil, bir kez kaydedilmis yanit dosyalarinin dogrulugudur; ve dokuman kayitlari ne zaman/hangi kume uzerinde aldigini soylemiyor. Ustelik fixture anahtari istem metnini iceriyor: istem dosyasinda tek kelime degisince 100 fixture'in tamami gecersiz olur, test KayitliYanitYok ile patlar ve gelistirici istem iyilestirmekten vazgecer. Bu, 'istem = program' iddiasinin tersi bir tesvik uretir.

**Oneri:** Kayitli-yanit testini 'dogruluk testi' degil 'regresyon/golden-output testi' diye adlandirin; gercek dogruluk sayisini yalnizca kalite ADR-0008'deki haftalik canli olcum uretsin (iki dosya arasindaki celiskiyi de bu yonde cozun). Fixture anahtarini istem metninin hash'i yerine (model, istem_surumu, islem_id) uclusu yapin ki istem degisince dosyalar yeniden adlandirilabilsin; eksik fixture'da testi atlayin (skip) ve CI'da 'eksik fixture sayisi' raporlansin.

### [kucuk] Altin kumenin kullanici duzeltmelerinden buyutulmesi secim yanliligi tasiyor

**Nerede:** tasarim_kalite.md 4.5.1 ('Kume zamanla buyur: KategoriDuzeltKomutu ile yapilan her duzeltme dogal bir etiket kaynagidir')

**Sorun:** Kullanici yalnizca GOZUNE CARPAN yanlislari duzeltir; dogru siniflandirilan islemleri hic etiketlemez. Bu ornekleri altin kumeye eklemek, kumeyi sistematik olarak 'siniflandiricinin yanildigi ornekler' yonunde kaydirir ve sonraki olcumlerde her iki siniflandiricinin da dogrulugunu yapay olarak DUSURUR; ayrica kural tabanli siniflandirici bu orneklere gore ayarlanirsa kapali degerlendirme kumesinin bagimsizligi bozulur.

**Oneri:** Duzeltmelerden gelen ornekleri ayri bir 'saha kumesi' olarak tutun ve raporda ayri satirda verin; kapali degerlendirme kumesine KARISTIRMAYIN. Rapora bir cumle ekleyin: 'saha kumesi yanlidir, mutlak dogruluk degil egilim gostergesidir'. Bu farkindalik tek basina savunmada deger kazandirir.

### [onemli] Fail-closed davranisinin sahibi tanimsiz; Decorator sozlesmesini ihlal etme riski var

**Nerede:** tasarim_kalite.md KS-04 ve ADR-0005 ('maskeleme basarisiz olursa istek gonderilmez, kural tabanliya dusulur')

**Sorun:** Hangi sinifin 'kural tabanliya dusme' kararini verdigi yazmiyor. MaskeleyenSiniflandirici bu kararı kendisi verirse, sardigi nesneden BASKA bir nesneye yonlenmis olur - bu artik Decorator degil gizli bir Chain'dir ve 'susleyici sardigiyla ayni sozlesmeyi uygular' iddiasi (ve M-09 testi) anlamsizlasir. Zincir verirse, zincirin maskeleme hatasini SiniflandiriciKullanilamazHatasi'na cevirmesi gerekir ama hata taksonomisinde (katman 5.5.1) maskeleme hatasi hic yok.

**Oneri:** MaskelemeBasarisizHatasi'ni SiniflandiriciKullanilamazHatasi'nin alt sinifi yapin. MaskeleyenSiniflandirici yalnizca bu hatayi firlatsin (yedege kendisi karar vermesin); devretme kararini ZincirSiniflandirici versin. Boylece fail-closed, zaten var olan zincir semantiginden bedelsiz gelir ve sozlesme testi bozulmaz.

### [kucuk] HesapNo'nun 'ham IBAN disariya hic verilmez' kapsullemesi Python'da gercek bir koruma degil

**Nerede:** tasarim_katman.md 5.2 (HesapNo.maskeli()) ve tasarim_teknoloji.md 5.2.1 (HesapNo: _ham private, __str__ maskeli doner)

**Sorun:** frozen dataclass'ta _ham alani repr'de, dataclasses.asdict() ciktisinda, pickle'da, traceback'teki locals dokumunde ve loglanan nesne temsillerinde gorunur. 'Yalnizca maskeli() acilir' iddiasi dilin sagladigi bir garanti degil, bir gelenek. Ayrica kaliplar 3.4.2 ham_satir alanini (orijinal CSV satirinin tamami) denetim icin saklamayi onerdiginden IBAN zaten baska bir kolonda duruyor; hat 3.4 ise 'ham IBAN saklanmaz' diyor.

**Oneri:** _ham alanini field(repr=False) yapin, __repr__'i acikca override edin ve bunu dogrulayan bir birim testi yazin (ayni sey MaskelemeOturumu icin de onerilmis - genelleyin). 'Ham IBAN saklanir mi' sorusuna TEK bir cevap verin ve uc dosyada ayni cevabi yazin; ham_satir saklanacaksa IBAN/kart desenleri oradan da temizlensin.

### [kucuk] UretilenRapor birincil anahtari ile Command/geri alma yarisiyor

**Nerede:** tasarim_hat.md 5.2 Mekanizma 3 (PRIMARY KEY (donem, kategori, esikTipi) + 'durum Normal'e donup tekrar Asildi olursa kayit silinip yeniden uretilir')

**Sorun:** Kayit silinince hem denetim izi (KN-8) kaybolur hem de ayni donem icin kac kez asim yasandigi bilgisi yok olur. Ayrica Outbox'in 'en az bir kez' teslimi ile silme-yeniden ekleme arasinda bir yarista ayni rapor iki kez uretilebilir.

**Oneri:** PK'yi (donem, kategori, esikTipi, tetikleyenOlayId) yapin ve idempotentligi olay kimligi uzerinden saglayin; silme yerine gecerlilik bayragi kullanin. Boyle bir degisiklik iki satirlik ama denetlenebilirlik iddiasini kurtarir.

### [kucuk] Tarih normalizasyonunda saatin atilmasi, valor/gece yarisi vakalarini mukerrer uretir

**Nerede:** tasarim_hat.md 3.4 bilesen tablosu ('tarih: saat bilgisi atilir') ve kanonik model (valorTarihi None birakilir)

**Sorun:** Bazi bicimlerde (kaliplar 3.4.1 Profil A) saat ayri sutunda; gece 23:58'de yapilan bir POS islemi bazen islem tarihi, bazen valor tarihiyle raporlanir. Yeniden indirilen ekstrede ayni islem bir gun kaymis olarak gelirse farkli grup anahtari olusur ve ikinci kez eklenir. Saatin atilmasi dogru karar ama tarih kaymasina karsi hicbir savunma yok.

**Oneri:** Mutabakat adimina (yukaridaki madde) +/- 1 gun toleransli bir 'yakin eslesme' kontrolu ekleyin: ayni hesap, ayni tutar, ayni normAciklama, tarih farki <= 1 gun ise otomatik eklemeyin, 'olasi mukerrer' olarak isaretleyip kullaniciya gosterin. Bu, otomatik karar vermeden veri bozulmasini engeller.



## ZORLAMAKALIPLAR

- Outbox deseni (tasarim_hat 3.6.3): tek surecli, tek kullanicili, senkron program ici olay kanali olan bir masaustu uygulamasinda Outbox'in cozdugu problem (farkli sistemler arasi atomiklik) YOK. Bedeli buyuk: ayri bir yayinci dongusu, 'en az bir kez' teslim ve bunun sonucu olarak BUTUN dinleyicilerin idempotent olma zorunlulugu + UretilenRapor tablosu. Dokumanin kendi Cargo Cult savunmasi ('ADR-0011'de somut problem yazili') ikna edici degil, cunku gosterilen problem (geri alinan transaction + gonderilmis rapor) commit sonrasi senkron yayinla da cozulur. KIRPIN: transaction commit'inden sonra senkron yayin + 'ice aktarma zaten idempotent, yeniden calisirsa rapor UNIQUE'i yakalar' notu.

- Builder (tasarim_kaliplar 3.11, tasarim_katman UC-6): gerekce 'teleskop kurucu' problemi - ama bu bir Java problemidir. Python'da frozen dataclass + anahtar kelimeli parametre + varsayilan deger ayni islevi SIFIR ek sinifla verir ve dokuman zaten dili Python sectigini biliyor (katman 5.3.1 'Builder'in amacini dilin kendisi saglar' diyor, sonra yine de Builder yaziyor). Director zaten atilmis; geriye yalnizca gereksiz bir sinif kaliyor. KIRPIN.

- Iterator (tasarim_kaliplar 3.12): dokumanin kendisi '0 yeni sinif uretir, dilin hazir mekanizmasini kullanir' diyor. Bu durumda kalip listesine yazilmasi kalip SAYISINI sisirmekten baska bir ise yaramiyor - hocanin 'olmayan kalibi iddia etmek' uyarisina girer. Kalip haritasindan cikarin, 'tembel okuma bir tasarim karari' diye tek cumlede gecin.

- Facade (tasarim_kaliplar 3.13, tasarim_katman 5.2 EkstreIslemeOnYuzu): CLI zaten bir giris adaptoru ve orkestratordur; araya 60 satirlik ikinci bir ince katman koymak 'gereksiz katmani fark edip kaldirmak, katman eklemekten daha degerlidir' ilkesine aykiri. Zaten kendi tablonuzda 'Sinirda' isaretlenmis. KIRPIN.

- KuralEkleKomutu (tasarim_kaliplar 3.3 tablosu): butce kurali ekleme/silme geri alinmasi gereken bir islem degil - kural dosyasi zaten YAML'da ve versiyon kontrolunde. Komut yapmak 'yalnizca geri alinabilir olmasi gereken islemler komut olur' seklindeki kendi sinirinizi ihlal ediyor. KIRPIN.

- MakroKomut'un telafi/atomiklik mekanizmasi (tasarim_kaliplar 3.3.3: 'bir alt komut reddedilirse o ana kadar geri alinanlar yeniden uygulanir'): tek kullanicili yerel bir SQLite uygulamasinda bu, elle yazilmis bir dagitik-islem telafisi demektir. Tek bir DB transaction'i ayni isi bedelsiz yapar. KIRPIN: MakroKomut.geriAl() tek transaction icinde calissin.

- Iki ayri geri dusme mekanizmasi: ZincirSiniflandirici (kaliplar 3.6, kalite ADR-0002) ile GeriDusenSiniflandirici (teknoloji 5.4.2) ayni problemi iki farkli kalipla cozuyor ve ikisi de 'DIP'i boylece korudum' diyor. Biri gereksiz. KIRPIN: yalnizca zincir kalsin, zincirin halka hatasinda devretme davranisi zaten geri dusmedir.

- Bes susleyici (Maskeleyen, Onbellekli, Loglayan/Olcum, YenidenDeneyen + bazi dosyalarda OlcumKaydeden): bunlardan Onbellekli ADR-0010 ile reddedilmis, YenidenDeneyen'in isini httpx'in retry/timeout ayari ve zincirin devretmesi zaten yapiyor. Gerekceli olarak kalmasi gereken TEK susleyici Maskeleyen'dir (Ister 4'un dogrudan karsiligi); olcum icin bir tane daha kabul edilebilir. KIRPIN: 5 -> 2.

- Specification'in 7 yaprak + 3 bilesik + YAML->secici cevirici seklinde kurulmasi (kaliplar 3.2): YAML semasindan nesne agaci kuran cevirici, dokumanin 3.13'te 'Interpreter kullanmadik cunku kullanici kendi kural dilini yazmiyor' diyerek reddettigi seyin yarisidir - ve en az onun kadar is yuku getirir. Isterin karsilanmasi icin 3-4 secici (Kategori, TutarEsigi, HaftaSonu, TarihAraligi) + Ve/Degil yeterlidir. KIRPIN: 10 sinif -> 6.

- KategoriAgaci Composite (kaliplar 3.9): gercek bir problemi cozuyor (ust kategori butcesi) ama iki seviye ile sinirli oldugu icin {alt_kategori -> ust_kategori} sozlugu + tek bir toplama fonksiyonu ayni isi yapar. Kalip olarak savunulabilir, ancak sure daralirsa ilk kirpilacaklardan biri olmali.



## KAPSAMUYARISI

- Yol haritasindaki 79 saat (tasarim_teknoloji 5.5) ciddi biçimde eksik tahmin. Bu tahmin su kalemleri HIC icermiyor: Outbox + giden olaylar tablosu, ekstre durum makinesi, bes katmanli yarim-dosya savunmasi (sessizlesme + kilit testi + on dogrulama), karantina klasor yapisi + hata JSON'u + kurtarma taramasi, ustel geri cekilme, cok kumeli fark algoritmasi ve ordinal, mutabakat/uyari akisi, KomutGecmisi'nin kaliciligi + redo + cakisma kontrolu, 12 bolumluk arc42, Structurizr kurulumu + CI export + '9 dokumantasyon denetimi', 4+1'in bes gorunumu, 10-11 ADR'nin tam metni. Gercekci buyukluk 180-250 saat bandinda; bir donemde haftada 10 saat x 14 hafta = ~140 saat. Yani plan, en iyi ihtimalle 1,5 kat tasiyor.

- Altin kumenin maliyeti kucumsenmis: 300 islem (kalite 4.5.1) elle etiketleme + etiketleme kilavuzu yazimi + bir hafta sonra 60 orneklik koru yeniden etiketleme + oz-tutarlilik hesabi tek basina 15-20 saattir ve tasarimda ayri bir kalem olarak gorunmuyor. 150'ye (teknoloji'deki sayi) indirin ve iki dosyadaki sayiyi esitleyin.

- Uc banka adaptoru + PDF (kaliplar 3.4.1'deki dort profil) gercek fixture gerektiriyor ve dokuman bunu kendisi kabul ediyor ('adaptor bir fixture olmadan yazilmaz'). Ogrencinin gercekte elinde muhtemelen 1-2 banka var. KIRPIN: 1 banka CSV + 1 genel CSV + 1 metin tabanli PDF. Adapter kalibinin kaniti icin ucuncu bir banka gerekli degil; 'yeni banka = 3 dosya' olcumu iki adaptorle de yapilabilir.

- KIRPMA LISTESI (onem sirasiyla, en ustteki once gitsin): (1) Outbox + giden olaylar tablosu; (2) State kalibi -> enum + tek if; (3) OnbellekliSiniflandirici (ADR zaten reddetti, koddan da cikarin); (4) YenidenDeneyenSiniflandirici + ustel geri cekilme -> tek bir timeout + zincir devretmesi; (5) Builder, Facade, Iterator kalip iddialari; (6) KuralEkleKomutu, EkstreyiGeriAlKomutu, redo yigini, komut gecmisinin kaliciligi -> bellek ici tek seviyeli undo yeterlidir; (7) karantina klasor hiyerarsisi + hata.json -> tek tablo + log satiri; (8) kilit testi ve PDF on dogrulama -> sessizlesme kontrolu tek basina yeterli; (9) arc42 12 bolum -> 1,2,4,5,8,9,10,11 (sekiz bolum); (10) Structurizr+PlantUML+AsciiDoc+Pandoc zinciri -> TEK arac (Mermaid elle veya yalnizca Structurizr->Mermaid); (11) '9 CI dokumantasyon denetimi' -> 2 (lint-imports, pytest).

- ASLA KIRPILMAMASI GEREKENLER (isterlerin kaniti bunlar): tek siniflandirici portu + ortak sozlesme testi; bagimlilik yonu testi (ilk gunden); iki seviyeli idempotentlik + ordinal + idempotentlik testleri; maskeleme susleyicisi + sizinti tarayici testi (M-04); etiketli veriyle karsilastirma raporu; Repository (SQLite + Bellek), Adapter (2 bicim), Specification (sade), Command (tek tip + undo); C1/C2/C3 + bes 4+1 gorunumu (her birinden BIR diyagram); 6 ADR tam metin.

- Teslim paketinde (tasarim_dokuman 5.5) 'ADR hedefi 10', 'kalite 11 ADR', 'kaliplar 14 numaraya kadar ADR' yaziyor; isterin tavani 'en az 4'. ADR sayisini artirmak puan getirmez, tutarsizlik riski getirir. 6 ADR'de sabitleyin: (1) mimari stil, (2) siniflandirici portu + zincir, (3) idempotentlik anahtar semasi, (4) maskeleme ve fail-closed, (5) adaptor + fabrika, (6) dokumantasyon/arac karari. Reddedilen ADR'yi (onbellek) yedinci olarak tutun - 'reddedilen karar da karardir' guzel bir savunma malzemesi.



## GUCLU

- Sahte pozitif probleminin tanimi ve cok kumeli (multiset) fark fikri (tasarim_hat 3.5): 'bu satir var mi?' yerine 'bu gruptan kac tane olmasi gerekiyor, kaci var?' sorusuna gecmek dogru ve olgun bir mimari icgoru. Ogrenci projelerinin %95'i burada naif dogal anahtar kullanip gercek islem kaybeder. Anahtar semasi duzeltilirse bu, raporun en guclu teknik bolumu olur.

- 'Idempotentlik, dosya izleyicinin guvenilirlik gereksinimini tam-bir-kez'den en-az-bir-kez'e dusurur' tezi (tasarim_hat 4.1): bir kalite niteligine yapilan yatirimin BASKA bir bilesenin tasarimini ucuzlattigini gostermek, tam olarak trade-off dusuncesinin kanitidir ve savunmada en cok is gorecek cumledir.

- Maskelemenin katmani tartismasinin uc secenekle (adaptorde / use-case'te / domain'de) yapilmasi ve C'nin 'sistem kendi kullanicisina korlesir' gerekcesiyle reddedilmesi (tasarim_kalite 4.4.3): hoca tam olarak bunu arar - karar degil, karsi argumanlarin yazili olmasi.

- Kullanilmayan 12 kalibin gerekceli reddi ve 'ne zaman yeniden bakilir' sutunu (tasarim_kaliplar 3.13): ozellikle Proxy-Decorator niyet ayrimi, Abstract Factory'nin 'urun ailesi yok' reddi ve Interpreter'in 'serbest kural dili verilirse o zaman dogru kaliptir' notu olgun.

- Sozlesme testi ile dogruluk olcumunun kavramsal ayrimi (tasarim_kalite 4.5.7 tablosu): 'sozlesme testi birbirinin yerine gecebilirligi kanitlar, dogruluk olcumu hangisinin daha iyi oldugunu soyler' cumlesi, Ister 1 ile Ister 4'un neden iki ayri sey oldugunu tek satirda aciklyor.

- Kapali kategori sozlugunun ISTEGIN ICINDE tasinmasi (tasarim_katman 5.5.1): LLM halusinasyonunu port sozlesmesi duzeyinde sinirlamak - yani 'modeli guvenilir yapmak' yerine 'arayuzu modelin guvenilmezligine dayanikli yapmak' - dogru muhendislik refleksi.

- Degerlendirme kumesinin kapali tutulmasi ve kural yazarken bakilmamasi (tasarim_kalite 4.5.1): 'kendi sinavini kendi sorularinla hazirlamak' benzetmesiyle birlikte, olcumun gecerliligini koruyan tek dogru yontem. Cogu ogrenci projesi bunu atlar.

- Kalite senaryolarinin uc parcali ve SAYILI yazilmasi (KS-01..KS-12) ve her senaryonun bir teste baglanmis olmasi: 'hizli olsun' yerine olculebilir esik yazma disiplini butun dokuman boyunca korunmus.

- Mimari erozyona karsi otomatik kapilarin ILK asamada kurulmasi karari (tasarim_teknoloji A1: 'bagimlilik testi sonradan eklenmiyor, ilk gun var'): dogru ve savunulabilir bir sira karari.

