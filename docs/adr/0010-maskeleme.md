# ADR-0010 — Maskeleme ve süsleyici sarma sırası (fail-closed)

## Durum

**Kabul edildi** · 2026-12-15

## Bağlam

İster 4: *"LLM'e giden veride kişisel bilgiler maskelenir."*

Banka açıklamaları kişisel veri taşır. Gerçek bir dekont satırı:

```
EFT GONDERIM TR33 0006 1005 1978 6457 8413 26 AYSE YILMAZ 0532 111 22 33
```

IBAN, ad-soyad, telefon. Bunların modele gitmemesi gerekiyor.

> **Düzeltme (2026-12-19).** Yukarıdaki cümle, yazıldığı gün hedefi
> anlatıyordu; gerçekleşen kapsam DAHA DARDIR ve bunu burada söylemek
> gerekir. `DesenMaskeleyici` yedi deseni maskeler — `eposta`, `iban`,
> `iban-genel`, `telefon`, `kart`, `tckn`, `uzun-sayi` — yani yapısal
> kimlikleri. **AD-SOYAD maskelenmez.**
>
> Nedeni teknik: maskeleyici desen tabanlıdır ve serbest metindeki bir
> kişi adı, bir işyeri adından desenle ayırt edilemez. `AHMET YILMAZ`
> ile `AHMET BAKKAL` aynı biçimdedir; birincisini silip ikincisini
> bırakacak bir düzenli ifade yoktur. Ad maskelemek bir ad listesi ya
> da varlık tanıma modeli gerektirir — ikincisi, gizlilik için kurulan
> sınırın arkasına ikinci bir model koymak olurdu.
>
> **Bedeli açıkça yazılmalı:** yerel modele giden metinde kişi adları
> kalır. Ollama `localhost`'ta koştuğu sürece veri makineden çıkmaz;
> ama portun arkasına bulut sağlayıcı takılırsa bu bir sızıntıdır.
> Böyle bir adaptör eklendiğinde maskeleme kapsamı yeniden
> değerlendirilmelidir — bu ADR'nin açık koşuludur.
>
> Bulunma biçimi: tanıtım aracı (`araclar/demo.py`) yazılırken çıktı
> gerçek maskeleyiciyle karşılaştırıldı ve belgenin fazla söz verdiği
> görüldü.

**Yerel model gizlilik sınırını kaldırmaz.** Ollama `localhost`'ta koşuyor;
veri makineden çıkmıyor. Yine de maskeleme uygulanıyor, çünkü sınır **ağ
sınırı değil, port sınırıdır**: `LlmIstemcisi` portunun arkasına yarın
bulut tabanlı bir sağlayıcı takılabilir. Gizliliği adaptörün kimliğine
bağlamak, adaptör değiştiğinde sessizce kaybedilen bir güvence demektir.

## Değerlendirilen seçenekler

| Seçenek | Değerlendirme |
|---|---|
| Maskelemeyi LLM adaptörünün içine koymak | Her yeni LLM adaptörü maskelemeyi yeniden yazmak zorunda; unutulursa sessizce sızar. |
| Use-case'te maskelemek | Use-case "LLM var" bilgisini edinir; ADR-0003'ün tezi çöker. Kural tabanlı dala da gereksiz maskeleme uygulanır. |
| **Decorator ile yalnızca LLM halkasını sarmak** | Seçildi. |
| Geri eşleme tablosu tutmak (`<KISI_1>` → "Ayşe Yılmaz") | Reddedildi: tablo tutmak, maskelemenin koruduğu veriyi başka bir yerde yeniden toplamak demek. Tek yönlü maskeleme seçildi. |

## Karar

`MaskeleyenSiniflandirici`, `Siniflandirici` portunu gerçekleyen bir
**Decorator**. Zincirde **yalnızca LLM halkasını** sarar:

```
zincir(kural-tabanli -> maskeleyen(llm(qwen2.5:7b)) -> varsayilan)
```

Zincirin tamamı sarılsaydı kural tabanlı sınıflandırıcı da maskeli metin
görürdü; o zaman doğruluk ölçümü "iki gerçekleme" farkını değil "maskeli
vs maskesiz metin" farkını ölçerdi.

**Fail-closed.** Maskeleme bir istisna atarsa model **çağrılmaz**. Kod
akışında `self._ic.siniflandir(...)` satırına hiç gelinmez. Maskeleme
sonrası bir **denetim** adımı çıktıyı yeniden tarar; kalan bir desen
bulunursa `MaskelemeHatasi` fırlar.

**Rapor ham değer taşımaz.** `MaskelemeRaporu` yalnızca sayı ve tür
bildirir (`maskelenen_sayisi`, `bulunan_turler`); maskelediği değeri
taşısaydı, log'a düşen bir rapor maskelemeyi anlamsız kılardı.

## Sonuçlar

**İyi.** Maskelemeyi atlamak için kodu değiştirmek gerekir; yanlışlıkla
olmaz. Testte `CasusIstemci` modele giden istemleri kaydediyor ve
maskeleyici patladığında `casus.istemler == []` olduğu doğrulanıyor.

**İyi.** Alan kapsamı elle güncellenen bir yorum değil:
`test_her_metin_alani_kapsamda` isteğin alanlarını `dataclasses.fields`
ile okuyup maskeleme beyanıyla karşılaştırır. Yeni bir metin alanı
eklenip maskeleme unutulursa test kırılır.

**Kötü (T-1).** Maskelenmiş metin bilgi kaybeder. "AYSE YILMAZ" yerine
`<KISI>` gören model, kişiye özel bir kalıbı öğrenemez. Bedeli ölçülecek,
varsayılmayacak — ADR-0012.

> **Ek not — 2026-12-16: ölçüldü.** Gerçek modelle (`qwen2.5:7b`) maskeli
> ve maskesiz kol aynı veriyle koşuldu: **65% / 65%**, bant kırılımları
> dahil birebir aynı. Ölçülen bedel **0 puan**.
>
> **Sonucun sınırı dürüstçe yazılmalı:** altın kümenin 43 satırından
> maskelemenin metni gerçekten değiştirdiği satır sayısı **2**
> (`EFT GONDERIM TR33…` ve `HAVALE MEHMET DEMIR`). Kalan 41 satırda iki
> kol zaten aynı girdiyi görüyor. Desteklenen iddia şudur:
> *maskelemenin devreye girdiği iki satırda modelin cevabı değişmedi.*
> "Maskelemenin bedeli yoktur" demek için IBAN ve kişi adı taşıyan
> satırların ağırlıklı olduğu bir küme gerekir.
>
> Ölçüm: `python araclar/dogruluk_olc.py --bolum degerlendirme
> --istemci ollama --maskeleme-bedeli`

**Kötü.** Desen tabanlı maskeleme eksiksiz değildir. Alışılmadık biçimde
yazılmış bir kimlik bilgisi kaçabilir. Denetim adımı bunu azaltır,
sıfırlamaz.

## Kanıt

- Decorator: `src/finans_ajani/altyapi/siniflandirici/maskeleyen.py`
- Desenler ve denetim: `src/finans_ajani/altyapi/gizlilik/desen_maskeleyici.py`
- Port: `src/finans_ajani/uygulama/portlar/maskeleyici.py` (M1–M3)
- Testler: `tests/gizlilik/test_maskeleme.py`
- Sarma sırasının kanıtı: zincir adı demo çıktısında görünür.
