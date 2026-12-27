# ADR-0021 — Kimlik: ayrı kullanıcı veritabanı, scrypt ve sunucu oturumu

## Durum
**Kabul edildi** · 2026-12-25

## Bağlam
Web arayüzü (ADR-0020) birden çok kişinin aynı kurulumu kullanmasına izin
veriyor. O günkü CLI'da "kim olduğunuz" `--profil` bayrağıydı: parola yoktu, çünkü
terminali açan kişi zaten dosyalara erişebiliyordu. Tarayıcıda bu varsayım
geçersizdir.

## Değerlendirilen seçenekler

**Finans verisi nerede dursun?** (A) Tek veritabanında `kullanici_id`
sütunu. (B) Kullanıcı başına ayrı dosya. ADR-0018 aynı soruyu profiller için
yanıtlamıştı; gerekçesi burada daha da güçlü, çünkü unutulan bir filtre artık
**başkasının banka hareketini** gösterir.

**Oturum nasıl taşınsın?** (A) İmzalı jeton (JWT): sunucuda durum yok, ama
çıkış yapılınca geçersiz kılınamaz. (B) Rastgele jeton + sunucuda kayıt.

**Şifre unutulursa?** (A) E-posta bağlantısı: posta sunucusu ister, sistem
yerel çalışıyor. (B) Kayıtta bir kez gösterilen kurtarma kodu.

## Karar
Üçünde de **(B).**

- Kimlik bilgisi ayrı bir veritabanında (`kullanicilar.db`), finans verisi
  kullanıcı başına ayrı dosyada (`<rastgele kimlik>/finans.db`) durur; ikisi
  de git dışındaki `veri/kullanicilar/` klasörü altındadır.
- Klasör adı kullanıcı adı **değildir** ve CLI profillerinden ayrıdır; yoksa
  web'de `baran` adıyla kaydolan biri CLI'daki `baran` profilini açardı.
- Kullanıcı hiçbir istekte **kimin** verisini istediğini söylemez; veri
  alanı daima oturumdan türetilir.
- Parola ve kurtarma kodu scrypt ile özetlenir. Oturum jetonunun yalnızca
  SHA-256 özeti saklanır: jeton 256 bit rastgeledir, yavaş özet gerekmez.
- Çerez `HttpOnly; SameSite=Strict`; durum değiştiren isteklerde `Origin`
  denetlenir.
- Yanlış şifre ile olmayan kullanıcı **aynı** cevabı alır. Beş hatalı deneme
  hesabı bir dakika kilitler.
- `KimlikServisi` yalnızca portları tanır; scrypt ve SQLite adaptördür.

## Sonuçlar
**İyi.** Finans sorgularına tek bir filtre eklenmedi; izolasyon ADR-0018'deki
gibi bağlantıdan geliyor.
**İyi.** Çalınan bir veritabanı dosyası ne parola ne açık oturum verir.
**Kötü.** Finans verisinin kendisi **şifreli değildir**: bilgisayara
erişebilen biri `finans.db` dosyasını okuyabilir. Giriş ekranı tarayıcıdan
gelen kişiyi durdurur, diske erişeni değil.
**Kötü.** Kurtarma kodunu kaybeden ve şifresini unutan kullanıcı hesabına
dönemez.
**Kötü.** Hesap kilidi kötüye kullanılabilir: adınızı bilen biri sizi birer
dakika dışarıda tutabilir.
**Kötü.** Kayıt ekranı "bu ad alınmış" demek zorundadır; adların varlığı
oradan öğrenilebilir.

## Kanıt
`src/finans_ajani/uygulama/kullanim_durumlari/kimlik.py` ·
`src/finans_ajani/altyapi/kimlik/scrypt_ozetleyici.py` ·
`tests/web/test_kimlik.py`
(`test_bir_kullanici_digerinin_verisini_GOREMEZ`,
`test_sifre_kod_ve_jeton_ACIK_saklanmaz`,
`test_yanlis_sifre_ile_olmayan_kullanici_AYIRT_EDILEMEZ`)
