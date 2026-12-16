# ADR-0002 — Dil: Python; bağımlılık yönünün testle zorlanması

## Durum
**Kabul edildi** · 2026-12-15

## Bağlam
Clean Architecture'ın bağımlılık kuralı (ADR-0001) **belgeyle korunmaz**.
"Use-case altyapıyı import etmesin" bir yorum satırıysa, üçüncü haftada
çiğnenir ve kimse fark etmez.

## Değerlendirilen seçenekler
- **Java/C#:** derleyici modül sınırlarını kısmen zorlar; ama kurulum ve
  derleme zinciri 5 günlük takvimde maliyetli.
- **Python + kod incelemesi:** kural insana bırakılır, erozyona uğrar.
- **Python + mimari testi:** seçildi.

## Karar
Python 3.12, **harici bağımlılık yok** (yalnızca standart kütüphane;
pytest ve pyflakes sadece geliştirme için). Portlar `typing.Protocol` ile
yazılır — yapısal tipleme, adaptörün porta *miras almasını* gerektirmez,
bu da bağımlılık yönünü ters çevirmeyi doğallaştırır.

Bağımlılık kuralı `tests/mimari/test_bagimlilik_yonu.py` ile zorlanır:
her modülün `import` ifadeleri AST ile okunur ve izin tablosuyla
karşılaştırılır. `kurulum/` tek istisnadır.

## Sonuçlar
**İyi.** Test iki gerçek ihlal yakaladı (CLI → altyapı, iki kez).
**Kötü.** Python'da gerçek bir erişim denetimi yok; test atlanırsa kural
da yok. Bedeli kabul edildi.
**Nötr.** Bağımlılıksızlık, PDF okuyucunun elde yazılmasını zorunlu kıldı
(ADR-0005).

## Kanıt
`tests/mimari/test_bagimlilik_yonu.py` · `pyproject.toml` (bağımlılık yok)
