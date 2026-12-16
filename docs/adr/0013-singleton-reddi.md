# ADR-0013 — Singleton yerine bağımlılık enjeksiyonu (RED kaydı)

## Durum
**Reddedildi** (Singleton) · 2026-12-15

## Bağlam
Veritabanı bağlantısı, saat ve yapılandırma "her yerden erişilen" şeyler.
Singleton kalıbı bunu kolaylaştırır: `Baglanti.ornek()` yazıp geç.

## Neden reddedildi
1. **Testler birbirini kirletir.** Küresel bir bağlantı, testler arası
   durumu taşır; `tmp_path` ile izole veritabanı kurulamaz.
2. **Bağımlılık gizlenir.** Singleton kullanan sınıfın imzası yalan
   söyler: veritabanına bağlı olduğu görünmez.
3. **Saat singleton olursa** bayatlık eşiği ve durulma testleri gerçek
   zamanda beklemek zorunda kalır.

## Karar
Singleton **kullanılmıyor**. Her bağımlılık kurucuya verilir; birleştirme
tek yerde, `kurulum/konteyner.py` bileşim kökünde yapılır.

## Sonuçlar
**İyi.** `SabitSaat` sayesinde zaman bağımlı testler anında koşuyor.
**Kötü.** Bileşim kökü uzun ve elle yazılıyor; DI çerçevesi yok.

## Kanıt
`src/finans_ajani/kurulum/konteyner.py` · `tests/conftest.py`
