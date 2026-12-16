# ADR-0018 — Kişi profilleri: profil başına ayrı veritabanı

## Durum
**Kabul edildi** · 2026-12-16

## Bağlam
Sistem tek kullanıcı varsayımıyla yazıldı. Birden çok kişinin (ya da
birden çok bütçenin) aynı kurulumda ayrı ayrı izlenmesi istendi:
`profil olustur ahmet`, `analiz-et ahmet`.

Alan modeli bu işe sanıldığından hazırdı: `hesap_id` her işlemde var ve
idempotentliğin üç seviyesinden **ikisi** zaten hesap-farkındaydı.

| Seviye | Anahtar | Hesap dâhil mi? |
|---|---|---|
| 3 — doğal anahtar | `hesapId + tarih + tutar + normAçıklama + sürüm` | evet |
| 2 — banka referansı | `hash(hesap_id, referans_no)` | evet |
| 1 — dosya SHA-256 | `ekstre.icerik_ozeti` tek başına birincil anahtar | **hayır** |

**Ölçülen iki kaçak.** Karar vermeden önce çok kullanıcılı kullanım
denendi ve iki kusur gözlendi:

1. Ahmet ve Mehmet aynı içerikli ekstreyi yüklediğinde ikincisi
   `okunan=0 eklenen=0` aldı: dosya özeti bütün veritabanında benzersiz
   olduğu için Mehmet'in ekstresi hiç işlenmedi. Üstelik mesaj
   "bu dosya daha önce işlendi" diyordu — Mehmet açısından yanlış.
2. `rapor` komutu hesap verilmediğinde bütün hesapları birleştiriyordu.
   Tek kullanıcı için doğru ("bütün hesaplarım"), çok kişi için sızıntı.

## Değerlendirilen seçenekler

**(A) Tek veritabanı, `profil_id` sütunu.** Mantıksal ayrım; her sorgu
profile göre filtreler. Hane halkı toplamı mümkün olurdu.

**(B) Profil başına ayrı veritabanı.** Fiziksel ayrım:
`veri/profiller/<ad>/finans.db`.

| | (A) | (B) |
|---|---|---|
| Şema göçü | gerekir | **yok** |
| Yukarıdaki iki kusur | ayrıca düzeltilmeli | **kendiliğinden kalkar** |
| İzolasyon | her sorguda disiplin | bağlantıda, sorgu erişemez |
| Hane halkı toplamı | mümkün | mümkün değil |

## Karar
**(B).** Profil `kurulum/` katmanında yaşar — bir **dağıtım** kavramıdır,
alan kavramı değil. `alan/` ve `uygulama/` profilden habersizdir ve
tek satır değişmedi.

Gerekçe, bu projenin kendi ilkesiyle aynı: bağımlılık yönünü yoruma
değil `tests/mimari`'ye bıraktık, çünkü **kural olarak yazılan şey
ihlal edilir**. İzolasyonu "her sorgunun hatırlaması gereken bir şey"
yapmak yerine, o veriyi bağlantının göremeyeceği yere koymak seçildi.
Yukarıdaki iki kaçak bu tercihin gerekçesi değil, **kanıtıdır**.

**Profil ≠ hesap.** Profil KİŞİdir, hesap o kişinin BANKA hesabıdır.
Ahmet'in iki bankası varsa ikisi de `ahmet` profilinin içinde iki
`hesap_id`dir. İkisini tek alana bindirmek bu durumu ifade edilemez
kılardı.

**Geriye uyumluluk.** `--profil` verilmezse bugünkü tekil kip aynen
çalışır; teslim edilmiş demo ve 1960 test bozulmadı.

## Sonuçlar
**İyi.** İzolasyon hatırlanacak bir şey olmaktan çıktı; yeni bir sorgu
yazarken filtre unutma riski yok.
**İyi.** Seviye-1 kusuru şema değiştirilmeden kalktı.
**İyi.** Profil silmek bir klasör silmek; yedekleme kişi bazında.
**Kötü (T-13).** Hane halkı / profiller arası toplam **mümkün değil**.
Bunu istemek (A)'ya dönmek demektir.
**Kötü.** Bütçe ve kural dosyaları hâlâ ortak; profile özel bütçe
istenirse ayrı bir karar gerekir.
**Kötü.** Profil adı bir klasör adına dönüştüğü için kapalı bir
alfabeye hapsedildi (`^[a-z0-9][a-z0-9_-]{0,31}$`); Türkçe karakterli
profil adı yazılamıyor. Bedeli bilinçli: `..` gibi bir adın dosya
sistemini profil kökünün dışına taşımasını önlüyor.

## Kanıt
`src/finans_ajani/kurulum/profil.py` ·
`tests/profil/test_profil_izolasyonu.py`
(`test_bir_profil_digerinin_islemlerini_GOREMEZ` izolasyonu davranış
olarak sorar; `test_AYNI_dosya_iki_profile_de_yuklenebilir` yukarıdaki
1 numaralı kusurun gerileme testidir) ·
`tests/birim/test_cli.py::TestProfilKomutlari`
