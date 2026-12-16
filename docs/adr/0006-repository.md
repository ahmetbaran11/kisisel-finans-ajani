# ADR-0006 — Kalıcılık için Repository (ORM yok)

## Durum
**Kabul edildi** · 2026-12-15

## Bağlam
İster 2 Repository istiyor. Soru ORM kullanıp kullanmamak.

## Değerlendirilen seçenekler
- **SQLAlchemy:** olgun, ama harici bağımlılık (ADR-0002) ve alan
  nesnelerine ORM izleri sızdırma eğilimi.
- **Düz SQL, repository yok:** use-case SQL yazar; alan modeli şemaya
  yapışır.
- **Repository + elle eşleyici:** seçildi.

## Karar
`IslemDeposu` ve `EkstreDeposu` portları `uygulama/portlar/` altında;
SQLite gerçeklemeleri `altyapi/depo/`. Alan nesneleri ↔ satır dönüşümü
`esleyiciler.py` içinde elle yazılır.

Filtreleme **SQL'e değil Belirtim'e** bırakıldı: bütçe kapsamı rastgele
bir mantık ağacıdır ve SQL'e çevrilmesi bütçe kurallarını altyapıya
sızdırır. Kişisel finans ölçeğinde (yılda birkaç bin satır) bunun bedeli
ölçülebilir değil.

## Sonuçlar
**İyi.** `Islem` bir dataclass; veritabanını tanımıyor. Bütçe mantığı
veritabanı olmadan test edilebiliyor (`degerlendir` metodu depodan ayrı).
**Kötü (T-4).** Eşleyici kodu elle yazılıyor ve şema değişince
güncellenmeli.
**Kötü.** Büyük veri kümelerinde "hepsini belleğe al, Python'da filtrele"
ölçeklenmez. Bu projenin ölçeğinde kabul edildi, ADR'de kayıtlı.

## Kanıt
`src/finans_ajani/uygulama/portlar/islem_deposu.py` ·
`src/finans_ajani/altyapi/depo/`
