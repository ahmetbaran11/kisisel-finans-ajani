# Gerçek dekontlardan çıkan dört bulgu

**Kaynak.** 10 gerçek dekont (4 Yapı Kredi, 6 Garanti BBVA), 2026-12-16'da
`dekont_ornekleri/` klasörüne konuldu. Dosyalar KİŞİSEL VERİ içerir (TCKN,
IBAN, ad, adres) ve `.gitignore` ile sürüm kontrolünün dışında tutulmuştur.
Çıkarılan metinler geçici klasörde tutuldu, projeye kopyalanmadı. Aşağıdaki
bulgulara yalnızca BİÇİM bilgisi girmiştir; kişi adları alınmamıştır.

ADR-0013 (yazılacak) bu notu kaynak gösterir.

## 1. "Ödeme türü" alanı varsayılan yanlılığı taşır

10 dekontun 2'sinde `ÖDEME TÜRÜ` alanı var ve ikisinde de değer aynı:
**"Bireysel Ödeme"**. Sebep teknik değil, insani: banka uygulaması bu
seçeneği varsayılan işaretli getiriyor, kullanıcı değiştirmekle uğraşmıyor.

Alan dolu görünür, otoriter görünür, **bilgi taşımaz**. Çeşitliliği sıfır
olan bir alan sınıflandırmaya katkı veremez.

Bu, projede ikinci kez karşılaşılan aynı hata. Kural dosyası sürüm 1'de
`kanal = EFT` tek başına TRANSFER sayılıyordu ve öncelik 80 ile bütün
kategori kurallarını eziyordu (`IGDAS DOGALGAZ ODEME` → TRANSFER). Aynı
tuzak, farklı alan.

**Karar.** Ödeme yolunu bildiren alanlar (kanal, ödeme türü, EPOS/QR/FAST
önekleri) TEK BAŞINA kategori sinyali değildir; açıklamadan gelen bir
kanıtla birlikte kullanılır. İlke yoruma değil teste bağlandı:
`TestVarsayilanYanliligi::test_kanal_yaprigi_tek_basina_kural_kurmaz`
kural dosyasının ağacını gezip her kanal yaprağının yanında bir açıklama
yaprağı arıyor. Yeni kural eklenirken unutulamaz.

## 2. Açıklama alanı 36 karaktere kırpılıyor

İki kart harcamasında açıklama tam 36 karakterdi ve işyeri adı sözcüğün
ortasından kesilmişti:

```
"EPOS ADDAX TEKSTIL KONFE 6819 1112 /"   <- KONFEKSIYON kesilmiş
"QR  TAM BIRLIK GIDA PAZA 6819 1412 /"   <- PAZARI kesilmiş
```

`AciklamaIcerir("konfeksiyon")` bu satırları kaçırır. Kuralı kısa köke göre
yazmak da çözüm değil: "kon" gibi kısa kök alakasız sözcüklere yapışır.

**Karar.** Yeni Belirtim yaprağı `AciklamaKesikIcerir`: terimin bir ÖNEKİ
metinde geçiyorsa VE o önek metinde sözcük sınırında bitiyorsa eşleşir.
"konfe" yakalanır; "market" terimi "MARKA DEGISIKLIGI" metnine yapışmaz,
çünkü "mark" öneki metinde harfle devam eder. Specification kalıbının
Composite yapısı sayesinde bu, mevcut kuralların hiçbirini değiştirmeden
eklenen bir yaprak oldu — kalıbın bedelini burada geri ödedi.

## 3. Yön, işaretli tutarda değil başlık satırında

Garanti dekontlarında işlem yönü gövdenin ilk satırında yazıyor:
`HESAPTAN FAST` (giden, 4 adet) / `GELEN FAST` (gelen, 2 adet). Yapı
Kredi'de `DEKONT TİPİ` ve `FAST GELEN MESAJLARI` başlığı taşıyor.

Dekont adaptörü yazılırsa yönü buradan okumalı. Mevcut CSV adaptörleri
(Profil A işaretli tutar, Profil B ayrı Borç/Alacak sütunu) üçüncü bir
biçimle karşılaşacak demektir — Adapter kalıbının karşılığı.

## 4. Kendi hesabına transfer gerçek ve sık

4 giden Garanti dekontunun **2'sinde** `ALACAKLI` ile hesap sahibi aynı
kişi. Yani para kullanıcının kendi diğer hesabına gidiyor.

Bu bir HARCAMA DEĞİLDİR. Gider sayılırsa bütçe raporu şişer ve "bu ay ne
kadar harcadım" sorusunun cevabı yanlış çıkar. Dekont örneğindeki tutar
1.992 TL; tek bir satır bile aylık toplamı gözle görülür biçimde bozar.

**Henüz yapılmadı.** Gün 4'teki bütçe/rapor adımına bağlı, çünkü asıl
etkisi orada. Çözüm taslağı: `veri/profil.json` (gitignore'lu, kişisel)
içinde hesap sahibinin kendi IBAN'ları; bileşim kökünde kurulan bir
Belirtim bunları TRANSFER olarak işaretler ve rapor giderden düşer.
Kullanıcının kendi IBAN bilgisini vermesi gerektiği için sorulmadan
yapılmadı.

## Ölçüme etkisi

Altın kümeye 6 satırlık yeni bir bant eklendi: **kesik** (gerçek dekont
biçimi, kişi adı içermez). Küme 60 → 66, katmanlı ayrım 23/43.

Değerlendirme bölümü (n=43), kurallar sürüm 3:

| dizilim | kapsam | isabet | doğruluk | kesik bandı |
|---|---|---|---|---|
| yalnız kural | 60% | 100% | 72% | 4/4 |
| yalnız llm (sahte) | 51% | 91% | 56% | 1/4 |
| hibrit | 65% | 93% | 70% | 4/4 |

## Ölçüm hijyeni üzerine bir not

Kural dosyasına önce "bakkal", "manav", "pastane", "lokantasi" terimleri
de eklenmişti. Bunlar dekontlardan GELMİYORDU, genel bilgiden eklenmişti
ve doğrudan DEĞERLENDİRME bölümündeki satırlara denk geliyorlardı
("OZCAN MANAV SEBZE", "PASTANE BEYAZ FIRIN"). Değerlendirme verisine
bakarak kural yazmak, ölçülen şeyi ölçülemez hâle getirir: sayı yükselir
ama hiçbir şey öğrenilmemiştir.

Terimler geri alındı. Kural dosyasında yalnızca gerçek dekontların
kanıtladığı üç terim var: `addax`, `tekstil konfeksiyon`, `gida pazari`.
Daha geniş işyeri kapsaması ayrı ve bilinçli bir adımdır; yeni
değerlendirme verisi ister.
