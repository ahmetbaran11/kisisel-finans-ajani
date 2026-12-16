# 3. Tasarım Kalıpları Haritası

> Bu bölüm İSTER 2'nin karşılığıdır: zorunlu dört kalıp (Repository, Specification, Command, Adapter) ve bunların yanında projede **gerçek bir problemi çözen** diğer kalıplar. Her kalıp için hocanın bir desen tanımı için saydığı dört asgari bileşen kullanılmıştır: **Ad / Problem / Çözüm / Sonuçlar** (h1, GoF — Name, Problem, Solution, Consequences). Her kalıbın sonunda ayrıca "kullanılmazsa ne olur" sorusu yanıtlanır; çünkü hocanın ölçütü "bir kalıbı bilmek, onu yazabilmek değil; ne zaman kullanmamak gerektiğini bilmektir" (h7).

---

## 3.0 Kalıp haritası — tek bakışta

### 3.0.1 Kullanılan kalıplar

| # | Kalıp | GoF grubu | Katman | Çözdüğü somut problem | Katman | ADR |
|---|-------|-----------|--------|------------------------|--------|-----|
| 1 | **Repository** | — (Fowler/PoEAA, DIP uygulaması) | `domain/ports` + `infrastructure/persistence` | Use-case katmanı SQLite'ı tanımasın; testler veritabanısız koşsun | Zorunlu | ADR-0005 |
| 2 | **Specification** | — (Evans/Fowler, Composite ile kurulur) | `domain/kurallar` | Bütçe kuralları if/else zincirine dönmesin; kurallar birleşebilsin | Zorunlu | ADR-0006 |
| 3 | **Command** | Davranışsal (05) | `application/komut` | Kategori düzeltme + geri alma; denetim izi; toplu düzeltme | Zorunlu | ADR-0007 |
| 4 | **Adapter** | Yapısal (08) | `infrastructure/ekstre` | CSV/PDF/farklı banka biçimlerini tek iç modele çevirmek | Zorunlu | ADR-0008 |
| 5 | **Strategy** | Davranışsal (03) | Port: `domain/ports` · Gerçeklemeler: `infrastructure/siniflandirici` | Kural tabanlı ↔ LLM tabanlı sınıflandırıcı; aynı sözleşme testi (İSTER 1 / DIP) | Gerekçeli ek | ADR-0009 |
| 6 | **Chain of Responsibility** | Davranışsal (04) | `infrastructure/siniflandirici/zincir.py` | "Önce kural, emin değilse LLM, o da emin değilse elle onay" | Gerekçeli ek | ADR-0010 |
| 7 | **Decorator** | Yapısal (14) | `infrastructure/siniflandirici/*` | Maskeleme (İSTER 4), önbellek, ölçüm, yeniden deneme — LLM sınıfını şişirmeden | Gerekçeli ek | ADR-0011 |
| 8 | **Observer** | Davranışsal (06) | `application/olay` | İşleme hattı adımlarının birbirini doğrudan çağırmaması (İSTER 3) | Gerekçeli ek | ADR-0012 |
| 9 | **Composite** | Yapısal (10) | `domain/kurallar` + `domain/model/kategori.py` | Ve/Veya/Değil kural birleşimi; kategori ağacında üst kategori bütçesi | Gerekçeli ek | ADR-0006 (ortak) |
| 10 | **Factory (kayıt defteri biçimi)** | Yaratıcı (01, sadeleştirilmiş) | `infrastructure/ekstre/okuyucu_secici.py` | "Bu dosyayı hangi adapter okuyacak?" kararını tek noktaya toplamak | Sınırlı | ADR-0008 (ortak) |
| 11 | **Builder** | Yaratıcı (02) | `application/rapor` + `domain/kurallar` | 8 alanlı rapor nesnesi ve okunur kural kurulumu | Sınırlı | ADR-0013 |
| 12 | **Iterator** | Davranışsal (09) | `domain/ports/ekstre_okuyucu.py` | Büyük ekstrenin tamamını belleğe almadan satır satır okumak | Sınırlı (yeni sınıf üretmez) | ADR-0008 (ortak) |
| 13 | **Facade** | Yapısal (15) | `arayuz/uygulama.py` | CLI'ın dört use-case'i ve sıralarını bilmek zorunda kalmaması | Sınırlı (ince, iş mantığı yok) | ADR-0014 |

**Toplam yeni sınıf yükü:** ~34 sınıf/arayüz. Bunun 18'i zorunlu dört kalıptan, 11'i gerekçeli ek kalıplardan, 5'i sınırlı kalıplardan gelir. Gerekçe tablosu §3.14'te.

### 3.0.2 Bilinçli olarak kullanılmayan kalıplar

Singleton, State, Template Method, Abstract Factory, Prototype, Bridge, Flyweight, Proxy, Mediator, Memento, Visitor, Interpreter — gerekçeleriyle birlikte **§3.13**'te.

### 3.0.3 Kalıpların katmanlara yerleşimi

```mermaid
flowchart TB
    subgraph CLI["Arayuz / Giris Adaptorleri"]
        A1["CLI komutlari"]
        A2["Klasor izleyici"]
        A3["FinansAjaniUygulamasi (Facade)"]
    end
    subgraph APP["Application / Use-Case katmani"]
        B1["EkstreIceAktar"]
        B2["IslemleriSiniflandir"]
        B3["ButceKontrol"]
        B4["RaporUret"]
        B5["KomutGecmisi (Command)"]
        B6["OlayKanali (Observer)"]
        B7["ButceRaporuBuilder (Builder)"]
    end
    subgraph DOM["Domain / Cekirdek - teknoloji tanimaz"]
        C1["Islem, Para, Ekstre, Donem"]
        C2["KategoriAgaci (Composite)"]
        C3["IslemSecici + ButceKurali (Specification)"]
        C4["PORTLAR: IslemDeposu, EkstreDeposu, SiniflandiriciPort, EkstreOkuyucu"]
    end
    subgraph INF["Infrastructure / Cikis Adaptorleri"]
        D1["GarantiCsvAdaptoru, IsBankasiCsvAdaptoru, PdfEkstreAdaptoru (Adapter)"]
        D2["EkstreOkuyucuSecici (Factory/registry)"]
        D3["KuralTabanliSiniflandirici"]
        D4["LlmSiniflandirici + Maskeleyen/Onbellekli/Olcum (Decorator)"]
        D5["ZincirliSiniflandirici (Chain)"]
        D6["SqliteIslemDeposu / BellekIslemDeposu (Repository)"]
    end
    A1 --> A3
    A2 --> A3
    A3 --> B1
    A3 --> B6
    B1 --> C4
    B2 --> C4
    B3 --> C3
    B4 --> B7
    B5 --> C4
    D1 -.-> C4
    D3 -.-> C4
    D4 -.-> C4
    D5 -.-> C4
    D6 -.-> C4
    D2 --> D1
```

> Kesikli oklar "portu gerçekler" anlamındadır ve **hep içeriye** bakar: hiçbir domain sınıfı infrastructure paketini import etmez. Bu kural bir testle (bağımlılık yönü testi) zorlanır; hocanın "erozyon" uyarısının somut önlemidir (h1, Drift/Erosion).

### 3.0.4 Dizin düzeni (kalıpların dosya karşılığı)

```
src/finans_ajani/
├─ domain/
│  ├─ model/        islem.py, para.py, kategori.py, ekstre.py, donem.py
│  ├─ kurallar/     secici.py, birlesik_secici.py, butce_kurali.py   # Specification + Composite
│  └─ ports/        islem_deposu.py, ekstre_deposu.py, butce_deposu.py,
│                   komut_gecmisi_deposu.py,                          # Repository portlari
│                   siniflandirici.py,                                # Strategy portu
│                   ekstre_okuyucu.py                                 # Adapter portu (+ Iterator)
├─ application/
│  ├─ usecase/      ekstre_ice_aktar.py, islemleri_siniflandir.py,
│  │                butce_kontrol.py, rapor_uret.py
│  ├─ komut/        komut.py, kategori_duzelt.py, makro_komut.py,
│  │                ekstreyi_geri_al.py, komut_gecmisi.py             # Command
│  ├─ olay/         olaylar.py, olay_kanali.py                        # Observer
│  └─ rapor/        butce_raporu.py, butce_raporu_builder.py          # Builder
├─ infrastructure/
│  ├─ ekstre/       csv_taban.py, garanti_csv.py, isbankasi_csv.py,
│  │                yapikredi_csv.py, pdf_ekstre.py,
│  │                okuyucu_secici.py                                 # Adapter + Factory
│  ├─ siniflandirici/ kural_tabanli.py, llm.py, zincir.py,            # Strategy + Chain
│  │                maskeleyen.py, onbellekli.py, olcum.py,           # Decorator
│  │                yeniden_deneyen.py
│  ├─ persistence/  sqlite_islem_deposu.py, bellek_islem_deposu.py,
│  │                sqlite_komut_gecmisi.py, sema.sql                 # Repository
│  └─ izleme/       klasor_izleyici.py
└─ arayuz/          cli.py, uygulama.py                               # Facade + composition root
tests/
├─ sozlesme/        test_siniflandirici_sozlesmesi.py,
│                   test_islem_deposu_sozlesmesi.py,
│                   test_ekstre_okuyucu_sozlesmesi.py
├─ birim/ ...
└─ veri/            etiketli_ornekler.csv, fixtures/*.csv, fixtures/*.pdf
```

> Dizin düzeni Python paket yapısıyla verilmiştir; Java/Maven'de `src/main/java/.../domain`, `.../application`, `.../infrastructure` karşılığı birebirdir. Portların **domain** altında durması Hexagonal'ın kuralıdır: "çekirdek, ihtiyacı olan arayüzü kendisi tanımlar" (h11, Ports & Adapters).

---

## 3.1 Repository *(ZORUNLU)*

### Ad
İşlem/ekstre deposu portu — `IslemDeposu`, `EkstreDeposu`, `ButceKuraliDeposu`, `KomutGecmisiDeposu`.

### Problem
Use-case katmanı işlemleri kalıcı hale getirmek zorunda. Port olmazsa `IslemleriSiniflandir` içinde `sqlite3.connect(...)` ve SQL metinleri bulunur. Bunun üç sonucu olur: (1) sınıflandırma doğruluğunu ölçmek için gerçek bir veritabanı kurmak gerekir — oysa İSTER 4 iki sınıflandırıcıyı etiketli veriyle karşılaştırmayı istiyor; (2) depolama teknolojisi değişirse iş kuralı değişir; (3) hocanın "ayrıştırma, hesaplama ve kalıcılık aynı gövdede yer almamalıdır" kuralı ihlal edilir (h2-h3, `parseDocumentAndCalculatePriceAndStoreInDB` karşı-örneği).

### Çözüm
Çekirdek, ihtiyacı olan arayüzü kendisi tanımlar; SQLite gerçeklemesi dış halkada durur ve bağımlılık yönü tersine çevrilir (h2-h3, DIP; h11, çıkış portu).

| Sınıf / Arayüz | Kalıptaki rolü | Dosya |
|---|---|---|
| `IslemDeposu` | Depo arayüzü (port) | `domain/ports/islem_deposu.py` |
| `EkstreDeposu` | İşlenmiş ekstre kayıtları portu (idempotency) | `domain/ports/ekstre_deposu.py` |
| `ButceKuraliDeposu` | Kural kalıcılığı portu | `domain/ports/butce_deposu.py` |
| `KomutGecmisiDeposu` | Undo yığını kalıcılığı portu | `domain/ports/komut_gecmisi_deposu.py` |
| `SqliteIslemDeposu` | Somut gerçekleme (üretim) | `infrastructure/persistence/` |
| `BellekIslemDeposu` | Somut gerçekleme (test, sahte nesne) | `infrastructure/persistence/` |
| `IslemleriSiniflandir` vb. | İstemci (use-case) | `application/usecase/` |

```mermaid
classDiagram
    class IslemDeposu {
        <<interface>>
        +kaydet(islem) void
        +topluKaydet(islemler) int
        +bul(secici, donem) List~Islem~
        +kategoriGuncelle(islemId, kategori, kaynak) void
        +dogalAnahtarVarMi(anahtar) bool
    }
    class EkstreDeposu {
        <<interface>>
        +dosyaIslendiMi(dosyaOzeti) bool
        +kaydet(ekstreKaydi) void
    }
    class SqliteIslemDeposu {
        -baglanti
        +kaydet(islem) void
        +bul(secici, donem) List~Islem~
    }
    class BellekIslemDeposu {
        -liste
        +kaydet(islem) void
        +bul(secici, donem) List~Islem~
    }
    class EkstreIceAktar {
        -depo : IslemDeposu
        -ekstreDeposu : EkstreDeposu
        +calistir(dosya) IceAktarmaSonucu
    }
    IslemDeposu <|.. SqliteIslemDeposu
    IslemDeposu <|.. BellekIslemDeposu
    EkstreIceAktar --> IslemDeposu : kullanir
    EkstreIceAktar --> EkstreDeposu : kullanir
```

### Sonuçlar
**+** Use-case'ler `BellekIslemDeposu` ile veritabanısız, saniyeler içinde test edilir (h2-h3, DIP avantajı 01 "kolay test edilir").
**+** SQLite → PostgreSQL geçişi use-case'e dokunmaz (hocanın "MySQL'den PostgreSQL'e geçmek için `SiparisServisi`'ne dokunulmaz" cümlesinin birebir karşılığı).
**+** İdempotentlik (İSTER 3) `EkstreDeposu.dosyaIslendiMi()` + `IslemDeposu.dogalAnahtarVarMi()` ile **iş kuralı** olarak use-case'te durur, SQL `UNIQUE` kısıtına gömülmez — yani kuralı test etmek için veritabanı gerekmez.
**−** Her yeni sorgu için porta bir metot (ya da bir `Specification`) eklemek gerekir; port zamanla şişebilir. **Önlem:** sorgular `bul(secici, donem)` tek metodunda toplanır (bkz. §3.2).
**−** **Specification → SQL çevrimi yapmıyoruz.** Dönem bazlı dar bir küme (`WHERE tarih BETWEEN ...`) çekilip kural bellekte değerlendirilir. Gerekçe: kişisel finansta aylık işlem sayısı ~300–800'dür; genel bir kural→SQL çevirici yazmak hocanın "Reinventing the Wheel" ve "gereksiz karmaşıklık" uyarılarına girer (h10). Bu bir trade-off'tur ve ADR-0005'in "Sonuçlar" bölümüne eksi madde olarak yazılır.
**−** Dikkatsiz kullanımda N+1 sorgu riski → `topluKaydet` ve dönem bazlı tek okuma zorunludur.

### Kullanılmazsa ne olur?
İki sınıflandırıcının doğruluk karşılaştırması (İSTER 4) ancak dolu bir veritabanı kurarak yapılabilir; test süresi dakikalara çıkar ve "etiketli veriyle ölçüm" pratikte yapılmaz hale gelir. Ayrıca İSTER 1'in istediği DIP, veri tarafında delinmiş olur: use-case katmanı bir somut teknolojiyi tanır.

---

## 3.2 Specification *(ZORUNLU)*

### Ad
Bütçe kuralları — `IslemSecici` (seçim ölçütü) + `ButceKurali` (eşik ve değerlendirme).

### Problem
"Market kategorisinde aylık 3000 TL üstü", "hafta sonu eğlence harcaması", "500 TL üstü tek seferlik keyfi harcama" gibi kurallar bir rapor üreticinin içinde `if` zincirine dönüşür. Her yeni kural o sınıfı açar (OCP ihlali, h2-h3: "tür kontrolü yapan, her yeni durumda büyüyen uzun if/else"). Dahası kurallar birleşmek ister ("hafta sonu **ve** eğlence"), `if` ile birleşim kombinatoryal olarak patlar.

### Çözüm — iki parçalı tasarım
Klasik Specification tek bir nesne üzerinde yargı veren bir yüklemdir (`saglaniyorMu(Islem) -> bool`). Oysa "aylık 3000 TL üstü" **toplulaştırılmış** bir ölçüttür. Bu yüzden sorumluluk ikiye ayrılır (h2-h3, SRP: "değişmek için tek neden"):

1. **`IslemSecici`** — *hangi işlemler bu kuralın kapsamında?* (saf Specification, yan etkisiz, h1: fonksiyonel paradigma)
2. **`ButceKurali`** — *kapsamdaki işlemlerin toplamı, dönem ve limitle nasıl karşılaştırılır?*

| Sınıf / Arayüz | Kalıptaki rolü |
|---|---|
| `IslemSecici` | Specification arayüzü (`saglaniyorMu`, `aciklama`) |
| `KategoriSecici`, `HaftaSonuSecici`, `TutarEsigiSecici`, `TarihAraligiSecici`, `AciklamaIceriyorSecici`, `HesapSecici`, `SaatAraligiSecici` | Yaprak (somut seçici) |
| `VeSecici`, `VeyaSecici`, `DegilSecici` | Bileşik seçici (Composite — h10) |
| `ButceKurali` | Kural nesnesi: seçici + limit + dönem + uyarı eşiği |
| `ButceDegerlendirmesi` | Değer nesnesi: harcanan, limit, yüzde, durum |
| `ButceKontrol` | İstemci (use-case) |

```mermaid
classDiagram
    class IslemSecici {
        <<interface>>
        +saglaniyorMu(islem) bool
        +aciklama() str
        +ve(digeri) IslemSecici
        +veya(digeri) IslemSecici
        +degil() IslemSecici
    }
    class KategoriSecici {
        -kategori : Kategori
        +saglaniyorMu(islem) bool
    }
    class HaftaSonuSecici {
        +saglaniyorMu(islem) bool
    }
    class TutarEsigiSecici {
        -altSinirKurus : int
        +saglaniyorMu(islem) bool
    }
    class AciklamaIceriyorSecici {
        -anahtarKelimeler : List~str~
        +saglaniyorMu(islem) bool
    }
    class VeSecici {
        -parcalar : List~IslemSecici~
        +saglaniyorMu(islem) bool
    }
    class VeyaSecici {
        -parcalar : List~IslemSecici~
        +saglaniyorMu(islem) bool
    }
    class DegilSecici {
        -ic : IslemSecici
        +saglaniyorMu(islem) bool
    }
    class ButceKurali {
        -ad : str
        -secici : IslemSecici
        -limitKurus : int
        -donemTipi : DonemTipi
        -uyariEsigiYuzde : int
        +degerlendir(islemler, donem) ButceDegerlendirmesi
    }
    class ButceDegerlendirmesi {
        +harcananKurus : int
        +limitKurus : int
        +yuzde : int
        +durum : Durum
    }
    IslemSecici <|.. KategoriSecici
    IslemSecici <|.. HaftaSonuSecici
    IslemSecici <|.. TutarEsigiSecici
    IslemSecici <|.. AciklamaIceriyorSecici
    IslemSecici <|.. VeSecici
    IslemSecici <|.. VeyaSecici
    IslemSecici <|.. DegilSecici
    VeSecici o-- IslemSecici : parcalar
    VeyaSecici o-- IslemSecici : parcalar
    DegilSecici o-- IslemSecici : ic
    ButceKurali --> IslemSecici : secici
    ButceKurali ..> ButceDegerlendirmesi : uretir
```

### 3.2.1 Ve / Veya / Değil ile birleştirme

`VeSecici`, `VeyaSecici` ve `DegilSecici` aynı `IslemSecici` arayüzünü gerçekler. Dolayısıyla bir bileşik seçici, yaprak bir seçicinin durabileceği her yerde durabilir — bu **Composite**'in tanımıdır (h10: "tek parça ile parçalardan oluşan grubu aynı arayüzle kullan"). Çağıran kod `saglaniyorMu()` dışında hiçbir şey bilmez; özyinelemeyi bileşiğin kendisi yürütür.

Akıcı (fluent) yardımcılar — `ve()`, `veya()`, `degil()` — arayüzün varsayılan metotlarıdır; yeni sınıf üretmezler, yalnızca okunabilirlik sağlar.

### 3.2.2 Örnek kurallar

| # | İnsan dilinde kural | Seçici ifadesi | Limit / Dönem |
|---|---|---|---|
| K1 | Market kategorisinde aylık 3.000 TL üstü | `KategoriSecici(MARKET)` | 300000 kuruş / AYLIK |
| K2 | Hafta sonu eğlence harcaması aylık 750 TL'yi geçmesin | `KategoriSecici(EGLENCE).ve(HaftaSonuSecici())` | 75000 kuruş / AYLIK |
| K3 | Tek seferde 500 TL üstü keyfi harcama olmasın | `TutarEsigiSecici(50000).ve(KategoriGrubuSecici(KEYFI))` | 0 adet / İŞLEM BAZLI |
| K4 | Kahve + kafe harcaması haftalık 300 TL | `KategoriSecici(KAFE).veya(AciklamaIceriyorSecici(["kahve","coffee"]))` | 30000 kuruş / HAFTALIK |
| K5 | Hafta içi yemek harcaması (market hariç) aylık 2.000 TL | `KategoriSecici(YEMEK).ve(HaftaSonuSecici().degil()).ve(KategoriSecici(MARKET).degil())` | 200000 kuruş / AYLIK |
| K6 | Gıda üst kategorisi (market + restoran + kafe) aylık 6.000 TL | `KategoriSecici(GIDA)` — alt kategorileri **Composite kategori ağacı** üzerinden kapsar (§3.9) | 600000 kuruş / AYLIK |

### 3.2.3 Bileşik kural örneği — K5'in nesne ağacı

```mermaid
flowchart TD
    R["VeSecici"] --> A["KategoriSecici: YEMEK"]
    R --> B["DegilSecici"]
    R --> C["DegilSecici"]
    B --> B1["HaftaSonuSecici"]
    C --> C1["KategoriSecici: MARKET"]
```

**Yapılandırma dosyasındaki hali** (kurallar koda gömülmez — h2-h3, DRY'ın "Yapılandırmalar" maddesi):

```yaml
- ad: "Hafta ici yemek butcesi"
  limit_tl: 2000
  donem: AYLIK
  uyari_esigi_yuzde: 80
  secici:
    ve:
      - kategori: YEMEK
      - degil: { hafta_sonu: true }
      - degil: { kategori: MARKET }
```

**Değerlendirme örneği** (K5, Ocak 2026):

| İşlem | Tarih | Gün | Kategori | Tutar | YEMEK? | ¬HaftaSonu? | ¬MARKET? | Kapsamda? |
|---|---|---|---|---|---|---|---|---|
| Lokanta X | 06.01 | Salı | YEMEK | 240 TL | ✔ | ✔ | ✔ | **Evet** |
| Market Y | 07.01 | Çarş. | MARKET | 980 TL | ✘ | ✔ | ✘ | Hayır |
| Lokanta Z | 10.01 | Cmt. | YEMEK | 310 TL | ✔ | ✘ | ✔ | Hayır |
| Kantin | 13.01 | Salı | YEMEK | 85 TL | ✔ | ✔ | ✔ | **Evet** |

→ `harcananKurus = 32500`, `limitKurus = 200000`, `yuzde = 16`, `durum = NORMAL`.

`ButceDegerlendirmesi.durum` üç değer alır: `NORMAL` → `ESIGE_YAKLASTI` (≥ `uyariEsigiYuzde`) → `ASILDI` (≥ %100). Rapor metni, seçicinin `aciklama()` metodundan üretilir: *"Hafta içi yemek bütçesi (YEMEK ve hafta sonu değil ve MARKET değil)"* — yani kuralın insanca açıklaması da kalıbın içindedir, raporda elle yazılmaz.

### Sonuçlar
**+** Yeni kural = yeni sınıf yok, çoğu zaman yalnızca yeni bir YAML satırı; `ButceKontrol` use-case'i hiç değişmez (OCP).
**+** Kurallar saf fonksiyondur: veritabanı, dosya, LLM olmadan birim testi yazılır (h1, fonksiyonel paradigma — "yan etkisiz, test etmek kolay").
**+** Çok biçimlilik sayesinde değerlendirme döngüsü tek satırdır: `for kural in kurallar: kural.degerlendir(...)` — hocanın `for (Hayvan h : hayvanlar) h.sesCikar();` örneğinin karşılığı.
**−** Derin ağaçlar okunmaz hale gelebilir; bu yüzden kurallar YAML'dan okunur ve `KuralBuilder` (§3.11) ile kurulur; üç seviyeden derin ağaç kod incelemesinde reddedilir.
**−** Bellekte değerlendirme (bkz. §3.1); veri büyürse yeniden bakılacak karar olarak ADR-0006'ya yazılır.
**−** Seçici sayısı arttıkça küçük sınıf kalabalığı oluşur; yalnızca gerçekten kullanılan yedi seçici yazılır, "ileride lazım olur" diye seçici eklenmez (h7, gereksiz karmaşıklık uyarısı).

### Kullanılmazsa ne olur?
`ButceKontrol` içinde her kural için bir `if` dalı birikir; "hafta sonu **ve** eğlence" gibi birleşimler iç içe `if`'e dönüşür. Hocanın h2-h3'te saydığı OCP ihlal belirtisi ("her yeni durumda büyüyen uzun if/else") doğrudan oluşur ve kuralları ayrı ayrı test etmek imkânsızlaşır.

---

## 3.3 Command *(ZORUNLU)*

### Ad
Kategori düzeltme ve geri alma — `Komut`, `KategoriDuzeltKomutu`, `MakroKomut`, `KomutGecmisi`.

### Problem
Sınıflandırıcı (kural ya da LLM) bazı işlemleri yanlış kategoriye atar; kullanıcı düzeltir. Komut nesnesi olmadan düzeltme doğrudan `depo.kategoriGuncelle(...)` çağrısıdır: ne yapıldığı bir nesne olarak saklanmadığı için **geri alınamaz**, **toplu düzeltme tersine çevrilemez**, **denetim izi tutulmaz** ve "hangi kategoriler kullanıcı tarafından düzeltildi?" sorusu — ki İSTER 4'teki doğruluk ölçümünün altın verisi tam olarak budur — yanıtlanamaz. Hocanın h8-h9'daki karşı-örneği birebir uyar: *"Yapılan işlem bir nesne olmadığı için saklanamaz, geri alınamaz."*

### Çözüm

| Sınıf / Arayüz | Kalıptaki rolü |
|---|---|
| `Komut` | Komut arayüzü: `calistir()`, `geriAl()`, `aciklama()` |
| `KategoriDuzeltKomutu` | Somut komut (tek işlem) |
| `MakroKomut` | Somut komut (alt komut listesi — toplu işlem) |
| `EkstreyiGeriAlKomutu` | Somut komut (bir içe aktarmanın tamamı) |
| `KuralEkleKomutu` | Somut komut (bütçe kuralı ekleme/silme) |
| `KomutGecmisi` | Çağıran (Invoker) + geri al / yinele yığınları |
| `IslemDeposu`, `ButceKuraliDeposu` | Alıcı (Receiver) |
| `CLI` / `FinansAjaniUygulamasi` | İstemci |

```mermaid
classDiagram
    class Komut {
        <<interface>>
        +calistir() void
        +geriAl() void
        +aciklama() str
        +geriAlinabilirMi() bool
    }
    class KategoriDuzeltKomutu {
        -islemId : str
        -eskiKategori : Kategori
        -eskiKaynak : KategoriKaynagi
        -eskiGuven : float
        -yeniKategori : Kategori
        -depo : IslemDeposu
        +calistir() void
        +geriAl() void
    }
    class MakroKomut {
        -altKomutlar : List~Komut~
        +calistir() void
        +geriAl() void
    }
    class EkstreyiGeriAlKomutu {
        -ekstreId : str
        +calistir() void
        +geriAl() void
    }
    class KomutGecmisi {
        -geriAlYigini : Deque~Komut~
        -yinelemeYigini : Deque~Komut~
        -kalicilik : KomutGecmisiDeposu
        +calistir(komut) void
        +geriAl() KomutSonucu
        +yinele() KomutSonucu
        +sonN(n) List~KomutKaydi~
    }
    class IslemDeposu {
        <<interface>>
        +kategoriGuncelle(islemId, kategori, kaynak) void
    }
    Komut <|.. KategoriDuzeltKomutu
    Komut <|.. MakroKomut
    Komut <|.. EkstreyiGeriAlKomutu
    MakroKomut o-- Komut : altKomutlar
    KomutGecmisi --> Komut : calistirir
    KategoriDuzeltKomutu --> IslemDeposu : alici
```

> **Dikkat (hocanın h8-h9 kontrol maddesi):** `KomutGecmisi` sınıfında ne `Kategori` iş kuralı ne de SQL geçer; yalnızca `Komut` arayüzünü tanır. Hocanın *"Kumanda sınıfında Projeksiyon ya da Isik kelimesi hiç geçmiyor"* notunun proje karşılığı budur ve kod incelemesi kontrol listesine madde olarak girer.

### 3.3.1 Undo yığını tasarımı

İki yığın kullanılır (hocanın `Deque<Komut> gecmis` tasarımının genişletilmiş hali):

```mermaid
flowchart LR
    subgraph G["geriAlYigini (undo)"]
        G1["K3: Market -> Gida"]
        G2["K2: toplu 12 islem"]
        G3["K1: Eglence -> Ulasim"]
    end
    subgraph Y["yinelemeYigini (redo)"]
        Y1["bos"]
    end
    CMD["yeni komut.calistir()"] --> G
    UNDO["geriAl()"] --> Y
```

Kurallar:
1. `calistir(komut)` → komut çalışır, `geriAlYigini`'na *push* edilir, `yinelemeYigini` **temizlenir** (standart undo/redo semantiği).
2. `geriAl()` → `geriAlYigini`'ndan *pop*, `komut.geriAl()`, `yinelemeYigini`'na *push*.
3. Yığın sınırı **son 200 komut**; taşan komut yığından düşer ama veritabanındaki denetim izinden **silinmez**.
4. Her komut idempotenttir: iki kez `geriAl()` çağrılamaz; durum `UYGULANDI | GERI_ALINDI` alanıyla korunur.
5. **Çakışma kontrolü (kör geri alma yasağı):** `geriAl()` çalışmadan önce işlemin güncel kategorisi, komutun `yeniKategori` değeriyle karşılaştırılır. Eşit değilse (araya başka bir düzeltme ya da yeniden sınıflandırma girmiştir) geri alma **reddedilir** ve kullanıcıya nedeni söylenir. Bu, hocanın "sürpriz yok" (LSP) ilkesinin komut sözleşmesine yansımasıdır.

### 3.3.2 Hangi bilgi saklanır?

Komut, **nesne referansı değil, ters bilgiyi** saklar. Bu bir tasarım kararıdır: referans tutulsaydı komut kalıcı hale getirilemez, uygulama kapanınca geri alma yeteneği kaybolurdu.

| Alan | Tip | Neden saklanır |
|---|---|---|
| `komutId` | UUID | Kalıcılık ve denetim izi anahtarı |
| `tip` | str | `KATEGORI_DUZELT`, `TOPLU_DUZELT`, `EKSTRE_GERI_AL`, `KURAL_EKLE` |
| `zaman` | datetime (UTC) | Sıralama ve "son 1 saatteki düzeltmeler" sorgusu |
| `hedefIslemIdleri` | List[str] | Hangi işlemler etkilendi (toplu komutta çoklu) |
| `oncekiKategori` | Kategori | Geri almanın tek kaynağı |
| `oncekiKaynak` | enum (`KURAL`, `LLM`, `KULLANICI`, `VARSAYILAN`) | Düzeltmeden önce kategoriyi kim atadı — **doğruluk ölçümünün girdisi** |
| `oncekiGuven` | float | LLM güven skoru; kalibrasyon analizi için |
| `yeniKategori` | Kategori | Çakışma kontrolü ve yinele (redo) |
| `kullaniciNotu` | str? | İsteğe bağlı gerekçe |
| `durum` | enum | `UYGULANDI` / `GERI_ALINDI` |
| `ustKomutId` | UUID? | Makro komutun alt komutlarını bağlar |

> Bu alan kümesi, **Memento'nun minimal hali** sayılabilir: tam bir durum anlık görüntüsü değil, yalnızca tersine çevirmeye yeten delta. Ayrı bir `Memento` sınıf ailesi kurulmaz (gerekçe §3.13).

### 3.3.3 Toplu geri alma

Üç ayrı senaryo, tek mekanizma:

| Senaryo | Nasıl | Geri alma sırası |
|---|---|---|
| "Bu 12 işlemin hepsini GIDA yap" | `MakroKomut([KategoriDuzeltKomutu × 12])` | Alt komutlar **ters sırada** `geriAl()` |
| "Son 5 düzeltmeyi geri al" | `KomutGecmisi.geriAl()` × 5 | Yığın sırası zaten ters |
| "Bu ekstreye ait tüm düzeltmeleri geri al" | `EkstreyiGeriAlKomutu` → ilgili komut kayıtlarını filtreleyip bir `MakroKomut` kurar | Zamana göre ters |

**Atomiklik:** `MakroKomut.geriAl()` sırasında bir alt komut çakışma nedeniyle reddedilirse, o ana kadar geri alınanlar yeniden uygulanır (telafi) ve işlem bütünüyle iptal edilir — "yarım geri alma" durumu bırakılmaz.

```mermaid
sequenceDiagram
    participant K as Kullanici (CLI)
    participant G as KomutGecmisi
    participant M as MakroKomut
    participant A1 as AltKomut_3
    participant A2 as AltKomut_2
    participant D as IslemDeposu
    K->>G: geriAl()
    G->>M: geriAl()
    M->>A1: geriAl()
    A1->>D: kategoriGuncelle(eskiKategori)
    M->>A2: geriAl()
    A2->>D: kategoriGuncelle(eskiKategori)
    M-->>G: tamam (2 islem geri alindi)
    G-->>K: KomutSonucu
```

### 3.3.4 Kalıcılık

- Tablo: `komut_gecmisi(komut_id, tip, zaman, durum, ust_komut_id, yuk_json)`; alanların ayrıntısı `yuk_json` içinde tutulur (şema esnekliği).
- Uygulama açılışında son 200 kayıt okunur ve `geriAlYigini` yeniden kurulur → **uygulama kapansa bile geri alma yaşar.**
- Geri alınan komut **silinmez**, `durum = GERI_ALINDI` yapılır: denetim izi (audit trail) korunur.
- Yan kazanç: `oncekiKaynak = LLM ve kullanıcı düzeltti` kayıtları, İSTER 4'teki doğruluk karşılaştırması için **gerçek alandan gelen etiketli veri** üretir; etiketli örnek kümesi zamanla kendiliğinden büyür.
- **CQS uyumu:** `calistir()` ve `geriAl()` yalnızca durumu değiştirir (`void`); `sonN()` yalnızca sorgular. Hocanın eleştirdiği "hem atayıp hem geçerlilik dönen metot" deseni kullanılmaz (h2-h3, Command Query Separation).

### Sonuçlar
**+** Geri alma, yineleme, toplu düzeltme ve denetim izi tek mekanizmadan gelir.
**+** Yeni bir düzenleme türü (ör. "işlemi yok say", "iki işlemi birleştir") = yeni bir `Komut` sınıfı; `KomutGecmisi` hiç değişmez (OCP).
**−** Her küçük işlem için ayrı sınıf oluşur (h8-h9'un açık uyarısı). **Sınır:** yalnızca geri alınabilir olması gereken işlemler komut olur; "raporu yazdır" komut değildir.
**−** Kalıcılık şeması ek karmaşıklıktır; `yuk_json` sürümlenmelidir (şema değişirse eski komutlar okunamayabilir) → ADR-0007'ye eksi madde.
**−** Çakışma kuralı, kullanıcıya zaman zaman "geri alınamıyor" demek zorunda bırakır; bu bilinçli bir doğruluk/kolaylık takasıdır.

### Kullanılmazsa ne olur?
Kullanıcı yanlış bir toplu düzeltme yaptığında geri dönüş yoktur; tek çare ekstreyi silip yeniden içe aktarmak olur ki bu da kullanıcının önceki tüm düzeltmelerini siler. Ayrıca doğruluk ölçümünün en değerli girdisi olan "kullanıcı neyi düzeltti" verisi hiç toplanmaz.

---

## 3.4 Adapter *(ZORUNLU)*

### Ad
Ekstre biçimi adaptörleri — `EkstreOkuyucu` portu ve banka/biçim başına bir adaptör.

### Problem
Her banka ekstresi farklıdır: tarih biçimi, ondalık ayracı, sütun adları, borç/alacak gösterimi, dosya kodlaması, hatta dosya türü (CSV, PDF, XLSX, OFX). Adaptör olmazsa içe aktarma kodu `if banka == "garanti": ... elif banka == "isbankasi": ...` zincirine döner — hocanın h7'de saydığı OCP ihlal belirtisi. Ayrıca PDF ayrıştırıcı kütüphanesi doğrudan use-case'ten çağrılırsa kütüphane değişimi iş kuralını etkiler (h2-h3, "crack stopper": dış kütüphaneleri kendi sınıflarınla sar).

### Çözüm

| Sınıf / Arayüz | Kalıptaki rolü |
|---|---|
| `EkstreOkuyucu` | Hedef arayüz (port): `destekliyorMu()`, `oku()` |
| `AbstractCsvEkstreOkuyucu` | Ortak CSV normalizasyon kodu (soyut taban) |
| `GarantiCsvAdaptoru`, `IsBankasiCsvAdaptoru`, `YapiKrediCsvAdaptoru` | Adaptörler |
| `GenelPdfEkstreAdaptoru` | Adaptör (PDF) |
| `pdfplumber` / `csv` / `openpyxl` | Uyarlanan (değiştiremediğimiz dış kütüphaneler) |
| `EkstreOkuyucuSecici` | Kayıt defteri / fabrika (§3.10) |
| `EkstreIceAktar` | İstemci (use-case) |

```mermaid
classDiagram
    class EkstreOkuyucu {
        <<interface>>
        +destekliyorMu(dosya) bool
        +kaynakAdi() str
        +oku(dosya) Iterable~HamIslem~
    }
    class AbstractCsvEkstreOkuyucu {
        <<abstract>>
        #sutunEslemesi() SutunEslemesi
        #kodlama() str
        #ayirici() str
        +oku(dosya) Iterable~HamIslem~
        #tarihCevir(metin) date
        #tutarCevir(metin) int
    }
    class GarantiCsvAdaptoru {
        #sutunEslemesi() SutunEslemesi
    }
    class IsBankasiCsvAdaptoru {
        #sutunEslemesi() SutunEslemesi
    }
    class GenelPdfEkstreAdaptoru {
        -ayristirici
        +oku(dosya) Iterable~HamIslem~
    }
    class HamIslem {
        +tarih : date
        +aciklama : str
        +tutarKurus : int
        +paraBirimi : str
        +kaynakDosya : str
        +satirNo : int
        +dogalAnahtar : str
    }
    class EkstreOkuyucuSecici {
        -okuyucular : List~EkstreOkuyucu~
        +sec(dosya) EkstreOkuyucu
    }
    class EkstreIceAktar {
        +calistir(dosya) IceAktarmaSonucu
    }
    EkstreOkuyucu <|.. AbstractCsvEkstreOkuyucu
    EkstreOkuyucu <|.. GenelPdfEkstreAdaptoru
    AbstractCsvEkstreOkuyucu <|-- GarantiCsvAdaptoru
    AbstractCsvEkstreOkuyucu <|-- IsBankasiCsvAdaptoru
    EkstreOkuyucu ..> HamIslem : uretir
    EkstreOkuyucuSecici o-- EkstreOkuyucu
    EkstreIceAktar --> EkstreOkuyucuSecici : kullanir
```

### 3.4.1 Banka ekstre biçimleri arasındaki farklar

> Aşağıdaki profiller **örnektir**; gerçek biçimler bankanın internet şubesi sürümüne göre değişir. Bu yüzden her adaptörün yanında depoda bir örnek dosya (fixture) tutulur: `tests/veri/fixtures/<banka>_ornek.csv`. Adaptör bir fixture olmadan yazılmaz.

| Özellik | Profil A (CSV) | Profil B (CSV) | Profil C (CSV) | Profil D (PDF) |
|---|---|---|---|---|
| Dosya kodlaması | UTF-8 (BOM'lu) | windows-1254 | ISO-8859-9 | — (metin çıkarımı) |
| Alan ayırıcı | `;` | `,` | sekme | — (sütun konumu) |
| Önsöz satırları | 6 satır (hesap no, dönem, bakiye) | yok | 2 satır | sayfa başlığı + altbilgi |
| Tarih biçimi | `15/01/2026` | `15.01.2026` | `2026-01-15` | `15 Oca 2026` (Türkçe ay kısaltması) |
| Saat bilgisi | ayrı sütun `14:32` | açıklama içinde | yok | yok |
| Binlik ayracı | `.` | `.` | yok | `.` |
| Ondalık ayracı | `,` | `,` | `.` | `,` |
| Tutar sütunu | tek sütun `Tutar`, negatif `-` ile | iki sütun: `Borç` / `Alacak` | tek sütun + ayrı `B/A` harf sütunu | tek sütun, negatif **parantezli**: `(1.234,56)` |
| Gider işareti | `-1.234,56` | `Borç` sütunu doluysa gider | `B` = borç (gider), `A` = alacak | `( )` = gider |
| Açıklama sütunu | `Açıklama` | `Açıklama` + `Detay` (iki sütun) | `İşlem Açıklaması` | tek blok metin |
| Karşı taraf | açıklama içinde | ayrı sütun `Alıcı/Gönderen` | yok | açıklama içinde |
| Bakiye sütunu | var | var | yok | var |
| Para birimi | ayrı sütun | yok (hep TRY) | sütun içinde `1.234,56 TL` | başlıkta |
| Satır sırası | yeni → eski | eski → yeni | yeni → eski | eski → yeni |
| Aynı gün çoklu işlem | sıra numarası yok | `Fiş No` sütunu | yok | yok |

**Her farkın yarattığı somut hata (adaptör olmasaydı):**
- Tarih biçimi karışırsa `01/02/2026` Şubat 1 mi Ocak 2 mi belirsizleşir → bütçe dönemleri kayar.
- Ondalık ayracı yanlış okunursa `1.234,56` → `1.23456` ya da `123456` olur → bütçe aşımı raporu tamamen yanlış çıkar.
- Kodlama yanlışsa `Eğlence` → `EÄŸlence` olur → kural tabanlı sınıflandırıcının anahtar kelime eşleşmesi çöker **ve** idempotency doğal anahtarı değişir, aynı işlem iki kez kaydedilir.
- Borç/alacak işareti yanlış yorumlanırsa gelir gider sayılır → "bütçe aşıldı" uyarısı yanlış tetiklenir.

### 3.4.2 Ortak iç modele (kanonik model) çevrim

Her adaptör, biçimden bağımsız tek bir `HamIslem` değer nesnesi üretir. Normalizasyon kuralları **ortak taban sınıfta** toplanır; adaptörde kalan tek şey sütun eşlemesidir.

| Kanonik alan | Tip | Normalizasyon kuralı | Örnek girdi → çıktı |
|---|---|---|---|
| `tarih` | `date` | Adaptörün bildirdiği biçim kalıbıyla ayrıştırılır; Türkçe ay kısaltmaları tabloyla çözülür | `15 Oca 2026` → `2026-01-15` |
| `valorTarihi` | `date?` | Yoksa `tarih` ile doldurulmaz, `None` bırakılır | — |
| `aciklama` | `str` | Çoklu boşluk tekilleştirilir, baş/son boşluk atılır, orijinal büyük/küçük harf **korunur** (maskeleme ve kural eşlemesi bunu kullanır) | `"MARKET   A.S.  "` → `"MARKET A.S."` |
| `karsiTaraf` | `str?` | Ayrı sütun varsa oradan, yoksa `None` (açıklamadan tahmin **edilmez** — tahmin sınıflandırıcının işidir) | — |
| `tutarKurus` | `int` | **Tamsayı kuruş.** Float asla kullanılmaz. Binlik ayracı silinir, ondalık ayracı `.` yapılır, 100 ile çarpılır | `1.234,56` → `123456` |
| İşaret | — | Gider **negatif**, gelir **pozitif**. Dört farklı gösterim tek kurala indirgenir (aşağıdaki tablo) | `(1.234,56)` → `-123456` |
| `paraBirimi` | `str` | ISO 4217; yoksa adaptörün varsayılanı (`TRY`) | `TL` → `TRY` |
| `bakiyeKurus` | `int?` | Varsa alınır, doğrulama için kullanılır (ardışık satırlarda tutarlılık kontrolü) | — |
| `kaynakDosya`, `satirNo` | `str`, `int` | Hata raporlaması ve izlenebilirlik | — |
| `hamSatir` | `str` | Orijinal satır; hata ayıklama ve denetim için saklanır | — |
| `dogalAnahtar` | `str` | `sha256(kaynakKodu \| hesapNo \| tarih \| tutarKurus \| normalizeAciklama \| gunIciSira)` | — |

**Borç/alacak işaretinin tek kurala indirgenmesi:**

| Kaynak gösterim | Dönüşüm |
|---|---|
| Tek sütun, `-` işaretli | Doğrudan alınır |
| İki sütun (`Borç` / `Alacak`) | `Borç` doluysa `-tutar`, `Alacak` doluysa `+tutar`; ikisi de doluysa satır **hatalı** sayılır |
| Harf sütunu (`B` / `A`) | `B` → negatif, `A` → pozitif |
| Parantezli | `(x)` → `-x` |

**İdempotentlik (İSTER 3) iki düzeyde kurulur — ve ikisi de gereklidir:**

1. **Dosya düzeyi:** `sha256(dosya içeriği)` → `EkstreDeposu.dosyaIslendiMi()`. Aynı dosyanın ikinci kez bırakılmasını ucuza engeller.
2. **İşlem düzeyi:** `dogalAnahtar` → `IslemDeposu.dogalAnahtarVarMi()`. **Neden şart:** iki ayrı ekstre dosyasının tarih aralıkları çakışabilir (ör. "1–31 Ocak" ve "15 Ocak – 15 Şubat"). Dosya özetleri farklıdır ama ortadaki işlemler aynıdır. Yalnızca dosya hash'ine güvenen bir tasarım burada **sessizce çift kayıt üretir** — bu, bütçe raporunu iki katına çıkaran en sinsi hata sınıfıdır.

`gunIciSira`, aynı gün aynı tutarla yapılan iki gerçek işlemin (ör. iki kez 50 TL kahve) yanlışlıkla tekil sayılmasını önler: adaptör, aynı `(tarih, tutar, açıklama)` üçlüsünü dosya içinde kaçıncı kez gördüğünü sayar.

**Hatalı satır politikası (tüm adaptörlerde aynı):** satır atlanır, `IceAktarmaSonucu.hataliSatirlar` listesine `(satirNo, hamSatir, neden)` olarak eklenir ve rapor edilir. Hiçbir adaptör sessizce satır düşürmez — bu, `EkstreOkuyucu` sözleşmesinin parçasıdır ve sözleşme testinde doğrulanır.

### Sonuçlar
**+** Yeni banka = **1 sınıf + 1 fixture + 1 test**; `EkstreIceAktar`, domain ve use-case katmanında tek satır değişmez. Hocanın cümlesi birebir geçerlidir: *"Başka bir ülke gelseydi mevcut hiçbir sınıfa dokunmaz, yalnızca yeni bir adaptör sınıfı eklerdik."* (h10)
**+** PDF kütüphanesi değişirse etki tek sınıfta kalır (crack stopper).
**−** Her uyumsuz biçim için ayrı adaptör gerekir; banka sayısı arttıkça sınıf sayısı artar (h10'un açık uyarısı).
**−** Her adaptör gerçek bir örnek dosya ister; elimizde olmayan banka için adaptör yazılamaz → kapsam, test verisi bulunabilen 2–3 banka + genel CSV ile sınırlanır ve bu ADR-0008'de yazılır.
**−** `AbstractCsvEkstreOkuyucu` **Template Method'a yaklaşır**; kalıp olarak iddia etmiyoruz, çünkü değişen tek şey sütun eşlemesidir ve bu bir **veri** (yapılandırma) olarak dışarı alınabilir. Kalıtım, yalnızca ortak kod + ortak veri paylaşıldığı için seçilmiştir (h2-h3: "ortak kod ve veri paylaşılacaksa abstract class; sadece 'şunu yapabilir' sözleşmesi gerekiyorsa interface").

### Kullanılmazsa ne olur?
İçe aktarma kodu banka adına bakan bir `if/elif` zincirine döner; tarih ve ondalık dönüşümleri her dalda kopyalanır (DRY ihlali). Bir bankanın biçimi değiştiğinde değişiklik, diğer bankaların içe aktarmasını da riske atar. Dahası bu zincir hiçbir zaman ayrı ayrı test edilemez; hatalı ondalık dönüşümü ancak bütçe raporu saçmalayınca fark edilir.

---

## 3.5 Strategy *(gerekçeli ek — İSTER 1'in doğrudan karşılığı)*

### Ad
Sınıflandırıcı portu — `SiniflandiriciPort` ve iki gerçeklemesi.

### Problem
İSTER 1 açıkça şunu istiyor: *"Use-case katmanı tek bir sınıflandırıcı portuna bağlıdır; kural tabanlı ve LLM tabanlı sınıflandırıcılar aynı sözleşme testini geçer."* Strategy olmadan use-case içinde `if siniflandirici_tipi == "llm": ... else: ...` oluşur; bu hem DIP'i hem OCP'yi ihlal eder ve iki sınıflandırıcının doğruluğunu aynı veriyle karşılaştırmak için kod değiştirmek gerekir.

### Çözüm

| Sınıf / Arayüz | Kalıptaki rolü |
|---|---|
| `SiniflandiriciPort` | Strategy arayüzü |
| `KuralTabanliSiniflandirici` | Somut strateji |
| `LlmSiniflandirici` | Somut strateji |
| `ZincirliSiniflandirici` | Somut strateji (aynı zamanda Chain — §3.6) |
| `SahteSiniflandirici` | Somut strateji (test) |
| `IslemleriSiniflandir` (use-case) | Context — stratejiyi **tutar ve çağırır, SEÇMEZ** |
| `arayuz/uygulama.py` (composition root) | İstemci — seçimi burada yapar |

```mermaid
classDiagram
    class SiniflandiriciPort {
        <<interface>>
        +siniflandir(islem) KategoriTahmini
        +adi() str
    }
    class KategoriTahmini {
        +kategori : Kategori
        +guven : float
        +kaynak : KategoriKaynagi
        +gerekce : str
    }
    class KuralTabanliSiniflandirici {
        -kurallar : List~AnahtarKelimeKurali~
        +siniflandir(islem) KategoriTahmini
    }
    class LlmSiniflandirici {
        -istemci
        -istemSablonu : str
        +siniflandir(islem) KategoriTahmini
    }
    class SahteSiniflandirici {
        +siniflandir(islem) KategoriTahmini
    }
    class IslemleriSiniflandir {
        -siniflandirici : SiniflandiriciPort
        -depo : IslemDeposu
        +calistir(donem) SiniflandirmaSonucu
    }
    SiniflandiriciPort <|.. KuralTabanliSiniflandirici
    SiniflandiriciPort <|.. LlmSiniflandirici
    SiniflandiriciPort <|.. SahteSiniflandirici
    SiniflandiriciPort ..> KategoriTahmini : dondurur
    IslemleriSiniflandir --> SiniflandiriciPort : kullanir
```

**Sözleşme testi (İSTER 1 + İSTER 4'ün temeli):** `tests/sozlesme/test_siniflandirici_sozlesmesi.py` parametrik bir test sınıfıdır; aynı test gövdesi her gerçeklemeye uygulanır. Doğruladığı maddeler:
1. Her zaman bir `KategoriTahmini` döner; `None` dönmez.
2. `guven ∈ [0.0, 1.0]`.
3. Bilinmeyen açıklamada istisna fırlatmaz; `DIGER` + düşük güven döner (hocanın LSP ihlal belirtisi olan *"desteklenmiyor hatası fırlatan metot"* yasaklanmıştır).
4. Aynı girdi iki kez verildiğinde aynı kategoriyi döner (LLM tarafında sıcaklık = 0 ve önbellekle).
5. Kullanıcıya ait ham alanları (IBAN, kart no) dışarı sızdırmaz — maskeleme süslemesiyle birlikte sınanır.

**Kodda doğrulanacak kural:** `IslemleriSiniflandir` içinde ne `"llm"` ne `"kural"` kelimesi geçer. Bu, kod incelemesi kontrol listesi maddesidir (h8-h9'un "Kumanda sınıfında Projeksiyon geçmiyor" notunun karşılığı).

**İkincil Strategy kullanımı:** `RaporBicimlendirici` (Markdown / CSV / konsol). Tek metotlu olduğu için ayrı sınıf hiyerarşisi kurulmaz, lambda/fonksiyon olarak geçilir (h7, Listing 3.7: *"Dil size lambda veriyorsa, en yalın araç çoğu zaman en iyisidir."*).

### Sonuçlar
**+** Doğruluk karşılaştırması tek satırla yapılır: aynı etiketli veri kümesi, iki farklı strateji takılarak koşturulur. Hocanın *"Aynı sepet, iki farklı algoritma"* örneğinin karşılığı: *aynı veri kümesi, iki farklı sınıflandırıcı.*
**+** LLM kotası bittiğinde ya da çevrimdışı çalışırken yalnızca takılan strateji değişir.
**−** İstemci (composition root) tüm stratejileri tanımak zorundadır; seçim yükü oraya geçer (h7'nin "dürüst not"u: *karar yok olmadı, tek bir noktaya taşındı*).
**−** Port sözleşmesi fazla zenginleşirse (ör. LLM'e özgü `istemAyarla()`) ISP ihlali doğar → port yalnızca `siniflandir()` + `adi()` ile sınırlı tutulur.

### Kullanılmazsa ne olur?
İSTER 1 doğrudan karşılanmaz. Ayrıca İSTER 4'teki doğruluk karşılaştırması için ya kod değiştirmek ya da iki ayrı sürüm bakımı yapmak gerekir.

---

## 3.6 Chain of Responsibility *(gerekçeli ek)*

### Ad
Sınıflandırma zinciri — `ZincirliSiniflandirici`.

### Problem
Kural tabanlı sınıflandırıcı ucuz ve hızlıdır ama kapsamı dardır; LLM geniştir ama yavaş, ücretli ve her zaman güvenilir değildir (h1, Stack Overflow 2025: *%66 "neredeyse doğru ama tam değil"*). Doğru politika şudur: **önce kural; kural eşleşmezse LLM; LLM'in güveni eşiğin altındaysa elle onay kuyruğu.** Bu politika use-case'e yazılırsa, use-case iki sınıflandırıcıyı da tanır ve İSTER 1'deki "tek porta bağlılık" bozulur.

### Çözüm
Her halka `SiniflandiriciPort`'u gerçekler; zincirin kendisi de aynı portu gerçekler. Böylece use-case **yalnızca ilk halkayı** — aslında yalnızca portu — tanır.

| Sınıf | Rolü |
|---|---|
| `IslemleriSiniflandir` | İstemci |
| `ZincirliSiniflandirici` | Zinciri kuran ve sırayla deneyen bileşik halka |
| `KuralTabanliSiniflandirici` | 1. halka (güven ≥ 0.9 ise durur) |
| `LlmSiniflandirici` (+ süslemeleri) | 2. halka (güven ≥ 0.6 ise durur) |
| `VarsayilanSiniflandirici` | Son halka — **daima yakalar**, `DIGER` + `elle_onay_bekliyor` döner |

```mermaid
classDiagram
    class SiniflandiriciPort {
        <<interface>>
        +siniflandir(islem) KategoriTahmini
    }
    class ZincirliSiniflandirici {
        -halkalar : List~SiniflandiriciPort~
        -guvenEsikleri : List~float~
        +siniflandir(islem) KategoriTahmini
    }
    class KuralTabanliSiniflandirici
    class LlmSiniflandirici
    class VarsayilanSiniflandirici {
        +siniflandir(islem) KategoriTahmini
    }
    class KararIzi {
        +denenenHalkalar : List~str~
        +kazananHalka : str
        +sure_ms : int
    }
    SiniflandiriciPort <|.. ZincirliSiniflandirici
    SiniflandiriciPort <|.. KuralTabanliSiniflandirici
    SiniflandiriciPort <|.. LlmSiniflandirici
    SiniflandiriciPort <|.. VarsayilanSiniflandirici
    ZincirliSiniflandirici o-- SiniflandiriciPort : halkalar
    ZincirliSiniflandirici ..> KararIzi : uretir
```

**Zincirin kurulumu** composition root'ta tek satırdır (h8-h9: `ilkHalka.sonraki(b).sonraki(c)` deseni):

```
zincir = ZincirliSiniflandirici([
    (kural_tabanli,  0.90),
    (maskeli_llm,    0.60),
    (varsayilan,     0.00),
])
```

### Sonuçlar
**+** Politika tek yerde, okunur biçimde durur; sırası ve eşikleri yapılandırmadan değişir.
**+** "LLM kapalı" senaryosu zinciri kısaltmakla çözülür — hiçbir sınıf değişmez.
**+** Maliyet kontrolü: işlemlerin çoğu (market, fatura, maaş) kural halkasında yakalanır, LLM yalnızca kalanına çağrılır. Hem performans hem gizlilik kazancı: **LLM'e giden veri miktarı azalır.**
**−** Hocanın uyarısı geçerlidir: *"uzun zincirlerde isteğin nerede takıldığını izlemek zorlaşır."* **Önlem:** her sınıflandırma bir `KararIzi` üretir (hangi halkalar denendi, kim kazandı, kaç ms) ve bu iz veritabanına yazılır; doğruluk raporu halka bazında kırılım verir.
**−** *"Zincirin sonunda kimse işlemezse istek sahipsiz kalır."* **Önlem:** `VarsayilanSiniflandirici` zincirin sonunda daima bulunur ve sözleşme testiyle zorlanır.
**−** Strategy ile Chain aynı arayüzü paylaştığı için "bu bir strateji mi zincir mi?" karışıklığı doğabilir → sınıf adı (`Zincirli...`) ve ADR-0010 bu ayrımı açıkça yazar.

### Kullanılmazsa ne olur?
Ya her işlem LLM'e gider (gereksiz maliyet, gereksiz gizlilik riski, yavaşlık), ya da yedekleme politikası use-case'in içine `if guven < 0.6` olarak sızar ve İSTER 1'in "tek port" kuralı delinir.

---

## 3.7 Decorator *(gerekçeli ek — İSTER 4'ün gizlilik ayağı)*

### Ad
Sınıflandırıcı süsleyicileri — maskeleme, önbellek, ölçüm, yeniden deneme.

### Problem
LLM sınıflandırıcısının çevresinde dört ayrı kesişen ilgi vardır: (1) **kişisel bilgilerin maskelenmesi** (İSTER 4), (2) aynı açıklamanın tekrar tekrar LLM'e gitmemesi için **önbellek**, (3) doğruluk ölçümü için **tahmin kaydı**, (4) ağ hatasında **yeniden deneme**. Bunların hepsi `LlmSiniflandirici` içine yazılırsa sınıf dört ayrı nedenden değişir (SRP ihlali) ve "maskeleme çağrıldı mı?" sorusunu test etmek LLM'i çağırmayı gerektirir.

### Çözüm
Her ilgi, aynı `SiniflandiriciPort`'u gerçekleyen ve içindekini saran bir sınıf olur (h10, Decorator).

| Sınıf | Rolü |
|---|---|
| `SiniflandiriciSusleyici` | Soyut süsleyici (`ic: SiniflandiriciPort` tutar) |
| `MaskeleyenSiniflandirici` | Süsleyici — IBAN, kart no, ad-soyad, telefon maskeler |
| `OnbellekliSiniflandirici` | Süsleyici — normalize açıklama anahtarıyla önbellek |
| `OlcumKaydedenSiniflandirici` | Süsleyici — tahmin + güven + süre kaydeder |
| `YenidenDeneyenSiniflandirici` | Süsleyici — üstel geri çekilmeli yeniden deneme |
| `LlmSiniflandirici` | Asıl bileşen |

```mermaid
classDiagram
    class SiniflandiriciPort {
        <<interface>>
        +siniflandir(islem) KategoriTahmini
    }
    class SiniflandiriciSusleyici {
        <<abstract>>
        #ic : SiniflandiriciPort
        +siniflandir(islem) KategoriTahmini
    }
    class MaskeleyenSiniflandirici {
        -maskeKurallari : List~MaskeKurali~
        +siniflandir(islem) KategoriTahmini
    }
    class OnbellekliSiniflandirici {
        -onbellek : Map
        +siniflandir(islem) KategoriTahmini
    }
    class OlcumKaydedenSiniflandirici {
        -olcumDeposu
        +siniflandir(islem) KategoriTahmini
    }
    class YenidenDeneyenSiniflandirici {
        -enFazlaDeneme : int
        +siniflandir(islem) KategoriTahmini
    }
    class LlmSiniflandirici
    SiniflandiriciPort <|.. SiniflandiriciSusleyici
    SiniflandiriciPort <|.. LlmSiniflandirici
    SiniflandiriciSusleyici <|-- MaskeleyenSiniflandirici
    SiniflandiriciSusleyici <|-- OnbellekliSiniflandirici
    SiniflandiriciSusleyici <|-- OlcumKaydedenSiniflandirici
    SiniflandiriciSusleyici <|-- YenidenDeneyenSiniflandirici
    SiniflandiriciSusleyici o-- SiniflandiriciPort : ic
```

### 3.7.1 Sarma sırası — ayrı bir mimari karardır (ADR-0011)

Hocanın h10'daki uyarısı projenin en kritik tek noktasıdır: *"Sarma sırası sonucu etkiliyorsa hata yapmak kolaydır."* Burada yanlış sıra **gizlilik ihlali** demektir.

```mermaid
flowchart LR
    UC["IslemleriSiniflandir (use-case)"] --> Z["ZincirliSiniflandirici"]
    Z --> KT["KuralTabanliSiniflandirici (yerel, HAM aciklamayi gorur)"]
    Z --> M["MaskeleyenSiniflandirici"]
    M --> O["OlcumKaydedenSiniflandirici"]
    O --> C["OnbellekliSiniflandirici"]
    C --> Y["YenidenDeneyenSiniflandirici"]
    Y --> L["LlmSiniflandirici (dis dunya / HTTPS)"]
    Z --> V["VarsayilanSiniflandirici"]
```

İki kural, gerekçeleriyle:

1. **Maskeleyici, zincirin tamamını değil yalnızca LLM dalını sarar.** Gerekçe: maskeleme bir "dış dünyaya çıkış" sınırıdır. Kural tabanlı sınıflandırıcı yerelde çalışır ve doğru eşleşme için ham açıklamaya ihtiyaç duyar; tüm zinciri maskeleseydik kural tabanlının doğruluğunu kendi elimizle düşürür, sonra da onu LLM ile karşılaştırırdık — ölçüm geçersiz olurdu.
2. **Maskeleyici, LLM dalının en dışındadır.** Gerekçe: önbellek maskeleyicinin *içinde* kalmalıdır ki önbellek anahtarı ve önbellekte saklanan metin de maskeli olsun. Sıra ters olsaydı ham IBAN'lar önbellek dosyasına ve ölçüm kayıtlarına sızardı — "maskeledik" sanırken kişisel veriyi kalıcı hale getirmiş olurduk. Aynı gerekçeyle `OlcumKaydeden` de maskeleyicinin içindedir.

Bu iki kural bir testle zorlanır: `test_maskeleme_sinirlari.py`, sahte bir LLM istemcisiyle giden isteği yakalar ve içinde IBAN/kart deseni ararsa testi kırmızıya düşürür; ayrıca önbellek dosyasını ve ölçüm tablosunu da aynı desenlerle tarar.

### Sonuçlar
**+** Gizlilik kuralı tek, küçük ve tek başına test edilebilir bir sınıfta durur; "maskelemeyi unutma" riski mimari olarak ortadan kalkar.
**+** Her süsleme bağımsızdır: önbellek kapatmak = kompozisyondan bir satır çıkarmak.
**+** Sözleşme testi süslenmiş kombinasyonlara da uygulanabilir (süsleyici, sardığıyla aynı arayüzü paylaşır) — Decorator'ın doğru uygulandığının kanıtı budur.
**−** Çok sayıda küçük sınıf ve iç içe kurulum okumayı zorlaştırır; kurulum tek bir fonksiyonda (`siniflandirici_kur()`) toplanır ve yorumlanır.
**−** Hata ayıklama derinleşir: yığın izi beş katman gösterir. **Önlem:** her süsleyici `adi()` metodunu zincirleyerek döndürür → log satırında `maskeleyen>olcum>onbellek>yeniden_deneyen>llm` yazar.
**−** Önbellek ile Command (kategori düzeltme) çakışır: kullanıcı bir kategoriyi düzelttiğinde o açıklamanın önbellek girdisi geçersizleştirilmelidir. Bu, `KategoriDuzeltildi` olayını dinleyen bir önbellek temizleyicisiyle çözülür ve ADR-0011'de **bilinçli takas** olarak yazılır (performans ↔ güncellik).

### Kullanılmazsa ne olur?
Maskeleme, önbellek, ölçüm ve yeniden deneme kodu `LlmSiniflandirici` içinde birikir; sınıf hocanın `ApplicationManager` karşı-örneğine (God Object, h10) benzemeye başlar. En kötüsü: maskeleme bir kod yolunda unutulduğunda bunu yakalayacak bir sınır kalmaz.

---

## 3.8 Observer *(gerekçeli ek — İSTER 3'ün ayrık adımlar ayağı)*

### Ad
İşleme hattı olay kanalı — `OlayKanali` ve dinleyiciler.

### Problem
İSTER 3 adımların ayrı olmasını istiyor: dosya izleme → içe aktarma → sınıflandırma → rapor. Doğrudan çağrıyla kurulursa `ButceKontrol`, `RaporUretici`'yi ve bildirim sınıfını tanır; yeni bir çıktı kanalı (e-posta, masaüstü bildirimi) eklemek bütçe modülünü açar. Hocanın `NotSistemi` karşı-örneği birebir uyar: *"Yeni alıcı eklemek için NotSistemi değiştirilmek zorunda."*

### Çözüm

| Sınıf | Rolü |
|---|---|
| `OlayKanali` | Olay kanalı (abone ol / abonelikten çık / yayınla) |
| `EkstreBulundu`, `EkstreIceAktarildi`, `IslemlerSiniflandirildi`, `ButceAsildi`, `ButceEsigeYaklasti`, `KategoriDuzeltildi` | Olaylar — **geçmiş zamanla** adlandırılır (h8-h9) |
| `EkstreIceAktar`, `ButceKontrol` vb. | Yayınlayan (Subject) |
| `RaporUretici`, `KonsolBildirimi`, `OlcumKaydedici`, `OnbellekTemizleyici`, `LogYazici` | Gözlemciler |

```mermaid
classDiagram
    class Olay {
        <<interface>>
        +zaman : datetime
        +adi() str
    }
    class EkstreIceAktarildi {
        +ekstreId : str
        +islemSayisi : int
        +yinelenenSayisi : int
    }
    class ButceAsildi {
        +kuralAdi : str
        +harcananKurus : int
        +limitKurus : int
    }
    class OlayKanali {
        -dinleyiciler : Map
        +aboneOl(olayTipi, dinleyici) void
        +abonelikBitir(olayTipi, dinleyici) void
        +yayinla(olay) void
    }
    class Dinleyici {
        <<interface>>
        +haberAl(olay) void
    }
    class RaporUretici {
        +haberAl(olay) void
    }
    class KonsolBildirimi {
        +haberAl(olay) void
    }
    class OnbellekTemizleyici {
        +haberAl(olay) void
    }
    Olay <|.. EkstreIceAktarildi
    Olay <|.. ButceAsildi
    Dinleyici <|.. RaporUretici
    Dinleyici <|.. KonsolBildirimi
    Dinleyici <|.. OnbellekTemizleyici
    OlayKanali o-- Dinleyici
    OlayKanali ..> Olay : yayinlar
```

**Olay akış tablosu** (hocanın "akış tek yerde görünmez" uyarısına karşı belgelenmiş önlem — bu tablo dokümantasyonda zorunludur):

| Olay | Yayınlayan | Dinleyenler |
|---|---|---|
| `EkstreBulundu` | `KlasorIzleyici` | `EkstreIceAktar` |
| `EkstreIceAktarildi` | `EkstreIceAktar` | `IslemleriSiniflandir`, `LogYazici` |
| `IslemlerSiniflandirildi` | `IslemleriSiniflandir` | `ButceKontrol`, `OlcumKaydedici` |
| `ButceEsigeYaklasti` | `ButceKontrol` | `KonsolBildirimi` |
| `ButceAsildi` | `ButceKontrol` | `RaporUretici`, `KonsolBildirimi` |
| `KategoriDuzeltildi` | `KomutGecmisi` | `OnbellekTemizleyici`, `OlcumKaydedici` |

### Sonuçlar
**+** Yeni bir dinleyici (ör. aylık özet üretici) eklemek **hiçbir mevcut sınıfı değiştirmez** — hocanın `BursServisi` örneğinin karşılığı.
**+** Adımların ayrılığı (İSTER 3) kodla kanıtlanır: `ButceKontrol` içinde `RaporUretici` kelimesi geçmez.
**+** Decorator'ın önbellek/güncellik sorununu çözen temizleyici, kimseyi tanımadan devreye girer.
**−** *"Akış tek yerde görünmez"*: çözüm, yukarıdaki olay tablosu + 4+1 Süreç görünümündeki sıra diyagramlarıdır.
**−** Abonelikten çıkmayı unutmak sızıntı yaratır; kanal uygulamanın kapanışında tüm abonelikleri sonlandırır ve testler abone sayısını doğrular.
**−** **Kapsam sınırı:** kanal **süreç içi ve senkrondur**; mesaj kuyruğu yazılımı kullanılmaz (h11: *"küçük sistemlerde program içi bir sınıf"*). Yani "olay güdümlü mimari" iddiası tek süreçle sınırlıdır ve ADR-0012'de böyle yazılır.
**−** Dinleyicilerin sırasına güvenilmez; testler sıra bağımsız yazılır.

### Kullanılmazsa ne olur?
Hat adımları birbirini doğrudan çağırır; rapor üretimi yavaşsa içe aktarma bekler, yeni bir bildirim kanalı bütçe modülünü açar ve İSTER 3'ün "adımlar ayrıdır" maddesi yalnızca metot ayrımı düzeyinde kalır, bağımlılık düzeyinde sağlanmaz.

---

## 3.9 Composite *(gerekçeli ek — iki ayrı yerde)*

### Ad
(a) Bileşik seçiciler (§3.2 içinde), (b) Kategori ağacı.

### Problem (b — kategori ağacı)
Kategoriler düz bir liste değildir: *Gıda* altında Market, Restoran, Kafe; *Ulaşım* altında Akaryakıt, Toplu Taşıma, Taksi vardır. Kullanıcı "Gıda bütçem aylık 6.000 TL" dediğinde kural, alt kategorilerin **tamamını** kapsamalıdır. Ağaç olmadan bu, kuralın içinde elle yazılan bir kategori listesine döner ve yeni bir alt kategori eklendiğinde bütün kurallar güncellenmek zorunda kalır (sessizce eksik raporlama).

### Çözüm

| Sınıf | Rolü |
|---|---|
| `KategoriDugumu` | Bileşen (arayüz): `ad()`, `kapsiyorMu(kategori)`, `toplam(islemler)` |
| `Kategori` | Yaprak |
| `KategoriGrubu` | Bileşik — alt düğümleri vardır |
| `KategoriSecici` | İstemci — `kapsiyorMu()` sorar |
| `RaporUretici` | İstemci — girintili ağaç çıktısı için `toplam()` sorar |

```mermaid
classDiagram
    class KategoriDugumu {
        <<interface>>
        +ad() str
        +kapsiyorMu(kategori) bool
        +toplamKurus(islemler) int
        +yazdir(girinti) str
    }
    class Kategori {
        -ad : str
        +kapsiyorMu(kategori) bool
        +toplamKurus(islemler) int
    }
    class KategoriGrubu {
        -ad : str
        -altDugumler : List~KategoriDugumu~
        +ekle(dugum) KategoriGrubu
        +kapsiyorMu(kategori) bool
        +toplamKurus(islemler) int
    }
    KategoriDugumu <|.. Kategori
    KategoriDugumu <|.. KategoriGrubu
    KategoriGrubu o-- KategoriDugumu : altDugumler
```

Aynı metot hem tek kategoriye hem bütün ağaca sorulabilir — hocanın *"Kaç öğrenci var?"* sorusunun `toplamKurus()` karşılığı. Rapor çıktısı doğrudan bu yapıdan üretilir:

```
Ocak 2026 toplam gider              [ 12.480 TL ]
  Gida                              [  5.930 TL ]  (limit 6.000 - %99 UYARI)
    Market                          [  3.240 TL ]
    Restoran                        [  1.890 TL ]
    Kafe                            [    800 TL ]
  Ulasim                            [  2.150 TL ]
```

### Sonuçlar
**+** Yeni alt kategori eklemek hiçbir kuralı değiştirmez; üst kategori bütçesi otomatik kapsar.
**+** Raporun girintili özeti kalıbın doğal çıktısıdır, ayrı kod yazılmaz.
**−** *"Yaprak ve grubun ortak arayüzünü bulmak her zaman kolay değil"* (h10): `toplamKurus` her ikisi için anlamlıdır ama `ekle()` yalnızca grupta vardır → `KategoriDugumu` arayüzüne `ekle()` **konmaz** (aksi halde yaprakta "desteklenmiyor" hatası doğar; bu bir LSP/ISP ihlalidir).
**−** Ağaç derinliği iki seviyeyle sınırlandırılır; daha derini kullanıcı için anlaşılmaz hale gelir.

### Kullanılmazsa ne olur?
Üst kategori bütçeleri ya hiç desteklenmez ya da kurallarda elle yazılmış kategori listeleriyle taklit edilir; yeni bir alt kategori eklendiğinde bütçe raporu sessizce eksik hesaplar — fark edilmesi en zor hata türü.

---

## 3.10 Factory — kayıt defteri (registry) biçiminde *(sınırlı)*

### Ad
`EkstreOkuyucuSecici`.

### Problem
"Bu dosyayı hangi adaptör okuyacak?" kararı içe aktarma use-case'inde bir `if uzanti == ".csv" and banka == ...` zincirine dönme eğilimindedir.

### Çözüm ve dürüst not
Kayıtlı adaptörler sırayla `destekliyorMu(dosya)` sorusuna cevap verir; **ilk destekleyen** seçilir. Seçim, dosya uzantısı + ilk satırın (başlık imzasının) birlikte sınanmasıyla yapılır — yalnızca uzantıya bakmak yetmez, çünkü üç banka da `.csv` üretir.

```mermaid
classDiagram
    class EkstreOkuyucuSecici {
        -okuyucular : List~EkstreOkuyucu~
        +kaydet(okuyucu) void
        +sec(dosya) EkstreOkuyucu
    }
    class EkstreOkuyucu {
        <<interface>>
        +destekliyorMu(dosya) bool
        +oku(dosya) Iterable~HamIslem~
    }
    class GarantiCsvAdaptoru
    class PdfEkstreAdaptoru
    class DesteklenmeyenBicimHatasi
    EkstreOkuyucuSecici o-- EkstreOkuyucu : okuyucular
    EkstreOkuyucu <|.. GarantiCsvAdaptoru
    EkstreOkuyucu <|.. PdfEkstreAdaptoru
    EkstreOkuyucuSecici ..> DesteklenmeyenBicimHatasi : atar
```

**Dürüst sınıflandırma:** Bu, GoF'un kalıtım tabanlı **Factory Method**'u değil, onun sadeleştirilmiş biçimi olan bir **kayıt defteri / basit fabrika**dır. Hocanın h7'deki uyarısı — *"2 varyant var, 3.sü ufukta yok → düz if çoğu zaman daha dürüst bir çözümdür"* ve *"her ürün için bir de fabrika sınıfı, sınıf sayısı iki katına çıkar"* — burada doğrudan uygulanır: her adaptör için ayrı bir fabrika sınıfı **yazılmaz**. ADR-0008'de bu sadeleştirme açıkça belirtilir; kalıp adı, olduğundan büyük gösterilmez.

**Sınıflandırıcı için fabrika kurulmaz:** seçim composition root'ta tek satırdır. Hocanın "tek gerçeklemeli arayüz / gereksiz yaratma zinciri" uyarısı gereği `SiniflandiriciFabrikasi` bilinçli olarak yazılmamıştır.

### Sonuçlar
**+** Yeni adaptör = kayıt listesine bir satır; use-case değişmez.
**−** Sıra önemlidir (genel CSV okuyucu en sona konmalıdır), bu kurulum kodunda yorumla belirtilir.
**−** Hiçbir adaptör desteklemezse açık bir hata (`DesteklenmeyenBicimHatasi`) atılır ve dosya `islenemedi/` klasörüne taşınır — sessiz atlama yoktur.

---

## 3.11 Builder *(sınırlı — iki yerde, Director yok)*

### Problem
`ButceRaporu` sekiz alan taşır: dönem, hesap(lar), kategori kırılımı, kural değerlendirmeleri, eşik, para birimi, maskeleme durumu, çıktı biçimi. Çoğu isteğe bağlıdır. Hocanın teleskop kurucu problemi (h7) birebir oluşur: `ButceRaporu(donem, hesap, True, False, True, "TRY", None, "md")` okunmaz ve parametre sırası karışırsa derleyici uyarmaz.

### Çözüm
`ButceRaporuBuilder` — zorunlu alanlar (dönem) kurucuda, isteğe bağlılar zincirleme metotlarda; `olustur()` **değişmez (immutable)** rapor döndürür.

```mermaid
classDiagram
    class ButceRaporuBuilder {
        -donem : Donem
        -kategoriKirilimi : bool
        -uyariEsigiYuzde : int
        -bicim : str
        +kategoriKirilimiEkle() ButceRaporuBuilder
        +sadeceAsimlar() ButceRaporuBuilder
        +bicim(ad) ButceRaporuBuilder
        +olustur() ButceRaporu
    }
    class ButceRaporu {
        +donem : Donem
        +degerlendirmeler : List~ButceDegerlendirmesi~
        +toplamKurus : int
        +asimVarMi() bool
    }
    ButceRaporuBuilder ..> ButceRaporu : uretir
```

İkinci kullanım: `KuralBuilder` — bütçe kurallarının okunur kurulumu (`KuralBuilder("Market").kategori(MARKET).aylikLimit(3000).uyariEsigi(80).olustur()`), böylece YAML okuyucu ve testler aynı akıcı API'yi kullanır.

**Director kullanılmaz.** Gerekçe (h7): *"Aynı birkaç kombinasyon tekrar tekrar isteniyorsa; yoksa atlayın — Builder tek başına yeterlidir."* Projede rapor tarifleri CLI argümanlarından geldiği için sabit tarif kümesi yoktur. Bu "eksiltme" kararı ADR-0013'e yazılır.

### Sonuçlar
**+** Rapor nesnesi değişmezdir; alanlar `final`, kurucu `private`.
**+** "Dönemsiz rapor" yazılamaz — zorunlu alan kurucudadır.
**−** Her ürün için ikinci bir sınıf. İki yerle sınırlı tutulmuştur; 2–3 alanlı hiçbir sınıf için Builder yazılmaz (*"dört parametreli bir sınıf için Builder yazmak, çekiçle sinek öldürmektir"*, h7).

---

## 3.12 Iterator *(sınırlı — yeni sınıf üretmez)*

### Problem
Bir yıllık ekstre 20.000 satır olabilir. `oku()` tüm satırları bir listede döndürürse bellek gereksiz şişer ve ilk hata ancak dosya bitince görülür. Ayrıca use-case, verinin CSV satırında mı PDF tablosunda mı durduğunu bilmemelidir (h10: *"ana kod verinin nasıl tutulduğunu bilip ona göre gezmeye kalkarsa o veri yapısına göbekten bağlanır"*).

### Çözüm
`EkstreOkuyucu.oku()` bir `Iterable[HamIslem]` döndürür ve adaptörler **tembel (lazy)** üretir. İçe aktarma use-case'i yalnızca `for ham in okuyucu.oku(dosya):` yazar.

**Dürüst sınırlama:** hocanın *"Basit bir liste için kendi yineleyicini yazmana gerek yok; dilin hazır"* uyarısı gereği **özel bir Iterator sınıfı yazılmaz**; dilin hazır üreteç/`Iterable` mekanizması kullanılır. Kalıp, sözleşmede (dönüş tipinde) yaşar, kod tabanında yeni sınıf olarak değil. Aynı ilke `IslemDeposu.bul()` için de geçerlidir.

### Sonuçlar
**+** Bellek kullanımı dosya boyutundan bağımsızdır; büyük ekstrede ilk hatalı satır hemen raporlanır.
**+** Depo gerçeklemesi değişirse (dosya → SQLite) use-case döngüsü değişmez.
**−** Tembel okuma sırasında dosya tanıtıcısının yaşam süresi yönetilmelidir (`with` bloğu / context manager); aksi halde kaynak sızar. Sözleşme testinde dosyanın kapandığı doğrulanır.
**−** Tembel akış üzerinde iki kez gezilemez; sayım gerektiğinde akış tüketilirken sayaç tutulur.

---

## 3.13 Kullanılmayan kalıplar — "kullanılmadı, çünkü ..."

> Hocanın ölçütü: *"sizden bir kalıbın UML'ini ezberden çizmeniz değil, uygun olmayan bir öneriyi savunulabilir biçimde reddetmeniz beklenir"* (h7). Aşağıdaki redler bilinçlidir ve her biri ADR'lerin "Değerlendirilen seçenekler / Reddedilen alternatifler" bölümünde yer alır (h4-h5, arc42 Bölüm 9).

| Kalıp | Nerede akla geldi? | **Kullanılmadı, çünkü ...** | Ne zaman yeniden bakılır? |
|---|---|---|---|
| **Singleton** | Ayarlar, LLM istemcisi, veritabanı bağlantısı, log | Hocanın üç uyarısı da projeye birebir uyar: *gizli küresel değişken*, *test etmek zor — testler birbirinin bıraktığı durumu görür*, *en çok yanlış kullanılan kalıp* (h8-h9). Tek örnek ihtiyacı **bağımlılık enjeksiyonuyla** karşılanır: nesne composition root'ta bir kez kurulur, ihtiyaç duyanlara kurucudan verilir. Bu, "tek örnek" garantisini bozmadan test izolasyonunu korur. `LlmSiniflandirici` Singleton olsaydı maskeleme davranışını sahte istemciyle doğrulamak imkânsızlaşırdı. | Çok süreçli bir mimariye geçilirse — ki geçilmeyecek. |
| **State** | Ekstre işleme yaşam döngüsü (Bulundu → İçe aktarıldı → Sınıflandırıldı → Raporlandı), bütçe durumu (Normal → Eşiğe yaklaştı → Aşıldı) | Hocanın kendi sınırı geçerli: *"İki-üç basit durum ve tek metot varsa bir if yeterlidir; durum sayısı kadar sınıf oluşur"* (h10). Ekstre akışında **davranış duruma göre değişmiyor**, yalnızca akış ilerliyor; "aynı olay, duruma göre farklı davranış" koşulu sağlanmıyor. Durum bir `enum` alanı + idempotency kontrolüyle temsil edilir. Bütçe durumu ise `ButceDegerlendirmesi` içinde hesaplanan bir değerdir, davranış taşımaz. | "Yarım işlenmiş ekstreyi kaldığı yerden sürdürme" ve "duruma göre farklı yeniden deneme politikası" istenirse — ADR-0012'ye not düşüldü. |
| **Template Method** | `AbstractCsvEkstreOkuyucu`'daki ortak CSV akışı | Yapı Template Method'a benzer ama **değişen tek şey sütun eşlemesidir** ve bu bir veri parçasıdır. Kalıtımla değil yapılandırmayla çözülür (*"yapılandırma koddan çıkarılırsa kod farklı senaryolara daha esnek uyarlanabilir"*, h2-h3 DRY). Soyut sınıfı "Template Method uyguladık" diye sunmak, hocanın uyardığı **adı olmayan/olduğundan büyük gösterilen kalıp** hatası olurdu. | Bankalar yalnızca sütun eşlemesiyle değil, akış sırasıyla da ayrışırsa. |
| **Abstract Factory** | Banka başına "okuyucu + yazıcı + doğrulayıcı" ailesi | Ürün **ailesi** yok: banka başına tek ürün (okuyucu) var. Abstract Factory, birbirine uyumlu çoklu ürün ailesi gerektirir; burada olmayan bir problemi çözmek olurdu. | Ekstre yazma/dışa aktarma da banka biçiminde yapılacaksa. |
| **Prototype** | `Islem` kopyalama | `Islem` ve `HamIslem` değişmez (immutable) değer nesneleridir; kopyalanacak pahalı veya derin yapı yok. Kopya gerektiğinde dilin `replace`/`copy` mekanizması yeterli. | — |
| **Bridge** | Sınıflandırma ↔ model sağlayıcı; ekstre biçimi ↔ dosya kaynağı | Bridge, soyutlama ve gerçeklemenin **iki boyutta birden** bağımsız değişmesini gerektirir. Burada tek boyut var (kaynak biçimi). Adapter + Strategy ikilisi yetiyor; Bridge eklemek hocanın *"yaratma zinciri / gereksiz katman"* anti-kalıbı olurdu. | Aynı ekstre biçimi hem yerel dosyadan hem banka API'sinden gelecekse. |
| **Flyweight** | `Kategori` nesnelerinin paylaşımı | Nesne sayısı küçük (ayda ~500 işlem, ~20 kategori); bellek baskısı yok. `Kategori` zaten enum/sabit olarak paylaşılıyor — bu bir kalıp uygulaması değil, dilin doğal davranışı. Kalıp olarak iddia etmek şişirme olur. | — |
| **Proxy** | LLM çağrısını sarma, tembel yükleme, önbellek | İhtiyaç **Decorator** ile karşılanıyor. Fark **niyettedir**: Proxy erişimi *denetler/geciktirir* (uzak nesne, yetki, tembel yükleme); Decorator davranış *ekler*. Bizde erişim denetimi veya uzak nesne temsili yok; önbellek ve yeniden deneme birer davranış eklemesidir. İkisini de iddia etmek aynı yapıya iki ad vermek olurdu. | Çok kullanıcılı ve yetki denetimli bir sürüm çıkarsa. |
| **Mediator** | Hat adımlarının koordinasyonu | Bileşenler zaten `OlayKanali` üzerinden konuşuyor; N-N karmaşık karşılıklı konuşma yok, tek yönlü bir akış var. Araya bir Mediator koymak hocanın uyardığı **God Object**'e giden yoldur. | Adımlar birbirine karşılıklı soru sormaya başlarsa. |
| **Memento** | Geri alma | `Command` içindeki `oncekiKategori`/`oncekiKaynak` alanları, Memento'nun minimal hâlidir ve yeterlidir. Tam durum anlık görüntüsü almak (bütün işlem nesnesini saklamak) kişisel finans verisinde depolama ve şema maliyeti getirir, karşılığında bir şey kazandırmaz. | Geri alınacak işlem birden çok alanı birden değiştirmeye başlarsa (ör. işlem birleştirme/bölme). |
| **Visitor** | İşlemler üzerinde farklı hesaplamalar | `Islem` hiyerarşisi yok — tek bir tip var. Visitor, kararlı bir nesne hiyerarşisi üzerine sık sık yeni operasyon eklendiğinde değer üretir. Yeni hesaplamalar `IslemSecici` + saf fonksiyonlarla ekleniyor; Visitor fazladan iki arayüz getirir, hiçbir şey çözmez. | — |
| **Interpreter** | Bütçe kurallarının YAML/metin ifadesi | Kullanıcı kendi kural **dilini** yazmıyor; kurallar sabit bir YAML şemasından `IslemSecici` ağacına çevriliyor. Bu bir ayrıştırıcı eşlemesidir, dil yorumlayıcısı değil. Interpreter iddia etmek, basit bir YAML okuyucuyu olduğundan büyük göstermek olurdu. | Kullanıcıya `kategori = MARKET AND tutar > 500` gibi serbest bir kural dili verilirse — **o zaman Interpreter doğru kalıptır** ve ADR-0006 yeniden açılır. |

**Ayrıca reddedilen iki "fazlalık" önerisi:**

- **Sınıflandırıcı için ayrı fabrika hiyerarşisi** — seçim tek satır; "tek gerçeklemeli arayüz bir soyutlama değil, fazladan bir dosyadır" (h7).
- **İşleme hattındaki tek gerçeklemeli adımlar için port açmak** — `KlasorIzleyici`'nin ikinci bir gerçeklemesi gündemde olmadığı için arayüz açılmadı; ihtiyaç doğduğunda açılır. Bu, hocanın "eksiltme, eklemekten daha değerli bir karardır" ilkesinin uygulanmasıdır.

---

## 3.14 Kalıp enflasyonuna karşı savunma

Hocanın en sert uyarıları kalıpların **gereksiz** kullanımına ilişkindir (h7, h10: *"Yanlış yerdeki kalıp bir anti-kalıptır"*, *"Yapay zeka iyi mühendislik görüntüsü veren yapıyı üretmeye eğilimlidir — istenmemiş olsa bile"*). 13 kalıp çok görünebilir; bu yüzden her biri aşağıdaki **üç soruluk süzgeçten** geçirilmiştir ve süzgeci geçemeyen 12 kalıp §3.13'e düşmüştür.

**Süzgeç:**
1. Bu kalıbın çözdüğü problem projede **şu anda** var mı (ileride değil)?
2. En az **iki gerçek varyant** var mı — yoksa tek gerçeklemeli bir arayüz mü üretiyorum?
3. Getirdiği sınıf sayısı, çözdüğü problemin bedelinden **küçük** mü?

| Kalıp | Varyant sayısı (gerçek) | Eklediği sınıf | Süzgeç sonucu |
|---|---|---|---|
| Repository | 2 gerçekleme (SQLite, Bellek) × 4 port | ~10 | Geçti — test edilebilirlik zorunlu |
| Specification | 7 seçici + 3 birleştirici | ~11 | Geçti — kurallar sürekli değişiyor |
| Command | 4 komut + geçmiş | ~6 | Geçti — geri alma istergede var |
| Adapter | 4 biçim | ~6 | Geçti — istergede var |
| Strategy | 3 gerçekleme | 0 (portlar zaten var) | Geçti — İSTER 1 |
| Chain | 3 halka | 2 | Geçti — maliyet + yedekleme politikası |
| Decorator | 4 süsleme | 5 | Geçti — gizlilik sınırı |
| Observer | 5 dinleyici | 3 | Geçti — İSTER 3 |
| Composite | 2 kullanım | 2 | Geçti — üst kategori bütçesi |
| Factory (registry) | 4 adaptör | 1 | Geçti (sadeleştirilmiş biçimde) |
| Builder | 2 kullanım | 2 | Sınırda — Director atıldı |
| Iterator | — | **0** | Geçti — yeni sınıf üretmiyor |
| Facade | 1 | 1 (ince) | Sınırda — iş mantığı yasağıyla kabul |

**Facade'ın kabul koşulu (ADR-0014):** `FinansAjaniUygulamasi` yalnızca (a) olay kanalını kurar, (b) use-case'leri sırayla çağırır, (c) `IceAktarmaSonucu` döndürür. İçinde hiçbir iş kuralı, hiçbir SQL, hiçbir kategori mantığı bulunmaz ve **60 satırı geçmez**. Bu sınır kod incelemesi kontrol listesine madde olarak yazılır; hocanın *"ön yüz her işi üstlenip 'her şeyi bilen' dev bir sınıfa dönüşebilir (God Object)"* uyarısına karşı somut önlemdir.

---

## 3.15 Sık karıştırılan kalıp çiftleri (savunmada sorulabilir)

| Çift | Projedeki ayrım |
|---|---|
| **Adapter ↔ Facade** | `GarantiCsvAdaptoru` tek bir kaynağın arayüzünü *bizim beklediğimiz* arayüze çevirir — amaç **uyum**. `FinansAjaniUygulamasi` birçok use-case'in önüne *yeni ve daha basit* bir arayüz koyar — amaç **sadeleştirme**. |
| **Decorator ↔ Composite** | `MaskeleyenSiniflandirici` **tek** bir sınıflandırıcıyı sarar ve ona özellik ekler. `VeSecici` **birçok** çocuğu toplar ve onları tek nesne gibi gösterir. |
| **Decorator ↔ Proxy** | İkisi de aynı arayüzü sarar; fark niyettedir. Bizde davranış **eklenir** (maskele, önbellekle, ölç) — erişim denetlenmez veya geciktirilmez. Bu yüzden Decorator. |
| **Strategy ↔ State** | Strategy'de algoritmayı **dışarıdaki istemci seçer** ve nesne bunu bilmez (`SiniflandiriciPort` composition root'ta takılır). State'te bir sonraki davranışı **nesnenin kendi durumu belirler** (`zilCaldi()` sıradaki durumu döndürür). Projede seçim her zaman dışarıdan yapılır → Strategy; durumlar davranış değiştirmediği için State kullanılmadı (§3.13). |
| **Strategy ↔ Chain** | `ZincirliSiniflandirici` aynı zamanda bir stratejidir; farkı, **tek bir algoritma çalıştırmak yerine birden çok stratejiyi sırayla denemesidir**. Bu yüzden ikisi çatışmaz, biri diğerinin içinde yaşar. |
| **Factory Method ↔ Strategy** | Factory'de nesneyi üst sınıf/seçici **yaratır** (hangi adaptör?); Strategy'de nesne Context'e **dışarıdan verilir** (hangi sınıflandırıcı?). Projede ekstre okuyucusu yaratılır, sınıflandırıcı enjekte edilir. |
| **Command ↔ Memento** | Command *ne yapıldığını* nesneleştirir; Memento *durumun kopyasını* alır. Bizde komut, geri almaya yetecek minimum delta'yı taşır — ayrı Memento kurulmaz. |

---

## 3.16 Kalıpların isterlerle eşleşmesi (izlenebilirlik tablosu)

| İSTER | Karşılayan kalıp(lar) | Kanıt |
|---|---|---|
| 1 — Tek sınıflandırıcı portu, DIP, aynı sözleşme testi | Strategy (+ Chain, + Repository) | `tests/sozlesme/test_siniflandirici_sozlesmesi.py` iki gerçeklemeye de uygulanır; use-case'te "llm"/"kural" kelimesi geçmez |
| 2 — Repository, Specification, Command, Adapter | §3.1–§3.4 | Her biri için sınıf diyagramı + sözleşme testi |
| 3 — Ayrık hat adımları + idempotent içe aktarma | Observer (adım ayrımı), Adapter + Repository (iki düzeyli idempotency anahtarı) | `test_idempotentlik.py`: aynı ekstre ve çakışan tarihli ikinci ekstre senaryoları |
| 4 — Doğruluk ölçümü + gizlilik/maskeleme | Strategy (karşılaştırma), Decorator (maskeleme + ölçüm), Command (gerçek alandan etiket) | `test_maskeleme_sinirlari.py` (istek gövdesi + önbellek + ölçüm tablosu taranır), `dogruluk_raporu.py` |
| 5 — C4, 4+1, trade-off tablosu, ≥4 ADR | Tüm kalıplar | Her kalıp için Mermaid sınıf diyagramı (Mantıksal görünüm), olay/sıra diyagramları (Süreç görünümü), §3.0.3 (Geliştirme görünümü), ADR-0005…ADR-0014 |
