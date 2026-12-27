# ADR-0001 — Mimari stil: Clean Architecture + modüler monolit

## Durum

**Kabul edildi** · 2026-12-15

## Bağlam

Proje bir kişinin kişisel finans verisini işliyor: yılda birkaç bin işlem,
tek kullanıcı, tek makine. Buna karşılık hocanın İster 1'i net bir yapısal
talep içeriyor: *use-case katmanı tek bir sınıflandırıcı portuna bağlı
olsun; kural tabanlı ve LLM tabanlı gerçeklemeler aynı sözleşme testini
geçsin.* Yani bağımlılığın yönü denetlenebilir olmalı.

İki gücü aynı anda karşılamak gerekiyor:

1. **Küçük ölçek.** Mikroservis, mesaj kuyruğu, ayrı veritabanı sunucusu —
   hepsi bu iş yükü için bedelini çıkarmayan karmaşıklıktır.
2. **Denetlenebilir bağımlılık yönü.** İster 1 "altyapıyı değiştirince
   use-case değişmesin" diyor; bu, katmanlar arası okların tek yöne akmasını
   gerektirir.

## Değerlendirilen seçenekler

| Seçenek | Kazanç | Bedel | Neden (seçilmedi) |
|---|---|---|---|
| **Katmanlı monolit** (sunum → iş → veri) | En tanıdık, en az tören | İş katmanı veri katmanına bağlıdır; DIP tezi kurulamaz | İster 1 doğrudan karşılanamaz: sınıflandırıcıyı değiştirmek use-case'i etkiler |
| **Mikroservisler** | Bağımsız dağıtım, teknoloji çeşitliliği | Ağ, dağıtık işlem, izleme, dağıtım karmaşıklığı | Tek kullanıcılı bir masaüstü aracı için bedeli ödenmez; hoca da h2'de "ölçek yoksa ödeme" diyor |
| **Olay güdümlü mimari** | Adımlar tamamen ayrışır | Akışı uçtan uca izlemek zorlaşır, hata ayıklama pahalılaşır | Hat zaten doğrusal (izle→aktar→sınıflandır→raporla); tam olay güdümü fazla gelir |
| **Clean Architecture + modüler monolit** | Bağımlılık yönü tek yöne zorlanır; tek süreç, tek dosya | Katman sayısı artar, basit işler için dolaylılık | **Seçildi** |

## Karar

Dört katman: `alan/` (saf iş kuralları) → `uygulama/` (use-case ve portlar)
→ `altyapi/` (portların gerçeklemeleri) ve `arayuz/` (web, izleyici).
Bağımlılık **daima içe** akar. `kurulum/` bileşim kökü, bu kuralın tek
istisnasıdır: her şeyi tanır çünkü işi bağlamaktır.

Dağıtım birimi **tek süreç, tek SQLite dosyası**. Modüllerin ayrılığı
dizin ve import kuralıyla sağlanır, ağ ile değil.

## Sonuçlar

**İyi.** Sınıflandırıcıyı değiştirmek `uygulama/` içinde tek satır
değiştirmiyor: `IslemleriSiniflandir` sınıfının kaynağında "kural" veya
"LLM" kelimesi hiç geçmiyor.

**Kötü.** Üç satırlık bir iş için port + adaptör + bileşim kökü kaydı
gerekiyor. Küçük özelliklerde bu bedel hissediliyor.

**Nötr.** Modüler monolit, ileride bir modülün ayrı servise çıkarılmasını
engellemiyor; ama bu projenin hedefi değil.

## Kanıt

- Katman dizinleri: `src/finans_ajani/{alan,uygulama,altyapi,arayuz,kurulum}`
- Kural **testle zorlanıyor**: `tests/mimari/test_bagimlilik_yonu.py`
  her modülün import'larını AST ile okuyup izin tablosuyla karşılaştırır.
- Bu test geliştirme sırasında iki kez gerçek ihlal yakaladı: CLI'ın
  `altyapi.siniflandirici.kural_tabanli` ve `altyapi.llm.ollama_istemcisi`
  modüllerini doğrudan import etmesi. İkisi de bileşim köküne taşındı.
