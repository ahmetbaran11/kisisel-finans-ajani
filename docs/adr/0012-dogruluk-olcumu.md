# ADR-0012 — Doğruluk ölçüm stratejisi ve altın küme

## Durum

**Kabul edildi** · 2026-12-16

## Bağlam

İster 4: *"iki sınıflandırıcının doğruluğu etiketli veriyle
karşılaştırılır."*

Tek bir "doğruluk" yüzdesi bu soruyu **yanıltıcı biçimde** cevaplar,
çünkü iki gerçeklemenin tavrı farklı:

- Kural tabanlı **devreder**: bilmediğine karar vermez.
- LLM **her şeye cevap verir**: bilmediğinde de bir kategori üretir.

Devreden bir sınıflandırıcı, cevap vermediği için "yanlış" sayılırsa
haksızlık; "doğru" sayılırsa yalan olur. Üstelik devredilen işlem
`DIGER` olarak kaydedilir ve gerçek etiket de `DIGER` ise **tesadüfen**
doğru çıkar.

## Değerlendirilen seçenekler

| Seçenek | Değerlendirme |
|---|---|
| Tek doğruluk yüzdesi | İki tavrı aynı ölçüye sıkıştırır; devreden gerçekleme ya cezalandırılır ya ödüllendirilir. |
| Kesinlik/duyarlılık (precision/recall) | Doğru yönde ama çok sınıflı kategoride okunması zor; "devretme" kavramı doğrudan karşılanmıyor. |
| **Dört ölçü + bant kırılımı** | Seçildi. |

## Karar

Dört ölçü birlikte raporlanır:

| Ölçü | Tanım | Neyi yakalar |
|---|---|---|
| **KAPSAM** | karar verilen / toplam | Gerçekleme ne sıklıkla cevap veriyor |
| **İSABET** | karar verilenler içinde doğru oranı | Cevap verdiğinde haklı mı |
| **DOĞRULUK** | toplam doğru / toplam | Genel başarı |
| **TESADÜFİ İSABET** | devredip de `DIGER` tutturma sayısı | Doğruluğu şişiren gürültü |

**Altın küme**: 66 elle etiketlenmiş işlem, beş banda ayrılmış — `kolay`,
`kural-kor`, `ikisi-kor`, `tuzak`, `kesik`. Bant kırılımı, tek sayının
sakladığı farkı görünür kılıyor.

**Katmanlı ayrım.** Her bandın her üçüncü satırı *geliştirme*, gerisi
*değerlendirme* (23/43). İlk tasarımda ayrım sıraya göreydi ve geliştirme
kümesi yalnızca `kolay` satırlardan oluşuyordu; zor bantlarda kural hatası
ayıklamak için değerlendirme verisine bakmak gerekirdi ki bu ölçümü
geçersiz kılardı.

**Kural dosyasına terim eklerken kanıt zorunlu.** Geliştirme sırasında
"bakkal", "manav", "pastane" terimleri eklendi; bunlar gerçek dekontlardan
gelmiyordu ve doğrudan *değerlendirme* bölümündeki satırlara denk
geliyordu. Geri alındı. Kural dosyasında yalnızca gerçek dekontların
kanıtladığı terimler var.

## Sonuçlar

Değerlendirme bölümü (n=43), sahte istemciyle ölçülmüş:

| Dizilim | Kapsam | İsabet | Doğruluk | Tesadüf |
|---|---|---|---|---|
| yalnız kural | 60% | **100%** | 72% | 5 |
| yalnız llm (sahte) | 51% | 91% | 56% | 4 |
| hibrit | **65%** | 93% | 70% | 4 |

**Okunuşu:** kural tabanlı cevap verdiğinde hiç yanılmıyor ama işlemlerin
yalnızca %60'ına cevap veriyor. Hibrit kapsamı en geniş olan, ama toplam
doğruluğu kuraldan bir tık düşük — çünkü kuralın devredip tesadüfen
`DIGER` tutturduğu satırlarda LLM yanlış bir tahmin yapıyor.

**Hangisi "daha iyi" sorusunun tek cevabı yok**: yanlış kategoriye mi
yoksa boş kategoriye mi katlanacağınıza bağlı. Bu projede boş kategori
tercih ediliyor (rapor sınıflandırılmamışı ayrı gösteriyor), bu yüzden
varsayılan dizilim `kural`.

**Kötü.** Sayılar **sentetik veriyle** üretildi ve gerçek veriye
genellenemez. Ölçümün amacı mutlak doğruluğu ilan etmek değil, iki
gerçeklemeyi aynı koşulda karşılaştıran bir yöntem kurmaktır.

**Kötü.** Gerçek model (Ollama) ile ölçüm yapılamadı: 4,7 GB'lık model
indirmesi bağlantı hızı nedeniyle tamamlanamadı. LLM sütunu sahte
istemciyle üretildi; sahte istemci gerçek bir modelin iki huyunu
(her şeye cevap verme, güveni kendi uydurma) taklit eder ama gerçek dil
anlayışı yoktur. `tests/ollama/` hazır ve model inince koşar.

## Kanıt

- `araclar/altin_kume_uret.py` (66 kayıt, katmanlı ayrım)
- `araclar/dogruluk_olc.py` (dört ölçü + bant tablosu)
- `tests/dogruluk/test_olcum_hatti.py` — ölçüm hattının kendisinin testleri;
  eşik iddiası yok, tavır farkı iddiası var.
