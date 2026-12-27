# ADR-0022 — Web'de kendiliğinden sınıflandırma: ucuzdan pahalıya

## Durum
**Kabul edildi** · 2026-12-25

## Bağlam
Gerçek bir ekstrede işlemlerin %92'si sınıflandırılmamış kaldı. Kural
dosyası işyeri ADLARINI tanır; Türkiye'deki her dükkânı listeye yazmak
mümkün değildir. Kullanıcının "kalanları yapay zekâya sor" düğmesine basması
da çözüm değildi: yapılacak işi kullanıcıya bırakıyordu.

## Değerlendirilen seçenekler
**A. İşyeri listesini büyütmek.** Anında karar verir, ama hiç bitmez.
**B. Her işlemi modele sormak.** Her şeyi kapsar; işlem başına ~3 saniye ile
200 işlemlik ekstre 10 dakika sürer.
**C. Halkaları ucuzdan pahalıya dizmek, modele yalnızca kalanı sormak.**

## Karar
**C.** Halkalar sırasıyla:

| Halka | Neyi bilir | Süre |
|---|---|---|
| Kullanıcı hafızası | Kullanıcının elle verdiği kararlar | anında |
| Kişisel kurallar | Kullanıcının kendi işyerleri (`kisisel-kurallar.json`, isteğe bağlı, depoya girmez) | anında |
| Ödeme türü | Taksit, faiz, fatura, kira, transfer (`odeme-kurallari.json`) | anında |
| Markalar | Yaygın zincirler (`markalar.json`), yalnız adın başında | anında |
| Sektör sözcükleri | "eczane", "petrol", "lokanta" (`sektor-sozcukleri.json`) | anında |
| Model hafızası | Modelin önceki kararları | anında |
| Model | Geri kalan her şey | ~3 sn / **işyeri** |

Modele işlem değil **işyeri** sorulur; aynı kafeye 40 ödeme tek sorudur.
Hafıza ayrı bir tablo değildir, işlemlerin üzerindeki kararlardan okunur.

**Model gideri rapordan silemez.** Denemede model bir AVM harcamasına
`TRANSFER` dedi ve tutar gider toplamından düştü. Bu yüzden giderler için
modele `GELIR` ve `TRANSFER` sunulmaz. Emin olmadığı ya da sözlük dışı
cevap verdiği işyeri `DIGER` olur: yanlış kategoride ama **görünür**.

**`KANTIN` ve `TAKSIT` de sunulmaz.** Sonradan eklendiler; yalnız kural ve
kullanıcı verir.
Ölçümün istemi ve sayıları bu yüzden değişmedi.

**`KIRA` da sunulmaz.** Model 193 TL'lik bir ŞOK alışverişine `KIRA` dedi;
gerçek kira ödemesinde bu sözcük zaten yazar.

**Neden marka listesi de var?** Uydurma 60 kart satırında model tek başına
zincirlerin çoğunu tanımadı (KOTON, OPET, PENTI için "bilinmiyor"); istemi
değiştirmek bunu düzeltmedi. Bilgi modelde yoksa istem onu getiremez.
Zincirler sayılıdır, listelenir; sayısız olan küçük dükkânlar modele kalır.
Liste aynı örneklere bakılarak yazıldığı için bu kümedeki isabeti bağımsız
bir doğruluk ölçüsü **değildir**.

**Modele yalnızca işyeri adı gider.** Kart ekstresindeki terminal no, ilçe,
il ve tutar modeli şaşırtıyordu; hepsi ayıklanır.

**Eski kararlar yenilenir.** Kurallar ya da istem değişince
`SINIFLANDIRMA_SURUMU` artırılır; önceki sürümün otomatik kararları ilk
girişte yeniden verilir. Kullanıcının düzeltmelerine dokunulmaz.

**Taksitlerin kendi kategorisi vardır: `TAKSIT`** (kullanıcı kararı).
Taksitli bir mağaza alışverişi de buna girer: ekstrede o ay ödenen şey bir
taksittir. Faiz, BSMV ve KKDF ise `FATURA`dır.

**`kurallar.json` web'de kullanılmaz.** Ölçümün parçası olduğu için
değiştirilemiyor; sözcüğün ortasına baktığı için de "taksit"e `ULASIM`,
"viski"ye `FATURA` diyordu. Web kuralları sözcük sınırı arar.

**Düzeltme yayılır.** Kullanıcı bir işlemi düzeltince aynı işyerinin
otomatik kararlı bütün işlemleri de değişir; geri alınca onlar da döner.

**Ölç, düzelt, YENİ kümeyle ölç.** Her turda hatalar düzeltildi ve bir
sonraki tur daha önce kullanılmamış uydurma satırlarla ölçüldü. Ödeme ve
küçük dükkân ağırlıklı ilk küme 30/60 idi; hiç ayar yapılmamış son küme
43/46 (kurallar 35/35, model 8/11). Aynı son küme dört dizilimle ölçüldü
(`python araclar/web_dogruluk.py --istemci ollama`):

| Dizilim (n=46) | Kapsam | İsabet | Doğruluk |
|---|---|---|---|
| yalnız kural (`kurallar.json`) | 30% | 86% | 43% |
| yalnız model | 100% | 59% | 59% |
| web zinciri, model kapalı | 76% | 100% | 83% |
| **web zinciri, model açık** | **100%** | **93%** | **93%** |

Modele faizin `FATURA`, taksidin `TAKSIT` sayıldığı söylenmedi; bunlar
kullanıcı kararıdır ve modelin aleyhine işler. Örnekleri de kuralları da aynı kişi
yazdığı için bu sayı gerçek ekstrede daha düşük çıkabilir.

**Ölçüm ayrı kalır.** Markalar, sektör sözcükleri ve web'in istemi doğruluk
karşılaştırmasına (İster 4) girmez; oradaki sayılar değişmedi.

## Sonuçlar
**İyi.** Kullanıcı ekstreyi yükler, yüzdeyi izler, analizi görür. Model
kapalıysa kurallar yine çalışır; kalanlar bir sonraki açılışta sürer.
**Kötü.** Modelin kararı yanlış olabilir ve hafıza yanlışı da hatırlar;
kullanıcı bir kez düzeltince aynı işyerinin bütün işlemleri düzelir.
**Nötr.** `Siniflandirici` portu değişmedi; hafıza da sektör de aynı
sözleşme testinden geçer.

## Kanıt
`uygulama/kullanim_durumlari/kalanlari_sor.py` ·
`altyapi/siniflandirici/hafizali.py` ·
`tests/web/test_otomatik_siniflandirma.py` ·
`tests/sozlesme/test_sozlesme_gerceklemeler.py`
