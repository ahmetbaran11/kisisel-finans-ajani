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

**Beş günün beşi de tamam.** Çalışan bir sistem, 12 tasarım kalıbı, 19 ADR,
C4 ve 4+1 belgeleri. **2307 test geçiyor** (Ollama testleri gerçek
modelle koşuyor; model inmemişse atlanır); `pyflakes` temiz; satır
kapsamı **%89** (iş kuralları katmanı %96, kullanım durumları %97).

**Sistemi görmek için tek komut** — geçici klasörde çalışır, sizin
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

Kararlar: Python 3.12 · yalnızca CLI · beş isterin beşi de · yerel LLM (Ollama)
· tamamen sentetik veri.

## Kişi profilleri

Birden çok kişiyi (ya da bütçeyi) ayrı ayrı izlemek için. Her profilin
**kendi veritabanı** vardır; biri diğerinin verisini göremez
([ADR-0018](docs/adr/0018-profil-izolasyonu.md)).

```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana profil olustur ahmet --klasor C:/ekstreler/ahmet
```

```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana analiz-et ahmet
```

`profil listele` · `profil goster <ad>` · `profil sil <ad> --onayla`
Diğer komutlar `--profil <ad>` bayrağını alır. Bayrak verilmezse
tekil kip çalışır (`veri/finans.db`).

`veri/profiller/` tamamen `.gitignore`'dadır.

## Belgeler

| Belge | İçerik |
|---|---|
| **[TESLIM.md](TESLIM.md)** | **İster → kanıt eşlemesi; yapılmayanlar** |
| [docs/adr/](docs/adr/README.md) | **19 ADR** (2'si red kaydı) |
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
$env:PYTHONPATH="src"; python araclar/ekstre_uret.py
```

```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana iceaktar veri/ornek/vakif_2026_03.csv --hesap ev
```

```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana siniflandir --dizilim hibrit --istemci sahte
```

Dizilim bir parametredir; use-case katmanı hangisinin takıldığını bilmez:

| `--dizilim` | zincir |
|---|---|
| `kural` | kural → varsayılan |
| `llm` | maskeleyen(llm) → varsayılan |
| `hibrit` | kural → maskeleyen(llm) → varsayılan |

`--istemci sahte` ağ gerektirmez. Gerçek model için `ollama serve` çalışır
durumdayken `--istemci ollama`.

İki sınıflandırıcıyı aynı etiketli veriyle karşılaştırmak (İster 4):

```powershell
python araclar/dogruluk_olc.py --bolum degerlendirme --yanlislari-goster
```

Gerçek modelle (`ollama serve` ayakta olmalı; ~2 dakika sürer):

```powershell
python araclar/dogruluk_olc.py --bolum degerlendirme --istemci ollama --yanlislari-goster
```

Maskelemenin doğruluğa bedelini ölçmek (T-1) — maskeli ve maskesiz kolu
aynı veriyle koşar:

```powershell
python araclar/dogruluk_olc.py --bolum degerlendirme --istemci ollama --maskeleme-bedeli
```

```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana listele --siniflandirilmamis
```

Dönem raporu ve bütçe durumu:

```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana rapor --donem 2026-03
```

Klasörü izle; yeni ekstre düşünce hat kendiliğinden çalışsın (Observer):

```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana izle veri/gelen
```

Bütçe kalemleri `veri/butce.json` dosyasındadır; limit değiştirmek kod
değişikliği değildir. Kapsam alanı sınıflandırma kurallarıyla **aynı**
Belirtim sözdizimini kullanır, örneğin "EGLENCE ama abonelikler hariç".

Kategori düzeltme ve geri alma (Command kalıbı; geçmiş diskte kalıcıdır):

```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana duzelt 8cc07a64 YEMEK
```

```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana geri-al
```

```powershell
python -m pytest -q
```

## Klasör düzeni

```
src/finans_ajani/
├── alan/        iş kuralları — hiçbir katmanı tanımaz
├── uygulama/    portlar ve kullanım durumları
├── altyapi/     portların gerçeklemeleri (SQLite, CSV, PDF, LLM)
├── arayuz/      CLI ve dosya izleyici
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
> `veri/profil.json` (kendi IBAN ve adınız) sürüm kontrolünde DEĞİLDİR;
> örneği `veri/ornek-profil.json`. Olmadan da çalışır, ama kendi
> hesaplarınız arasındaki transferler gider sayılır ve rapor bunu söyler.
>
> Altın kümedeki **kesik** bandı gerçek dekontların BİÇİMİNİ taklit eder
> (36 karaktere kırpılmış işyeri adı, ödeme yolu öneki); kişi adı, IBAN
> veya hesap bilgisi içermez. Dekontların kendisi `dekont_ornekleri/`
> altındadır ve `.gitignore` ile sürüm kontrolünün dışındadır.
