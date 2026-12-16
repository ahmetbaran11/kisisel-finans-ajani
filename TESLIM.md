# Teslim belgesi — Kişisel Finans Otomasyon Ajanı

**Ders:** Yazılım Tasarımı ve Mimarisi · **Öğrenci:** Ahmet Baran Uçar

Bu dosya, hocanın beş isterinin her birini **kodda ve testte nerede
karşılandığına** bağlar. Her satırdaki iddia çalıştırılabilir bir
komutla doğrulanabilir.

---

## Özet

| | |
|---|---|
| Kaynak kod | 6105 satır, 72 dosya |
| Test kodu | 3458 satır, 32 dosya |
| **Test sonucu** | **1872 geçiyor**, 112 atlanıyor (Ollama modeli inmemiş) |
| Statik denetim | `pyflakes` temiz |
| Harici bağımlılık | **Yok** (yalnızca standart kütüphane) |
| ADR sayısı | 17 (hocanın alt sınırı 4) |
| Tasarım kalıbı | 12 (hocanın istediği 4 dâhil) |

### Tek komutla doğrulama

```powershell
python -m pytest -q
```

```powershell
python -m pyflakes src araclar tests
```

---

## İster 1 — Mimari stil: Clean Architecture ve DIP

> *"Use-case katmanı tek sınıflandırıcı portuna bağlı; kural tabanlı ve
> LLM tabanlı aynı sözleşme testini geçer."*

| İddia | Kanıt |
|---|---|
| Katmanlar ayrı | `src/finans_ajani/{alan,uygulama,altyapi,arayuz,kurulum}` |
| Bağımlılık daima içe akıyor | `tests/mimari/test_bagimlilik_yonu.py` — AST ile import denetimi |
| Use-case gerçeklemeyi tanımıyor | `IslemleriSiniflandir` kaynağında "kural"/"LLM" kelimeleri **geçmiyor** |
| Tek port, çok gerçekleme | `uygulama/portlar/siniflandirici.py` (S1–S10) |
| **İkisi aynı testten geçiyor** | `tests/sozlesme/` — **1600 test**, Template Method ile |
| Dizilim çalışma anında seçilir | `--dizilim kural \| llm \| hibrit` |

**Diyagram:** [C3 bileşen](docs/c4/c3-bilesen.md) — bütün oklar portlara
gider, use-case'ten altyapıya doğrudan ok yoktur.

**Karar:** [ADR-0001](docs/adr/0001-mimari-stil.md),
[ADR-0003](docs/adr/0003-siniflandirici-portu.md)

**Göstermek için:**
```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana siniflandir --dizilim hibrit --istemci sahte
```
Çıktıdaki zincir adı sarma sırasını gösterir:
`zincir(kural-tabanli -> maskeleyen(llm(...)) -> varsayilan)`

---

## İster 2 — Tasarım kalıpları

> *"Repository, bütçe kuralları için Specification, kategori
> düzeltme/geri alma için Command, ekstre biçimleri için Adapter."*

| İstenen kalıp | Nerede | Test |
|---|---|---|
| **Repository** | `uygulama/portlar/islem_deposu.py` + `altyapi/depo/` | `tests/idempotentlik/` (13) |
| **Specification** | `alan/kurallar/belirtim.py` + `veri/butce.json` | `tests/butce/` (40) |
| **Command** | `uygulama/komutlar/` + `komut_gunlugu` tablosu | `tests/birim/test_komutlar.py` |
| **Adapter** | `altyapi/okuyucu/` — üç profil (CSV ×2, PDF) | `tests/birim/test_pdf_okuyucu.py` (25) |

Sekiz kalıp daha zorlamadan ortaya çıktı: Composite, Chain of
Responsibility, Decorator, State, Observer, Facade, Template Method,
Null Object. **Kalıp fişleri:** [docs/kaliplar/](docs/kaliplar/README.md)
— her fişte "hangi sorunu çözdü" satırı zorunlu.

**Göstermek için (Specification'ın kazancı):**
```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana butce
```
"Eğlence (abonelikler hariç)" kaleminin kapsamı JSON'da tanımlıdır; bu
kuralı değiştirmek **kod değişikliği değildir**.

---

## İster 3 — İşleme hattı ve idempotentlik

> *"Dosya izleme, içe aktarma, sınıflandırma, rapor adımları ayrı;
> içe aktarma idempotent."*

| İddia | Kanıt |
|---|---|
| Adımlar ayrı | İzleyici testleri veritabanına **hiç** dokunmaz; Facade testleri izleyiciyi **hiç** çalıştırmaz |
| İzleyici işlemciyi tanımıyor | `tests/hat/` → `test_izleyici_ajani_tanimaz` |
| Facade sıralar, birleştirmez | `uygulama/ajan.py` |
| **İçe aktarma idempotent** | `tests/idempotentlik/` — üç seviye ayrı ayrı |
| Yarım dosya okunmaz | Durulma mekanizması, `tests/hat/TestDurulma` |

**Üç seviye:** dosya SHA-256 → banka referans anahtarı → doğal anahtar +
ordinal. **Çok kümeli fark** sayesinde aynı gün aynı kafede içilen iki
kahve korunur, ama dosya tekrarı eklenmez.

**Ölçülen senaryolar:**

| Senaryo | Sonuç |
|---|---|
| Aynı dosya ikinci kez | `ATLANDI`, 0 eklendi |
| Aynı içerik, farklı ad | `ATLANDI`, 0 eklendi |
| Örtüşen dönem (Şubat-Mart) | 79 okundu, **32 eklendi**, 47 atlandı |
| Aynı işlemler, farklı banka biçimi | **0 eklendi** |
| Düzeltilmiş ekstre | `MUTABAKAT_GEREKLI`, fark −782,13 TL, satır silinmedi |
| İki gerçek kahve | **İkisi de korundu** (ordinal 1 ve 2) |

**Karar:** [ADR-0009](docs/adr/0009-idempotentlik.md),
[ADR-0011](docs/adr/0011-hat-ve-observer.md)

**Göstermek için:**
```powershell
$env:PYTHONPATH="src"; python -m finans_ajani.arayuz.cli.ana izle veri/gelen
```

İzlenen klasöre bir ekstre düştüğünde hat kendiliğinden çalışır ve her
adımı rapor eder:

```
  [GELDI] vakif_2026_03.csv (2780 bayt)
1 tur tarandı, 1 dosya işlendi.

Hat geçmişi:
  [+] vakif_2026_03.csv
      içe aktarma [vakif-csv]: okunan 47, eklenen 47, atlanan 0 (TAMAMLANDI)
      sınıflandırma: 47 aday → 45 karar, 2 karar yok
      kaynaklar: KURAL 45, VARSAYILAN 2
      rapor 2026-03: gider 17017,97 TRY, 2 bütçe aşıldı
        ! Eğlence (abonelikler hariç): 1799,61 TRY / 800,00 TRY
        ! Büyük harcamalar (500 TL üstü): 11153,72 TRY / 5000,00 TRY
```

Aynı dosya ikinci kez düşerse `atlanan`/`ATLANDI` satırı görünür ve
sınıflandırma hiç çalışmaz — idempotentliğin görünür kazancı.

---

## İster 4 — Kalite nitelikleri

> *"İki sınıflandırıcının doğruluğu etiketli veriyle karşılaştırılır;
> LLM'e giden veride kişisel bilgiler maskelenir."*

### 4a — Doğruluk ölçümü

66 elle etiketlenmiş işlem, beş zorluk bandı, **katmanlı** geliştirme/
değerlendirme ayrımı (23/43).

Değerlendirme bölümü (n=43), sahte istemciyle:

| Dizilim | Kapsam | İsabet | Doğruluk | Tesadüf |
|---|---|---|---|---|
| yalnız kural | 60% | **100%** | 72% | 5 |
| yalnız llm (sahte) | 51% | 91% | 56% | 4 |
| hibrit | **65%** | 93% | 70% | 4 |

**Tek bir "doğruluk" sayısı yanıltıcıdır.** Kural tabanlı cevap
verdiğinde hiç yanılmıyor ama işlemlerin %40'ına cevap vermiyor. Dört
ölçü birlikte okunmalı; `TESADÜFİ İSABET` sütunu, devredip `DIGER`
tutturarak kazanılan sahte doğruluğu ayırıyor.

```powershell
python araclar/dogruluk_olc.py --bolum degerlendirme --yanlislari-goster
```

**Karar:** [ADR-0012](docs/adr/0012-dogruluk-olcumu.md)

### 4b — Maskeleme

```
EFT GONDERIM TR33 0006 1005 1978 6457 8413 26 AYSE YILMAZ 0532 111 22 33
                                ↓
EFT GONDERIM <IBAN> <KISI> <TELEFON>
```

| İddia | Kanıt |
|---|---|
| Decorator yalnızca LLM halkasını sarar | Zincir adı: `maskeleyen(llm(...))` |
| **Fail-closed** | `tests/gizlilik/` — `CasusIstemci` ile `casus.istemler == []` |
| Maskeleme sonrası denetim | `_denetle_veya_patla()` |
| Rapor ham değer taşımaz | `MaskelemeRaporu` yalnızca sayı ve tür |
| Alan kapsamı elle değil | `dataclasses.fields` ile denetleniyor |
| **Depoya da kişisel veri girmez** | `tests/gizlilik/test_depoya_kisisel_veri_sizmaz.py` — git'in izleyeceği her dosyayı (PDF'ler dâhil) tarar |

**Karar:** [ADR-0010](docs/adr/0010-maskeleme.md)

---

## İster 5 — Dokümantasyon

> *"C4, 4+1 görünümleri, trade-off tablosu, en az 4 ADR."*

| İstenen | Nerede | Durum |
|---|---|---|
| **C4** | [docs/c4/](docs/c4/README.md) | C1, C2, C3 · C4 (Code) bilinçli dışarıda ([ADR-0016](docs/adr/0016-c4-kod-duzeyi.md)) |
| **4+1 görünümleri** | [docs/gorunumler/](docs/gorunumler/README.md) | Beşi de + durum diyagramları |
| **Trade-off tablosu** | [docs/trade-off.md](docs/trade-off.md) | 12 takas, her birinde bedel |
| **ADR (≥4)** | [docs/adr/](docs/adr/README.md) | **17** (6'sı tam metin, 2'si red kaydı) |
| Kalıp fişleri | [docs/kaliplar/](docs/kaliplar/README.md) | 12 kalıp |
| Sözlükçe | [docs/sozlukce.md](docs/sozlukce.md) | TR↔EN eşlemesi dâhil |

**Belgeler testle denetleniyor.** `tests/belgeler/` belgelerde adı geçen
dosya yollarının gerçekten var olduğunu ve C3 diyagramında use-case'ten
altyapıya doğrudan ok çizilmediğini doğrular. Bayat belge, belgesizlikten
kötüdür.

---

## Dürüstlük bölümü — neler yapılmadı

Bir teslim belgesinin en değerli kısmı budur.

**Gerçek LLM ile ölçüm yapılamadı.** `qwen2.5:7b` modelinin 4,7 GB'lık
indirmesi bağlantı hızı (≈600 KB/s) nedeniyle tamamlanamadı. Yukarıdaki
LLM sütunu **sahte istemciyle** üretildi; sahte istemci gerçek bir
modelin iki huyunu (her şeye cevap verme, güveni kendi uydurma) taklit
eder, ama gerçek dil anlayışı yoktur. `tests/ollama/` hazır bekliyor ve
model inince kendiliğinden koşar:

```powershell
ollama serve
```
```powershell
ollama pull qwen2.5:7b
```

**Maskelemenin doğruluk bedeli ölçülemedi.** Plan "ölçülecek,
varsayılmayacak" diyordu. Maskeli/maskesiz karşılaştırma gerçek model
olmadan anlamlı değil (T-1).

**Veri sentetiktir.** Elde gerçek banka *ekstresi* yok; ekstreler
`araclar/ekstre_uret.py` ile sabit tohumla üretiliyor. Ayrıştırıcılar
kendi ürettiğimiz biçimi okuduğu için doğruluk sonuçları gerçek veriye
genellenemez. Ölçümün amacı mutlak doğruluk ilan etmek değil, iki
gerçeklemeyi aynı koşulda karşılaştıran bir **yöntem** kurmaktır.

**Gerçek dekontlar kullanıldı ama teslim edilemez.** 10 gerçek banka
dekontu (Yapı Kredi, Garanti BBVA) incelendi ve dört mimari bulguya yol
açtı ([docs/calisma-notlari/07-gercek-dekont-bulgulari.md](docs/calisma-notlari/07-gercek-dekont-bulgulari.md)).
Dosyaların kendisi TCKN, IBAN ve ev adresi içerdiği için `.gitignore`
ile sürüm kontrolü dışındadır. Bulgulara yalnızca **biçim** bilgisi
girmiştir.

**Kendi hesabına transfer ayıklaması kullanıcı girdisi bekliyor.**
Mekanizma hazır (`veri/ornek-profil.json`), ama kendi IBAN bilgisi
olmadan çalışmaz. Profil yoksa rapor bunu **söylüyor**; sessizce sıfır
varsaymıyor.

**Eşzamanlılık kapsam dışı.** Tek kullanıcı, tek süreç varsayıldı. İki
içe aktarmanın aynı anda koşması desteklenmiyor; `UNIQUE` kısıtları
veritabanı düzeyinde son savunma olarak duruyor.

**Taranmış PDF okunamaz.** Metin katmanı olmayan görüntü-PDF'ler
reddedilir; OCR kapsam dışıdır. Okuyucu bunu "bozuk dosya" diye değil
"bu biçim bende yok" diye bildirir.

---

## Geliştirme sırasında yakalanan gerçek hatalar

Bunlar testlerin ne işe yaradığının kanıtı.

| Hata | Nasıl yakalandı | Sonuç |
|---|---|---|
| **Türkçe I/İ tuzağı:** banka "MIGROS" yazıyor, kural `migros` arıyor | Sınıflandırma 47'de 30'da kalıyordu | `katla()` eklendi, 45'e çıktı; anahtar sürümü 1→2 |
| **CLI altyapıyı import ediyor** (iki kez) | `tests/mimari/` | Bileşim köküne taşındı |
| **`kanal = EFT` bütün kategorileri eziyordu** | Geliştirme bölümü ölçümü | Öncelik 80→45; ilke [ADR-0017](docs/adr/0017-varsayilan-yanliligi.md) ile teste bağlandı |
| **Sahte LLM her işleme "YEMEK" diyordu** | Doğruluk %15 çıktı | İstemin tamamı yerine yalnızca açıklama satırı okunuyor |
| **Altın küme ayrımı sıraya göreydi** | Geliştirme kümesinde zor bant yoktu | Katmanlı ayrıma geçildi |
| **`TutarAraliginda` sessizce 0,00 TL döndürüyordu** | Bütçe raporu gözle incelendi | `Islem.tutar_kurus` eklendi; yaprak artık zorunlu alan eksikse **hata atıyor** |
| **PDF üretecinde sütunlar başlıkla uyuşmuyordu** | 31 gider kaydı "gelir" çıktı | Başlık ve satırlar tek sütun sabitinden üretiliyor |
| **Facade karantinayı başarılı sayıyordu** | `tests/hat/` | İçe aktarmanın kendi başarı tanımı kullanılıyor |
| **Ollama testleri sunucu açılınca patlıyordu** | `ollama serve` sonrası | "Sunucu kapalı" ile "model inmemiş" ayrı teşhis |
| **Hat, işlediği ayı değil bugünü raporluyordu** | Belgedeki komutlar tek tek çalıştırıldı | Mart ekstresi Aralık raporu basıyordu: hep "0,00 TL". `IceAktarmaSonucu` artık dönemi taşıyor |
| **`HatGecmisi` toplanıyor ama hiç gösterilmiyordu** | ADR-0011'in "hafifletir" iddiası sınandı | `izle` artık her dosyanın hattan geçişini yazıyor |
| **Belgelerdeki satır sayıları bayattı** | Sayılar yeniden sayıldı | 5103→6105 kaynak, 2579→3458 test satırı |
| **İzlenen klasör sürüm kontrolüne dâhildi** | Depoya girecek dosyalar tarandı | Belgeler "ekstreni `veri/gelen/`'e bırak" diyor; gerçek ekstre commit'lenebilirdi. `.gitignore` düzeltildi ve `tests/gizlilik/test_depoya_kisisel_veri_sizmaz.py` ile teste bağlandı |

---

## Dosya haritası

```
PROJE-PLANI.md        5 günlük plan, mimari kararların gerekçesi
README.md             kurulum ve çalıştırma
TESLIM.md             bu dosya
docs/adr/             17 mimari karar kaydı
docs/c4/              C1, C2, C3 + Structurizr DSL + PlantUML kaynakları
docs/gorunumler/      4+1 görünümleri + durum diyagramları
docs/kaliplar/        12 kalıp fişi
docs/sozlukce.md      TR↔EN terim eşlemesi
docs/trade-off.md     12 takas ve bedelleri
docs/calisma-notlari/ tasarım taslakları, denetim raporları, dekont bulguları
src/finans_ajani/     kaynak kod (4 katman + bileşim kökü)
tests/                9 klasör, her ister için ayrı
araclar/              sentetik veri üreteçleri, doğruluk ölçer
veri/                 kurallar.json, butce.json, altin_kume.csv, örnek ekstreler
```
