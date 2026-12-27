# ADR-0008 — Kategori düzeltme ve geri alma için Command

## Durum
**Kabul edildi** · 2026-12-15

## Bağlam
İster 2: *"kategori düzeltme/geri alma için Command."* Kullanıcı
sınıflandırıcının hatasını düzeltebilmeli ve düzeltmesinden
vazgeçebilmeli.

## Karar
`Komut` protokolü (`yap`/`geri_al`) ve `KomutGecmisi`. Geçmiş **bellekte
değil diskte**: `komut_gunlugu` tablosu. Bellekteki yığın, sunucu yeniden
başlatıldığında kaybolurdu; kullanıcı dünkü düzeltmesini geri alamazdı.

`KategoriDuzelt` komutu eski kategoriyi kaydeder; `kategori_kaynagi`
alanı `ELLE` olur, böylece kullanıcı kararı ile makine kararı ayırt
edilir ve yeniden sınıflandırma kullanıcıyı ezmez.

Protokol durumu (`GecmisDurumu`): BOS, GERI_ALINABILIR, YINELENEBILIR,
HER_IKISI. Boş geçmişte `geri_al` çağrılamaz. Yeni bir düzeltme yapılınca
yineleme dalı kesilir — düzenleyicilerin standart davranışı.

## Sonuçlar
**İyi.** Geri alma süreçler arasında yaşıyor; `gecmis` komutu denetim izi.
**Kötü.** Her düzeltme bir satır yazıyor; günlük zamanla büyür, budama yok.
**Nötr.** Yalnızca kategori düzeltme komutlaştırıldı; içe aktarma geri
alınamıyor (kapsam kararı).

## Kanıt
`src/finans_ajani/uygulama/komutlar/` ·
`src/finans_ajani/altyapi/depo/sqlite_komut_gunlugu.py` ·
`tests/birim/test_komutlar.py`
