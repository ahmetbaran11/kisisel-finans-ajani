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

**Kötü.** Kararın alındığı sırada gerçek model (Ollama) ile ölçüm
yapılamamıştı: 4,7 GB'lık model indirmesi tamamlanamadı ve LLM sütunu
sahte istemciyle üretildi.

---

## Ek not — 2026-12-16: gerçek modelle ölçüldü

`qwen2.5:7b` indi ve ölçüm gerçek modelle tekrarlandı. Karar
değişmedi; yukarıdaki iki tahmin **doğrulandı**.

| Dizilim | Kapsam | İsabet | Doğruluk | Tesadüf |
|---|---|---|---|---|
| yalnız kural | 60% | 100% | 72% | 5 |
| yalnız llm | 100% | 65% | 65% | 0 |
| hibrit | 100% | 79% | 79% | 0 |

**Tahmin 1 doğrulandı.** Bu ADR, LLM'in "kuralın devredip tesadüfen
`DIGER` tutturduğu satırlarda yanlış tahmin yapacağını" yazmıştı.
Tuzak bandı tam olarak bunu gösterdi: kural 5/5, hibrit 2/5 — ve
`TESADÜF` sütunu kuralın 5 isabetinin **tamamının** tesadüfi olduğunu
söylüyor. Tek bir doğruluk sayısı bu ayrımı gizlerdi; dört ölçüyü
birlikte raporlama kararının somut kazancı budur.

**Tahmin 2 doğrulandı.** "Hangisi daha iyi" sorusunun tek cevabı
olmadığı doğrulandı, ama **varsayılanın `kural` kalması** kararı artık
daha güçlü bir temele oturuyor: hibrit daha doğru (79% > 72%) olsa da
işlem başına ~1,2 saniye ve çalışan bir Ollama sunucusu istiyor; kural
0,01 saniyede ve bağımlılıksız çalışıyor. Varsayılanın bağımlılıksız
yol olması bilinçli bir tercihtir — hibrit `--dizilim hibrit` ile bir
bayrak uzaklıkta.

**Ölçümün kendisinde yakalanan kusur.** `araclar/dogruluk_olc.py`
içindeki `--model` varsayılanı `llama3.2` olarak sabitlenmişti; bileşim
kökü `qwen2.5:7b`'ye geçince araç inmemiş bir modeli istedi ve her
işlem `VARSAYILAN`'a düştü. Tablo LLM'i %0 kapsamla gösterdi — araç
"ölçemedim" demek yerine **yanlış ölçtü**. Sabit artık bileşim
kökünden okunuyor.

## Kanıt

- `araclar/altin_kume_uret.py` (66 kayıt, katmanlı ayrım)
- `araclar/dogruluk_olc.py` (dört ölçü + bant tablosu)
- `tests/dogruluk/test_olcum_hatti.py` — ölçüm hattının kendisinin testleri;
  eşik iddiası yok, tavır farkı iddiası var.
