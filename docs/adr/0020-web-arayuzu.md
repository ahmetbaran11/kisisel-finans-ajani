# ADR-0020 — Web arayüzü: standart kütüphane WSGI, SSE ve derlemesiz ön yüz

## Durum
**Kabul edildi** · 2026-12-25 · PROJE-PLANI'ndaki "Arayüz: yalnızca CLI"
kararının (karar no 2) yerini alır.

## Bağlam
Plan grafik arayüzü kapsam dışı bırakmıştı. Proje artık tarayıcıdan
kullanılacak: kullanıcı kaydolur, giriş yapar, ekstresini bir düğmeyle
yükler, sonuç ekrana kendiliğinden gelir. Ekstrede maaş yoksa sistem sorar.

Üç kısıt vardı:

1. **Harici bağımlılık yok** iddiası teste bağlıdır (ADR-0002).
2. İş kuralları iki kez yazılamaz; CLI'daki davranış aynen kalmalı.
3. Analiz uzun sürebilir (yapay zekâ açıksa dakikalar). İstek bu süre
   boyunca açık tutulamaz.

## Değerlendirilen seçenekler

| | (A) FastAPI + React | (B) `wsgiref` + elle yazılmış ön yüz |
|---|---|---|
| Kurulum | pip + npm + derleme | **yok**, `python web.py` |
| Bağımlılık iddiası | düşer | **korunur** |
| Yönlendirme, doğrulama | hazır | elle yazılır |
| Yük altında | uygun | uygun değil |

Canlı güncelleme için de üç yol tartıldı: **yoklama** (basit, ama gereksiz
istek ve gecikme), **WebSocket** (çift yönlü, protokolü elle yazmak
gerekir), **Server-Sent Events** (tek yönlü, düz HTTP). Bilgi yalnızca
sunucudan tarayıcıya akıyor; SSE yeter.

## Karar
**(B) + SSE.**

- `arayuz/web/uygulama.py` bir WSGI uygulamasıdır ve **iş kuralı
  içermez**: isteği doğrular, kullanım durumunu çağırır, JSON'a çevirir.
- CLI ilk aşamada silinmedi (sonradan kaldırıldı: ADR-0024). İkisi **aynı kullanım durumlarının iki sunum
  adaptörüdür** ve aynı `konteyner_kur` ile kurulur. Mimari tezin en somut
  sınavı buydu: `IslemleriSiniflandir` ve `EkstreyiIceAktar` web için
  **değişmedi**.
- Yüklenen belge kuyruğa alınır, tek işçi sırayla işler, bitince olay
  yayınlanır (Observer). Tarayıcı "bitti mi?" diye sormaz.
- Ön yüz yaklaşık 150 satırlık bir sinyal çekirdeği üzerinde durur: bir
  değer değişince yalnızca onu okuyan parça yeniden çizilir.

**Maaşın kaynağı** bir sıraya bağlıdır: ekstredeki maaş satırı →
kullanıcının "bu maaşım" dediği satır → o ay için elle girilen → her ay
geçerli tutar → sor. Yalnızca **elle girilenler** gelire eklenir; ilk ikisi
zaten işlemlerin içindedir ve eklenirse iki kez sayılırdı.

## Sonuçlar
**İyi.** Kurulum adımı yok; hocanın bilgisayarında Python yeterli.
**İyi.** API ağ açılmadan test ediliyor: WSGI uygulaması bir fonksiyondur.
**Kötü.** `wsgiref` bir üretim sunucusu değildir; internete açılacaksa
önüne gerçek bir sunucu ve HTTPS gerekir. Öntanımlı adres bu yüzden
`127.0.0.1`.
**Kötü.** Yönlendirme, çerez ve ön yüz çekirdeği bizim bakımımızda.
**Kötü.** Ön yüzün JavaScript'i otomatik testle değil, tarayıcıda elle
denendi. Testler yalnızca sunulduğunu, dış kaynak yüklemediğini ve ham HTML
basmadığını denetliyor.
**Kötü.** Kuyruk bellektedir: sunucu analiz sırasında kapanırsa belge
yeniden yüklenmelidir. İdempotentlik (ADR-0009) bunu zararsız kılar.

## Kanıt
`src/finans_ajani/arayuz/web/uygulama.py` ·
`src/finans_ajani/arayuz/web/olaylar.py` ·
`src/finans_ajani/uygulama/kullanim_durumlari/maas.py` ·
`tests/web/test_api.py` · `tests/web/test_belge_ve_maas.py`
(`test_isaretlenen_gelir_IKI_KEZ_sayilmaz`)
