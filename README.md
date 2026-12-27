# Kişisel Finans Otomasyon Ajanı

Yazılım Tasarımı ve Mimarisi dersi final projesi.
Ekstre dosyalarını izleyen, işlemleri kategorilendiren, bütçe aşımında rapor
üreten bir ajan.

Projenin mimari tezi şudur: **use-case katmanı tek bir sınıflandırıcı portuna
bağlıdır; kural tabanlı ve LLM tabanlı sınıflandırıcılar aynı sözleşme testini
geçer.** Use-case tarafında hangisinin takılı olduğunu söyleyen tek bir satır
yoktur (DIP).

**Değerlendirme için başlangıç noktası: [TESLIM.md](TESLIM.md)** — hocanın
beş isterinin her birini kodda ve testte nerede karşılandığına bağlar, ve
neyin yapılmadığını açıkça yazar.

Planın kendisi ve kararların gerekçesi: **[PROJE-PLANI.md](PROJE-PLANI.md)**

---

## Durum

**Beş günün beşi de tamam.** Çalışan bir sistem, 12 tasarım kalıbı, 24 ADR,
C4 ve 4+1 belgeleri. **2700 test geçiyor** (Ollama testleri gerçek
modelle koşuyor; model inmemişse atlanır); `pyflakes` temiz; satır
kapsamı **%92** (iş kuralları katmanı %96, kullanım durumları %97).

**Web arayüzünü başlatmak için** (tarayıcı kendiliğinden açılır):

```powershell
python web.py
```

Kaydolun, ekstrenizi yükleyin; işlemler kategorilere ayrılıp panoya gelir.
Ekstrede maaş satırı yoksa bir pencere maaşınızı sorar. Her kullanıcının
kendi veritabanı vardır ([ADR-0020](docs/adr/0020-web-arayuzu.md),
[ADR-0021](docs/adr/0021-kimlik-ve-kullanici-veritabani.md)). Denemek için
`python araclar/ekstre_uret.py` `veri/ornek/` altına sentetik ekstre üretir.
Sunum için altı ayrı kişinin gerçekçi ekstreleri:
[`veri/ornek/OKU.md`](veri/ornek/OKU.md).

**Bütün hattı terminalde görmek için** — geçici klasörde çalışır, sizin
verinize dokunmaz:

```powershell
python araclar/demo.py
```

Sentetik ekstre üretir, içe aktarır, aynı dosyayı ikinci kez vererek
idempotentliği gösterir, sınıflandırır, maskelemeyi ve aynı porta takılı
iki gerçeklemeyi yan yana koyar, raporu basar.

Veritabanı ve sentetik ekstreler geçici bir klasörde kalır ve çıkışta
silinir. **Bakılacak dosyalar** — rapor PDF'i — proje içindeki
`ciktilar/` klasörüne yazılır ve demo bittikten sonra da durur.

Gerçek banka dekontları incelendi; dördü tasarımı değiştiren dört bulgu
için bkz. [docs/calisma-notlari/07-gercek-dekont-bulgulari.md](docs/calisma-notlari/07-gercek-dekont-bulgulari.md).

| Gün | Kapsam | Durum |
|---|---|---|
| 1 | A0 üreteç · A1 iskelet + alan modeli · A2 içe aktarma + idempotentlik | **bitti** |
| 2 | A3 sınıflandırıcı portu + sözleşme testi · A4 kural tabanlı + Specification/Command | **bitti** |
| 3 | A5 LLM sınıflandırıcı + maskeleme · A6 doğruluk ölçümü | **bitti** |
| 4 | A7a bütçe/rapor · A7b PDF adaptörü · A8 dosya izleyici + Facade | **bitti** |
| 5 | A9 dokümantasyon: ADR, C4, 4+1, kalıp fişleri, teslim belgesi | **bitti** |

Kararlar: Python 3.12 · web arayüzü · beş isterin beşi de · yerel LLM (Ollama)
· tamamen sentetik veri.

## Klasör izleme

Bir klasöre düşen ekstre kendiliğinden yüklensin istiyorsanız (Observer,
İster 3), sunucuyu şöyle başlatın; ad, web'de kayıtlı kullanıcı adınızdır:

```powershell
python web.py --izle C:/ekstreler --kullanici ahmet
```

Asıl dosyaya dokunulmaz, daha önce yüklenmiş dosya yeniden işlenmez
([ADR-0024](docs/adr/0024-komut-satirinin-kaldirilmasi.md)).

## Belgeler

| Belge | İçerik |
|---|---|
| **[TESLIM.md](TESLIM.md)** | **İster → kanıt eşlemesi; yapılmayanlar** |
| [docs/adr/](docs/adr/README.md) | **24 ADR** (2'si red kaydı) |
| [docs/c4/](docs/c4/README.md) | C1, C2, C3 + Structurizr DSL + PlantUML |
| [docs/gorunumler/](docs/gorunumler/README.md) | 4+1 görünümleri + durum ve akış diyagramları |
| [docs/kaliplar/](docs/kaliplar/README.md) | 11 fiş, 12 kalıp (3. fiş Specification + Composite) |
| [docs/trade-off.md](docs/trade-off.md) | 13 takas ve bedelleri |
| [docs/teslim/](docs/teslim/demo-plani.md) | Kullanım kılavuzu, sunumlar, demo planı, video metni, `diyagramlar.pdf`, `kararlar.pdf` |
| [docs/sozlukce.md](docs/sozlukce.md) | Terimler, TR↔EN eşlemesi |

Belgeler testle denetleniyor: `tests/belgeler/` adı geçen dosyaların var
olduğunu, bağlantıların çözüldüğünü ve C3 diyagramında use-case'ten altyapıya
doğrudan ok çizilmediğini doğrular.

## Çalıştırma

Harici bağımlılık yok; yalnızca standart kütüphane. Test için `pytest`.

```powershell
python web.py
```

Sentetik ekstreleri yeniden üretmek için:

```powershell
python araclar/ekstre_uret.py
```

Dizilim bir parametredir; use-case katmanı hangisinin takıldığını bilmez:

| dizilim | zincir |
|---|---|
| `kural` | kural → varsayılan |
| `llm` | maskeleyen(llm) → varsayılan |
| `hibrit` | kural → maskeleyen(llm) → varsayılan |

Web üçüncü dizilimin gelişmişini kullanır
([ADR-0022](docs/adr/0022-kendiliginden-siniflandirma.md)); demo ve ölçüm
araçları üçünü yan yana koşar.

İki sınıflandırıcıyı aynı etiketli veriyle karşılaştırmak (İster 4):

```powershell
python araclar/dogruluk_olc.py --bolum degerlendirme --yanlislari-goster
```

Gerçek modelle (`ollama serve` ayakta olmalı; ~2 dakika sürer):

```powershell
python araclar/dogruluk_olc.py --bolum degerlendirme --istemci ollama --yanlislari-goster
```

Web'in katmanlı zincirini tek başına kural ve modelle karşılaştırmak
(~3 dakika):

```powershell
python araclar/web_dogruluk.py --istemci ollama
```

Maskelemenin doğruluğa bedelini ölçmek (T-1) — maskeli ve maskesiz kolu
aynı veriyle koşar:

```powershell
python araclar/dogruluk_olc.py --bolum degerlendirme --istemci ollama --maskeleme-bedeli
```

Bütçe limitleri web'de **Bütçe** sayfasından verilir. Kategori düzeltme ve
geri alma (Command kalıbı) **İşlemler** sayfasındadır; geçmiş diskte
kalıcıdır.

Testler:

```powershell
python -m pytest -q
```

## Klasör düzeni

```
src/finans_ajani/
├── alan/        iş kuralları — hiçbir katmanı tanımaz
├── uygulama/    portlar ve kullanım durumları
├── altyapi/     portların gerçeklemeleri (SQLite, CSV, PDF, LLM)
├── arayuz/      web ve dosya izleyici
└── kurulum/     bileşim kökü — bağımlılıkların birleştiği tek yer
araclar/         sentetik ekstre üreteci
tests/mimari/         bağımlılık kuralını zorlayan test
tests/sozlesme/       İKİ gerçeklemenin AYNI testten geçtiği yer (İster 1)
tests/idempotentlik/  "aynı ekstre iki kez işlenmez" kanıtı
tests/gizlilik/       maskelenmemiş veri modele ulaşmaz (İster 4)
tests/dogruluk/       ölçüm hattının kendisinin testleri
tests/ollama/         gerçek modelle isteğe bağlı koşu (model yoksa atlanır)
tests/butce/          bütçe kuralları ve raporun dürüstlüğü
tests/hat/            Observer ve Facade: adımların ayrı kaldığının kanıtı
```

> **Veri uyarısı.** Elde gerçek banka ekstresi yoktur; bütün ekstreler
> `araclar/ekstre_uret.py` tarafından sabit tohumla üretilir. Ayrıştırıcılar
> kendi ürettiğimiz biçimi okuduğu için doğruluk sonuçları gerçek veriye
> genellenemez. Ölçümün amacı mutlak doğruluğu ilan etmek değil, iki
> gerçeklemeyi aynı koşulda karşılaştıran bir yöntemi kurmaktır.
>
> Kendi hesaplarınız arasındaki transferlerin gider sayılmaması için
> IBAN'larınızı web'de **Ayarlar** sayfasına yazın.
>
> Altın kümedeki **kesik** bandı gerçek dekontların BİÇİMİNİ taklit eder
> (36 karaktere kırpılmış işyeri adı, ödeme yolu öneki); kişi adı, IBAN
> veya hesap bilgisi içermez. Dekontların kendisi `dekont_ornekleri/`
> altındadır ve `.gitignore` ile sürüm kontrolünün dışındadır.
