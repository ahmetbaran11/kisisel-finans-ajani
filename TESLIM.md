# Teslim belgesi — Kişisel Finans Otomasyon Ajanı

**Ders:** Yazılım Tasarımı ve Mimarisi · **Öğrenci:** Ahmet Baran Uçar

Bu dosya, hocanın beş isterinin her birini **kodda ve testte nerede
karşılandığına** bağlar. Her satırdaki iddia çalıştırılabilir bir
komutla doğrulanabilir.

---

## Özet

| | |
|---|---|
| Kaynak kod | 9897 satır, 99 dosya |
| Test kodu | 6791 satır, 55 dosya |
| **Test sonucu** | **2700 geçiyor**, 18 atlanıyor, 1 bilinen kusur (xfail) — Ollama testleri gerçek `qwen2.5:7b` ile koştu; sunucu ya da model yoksa o 96 test kendiliğinden atlanır |
| Statik denetim | `pyflakes` temiz |
| Test kapsamı | **%92** satır kapsamı (4833 satırın 372'si test edilmiyor) — ayrıntı aşağıda |
| Harici bağımlılık | **Yok** (yalnızca standart kütüphane) |
| ADR sayısı | 24 (hocanın alt sınırı 4) |
| Tasarım kalıbı | 12 (hocanın istediği 4 dâhil) |

### İster → kanıt haritası

Her isterin karşısında **kodun, testin ve kararın** nerede olduğu. Aşağıdaki
yolların hepsi `tests/belgeler` tarafından denetlenir: var olmayan bir dosyaya
atıf verilirse süit kırılır.

| Hocanın isteri | Kod | Testi | Kararı |
|---|---|---|---|
| **1** — Clean Architecture, tek port, iki gerçekleme aynı sözleşmeyi geçer | `src/finans_ajani/uygulama/portlar/siniflandirici.py` | `tests/sozlesme/sozlesme_temeli.py` (S1-S10) · `tests/mimari/test_bagimlilik_yonu.py` | ADR-0001, ADR-0003 |
| **2** — Repository, Specification, Command, Adapter | `src/finans_ajani/altyapi/depo/` · `src/finans_ajani/uygulama/komutlar/kategori_duzelt.py` · `src/finans_ajani/altyapi/okuyucu/` | `tests/birim/test_komutlar.py` · `tests/birim/test_pdf_okuyucu.py` | ADR-0005 - ADR-0008 · `docs/kaliplar/README.md` |
| **3** — Ayrı hat aşamaları, idempotent içe aktarma | `src/finans_ajani/uygulama/kullanim_durumlari/ekstreyi_ice_aktar.py` · `src/finans_ajani/arayuz/izleyici/klasor_izleyici.py` | `tests/idempotentlik/` | ADR-0009, ADR-0011 |
| **4** — Doğruluk karşılaştırması, maskeleme | `araclar/dogruluk_olc.py` · `veri/altin_kume.csv` · `src/finans_ajani/altyapi/gizlilik/desen_maskeleyici.py` | `tests/dogruluk/` · `tests/gizlilik/` | ADR-0010, ADR-0012, ADR-0017 |
| **5** — C4, 4+1, trade-off, en az 4 ADR | — | `tests/belgeler/` | `docs/c4/` · `docs/gorunumler/` · `docs/trade-off.md` · `docs/adr/` (24 ADR) |

Her isterin ayrıntısı aşağıdaki kendi bölümündedir.

### Dersin teslim maddeleri

Yukarıdaki beş ister projenin kendi isterleridir. Bunların yanında dersin
**bütün projeler için** istediği teslim maddeleri var; karşılıkları:

| Teslim maddesi | Karşılığı |
|---|---|
| En az 2 ister uygulanmalı | **Beşi de** uygulandı — yukarıdaki tablo |
| Kullanım durumu (use-case) diyagramı | [docs/gorunumler/05-senaryolar.md](docs/gorunumler/05-senaryolar.md) |
| Sınıf diyagramı | [docs/gorunumler/01-mantiksal.md](docs/gorunumler/01-mantiksal.md) |
| Ana senaryo için sıra (sequence) diyagramı | [docs/gorunumler/03-surec.md](docs/gorunumler/03-surec.md) |
| **Akış diyagramı** | [docs/gorunumler/07-akis.md](docs/gorunumler/07-akis.md) — içe aktarma, zincir, maskeleme |
| Diğer UML diyagramları | Durum (davranışsal + protokol): [06-durum.md](docs/gorunumler/06-durum.md) · Bileşen: [docs/c4/c3-bilesen.md](docs/c4/c3-bilesen.md) · Yerleşim: [04-fiziksel.md](docs/gorunumler/04-fiziksel.md) |
| 5 dakikalık demo — yazılım çalışır halde | `python araclar/demo.py` — dokuz adım; veritabanı geçici klasörde, rapor PDF'i `ciktilar/` altında kalır |
| *(ayrıca)* Demo planı | [docs/teslim/demo-plani.md](docs/teslim/demo-plani.md) — 5 dk canlı demo + 15 dk video |
| 2–3 slaytlık sunum dosyası | [docs/teslim/demo-sunumu.html](docs/teslim/demo-sunumu.html) · `demo-sunumu.pdf` (3 slayt) |
| *(ayrıca)* Geniş sunum | [docs/teslim/sunum.html](docs/teslim/sunum.html) — 17 slayt, mimari savunma için |
| *(ayrıca)* Kullanım kılavuzu | [docs/teslim/kilavuz.html](docs/teslim/kilavuz.html) — 12 bölüm |
| *(ayrıca)* Prova videosu | `python araclar/video_rehber.py` → `ciktilar/rehber-video.mp4` — anlatım metninden üretilen, Türkçe altyazılı ve **Türkçe seslendirmeli** (Windows/Tolga) prova videosu, 12 dakika; makine sesi olduğu için teslim için değil |
| *(ayrıca)* Video telemetni | `python araclar/telemetin.py` → [docs/teslim/telemetin.html](docs/teslim/telemetin.html) — anlatım metninden üretilir; sayaç, süre bütçesi ve ekran şeridiyle kayıt için |
| *(ayrıca)* Tam puan planı | [docs/teslim/tam-puan-plani.html](docs/teslim/tam-puan-plani.html) · `tam-puan-plani.pdf` — sunum ve video için adım adım yapılacaklar, hazır cevaplar |
| *(ayrıca)* Web arayüzü | `python web.py` — kayıt, giriş, ekstre yükleme, pano, rapor · [diyagramları](docs/gorunumler/08-web.md) |

Diyagramların tamamı SVG olarak da depoda: `docs/c4/gorseller/` ve
`docs/gorunumler/gorseller/`. Üreten araç `araclar/diyagram_bas.py`.

**Belgeler PDF olarak da basıldı.** Markdown'ın bir dosya görüntüleyicide nasıl görüneceği bilgisayardan bilgisayara değişir; PDF'te değişmez. İki PDF var:

| PDF | İçindekiler |
|---|---|
| `docs/teslim/diyagramlar.pdf` | C4 ve 4+1 belgeleri, 17 diyagram görseliyle — 36 sayfa |
| `docs/teslim/kararlar.pdf` | Takas tablosu, 12 kalıp (11 fiş — Specification ile Composite birlikte çalıştıkları için tek fişte), 24 ADR, sözlükçe — 52 sayfa |

Üreten araç `araclar/belge_pdf.py`; çeviricisinin kendi testleri `tests/birim/test_belge_cevirici.py` içinde.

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
| **İkisi aynı testten geçiyor** | `tests/sozlesme/` — **1796 test**, Template Method ile |
| Dizilim çalışma anında seçilir | `kural`, `llm`, `hibrit` — `araclar/demo.py` adım 5 |

**Diyagram:** [C3 bileşen](docs/c4/c3-bilesen.md) — bütün oklar portlara
gider, use-case'ten altyapıya doğrudan ok yoktur.

**Karar:** [ADR-0001](docs/adr/0001-mimari-stil.md),
[ADR-0003](docs/adr/0003-siniflandirici-portu.md)

**Göstermek için:**
```powershell
python araclar/demo.py
```
Dördüncü ve beşinci adımdaki zincir adı sarma sırasını gösterir:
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
python araclar/demo.py
```
Yedinci adımdaki raporda bütçe satırları görünür. "Eğlence (abonelikler hariç)" kaleminin kapsamı JSON'da tanımlıdır; bu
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
| **İçe aktarma idempotent** | `tests/idempotentlik/` — üç seviye ayrı ayrı; dördüncüsü `tests/web/test_mukerrer.py` |
| Yarım dosya okunmaz | Durulma mekanizması, `tests/hat/TestDurulma` |

**Dört seviye:** dosya SHA-256 → banka referans anahtarı → doğal anahtar +
ordinal → başka hesaptaki aynı ekstre. **Çok kümeli fark** sayesinde aynı gün aynı kafede içilen iki
kahve korunur, ama dosya tekrarı eklenmez.

**Ölçülen senaryolar:**

| Senaryo | Sonuç |
|---|---|
| Aynı dosya ikinci kez | `ATLANDI`, 0 eklendi |
| Aynı içerik, farklı ad | `ATLANDI`, 0 eklendi |
| Örtüşen dönem (Şubat-Mart) | 79 okundu, **32 eklendi**, 47 atlandı |
| Aynı işlemler, farklı banka biçimi | **0 eklendi** |
| Düzeltilmiş ekstre | `MUTABAKAT_GEREKLI`, fark −782,13 TL, satır silinmedi |
| Aynı ekstre, başka hesap adı | **0 eklendi**, kullanıcıya bildirildi |
| İki gerçek kahve | **İkisi de korundu** (ordinal 1 ve 2) |

**Karar:** [ADR-0009](docs/adr/0009-idempotentlik.md),
[ADR-0023](docs/adr/0023-ekstre-duzeyinde-mukerrer.md),
[ADR-0011](docs/adr/0011-hat-ve-observer.md),
[ADR-0024](docs/adr/0024-komut-satirinin-kaldirilmasi.md)

**Göstermek için:**
```powershell
python web.py --izle C:/ekstreler --kullanici ahmet
```

(`ahmet`, web'de kayıtlı kullanıcı adıdır.) Klasöre bir ekstre bırakıldığında
belge kendiliğinden **Belgelerim** listesine düşer; ilerleme penceresi,
sınıflandırma ve pano elle yüklemedekiyle aynıdır
(`tests/web/test_klasorden.py`).

Aynı dosya ikinci kez düşerse yeniden işlenmez ve sınıflandırma hiç
çalışmaz — idempotentliğin görünür kazancı.

---

## İster 4 — Kalite nitelikleri

> *"İki sınıflandırıcının doğruluğu etiketli veriyle karşılaştırılır;
> LLM'e giden veride kişisel bilgiler maskelenir."*

### 4a — Doğruluk ölçümü

66 elle etiketlenmiş işlem, beş zorluk bandı, **katmanlı** geliştirme/
değerlendirme ayrımı (23/43).

Değerlendirme bölümü (n=43), **gerçek model** (`qwen2.5:7b`, Ollama):

| Dizilim | Kapsam | İsabet | Doğruluk | Tesadüf | Süre |
|---|---|---|---|---|---|
| yalnız kural | 60% | **100%** | 72% | 5 | 0,01 s |
| yalnız llm | **100%** | 65% | 65% | 0 | 127,8 s |
| **hibrit** | **100%** | 79% | **79%** | 0 | 50,7 s |

**Web'in katmanlı zinciri ayrı bir kümede ölçüldü.** Kurallar yazıldıktan
sonra hiç değiştirilmeyen 46 uydurma satır
(`python araclar/web_dogruluk.py --istemci ollama`):

| Dizilim (n=46) | Kapsam | İsabet | Doğruluk |
|---|---|---|---|
| yalnız kural (`kurallar.json`) | 30% | 86% | 43% |
| yalnız model | 100% | 59% | 59% |
| web zinciri, model kapalı | 76% | 100% | 83% |
| **web zinciri, model açık** | **100%** | **93%** | **93%** |

Satırları da kuralları da proje yazarı yazdı; gerçek ekstrede sonuç daha
düşük çıkabilir ([ADR-0022](docs/adr/0022-kendiliginden-siniflandirma.md)).

Yukarıdaki 43 satırlık kümenin bant kırılımı:

| Dizilim | kolay | kural-kör | ikisi-kör | tuzak | kesik |
|---|---|---|---|---|---|
| yalnız kural | 16/16 | 3/10 | 3/8 | **5/5** | 4/4 |
| yalnız llm | 14/16 | 6/10 | 5/8 | 2/5 | 1/4 |
| hibrit | 16/16 | 6/10 | 6/8 | 2/5 | 4/4 |

**Hibrit kazanıyor:** kuralın kesinliğini (kolay bant 16/16) LLM'in
kapsamıyla (kural-kör bant 3/10 → 6/10) birleştiriyor. Kapsam %60'tan
%100'e çıkarken doğruluk %72'den %79'a yükseliyor.

**Ama bu farkın büyüklüğüne güvenilmemeli.** n=43'te 7 puan ≈ **3
işlem** demektir; bu örneklemde üç işlemlik oynama gürültü sayılır.
Veriden okunabilecek güvenilir sonuç fark*ın yönü* değil, **kapsam**
farkıdır: %60 → %100, yani 17 işlem. Kapsam sayma işidir, tahmin değil.
Doğruluk sıralamasını iddia etmek için birkaç yüz satırlık ve gerçek
veriden gelen bir küme gerekir.

### Tuzak bandı: ölçümün kendi tezini doğruladığı yer

Kural tabanlı tuzak bandında **5/5** görünüyor, hibrit **2/5**. LLM
eklemek bu bantta *zarar* vermiş gibi duruyor. Gerçek şu:

Tuzak bandının doğru cevabı `DIGER`'dir — boş açıklama, `XXXXXXXX`,
"MARKET ALISVERISI **IADE**" (iade, harcama değil). Kural bunların
hepsinde **devrediyor**; `VARSAYILAN` halkası `DIGER` döndürüyor ve
tesadüfen tutturuyor. `TESADÜF` sütunu bunu zaten söylüyor: kuralın
5 tesadüfi isabeti var, hibritin 0.

LLM ise gerçekten cevap veriyor ve yanılıyor: boş açıklamaya `YEMEK`,
`XXXXXXXX`'e `TRANSFER`, iadeye `MARKET`.

Yani kuralın tuzak bandındaki "%100"ü **şanstır**. Tek bir doğruluk
sayısına bakılsaydı bu görülmezdi — dört ölçüyü birlikte raporlama
kararının ([ADR-0012](docs/adr/0012-dogruluk-olcumu.md)) somut kazancı
budur.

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

### T-1 ölçüldü: maskelemenin doğruluk bedeli

Plan "ölçülecek, varsayılmayacak" diyordu. Ölçüldü:

| Kol | Kapsam | İsabet | Doğruluk |
|---|---|---|---|
| llm — maskeli | 100% | 65% | 65% |
| llm — MASKESİZ | 100% | 65% | 65% |

Bant kırılımları da birebir aynı. **Ölçülen bedel: 0 puan.**

**Bu sonucun sınırı.** Altın kümenin 43 satırından maskelemenin metnini
değiştirdiği satır sayısı **2**: `EFT GONDERIM TR33…` ve
`HAVALE MEHMET DEMIR`. Diğer 41 satırda maskelenecek bir şey yok, yani
onlarda iki kol zaten aynı girdiyi görüyor. Dürüst okuma şudur:
*maskelemenin gerçekten devreye girdiği iki satırda modelin cevabı
değişmedi.* "Maskelemenin hiçbir bedeli yoktur" demek bu veriyle
desteklenmez; bunu söylemek için IBAN ve kişi adı taşıyan satırların
ağırlıklı olduğu bir küme gerekir.

```powershell
python araclar/dogruluk_olc.py --bolum degerlendirme --istemci ollama --maskeleme-bedeli
```

**Karar:** [ADR-0010](docs/adr/0010-maskeleme.md)

---

### 4c — Test kapsamı

Doğruluk ölçülüyordu ama testlerin kodun ne kadarına dokunduğu hiç
ölçülmemişti. `coverage` ile ölçüldü (pytest ve pyflakes gibi bir
**geliştirme** aracı; ADR-0002 yalnızca çalışan sistemi bağlar):

```powershell
python -m coverage run --source=src -m pytest --ignore=tests/ollama -q
python -m coverage report
```

**Toplam: %92** (4833 satır, 372'si kapsanmıyor).

Asıl söyleyici olan toplam değil, KATMAN DAĞILIMI:

| Katman | Satır | Kapsam |
|---|---|---|
| `uygulama/` — kullanım durumları, portlar | 997 | **%97** |
| `kurulum/` — bileşim kökü | 248 | **%99** |
| `alan/` — iş kuralları, değer nesneleri | 641 | **%96** |
| `arayuz/` — web, izleyici | 814 | %93 |
| `altyapi/` — okuyucular, depo, LLM, PDF | 2133 | %88 |

Dağılımın yönü Clean Architecture'ın beklediği yöndür: **içerisi
dışarıdan daha iyi sınanır.** İş kuralları saf ve bağımlılıksız olduğu için kolay
sınanır; dış halka dosya biçimi, ağ ve tarayıcı gibi sınanması pahalı
şeylere dokunur. Bu bir savunma değil, ölçülen olgunun mimariyle
uyuştuğunun kaydıdır.

**En düşük iki dosya ve nedenleri:**

| Dosya | Kapsam | Neden |
|---|---|---|
| `altyapi/okuyucu/pdf_dusuk_seviye.py` | %71 | Elde yazılan PDF ayrıştırıcı. PDF'in pek çok kodlama/sıkıştırma dalı var; sınanan, gerçek dekontlarda görülenler. Görülmemiş dallar sentetik veriyle sınanabilirdi ama o test, gerçeği değil kendi kurgusunu doğrulardı |
| `altyapi/llm/ollama_istemcisi.py` | %40 | Bu ölçüm `--ignore=tests/ollama` ile alındı; o 96 test dahil edildiğinde rakam yükselir. Ollama'lı tam ölçüm çok uzun sürdüğü için ayrı koşulmadı ve **buradaki sayı olduğu gibi bırakıldı** — düzeltilmiş gibi göstermek yanlış olurdu |

## Ek — Komut satırının kaldırılması (ADR-0024)

Program önce komut satırıyla yazıldı, web sonradan eklendi. Web bütün işi
görmeye başlayınca komut satırı ve ona özgü kişi profilleri söküldü.

| Soru | Cevap |
|---|---|
| Çekirdekte ne değişti? | `alan/` ve `uygulama/` davranışı **değişmedi** |
| Dosya izleme isteri ne oldu? | İzleyici web'e bağlandı; `KlasorIzleyici` aynı kaldı, yalnızca yeni bir dinleyici yazıldı |
| Kişi ayrımı ne oldu? | Kişi başına ayrı veritabanı sürüyor, artık parolalı web kullanıcısıyla (ADR-0021) |
| Bedeli | Terminalden tek adım koşturulamıyor |

Bir sunum adaptörünün sökülüp çekirdeğin yerinde kalması, katman ayrımının
kâğıt üzerinde olmadığını gösterir.

---

## Ek — Rapor PDF çıktısı (ADR-0019)

Web'deki **Rapor Oluştur** düğmesi dönem raporunu PDF olarak verir. Bu ek,
mimari testinin kâğıt üzerinde kalmadığının kanıtı olduğu için burada
anlatılıyor.

**Önce yanlışı yazıldı.** İlk gerçeklemede (o zamanki) CLI, PDF yazıcıyı
doğrudan import etti. `tests/mimari` bunu reddetti:

```
CLI: arayuz -> altyapi (finans_ajani.altyapi.yazici.pdf_yazici)
```

Kural şudur: `arayuz` katmanı `altyapi`'yı tanıyamaz, yalnızca bileşim
kökü tanır. Testi gevşetmek yerine tasarım düzeltildi — `RaporYazari`
portu (sözleşmesi **Y1-Y3**) eklendi, gerçeklemeyi bileşim kökü takıyor.
Sınıflandırıcı portuyla aynı desen; sözleşme testi de aynı biçimde
yazıldı (`tests/sozlesme/test_rapor_yazari_sozlesmesi.py`).

**Üç ölçülmüş karar.**

| Soru | Karar | Neden |
|---|---|---|
| PDF nasıl üretilsin? | Elde, stdlib ile | reportlab çalışma zamanı bağımlılığı olurdu (ADR-0002); çıktı 2,7 KB |
| Hangi yazı tipi? | Courier (eşaralıklı) | Rapor sütunları boşlukla hizalı, `[####....]` çubukları var; orantılı yazı tipi tabloyu eğriyor |
| Türkçe harfler? | cp1254 + 6 glif `/Differences` | WinAnsi'de `ğ ı ş İ Ğ Ş` yok |

**Bilinen sınır, ölçülerek yazıldı.** Yazı tipi gömülmediği için `ğ`/`Ğ`
gliflerinin çizilmesi görüntüleyiciye kalıyor:

| Çizici | `ı İ ş Ş ü Ü ö Ö ç Ç` | `ğ Ğ` |
|---|---|---|
| Chromium (Edge/Chrome) | çiziliyor | **çiziliyor** |
| İkinci çizici (denenen) | çiziliyor | **boş** |

Metin katmanı her iki durumda da doğru: kopyalama ve arama `Eğlence`
verir. Gömme, her rapora ~400 KB ve bir lisans sorusu eklerdi; 2,7 KB'lik
bir çıktı için orantısız bulundu. Karar ADR-0019'da, yeniden
değerlendirme koşuluyla birlikte yazılı.

## İster 5 — Dokümantasyon

> *"C4, 4+1 görünümleri, trade-off tablosu, en az 4 ADR."*

| İstenen | Nerede | Durum |
|---|---|---|
| **C4** | [docs/c4/](docs/c4/README.md) | C1, C2, C3 · C4 (Code) bilinçli dışarıda ([ADR-0016](docs/adr/0016-c4-kod-duzeyi.md)) |
| **4+1 görünümleri** | [docs/gorunumler/](docs/gorunumler/README.md) | Beşi de + durum diyagramları |
| **Trade-off tablosu** | [docs/trade-off.md](docs/trade-off.md) | 13 takas, her birinde bedel |
| **ADR (≥4)** | [docs/adr/](docs/adr/README.md) | **24 ADR** — hepsi Bağlam / Karar / Sonuçlar yapısında, 2'si red kaydı (ADR-0013, ADR-0014) |
| Kalıp fişleri | [docs/kaliplar/](docs/kaliplar/README.md) | 12 kalıp |
| Sözlükçe | [docs/sozlukce.md](docs/sozlukce.md) | TR↔EN eşlemesi dâhil |

**Belgeler testle denetleniyor.** `tests/belgeler/` belgelerde adı geçen
dosya yollarının gerçekten var olduğunu ve C3 diyagramında use-case'ten
altyapıya doğrudan ok çizilmediğini doğrular. Bayat belge, belgesizlikten
kötüdür.

---

## Dürüstlük bölümü — neler yapılmadı

Bir teslim belgesinin en değerli kısmı budur.

**Model bir "kolay" işyerini tanımıyor.** `qwen2.5:7b`,
`MIGROS MMM ALISVERIS` için `GIYIM` diyor. Bu bir sistem kusuru değil:
sözleşme sağlanıyor (kapalı sözlük, kaynak damgası, güven aralığı),
yalnızca cevap yanlış. Bilgi süitte `xfail` olarak **tutuluyor**;
silinseydi kaybolurdu. Model değişip doğru cevap verirse `xpass` ile
haber verir.

**Ölçüm aracı bir süre sessizce yanlış ölçtü.** `--model` varsayılanı
`llama3.2` olarak sabitlenmişti; bileşim kökü `qwen2.5:7b`'ye geçince
araç inmemiş bir modeli istemeye devam etti ve her işlem `VARSAYILAN`'a
düştü. Tablo LLM'i **%0 kapsamla** gösterdi — yani araç "ölçemedim"
demedi, yanlış ölçtü. Sabit artık bileşim kökünden okunuyor. Aynı hata
daha önce komut satırı kodunda iki kez yakalanmıştı; üçüncüsü buydu.

**Ollama testleri süiti yavaşlatıyor.** Model inikken `tests/ollama/`
yaklaşık 6,5 dakika sürüyor (96 test, her biri gerçek çıkarım). Model
yoksa kendiliğinden atlanır. Hızlı koşu için: `pytest --ignore=tests/ollama`.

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
Kullanıcı kendi IBAN'larını web'de **Ayarlar** sayfasına yazmazsa hesapları
arasındaki transferler gider sayılabilir.

**Kişi adı ancak banka onu ayrı bir alanda verirse maskelenir.** IBAN, TC
kimlik, kart ve telefon desenle her yerde bulunur; kişi adının deseni
yoktur. Yalnızca açıklama metninde geçen bir ad modele gidebilir. Model
aynı bilgisayarda çalıştığı için veri dışarı çıkmaz, ama maskeleme bu
noktada eksiktir.

**Web arayüzü yerel kullanım içindir.** `wsgiref` üretim sunucusu değildir,
trafik şifresiz HTTP'dir ve finans verisi diskte şifreli durmaz. Ön yüzün
JavaScript'i otomatik testle değil, tarayıcıda elle denendi
([ADR-0020](docs/adr/0020-web-arayuzu.md), [ADR-0021](docs/adr/0021-kimlik-ve-kullanici-veritabani.md),
[ADR-0022](docs/adr/0022-kendiliginden-siniflandirma.md)).

**Eşzamanlı içe aktarma yok.** Web sunucusu belgeleri tek işçiyle sırayla
işler. Aynı veritabanına iki ayrı sürecin yazması desteklenmiyor; `UNIQUE` kısıtları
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
| **CLI altyapıyı import ediyor** (iki kez) | `tests/mimari/` | Bileşim köküne taşındı (CLI sonradan kaldırıldı, ADR-0024) |
| **`kanal = EFT` bütün kategorileri eziyordu** | Geliştirme bölümü ölçümü | Öncelik 80→45; ilke [ADR-0017](docs/adr/0017-varsayilan-yanliligi.md) ile teste bağlandı |
| **Sahte LLM her işleme "YEMEK" diyordu** | Doğruluk %15 çıktı | İstemin tamamı yerine yalnızca açıklama satırı okunuyor |
| **Altın küme ayrımı sıraya göreydi** | Geliştirme kümesinde zor bant yoktu | Katmanlı ayrıma geçildi |
| **`TutarAraliginda` sessizce 0,00 TL döndürüyordu** | Bütçe raporu gözle incelendi | `Islem.tutar_kurus` eklendi; yaprak artık zorunlu alan eksikse **hata atıyor** |
| **PDF üretecinde sütunlar başlıkla uyuşmuyordu** | 31 gider kaydı "gelir" çıktı | Başlık ve satırlar tek sütun sabitinden üretiliyor |
| **Facade karantinayı başarılı sayıyordu** | `tests/hat/` | İçe aktarmanın kendi başarı tanımı kullanılıyor |
| **Ollama testleri sunucu açılınca patlıyordu** | `ollama serve` sonrası | "Sunucu kapalı" ile "model inmemiş" ayrı teşhis |
| **Hat, işlediği ayı değil bugünü raporluyordu** | Belgedeki komutlar tek tek çalıştırıldı | Mart ekstresi Aralık raporu basıyordu: hep "0,00 TL". `IceAktarmaSonucu` artık dönemi taşıyor |
| **`HatGecmisi` toplanıyor ama hiç gösterilmiyordu** | ADR-0011'in "hafifletir" iddiası sınandı | Geçmiş kullanıcıya gösterilir oldu; bugün web'deki ilerleme penceresi bu işi görüyor |
| **Belgelerdeki satır sayıları bayattı** | Sayılar yeniden sayıldı | 5103→6105 kaynak, 2579→3458 test satırı |
| **İzlenen klasör sürüm kontrolüne dâhildi** | Depoya girecek dosyalar tarandı | Belgeler "ekstreni `veri/gelen/`'e bırak" diyor; gerçek ekstre commit'lenebilirdi. `.gitignore` düzeltildi ve `tests/gizlilik/test_depoya_kisisel_veri_sizmaz.py` ile teste bağlandı |
| **Eklediğim sözleşme testi Ollama'sız patlıyordu** | Sunucu kapalıyken tam süit koşuldu | `test_gercek_model_SOZLESMEYI_saglar`'a `@ollama_gerekir` koymayı unutmuşum: diğer 95 test atlanırken o patlıyordu. Bir testin ortamı yokken atlanmak yerine kırılması, süiti taşınmaz yapar |
| **README'de ADR sayısı bir eksik kalmıştı** | ADR dosyaları sayıldı | ADR-0018 eklenince README güncellenmemiş. Bayat sayı sınıfının **dördüncü** tekrarı olduğu için `TestBelgeSayilariGuncel` eklendi: ADR sayısını ve kalıp fişi sayısını artık denetim tutuyor |
| **"12 kalıp fişi" yanlıştı** | Fişler sayıldı | 11 fiş var; 3. fiş (Specification + Composite) iki kalıbı birden anlatıyor. Kalıp sayısı 12 doğru, fiş sayısı değildi — belge artık ikisini ayırıyor |
| **Ölçüm aracı sessizce YANLIŞ ölçtü** | Gerçek model inince tablo LLM'i %0 kapsamla gösterdi | `--model` varsayılanı `llama3.2`'de donmuştu; araç inmemiş modeli isteyip her işlemi `VARSAYILAN`'a düşürdü. Sabit bileşim kökünden okunuyor. Bir aracın "ölçemedim" demek yerine yanlış sayı üretmesi en tehlikeli kusur sınıfıdır |
| **Belge sayı denetimi alt küme koşusunda yanlış patlıyordu** | `--ignore=tests/ollama` ile koşuldu | Guard yalnızca test sayısına bakıyordu; 2000+ test toplanınca "tam koşu" sanıyordu. Artık toplamayı daraltan argümanlara da bakıyor |

---

## Dosya haritası

```
PROJE-PLANI.md        5 günlük plan, mimari kararların gerekçesi
README.md             kurulum ve çalıştırma
TESLIM.md             bu dosya
docs/adr/             24 mimari karar kaydı
docs/c4/              C1, C2, C3 + Structurizr DSL + PlantUML + SVG görseller
docs/gorunumler/      4+1 görünümleri + durum ve akış diyagramları + SVG
docs/kaliplar/        11 fiş, 12 kalıp
docs/sozlukce.md      TR↔EN terim eşlemesi
docs/teslim/          kılavuz, sunum, demo sunumu, demo planı,
                      video metni, diyagramlar.pdf, kararlar.pdf
docs/trade-off.md     13 takas ve bedelleri
docs/calisma-notlari/ tasarım taslakları, denetim raporları, dekont bulguları
src/finans_ajani/     kaynak kod (4 katman + bileşim kökü)
tests/                11 klasör, her ister için ayrı
araclar/              veri üreteçleri, doğruluk ölçer, demo, diyagram basma
veri/                 kurallar.json, butce.json, altin_kume.csv, örnek ekstreler
```
