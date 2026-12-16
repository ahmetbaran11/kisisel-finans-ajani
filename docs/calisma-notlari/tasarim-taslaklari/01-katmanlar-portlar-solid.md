# Bölüm 5 — Clean Architecture Katmanları, Portlar, Klasör Yapısı ve SOLID Eşlemesi

> Bu bölüm, projenin **Modül Görünümü**nü (h1, Bass/Clements'in üç yapı türünden birincisi) ve **arc42 Bölüm 5 — Yapı Taşı Görünümü**nü oluşturur. Buradaki her karar, h12'deki "Ne (What) / Nasıl (How) / Neden (Why)" üçlüsüne göre gerekçelendirilmiş ve ilgili ADR'ye bağlanmıştır.

---

## 5.1 Mimari stil kararı ve katman modeli

### 5.1.1 Hangi stil, neden?

h11'de hoca beş mimari stili ve "birbirini dışlamazlar; üç ayrı soruya cevap verirler" ayrımını verdi. Projede bu ayrımı birebir kullanıyoruz:

| Soru (h11) | Seçilen stil | Gerekçe |
|---|---|---|
| **İç yapı** nasıl kurulur? | **Clean Architecture** (Hexagonal / Ports & Adapters'ın katmanlı yazımı) | İş kuralları (kategorilendirme, bütçe değerlendirme, idempotentlik) uzun ömürlü; LLM sağlayıcısı, banka ekstre biçimi ve veritabanı kısa ömürlü. h11 tablosu: Hexagonal'ın test edilebilirliği 3/3. İsterimiz "iki sınıflandırıcı aynı sözleşme testini geçer" olduğu için test edilebilirlik birinci öncelik. |
| **Sınır ve dağıtım** nasıl olur? | **Modüler Monolit** (tek dağıtım, iş alanına göre modüller) | h11: "Mikroservisin getirdiği ağ ve işletme yükünü kaldıracak ekip yoksa Modular Monolith." Tek kişilik öğrenci projesi, tek kullanıcılı masaüstü ajan. Mikroservis **bilinçli olarak reddedildi** (ADR-0001, "Değerlendirilen seçenekler" C maddesi). |
| **İletişim** nasıl olur? | **Olay güdümlü** (program içi olay kanalı) | h11: İşleme hattının adımları gevşek bağlı kalsın. `EkstreBulundu → EkstreIceAktarildi → IslemlerSiniflandirildi → ButceAsildi` olayları, isterge 3'teki "adımlar ayrıdır" maddesinin kod karşılığıdır. Kanal ayrı bir mesaj kuyruğu yazılımı değil, program içi `OlayKanali` sınıfıdır (h11: "küçük sistemlerde program içi bir sınıf"). |

**Saf Layered neden reddedildi:** h11'in DİKKAT ET maddesi — *"İş katmanı veri katmanına sıkı bağlıdır: kuralı veritabanı olmadan denemek zordur."* Bizim isterimiz tam da sınıflandırıcıyı veritabanı ve LLM olmadan ölçmek. Bu red ADR-0001'de yazılıdır.

### 5.1.2 Dört katman + bileşim kökü

```mermaid
flowchart TB
    subgraph L4["Katman 4 - Arayuz / Giris Adaptorleri"]
        CLI["CLI komutlari"]
        IZL["Klasor Izleyici Servisi"]
    end
    subgraph L3["Katman 3 - Altyapi / Cikis Adaptorleri"]
        EKS["Ekstre Adaptorleri<br/>CSV / PDF / Banka"]
        SIN["Siniflandirici Gerceklemeleri<br/>Kural / LLM / Zincir / Susleyiciler"]
        KAL["Kalicilik<br/>SQLite / Bellek"]
        MSK["Maskeleyici"]
        RAP["Rapor Yayinlayici"]
    end
    subgraph L2["Katman 2 - Uygulama / Use-Case"]
        UC["Kullanim Durumlari<br/>IceAktar, Siniflandir, Duzelt,<br/>GeriAl, ButceKontrol, RaporUret"]
        PORT["PORTLAR (arayuzler)<br/>Siniflandirici, EkstreOkuyucu,<br/>IslemDeposu, Maskeleyici, ..."]
        KMT["Komut + KomutGecmisi"]
    end
    subgraph L1["Katman 1 - Domain / Cekirdek"]
        VAR["Varliklar<br/>Islem, Ekstre, Butce"]
        DEG["Deger Nesneleri<br/>Para, KategoriKodu, Donem"]
        KUR["Butce Kurallari<br/>Specification"]
    end

    KUROL["Kurulum / Bilesim Koku<br/>(konteyner.py - tek 'new' noktasi)"]

    CLI --> UC
    IZL --> UC
    UC --> PORT
    UC --> VAR
    UC --> DEG
    UC --> KUR
    PORT --> DEG
    KUR --> DEG
    KUR --> VAR
    VAR --> DEG
    EKS -.->|"uygular"| PORT
    SIN -.->|"uygular"| PORT
    KAL -.->|"uygular"| PORT
    MSK -.->|"uygular"| PORT
    RAP -.->|"uygular"| PORT
    KUROL --> L3
    KUROL --> L4
    KUROL --> L2
```

**Okuma notu (h6, lejant zorunluluğu):** Düz ok = "bağımlıdır / kullanır". Kesikli ok = "arayüzü uygular". Dikkat edilecek nokta: Altyapı katmanından Uygulama katmanına giden oklar **kesiklidir** — yani altyapı, uygulama katmanının *tanımladığı* arayüze uyar. h11'in deyimiyle **bağımlılığın yönü çevrilmiştir**: "Önce: kural teknolojiye bağlı. Sonra: teknoloji kurala bağlı." Domain katmanı hiç ok almaz ve hiç ok göndermez — h12'nin Geliştirme Görünümü notu: *"Ok almayan paket özgürdür."*

---

## 5.2 Katmanlar: ad, sorumluluk, içindeki tipler

### Katman 1 — `domain` (Çekirdek / İş Alanı)

**Tek cümleyle sorumluluğu (h11 cohesion testi, "ve" demeden):** Para, işlem, kategori ve bütçe kavramlarının değişmez kurallarını tutar.

**Hiçbir teknolojiyi tanımaz.** h11'in DİKKAT ET maddesi birebir uygulanır: *"Çekirdek sınıfında SQL ya da HTTP kodu görülmemeli."* Bu, 5.4'teki `test_domain_saf` ile otomatik zorlanır.

| Tip türü | Örnekler | Not |
|---|---|---|
| **Varlık (entity)** — kimliği olan, yaşam döngüsü boyunca değişen | `Islem`, `Ekstre`, `Butce`, `KategoriAtamasi` | UML'de `<<entity>>` stereotipi ile işaretlenir (h4/h5) |
| **Değer nesnesi (value object)** — kimliği yok, değeri eşitliği belirler, **değişmez** | `Para` (tutar_kurus + para_birimi), `KategoriKodu`, `Donem`, `HesapNo`, `IslemImzasi`, `GuvenSkoru`, `EkstreParmakIzi` | `@dataclass(frozen=True)`. Kapsülleme (h2): ham IBAN dışarıya hiç verilmez, yalnızca `maskeli()` metodu açılır |
| **Alan kuralı (Specification)** | `ButceKurali` (arayüz), `KategoriLimitiKurali`, `AylikToplamKurali`, `OlagandisiHarcamaKurali`, `VeKurali`/`VeyaKurali`/`DegilKurali` | Saf fonksiyon gibi, yan etkisiz (h1: fonksiyonel paradigma). Bileşik kurallar Composite yapısıdır (h10) |
| **Alan olayı** | `IslemSiniflandirildi`, `ButceAsildi`, `KategoriDuzeltildi` | Geçmiş zamanla adlandırılır (h11 kuralı) |
| **Alan hatası** | `GecersizTutarHatasi`, `TanimsizKategoriHatasi` | |

**"Değişmek için tek neden" (h2/h3, SRP):**
- `Islem` → işlem alanlarının iş kuralı değişirse
- `Para` → para birimi/yuvarlama kuralı değişirse
- `ButceKurali` → bütçe değerlendirme semantiği değişirse

---

### Katman 2 — `uygulama` (Use-Case / Etkileşim)

**Tek cümleyle sorumluluğu:** Kullanıcının isteklerini adım adım yürütür ve bunu yalnızca port arayüzleri üzerinden yapar.

| Tip türü | Örnekler |
|---|---|
| **Use-case (etkileşim) sınıfı** | `EkstreIceAktar`, `IslemleriSiniflandir`, `KategoriDuzelt`, `DuzeltmeyiGeriAl`, `ButceKontrolEt`, `RaporUret` |
| **Port arayüzü (çıkış)** | `Siniflandirici`, `EkstreOkuyucu`, `IslemDeposu`, `ButceDeposu`, `KategoriAtamaDeposu`, `EkstreKaydiDeposu`, `Maskeleyici`, `RaporYayinlayici`, `OlayKanali`, `Saat` |
| **Port arayüzü (giriş)** | `IceAktarmaKullanimi`, `SiniflandirmaKullanimi`, `DuzeltmeKullanimi`, `RaporKullanimi` |
| **Komut nesnesi (Command)** | `Komut` (arayüz: `calistir()` / `geriAl()`), `KategoriDuzeltKomutu`, `TopluKategoriDuzeltKomutu` (MakroKomut), `KomutGecmisi` (undo yığını) |
| **DTO (girdi/çıktı veri nesnesi)** | `EkstreIceAktarmaIstegi`, `IceAktarmaSonucu`, `SiniflandirmaOzeti`, `ButceDegerlendirmesi`, `RaporIstegi` |

**Kritik kural (isterge 1):** Bu katmanda `LLM`, `OpenAI`, `Anthropic`, `SQL`, `CSV`, `PDF`, `requests`, `httpx` kelimeleri **hiç geçmez**. Bu, h8-9'daki hocanın DİKKAT'inin projedeki karşılığıdır: *"Kumanda sınıfında Projeksiyon ya da Isik kelimesi hiç geçmiyor. Yalnızca Komut arayüzünü tanıyor."* Otomatik testle zorlanır (5.4.3).

---

### Katman 3 — `altyapi` (Çıkış Adaptörleri)

**Tek cümleyle sorumluluğu:** Uygulama katmanının tanımladığı portları belirli teknolojilerle gerçekler.

| Tip türü | Örnekler | Kalıp |
|---|---|---|
| **Ekstre adaptörleri** | `GarantiCsvAdaptoru`, `IsBankasiCsvAdaptoru`, `PdfEkstreAdaptoru`, ortak kod için `TemelCsvEkstreOkuyucu` (abstract class) | **Adapter** (h10) + **Factory Method** (h7) |
| **Sınıflandırıcı gerçeklemeleri** | `KuralTabanliSiniflandirici`, `LlmSiniflandirici`, `VarsayilanSiniflandirici` | **Strategy** (h7) |
| **Sınıflandırıcı birleştiriciler** | `ZincirSiniflandirici` | **Chain of Responsibility** (h8-9) |
| **Sınıflandırıcı süsleyiciler** | `MaskeleyenSiniflandirici`, `OnbellekliSiniflandirici`, `LoglayanSiniflandirici`, `YenidenDeneyenSiniflandirici` | **Decorator** (h10) |
| **Depo gerçeklemeleri** | `SqliteIslemDeposu`, `SqliteButceDeposu`, `BellekIslemDeposu` (test için) | **Repository** |
| **Sarmalayıcılar** | `LlmIstemciSarmalayici`, `DosyaIzleyiciSarmalayici`, `PdfAyristiriciSarmalayici` | h2'deki **crack stopper / abstraction boundary** |
| **Gizlilik** | `RegexMaskeleyici` | |
| **Raporlama** | `MarkdownRaporBicimlendirici`, `KonsolRaporYayinlayici`, `DosyaRaporYayinlayici` | |
| **İstem (prompt) dosyası** | `istemler/kategori_promptu_v3.md` | h1 "Software 3.0: istem = program" → depoda versiyonlanır |

**Soyut sınıf mı, arayüz mi? (h2 kuralı birebir):** *"Ortak kod ve veri paylaşılacaksa abstract class; sadece 'şunu yapabilir' sözleşmesi gerekiyorsa interface."* → `Siniflandirici` ve `EkstreOkuyucu` **arayüz (Protocol)**; CSV adaptörlerinin paylaştığı satır normalizasyon kodu için `TemelCsvEkstreOkuyucu` **abstract class**.

---

### Katman 4 — `arayuz` (Giriş Adaptörleri)

**Tek cümleyle sorumluluğu:** Dış dünyadan gelen tetikleyicileri use-case çağrılarına çevirir.

| Tip | Örnek |
|---|---|
| CLI komutları | `ana.py` (`ice-aktar`, `siniflandir`, `duzelt`, `geri-al`, `rapor`, `izle`) |
| Dosya izleme servisi | `IzleyiciServisi` — `watchdog` olaylarını `EkstreBulundu` olayına çevirir |
| Ön yüz (Facade) | `EkstreIslemeOnYuzu` — "tek kapı", içinde iş mantığı yok, yalnızca use-case'leri sırayla çağırır (h10 Facade + God Object uyarısı) |

---

### Bileşim Kökü — `kurulum`

**Tek cümleyle sorumluluğu:** Bütün somut nesneleri bir kez yaratır ve birbirine takar.

h7'nin "dürüst not"u burada uygulanır: *"'Hangi servis?' kararı yok olmadı; projenin tek bir noktasına taşındı."* Projede `new`/somut sınıf adı **yalnızca** `kurulum/konteyner.py` içinde geçer.

```python
# kurulum/konteyner.py  (özet)
def siniflandirici_kur(ayarlar: Ayarlar) -> Siniflandirici:
    kural = KuralTabanliSiniflandirici(ayarlar.kategori_kurallari)
    if not ayarlar.llm_acik:
        return LoglayanSiniflandirici(kural, kayit_defteri)

    llm = LlmSiniflandirici(LlmIstemciSarmalayici(ayarlar.llm), ayarlar.istem_yolu)
    zincir = ZincirSiniflandirici([kural, llm, VarsayilanSiniflandirici()])
    # SIRA KRİTİK: maskeleme EN DIŞTA (h10 DİKKAT ET: "sarma sırası sonucu etkiliyorsa hata yapmak kolaydır")
    return MaskeleyenSiniflandirici(
        LoglayanSiniflandirici(OnbellekliSiniflandirici(zincir), kayit_defteri),
        RegexMaskeleyici(),
    )
```

> **Use-case bu fonksiyonun döndürdüğü nesnenin zincir mi, süsleyici mi, kural mı olduğunu bilmez.** Hepsi `Siniflandirici`dir — bu, h2'deki **LSP**'nin ve h7'deki **Strategy**'nin aynı anda kanıtıdır.

---

## 5.3 Klasör / dosya ağacı

### 5.3.1 Dil seçimi: Python (öneri)

| Gerekçe | Açıklama |
|---|---|
| **LLM ekosistemi birinci sınıf** | `anthropic` / `openai` SDK'ları, istem yönetimi, JSON şema zorlaması Python'da en olgun |
| **Ekstre ayrıştırma hazır** | `pdfplumber`, `pandas`, `chardet`, `watchdog` → h10'un "Reinventing the Wheel" anti-kalıbından kaçınmanın doğrudan yolu |
| **`typing.Protocol` ile yapısal tipleme** | DIP'i **kalıtım olmadan** kurar: `KuralTabanliSiniflandirici` hiçbir şeyi `extends` etmeden porta uyar. h2'nin "kalıtım yerine kompozisyon" tercihinin dil düzeyindeki desteği |
| **`@dataclass(frozen=True)`** | Değer nesnesi ve immutable rapor nesnesi tek satırda; h7'deki Builder'ın "alanlar final, kurucu private" amacını dilin kendisi sağlar |
| **pytest parametrik sözleşme testi** | Aynı test sınıfının iki gerçeklemeye uygulanması (isterge 1'in kalbi) pytest'te en az tören ile yazılır |
| **Tek dosya dağıtımı** | Tek kullanıcılı masaüstü ajan; `pipx` / `PyInstaller` yeterli, sunucu gerekmez |

**Dürüst bedel (ADR-0002'de yazılacak):** Python derleyicisi katman sınırını **zorlamaz**. C#'ta `Domain.csproj`'un referansı olmaması bunu derleme hatasına çevirir. Python'da bu boşluk **import-linter + mimari test** ile kapatılır (5.4). Bu, trade-off tablosunda "Esneklik ↔ Güvence" satırı olarak yer alır.

### 5.3.2 Ağaç

```
finans-ajani/
├── pyproject.toml
├── setup.cfg                      # import-linter sözleşmeleri burada
├── Makefile                       # make test / make mimari / make dokuman
├── README.md
├── .github/
│   └── workflows/
│       └── ci.yml                 # lint-imports + pytest + diyagram üretimi
│
├── src/
│   └── finans_ajani/
│       ├── __init__.py
│       │
│       ├── domain/                           # ── KATMAN 1 ──
│       │   ├── varliklar/
│       │   │   ├── islem.py                  # Islem (entity)
│       │   │   ├── ekstre.py                 # Ekstre (entity)
│       │   │   ├── butce.py                  # Butce (entity)
│       │   │   └── kategori_atamasi.py       # KategoriAtamasi (entity, gecmisi tutar)
│       │   ├── deger_nesneleri/
│       │   │   ├── para.py                   # Para(tutar_kurus, para_birimi)
│       │   │   ├── kategori_kodu.py          # KategoriKodu + DIGER sabiti
│       │   │   ├── donem.py                  # Donem(yil, ay)
│       │   │   ├── hesap_no.py               # HesapNo.maskeli()
│       │   │   ├── islem_imzasi.py           # idempotentlik anahtari
│       │   │   ├── ekstre_parmak_izi.py      # dosya hash'i
│       │   │   └── guven_skoru.py            # GuvenSkoru (0.0 - 1.0)
│       │   ├── kurallar/                     # Specification
│       │   │   ├── butce_kurali.py           # ButceKurali (arayuz)
│       │   │   ├── kategori_limiti_kurali.py
│       │   │   ├── aylik_toplam_kurali.py
│       │   │   ├── olagandisi_harcama_kurali.py
│       │   │   └── bilesik_kurallar.py       # VeKurali / VeyaKurali / DegilKurali
│       │   ├── olaylar/
│       │   │   └── alan_olaylari.py
│       │   └── hatalar.py
│       │
│       ├── uygulama/                         # ── KATMAN 2 ──
│       │   ├── portlar/
│       │   │   ├── siniflandirici.py         # ⭐ ISTERGE 1'in portu
│       │   │   ├── ekstre_okuyucu.py
│       │   │   ├── islem_deposu.py
│       │   │   ├── butce_deposu.py
│       │   │   ├── kategori_atama_deposu.py
│       │   │   ├── ekstre_kaydi_deposu.py    # idempotentlik icin
│       │   │   ├── maskeleyici.py
│       │   │   ├── rapor_yayinlayici.py
│       │   │   ├── olay_kanali.py
│       │   │   └── saat.py                   # test icin SabitSaat
│       │   ├── kullanim_durumlari/
│       │   │   ├── ekstre_ice_aktar.py
│       │   │   ├── islemleri_siniflandir.py
│       │   │   ├── kategori_duzelt.py
│       │   │   ├── duzeltmeyi_geri_al.py
│       │   │   ├── butce_kontrol_et.py
│       │   │   └── rapor_uret.py
│       │   ├── komutlar/
│       │   │   ├── komut.py                  # Komut arayuzu: calistir/geriAl
│       │   │   ├── kategori_duzelt_komutu.py
│       │   │   ├── toplu_duzelt_komutu.py    # MakroKomut
│       │   │   └── komut_gecmisi.py          # undo yigini
│       │   └── dto/
│       │       ├── ice_aktarma.py
│       │       ├── siniflandirma.py
│       │       ├── butce.py
│       │       └── rapor.py
│       │
│       ├── altyapi/                          # ── KATMAN 3 ──
│       │   ├── ekstre/
│       │   │   ├── temel_csv_ekstre_okuyucu.py    # abstract class (ortak kod)
│       │   │   ├── garanti_csv_adaptoru.py
│       │   │   ├── isbankasi_csv_adaptoru.py
│       │   │   ├── yapikredi_csv_adaptoru.py
│       │   │   ├── pdf_ekstre_adaptoru.py
│       │   │   ├── pdf_ayristirici_sarmalayici.py
│       │   │   └── ekstre_okuyucu_fabrikasi.py    # Factory Method
│       │   ├── siniflandirma/
│       │   │   ├── kural_tabanli_siniflandirici.py
│       │   │   ├── llm_siniflandirici.py
│       │   │   ├── llm_istemci_sarmalayici.py     # crack stopper
│       │   │   ├── varsayilan_siniflandirici.py   # zincirin son halkasi
│       │   │   ├── zincir_siniflandirici.py       # Chain of Responsibility
│       │   │   ├── maskeleyen_siniflandirici.py   # Decorator  (EN DISTA)
│       │   │   ├── onbellekli_siniflandirici.py   # Decorator
│       │   │   ├── loglayan_siniflandirici.py     # Decorator
│       │   │   ├── yeniden_deneyen_siniflandirici.py
│       │   │   └── istemler/
│       │   │       ├── kategori_promptu_v1.md
│       │   │       ├── kategori_promptu_v2.md
│       │   │       └── kategori_promptu_v3.md     # istem = program, versiyonlu
│       │   ├── kalicilik/
│       │   │   ├── sqlite/
│       │   │   │   ├── sema.sql
│       │   │   │   ├── baglanti.py
│       │   │   │   ├── sqlite_islem_deposu.py
│       │   │   │   ├── sqlite_butce_deposu.py
│       │   │   │   ├── sqlite_atama_deposu.py
│       │   │   │   ├── sqlite_ekstre_kaydi_deposu.py
│       │   │   │   └── specification_cevirici.py  # ButceKurali -> WHERE
│       │   │   └── bellek/
│       │   │       ├── bellek_islem_deposu.py
│       │   │       ├── bellek_butce_deposu.py
│       │   │       └── bellek_atama_deposu.py
│       │   ├── gizlilik/
│       │   │   ├── regex_maskeleyici.py
│       │   │   └── maskeleme_desenleri.py    # IBAN, kart no, ad-soyad, telefon
│       │   ├── raporlama/
│       │   │   ├── rapor_builder.py          # Builder
│       │   │   ├── markdown_rapor_bicimlendirici.py
│       │   │   ├── csv_rapor_bicimlendirici.py
│       │   │   ├── konsol_rapor_yayinlayici.py
│       │   │   └── dosya_rapor_yayinlayici.py
│       │   ├── izleme/
│       │   │   ├── klasor_izleyici.py        # watchdog
│       │   │   └── dosya_izleyici_sarmalayici.py
│       │   └── olay/
│       │       └── bellek_olay_kanali.py
│       │
│       ├── arayuz/                           # ── KATMAN 4 ──
│       │   ├── cli/
│       │   │   ├── ana.py
│       │   │   └── komut_ayristirici.py
│       │   ├── ekstre_isleme_on_yuzu.py      # Facade (is mantigi YOK)
│       │   └── izleyici_servisi.py
│       │
│       └── kurulum/                          # ── BILESIM KOKU ──
│           ├── konteyner.py                  # tek "new" noktasi
│           ├── ayarlar.py                    # ortam degiskenleri, API anahtari
│           └── yapilandirma/
│               ├── kategori_kurallari.yaml   # DRY: yapilandirma koddan cikti
│               ├── butce_limitleri.yaml
│               └── banka_kolon_eslemeleri.yaml
│
├── tests/
│   ├── conftest.py
│   ├── sozlesme/                             # ⭐ ISTERGE 1
│   │   ├── siniflandirici_sozlesmesi.py      # soyut sozlesme testi
│   │   ├── test_kural_tabanli_siniflandirici.py
│   │   ├── test_llm_siniflandirici.py
│   │   ├── test_zincir_siniflandirici.py
│   │   ├── test_susleyici_siniflandiricilar.py
│   │   ├── islem_deposu_sozlesmesi.py
│   │   ├── test_sqlite_islem_deposu.py
│   │   ├── test_bellek_islem_deposu.py
│   │   ├── ekstre_okuyucu_sozlesmesi.py
│   │   └── test_banka_adaptorleri.py
│   ├── mimari/                               # ⭐ bagimlilik yonu testi
│   │   ├── test_bagimlilik_yonu.py
│   │   ├── test_domain_saf.py
│   │   └── test_usecase_teknoloji_tanimaz.py
│   ├── kullanim_durumu/
│   │   ├── test_ekstre_ice_aktar.py          # idempotentlik testi burada
│   │   ├── test_islemleri_siniflandir.py
│   │   ├── test_kategori_duzelt_ve_geri_al.py
│   │   ├── test_butce_kontrol_et.py
│   │   └── test_rapor_uret.py
│   ├── birim/
│   │   ├── test_para.py
│   │   ├── test_butce_kurallari.py
│   │   └── test_maskeleyici.py
│   ├── gizlilik/
│   │   └── test_llm_e_maskelenmis_veri_gider.py
│   ├── dogruluk/                             # kalite niteligi olcumu
│   │   ├── etiketli_veri/etiketli_islemler.csv
│   │   └── test_dogruluk_karsilastirmasi.py
│   ├── sahte/
│   │   ├── sahte_llm_istemcisi.py
│   │   ├── casus_islem_deposu.py             # yan etki denetimi icin
│   │   └── sabit_saat.py
│   └── veri/
│       ├── garanti_ornek.csv
│       ├── isbankasi_ornek.csv
│       └── ornek_ekstre.pdf
│
└── docs/
    ├── arc42/
    │   ├── 01-giris-ve-hedefler.adoc
    │   ├── ... (02 - 11)
    │   └── 12-sozlukce.adoc
    ├── adr/
    │   ├── 0001-mimari-stil-clean-architecture.md
    │   ├── 0002-dil-secimi-python-ve-mimari-test.md
    │   ├── 0003-siniflandirici-portu-ve-dip.md
    │   ├── 0004-ekstre-bicimleri-icin-adapter.md
    │   ├── 0005-idempotent-ice-aktarma.md
    │   ├── 0006-llm-verisinde-maskeleme-ve-susleyici-sirasi.md
    │   ├── 0007-singleton-yerine-bagimlilik-enjeksiyonu.md
    │   └── 0008-c4-code-duzeyi-elle-modellenmez.md
    ├── c4/
    │   ├── workspace.dsl                     # Structurizr: tek model, cok gorunum
    │   └── legend.md
    ├── diagrams/                             # PlantUML kaynaklari (.puml)
    │   ├── sinif-siniflandirici-portu.puml
    │   ├── sira-ice-aktarma.puml
    │   ├── sira-idempotentlik.puml
    │   ├── sira-geri-alma.puml
    │   └── durum-ekstre-yasam-dongusu.puml
    └── views/                                # 4+1
        ├── mantiksal.adoc
        ├── gelistirme.adoc
        ├── surec.adoc
        ├── fiziksel.adoc
        └── senaryolar.adoc
```

### 5.3.3 C# alternatifi (kısa)

Aynı mimari C#'ta **proje başına katman** olarak kurulur; bağımlılık yönünü derleyici zorlar:

```
FinansAjani.sln
├── src/
│   ├── FinansAjani.Domain/          # ProjectReference: YOK
│   ├── FinansAjani.Uygulama/        # -> Domain
│   ├── FinansAjani.Altyapi/         # -> Uygulama, Domain
│   ├── FinansAjani.Arayuz/          # -> Uygulama, Domain
│   └── FinansAjani.Kurulum/         # -> hepsi (Program.cs, MS.DI)
└── tests/
    ├── FinansAjani.Testler.Sozlesme/   # xUnit abstract base class
    └── FinansAjani.Testler.Mimari/     # NetArchTest.Rules / ArchUnitNET
```

| Konu | Python | C# |
|---|---|---|
| Port tanımı | `typing.Protocol` (yapısal) | `interface ISiniflandirici` (nominal) |
| Değer nesnesi | `@dataclass(frozen=True)` | `record` / `readonly struct` |
| Bağımlılık enjeksiyonu | elle `konteyner.py` | `Microsoft.Extensions.DependencyInjection` |
| Katman zorlaması | import-linter + pytest | **derleyici** (ProjectReference) + NetArchTest |
| Sözleşme testi | `pytest` soyut test sınıfı | xUnit `abstract class SiniflandiriciSozlesmeTesti` + iki türetme |
| **Kazanç** | LLM/PDF ekosistemi, hız | Derleme zamanı güvence |
| **Bedel** | Katman ihlali ancak testle yakalanır | LLM/ekstre kütüphane ekosistemi daha dar, kurulum ağır |

---

## 5.4 Bağımlılık yönü kuralı ve otomatik zorlanması

### 5.4.1 Kural (RFC 2119 dili ile — h4/h5)

> **K1.** Bağımlılık oku her zaman içe doğru **OLMALIDIR** (must): `arayuz → uygulama → domain` ve `altyapi → uygulama → domain`.
> **K2.** `domain` paketi, `finans_ajani` içindeki başka hiçbir paketi ithal **ETMEMELİDİR** (must not).
> **K3.** `uygulama` paketi, `altyapi` veya `arayuz` paketlerini ithal **ETMEMELİDİR** (must not).
> **K4.** `uygulama/kullanim_durumlari` içindeki hiçbir dosyada somut teknoloji adı (`llm`, `openai`, `anthropic`, `sqlite`, `csv`, `pdf`, `httpx`, `watchdog`) geçmemelidir (must not).
> **K5.** Somut adaptör sınıfı adı yalnızca `kurulum/` altında geçebilir (may).
> **K6.** `domain` ve `uygulama` paketlerinde `import sqlite3 / httpx / requests / anthropic / openai / pandas / watchdog / pdfplumber` bulunmamalıdır (must not).

**Neden otomatik zorlama? (h1, Drift ve Erosion):** Tasarlanan mimari (P) "use-case yalnızca portlara bağlıdır" der. Bu yazılı kalırsa **erozyon** kaçınılmazdır (h1: *"Belgelenmemiş mimari sessizce erozyona uğrar"*; h2 Kırık Camlar: *"bir geçici if daha"*). Testle zorlanınca P = D kalır.

### 5.4.2 import-linter sözleşmeleri (`setup.cfg`)

```ini
[importlinter]
root_package = finans_ajani
include_external_packages = True

[importlinter:contract:katman-sirasi]
name = K1 - Clean Architecture katman sirasi
type = layers
layers =
    finans_ajani.arayuz
    finans_ajani.altyapi
    finans_ajani.uygulama
    finans_ajani.domain
# NOT: finans_ajani.kurulum bilincli olarak listelenmedi.
# Bilesim koku butun katmanlari gorur; bu bir istisnadir ve ADR-0001'de yazilidir.

[importlinter:contract:usecase-adaptor-tanimaz]
name = K3 - Uygulama katmani altyapi ve arayuzu tanimaz
type = forbidden
source_modules =
    finans_ajani.uygulama
forbidden_modules =
    finans_ajani.altyapi
    finans_ajani.arayuz

[importlinter:contract:domain-saf]
name = K6 - Domain ve uygulama hicbir teknoloji kutuphanesi tanimaz
type = forbidden
source_modules =
    finans_ajani.domain
    finans_ajani.uygulama
forbidden_modules =
    sqlite3
    httpx
    requests
    anthropic
    openai
    pandas
    watchdog
    pdfplumber
    chardet

[importlinter:contract:portlar-bagimsiz]
name = Portlar yalnizca domain'e bagimlidir
type = forbidden
source_modules =
    finans_ajani.uygulama.portlar
forbidden_modules =
    finans_ajani.uygulama.kullanim_durumlari
    finans_ajani.altyapi
```

Çalıştırma: `lint-imports` → CI'da kırmızı/yeşil.

### 5.4.3 Mimari bağımlılık testi (dil bağımsız, AST tabanlı)

```python
# tests/mimari/test_bagimlilik_yonu.py
import ast
import pathlib
import pytest

KOK = pathlib.Path(__file__).resolve().parents[2] / "src" / "finans_ajani"

# Her katmanin ITHAL EDEBILECEGI katmanlar (kendisi haric)
IZINLI_BAGIMLILIKLAR = {
    "domain":   set(),                                        # K2
    "uygulama": {"domain"},                                   # K3
    "altyapi":  {"domain", "uygulama"},                       # K1
    "arayuz":   {"domain", "uygulama"},                       # K1
    "kurulum":  {"domain", "uygulama", "altyapi", "arayuz"},  # bilesim koku istisnasi
}


def _ithal_edilen_moduller(dosya: pathlib.Path):
    agac = ast.parse(dosya.read_text(encoding="utf-8"), filename=str(dosya))
    for dugum in ast.walk(agac):
        if isinstance(dugum, ast.Import):
            for ad in dugum.names:
                yield ad.name
        elif isinstance(dugum, ast.ImportFrom) and dugum.module and dugum.level == 0:
            yield dugum.module


@pytest.mark.parametrize("katman, izinli", sorted(IZINLI_BAGIMLILIKLAR.items()))
def test_katman_yalnizca_izinli_katmanlari_ithal_eder(katman, izinli):
    ihlaller = []
    for dosya in (KOK / katman).rglob("*.py"):
        for modul in _ithal_edilen_moduller(dosya):
            if not modul.startswith("finans_ajani."):
                continue
            hedef_katman = modul.split(".")[1]
            if hedef_katman != katman and hedef_katman not in izinli:
                ihlaller.append(f"{dosya.relative_to(KOK)} -> {modul}")
    assert not ihlaller, (
        f"'{katman}' katmani izinsiz katman(lar)i ithal ediyor "
        f"(bagimlilik yonu ihlali / mimari erozyon):\n  " + "\n  ".join(ihlaller)
    )
```

```python
# tests/mimari/test_usecase_teknoloji_tanimaz.py
import pathlib
import pytest

KOK = pathlib.Path(__file__).resolve().parents[2] / "src" / "finans_ajani"
YASAK_TERIMLER = ("llm", "openai", "anthropic", "sqlite", "select ", "insert ",
                  "csv", "pdf", "httpx", "requests", "watchdog", "pandas")
# NOT: "kural" yasak DEGILDIR - ButceKurali bir domain kavramidir.


@pytest.mark.parametrize(
    "dosya", sorted((KOK / "uygulama" / "kullanim_durumlari").rglob("*.py")),
    ids=lambda p: p.name,
)
def test_use_case_kodunda_teknoloji_adi_gecmez(dosya):
    """h8-9 DIKKAT'inin proje karsiligi:
    'Kumanda sinifinda Projeksiyon ya da Isik kelimesi hic gecmiyor.'"""
    metin = dosya.read_text(encoding="utf-8").lower()
    bulunanlar = [t for t in YASAK_TERIMLER if t in metin]
    assert not bulunanlar, (
        f"{dosya.name} use-case'i somut teknolojiyi taniyor: {bulunanlar}. "
        "Bu bir DIP ihlal belirtisidir (h2/h3)."
    )
```

### 5.4.4 CI adımı (`.github/workflows/ci.yml` özeti)

```yaml
      - run: lint-imports                     # K1, K3, K6
      - run: pytest tests/mimari -q           # K2, K4 (AST tabanli)
      - run: pytest tests/sozlesme -q         # ISTERGE 1
      - run: pytest tests/gizlilik -q         # ISTERGE 4
      - run: pytest tests/dogruluk -q -m "not canli"
      - run: structurizr-cli export -w docs/c4/workspace.dsl -f plantuml
      - run: asciidoctor-pdf docs/arc42/*.adoc
```

> **"Definition of done" maddesi (h4/h5 Kural 6):** Bir iş bitmiş sayılmadan önce `lint-imports` ve `pytest tests/mimari` yeşil olmalı, ilgili arc42 bölümü/ADR güncellenmiş olmalıdır.

---

## 5.5 ⭐ İSTER 1 — Tek sınıflandırıcı portu ve sözleşme testi

> **Projenin omurgası.** h2/h3'ün DIP'i, h7'nin Strategy'si, h2'nin LSP'si ve h12'nin "testle kanıtla, tahmine bırakma" ilkesi burada tek bir kod yapısında buluşur.

### 5.5.1 Port imzası

```python
# src/finans_ajani/uygulama/portlar/siniflandirici.py
"""Use-case katmaninin bagli oldugu TEK siniflandirici portu.

Bu dosya projenin 'acik arayuzudur' (h4/h5): sozlesmesi burada yazilidir ve
bu sozlesme tests/sozlesme/siniflandirici_sozlesmesi.py ile dogrulanir.
Hicbir gerceklemenin adi bu dosyada gecmez.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Protocol, runtime_checkable

from finans_ajani.domain.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.domain.deger_nesneleri.guven_skoru import GuvenSkoru


class IslemYonu(Enum):
    BORC = "BORC"        # hesaptan cikan
    ALACAK = "ALACAK"    # hesaba giren


class SiniflandiriciKaynagi(Enum):
    KURAL = "KURAL"
    LLM = "LLM"
    VARSAYILAN = "VARSAYILAN"    # hicbir halka karar veremedi


# ───────────────────────── GIRDI TIPI ─────────────────────────
@dataclass(frozen=True)
class SiniflandirmaIstegi:
    """Siniflandiriciya gonderilen tek islem.

    DIKKAT (gizlilik, isterge 4): bu nesne porta ulasmadan once
    MaskeleyenSiniflandirici tarafindan maskelenmis olabilir. Port,
    ham mi maskeli mi oldugunu bilmez ve bilmek zorunda degildir.
    """
    islem_id: str
    tarih: date
    aciklama: str                        # banka aciklama metni
    tutar_kurus: int                     # her zaman pozitif; yon ayri alanda
    yon: IslemYonu
    karsi_taraf: str | None = None       # isyeri / gonderen adi
    kanal: str | None = None             # POS / ATM / EFT / HAVALE / OTOMATIK_ODEME
    kategori_sozlugu: tuple[KategoriKodu, ...] = ()   # IZIN VERILEN kategoriler


# ───────────────────────── CIKTI TIPI ─────────────────────────
@dataclass(frozen=True)
class SiniflandirmaSonucu:
    kategori: KategoriKodu               # DAIMA kategori_sozlugu icinden
    guven: GuvenSkoru                    # 0.0 <= g <= 1.0
    kaynak: SiniflandiriciKaynagi
    gerekce: str = ""                    # insan okunur kisa aciklama (log/rapor icin)


# ───────────────────────── HATA HIYERARSISI ─────────────────────────
class SiniflandirmaHatasi(Exception):
    """Butun siniflandirma hatalarinin tabani. Use-case YALNIZCA bunu yakalar."""


class GecersizSiniflandirmaIstegiHatasi(SiniflandirmaHatasi):
    """Istek sozlesmeye uymuyor (bos sozluk, negatif tutar, bos islem_id).
    Programlama hatasidir; yeniden denemek anlamsizdir."""


class SiniflandiriciKullanilamazHatasi(SiniflandirmaHatasi):
    """Gecici engel (ag hatasi, kota, servis kapali).
    Zincir bir sonraki halkaya devreder (Chain of Responsibility)."""


class SiniflandirmaZamanAsimiHatasi(SiniflandiriciKullanilamazHatasi):
    """Yapilandirilmis sure asildi."""


# ───────────────────────── PORT ─────────────────────────
@runtime_checkable
class Siniflandirici(Protocol):
    """Bir islemi tek bir kategoriye atar.

    SOZLESME (gerceklemeler bunlara uymak ZORUNDADIR - must):
      S1. Donen kategori, istek.kategori_sozlugu icinde yer ALMALIDIR.
      S2. 0.0 <= guven <= 1.0 OLMALIDIR.
      S3. 'Karar veremedim' bir HATA DEGILDIR: KategoriKodu.DIGER + guven 0.0
          + kaynak VARSAYILAN donulur. None DONULMEZ.
      S4. Metot bir SORGUDUR (Command Query Separation, h2): hicbir depoya
          yazmaz, hicbir dosyayi degistirmez, girdi nesnesini degistirmez.
      S5. Yalnizca SiniflandirmaHatasi soyundan hata firlatilir.
          Hicbir gercekleme NotImplementedError / 'desteklenmiyor' firlatmaz (LSP).
      S6. Ayni istek, ayni yapilandirmayla ayni oturumda ayni kategoriyi dondurur.
      S7. Bos aciklama, cok uzun aciklama ve bilinmeyen kanal degerleri
          cokmeye yol acmaz (aptal korumali arayuz, h2).
    """

    def siniflandir(self, istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu:
        ...
```

**Neden `Protocol`, neden kalıtım değil?** h2'nin kuralı: *"Sadece 'şunu yapabilir' sözleşmesi gerekiyorsa interface."* `KuralTabanliSiniflandirici` hiçbir temel sınıftan türemeden bu porta uyar — **kalıtım yerine kompozisyon** (ADR-0003'te not edilir).

**Neden `kategori_sozlugu` istek içinde?** LLM'in uydurduğu (halüsinasyon) kategori, kapalı bir sözlükle sınırlanır. h1'in Stack Overflow 2025 bulgusu (*"%66'sı neredeyse doğru ama tam değil"*) bu kararın literatür gerekçesidir.

**Neden "karar veremedim" hata değil?** h8-9 Chain of Responsibility DİKKAT ET: *"Zincirin sonunda kimse işlemezse istek sahipsiz kalabilir."* Zincirin son halkası `VarsayilanSiniflandirici` daima `DIGER` döner — istek asla sahipsiz kalmaz.

### 5.5.2 Portun iki gerçeklemesi ve birleştiriciler

```mermaid
classDiagram
    class Siniflandirici {
        <<interface>>
        +siniflandir(istek) SiniflandirmaSonucu
    }
    class IslemleriSiniflandir {
        -siniflandirici: Siniflandirici
        -depo: IslemDeposu
        +calistir(talep) SiniflandirmaOzeti
    }
    class KuralTabanliSiniflandirici {
        -kurallar: list
        +siniflandir(istek) SiniflandirmaSonucu
    }
    class LlmSiniflandirici {
        -istemci: LlmIstemciSarmalayici
        -istem_yolu: Path
        +siniflandir(istek) SiniflandirmaSonucu
    }
    class VarsayilanSiniflandirici {
        +siniflandir(istek) SiniflandirmaSonucu
    }
    class ZincirSiniflandirici {
        -halkalar: list
        +siniflandir(istek) SiniflandirmaSonucu
    }
    class MaskeleyenSiniflandirici {
        -ic: Siniflandirici
        -maskeleyici: Maskeleyici
        +siniflandir(istek) SiniflandirmaSonucu
    }
    class OnbellekliSiniflandirici {
        -ic: Siniflandirici
        +siniflandir(istek) SiniflandirmaSonucu
    }

    IslemleriSiniflandir --> Siniflandirici : yalnizca portu tanir
    Siniflandirici <|.. KuralTabanliSiniflandirici
    Siniflandirici <|.. LlmSiniflandirici
    Siniflandirici <|.. VarsayilanSiniflandirici
    Siniflandirici <|.. ZincirSiniflandirici
    Siniflandirici <|.. MaskeleyenSiniflandirici
    Siniflandirici <|.. OnbellekliSiniflandirici
    ZincirSiniflandirici o-- Siniflandirici : halkalar
    MaskeleyenSiniflandirici o-- Siniflandirici : sarar
    OnbellekliSiniflandirici o-- Siniflandirici : sarar
```

**Dikkat edilecek nokta:** `IslemleriSiniflandir` use-case'inden çıkan **tek bir ok** vardır ve o da arayüze gider. Bu, h12'nin Geliştirme Görünümü okuma kuralının görsel kanıtıdır. Ayrıca zincir ve süsleyiciler de `Siniflandirici`dir — yani **sözleşme testi onlara da uygulanabilir** (LSP'nin tekdüzeliği).

### 5.5.3 Sözleşme testi — soyut taban

```python
# tests/sozlesme/siniflandirici_sozlesmesi.py
"""Siniflandirici portunun SOZLESME TESTI.

Bu sinif dogrudan calismaz. Her gercekleme icin bir alt test sinifi yazilir ve
yalnizca 'siniflandirici' fixture'i saglanir. Boylece KURAL TABANLI ve LLM
TABANLI siniflandiricilar BIREBIR AYNI testlerden gecer (isterge 1).
h2/h3 LSP: 'Alt sinif, ust sinifin sozunu tutsun.'
"""
from datetime import date

import pytest

from finans_ajani.domain.deger_nesneleri.kategori_kodu import KategoriKodu
from finans_ajani.uygulama.portlar.siniflandirici import (
    GecersizSiniflandirmaIstegiHatasi,
    IslemYonu,
    Siniflandirici,
    SiniflandirmaHatasi,
    SiniflandirmaIstegi,
    SiniflandirmaSonucu,
)

SOZLUK = (
    KategoriKodu("MARKET"),
    KategoriKodu("ULASIM"),
    KategoriKodu("FATURA"),
    KategoriKodu("EGLENCE"),
    KategoriKodu.DIGER,
)


def istek_yap(**degisiklikler) -> SiniflandirmaIstegi:
    temel = dict(
        islem_id="ISL-0001",
        tarih=date(2026, 3, 14),
        aciklama="MIGROS MMM ANKARA TR",
        tutar_kurus=27450,
        yon=IslemYonu.BORC,
        karsi_taraf="MIGROS TICARET AS",
        kanal="POS",
        kategori_sozlugu=SOZLUK,
    )
    temel.update(degisiklikler)
    return SiniflandirmaIstegi(**temel)


class SiniflandiriciSozlesmeTesti:
    """Her Siniflandirici gerceklemesi bu sinifi miras alan bir test sinifiyla dogrulanir."""

    # ---- alt siniflarin saglayacagi tek sey ----
    @pytest.fixture
    def siniflandirici(self) -> Siniflandirici:
        raise NotImplementedError("Alt test sinifi 'siniflandirici' fixture'ini saglamalidir.")

    # ---- S0: tip sozlesmesi ----
    def test_portu_uygular(self, siniflandirici):
        assert isinstance(siniflandirici, Siniflandirici)
        assert callable(getattr(siniflandirici, "siniflandir", None))

    def test_sonuc_tipi_dogru(self, siniflandirici):
        sonuc = siniflandirici.siniflandir(istek_yap())
        assert isinstance(sonuc, SiniflandirmaSonucu)

    # ---- S1: kapali sozluk ----
    def test_donen_kategori_sozlukten_gelir(self, siniflandirici):
        sonuc = siniflandirici.siniflandir(istek_yap())
        assert sonuc.kategori in SOZLUK, (
            f"Sozlukte olmayan kategori dondu: {sonuc.kategori}. "
            "LLM halusinasyonu DIGER'e dusurulmeliydi."
        )

    def test_daraltilmis_sozluk_asilmaz(self, siniflandirici):
        dar = (KategoriKodu("FATURA"), KategoriKodu.DIGER)
        sonuc = siniflandirici.siniflandir(istek_yap(kategori_sozlugu=dar))
        assert sonuc.kategori in dar

    # ---- S2: guven araligi ----
    def test_guven_sifir_bir_araliginda(self, siniflandirici):
        sonuc = siniflandirici.siniflandir(istek_yap())
        assert 0.0 <= float(sonuc.guven) <= 1.0

    # ---- S3: 'karar veremedim' hata degildir ----
    def test_taninmayan_aciklama_hata_firlatmaz(self, siniflandirici):
        sonuc = siniflandirici.siniflandir(
            istek_yap(islem_id="ISL-0002", aciklama="ZZQ9X8 TANIMSIZ KAYIT", karsi_taraf=None)
        )
        assert sonuc is not None
        assert sonuc.kategori in SOZLUK

    def test_hicbir_zaman_none_donmez(self, siniflandirici):
        for aciklama in ("", "   ", "A", "X" * 4000, "😀 emoji ve ĞÜŞİÖÇ"):
            assert siniflandirici.siniflandir(istek_yap(aciklama=aciklama)) is not None

    # ---- S4: SORGU - yan etkisizlik (Command Query Separation) ----
    def test_girdi_nesnesi_degistirilmez(self, siniflandirici):
        istek = istek_yap()
        kopya = (istek.islem_id, istek.aciklama, istek.tutar_kurus, istek.kategori_sozlugu)
        siniflandirici.siniflandir(istek)
        assert (istek.islem_id, istek.aciklama, istek.tutar_kurus, istek.kategori_sozlugu) == kopya

    def test_depoya_yazmaz(self, siniflandirici, casus_depo):
        siniflandirici.siniflandir(istek_yap())
        assert casus_depo.yazma_sayisi == 0, "siniflandir() bir sorgudur, durum degistirmez."

    # ---- S5: hata sozlesmesi (LSP) ----
    @pytest.mark.parametrize(
        "bozuk",
        [
            dict(kategori_sozlugu=()),          # bos sozluk
            dict(tutar_kurus=-500),             # negatif tutar
            dict(islem_id=""),                  # bos kimlik
        ],
        ids=["bos-sozluk", "negatif-tutar", "bos-islem-id"],
    )
    def test_gecersiz_istek_dogru_hatayi_firlatir(self, siniflandirici, bozuk):
        with pytest.raises(GecersizSiniflandirmaIstegiHatasi):
            siniflandirici.siniflandir(istek_yap(**bozuk))

    def test_firlatilan_her_hata_sozlesme_soyundandir(self, siniflandirici):
        try:
            siniflandirici.siniflandir(istek_yap(kategori_sozlugu=()))
        except SiniflandirmaHatasi:
            pass   # beklenen
        except Exception as hata:            # noqa: BLE001
            pytest.fail(f"Sozlesme disi hata tipi: {type(hata).__name__}")

    def test_desteklenmiyor_hatasi_yoktur(self, siniflandirici):
        """h2/h3 LSP ihlal belirtisi: 'desteklenmiyor' firlatan metot."""
        try:
            siniflandirici.siniflandir(istek_yap())
        except NotImplementedError:
            pytest.fail("LSP ihlali: gercekleme portun bir bolumunu desteklemiyor.")

    # ---- S6: kararlilik ----
    def test_ayni_istek_ayni_sonucu_verir(self, siniflandirici):
        istek = istek_yap()
        birinci = siniflandirici.siniflandir(istek)
        ikinci = siniflandirici.siniflandir(istek)
        assert birinci.kategori == ikinci.kategori

    # ---- S7: aptal korumali arayuz ----
    @pytest.mark.parametrize("kanal", [None, "POS", "BILINMEYEN_KANAL", ""])
    def test_bilinmeyen_kanal_cokmeye_yol_acmaz(self, siniflandirici, kanal):
        assert siniflandirici.siniflandir(istek_yap(kanal=kanal)) is not None

    @pytest.mark.parametrize("yon", list(IslemYonu))
    def test_her_islem_yonu_desteklenir(self, siniflandirici, yon):
        assert siniflandirici.siniflandir(istek_yap(yon=yon)) is not None

    # ---- Bilinen cekirdek ornekler (iki gercekleme de bilmeli) ----
    @pytest.mark.parametrize(
        "aciklama, beklenen",
        [
            ("MIGROS MMM ANKARA TR",            "MARKET"),
            ("ISTANBULKART DOLUM",              "ULASIM"),
            ("ENERJISA ELEKTRIK FATURA ODEME",  "FATURA"),
        ],
    )
    def test_cekirdek_ornekleri_dogru_siniflandirir(self, siniflandirici, aciklama, beklenen):
        sonuc = siniflandirici.siniflandir(istek_yap(aciklama=aciklama))
        assert sonuc.kategori == KategoriKodu(beklenen)
```

### 5.5.4 İki gerçeklemenin aynı testi kullanması

```python
# tests/sozlesme/test_kural_tabanli_siniflandirici.py
import pytest
from finans_ajani.altyapi.siniflandirma.kural_tabanli_siniflandirici import KuralTabanliSiniflandirici
from tests.sozlesme.siniflandirici_sozlesmesi import SiniflandiriciSozlesmeTesti
from tests.veri.kategori_kurallari import TEST_KURALLARI


class TestKuralTabanliSiniflandirici(SiniflandiriciSozlesmeTesti):
    @pytest.fixture
    def siniflandirici(self):
        return KuralTabanliSiniflandirici(TEST_KURALLARI)
```

```python
# tests/sozlesme/test_llm_siniflandirici.py
import pytest
from finans_ajani.altyapi.siniflandirma.llm_siniflandirici import LlmSiniflandirici
from tests.sahte.sahte_llm_istemcisi import SahteLlmIstemcisi
from tests.sozlesme.siniflandirici_sozlesmesi import SiniflandiriciSozlesmeTesti


class TestLlmSiniflandirici(SiniflandiriciSozlesmeTesti):
    """Ag cagrisi YOK. Sahte istemci kayitli yanitlari dondurur (h2: sahte/mock nesne)."""

    @pytest.fixture
    def siniflandirici(self):
        return LlmSiniflandirici(istemci=SahteLlmIstemcisi.kayitlardan(), istem_yolu=ISTEM_V3)

    # ---- yalnizca LLM gerceklemesine ozgu EK sozlesme maddeleri ----
    def test_servis_kapali_ise_kullanilamaz_hatasi(self):
        s = LlmSiniflandirici(istemci=SahteLlmIstemcisi.hep_hata(), istem_yolu=ISTEM_V3)
        with pytest.raises(SiniflandiriciKullanilamazHatasi):
            s.siniflandir(istek_yap())

    def test_zaman_asimi_dogru_hataya_cevrilir(self):
        s = LlmSiniflandirici(istemci=SahteLlmIstemcisi.hep_zaman_asimi(), istem_yolu=ISTEM_V3)
        with pytest.raises(SiniflandirmaZamanAsimiHatasi):
            s.siniflandir(istek_yap())

    def test_sozlukte_olmayan_cevap_DIGER_e_dusurulur(self):
        s = LlmSiniflandirici(istemci=SahteLlmIstemcisi.sabit("KRIPTO_YATIRIM"), istem_yolu=ISTEM_V3)
        sonuc = s.siniflandir(istek_yap())
        assert sonuc.kategori == KategoriKodu.DIGER
        assert float(sonuc.guven) == 0.0

    def test_bozuk_json_cevabi_cokmeye_yol_acmaz(self):
        s = LlmSiniflandirici(istemci=SahteLlmIstemcisi.sabit_ham("}{ bozuk"), istem_yolu=ISTEM_V3)
        assert s.siniflandir(istek_yap()).kategori == KategoriKodu.DIGER
```

```python
# tests/sozlesme/test_susleyici_siniflandiricilar.py
"""Zincir ve susleyiciler de birer Siniflandirici'dir -> ayni sozlesmeden gecerler."""

class TestZincirSiniflandirici(SiniflandiriciSozlesmeTesti):
    @pytest.fixture
    def siniflandirici(self):
        return ZincirSiniflandirici([
            KuralTabanliSiniflandirici(TEST_KURALLARI),
            LlmSiniflandirici(SahteLlmIstemcisi.kayitlardan(), ISTEM_V3),
            VarsayilanSiniflandirici(),
        ])


class TestMaskeleyenSiniflandirici(SiniflandiriciSozlesmeTesti):
    @pytest.fixture
    def siniflandirici(self):
        return MaskeleyenSiniflandirici(KuralTabanliSiniflandirici(TEST_KURALLARI), RegexMaskeleyici())
```

### 5.5.5 Sözleşme testinin doğruladığı davranışlar — özet tablo

| # | Doğrulanan davranış | Test adı | Dayandığı ilke / hafta |
|---|---|---|---|
| S0 | Gerçekleme portu uygular, `siniflandir` çağrılabilir | `test_portu_uygular` | DIP (h2/h3) |
| S1 | Dönen kategori **kapalı sözlük** içindedir | `test_donen_kategori_sozlukten_gelir` | LLM halüsinasyon savunması (h1) |
| S1b | Sözlük daraltılınca sözleşme bozulmaz | `test_daraltilmis_sozluk_asilmaz` | OCP (h2/h3) |
| S2 | Güven skoru `[0,1]` aralığındadır | `test_guven_sifir_bir_araliginda` | Kapsülleme / değer nesnesi (h2) |
| S3 | "Karar veremedim" **hata değildir**, `DIGER` döner | `test_taninmayan_aciklama_hata_firlatmaz` | Chain of Responsibility son halkası (h8-9) |
| S3b | Hiçbir girdide `None` dönmez | `test_hicbir_zaman_none_donmez` | Aptal korumalı arayüz (h2) |
| S4 | Girdi nesnesi değiştirilmez | `test_girdi_nesnesi_degistirilmez` | Yan etkisizlik (h2), fonksiyonel paradigma (h1) |
| S4b | Hiçbir depoya yazmaz (casus depo ile) | `test_depoya_yazmaz` | **Command Query Separation** (h2) |
| S5 | Geçersiz istek → `GecersizSiniflandirmaIstegiHatasi` | `test_gecersiz_istek_dogru_hatayi_firlatir` | Sözleşme / LSP (h2/h3) |
| S5b | Sözleşme dışı hata tipi fırlatılmaz | `test_firlatilan_her_hata_sozlesme_soyundandir` | LSP: "sürpriz yok" (h2/h3) |
| S5c | **`NotImplementedError` / "desteklenmiyor" yoktur** | `test_desteklenmiyor_hatasi_yoktur` | LSP ihlal belirtisi (h2/h3) |
| S6 | Aynı istek → aynı kategori | `test_ayni_istek_ayni_sonucu_verir` | Kararlılık kalite niteliği (h4/h5) |
| S7 | Bilinmeyen kanal / boş / çok uzun açıklama çökertmez | `test_bilinmeyen_kanal_cokmeye_yol_acmaz` | Aptal korumalı arayüz (h2) |
| S7b | Her `IslemYonu` desteklenir | `test_her_islem_yonu_desteklenir` | ISP: port şişmemiştir (h2/h3) |
| S8 | Çekirdek örnekler (Migros→MARKET vb.) doğru | `test_cekirdek_ornekleri_dogru_siniflandirir` | Ortak işlevsel taban |
| **LLM-E1** | Servis kapalı → `SiniflandiriciKullanilamazHatasi` | ek test | Zincir devretmesi mümkün olsun |
| **LLM-E2** | Zaman aşımı → `SiniflandirmaZamanAsimiHatasi` | ek test | Kararlılık |
| **LLM-E3** | Sözlük dışı cevap → `DIGER`, güven 0 | ek test | h1: "%66 neredeyse doğru ama tam değil" |
| **LLM-E4** | Bozuk JSON çökertmez | ek test | Kırılganlık savunması |

**Ayrı tutulan, sözleşme testine KARIŞMAYAN testler:**

| Test ailesi | Nerede | Neden ayrı |
|---|---|---|
| **Doğruluk karşılaştırması** (etiketli veri, isterge 4) | `tests/dogruluk/test_dogruluk_karsilastirmasi.py` | Sözleşme "doğru mu" değil "sözleşmeye uyuyor mu" sorar. Doğruluk bir **kalite niteliği ölçümüdür**, ikili geçti/kaldı değil bir orandır. |
| **Gizlilik / maskeleme** (isterge 4) | `tests/gizlilik/test_llm_e_maskelenmis_veri_gider.py` | Maskeleme süsleyicinin sözleşmesidir; sahte LLM istemcisinin aldığı istek gövdesinde IBAN/ad-soyad aranır ve **bulunursa test kırmızıdır**. |
| **Canlı LLM testi** | `@pytest.mark.canli`, yalnızca gecelik | CI'da ağ bağımlılığı olmasın; h12 "test edilebilirlik" niteliği. |

```python
# tests/dogruluk/test_dogruluk_karsilastirmasi.py  (özet)
def test_iki_siniflandiricinin_dogrulugu_raporlanir(etiketli_veri):
    sonuclar = {}
    for ad, s in [("kural", KuralTabanliSiniflandirici(KURALLAR)),
                  ("llm", LlmSiniflandirici(SahteLlmIstemcisi.kayitlardan(), ISTEM_V3)),
                  ("zincir", ZINCIR)]:
        dogru = sum(s.siniflandir(i).kategori == beklenen for i, beklenen in etiketli_veri)
        sonuclar[ad] = dogru / len(etiketli_veri)
    rapor_yaz("docs/olcumler/dogruluk.md", sonuclar)   # trade-off tablosuna beslenir
    assert sonuclar["zincir"] >= sonuclar["kural"], "Zincir, kural tabanlinin altina dusmemeli."
```

### 5.5.6 Bu tasarımın DIP'i nasıl kanıtladığı

> **h2/h3'ün DIP ihlal belirtisi:** *"Sınıfın içinde `new` ile oluşturulan somut bağımlılıklar; sınıfı test etmek için gerçek sistem gerekmesi."*

```python
# src/finans_ajani/uygulama/kullanim_durumlari/islemleri_siniflandir.py  (özet)
class IslemleriSiniflandir:
    def __init__(
        self,
        siniflandirici: Siniflandirici,     # <- port, kurucudan gelir
        islem_deposu: IslemDeposu,          # <- port
        atama_deposu: KategoriAtamaDeposu,  # <- port
        olay_kanali: OlayKanali,            # <- port
    ) -> None:
        self._siniflandirici = siniflandirici
        ...
```

- `new LlmSiniflandirici()` **use-case içinde asla yazılmaz** → ihlal belirtisi yok.
- Testte gerçek LLM ve gerçek veritabanı gerekmez → `BellekIslemDeposu` + `SahteLlmIstemcisi`.
- h2'nin `new SiparisServisi(new SahteDb())` örneğinin birebir karşılığı: `IslemleriSiniflandir(SahteSiniflandirici(), BellekIslemDeposu(), ...)`.
- h11'in kanıt cümlesi projede de geçerli: **"Çekirdek iki kez, hiç değişmeden kullanıldı. Değişen yalnızca takılan adaptörler."**

---

## 5.6 SOLID ilkelerinin projede somutlaşması

| İlke | Hocanın tanımı (h2/h3) | Projedeki somut yer | İhlal belirtisi nasıl engellendi |
|---|---|---|---|
| **S — SRP** | "Bir sınıfın değişmek için tek bir nedeni olmalı." | İşleme hattının her adımı ayrı sınıf: `EkstreIceAktar` (yalnızca ayrıştırır+kaydeder), `IslemleriSiniflandir`, `ButceKontrolEt`, `RaporUret`, `KlasorIzleyici`. Değişim nedenleri: `SqliteIslemDeposu` ← depolama teknolojisi; `LlmSiniflandirici` ← LLM sağlayıcısı; `MarkdownRaporBicimlendirici` ← çıktı biçimi. | h2'nin karşı-örneği `parseDocumentAndCalculatePriceAndStoreInDB` projeye hiç girmez. Ayrıştırma, hesaplama ve kalıcılık aynı gövdede yer almaz. Mimari test (5.4.3) use-case'te SQL/CSV adını yasaklar. |
| **O — OCP** | "Yeni özellik eklemeye açık, mevcut kodu değiştirmeye kapalı." | ① Yeni banka = yeni `EkstreOkuyucu` adaptörü + fabrika kaydı; içe aktarma use-case'i **tek satır değişmez**. ② Yeni bütçe kuralı = yeni `ButceKurali` (Specification); rapor üreticide `for kural in kurallar: kural.saglaniyor_mu(donem)` döngüsüne dokunulmaz. ③ Yeni bildirim kanalı = yeni olay dinleyicisi. | h2'nin ihlal belirtisi olan `if (banka == "garanti") ... elif ...` zinciri koda **hiç girmez**. h7'nin `OdemeYontemi/Kripto` örneğinin birebir karşılığı. |
| **L — LSP** | "Alt sınıf, üst sınıfın sözünü tutsun." | **Sözleşme testi (5.5.3) LSP'nin kendisidir.** `KuralTabanliSiniflandirici`, `LlmSiniflandirici`, `ZincirSiniflandirici`, `MaskeleyenSiniflandirici` aynı testten geçer. Aynı yaklaşım `IslemDeposu` için de: `SqliteIslemDeposu` ve `BellekIslemDeposu` ortak `islem_deposu_sozlesmesi.py`'dan geçer. | `test_desteklenmiyor_hatasi_yoktur` ve `test_firlatilan_her_hata_sozlesme_soyundandir` doğrudan h2'nin "`desteklenmiyor` hatası fırlatan metot" belirtisini arar. Use-case'te `isinstance` / tür kontrolü yoktur — h2'nin `instanceof` belirtisi de yok. |
| **I — ISP** | "Kimse kullanmadığı metoda bağımlı olmamalı." | Tek şişkin `IslemServisi` yerine küçük portlar: `Siniflandirici` (1 metot), `EkstreOkuyucu`, `Maskeleyici`, `RaporYayinlayici`, `Saat`. Depolar da ayrı: `IslemDeposu`, `ButceDeposu`, `KategoriAtamaDeposu`, `EkstreKaydiDeposu`. | `KuralTabanliSiniflandirici`'nin LLM'e özgü bir metodu (`istem_ayarla`, `model_sec`) boş bırakması veya hata fırlatması — h2'nin ISP ihlal belirtisi — **mümkün değildir**, çünkü port tek metottur. |
| **D — DIP** | "Somut sınıfa değil, soyutlamaya bağlan." | **Projenin omurgası (5.5).** `IslemleriSiniflandir.__init__(siniflandirici: Siniflandirici, ...)` — h2'nin `SiparisServisi(Veritabani db)` örneğinin birebir karşılığı. Somut sınıf adı yalnızca `kurulum/konteyner.py`'de geçer. Repository kalıbı zaten uygulanmış DIP'tir. | `new` ile somut bağımlılık yaratmak import-linter + mimari testle yasaklı. ADR-0007: Singleton **kullanılmaz** (h8-9: "gizli küresel değişken, test etmek zor, en çok yanlış kullanılan kalıp"); tek örnek yaşam döngüsü bileşim kökünde yönetilir. |

**Hocanın uyarısı rapora girer (h2/h3):** *"SOLID bir kural kitabı değil, yol göstericidir. Küçük bir projede her ilkeyi zorlamak kodu gereksiz karmaşıklaştırır."* → Bu cümle trade-off tablosundaki **"soyutlama sayısı ↔ anlaşılabilirlik"** satırının gerekçesidir. Tek gerçeklemesi olan ve ikincisi gündemde olmayan adımlar için port açılmamıştır (h7: *"tek gerçeklemeli arayüz bir soyutlama değil, fazladan bir dosyadır"*).

**OOP beş temel kavramının (h2, 2.1) karşılıkları:**

| Kavram | Projedeki karşılık |
|---|---|
| Nesneler ve sınıflar | `Islem`, `Ekstre`, `Butce` varlıkları |
| Kapsülleme | `HesapNo` ham IBAN'ı `private` tutar, yalnızca `maskeli()` açılır — "veri bütünlüğü nesnenin işidir" |
| Soyutlama | `Siniflandirici` portu: çağıran **NE** yapıldığını görür, **NASIL**'ı görmez |
| Kalıtım | Yalnızca ortak kod paylaşımında: `TemelCsvEkstreOkuyucu` (abstract class). Port'ta kalıtım yok (Protocol) |
| Çok biçimlilik | `for kural in kurallar: kural.saglaniyor_mu(donem)` — h2'nin `for (Hayvan h : hayvanlar) h.sesCikar()` örneğinin karşılığı |

---

## 5.7 Use-case listesi — girdi / çıktı

### 5.7.1 Özet tablo

| # | Use-case | Girdi (DTO) | Çıktı (DTO) | Kullandığı portlar | Yayınladığı olay |
|---|---|---|---|---|---|
| UC-1 | `EkstreIceAktar` | `EkstreIceAktarmaIstegi` | `IceAktarmaSonucu` | `EkstreOkuyucu`, `IslemDeposu`, `EkstreKaydiDeposu`, `OlayKanali` | `EkstreIceAktarildi` |
| UC-2 | `IslemleriSiniflandir` | `SiniflandirmaTalebi` | `SiniflandirmaOzeti` | **`Siniflandirici`**, `IslemDeposu`, `KategoriAtamaDeposu`, `OlayKanali` | `IslemlerSiniflandirildi` |
| UC-3 | `KategoriDuzelt` | `KategoriDuzeltmeIstegi` | `DuzeltmeSonucu` | `IslemDeposu`, `KategoriAtamaDeposu`, `KomutGecmisi`, `OlayKanali` | `KategoriDuzeltildi` |
| UC-4 | `DuzeltmeyiGeriAl` | `GeriAlmaIstegi` | `GeriAlmaSonucu` | `KomutGecmisi`, `KategoriAtamaDeposu`, `OlayKanali` | `DuzeltmeGeriAlindi` |
| UC-5 | `ButceKontrolEt` | `ButceKontrolIstegi` | `ButceDegerlendirmesi` | `IslemDeposu`, `ButceDeposu` (+ domain `ButceKurali`) | `ButceAsildi` (yalnızca ihlal varsa) |
| UC-6 | `RaporUret` | `RaporIstegi` | `Rapor` + yayınlanan çıktı | `IslemDeposu`, `ButceDeposu`, `RaporYayinlayici`, `Saat` | `RaporUretildi` |

### 5.7.2 Ayrıntı

#### UC-1 — `EkstreIceAktar`

| | |
|---|---|
| **Girdi** | `EkstreIceAktarmaIstegi(dosya_yolu: Path, banka_kodu: str \| None = None, hesap_no: HesapNo \| None = None, zorla_yeniden: bool = False)` |
| **Çıktı** | `IceAktarmaSonucu(ekstre_id, parmak_izi, okunan_satir: int, yeni_islem: int, yinelenen_islem: int, hatali_satirlar: tuple[SatirHatasi, ...], durum: IceAktarmaDurumu)` |
| **Durum değerleri** | `ICE_AKTARILDI`, `ZATEN_ISLENDI`, `KISMEN_ICE_AKTARILDI` |
| **Hatalar** | `DesteklenmeyenEkstreBicimiHatasi`, `EkstreOkunamadiHatasi` |
| **İdempotentlik (isterge 3)** | İki aşamalı: ① **dosya düzeyi** — `EkstreParmakIzi` (dosya SHA-256) `EkstreKaydiDeposu`'nda varsa durum `ZATEN_ISLENDI`, hiçbir yazma yapılmaz. ② **işlem düzeyi** — `IslemImzasi(hesap, tarih, tutar, aciklama_normalize, sira_no)` benzersiz indeksle korunur; aynı işlem iki farklı dosyada gelse de bir kez yazılır. Bu, iş kuralıdır ve **use-case katmanındadır**, adaptörde değil (h11: "veri erişim kural bilmez"). |
| **Not** | `banka_kodu` verilmezse `EkstreOkuyucuFabrikasi` dosya uzantısı ve başlık satırından seçer (Factory Method, h7). |

#### UC-2 — `IslemleriSiniflandir`

| | |
|---|---|
| **Girdi** | `SiniflandirmaTalebi(donem: Donem \| None = None, islem_idleri: tuple[str, ...] = (), yalnizca_siniflandirilmamis: bool = True, guven_esigi: GuvenSkoru = 0.6)` |
| **Çıktı** | `SiniflandirmaOzeti(toplam: int, siniflandirilan: int, dusuk_guvenli: int, kaynak_dagilimi: Mapping[SiniflandiriciKaynagi, int], suresi_ms: int)` |
| **Hatalar** | `SiniflandirmaHatasi` soyundan gelenler use-case'te yakalanır; tek bir işlemin hatası tüm partiyi düşürmez — o işlem `DIGER`/`VARSAYILAN` ile işaretlenir ve `dusuk_guvenli` sayacına eklenir. |
| **Kritik** | Bu use-case **tek bir `Siniflandirici` portuna** bağlıdır. Zincir, süsleyiciler ve hangi gerçeklemenin takılı olduğu burada bilinmez (isterge 1). |
| **Yan etki** | Yalnızca `KategoriAtamaDeposu`'na yazar; sınıflandırıcıya yazdırmaz (CQS). |

#### UC-3 — `KategoriDuzelt`

| | |
|---|---|
| **Girdi** | `KategoriDuzeltmeIstegi(islem_id: str, yeni_kategori: KategoriKodu, gerekce: str \| None = None)` |
| **Çıktı** | `DuzeltmeSonucu(komut_id: str, islem_id: str, eski_kategori: KategoriKodu, yeni_kategori: KategoriKodu, zaman: datetime)` |
| **Hatalar** | `IslemBulunamadiHatasi`, `TanimsizKategoriHatasi` |
| **Kalıp** | `KategoriDuzeltKomutu` oluşturulur, `calistir()` edilir ve `KomutGecmisi` yığınına konur (h8-9 Command). Dönen `komut_id` geri almanın anahtarıdır. Toplu düzeltme için `TopluKategoriDuzeltKomutu` (MakroKomut) — `geriAl()` alt komutları **ters sırada** geri alır. |
| **CQS** | `calistir()` yalnızca durumu değiştirir (`None` döner); `DuzeltmeSonucu` komut nesnesinden okunur. |

#### UC-4 — `DuzeltmeyiGeriAl`

| | |
|---|---|
| **Girdi** | `GeriAlmaIstegi(komut_id: str \| None = None)` — `None` ise yığının en üstü |
| **Çıktı** | `GeriAlmaSonucu(komut_id: str, etkilenen_islem_idleri: tuple[str, ...], geri_yuklenen_kategoriler: Mapping[str, KategoriKodu])` |
| **Hatalar** | `GeriAlinacakKomutYokHatasi`, `KomutBulunamadiHatasi` |
| **Önemli trade-off** | Onbellekli sınıflandırıcı kullanılıyorsa, düzeltme/geri alma sonrası ilgili önbellek girdisi **geçersizleştirilmelidir** — yoksa kullanıcı eski kategoriyi görür. Bu, h12'deki "Performans ↔ Güncellik" takasının projedeki tam karşılığıdır ve ADR-0006'da C seçeneği ("düzeltme olunca önbelleği sil") olarak yazılıdır. |

#### UC-5 — `ButceKontrolEt`

| | |
|---|---|
| **Girdi** | `ButceKontrolIstegi(donem: Donem, hesap_no: HesapNo \| None = None, kurallar: tuple[ButceKurali, ...] \| None = None)` |
| **Çıktı** | `ButceDegerlendirmesi(donem, ihlaller: tuple[ButceIhlali, ...], esige_yaklasanlar: tuple[ButceUyarisi, ...], kategori_toplamlari: Mapping[KategoriKodu, Para])`<br/>`ButceIhlali(kural_adi, kategori, limit: Para, harcanan: Para, asim_orani: float)` |
| **Hatalar** | `ButceTanimsizHatasi` |
| **Kalıp** | Domain'deki `ButceKurali` (Specification) nesneleri dolaşılır; bileşik kurallar `VeKurali`/`VeyaKurali` ile kurulur (Composite). h1: derin iç içe `if` yığını yerine Specification nesneleri birleştirilir. |
| **Yan etki** | **Yoktur — saf sorgudur.** İhlal varsa `ButceAsildi` olayı yayınlanır; raporu üretmek dinleyicinin işidir (h11 Event-Driven: "yayınlayan dinleyeni tanımaz"). |

#### UC-6 — `RaporUret`

| | |
|---|---|
| **Girdi** | `RaporIstegi(donem: Donem, bicim: RaporBicimi, kirilim: RaporKirilimi, hesap_no: HesapNo \| None = None, maskeleme: bool = True, esik_yuzde: int = 90)` |
| **Çıktı** | `Rapor(baslik, donem, uretim_zamani, kategori_satirlari: tuple[RaporSatiri, ...], ihlaller: tuple[ButceIhlali, ...], toplam: Para)` + `RaporYayinlayici` üzerinden yayınlanan çıktı (`cikti_yolu` veya konsol) |
| **Hatalar** | `RaporVerisiBulunamadiHatasi`, `RaporYayinlanamadiHatasi` |
| **Kalıp** | `Rapor` nesnesi `RaporBuilder` ile kurulur: zorunlu alanlar (`donem`) Builder kurucusunda, isteğe bağlılar zincirleme metotlarda, alanlar `frozen` → immutable (h7 Builder). `RaporMenusu` (Director) **kullanılmaz**; h7'nin "Director isteğe bağlıdır" notu gereği bu bir **eksiltme kararıdır** ve ADR'de gerekçelendirilir. |
| **Kırılım** | `KATEGORI`, `KATEGORI_AGACI` (Composite ile girintili), `AYLIK_KARSILASTIRMA` |

### 5.7.3 Süreç görünümü — işleme hattı (4+1 Süreç Görünümü)

```mermaid
sequenceDiagram
    autonumber
    participant IZL as "Klasor Izleyici"
    participant KNL as "Olay Kanali"
    participant UC1 as "EkstreIceAktar"
    participant OKY as "EkstreOkuyucu (port)"
    participant DEP as "IslemDeposu (port)"
    participant UC2 as "IslemleriSiniflandir"
    participant SIN as "Siniflandirici (port)"
    participant UC5 as "ButceKontrolEt"
    participant UC6 as "RaporUret"

    IZL->>KNL: yayinla(EkstreBulundu)
    KNL->>UC1: calistir(EkstreIceAktarmaIstegi)
    UC1->>DEP: parmak_izi_var_mi(hash)
    DEP-->>UC1: hayir
    UC1->>OKY: islemleri_oku(dosya)
    OKY-->>UC1: Iterable[HamIslem]
    UC1->>DEP: toplu_kaydet(yeni islemler)
    UC1->>KNL: yayinla(EkstreIceAktarildi)
    KNL->>UC2: calistir(SiniflandirmaTalebi)
    loop "her siniflandirilmamis islem"
        UC2->>SIN: siniflandir(SiniflandirmaIstegi)
        SIN-->>UC2: SiniflandirmaSonucu
    end
    UC2->>KNL: yayinla(IslemlerSiniflandirildi)
    KNL->>UC5: calistir(ButceKontrolIstegi)
    UC5-->>KNL: yayinla(ButceAsildi)
    KNL->>UC6: calistir(RaporIstegi)
```

**İdempotentlik senaryosu (ayrı diyagram — h4/h5: "sıra diyagramında dallanma yoktur"):**

```mermaid
sequenceDiagram
    autonumber
    participant KNL as "Olay Kanali"
    participant UC1 as "EkstreIceAktar"
    participant KAY as "EkstreKaydiDeposu (port)"

    KNL->>UC1: calistir(ayni dosya, ikinci kez)
    UC1->>KAY: parmak_izi_var_mi(hash)
    KAY-->>UC1: evet
    Note over UC1: Hicbir islem yazilmaz,<br/>hicbir olay yayinlanmaz.
    UC1-->>KNL: IceAktarmaSonucu(durum = ZATEN_ISLENDI, yeni_islem = 0)
```

---

## 5.8 Bu bölümün beslediği belgeler

| Çıktı | Nereye |
|---|---|
| Katman modeli + klasör ağacı | arc42 Bölüm 5 (Yapı Taşı Görünümü, Düzey 1 ve 2) |
| Port listesi ve sözleşmeleri | arc42 Bölüm 5 tabloları + C4 Seviye 3 (Component) |
| Bağımlılık yönü kuralı ve testi | arc42 Bölüm 8 (Kesişen Kavramlar) + ADR-0001 "Sonuçlar" |
| Sınıflandırıcı portu + sözleşme testi | **ADR-0003** + 4+1 Mantıksal Görünüm sınıf diyagramı |
| SOLID eşleme tablosu | Rapor Bölüm 2 (Tasarım İlkeleri) |
| Use-case girdi/çıktı tablosu | arc42 Bölüm 6 (Çalışma Zamanı Görünümü) + 4+1 Senaryolar |
| Python/C# karşılaştırması ve bedeli | **ADR-0002** + trade-off tablosu "Esneklik ↔ Güvence" satırı |

**Kapanış kontrol listesi (teslim öncesi, h6'dan uyarlanmış):**

1. `lint-imports` yeşil mi? (K1, K3, K6)
2. `pytest tests/mimari` yeşil mi? (K2, K4)
3. Sözleşme testi **her iki** sınıflandırıcıya, zincire ve süsleyicilere uygulanıyor mu?
4. `uygulama/kullanim_durumlari` altında hiçbir dosyada `llm`, `sqlite`, `csv`, `pdf` geçmiyor mu?
5. Somut sınıf adı yalnızca `kurulum/konteyner.py`'de mi geçiyor?
6. `MaskeleyenSiniflandirici` süsleyici zincirinde **en dışta** mı? (ADR-0006)
7. Her C4/UML diyagramında lejant var mı?
8. Her diyagram öğesi Name / Element Type / Description / Technology dört alanıyla açıklanmış mı?