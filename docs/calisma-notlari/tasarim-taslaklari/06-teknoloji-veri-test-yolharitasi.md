# Bölüm 5 — Teknoloji Yığını, Veri Modeli, Test Stratejisi, Yol Haritası ve Kapsam

> Bu bölüm, mimari kararların (Clean Architecture, DIP, Repository, Specification, Command, Adapter) *nasıl çalışan koda dönüşeceğini* anlatır. Her karar, hocanın ders sunumlarındaki kavrama parantez içinde bağlanmıştır. Bölümün çıktıları arc42'nin **Bölüm 2 (Kısıtlar)**, **Bölüm 4 (Çözüm Stratejisi)**, **Bölüm 7 (Dağıtım Görünümü)**, **Bölüm 10 (Kalite Gereksinimleri)** ve **Bölüm 11 (Riskler)** bölümlerine beslenir (h4-h5, arc42 şablonu).

---

## 5.1 Teknoloji Yığını

### 5.1.1 Dil ve çalışma zamanı kararı

Hocanın kuralı: *"Tek seçenekle verilen karar, karar değildir: en az iki seçenek karşılaştırın"* (h12, karar verme dört adım). Bu yüzden dil seçimi bir **karar tablosu** ile verilir ve `ADR-0008` olarak kaydedilir.

**Öncelikler (h12, "önce en önemli üç niteliği seçin"):**
1. **Test edilebilirlik** — iki sınıflandırıcının doğruluğu etiketli veriyle, veritabanı ve ağ olmadan ölçülebilmeli (İster 4).
2. **Değiştirilebilirlik** — yeni banka ekstre biçimi eklemek en çok 3 dosya değiştirmeli (İster 2, Adapter).
3. **Basitlik / bitirilebilirlik** — tek kişilik dönem projesi; kurulum yükü düşük olmalı.

| Seçenek | 1. Test edilebilirlik | 2. Değiştirilebilirlik | 3. Basitlik | Ekstre/PDF/LLM ekosistemi |
|---|---|---|---|---|
| **A. Java 21 + Maven** | `+` JUnit 5 + parametrik sözleşme testi birinci sınıf | `+` arayüz/DI ders örnekleriyle birebir | `−` Maven/Gradle kurulumu, çok dosya, uzun yazım | `o` PDFBox var, CSV için OpenCSV, LLM için elle HTTP |
| **B. Python 3.12** | `+` `pytest` parametrizasyonu, `Protocol` ile port, sahte nesne yazımı çok ucuz | `+` `Protocol` (yapısal arayüz) + kurucudan enjeksiyon | `+` stdlib'de `csv`, `sqlite3`, `decimal`, `hashlib`, `tomllib`; bağımlılık sayısı çok az | `+` `pdfplumber`, `watchdog`, `httpx` olgun |
| **C. C# / .NET 8** | `+` xUnit güçlü | `+` arayüz + DI konteyneri hazır | `o` Windows dışında kurulum yükü, proje dosyaları | `o` PDF için ticari kütüphaneler baskın |

**KARAR: B — Python 3.12.**
**Gerekçe:** Birinci önceliğimiz (test edilebilirlik) üç seçenekte de karşılanıyor; ayrımı üçüncü öncelik yapıyor. Python'da **standart kütüphane**, CSV okuma, SQLite kalıcılığı, hash hesaplama ve yapılandırma okumayı dışarıdan tek bir paket eklemeden karşılıyor — bu, *"Tekerleği yeniden icat etmek"* ve *"gereksiz bağımlılık"* anti-kalıplarının ikisinden de aynı anda kaçınmamızı sağlıyor (h10, 4.11.4 Reinventing the Wheel). Ayrıca mimari dokümantasyonumuzun C4 Konteyner diyagramında teknoloji etiketi olarak zaten `Python 3.12` kullanılacak (h6, Figure 3.24 "Technology" alanı).

**Reddedilen seçeneğin bedeli açıkça yazılır (h12, "Vazgeçtiğiniz şeyi yazın"):** Hocanın tüm kod örnekleri Java'dır. Bu yüzden raporda bir **kavram eşleme tablosu** verilecektir, böylece ders örnekleriyle kod arasındaki köprü kaybolmaz:

| Derste (Java) | Projede (Python) | Not |
|---|---|---|
| `interface Siniflandirici` | `class Siniflandirici(Protocol)` | Yapısal arayüz; `implements` yazmaya gerek yok |
| `abstract class` | `ABC` + `@abstractmethod` | Ortak kod paylaşılacaksa (h2-h3, abstract/interface seçim kuralı) |
| `SiparisServisi(Veritabani db)` | `def __init__(self, depo: IslemDeposu)` | Kurucudan enjeksiyon = DIP (h2-h3, DIP İYİ örneği) |
| `new SahteDb()` | `SahteIslemDeposu()` | Test sahte nesnesi |
| `@Override` | aynı adlı metot | LSP sözleşmesi testle korunur |
| `final` alan | `@dataclass(frozen=True)` | Değer nesnesi değişmezliği |

### 5.1.2 Kütüphaneler

Kural: **her dış kütüphane kendi sarmalayıcı sınıfının arkasına alınır** — hocanın *"bileşenler arası net sınırlar / crack stopper: dış kütüphaneleri kendi sınıflarınızla sarın"* maddesi (h2-h3, 2.2.4). Hiçbir dış kütüphane `alan/` (domain) ve `uygulama/` (use-case) paketlerinde `import` edilmez; bu kural **otomatik testle** zorlanır (bkz. §5.3.5).

| İhtiyaç | Seçim | Katman | Gerekçe | Sarmalayıcı / Adaptör |
|---|---|---|---|---|
| CSV okuma | `csv` (stdlib) | altyapı | Sıfır bağımlılık, ekstre CSV'leri basit | `CsvEkstreOkuyucu` |
| PDF ekstre okuma | `pdfplumber` | altyapı | Tablo çıkarımı en olgun; metin tabanlı PDF yeterli | `PdfEkstreOkuyucu` |
| Kalıcılık | `sqlite3` (stdlib) | altyapı | Tek dosya, kurulum yok, SQL doğrudan; ORM yok (bkz. §5.2.5) | `SqliteIslemDeposu` |
| Para | `decimal.Decimal` (yalnız sınırda) + **kuruş tamsayı** (içeride) | alan | `float` ile para tutulmaz; yuvarlama hatası = sessiz veri bozulması | `Para` değer nesnesi |
| Hash / parmak izi | `hashlib` (stdlib) | alan + altyapı | SHA-256; idempotentlik anahtarı (İster 3) | — |
| Dosya izleme | `watchdog` | altyapı | İşletim sistemi dosya olayı; **yedeği:** `TaramaliIzleyici` (polling), aynı port | `DosyaIzleyiciAdaptoru` |
| LLM çağrısı | `httpx` (ham REST) | altyapı | Sağlayıcı SDK'sı yerine ham HTTP: bağımlılık ve sürpriz yüzeyi küçük, test için yanıt kaydı kolay | `LlmIstemcisi` → `LlmSiniflandirici` |
| Yapılandırma | `tomllib` (stdlib) | altyapı | Kategori anahtar kelimeleri, bütçe limitleri, banka kolon eşlemeleri koda gömülmez (h2-h3, DRY'ın "Yapılandırmalar" maddesi) | `TomlAyarOkuyucu` |
| CLI | `argparse` (stdlib) | arayüz | Giriş adaptörü; `typer`/`click` gereksiz bağımlılık | `cli.py` |
| Test | `pytest`, `pytest-cov` | test | Parametrik sözleşme testi, fixture | — |
| Diyagram | PlantUML + Structurizr DSL | dokümantasyon | Metinden diyagram; depoda sürümlenir (h6, doc-as-code / diagrams-as-code) | — |
| Belge | AsciiDoc + Asciidoctor | dokümantasyon | Tek kaynaktan PDF/HTML; `include::` ile kod ve diyagram gömme (h6, 3.5.1) | — |

**Toplam dış çalışma-zamanı bağımlılığı: 3** (`pdfplumber`, `watchdog`, `httpx`). Hocanın *"Gereksiz karmaşıklık"* uyarısına (h7, 4.11) karşı somut bir sayı; trade-off tablosunda bu sayı bir ölçüt olarak kullanılacak.

### 5.1.3 Harici servise bağımlı olmayan çalışma modu (zorunlu kısıt)

Bu bir **kısıt**tır ve arc42 Bölüm 2'ye yazılır: *Sistem, internet bağlantısı ve LLM sağlayıcısı olmadan tam işlevsel çalışmak **ZORUNDADIR** (must)* — RFC 2119 dili (h4-h5, Kural 3 "Belirsizlikten kaçının").

| Mod | Nasıl açılır | Sınıflandırıcı zinciri | LLM çağrısı |
|---|---|---|---|
| **`cevrimdisi`** (varsayılan) | — | `KuralTabanliSiniflandirici` → `VarsayilanSiniflandirici("Diger")` | Yok |
| `kayitli` (test/CI) | `--llm kayitli` | `KuralTabanli` → `LlmSiniflandirici(KayitliYanitIstemcisi)` | Yok (diskten yanıt) |
| `canli` | `--llm canli` + `FINANS_AJANI_LLM_ANAHTARI` ortam değişkeni | `KuralTabanli` → `GeriDusen(Maskeleyen(Onbellekli(LlmSiniflandirici(HttpLlmIstemcisi))))` | Var |

Üç modun **tamamı aynı `Siniflandirici` portunu** kullanır; use-case katmanı hangi modda olduğunu bilmez. Bu, İster 1'in (DIP) doğrudan kanıtıdır ve hocanın *"NotServisi iki kez, hiç değişmeden kullanıldı. Değişen yalnızca takılan adaptörler"* cümlesinin projedeki karşılığıdır (h11, HexagonalDemo).

API anahtarı **koda gömülmez**, ortam değişkeninden okunur — hocanın *"Sunucu adresi ve şifre kodun içinde açıkça yazıyor"* kötü örneğinin (h12, slayt 12) tersi; `ADR-0009`'a bağlanır.

### 5.1.4 Paket yapısı (Gelişim Görünümü'nün kaynağı)

```
finans_ajani/
├── alan/                      # ÇEKİRDEK — hiçbir teknolojiyi tanımaz (h11)
│   ├── para.py                #   Para (değer nesnesi)
│   ├── islem.py               #   Islem (entity), IslemImzasi
│   ├── ekstre.py              #   Ekstre, EkstreDurumu (State)
│   ├── kategori.py            #   Kategori, KategoriAgaci (Composite)
│   ├── butce.py               #   Butce, ButceRaporu
│   └── kurallar/              #   Specification: ButceKurali, VeKurali, VeyaKurali...
├── uygulama/                  # USE-CASE
│   ├── portlar/               #   Siniflandirici, IslemDeposu, EkstreOkuyucu,
│   │                          #   Maskeleyici, Saat, RaporYayinlayici
│   ├── kullanimlar/           #   EkstreIceAktar, IslemleriSiniflandir,
│   │                          #   ButceKontrolEt, RaporUret, KategoriDuzelt
│   └── komutlar/              #   Komut, KomutGecmisi (undo)
├── altyapi/                   # ADAPTÖRLER
│   ├── ekstre/                #   CsvEkstreOkuyucu, PdfEkstreOkuyucu, GarantiCsvAdaptoru...
│   ├── siniflandirici/        #   KuralTabanli, Llm, Maskeleyen, Onbellekli, GeriDusen
│   ├── depo/                  #   SqliteIslemDeposu, BellekIslemDeposu, sema.py, esleyiciler.py
│   ├── llm/                   #   HttpLlmIstemcisi, SahteLlmIstemcisi, KayitliYanitIstemcisi
│   └── izleyici/              #   WatchdogIzleyici, TaramaliIzleyici
├── arayuz/
│   └── cli.py                 # GİRİŞ ADAPTÖRÜ
└── kurulum.py                 # COMPOSITION ROOT — tek `new` noktası
```

**Kritik kural:** `kurulum.py` dışında hiçbir yerde somut adaptör sınıfı adı geçmez. Hocanın *"Durüst not: 'Hangi servis?' kararı yok olmadı; projenin tek bir noktasına taşındı. Kalıp seçimi ortadan kaldırmaz, toplar"* (h7) cümlesi burada birebir geçerlidir.

---

## 5.2 Veri Modeli

### 5.2.1 Değer nesneleri (immutable, kimliksiz)

| Değer nesnesi | Alanlar | Değişmezlik kuralı | Neden değer nesnesi? |
|---|---|---|---|
| `Para` | `kurus: int`, `birim: str = "TRY"` | `frozen=True`; `float` **yok** | İki Para eşitse aynıdır; kimliği yoktur. Birim uyuşmazlığında `ParaBirimiUyusmazligi` hatası |
| `IslemImzasi` | `deger: str` (SHA-256 hex) | `frozen=True` | İdempotentlik anahtarı (İster 3). `tarih + tutar + normalize(açıklama) + hesap` üzerinden türetilir |
| `Donem` | `yil: int`, `ay: int` | `frozen=True`, `1<=ay<=12` | Bütçe ve rapor anahtarı |
| `HesapNo` | `_ham: str` (private), `maskeli: str` | `frozen=True`; `__str__` **maskeli** döner | Kapsülleme = gizlilik (İster 4). Ham IBAN'a dışarıdan erişilemez (h2-h3, "veri bütünlüğü nesnenin işidir") |
| `KategoriKodu` | `deger: str` | `frozen=True` | Yazım hatası derleme/çalışma anında yakalanır |
| `Guven` | `deger: float` (0.0–1.0) | `frozen=True`, aralık doğrulanır | Sınıflandırıcı sözleşmesinin parçası |

**Birim ismin parçası (h2-h3, `timeoutInMilliseconds` kuralı):** `kurus`, `llm_zaman_asimi_ms`, `butce_limiti_kurus` — birim her zaman adın içinde.

```python
# finans_ajani/alan/para.py
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Para:
    kurus: int
    birim: str = "TRY"

    def __post_init__(self) -> None:
        if not isinstance(self.kurus, int):
            raise TypeError("Tutar kurus cinsinden tamsayi olmalidir; ondalikli sayi kabul edilmez.")

    def __add__(self, diger: "Para") -> "Para":
        self._birim_dogrula(diger)
        return Para(self.kurus + diger.kurus, self.birim)

    def mutlak(self) -> "Para":
        return Para(abs(self.kurus), self.birim)

    def _birim_dogrula(self, diger: "Para") -> None:
        if self.birim != diger.birim:
            raise ParaBirimiUyusmazligi(self.birim, diger.birim)
```

### 5.2.2 Varlıklar (kimlikli)

| Varlık | Kimlik | Değişmek için tek nedeni (h2-h3, SRP) |
|---|---|---|
| `Ekstre` | `id` (UUID) + `dosya_hash` (doğal anahtar) | Ekstre işleme yaşam döngüsü kuralı değişirse |
| `Islem` | `id` (UUID) + `imza` (doğal anahtar) | İşlem alan kuralı değişirse |
| `Kategori` | `kod` | Kategori ağacı yapısı değişirse |
| `Butce` | `(kategori_kodu, donem)` | Bütçe tanımı değişirse |
| `KategoriDuzeltmesi` | `id` | Geri alma semantiği değişirse |
| `SiniflandirmaDenemesi` | `id` | Doğruluk ölçüm alanları değişirse |

```python
# finans_ajani/alan/islem.py
@dataclass(frozen=True, slots=True)
class Islem:
    id: str
    ekstre_id: str
    tarih: date
    aciklama: str
    tutar: Para
    hesap: HesapNo
    imza: IslemImzasi
    kategori_kodu: KategoriKodu | None = None
    siniflandirma_kaynagi: str | None = None     # "kural" | "llm" | "elle"
    guven: Guven | None = None

    def kategorilendirilmis(self, kod, kaynak, guven) -> "Islem":
        """Durum degistirmez; yeni bir Islem dondurur (yan etkisizlik, h1/h2-h3)."""
        return replace(self, kategori_kodu=kod, siniflandirma_kaynagi=kaynak, guven=guven)
```

`Islem` **değişmezdir**: sınıflandırma yeni bir nesne üretir. Bu, Command kalıbının `geriAl()` metodunu önemsizleştirir — eski nesne zaten elimizdedir (h8-h9, Command).

### 5.2.3 Kalıcılık şeması (SQLite)

```mermaid
erDiagram
    EKSTRE ||--o{ ISLEM : "icerir"
    KATEGORI ||--o{ ISLEM : "siniflandirir"
    KATEGORI ||--o{ BUTCE : "limitlenir"
    KATEGORI ||--o{ KATEGORI : "ust kategori"
    ISLEM ||--o{ KATEGORI_DUZELTMESI : "duzeltilir"
    ISLEM ||--o{ SINIFLANDIRMA_DENEMESI : "olculur"
    ISLEM |o--o| ALTIN_KUME : "etiketlenir"

    EKSTRE {
        TEXT id PK
        TEXT dosya_hash UK
        TEXT banka_kodu
        TEXT dosya_adi
        TEXT ice_aktarma_zamani
        TEXT durum
        INTEGER islem_sayisi
    }
    ISLEM {
        TEXT id PK
        TEXT imza UK
        TEXT ekstre_id FK
        TEXT tarih
        TEXT aciklama_ham
        TEXT aciklama_maskeli
        INTEGER tutar_kurus
        TEXT para_birimi
        TEXT hesap_maskeli
        TEXT kategori_kod FK
        TEXT siniflandirma_kaynagi
        REAL guven
    }
    KATEGORI {
        TEXT kod PK
        TEXT ad
        TEXT ust_kod FK
    }
    BUTCE {
        TEXT kategori_kod PK
        TEXT donem PK
        INTEGER limit_kurus
        INTEGER esik_yuzde
    }
    KATEGORI_DUZELTMESI {
        TEXT id PK
        TEXT islem_id FK
        TEXT onceki_kategori
        TEXT yeni_kategori
        TEXT zaman
        INTEGER geri_alindi
    }
    SINIFLANDIRMA_DENEMESI {
        TEXT id PK
        TEXT islem_id FK
        TEXT siniflandirici_adi
        TEXT tahmin_kategori
        REAL guven
        INTEGER sure_ms
        TEXT zaman
    }
    ALTIN_KUME {
        TEXT imza PK
        TEXT dogru_kategori
        TEXT etiketleyen
    }
```

**DDL (özet, `altyapi/depo/sema.py`):**

```sql
CREATE TABLE IF NOT EXISTS ekstre (
    id                 TEXT PRIMARY KEY,
    dosya_hash         TEXT NOT NULL UNIQUE,          -- İDEMPOTENTLİK 1. KATMAN (İster 3)
    banka_kodu         TEXT NOT NULL,
    dosya_adi          TEXT NOT NULL,
    ice_aktarma_zamani TEXT NOT NULL,
    durum              TEXT NOT NULL,                 -- State makinesi (h10)
    islem_sayisi       INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS islem (
    id                    TEXT PRIMARY KEY,
    imza                  TEXT NOT NULL UNIQUE,       -- İDEMPOTENTLİK 2. KATMAN
    ekstre_id             TEXT NOT NULL REFERENCES ekstre(id),
    tarih                 TEXT NOT NULL,              -- ISO-8601 'YYYY-MM-DD'
    aciklama_ham          TEXT NOT NULL,
    aciklama_maskeli      TEXT NOT NULL,              -- LLM'e YALNIZCA bu gider (İster 4)
    tutar_kurus           INTEGER NOT NULL,           -- REAL DEĞİL
    para_birimi           TEXT NOT NULL DEFAULT 'TRY',
    hesap_maskeli         TEXT NOT NULL,
    kategori_kod          TEXT REFERENCES kategori(kod),
    siniflandirma_kaynagi TEXT,
    guven                 REAL
);

CREATE INDEX IF NOT EXISTS idx_islem_tarih          ON islem(tarih);
CREATE INDEX IF NOT EXISTS idx_islem_kategori_tarih ON islem(kategori_kod, tarih);
CREATE INDEX IF NOT EXISTS idx_islem_ekstre         ON islem(ekstre_id);
CREATE INDEX IF NOT EXISTS idx_islem_siniflandirilmamis
       ON islem(kategori_kod) WHERE kategori_kod IS NULL;   -- kısmi indeks: bekleyen iş kuyruğu

CREATE TABLE IF NOT EXISTS butce (
    kategori_kod TEXT NOT NULL REFERENCES kategori(kod),
    donem        TEXT NOT NULL,                        -- 'YYYY-MM'
    limit_kurus  INTEGER NOT NULL CHECK (limit_kurus > 0),
    esik_yuzde   INTEGER NOT NULL DEFAULT 80,
    PRIMARY KEY (kategori_kod, donem)
);

CREATE TABLE IF NOT EXISTS sema_surumu (surum INTEGER PRIMARY KEY, uygulanma TEXT NOT NULL);
```

**İndeks gerekçeleri (h12, ölçülebilir senaryoya bağlanır):**

| İndeks | Hangi sorgu | Hangi kalite senaryosu |
|---|---|---|
| `ekstre.dosya_hash` (UNIQUE) | "Bu dosya daha önce işlendi mi?" | İdempotentlik: 3.000 satırlık ekstrenin ikinci kez atlanması `< 50 ms` |
| `islem.imza` (UNIQUE) | Satır düzeyinde yineleme engeli | Çakışan ekstrelerde (Ekim+Kasım dosyası aynı işlemi içeriyor) çift kayıt olmaz |
| `idx_islem_kategori_tarih` | Dönemlik kategori toplamı (Specification değerlendirmesi) | Rapor üretimi `< 2 sn` |
| `idx_islem_siniflandirilmamis` (kısmi) | "Sınıflandırılmamış işlemleri getir" | Sınıflandırma adımı tam tablo taraması yapmaz |

**İdempotentliğin iki katmanı birden gereklidir:** `dosya_hash` dosyanın bayt bayt aynısını yakalar; `imza` ise *farklı adla kaydedilmiş* ya da *dönemleri çakışan* iki ekstredeki ortak işlemi yakalar. Yazma `INSERT ... ON CONFLICT(imza) DO NOTHING` ile yapılır — yani idempotentlik hem **iş kuralı** (use-case, hash kontrolü) hem **veri bütünlüğü kısıtı** (UNIQUE) olarak iki yerde garanti altındadır. Hocanın *"Kırık Camlar"* uyarısı (h2-h3): tek bir "geçici" `if` ile atlanamasın diye kısıt veritabanına da konur.

### 5.2.4 Varlık modeli ile kalıcılık modelinin ayrılığı

**Karar:** `alan/` paketindeki `Islem`, `Ekstre`, `Butce` sınıfları `sqlite3`'ü bilmez; SQL satırını (`sqlite3.Row`) nesneye çeviren kod `altyapi/depo/esleyiciler.py` içinde ayrı bir **eşleyici (mapper)** olarak durur.

```python
# finans_ajani/altyapi/depo/esleyiciler.py
class IslemEsleyici:
    """TEK sorumluluk: satir <-> Islem cevrimi. Is kurali icermez."""

    @staticmethod
    def satira(islem: Islem) -> dict:
        return {
            "id": islem.id, "imza": islem.imza.deger, "ekstre_id": islem.ekstre_id,
            "tarih": islem.tarih.isoformat(),
            "aciklama_ham": islem.aciklama,
            "aciklama_maskeli": islem.aciklama_maskeli,
            "tutar_kurus": islem.tutar.kurus, "para_birimi": islem.tutar.birim,
            "hesap_maskeli": str(islem.hesap),
            "kategori_kod": islem.kategori_kodu.deger if islem.kategori_kodu else None,
            "siniflandirma_kaynagi": islem.siniflandirma_kaynagi,
            "guven": islem.guven.deger if islem.guven else None,
        }

    @staticmethod
    def nesneye(satir: sqlite3.Row) -> Islem: ...
```

**Neden ayrı tutuluyor? (Ne / Nasıl / Neden — h1 mimari soyutlama şablonu)**

- **Ne:** Alan modeli, veritabanı şemasından bağımsız evrilebilmeli (Değiştirilebilirlik).
- **Nasıl:** İki ayrı model + bir eşleyici; Repository portu yalnızca alan nesnesi alır/verir.
- **Neden:** Hocanın *"MySQL'den PostgreSQL'e geçmek için SiparisServisi'ne dokunulmaz"* (h2-h3, DIP) ve *"Cekirdek, bellek deposuyla veritabani olmadan test edilir"* (h11) cümleleri. `BellekIslemDeposu` ile tüm use-case testleri SQLite olmadan koşar.

**Bedeli (ADR'de eksi madde olarak yazılır — h12, "bedel gizlenmiyor"):**

| Bedel | Ölçüsü | Azaltma |
|---|---|---|
| İki model + eşleyici: fazladan ~180 satır | Kod tabanının ~%6'sı | Eşleyiciler tek dosyada, test edilmiş |
| Senkron kalma yükü: alan nesnesine alan eklenince eşleyici ve şema da değişir | Değişiklik 3 dosyaya dokunur | `test_esleyici_tur_tur_gidis_donus` (round-trip) testi kırılarak uyarır |
| N+1 sorgu riski (ekstre → işlemleri tek tek çekmek) | Rapor süresinde görünür | Repository tek sorguda toplu döner; `Iterable[Islem]` ile akış (h10, Iterator) |
| Alan nesnesine sorgu yeteneği gömme çekiciliği | "Sızıntı" riski | Mimari bağımlılık testi (§5.3.5) |

**Reddedilen alternatif: ORM (SQLAlchemy / Django ORM).**
Gerekçe: ORM, alan sınıflarını kendi taban sınıfına bağlar; o anda `Islem` artık teknolojiden bağımsız değildir ve Hexagonal'ın *"çekirdeğe teknoloji sızmamalı"* kuralı (h11) ihlal edilir. Ayrıca dördüncü bir bağımlılık ve bir göç aracı (Alembic) gelir — tek dönemlik proje için *gereksiz karmaşıklık* (h7, 4.11). `ADR-0010`'da "Reddedildi" durumuyla saklanır, çünkü *"aynı fikir tekrar gündeme geldiğinde neden vazgeçildiği görülür"* (h12).

---

## 5.3 Test Stratejisi

Dersin ilkesi: ***"Testle kanıtla, tahmine bırakma"*** (h1, yapay zekâyla öğrenme kuralları) ve ***"Yüksek otomatik test kapsamıyla erken hata tespiti sağlayın"*** (h2-h3, İzci Kuralı madde 03).

### 5.3.1 Test piramidi

```
                    ┌───────────────────────┐
                    │   UÇTAN UCA  (~5)     │  gercek SQLite + gercek dosya
                    │   ~8 sn               │  LLM: kayitli yanit
                    ├───────────────────────┤
                 ┌──┤  SÖZLEŞME + USE-CASE  │  bellek adaptorleri
                 │  │  (~45)  ~3 sn         │  (h11: "veritabani olmadan test")
                 │  ├───────────────────────┤
              ┌──┴──┤      BİRİM (~120)     │  saf fonksiyonlar, deger nesneleri
              │     │      ~1 sn            │  (h2-h3 SRP avantaji 03)
              └─────┴───────────────────────┘
   YANDA (piramide girmeyen, ayri kosan dort denetim):
   ⚙ Mimari bağımlılık testi · 🔒 Maskeleme testi · 📊 Altın küme ölçümü · ♻ İdempotentlik testi
```

| Katman | Adet | Süre hedefi | Dış kaynak | Hedef kalite niteliği (h12) |
|---|---|---|---|---|
| Birim | ~120 | < 1 sn | yok | Test edilebilirlik |
| Sözleşme + use-case | ~45 | < 3 sn | yok (bellek adaptörleri) | Değiştirilebilirlik, Doğruluk |
| Uçtan uca | ~5 | < 10 sn | geçici SQLite dosyası | Kararlılık |
| **Toplam `pytest`** | ~170 | **< 15 sn** | — | — |

Tüm takım **tek komutla ve internetsiz** koşar: `pytest`. Bu bir kalite senaryosudur: *"Geliştirici `pytest` yazdığında, ağ bağlantısı kapalıyken, tüm testler 15 saniye içinde yeşil biter."*

### 5.3.2 SÖZLEŞME TESTİ — İster 1'in kanıtı

Bu, projenin **en önemli tek testidir**. Hocanın LSP ilkesinin (*"Alt sınıf, üst sınıfın sözünü tutsun"*, h2-h3) ve DIP'in birlikte kanıtıdır. Tek bir test sınıfı, `Siniflandirici` portunun **her** gerçeklemesine uygulanır.

```python
# tests/sozlesme/test_siniflandirici_sozlesmesi.py
GERCEKLEMELER = [
    pytest.param(lambda: KuralTabanliSiniflandirici(KURAL_TABLOSU),        id="kural"),
    pytest.param(lambda: LlmSiniflandirici(SahteLlmIstemcisi(YANITLAR)),   id="llm-sahte"),
    pytest.param(lambda: LlmSiniflandirici(KayitliYanitIstemcisi(FIXTURE)),id="llm-kayitli"),
    pytest.param(lambda: MaskeleyenSiniflandirici(
                            LlmSiniflandirici(SahteLlmIstemcisi(YANITLAR))), id="llm-maskeli"),
    pytest.param(lambda: GeriDusenSiniflandirici(
                            birincil=HepHataVerenSiniflandirici(),
                            yedek=KuralTabanliSiniflandirici(KURAL_TABLOSU)), id="geri-dusen"),
]

@pytest.mark.parametrize("fabrika", GERCEKLEMELER)
class TestSiniflandiriciSozlesmesi:
    ...
```

**Sözleşme vakaları (her gerçeklemeye birebir uygulanır):**

| # | Test adı | Sözleşme maddesi | Hangi ilke |
|---|---|---|---|
| 1 | `test_her_zaman_tanimli_kategori_kumesinden_deger_doner` | Dönen kod, yapılandırmadaki kategori kümesinde olmalı | LSP |
| 2 | `test_bilinmeyen_aciklama_icin_diger_doner_hata_firlatmaz` | Emin olamamak bir hata değildir; `"Diger"` + düşük güven döner | LSP — *"'desteklenmiyor' hatası fırlatan metot"* ihlal belirtisi (h2-h3) |
| 3 | `test_bos_aciklama_icin_diger_doner` | Sınır durumu | LSP |
| 4 | `test_guven_skoru_sifir_ile_bir_arasindadir` | `0.0 <= guven <= 1.0` | Sözleşme |
| 5 | `test_ayni_girdi_ayni_cikti_verir` | Determinizm (fixture/sahte ile) | Test edilebilirlik |
| 6 | `test_girdi_islemini_degistirmez` | Yan etkisizlik; `Islem` frozen, kimliği aynı | CQS (h2-h3) |
| 7 | `test_toplu_siniflandirmada_sira_korunur` | `siniflandir_hepsi(n)` → `n` sonuç, aynı sırada | Sözleşme |
| 8 | `test_desteklenmeyen_islem_icin_ozel_hata_tipi_firlatmaz` | Hiçbir gerçekleme `NotImplementedError` atmaz | LSP |
| 9 | `test_cok_uzun_aciklama_kirilmaz` | 4000 karakter → hata yok | Kararlılık |
| 10 | `test_port_metot_imzalari_ayni` | `inspect.signature` karşılaştırması | ISP |

**Savunmadaki cümle:** *"Beş farklı gerçekleme, tek satır test kodu değişmeden, on sözleşme maddesinin tamamını geçiyor. Use-case katmanında `if llm:` diye tek bir satır yok."* — hocanın *"Kumanda sınıfında Projeksiyon ya da Isik kelimesi hiç geçmiyor"* DİKKAT'inin (h8-h9) projedeki karşılığı.

### 5.3.3 Birim testleri

| Modül | Test adları (örnek) |
|---|---|
| `alan/para.py` | `test_ayni_birim_toplanir` · `test_farkli_birim_hata_firlatir` · `test_ondalikli_tutar_reddedilir` · `test_para_degismezdir` · `test_negatif_tutar_harcama_olarak_kabul_edilir` |
| `alan/islem.py` | `test_imza_tarih_tutar_aciklama_hesaptan_uretilir` · `test_ayni_islem_ayni_imzayi_uretir` · `test_aciklama_bosluk_farki_imzayi_degistirmez` · `test_kategorilendirilmis_yeni_nesne_doner` |
| `alan/kategori.py` | `test_yaprak_kategori_kendi_tutarini_doner` · `test_grup_alt_kategorileri_toplar` *(Composite, h10)* · `test_dongusel_kategori_agaci_reddedilir` |
| `alan/kurallar/` | `test_kategori_butce_asimi_kurali_saglanir` · `test_esik_yuzdesi_altinda_saglanmaz` · `test_ve_kurali_her_ikisini_ister` · `test_veya_kurali_birini_yeter_sayar` · `test_degil_kurali_tersler` *(Specification, h10 Composite birleşimi)* |
| `alan/ekstre.py` | `test_tamamlandi_durumunda_isle_cagrisi_yutulur` *(State, h10 — idempotentliğin durum makinesi ifadesi)* · `test_hatali_durumdan_yeniden_denenebilir` |
| `uygulama/komutlar/` | `test_kategori_duzelt_komutu_eski_degeri_geri_yazar` · `test_komut_gecmisi_lifo_sirayla_geri_alir` · `test_bos_gecmiste_geri_al_hata_vermez` *(Command, h8-h9)* |
| `altyapi/depo/` | `test_esleyici_gidis_donus_ayni_nesneyi_verir` · `test_tutar_tamsayi_olarak_saklanir` |

### 5.3.4 İdempotentlik testleri (İster 3)

```python
# tests/idempotentlik/test_ice_aktarma_idempotenttir.py
def test_ayni_ekstre_iki_kez_islenince_islem_sayisi_degismez(bellek_depo, ornek_csv):
    kullanim = EkstreIceAktar(bellek_depo, CsvEkstreOkuyucu(), SabitSaat())
    kullanim.calistir(ornek_csv)
    ilk = bellek_depo.sayi()
    sonuc = kullanim.calistir(ornek_csv)            # ikinci kez
    assert bellek_depo.sayi() == ilk
    assert sonuc.durum is IceAktarmaDurumu.ATLANDI
```

| Test adı | Ne kanıtlar |
|---|---|
| `test_ayni_ekstre_iki_kez_islenince_islem_sayisi_degismez` | 1. katman: `dosya_hash` |
| `test_ayni_dosya_farkli_adla_kopyalaninca_atlanir` | Hash dosya adından bağımsız |
| `test_cakisan_iki_ekstre_ortak_islemi_cift_yazmaz` | 2. katman: `imza` UNIQUE |
| `test_yarim_yazilmis_dosya_islenmez` | İzleyici debounce'u *(h1, reaktif `debounce` örneği)* |
| `test_ice_aktarma_yarida_kesilirse_kismi_veri_kalmaz` | Tek transaction (atomiklik) |
| `test_atlanan_ekstre_icin_siniflandirici_hic_cagrilmaz` | Sahte sınıflandırıcı çağrı sayacı = 0 → LLM maliyeti sıfır |

### 5.3.5 Mimari bağımlılık testi (Erozyon savunması)

Hocanın *"Belgelenmemiş mimari sessizce erozyona uğrar"* ve Drift/Erosion ayrımı (h1) burada **otomatik teste** dönüşür. Tasarlanan mimari (P) ile inşa edilen mimari (D) arasındaki sapma, yorum satırıyla değil testle engellenir.

```python
# tests/mimari/test_bagimlilik_yonu.py
import ast, pathlib

def _importlar(paket: str) -> set[str]:
    bulunan = set()
    for dosya in pathlib.Path("finans_ajani", paket).rglob("*.py"):
        agac = ast.parse(dosya.read_text(encoding="utf-8"))
        for dugum in ast.walk(agac):
            if isinstance(dugum, ast.ImportFrom) and dugum.module:
                bulunan.add(dugum.module)
            elif isinstance(dugum, ast.Import):
                bulunan.update(a.name for a in dugum.names)
    return bulunan

YASAK_ALTYAPI = ("sqlite3", "httpx", "pdfplumber", "watchdog", "finans_ajani.altyapi", "finans_ajani.arayuz")

def test_alan_katmani_altyapiyi_import_etmez():
    ihlaller = [m for m in _importlar("alan") if m.startswith(YASAK_ALTYAPI)]
    assert not ihlaller, f"Clean Architecture ihlali (alan -> altyapi): {ihlaller}"

def test_uygulama_katmani_altyapiyi_import_etmez():
    ihlaller = [m for m in _importlar("uygulama") if m.startswith(YASAK_ALTYAPI)]
    assert not ihlaller, f"Clean Architecture ihlali (use-case -> altyapi): {ihlaller}"
```

| Test adı | Kural |
|---|---|
| `test_alan_katmani_altyapiyi_import_etmez` | Bağımlılık yönü içe doğru (h11) |
| `test_uygulama_katmani_altyapiyi_import_etmez` | DIP |
| `test_use_case_kodunda_llm_ya_da_kural_kelimesi_gecmez` | *"Use-case kodunda 'LLM' ya da 'kural' kelimesi hiç geçmemeli"* (h8-h9) — kaynak metin taraması |
| `test_somut_adaptor_yalnizca_kurulum_dosyasinda_yaratilir` | `new` tek noktada (h7, "Durüst not") |
| `test_modul_sinirlari_asilmaz` | `uygulama.kullanimlar` başka bir modülün iç sınıfını import etmez (h11, Modular Monolith "açık kapı") |
| `test_portlar_kucuk_kalir` | Hiçbir port arayüzü 4 metottan fazlasını tanımlamaz (ISP, h2-h3) |

### 5.3.6 Maskeleme / gizlilik testleri (İster 4)

```python
# tests/gizlilik/test_maskeleme.py
def test_llm_istegine_ham_iban_gitmez():
    casus = CasusLlmIstemcisi()                  # gönderilen payload'u saklar
    siniflandirici = MaskeleyenSiniflandirici(LlmSiniflandirici(casus))
    siniflandirici.siniflandir(islem_ornegi(aciklama="TR33 0006 1005 1978 6457 8413 26 ALİ YILMAZ"))
    govde = casus.son_istek_govdesi
    assert not re.search(r"TR\d{2}[\s\d]{20,}", govde), "Ham IBAN LLM'e gitti!"
    assert "ALİ YILMAZ" not in govde
```

| Test adı | Ne kanıtlar |
|---|---|
| `test_llm_istegine_ham_iban_gitmez` | IBAN maskesi |
| `test_llm_istegine_kart_numarasi_gitmez` | 16 hane örüntüsü |
| `test_llm_istegine_ad_soyad_gitmez` | Ad sözlüğü + büyük harf örüntüsü |
| `test_llm_istegine_hesap_bakiyesi_gitmez` | Gereksiz alan gönderilmez (veri minimizasyonu) |
| `test_maskeleyici_en_distaki_susleyicidir` | **Sarma sırası kontrolü** — h10'un *"Sarma sırası sonucu etkiliyorsa hata yapmak kolaydır"* uyarısı; `kurulum.py`'de zincir tipi ile doğrulanır |
| `test_onbellege_yalnizca_maskeli_metin_yazilir` | Maskeleme önce, önbellek sonra |
| `test_log_kaydinda_ham_aciklama_bulunmaz` | Gözlemlenebilirlik ↔ gizlilik takası |
| `test_cevrimdisi_modda_hicbir_ag_cagrisi_yapilmaz` | `httpx` monkeypatch ile ağ erişimi hata fırlatacak şekilde kapatılır |

### 5.3.7 Altın küme değerlendirmesi (İster 4 — doğruluk ölçümü)

Bu bir "geçer/kalır" testi değil, bir **ölçüm**dür; ama eşik altına düşerse test kırmızı olur. Hocanın *"Olçemediğimiz şeyi test edemeyiz"* (h12) ilkesi.

- **Veri:** `tests/veri/altin_kume.csv` — en az **150 etiketli işlem**, 12 kategori, elle etiketlenmiş; etiketleme kuralları `docs/altin-kume-rehberi.md`'de.
- **Bölme:** 50 işlem "kural geliştirme" (kural tabanlının anahtar kelimeleri bundan türetilir), 100 işlem "değerlendirme" — kural tabanlı sınıflandırıcı değerlendirme kümesini görmez.
- **Çıktı:** `docs/olcumler/dogruluk-raporu.md` — kategori bazlı doğruluk, karmaşıklık matrisi, ortalama güven, ortalama süre.

| Test / ölçüm adı | Eşik |
|---|---|
| `test_kural_tabanli_dogruluk_esigin_uzerinde` | `>= 0.70` |
| `test_llm_dogruluk_esigin_uzerinde` (kayıtlı yanıtla) | `>= 0.85` |
| `test_maskeleme_dogrulugu_bes_puandan_fazla_dusurmez` | Maskelenmiş vs ham fark `<= 0.05` — **gizlilik ↔ doğruluk takası sayısal olarak ölçülür** |
| `test_dogruluk_raporu_uretilir` | Rapor dosyası oluşur, 12 kategorinin tamamı yer alır |
| `test_geri_dusen_zincirin_dogrulugu_kural_tabanliin_altina_inmez` | Geri düşme hiçbir zaman kötüleştirmez |

Bu ölçüm, hocanın literatür uyarısının (Stack Overflow 2025: *%46 çıktının doğruluğuna güvenmiyor*, h1) projedeki somut yanıtıdır: **LLM'in daha iyi olduğunu iddia etmiyoruz, ölçüyoruz.**

### 5.3.8 Uçtan uca testler

| Test adı | Akış |
|---|---|
| `test_klasore_birakilan_csv_rapor_uretir` | Geçici klasör → `izle` → SQLite → `rapor` → Markdown çıktı |
| `test_butce_asiminda_rapor_uyari_icerir` | Limit aşan veri → raporda `"ASIM"` satırı |
| `test_ayni_dosya_iki_kez_birakilinca_rapor_degismez` | Uçtan uca idempotentlik |
| `test_kategori_duzeltme_rapora_yansir_ve_geri_alinir` | `duzelt` → `rapor` → `geri-al` → `rapor` eski hale döner |
| `test_cevrimdisi_modda_tum_akis_calisir` | Ağ kapalı; varsayılan mod |

---

## 5.4 LLM Sınıflandırıcıyı Testte Deterministik Yapmak

Hocanın Software 3.0 tezi: ***"İstem = program"*** (h1, Karpathy). Bir program sürümlenir ve test edilir. Bu yüzden:

- İstem metni koda gömülmez: `finans_ajani/altyapi/llm/istemler/siniflandirma_v3.txt` — **depoda sürümlenir**, değişikliği PR'da görünür.
- Model adı ve sürümü, `temperature=0`, `seed` ve istem sürümü **yapılandırma dosyasında** sabitlenir; hepsi istek parmak izine girer.

### 5.4.1 Üç deterministik mekanizma

| Mekanizma | Sınıf | Nerede kullanılır | Belirleyicilik kaynağı |
|---|---|---|---|
| **Sahte istemci** | `SahteLlmIstemcisi(yanitlar: dict)` | Birim + sözleşme testleri | Elle yazılmış sözlük; ağ yok |
| **Kayıtlı yanıt (record/replay fixture)** | `KayitliYanitIstemcisi(klasor)` | Sözleşme + altın küme + uçtan uca | `tests/fixtures/llm/<sha256(istem+model+surum)>.json` |
| **Casus istemci** | `CasusLlmIstemcisi` | Gizlilik testleri | Gönderilen gövdeyi saklar, sabit yanıt döner |

**Kayıt/oynatma akışı:**

```bash
# Kayıt (elle, ara sıra, gerçek API ile — yalnızca geliştirici makinesinde)
FINANS_AJANI_LLM_KAYIT=1 pytest tests/sozlesme -k llm

# Oynatma (varsayılan; CI ve normal geliştirme — ağ YOK)
pytest
```

Fixture bulunamazsa test **hata verir**, sessizce gerçek API'ye gitmez:

```python
class KayitliYanitIstemcisi:
    def sor(self, istem: str) -> str:
        anahtar = hashlib.sha256(f"{self.model}|{self.istem_surumu}|{istem}".encode()).hexdigest()
        dosya = self.klasor / f"{anahtar}.json"
        if not dosya.exists():
            raise KayitliYanitYok(
                f"Kayitli yanit yok: {anahtar[:12]}. "
                f"FINANS_AJANI_LLM_KAYIT=1 ile bir kez calistirip kaydedin."
            )
        return json.loads(dosya.read_text(encoding="utf-8"))["yanit"]
```

Fixture dosyaları **maskelenmiş** istem metnini içerir — altın küme ve fixture'lar depoya girdiği için gizlilik kuralı testte de geçerlidir (`test_fixture_dosyalarinda_ham_iban_yok`).

### 5.4.2 Zaman aşımı ve hata durumunda davranış — ve DIP tartışması

**Sorun:** LLM çağrısı 8 saniyede yanıt vermezse ya da 500 dönerse ne olur? Üç seçenek var; hocanın kuralı gereği üçü de yazılır (h12).

| Seçenek | Nasıl | DIP'e etkisi | Değerlendirme |
|---|---|---|---|
| **A. Hatayı yukarı fırlat** | `LlmSiniflandirici` `SiniflandirmaHatasi` atar, use-case çöker | DIP **saf** | Kullanıcı deneyimi kötü: tek bir zaman aşımı bütün ekstreyi işlenemez yapar. Kararlılık (h12) zarar görür |
| **B. Use-case içinde `try/except` ile kural tabanlıya düş** | `IslemleriSiniflandir` içinde `except: self.kural_tabanli.siniflandir(...)` | ❌ **DIP İHLALİ** | Use-case artık **iki somut gerçeklemeyi birden tanıyor**. Hocanın saydığı ihlal belirtisi birebir ortaya çıkar; sözleşme testi anlamsızlaşır, `test_use_case_kodunda_llm_kelimesi_gecmez` kırılır |
| **C. Geri düşmeyi dışarıda bir sarmalayıcıya koy** | `GeriDusenSiniflandirici(birincil=llm, yedek=kural)` — **aynı `Siniflandirici` portunu uygular** | ✅ **DIP KORUNUR** | Use-case tek porta bağlı kalır; sarmalayıcı `kurulum.py`'de kurulur |

**KARAR: C.** `ADR-0011` olarak kaydedilir.

```python
# finans_ajani/altyapi/siniflandirici/geri_dusen.py
class GeriDusenSiniflandirici:
    """Siniflandirici portunu uygular; icinde baska iki Siniflandirici tutar.
    Decorator + Chain of Responsibility (h10 / h8-h9)."""

    def __init__(self, birincil: Siniflandirici, yedek: Siniflandirici, olay_kanali: OlayKanali):
        self._birincil, self._yedek, self._kanal = birincil, yedek, olay_kanali

    def siniflandir(self, islem: Islem) -> SiniflandirmaSonucu:
        try:
            return self._birincil.siniflandir(islem)
        except (ZamanAsimi, SaglayiciHatasi) as hata:
            self._kanal.yayinla(BirincilSiniflandiriciDustu(islem.id, str(hata)))
            sonuc = self._yedek.siniflandir(islem)
            return replace(sonuc, kaynak=f"{sonuc.kaynak}+geri-dusme")
```

**Neden C, DIP'i bozmaz? (savunmada verilecek cevap)**
Hocanın *"İşleyebiliyorsa işler, işleyemiyorsa sonrakine devreder"* kuralı (h8-h9, Chain of Responsibility) ve LSP: `GeriDusenSiniflandirici` de **aynı sözleşme testini geçer** (§5.3.2'deki `geri-dusen` parametresi). Use-case için bu sınıf, diğer dördünden ayırt edilemez. Yani geri düşme bir **adaptör ayrıntısıdır**, bir iş kuralı değil.

**Ama bir bedeli var ve gizlenmez (h12):** Sonuç kaynağı `"llm+geri-dusme"` olarak işaretlenir, çünkü doğruluk raporu *"LLM %85"* derken aslında bir kısmının kural tabanlıdan geldiğini bilmelidir. `test_geri_dusme_kaynagi_raporda_ayri_sayilir` bunu zorlar. Bu, hocanın *"Akış tek yerde görünmez"* uyarısının (h11, Event-Driven) bilinçli karşılığıdır.

```mermaid
flowchart TD
    A["Islem siniflandirilacak"] --> B{"Mod: cevrimdisi mi?"}
    B -->|"evet (varsayilan)"| C["KuralTabanliSiniflandirici"]
    B -->|"hayir"| D["KuralTabanliSiniflandirici"]
    C --> E{"Eslesme var mi?"}
    D --> F{"Eslesme var mi?"}
    E -->|"evet"| G["Sonuc: kural"]
    E -->|"hayir"| H["Sonuc: Diger, guven 0.0"]
    F -->|"evet"| G
    F -->|"hayir"| I["Maskeleyen -> Onbellekli -> GeriDusen"]
    I --> J{"LLM yanit verdi mi?"}
    J -->|"evet"| K["Sonuc: llm"]
    J -->|"zaman asimi / hata"| L["Yedege dus: kural"]
    L --> M["Sonuc: llm+geri-dusme (olay yayinlanir)"]
    G --> N["IslemDeposu.kaydet"]
    H --> N
    K --> N
    M --> N
```

**Zaman aşımı değerleri yapılandırmada, koda gömülü değil:**

| Ayar | Varsayılan | Nerede |
|---|---|---|
| `llm_zaman_asimi_ms` | `8000` | `ayarlar.toml` |
| `llm_yeniden_deneme_sayisi` | `2` (üstel geri çekilme) | `ayarlar.toml` |
| `llm_toplu_boyut` | `20` işlem/istek | `ayarlar.toml` |
| `onbellek_gecerlilik_gun` | `30` | `ayarlar.toml` |

> Hocanın *"TODO: Neden 5 dakika? Bilmiyorum. DOKUNMAYIN!"* kötü örneğine (h12) karşı: bu dört sayının her birinin gerekçesi `ADR-0012`'de tek paragrafla yazılıdır.

---

## 5.5 Yol Haritası — 8 Aşama

**Kural:** Her aşama sonunda **çalışan, elle denenebilir bir şey** olur. Hiçbir aşama "yarım bırakılmış katman" bırakmaz. Her aşamanın *tanımı-bitti (definition of done)* listesinde son madde sabittir: **"İlgili ADR / arc42 bölümü / C4 diyagramı güncellendi"** (h4-h5, Kural 6).

```mermaid
flowchart LR
    A1["A1 Iskelet +<br/>Alan Modeli"] --> A2["A2 CSV Ice Aktarma<br/>+ Repository<br/>+ Idempotentlik"]
    A2 --> A3["A3 Kural Tabanli<br/>Siniflandirici<br/>+ SOZLESME TESTI"]
    A3 --> A4["A4 Butce + Specification<br/>+ Rapor"]
    A4 --> A5["A5 LLM Siniflandirici<br/>+ Maskeleme<br/>+ Cevrimdisi mod"]
    A5 --> A6["A6 Altin Kume<br/>+ Dogruluk Olcumu<br/>+ Geri Dusme"]
    A6 --> A7["A7 Command / Undo<br/>+ PDF ve 2. Banka<br/>Adaptoru"]
    A7 --> A8["A8 Dosya Izleyici<br/>+ Olay Hatti<br/>+ Uctan Uca + Belge"]
```

---

### Aşama 1 — İskelet ve çekirdek alan modeli

| | |
|---|---|
| **Ne yazılır** | Paket iskeleti (`alan/`, `uygulama/`, `altyapi/`, `arayuz/`, `kurulum.py`); `Para`, `IslemImzasi`, `Donem`, `HesapNo`, `KategoriKodu`, `Guven` değer nesneleri; `Islem`, `Kategori` varlıkları; `pytest` kurulumu; `ayarlar.toml` iskeleti; `docs/adr/0001-mimari-stil.md` ve `0008-dil-secimi.md` |
| **Hangi ister** | İster 1 (katman iskeleti), İster 5 (ADR başlangıcı) |
| **Nasıl doğrulanır** | `pytest` → ~40 birim testi yeşil; `test_alan_katmani_altyapiyi_import_etmez` yeşil (bu test en baştan var, sonradan eklenmiyor) |
| **Aşama sonunda çalışan** | `python -m finans_ajani --surum` sürüm basar. Test takımı koşar. Mimari sınır **ilk günden itibaren** otomatik korunuyor |
| **Süre** | ~8 saat |

> **Neden mimari bağımlılık testi ilk aşamada?** Hocanın Drift/Erosion ayrımı (h1): erozyon sonradan "temizlenmez", baştan engellenir.

---

### Aşama 2 — CSV içe aktarma + Repository + idempotentlik

| | |
|---|---|
| **Ne yazılır** | `EkstreOkuyucu` ve `IslemDeposu` portları; `CsvEkstreOkuyucu`; `SqliteIslemDeposu` + `sema.py` + `IslemEsleyici`; `BellekIslemDeposu` (test adaptörü); `EkstreIceAktar` use-case'i; CLI `iceaktar` komutu |
| **Hangi ister** | İster 2 (**Repository**, **Adapter**), İster 3 (**idempotent içe aktarma**) |
| **Nasıl doğrulanır** | `tests/idempotentlik/` altındaki 6 testin tamamı; use-case testleri **yalnızca `BellekIslemDeposu` ile** koşar (SQLite'sız) — h11'in "çekirdek, bellek deposuyla test edilir" kazancının ilk kanıtı |
| **Aşama sonunda çalışan** | `python -m finans_ajani iceaktar ornek.csv` → `finans.db` oluşur, işlemler yazılır. Komut ikinci kez çalıştırılınca `"Bu ekstre zaten islenmis (atlandi)."` yazar ve **satır sayısı değişmez** |
| **Süre** | ~10 saat |

---

### Aşama 3 — Kural tabanlı sınıflandırıcı + port + SÖZLEŞME TESTİ

| | |
|---|---|
| **Ne yazılır** | `Siniflandirici` portu (Protocol); `KuralTabanliSiniflandirici` (anahtar kelimeler `ayarlar.toml`'dan); `VarsayilanSiniflandirici`; `IslemleriSiniflandir` use-case'i; **`tests/sozlesme/test_siniflandirici_sozlesmesi.py`** (şimdilik tek parametreyle); CLI `siniflandir` komutu; `ADR-0002` (siniflandirici portu ve DIP) |
| **Hangi ister** | **İster 1** (tek port, DIP), İster 2 |
| **Nasıl doğrulanır** | Sözleşme testinin 10 vakası `kural` parametresiyle yeşil; `test_use_case_kodunda_llm_ya_da_kural_kelimesi_gecmez` yeşil; `SahteSiniflandirici` ile use-case testleri |
| **Aşama sonunda çalışan** | `siniflandir` komutu işlemlere kategori atar; `rapor --ham` ile kategori dağılımı listelenir. **Ürün bu noktada tek başına kullanılabilir hale gelir** — LLM olmadan |
| **Süre** | ~8 saat |

> Sözleşme testi bu aşamada **tek gerçeklemeyle** yazılıyor; Aşama 5'te ikinci parametre eklenecek ve tek satır test kodu değişmeyecek. Bu, savunmada gösterilecek en güçlü ayrıntıdır.

---

### Aşama 4 — Bütçe + Specification + rapor

| | |
|---|---|
| **Ne yazılır** | `Butce` varlığı; `ButceKurali` (Specification) ve `KategoriButceAsimiKurali`, `AylikToplamAsimiKurali`, `VeKurali`/`VeyaKurali`/`DegilKurali`; `KategoriAgaci` (Composite); `ButceKontrolEt` ve `RaporUret` use-case'leri; `RaporBicimlendirici` portu + `MarkdownRapor`, `KonsolRapor` adaptörleri; `ADR-0004` |
| **Hangi ister** | İster 2 (**Specification**), işlevsel çekirdek (bütçe aşımında rapor) |
| **Nasıl doğrulanır** | `test_ve_kurali_her_ikisini_ister`, `test_grup_alt_kategorileri_toplar`, `test_butce_asiminda_rapor_uyari_icerir`; rapor üreticide **tek bir `if kural_tipi ==` satırı olmaması** kod incelemesiyle doğrulanır (OCP, h2-h3) |
| **Aşama sonunda çalışan** | `python -m finans_ajani rapor --donem 2026-11` → Markdown bütçe raporu, aşan kategoriler işaretli. **Projenin iş değeri bu aşamada tamamlanır** |
| **Süre** | ~9 saat |

---

### Aşama 5 — LLM sınıflandırıcı + maskeleme + çevrimdışı mod

| | |
|---|---|
| **Ne yazılır** | `LlmIstemcisi` portu; `HttpLlmIstemcisi`, `SahteLlmIstemcisi`, `KayitliYanitIstemcisi`, `CasusLlmIstemcisi`; `LlmSiniflandirici`; **`MaskeleyenSiniflandirici`** ve `OnbellekliSiniflandirici` (Decorator, h10); `Maskeleyici` portu + `VarsayilanMaskeleyici`; istem dosyası `siniflandirma_v1.txt`; `--llm` bayrağı; `ADR-0006` (maskeleme), `ADR-0009` (anahtar yönetimi) |
| **Hangi ister** | **İster 1** (ikinci gerçekleme), **İster 4** (gizlilik) |
| **Nasıl doğrulanır** | Sözleşme testine `llm-sahte`, `llm-kayitli`, `llm-maskeli` parametreleri eklenir → **test gövdesi değişmez, 10 vaka × 4 gerçekleme yeşil**; `tests/gizlilik/` 8 testi yeşil; `test_cevrimdisi_modda_hicbir_ag_cagrisi_yapilmaz` yeşil |
| **Aşama sonunda çalışan** | Varsayılan hâlâ çevrimdışı. `--llm canli` ile LLM devreye girer; `--llm kayitli` ile ağ olmadan LLM yolu denenir. Maskeleme zinciri **en dışta** |
| **Süre** | ~12 saat |

---

### Aşama 6 — Altın küme, doğruluk ölçümü ve geri düşme

| | |
|---|---|
| **Ne yazılır** | `tests/veri/altin_kume.csv` (150 etiketli işlem); `DogrulukDegerlendirici` (altyapı, use-case değil); `degerlendir` CLI komutu; karmaşıklık matrisi üreten rapor; `GeriDusenSiniflandirici`; `SiniflandirmaDenemesi` kaydı; `ADR-0011` (geri düşme ve DIP) |
| **Hangi ister** | **İster 4** (iki sınıflandırıcının doğruluğu etiketli veriyle karşılaştırılır) |
| **Nasıl doğrulanır** | `test_kural_tabanli_dogruluk_esigin_uzerinde`, `test_llm_dogruluk_esigin_uzerinde`, `test_maskeleme_dogrulugu_bes_puandan_fazla_dusurmez`; sözleşme testine `geri-dusen` parametresi eklenir, yine test gövdesi değişmez |
| **Aşama sonunda çalışan** | `python -m finans_ajani degerlendir` → `docs/olcumler/dogruluk-raporu.md`: iki sınıflandırıcının doğruluğu, kategori kırılımı, ortalama süre, geri düşme sayısı. **Trade-off tablosunun sayısal dayanağı bu aşamada üretilir** |
| **Süre** | ~10 saat |

---

### Aşama 7 — Command/undo + PDF ve ikinci banka adaptörü

| | |
|---|---|
| **Ne yazılır** | `Komut` arayüzü (`calistir`/`geriAl`), `KategoriDuzeltKomutu`, `TopluKategoriDuzeltKomutu` (MakroKomut), `KomutGecmisi`; `KategoriDuzeltmesi` tablosu; `duzelt` / `geri-al` / `gecmis` CLI komutları; `PdfEkstreOkuyucu`; `GarantiCsvAdaptoru` + `IsBankasiCsvAdaptoru`; `AbstractCsvEkstreOkuyucu` (ortak normalizasyon); `ADR-0003` (Adapter), `ADR-0005` (Command) |
| **Hangi ister** | **İster 2** (Command, Adapter — ekstre biçimleri: CSV, PDF, farklı bankalar) |
| **Nasıl doğrulanır** | `test_komut_gecmisi_lifo_sirayla_geri_alir`; `test_kategori_duzeltme_rapora_yansir_ve_geri_alinir`; **"yeni banka = kaç dosya?"** ölçümü: `git diff --stat` ile kanıtlanır, hedef **≤ 3 dosya** (yeni adaptör + kayıt satırı + test) |
| **Aşama sonunda çalışan** | Üç ekstre biçimi okunuyor; kullanıcı kategoriyi düzeltip geri alabiliyor; düzeltmeler önbelleği geçersizleştiriyor |
| **Süre** | ~10 saat |

---

### Aşama 8 — Dosya izleyici, olay hattı, uçtan uca testler ve dokümantasyon

| | |
|---|---|
| **Ne yazılır** | `OlayKanali` + olaylar (`EkstreBulundu`, `EkstreIceAktarildi`, `IslemlerSiniflandirildi`, `ButceAsildi`); `DosyaIzleyici` portu + `WatchdogIzleyici` / `TaramaliIzleyici`; debounce; `izle` komutu; uçtan uca testler; **arc42 + C4 (Structurizr DSL) + 4+1 görünümler + trade-off tablosu + ADR'lerin son hâli**; `README` |
| **Hangi ister** | **İster 3** (ayrı adımlar, olay hattı), **İster 5** (tam dokümantasyon) |
| **Nasıl doğrulanır** | `tests/uctan_uca/` 5 testi; `test_yarim_yazilmis_dosya_islenmez`; dokümantasyon kontrol listesi: her C4 diyagramında lejant var mı, her ilişki okunda neden/nasıl notu var mı, her bileşen bir konteynere atanmış mı (h6, kutu-ve-çizgi tuzağı kontrol listesi) |
| **Aşama sonunda çalışan** | `python -m finans_ajani izle ~/Ekstreler` → klasöre bırakılan her yeni ekstre otomatik içe aktarılır, sınıflandırılır, bütçe aşımında rapor üretilir. **Projenin tamamı tek komutla çalışır** |
| **Süre** | ~12 saat |

---

### Yol haritası özeti

| Aşama | Süre | Kümülatif | Karşılanan isterler | Teslim edilebilir mi? |
|---|---|---|---|---|
| A1 İskelet + alan modeli | 8 sa | 8 sa | — (altyapı) | Hayır |
| A2 İçe aktarma + idempotentlik | 10 sa | 18 sa | 2, 3 | Kısmen |
| A3 Kural tabanlı + sözleşme testi | 8 sa | 26 sa | **1**, 2 | **Evet — minimum çalışan ürün** |
| A4 Bütçe + Specification + rapor | 9 sa | 35 sa | 2 | **Evet — iş değeri tam** |
| A5 LLM + maskeleme | 12 sa | 47 sa | **1**, **4** | Evet |
| A6 Altın küme + doğruluk | 10 sa | 57 sa | **4** | Evet |
| A7 Command + Adapter çeşitliliği | 10 sa | 67 sa | 2 | Evet |
| A8 İzleyici + olay + belge | 12 sa | **79 sa** | 3, **5** | **Evet — tam teslim** |

**Risk yönetimi (arc42 Bölüm 11):** A4 sonunda (35 saat) proje zaten "ekstre izleyen, kategorilendiren, bütçe aşımında rapor üreten ajan" tanımını karşılar. A5–A8 işin **mimari olarak değerli ama işlevsel olarak ek** kısmıdır. Süre daralırsa A7'nin PDF kısmı ve A8'in `watchdog` kısmı kırpılır (`TaramaliIzleyici` ve `--bir-kez` modu yeterlidir); **A6 asla kırpılmaz**, çünkü İster 4'ün kanıtıdır.

---

## 5.6 Kapsam

### 5.6.1 Kapsam içi (bu projede yapılacak)

- Yerel klasördeki CSV ve metin tabanlı PDF ekstre dosyalarının okunması (en az 2 farklı banka biçimi + jenerik CSV)
- İşlemlerin kalıcı olarak yerel SQLite'a idempotent biçimde yazılması
- Kural tabanlı ve LLM tabanlı sınıflandırma, tek port arkasında, aynı sözleşme testiyle
- Kategori ağacı, bütçe tanımları, Specification tabanlı bütçe kuralları
- Bütçe aşım raporu (Markdown + konsol)
- Kategori düzeltme ve geri alma (Command)
- Gizlilik: LLM'e giden veride maskeleme
- Doğruluk ölçümü: etiketli altın küme ile iki sınıflandırıcının karşılaştırması
- CLI arayüzü, klasör izleme (daemon modu)
- Tam dokümantasyon: arc42, C4, 4+1, trade-off tablosu, ≥ 6 ADR

### 5.6.2 Kapsam dışı (açık liste ve gerekçeleri)

| # | Kapsam dışı | Neden | Nereye yazılır |
|---|---|---|---|
| 1 | **Gerçek banka API'si / Open Banking entegrasyonu** | Yasal ve sözleşmesel erişim gerekir; dönem projesinde elde edilemez. Mimari açıdan zaten **çözülmüş sayılır**: yeni bir `EkstreOkuyucu` adaptörü eklemek yeterlidir — Adapter kalıbının genişletilebilirlik kanıtı bu maddedir | arc42 B.2 (Kısıtlar), `ADR-0003` |
| 2 | **Çok kullanıcılı çalışma** | Tek kullanıcılı masaüstü ajanı; eşzamanlılık, kiracı ayrımı ve satır düzeyi yetkilendirme karmaşıklığı projenin öğrenme hedefiyle ilgisiz | arc42 B.1 (Hedefler) |
| 3 | **Kimlik doğrulama / yetkilendirme** | #2'nin sonucu. Tek kullanıcı, yerel dosya sistemi izinleriyle korunur. "Her niteliği en üst düzeye çıkarmaya çalışmak maliyeti patlatır" (h12) | arc42 B.10 |
| 4 | **Web veya mobil arayüz** | Giriş adaptörü değiştirmek Hexagonal'da ucuzdur; ama HTML/JS yazmak mimari öğrenmeye hiçbir şey katmaz, yalnızca süre yer. CLI de bir giriş adaptörüdür (h11) | `ADR-0001` Sonuçlar |
| 5 | **Mikroservis mimarisi, Docker, Kubernetes** | **Bilinçli red.** Hocanın maddeleri birebir geçerli: *"Ağ güvenilmezdir"*, *"İşletme yükü büyüktür: küçük ekip için fazla gelir"* (h11). Tek kişilik projede bağımsız ölçeklemeye ihtiyaç yok | **Trade-off tablosunda bir satır**, `ADR-0001` |
| 6 | **Gerçek zamanlı bildirim (SMS, e-posta, push)** | `RaporYayinlayici` portu zaten var; yeni bir adaptör meselesi. Dış servis bağımlılığı "harici servise bağımlı olmayan çalışma" kısıtıyla çelişir | arc42 B.2 |
| 7 | **Çoklu para birimi dönüşümü (kur servisi)** | `Para` değer nesnesi birimi taşır ve karışık birim toplamayı **reddeder**; ama kur çevirisi yapmaz. İkinci bir dış servis + tarihsel kur verisi gerekir | `Para` docstring'i, arc42 B.12 |
| 8 | **Taranmış (görüntü) PDF ve OCR** | Tesseract bağımlılığı, dil modeli, düşük doğruluk. Metin tabanlı PDF yeterli; taranmış dosya `DesteklenmeyenEkstreBicimi` ile açıkça reddedilir, sessizce boş geçilmez | `PdfEkstreOkuyucu`, arc42 B.11 (Riskler) |
| 9 | **Kendi makine öğrenmesi modelimizi eğitmek** | 150 etiketli örnekle model eğitilmez; ayrıca üçüncü bir sınıflandırıcı mimari olarak **hiçbir şey kanıtlamaz** (port zaten N gerçeklemeyi destekliyor). *"Varyant azsa kalıp fayda değil yük getirir"* (h7) | `ADR-0002` Sonuçlar |
| 10 | **Veritabanı şifreleme / KVKK uyum sertifikasyonu** | Gizlilik hedefimiz dar ve ölçülebilir: *LLM'e giden veride maskeleme*. "Tam KVKK uyumu" ölçülebilir bir senaryoya çevrilemez, dolayısıyla gereksinim değildir (h12, "sıfat yerine senaryo") | arc42 B.10 |
| 11 | **ORM ve göç (migration) aracı** | §5.2.4'te gerekçelendirildi. Basit `sema_surumu` tablosu + elle yazılmış `migrate_v1_v2.sql` yeterli | `ADR-0010` (Reddedildi) |
| 12 | **Çoklu dil (i18n)** | Tek dil: Türkçe. Hocanın *"tüm kod tabanında tek dil ve tek gelenek"* kuralı (h2-h3, Table 2.1) | Kodlama standardı |
| 13 | **Yatırım/finans tavsiyesi, harcama tahmini, "ne yapmalısın" önerileri** | **Bilinçli ve ilkesel red.** Ajan *geçmişi raporlar*, gelecek önermez. Bir LLM'in kişisel finans tavsiyesi üretmesi hem ölçülemez hem sorumluluk doğurur. *"Mimari kararların sorumluluğu hâlâ insandadır"* (h1) | arc42 B.1, istem dosyasında açık yasak + `test_istem_tavsiye_istemiyor` |
| 14 | **Gerçek LLM çağrısı içeren CI testi** | Maliyet, yavaşlık, belirsizlik. Kayıtlı yanıt (fixture) mekanizması bunun yerine geçer; gerçek çağrı yalnızca elle `LLM_KAYIT=1` ile | §5.4.1 |

### 5.6.3 "Kapsam dışı ama mimaride yeri hazır" maddeleri

Aşağıdaki maddeler **yapılmayacak** ama mimari onları **bedelsiz kabul edebilecek** durumdadır. Bu liste, savunmada Open-Closed ilkesinin (h7) kanıtı olarak sunulur:

| Gelecek istek | Kaç yeni sınıf | Kaç mevcut dosya değişir |
|---|---|---|
| Yeni banka CSV biçimi | 1 (`XBankasiCsvAdaptoru`) | 1 (`kurulum.py` kayıt satırı) |
| Yeni bütçe kuralı türü | 1 (`...Kurali`) | 1 (yapılandırma) |
| Yeni rapor biçimi (HTML, CSV) | 1 (`HtmlRapor`) | 1 (`kurulum.py`) |
| Farklı LLM sağlayıcısı | 1 (`YeniHttpLlmIstemcisi`) | 1 (`kurulum.py`) |
| Yeni bildirim kanalı | 1 (olay dinleyicisi) | **0** — yayınlayan değişmez (h11, Event-Driven) |
| Web arayüzü | 1 giriş adaptörü | **0** — çekirdek ve portlar değişmez |

> **Teslim öncesi öz-değerlendirme notu (h7/h10):** Bu tablodaki "kaç dosya" sayıları tahmin değil, **ölçüm**dür; A7 sonunda `git diff --stat` çıktısıyla raporda belgelenecektir. Hocanın *"Bir kalıbı bilmek, onu yazabilmek değil; ne zaman kullanmamak gerektiğini bilmektir"* uyarısı gereği, kapsam dışı listesindeki her madde aynı zamanda bir **"kalıp eklemedik"** kararıdır ve bedeli yukarıda açıkça yazılmıştır.