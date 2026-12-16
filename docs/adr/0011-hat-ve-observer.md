# ADR-0011 — İşleme hattı: Observer + Facade, program içi

## Durum
**Kabul edildi** · 2026-12-16

## Bağlam
İster 3: *"dosya izleme, içe aktarma, sınıflandırma, rapor adımları
ayrı."* Ayrı tutmak kolay; ayrı **kaldığını kanıtlamak** zor.

## Değerlendirilen seçenekler
- **Tek sınıf, dört metot:** adımlar isim olarak ayrı, bağımlılık olarak
  değil; biri olmadan diğeri test edilemez.
- **Dış mesaj kuyruğu (Redis/RabbitMQ):** gerçek ayrışma, ama tek
  kullanıcılı masaüstü aracı için altyapı maliyeti ödenmez.
- **Program içi Observer + Facade:** seçildi.

## Karar
`KlasorIzleyici` bir **Observer öznesidir**: yalnızca "şu dosya hazır"
der. Dosyayı okumaz, ayrıştırmaz, veritabanına yazmaz. `FinansAjani` bir
**Facade**: adımları *sıralar*, birleştirmez.

İşletim sistemi dosya olayları yerine **yoklama** seçildi: platforma bağlı
API'ler harici bağımlılık ister, kişisel ölçekte saniyede bir bakmak yeter.

**Durulma (settling):** dosya ancak boyutu N saniye değişmediyse hazır
sayılır. Yarım inmiş ekstre okunursa satırların yarısı alınır ve bu
"tamamlandı" diye kaydedilir — idempotentlik katmanı bir daha denemez.
Zaman `Saat` portundan gelir, testler gerçek zamanda beklemez.

## Sonuçlar
**İyi.** Ayrımın kanıtı testlerde: izleyici testleri veritabanına hiç
dokunmaz, Facade testleri izleyiciyi hiç çalıştırmaz.
**İyi.** Patlayan bir dinleyici diğerlerini susturmaz.
**Kötü (T-5).** Akışı uçtan uca izlemek zorlaşır; `HatGecmisi` bunu
hafifletir — ama ancak **gösterildiği ölçüde**. Geçmiş bir süre toplanıp
hiç basılmıyordu: kullanıcı dosyanın geldiğini görüyor, ne olduğunu
göremiyordu. `izle` artık her dosyanın içe aktarma, sınıflandırma ve
rapor adımlarını tek tek yazar. Bir ADR'nin "şu bunu hafifletir" cümlesi,
hafifletmenin kullanıcıya ulaştığı yer gösterilmeden tamamlanmış
sayılmamalı.
**Kötü.** Yoklama anlıktan yavaştır (varsayılan 1 sn + 2 sn durulma).

## Kanıt
`src/finans_ajani/arayuz/izleyici/klasor_izleyici.py` ·
`src/finans_ajani/uygulama/ajan.py` · `tests/hat/test_izleyici_ve_ajan.py`
(`test_izleyici_ajani_tanimaz` izleyicinin kaynağında `FinansAjani`
geçmediğini doğrular)
