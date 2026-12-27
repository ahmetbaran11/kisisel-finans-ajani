# Kişisel Finans Otomasyon Ajanı — Proje Planı ve Mimari Kararlar

**Ders:** Yazılım Tasarımı ve Mimarisi · **Öğrenci:** Ahmet Baran Uçar · **Teslim:** Final projesi
**Plan sürümü:** 1 · **Durum:** **uygulandı — beş günün beşi de tamam**

> Bu belge planın KENDİSİDİR ve yazıldığı hâliyle duruyor; sonradan
> düzeltilmedi. Planın nereye tuttuğunu, nerede saptığını ve neyin
> yapılmadığını görmek için **[TESLIM.md](TESLIM.md)**'e bakın.
> Planın öngörmediği iki şey çıktı: gerçek banka dekontlarının yol açtığı
> ADR-0017, ve belgeleri denetleyen `tests/belgeler/`.

---

## 0. Bu belge nedir?

Hocanın verdiği proje satırını ve beş isteri, hocanın kendi 9 ders sunumundaki
kavramlarla eşleyip tek bir uygulanabilir plana çeviriyor. Üç soruya cevap verir:

1. **Proje nedir, ne yapar?** → Bölüm 1–2
2. **Hangi mimari kararlar alınacak, neden?** → Bölüm 3–8
3. **Nasıl, hangi sırayla yapılacak?** → Bölüm 9–11

Ayrıntılı taslaklar `docs/calisma-notlari/tasarim-taslaklari/` altında duruyor
(6 bölüm, ~400 KB). Bu belge onların üstünde **karar katmanıdır**: taslaklar
birbiriyle çelişen yerlerde hangi sürümün geçerli olduğunu burası söyler.

Taslaklar üç bağımsız denetimden geçirildi — ister uyumu, müfredat uyumu ve
mühendislik denetimi (`docs/calisma-notlari/denetim/`). Denetimler taslaklarda
**gerçek tasarım hataları** buldu (veritabanı şeması idempotentlik algoritmasının
tersini yapıyordu, alıcı adı maskelenmeden LLM'e gidiyordu, sözleşme testi LLM'in
zor davranışlarını dışarıda bırakmıştı). Bu belge **düzeltilmiş** hâli içerir;
taslaklardaki eski sürümler çelişirse **bu belge geçerlidir**.

### Terim disiplini (h2/h3: her kavrama tam olarak bir ad)

| Kullanılacak | Kullanılmayacak |
|---|---|
| **ister** (hocanın ödev tablosundaki sözcük) | isterge, isteri, requirement |
| **port** | arayüz, interface (port anlamında) |
| **gerçekleme** | implementasyon, uygulama (sınıf anlamında) |
| **doğal anahtar** | natural key, iş anahtarı |
| **altın küme** | gold set, referans küme |

Taslaklarda bu terimler karışık geçiyor; kodda ve teslim belgelerinde tek biçim
kullanılacak ve `docs/sozlukce.md` içine yazılacak.

---

## 1. Proje nedir?

**Tek cümleyle:** İndirdiğiniz banka ekstrelerini bir klasöre attığınızda, onları
kendiliğinden okuyan, her harcamayı bir kategoriye yerleştiren ve bütçenizi
aştığınızda size rapor çıkaran bir masaüstü ajanı.

### 1.1 Kullanıcının gördüğü akış

```
1. Kullanıcı bankasından ekstre indirir, ~/FinansAjani/gelen/ klasörüne atar.
2. Ajan dosyayı fark eder, biçimini tanır (Garanti CSV? İş Bankası CSV? PDF?),
   işlemleri okur ve veritabanına yazar. Aynı ekstreyi ikinci kez atarsa hiçbir
   şey değişmez.
3. Her işlem bir kategoriye atanır: MARKET, ULASIM, FATURA, EGLENCE, SAGLIK...
4. Kullanıcı bir kategoriyi yanlış bulursa düzeltir; istediğinde geri alır.
5. Bir bütçe kuralı aşıldığında ("market harcaması aylık 3.000 TL'yi geçti")
   ajan bir rapor üretir.
6. Kullanıcı istediği an `olcum dogruluk` komutuyla, kural tabanlı ve LLM
   tabanlı sınıflandırıcının doğruluğunu etiketli veri üzerinde karşılaştırır.
```

Arayüz: **komut satırı (CLI)**. Web arayüzü kapsam dışı — mimari ödevinin konusu
arayüz değil, katman ayrımı.

### 1.2 Projenin asıl iddiası

Bu bir "ekstre okuma programı" değil. Projenin mimari iddiası şu:

> **Use-case katmanı, işlemleri kimin sınıflandırdığını bilmez.**
> Kural tabanlı sınıflandırıcı da, LLM tabanlı sınıflandırıcı da **aynı porta**
> uyar ve **aynı sözleşme testini** geçer. Birini çıkarıp diğerini takınca
> use-case katmanında tek satır değişmez.

Bu, hocanın DIP (Bağımlılık Tersine Çevirme) ilkesinin kanıtlanabilir hâlidir:
iddia belgede kalmaz, `tests/sozlesme/` altında çalışan bir testle ispatlanır.

### 1.3 Neden bu problem mimari olarak ilginç?

| Zorluk | Mimari karşılığı |
|---|---|
| Her banka ekstresini başka biçimde verir | **Adapter** — çekirdek tek bir kanonik modeli bilir |
| Aynı ekstre iki kez düşebilir | **İdempotentlik** — hattın güvenilirlik modeli |
| LLM'e veri göndermek gizlilik riskidir | **Decorator** ile maskeleme sınırı |
| LLM bazen yanılır, bazen hiç cevap vermez | **Chain of Responsibility** + sözleşme testi |
| "Hangisi daha doğru?" sorusu ölçülmeli | Etiketli altın küme + F1 ölçümü |

---

## 2. Hocanın isterleri ve nerede karşılandıkları

Hoca "en az 2'si zorunlu" demiş. **Karar: beşi de yapılacak** (onaylandı).

Derinlik yine de eşit değildir: İster 1 ve İster 4 projenin omurgasıdır ve asla
kırpılmaz; İster 3'ün idempotentlik çekirdeği sağlam tutulur; İster 2 ve 5 tam
ama abartısız yapılır — "tam" demek her kalıp için bir sayfalık fiş demektir,
yirmi sayfalık deneme değil.

> **Bu kararın doğrudan sonucu:** İster 2'nin metni ekstre biçimlerini
> *"CSV, PDF, farklı bankalar"* diye **adıyla** sayıyor. Beşi de yapılacaksa
> **PDF opsiyonel olamaz**; A7b aşaması zorunlu hâle geldi ve kapsam içi
> listesine alındı. Toplam süre ~140 saat.

| İster | Özü | Nerede | Kanıt |
|---|---|---|---|
| **1** | Clean Architecture, tek sınıflandırıcı portu, iki gerçekleme aynı sözleşme testini geçer (DIP) | Bölüm 3, 4 | `tests/sozlesme/`, `tests/mimari/test_bagimlilik_yonu.py` |
| **2** | Repository, Specification, Command, Adapter | Bölüm 5 | Kalıp fişleri + sınıf diyagramları |
| **3** | Hat adımları ayrı; içe aktarma idempotent | Bölüm 6 | `tests/idempotentlik/` |
| **4** | İki sınıflandırıcının doğruluğu etiketli veriyle karşılaştırılır; LLM'e giden veri maskelenir | Bölüm 7 | `evaluation/` raporu + `tests/gizlilik/` |
| **5** | C4, 4+1 görünümleri, trade-off tablosu, ≥4 ADR | Bölüm 8 | `docs/` |

---

## 3. Mimari stil kararı

### 3.1 Karar

**Clean Architecture (Hexagonal çekirdek) + Modüler Monolit**, tek işletim
sistemi süreci, tek SQLite dosyası.

### 3.2 Hocanın beş stiliyle karşılaştırma (h11 / h12 formatı)

| Stil | KAZANÇ | BEDEL | Karar |
|---|---|---|---|
| Layered | Basit, herkesin bildiği yapı | Bir özellik bütün katmanlara dağılır | Reddedildi — İster 1 portların tersine çevrilmesini istiyor, düz katmanlı yapıda use-case altyapıya bakar |
| Modular Monolith | Değişiklik modülün içinde kalır | Sınırı disiplin korur; ayrı ölçeklenemez | **Kabul** — paketleme biçimi olarak |
| Hexagonal | Çekirdek veritabanı olmadan denenir | Daha çok arayüz ve sınıf | **Kabul** — çekirdek stili olarak; İster 1'in doğrudan karşılığı |
| Event-Driven | Yeni dinleyici eklemek kolay | Akışı izlemek zorlaşır | Kısmen — yalnızca *program içi* olay kanalı, yan dallar için |
| Mikroservis | Ayrı ayrı ölçeklenir ve yayına alınır | Ağ ve işletme yükü yüksek | Reddedildi — tek kullanıcı, tek makine; ağ yükü bedava değil |

**Dürüstlük notu:** Olay kanalı süreç içi ve senkrondur. Belgede "olay güdümlü
mimari kullandık" denmeyecek; "program içi **Observer** ile gevşek bağlı adımlar"
denecek. Mesaj kuyruğu yazılımı yok.

### 3.3 Katmanlar ve bağımlılık yönü

```
arayuz/   (CLI, dosya izleyici)      ─┐
altyapi/  (SQLite depo, CSV/PDF okuyucu, LLM istemcisi) ─┤──> uygulama/ ──> alan/
kurulum/  (bileşim kökü — hepsini görür, istisna)        ─┘
```

**Kural (RFC 2119 dili, h4/h5):**
- `alan/` hiçbir katmanı ithal **ETMEMELİDİR**.
- `uygulama/` yalnızca `alan/`'ı ithal **EDEBİLİR**.
- `altyapi/` ve `arayuz/`, `uygulama/` ve `alan/`'ı ithal **EDEBİLİR**.
- `uygulama/` içinde `sqlite3`, `requests`, `openai`, `pathlib` **GEÇMEMELİDİR**.
- Yalnızca `kurulum/` her şeyi görür. Bu istisna ADR-0001'de yazılıdır.

**Bu kural belgede kalmaz, test edilir:** `tests/mimari/test_bagimlilik_yonu.py`
Python AST'si üzerinden her modülün `import` satırlarını tarar; ihlal varsa CI kırılır.
Gerekçe h1: *belgelenmemiş mimari sessizce erozyona uğrar.*

### 3.4 Klasör yapısı (kanonik — taslaklardaki dört varyant yerine bu geçerli)

```
src/finans_ajani/
├── alan/                       # Varlıklar, değer nesneleri, iş kuralları
│   ├── varliklar/              # Islem, Ekstre, Butce, Kategori
│   ├── deger_nesneleri/        # Para, KategoriKodu, GuvenSkoru, DogalAnahtar
│   └── kurallar/               # ButceKurali, IslemSecici (Specification)
├── uygulama/                   # Use-case katmanı
│   ├── portlar/                # ⭐ Siniflandirici, IslemDeposu, EkstreOkuyucu,
│   │                           #    RaporYayinlayici, Maskeleyici, OlayKanali
│   ├── kullanim_durumlari/     # EkstreyiIceAktar, IslemleriSiniflandir, ...
│   └── komutlar/               # KategoriDuzeltKomutu, MakroKomut (Command)
├── altyapi/                    # Çıkış adaptörleri
│   ├── depo/                   # SqliteIslemDeposu + eşleyiciler
│   ├── okuyucu/                # GarantiCsvOkuyucu, IsBankasiCsvOkuyucu, PdfOkuyucu
│   ├── siniflandirici/         # KuralTabanli, Llm, Zincir, Maskeleyen, Varsayilan
│   └── rapor/                  # MarkdownRaporYayinlayici
├── arayuz/                     # Giriş adaptörleri
│   ├── cli/
│   └── izleyici/               # Klasör izleyici
└── kurulum/                    # Bileşim kökü (konteyner.py)
```

**Portlar `uygulama/portlar/` altındadır, `alan/` altında değil.** Gerekçe:
İsterin kendi cümlesi *"use-case katmanı tek bir sınıflandırıcı portuna bağlıdır"*.
Port, use-case'in ihtiyacıdır; alan modeli sınıflandırmadan haberdar değildir.

**Katman adları Türkçe, tek dilde.** Taslaklarda `domain/application/infrastructure`
ile `alan/uygulama/altyapi` karışık geçiyor; kanonik olan Türkçedir.

---

## 4. İSTER 1 — Tek sınıflandırıcı portu ve sözleşme testi

Projenin omurgası. Burada h2/h3'ün DIP'i, h7'nin Strategy'si, h2'nin LSP'si ve
h8/h9'un Chain of Responsibility'si tek bir yapıda buluşur.

### 4.1 Port (kanonik imza)

```python
# src/finans_ajani/uygulama/portlar/siniflandirici.py

@dataclass(frozen=True)
class SiniflandirmaIstegi:
    islem_id: str
    tarih: date
    aciklama: str
    tutar_kurus: int                   # DAİMA pozitif; yön ayrı alanda
    yon: IslemYonu                     # BORC | ALACAK
    karsi_taraf: str | None = None
    kanal: str | None = None           # POS / ATM / EFT / HAVALE / OTOMATIK_ODEME
    kategori_sozlugu: tuple[KategoriKodu, ...] = ()   # İZİN VERİLEN kategoriler

@dataclass(frozen=True)
class SiniflandirmaSonucu:
    kategori: KategoriKodu             # DAİMA kategori_sozlugu içinden
    guven: GuvenSkoru                  # 0.0 .. 1.0
    kaynak: SiniflandiriciKaynagi      # KURAL | LLM | VARSAYILAN
    gerekce: str = ""

class Siniflandirici(Protocol):
    def siniflandir(self, istek: SiniflandirmaIstegi) -> SiniflandirmaSonucu: ...
```

İki tasarım kararı özellikle savunulabilir:

- **`kategori_sozlugu` isteğin içinde.** LLM'in uydurduğu kategori kapalı bir
  sözlükle sınırlanır. Halüsinasyona karşı mimari savunma.
- **`Protocol`, kalıtım değil.** h2'nin kuralı: *"Sadece 'şunu yapabilir'
  sözleşmesi gerekiyorsa interface."* Kalıtım yerine kompozisyon.

### 4.2 Sözleşme — davranış üzerinden yazılır

**Kritik tasarım kararı:** Sözleşme maddeleri *gerçeklemeye özgü* değil, **davranışsal**
yazılır. Aksi hâlde "LLM'e özgü ek maddeler" diye ayrı bir liste doğar ve
*"ikisi aynı sözleşme testini geçer"* iddiası çöker — LLM'in asıl zor yanları
(ağ hatası, zaman aşımı, bozuk yanıt, halüsinasyon) ortak çubuğun dışında kalır.

| # | Kural (her iki gerçekleme için aynı) |
|---|---|
| S1 | Girdi ne olursa olsun dönen kategori `istek.kategori_sozlugu` **dışına çıkmaz** |
| S2 | `0.0 ≤ guven ≤ 1.0` **olmalıdır** |
| S3 | "Karar veremedim" bir hata **değildir**: `DIGER` + güven 0.0 + kaynak `VARSAYILAN` döner. `None` dönülmez |
| S4 | Metot bir **sorgudur** (CQS, h2): hiçbir depoya yazmaz, girdiyi değiştirmez |
| S5 | Fırlatılan **her** hata `SiniflandirmaHatasi` soyundandır — kural tabanlı için de geçerlidir, çünkü kural dosyası bozuksa o da patlar (**LSP**) |
| S6 | Yapılandırılmış süre bütçesini aşmaz (kural için önemsiz, LLM için anlamlı — ikisi de aynı maddeden geçer) |
| S7 | Aynı istek N kez verildiğinde kategori kararlılığı ≥ k. Deterministik gerçeklemede k = 1; LLM için k yapılandırılabilir ve **ölçülür** |
| S8 | Alt bileşen hata / gecikme / bozuk çıktı üretirse **yine de geçerli bir sonuç döner** |
| S9 | Boş açıklama, çok uzun açıklama, bilinmeyen kanal çökmeye yol açmaz |
| S10 | Gerçekleme kendi **yetenek seviyesini** doğru bildirir (`daima_karar_verir` \| `bazen_devreder`) |

**Kaotik alt bileşen — S8'in asıl sınaması.** Her gerçekleme sözleşme testinden
bir de "kötü dünya" altında geçirilir:

| Gerçekleme | Kaotik alt bileşen |
|---|---|
| `LlmSiniflandirici` | `KaotikLlmIstemcisi` — rastgele HTTP 429, zaman aşımı, bozuk JSON, sözlük dışı kategori, boş yanıt |
| `KuralTabanliSiniflandirici` | `bozuk_kurallar.yaml` fixture'ı — eksik alan, hatalı regex, boş dosya |

**Doğruluk sözleşmede değildir.** "MIGROS → MARKET" gibi bir madde sözleşmeye
konursa `VarsayilanSiniflandirici` (daima `DIGER` döner) bu testi **matematiksel
olarak geçemez**. Sözleşme ikili geçer/kalır; doğruluk bir orandır ve
`tests/dogruluk/` altında ölçülür. Bu ayrım h12'nin "ölçemediğimiz şeyi test
edemeyiz" ilkesinin doğru uygulanışıdır.

### 4.3 Gerçeklemeler

```
Siniflandirici (port)
├── KuralTabanliSiniflandirici      # anahtar kelime → kategori eşlemesi
├── LlmSiniflandirici               # LLM API çağrısı
├── VarsayilanSiniflandirici        # daima DIGER (zincirin son halkası)
├── ZincirSiniflandirici            # Chain of Responsibility: kural → LLM → varsayılan
└── MaskeleyenSiniflandirici        # Decorator: sarmaladığı halkaya maskeli istek verir
```

**Sözleşme testi soyut bir taban sınıftır** (Template Method); her gerçekleme
için bir alt sınıf yazılır ve **hepsi aynı S1–S7 listesinden geçer**. İsterin
kanıtı tam olarak budur.

### 4.4 S7 ve LLM — dürüst sınır

Gerçek LLM'de "aynı girdi aynı çıktı" garanti edilemez. Bu yüzden S7 bir eşik
(`k`) olarak yazıldı, mutlak eşitlik olarak değil.

- Sözleşme testi **kayıtlı yanıt (fixture) oynatma** modunda çalışır; ağ yok, CI'da deterministiktir.
- `k` değeri gerçek API ile ayrı bir `@pytest.mark.canli` testinde **ölçülür**, CI'da atlanır.
- Bu sınır ADR-0003'ün **eksi** maddesine yazılır. Gizlenmez.

> **Dikkat (denetimden çıkan uyarı):** Kayıtlı yanıtla "LLM doğruluğu" ölçmek
> döngüseldir — kaydı üreten de aynı modeldir. Bu yüzden **doğruluk ölçümü
> (İster 4) gerçek API ile bir kez çalıştırılır** ve çıktı `evaluation/` altına
> commit edilir; sözleşme testi ise fixture ile çalışır. İkisi farklı amaçlıdır.

Hocanın h12'deki ilkesi: *bedel gizlenmez.*

---

## 5. İSTER 2 — Tasarım kalıpları

### 5.1 Kullanılan kalıplar (11)

| # | Kalıp | Hangi somut problemi çözüyor | Nerede |
|---|---|---|---|
| 1 | **Repository** | Use-case SQL bilmesin; depo bellekte sahteyle değiştirilebilsin | `uygulama/portlar/islem_deposu.py` + `altyapi/depo/` |
| 2 | **Specification** | Bütçe kuralları ve/veya/değil ile birleşsin, kod değişmeden yeni kural eklensin | `alan/kurallar/` |
| 3 | **Command** | Kategori düzeltme geri alınabilsin; düzeltme bir nesne olsun | `uygulama/komutlar/` |
| 4 | **Adapter** | Her bankanın ekstre biçimi tek kanonik modele çevrilsin | `altyapi/okuyucu/` |
| 5 | **Strategy** | Sınıflandırma algoritması çalışma anında seçilsin (İster 1) | `uygulama/portlar/siniflandirici.py` |
| 6 | **Chain of Responsibility** | Kural karar veremezse LLM'e, o da veremezse varsayılana devredilsin | `altyapi/siniflandirici/zincir.py` |
| 7 | **Decorator** | Maskeleme ve ölçüm, sınıflandırıcıyı değiştirmeden eklensin | `altyapi/siniflandirici/maskeleyen.py` |
| 8 | **Observer** | Bütçe aşıldığında rapor üretimi tetiklensin; hat adımları gevşek bağlı olsun | `uygulama/portlar/olay_kanali.py` |
| 9 | **Composite** | Bileşik bütçe kuralı (Ve/Veya/Değil) ağacı tek arayüzle gezilsin | `alan/kurallar/bilesik.py` |
| 10 | **State** | Ekstre durum geçişleri `if/else` yerine nesnelerle; `Tamamlandi.isle()` çağrıyı sessizce yutar — idempotentliğin nesne yönelimli ifadesi | `alan/varliklar/ekstre_durumu.py` |
| 11 | **Facade** | Hattın ana ekseni (1→2→3→4) tek dosyada okunabilsin | `uygulama/hat_orkestratoru.py` |

### 5.2 Bilinçli olarak kullanılmayan kalıplar

Hocanın ölçütü: *bir kalıbı ne zaman **kullanmamak** gerektiğini bilmek.*
Her red bir cümleyle gerekçelendirilir ve belgede kalır.

| Kalıp | Neden kullanılmadı |
|---|---|
| **Singleton** | Küresel durum testi zorlaştırır; tekillik gereken yerde bileşim kökünde tek örnek üretmek yeter (ADR-0013) |
| **Factory Method** | Okuyucu seçimi basit bir kayıt defteridir; GoF Factory Method değildir. Adapter fişinin alt başlığı olarak kalır, ayrı kalıp sayılmaz |
| **Builder** | `@dataclass(frozen=True)` + anahtar kelimeli argüman Python'da aynı işi yapıyor; dilin sağladığını kalıpla tekrarlamak kalıp enflasyonudur |
| **Iterator** | Dilin hazır `Iterable`'ı kullanılıyor; yeni sınıf üretmiyoruz. "Tembel akış" olarak `EkstreOkuyucu` sözleşmesinde kalır |
| **Memento** | Komut geçmişi zaten yeterli; ayrıca anlık görüntü tutmak kapsamı şişirir |
| **Proxy** | Erişim denetimi veya tembel yükleme ihtiyacı yok |
| **Interpreter** | Bütçe kuralları için dil tasarlamak gerekmiyor; Specification yetiyor |

> **Not (kalıp enflasyonuna karşı):** "13 kalıp kullandım" demek hocanın
> *"yanlış yerdeki kalıp bir anti-kalıptır"* ölçütü karşısında aleyhe çalışır.
> 11 kalıbın her biri bir sayfalık fişte **hangi problemi çözdüğü** ve
> **kullanılmazsa ne olacağı** ile savunulur.

---

## 6. İSTER 3 — İşleme hattı ve idempotentlik

### 6.1 Hat, dört ayrı adım

```
[1] Dosya izleme  →  [2] İçe aktarma  →  [3] Sınıflandırma  →  [4] Raporlama
```

- Ana eksen (1→2→3→4) `HatOrkestratoru` (Facade) tarafından **açıkça sıralanır** —
  akış tek dosyada okunur. Sıra diyagramında orkestratör görünür.
- **Yan dallar** olay tabanlıdır: `ButceAsildi` → rapor üretimi.
- Her adım tek başına CLI'dan çalıştırılabilir (`iceaktar`, `siniflandir`, `rapor`).
  **Adımların gerçekten ayrı olduğunun kanıtı budur**, cümle değil komut.

### 6.2 İdempotentlik — üç seviyeli savunma

| Seviye | Anahtar | Ne zaman |
|---|---|---|
| 1 | `SHA-256(dosyanın ham baytları)` | Her zaman — ucuz kısa devre, ayrıştırma bile yapılmaz |
| 2 | `SHA-256(hesapId + bankaReferansNo)` | Ekstrede referans/dekont no varsa — **kesin kimlik** |
| 3 | `SHA-256(hesapId + tarih + tutar + normalizeAçıklama + ordinal + anahtarSürümü)` | **Her satır için her zaman** — doğal anahtar |

**Dosyanın adı asla kimlik değildir; yalnızca içeriği kullanılır.**

**Üç kural (denetimde yakalanan tuzaklara karşı):**

1. **Her işleme İKİ anahtar birden yazılır.** `grup_anahtari` (Seviye 3) *daima*
   doludur; `banka_ref_anahtari` (Seviye 2) yalnızca referans no varsa dolu ve
   ek bir UNIQUE kısıttır. Sayım **daima** `grup_anahtari` üzerinden yapılır.
   *Neden:* Aynı dönem önce referans numaralı CSV olarak, sonra referans
   numarasız PDF olarak indirilirse, iki ayrı anahtar uzayında çalışmak
   **bütün ayı ikinci kez ekler** ve bütçe iki katına çıkar.
2. **Anahtar `ordinal` içerir.** Veritabanındaki UNIQUE kısıt ordinal'siz
   kurulursa, aynı gün aynı tutardaki iki gerçek kahve `ON CONFLICT DO NOTHING`
   ile sessizce bire düşer — yani §6.3'te sayfalarca çözülen veri kaybı şemanın
   kendisinde gerçekleşir.
3. **Anahtar `anahtarSürümü` içerir.** Açıklama normalizasyonunun gürültü
   deseni listesi yapılandırma dosyasındadır; o liste değişirse eski anahtarlar
   yeniden üretilemez ve **geçmiş ayların tamamı yeniden eklenir**. Sürüm
   değişince kalkışı engelleyen bir migrasyon adımı çalışır (ham satırdan
   yeniden hesaplama). ADR-0009'un eksi maddesi.

**`hesapId` dosyadan değil, kullanıcıdan alınır:** `iceaktar --hesap ev-vakifbank`.
Bazı ekstre biçimlerinde hesap numarası hiç yok; sessiz varsayım yapmak yerine
hesap belirtilmeden içe aktarma **reddedilir**. Dosyadan çıkarılabiliyorsa
yalnızca doğrulama için kullanılır.

### 6.3 Sahte pozitif problemi — tasarımın en güçlü yeri

> Ali 14 Mart'ta aynı kafeteryadan iki kez 45,00 TL'ye kahve aldı. Ekstrede saat
> yok, referans no yok. Naif doğal anahtar iki satır için de aynı değeri üretir.
> "Yinelenen var mı?" diye sorarsak ikinci satır yanlışlıkla elenir → kullanıcı
> 45 TL eksik harcama görür.

**Çözüm: çok kümeli (multiset) fark.** "Bu anahtar var mı?" diye sorulmaz;
*"bu anahtardan gelende kaç tane var, veritabanında kaç tane var?"* diye sorulur.
Fark kadar eklenir.

```
gelenAdet = 2, mevcutAdet = 0  →  2 ekle
gelenAdet = 2, mevcutAdet = 2  →  0 ekle   (aynı ekstre ikinci kez)
gelenAdet = 3, mevcutAdet = 2  →  1 ekle   (düzeltilmiş ekstre)
```

> **Savunmada söylenecek cümle:** *Mükerrer kayıt görünür ve düzeltilebilir;
> kayıp kayıt görünmez. Bu yüzden tasarım kayıp tarafına değil, görünür taraf
> hatasına meyleder.*

**Çok kümeli farkın çözemediği durum — dönem mutabakatı.** Çok kümeli fark
yalnızca *aynı grup içindeki* sayıyı karşılaştırır. Banka 14.03 tarihli bir POS
işlemini önce 45,00 TL yazıp bir hafta sonra 450,00 TL olarak düzeltirse, tutar
değiştiği için **yeni bir grup** oluşur, `mevcutAdet = 0` çıkar ve satır eklenir.
Eski 45,00 TL'lik kayıt silinmez — aynı işlem iki kez, iki farklı tutarla durur
ve hiçbir uyarı üretilmez.

**Çözüm:** İçe aktarma sonunda bir **dönem mutabakatı** adımı çalışır. Ekstrenin
kapsadığı tarih aralığı için veritabanı toplamı ile dosya toplamı karşılaştırılır.
Fark varsa ekstre `MUTABAKAT_GEREKLI` durumuna alınır ve kullanıcıya satır bazlı
fark listesi gösterilir. **Otomatik silme yapılmaz** — ama sessiz çift sayıma da
izin verilmez. Bu bir kalite senaryosudur (KS-7), cümle değil.

**Eşzamanlılık kapsam dışıdır.** İki ekstre aynı anda işlenirse ikisi de
`mevcutAdet = 0` okur ve UNIQUE çakışmasında ikinci transaction tamamen geri
alınır — içindeki gerçekten yeni satırlar da gider. Tek kullanıcılı masaüstü
ajanda en dürüst çözüm **tek bir içe aktarma kuyruğudur** (seri işleme).
ADR-0009'da "eşzamanlılık kapsam dışı" olarak yazılır.

### 6.4 Yarım kalan içe aktarma (taslaklardaki çelişki burada çözülüyor)

`IslenenEkstre.durum` kontrolü şu kurala göre yapılır:

| Durum | Davranış |
|---|---|
| `TAMAMLANDI` | Atla |
| `ISLENIYOR` ve `sonIslemeZamani` 10 dakikadan taze | Atla — başka bir çalıştırma sürüyor |
| `ISLENIYOR` ve bayat | Kurtar, yeniden dene |
| `KARANTINA` | Yalnızca kullanıcı `yeniden-dene/` klasörüne taşırsa |

İçe aktarma ve `IslenenEkstre` kaydı **aynı transaction'dadır** — ya hepsi ya hiçbiri.
Parçalı commit v1'de yok (kapsam kararı; 50.000 satırlık ekstre senaryosu yok).

### 6.5 Dosya izleme

İşletim sistemi olayı (`watchdog`) + periyodik mutabakat taraması. Olay kaçarsa
tarama yakalar. **Bu lüks değil, idempotentliğin kazandırdığı şey:** teslim
garantisi "tam olarak bir kez"den "en az bir kez"e düşürülebildiği için izleyici
basitleşir. *Bir mimari kararın başka bir kararı ucuzlatmasının somut örneği —
h12'nin trade-off anlatımının tam karşılığı.*

Yarım yazılmış dosya: dosya boyutu iki ardışık taramada aynı kalana kadar beklenir.

---

## 7. İSTER 4 — Gizlilik ve doğruluk ölçümü

### 7.1 Maskeleme (kanonik karar)

**Maskeleyici yalnızca LLM dalını sarar — ama LLM dalının en dışındadır.**

```
ZincirSiniflandirici
├── KuralTabanliSiniflandirici          ← HAM açıklamayı görür
├── MaskeleyenSiniflandirici            ← maskeleme sınırı
│   └── OlcumKaydeden → LlmSiniflandirici   ← yalnızca MASKELİ veri görür
└── VarsayilanSiniflandirici
```

**Neden tüm zinciri sarmıyoruz?** Kural tabanlıyı da maskeleseydik onun
doğruluğunu kendi elimizle düşürür, İster 4'teki karşılaştırmayı geçersiz
kılardık. Ölçümün adil olması için kural ham veriyi görmelidir.

**Neden Decorator?** Sarma sırası burada bir **gizlilik sınırıdır**. h10'un
uyarısı: *"sarma sırası sonucu etkiliyorsa hata yapmak kolaydır."* Bu yüzden
sıra bir testle zorlanır.

**Neden tüm zinciri sarmak fail-closed'ı da imkânsız kılar?** Maskeleme hata
verdiğinde kural tabanlıya düşmek isteriz. Ama kural tabanlı maskeleyicinin
*içinde* olsaydı, maskeleme kapandığında düşülecek bir yedek kalmazdı.

#### Maskeleme portu nesne alır, metin değil

```python
# uygulama/portlar/maskeleyici.py
class Maskeleyici(Protocol):
    def maskele(self, istek: SiniflandirmaIstegi) -> SiniflandirmaIstegi: ...
```

**Neden kritik:** `SiniflandirmaIstegi` dört ayrı metin alanı taşır
(`aciklama`, `karsi_taraf`, `kanal`, `islem_id`). Port yalnızca tek bir
`str` alsaydı, EFT alıcısının adı (`"AYŞE YILMAZ"`) `aciklama` değil
`karsi_taraf` alanında durduğu için **maskelenmeden LLM'e giderdi** ve
KS-3'ün "eşleşme sayısı sıfır" iddiası kâğıt üzerinde kalırdı.

**Alan kapsamı testi:** `dataclasses.fields(SiniflandirmaIstegi)` üzerinde
dönüp her `str` alanın maskeleyiciden geçtiğini doğrulayan bir test yazılır.
İsteğe yeni bir metin alanı eklendiğinde bu test **kırılır** — sızıntı sessizce
eklenemez.

| Ne maskelenir | Nasıl |
|---|---|
| IBAN, kart numarası, hesap no | Düzenli ifade → `[IBAN_1]`, `[KART_1]` yer tutucusu |
| Kişi adı (gönderen/alıcı) — `aciklama` **ve** `karsi_taraf` alanlarında | Ad listesi + biçim sezgisi → `[KISI_1]` |
| Telefon, adres | Düzenli ifade → `[TEL_1]`, `[ADRES_1]` |

Geri eşleme tablosu **bellekte**, çalışma anında tutulur; istek bitince silinir.
Veritabanında maskelenmiş kopya **saklanmaz** (`aciklama_maskeli` kolonu yok).

**Fail-closed:** Maskeleyici hata verirse LLM çağrısı **yapılmaz**, zincir
varsayılana devreder. Gizlilik, doğruluğun önündedir.

#### Yerel model (Ollama) kullanıyorsak maskeleme neden hâlâ gerekli?

Haklı bir itiraz: model kendi makinenizde çalışıyorsa veri zaten dışarı çıkmıyor.
Üç cevap, üçü de savunmada kullanılır:

1. **İster 4 bunu şart koşuyor.** "LLM'e gönderilen veride kişisel bilgiler
   maskelenir" — taşıyıcıdan bağımsız bir gereksinim.
2. **Gizlilik sınırı ağ sınırı değil, port sınırıdır.** Maskeleme, `LlmIstemcisi`
   adaptörünün *dışında* yaşar. Yarın Ollama'yı bulut bir sağlayıcıyla
   değiştirdiğinizde gizlilik garantisi hakkında **hiçbir şey değişmez** —
   adaptör değişir, sınır yerinde kalır. Mimari olarak bu, taşıyıcıya bağlı bir
   çözümden daha güçlüdür ve tam olarak DIP'in gizlilik tarafındaki karşılığıdır.
3. **Yerel model de bir sınırdır.** İstem ve yanıtlar loglanır, önbelleğe
   alınabilir, hata ayıklama çıktısına düşer. "Makinede kalıyor" demek "hiç
   kaydedilmiyor" demek değildir.

Bu gerekçe ADR-0010'un `## Bağlam` bölümüne yazılır ve
`test_maskeleme_tasiyicidan_bagimsiz` testi ile sabitlenir: sahte bir bulut
istemcisi takıldığında da giden gövdede desen eşleşmesi sıfırdır.

**Ollama'nın getirdiği kolaylıklar:** API ücreti yok → doğruluk ölçümü gerçek
çağrılarla çalıştırılabilir; `temperature = 0` ve sabit tohumla S7'nin kararlılık
eşiği `k` yüksek çıkar; ağ olmadığı için CI'da da çalışabilir.

**Test:** `tests/gizlilik/test_maskeleme_sinirlari.py` — LLM istemcisine giden
HTTP gövdesi taranır; IBAN/kart/telefon deseni eşleşmesi **sıfır** olmalıdır.
Ayrıca kural halkasına ham açıklamanın gittiği doğrulanır.

### 7.2 Doğruluk ölçümü

| Ne | Karar |
|---|---|
| Altın küme | **60 etiketli işlem**, A0 üretecinden çıkan **sentetik** veriden |
| Bölme | 20 geliştirme + 40 kapalı değerlendirme |
| Metrikler | Sınıf bazlı kesinlik / anma / F1 + makro-F1 + karmaşıklık matrisi |
| Nasıl çalışır | Ayrı CLI komutu: `olcum dogruluk` — test değil, rapor üretir |
| Çıktı | `evaluation/siniflandirici-karsilastirma.md` |

**Rapor şablonundaki bütün sayılar `—` olarak durur ve `DogrulukDegerlendirici`
tarafından doldurulur.** Elle yazılmış örnek sayı yok: hoca h1'de *"testle kanıtla,
tahmine bırakma"* diyor; uydurma sayı savunmadaki en zayıf noktadır.

`test_dogruluk_raporu_tutarli` testi raporun kendi içinde tutarlı olduğunu
doğrular (sınıf F1'lerinin ortalaması = makro-F1, n toplamı = küme boyutu).

> ### ⚠ Sentetik veri uyarısı — raporun başına aynen yazılacak
>
> Elde gerçek banka ekstresi olmadığı için altın küme **sentetik üretilmiştir**.
> Bu, ölçülen sayıların gerçek dünya doğruluğunu temsil etmediği anlamına gelir:
> sentetik açıklamalar, gerçek banka açıklamalarındaki kısaltma, yazım hatası ve
> gürültü çeşitliliğini taşımaz; bu yüzden **her iki sınıflandırıcı da olduğundan
> yüksek skor alır.**
>
> Ölçümün amacı mutlak doğruluğu ilan etmek değil, **iki gerçeklemeyi aynı
> koşulda karşılaştırabilen bir yöntemin kurulduğunu göstermektir.** Yöntem
> hazırdır; gerçek ekstre eklendiğinde `olcum dogruluk` komutu yeniden
> çalıştırılır ve rapor kendiliğinden güncellenir.
>
> Bu sınır ADR-0012'nin **eksi** maddesidir ve arc42 Bölüm 11'de (riskler ve
> teknik borç) tekrar edilir. *Gizlenmez* — hoca h1'de "testle kanıtla, tahmine
> bırakma" diyor; sentetik veriyle ölçüp gerçek gibi sunmak tam da o uyarının
> ihlali olurdu.

### 7.3 Kalite nitelikleri (h12 üç parçalı şablon)

| # | Nitelik | HANGİ DURUMDA? | NE OLUYOR? | NE KADAR İYİ? |
|---|---|---|---|---|
| KS-1 | Test edilebilirlik | Ağ bağlantısı kapalıyken | Tüm test takımı çalıştırılıyor | Hepsi geçer; hiçbir test dış servise çıkmaz |
| KS-2 | Değiştirilebilirlik | Yeni bir banka biçimi ekleniyor | Geliştirici yeni adaptör yazıyor | Yalnızca `altyapi/okuyucu/` altında 1 yeni dosya + 1 kayıt satırı; `uygulama/` ve `alan/` değişmez |
| KS-3 | Güvenlik (gizlilik) | LLM sınıflandırıcı açıkken | 1.000 işlem sınıflandırılıyor | Giden isteklerde IBAN/kart/telefon deseni eşleşmesi = 0 |
| KS-4 | Doğruluk | 100 işlemlik kapalı değerlendirme kümesinde | `olcum dogruluk` çalıştırılıyor | Kural ≥ 0.70, LLM ≥ 0.80, zincir ≥ 0.82 makro-F1 |
| KS-5 | Performans | 1.000 satırlık CSV, LLM kapalı | Ekstre içe aktarılıyor | 10 saniyeden kısa sürede biter |
| KS-6 | Erişilebilirlik | LLM servisi kapalıyken | Ekstre içe aktarılıyor | İşlem kaybı olmaz; tümü kural veya `DIGER` ile sınıflandırılır |
| KS-7 | Güvenlik (bütünlük) | Banka düzeltilmiş ekstre yayınladığında | Aynı dönem ikinci kez içe aktarılıyor | Dönem toplamı tutmuyorsa ekstre `MUTABAKAT_GEREKLI` durumuna alınır ve satır bazlı fark listelenir; sessiz çift sayım olmaz |

**h4/h5 eşlemesi:** Hoca h4/h5'te beş kalite özelliği sayıyor — Performans,
Kararlılık, Güvenlik, **Bakılabilirlik**, **Artımlı güncellenebilirlik**.
Son ikisi h12'nin altısında yok; KS-2 (yeni banka adaptörü) ikisinin birden
senaryosudur ve dokümantasyonda her iki adla da etiketlenir.

**arc42 Bölüm 10 şablonu ayrıca kullanılır.** h4/h5 kalite için üç soruluk ayrı
bir şablon öğretiyor: *(1) Mimariyle hangi kalite özelliği ele alındı?
(2) Bu zorluğu çözmek için hangi çözüm seçildi? (3) Bu çözüm kalite özelliğini
neden güvence altına alıyor?* Bu, h12'nin üç parçalı **senaryo** şablonundan
farklıdır; ikisi de ayrı ayrı yazılır.

| Nitelik | Hangi mimari çözüm? | Neden güvence altına alıyor? |
|---|---|---|
| Test edilebilirlik | Portlar + bileşim kökü | Çekirdek, veritabanı ve ağ olmadan sahte adaptörlerle çalıştırılabilir |
| Değiştirilebilirlik | Adapter + kayıt defteri | Yeni biçim yalnızca `altyapi/okuyucu/` altına dokunur; bağımlılık testi ihlali yakalar |
| Güvenlik (gizlilik) | Fail-closed maskeleme süsleyicisi + alan kapsamı testi | Maskeleme başarısızsa dış çağrı hiç yapılmaz; yeni alan eklenirse test kırılır |
| Doğruluk | Sözleşme testi + kapalı sözlük + altın küme | Kategori uzayı kapalı olduğu için halüsinasyon yapısal olarak engellenir; iddia ölçümle doğrulanır |
| Erişilebilirlik | Chain of Responsibility + varsayılan halka | Zincirin son halkası daima karar verdiği için istek asla sahipsiz kalmaz |

### 7.4 Trade-off tablosu (h12 formatı)

| # | Takas | KAZANÇ | BEDEL |
|---|---|---|---|
| T-1 | LLM'e maskeli veri gönderme | Kişisel veri dışarı çıkmaz | Sınıflandırma doğruluğu bir miktar düşer (ölçülecek, varsayılmayacak) |
| T-2 | Kural → LLM zinciri | Ucuz durumlar bedavaya çözülür, LLM maliyeti düşer | İki kaynaklı sonuçta hata ayıklaması zorlaşır |
| T-3 | Çok kümeli fark ile idempotentlik | Gerçek mükerrer harcama kaybolmaz | Düzeltilmiş ekstrede değişen satır yakalanmaz |
| T-4 | SQLite + elle eşleyici (ORM yok) | Alan modeli kalıcılıktan bağımsız kalır | Eşleyici kodu elle yazılır ve bakım ister |
| T-5 | Program içi olay kanalı | Adımlar gevşek bağlı, yeni dinleyici kolay | Akışı uçtan uca izlemek zorlaşır |
| T-6 | LLM yanıt önbelleği **yok** (v1) | Güncellik garantisi, kod sade | Aynı işlem tekrar sınıflandırılırsa LLM yeniden çağrılır |
| T-7 | Beş isterin beşini de yapmak **(karar verildi)** | Kapsam geniş, not potansiyeli yüksek; hocanın tablosundaki her maddeye karşılık gelen bir kanıt var | Her birinin derinliği azalır; PDF ayrıştırma gibi kırılgan bir iş kalemi zorunlu hâle gelir; 5 günlük takvimde belge derinliği kısılmak zorunda kalır (§9.4) |

---

## 8. İSTER 5 — Dokümantasyon

### 8.1 Araç kararı

| Ne | Araç | Gerekçe |
|---|---|---|
| C4 modeli (C1, C2, C3) | **Structurizr DSL** (`docs/c4/workspace.dsl`) | Hocanın h6'da öğrettiği araç; tek metin modelden birden çok görünüm |
| **Bileşen diyagramı** ve **use case diyagramı** | **PlantUML** | Mermaid'de port (kare), sağlanan arayüz (daire) ve gerekli arayüz (yarım daire) notasyonu **yok**; use case diyagramı da Mermaid'de taklit edilebiliyor. Bu iki diyagram İster 1'in görsel kanıtı olduğu için notasyon kaybı göze alınamaz (h4/h5) |
| Sınıf, sıra, durum diyagramları | **Mermaid**, Markdown içine gömülü | GitHub doğrudan render eder; bu üçünde notasyon kaybı yok |
| Metin | **Markdown** | AsciiDoc + Pandoc zinciri kuruluma bağımlı; teslim tarihine yakın kırılgan |

> **Neden karma?** Hocanın birincil araçları PlantUML ve Structurizr (h6, 3.5.2–3.5.3);
> Mermaid'i de "daha kullanıcı dostu alternatif" olarak anıyor. Notasyonun önemli
> olduğu iki diyagramda hocanın aracı, gerisinde render kolaylığı seçildi.
> Karar ve bedeli ADR-0015'te.

Üretilmiş diyagram çıktıları (`docs/c4/generated/`) **depoya commit edilir** ki
teslimde araç çalışmasa bile görseller elde olsun. Karar ADR-0015'te.

### 8.2 C4 düzeyleri

| Düzey | İçerik |
|---|---|
| **C1 System Context** | Kullanıcı, Finans Ajanı, Banka ekstre dosyaları, LLM servisi |
| **C2 Container** | CLI süreci, SQLite dosyası, izlenen klasör, yapılandırma dosyaları, LLM API |
| **C3 Component** | `uygulama/` içindeki use-case'ler, portlar ve bunların altyapı adaptörleri |
| **C4 Code** | **Modellenmeyecek** — gerekçe ADR-0016'da: kod düzeyi diyagramı IDE'nin ürettiği şeydir, elle bakımı erozyona uğrar |

> C2'de yalnızca **gerçekten dağıtılabilir birimler** gösterilir. Tek süreçte
> 10 "container" çizmek C4'ün tanımına aykırıdır; adaptörler C3'e iner.

**Ok yönü denetimi (teslim öncesi zorunlu kontrol):** C3 diyagramında use-case
kutusundan altyapı kutusuna **doğrudan ok çizilmez**. Ok, use-case'ten *porta*,
adaptörden *porta* (gerçekleme oku) gider. Aksi hâlde İster 1'in görsel kanıtı
kendi iddiasını çürütür: diyagram "use-case altyapıya bağlı" der, metin
"bağlı değil" der. `docs/c4/` içinde bu kontrolü yapan bir denetim adımı bulunur.

### 8.3 4+1 görünümleri

| Görünüm | Sorusu | Diyagram | h1'deki yapı türü |
|---|---|---|---|
| Mantıksal | Hangi kavramlar var? | Sınıf diyagramı (Mermaid) — Islem, Ekstre, Butce, Kategori ve portlar | Modül yapısı |
| Geliştirme | Kod nasıl bölünmüş? | **UML bileşen diyagramı (PlantUML)** — port, sağlanan/gerekli arayüz notasyonuyla | Modül yapısı |
| Süreç | Çalışırken ne oluyor? | Sıra diyagramı (Mermaid) — "ekstre düşüyor → rapor üretiliyor", orkestratör görünür | Bileşen ve Konnektör (C&C) |
| Fiziksel | Hangi makinede çalışıyor? | Dağıtım diyagramı — kullanıcı makinesi, dosya sistemi, dış LLM servisi | Dağıtım (Allocation) |
| +1 Senaryolar | Kullanım durumları | **Use case diyagramı (PlantUML)** + iki ayrıntılı senaryo metni | — |

> **h1 bağlantısı (bedava puan):** Hoca h1'de mimariyi üç yapı türüyle tanımlıyor —
> Modül yapıları, Bileşen ve Konnektör (C&C), Dağıtım (Allocation) — ve
> *"bir sistemin tek bir mimarisi yoktur; tek bir diyagramla 'mimariyi belgeledim'
> demek eksik sayılır"* diyor. Yukarıdaki son sütun 4+1 görünümlerini bu çerçeveye
> bağlar.

#### Durum diyagramları — ayrı bir teslim dosyası

Hoca h4/h5'te **iki tür** durum diyagramı öğretiyor ve durum diyagramı "pratikte
yeten beş diyagram"dan biri. `docs/gorunumler/06-durum.md` altında ikisi de verilir:

| Tür | Konu | Ne gösterir |
|---|---|---|
| **Davranışsal durum** | `Islem` yaşam döngüsü | İçeAktarıldı → Sınıflandırıldı → KullanıcıTarafındanDüzeltildi → Onaylandı |
| **Davranışsal durum** | `Ekstre` işleme durumu | Beklemede → İşleniyor → Tamamlandı / Karantina / MutabakatGerekli |
| **Protokol durumu** | `KomutGecmisi` | Hangi metot çağrısına ne zaman izin var: boş yığında `geriAl` çağrılamaz; düzeltme sonrası `geriAl` bir kez geçerli |

`Ekstre` durum makinesi aynı zamanda **State kalıbının** kanıtıdır:
`Tamamlandi.isle()` çağrıyı sessizce yutar — idempotentliğin nesne yönelimli ifadesi.
`KomutGecmisi` protokol durumu ise **Command kalıbının** kanıtıdır.

### 8.4 ADR listesi (tek numaralandırma — 16 ADR)

Dosya adı biçimi hocanın örneğiyle aynı: `docs/adr/0001-mimari-stil.md`
Alanlar: `## Durum` · `## Bağlam` · `## Değerlendirilen seçenekler` · `## Karar` · `## Sonuçlar`

| No | Konu |
|---|---|
| 0001 | Mimari stil: Clean Architecture + modüler monolit |
| 0002 | Dil: Python; bağımlılık yönünün testle zorlanması |
| 0003 | Tek sınıflandırıcı portu ve DIP |
| 0004 | Kural → LLM → varsayılan hibrit zinciri |
| 0005 | Ekstre biçimleri için Adapter + okuyucu seçici |
| 0006 | Kalıcılık için Repository (ORM yok) |
| 0007 | Bütçe kuralları için Specification + Composite |
| 0008 | Kategori düzeltme ve geri alma için Command |
| 0009 | Üç seviyeli idempotentlik, çok kümeli fark, anahtar sürümleme, eşzamanlılığın kapsam dışı bırakılması |
| 0010 | Maskeleme ve süsleyici sarma sırası (fail-closed) |
| 0011 | Program içi olay kanalı; hattın ana ekseni orkestratör |
| 0012 | Doğruluk ölçüm stratejisi ve altın küme |
| 0013 | Singleton yerine bağımlılık enjeksiyonu (**red** kaydı) |
| 0014 | LLM yanıt önbelleği (**red** kaydı, v1 için) |
| 0015 | Dokümantasyon araç zinciri: Markdown + Mermaid + Structurizr |
| 0016 | C4-Code düzeyinin modellenmemesi (**red** kaydı) |

> **Reddedilen ADR'ler silinmez, "Reddedildi" durumuyla durur.** h12: karar
> defterinde neyi *yapmadığın* ve neden yapmadığın da yazılıdır.
> Her ADR'de **en az bir eksi madde** bulunması zorunludur.

**Hangileri tam metin yazılacak?** Hocanın slayt 26'daki ADR kontrol listesi her
ADR için dört şart koyuyor: *önceliklerin yazılı olması, seçeneklerin yazılı
olması, bedelin (eksilerin) yazılı olması, bir sayfayı geçmemesi.* Tek satırlık
özet bu denetimden geçmez.

| Tam metin (6 adet — 5 günlük takvim) | Özet yeterli |
|---|---|
| **0001** mimari stil · **0003** sınıflandırıcı portu · **0004** hibrit zincir · **0009** idempotentlik · **0010** maskeleme · **0012** doğruluk ölçümü | 0002, 0005, 0006, 0007, 0008, 0011, 0013, 0014, 0015, 0016 |

Bu altısı, beş isterin her birinin kalbindeki kararlardır; hoca "bu kararı neden
aldın?" diye sorarsa en olası adaylar bunlardır. Sıkışma olursa 0001, 0003,
0009, 0010 kalır (hocanın alt sınırı 4).

Tam metin ADR'lerde şu bölümler bulunur: `## Durum` · `## Bağlam` (numaralı
öncelik listesiyle) · `## Değerlendirilen seçenekler` (A/B/C) · `## Karar`
(tek ve net bir cümle) · `## Sonuçlar` (en az bir **−** maddesi) ·
`## Ne zaman yeniden bakılır?`

---

## 9. Yol haritası — 5 gün

> ### ⚠ Önce dürüst tahmin
>
> Aşağıdaki aşama tablosu **~142 saatlik** bir iştir. Bu, *bir öğrencinin tek
> başına, elle yazması* varsayımıyla hesaplandı. 5 günde 142 saat çıkmaz.
>
> **5 günde bitebilmesinin tek nedeni kodu benim üretecek olmam.** O zaman
> darboğaz yazma hızı değil, sizin **inceleme ve anlama** hızınız olur — çünkü
> bu projeyi savunacak olan sizsiniz. Bu yüzden aşağıdaki plan her günün sonuna
> "siz ne yapmalısınız" sütunu koyuyor; o sütun atlanırsa proje teslim edilir
> ama savunulamaz.
>
> **Kapsamda yapılan zorunlu kısıntılar** (hepsi §10.3'te ve birer ADR eksi
> maddesinde kayıtlı):
>
> | Tam sürüm | 5 günlük sürüm |
> |---|---|
> | 150 işlemlik, elle etiketli, gerçek banka verisi | **60 işlemlik sentetik altın küme** |
> | 8 ADR tam metin | **6 ADR tam metin**, 10'u özet |
> | 11 kalıp fişi, örnek kodlu | 11 fiş, **birer sayfa** |
> | 5 uçtan uca senaryo | **2 senaryo** |
> | Gerçek banka ekstreleri | **Tamamen sentetik ekstreler** (elinizde dosya yok) |

### 9.1 Günlük plan

| Gün | Aşamalar | Gün sonunda ne çalışır | **Sizin yapmanız gereken** |
|---|---|---|---|
| **1** | A0 sentetik ekstre üreteci · A1 iskelet + alan modeli + mimari bağımlılık testi · A2 CSV içe aktarma + Repository + 3 seviyeli idempotentlik + mutabakat | `iceaktar --hesap ev ekstre.csv` çalışır; ikinci kez çalıştırınca işlem sayısı değişmez | Katman kurallarını ve idempotentlik algoritmasını okuyun. "Neden ordinal var?" sorusuna cevap verebilmelisiniz |
| **2** | A3 ⭐ sınıflandırıcı portu + sözleşme testi + kural tabanlı + kaotik fixture · A4 bütçe + Specification + Composite + rapor | `siniflandir` ve `rapor` çalışır; sözleşme testi iki gerçeklemeyi aynı listeden geçirir | **En kritik gün.** Sözleşme testini satır satır okuyun — İster 1'in kanıtı budur ve hoca buradan soracaktır |
| **3** | A5 ⭐ Ollama adaptörü + fail-closed maskeleme + zincir + çevrimdışı mod · A6 ⭐ 60 işlemlik altın küme + doğruluk ölçümü | `olcum dogruluk` karşılaştırma raporu üretir; sızıntı testi yeşil | Maskeleme sınırını ve "yerel model de dış sınırdır" gerekçesini anlayın (§7.1) |
| **4** | A7a Command/geri alma · A7b PDF okuyucu + ikinci banka profili · A8 dosya izleyici + olay kanalı + orkestratör + 2 uçtan uca test | Klasöre dosya atınca zincir kendiliğinden işler; `duzelt` / `geri-al` çalışır | Kalıpların her birinin *hangi problemi çözdüğünü* bir cümleyle söyleyebilmelisiniz |
| **5** | A9 dokümantasyon: 16 ADR (6 tam metin), C4, 4+1 + durum diyagramları, 11 kalıp fişi, sözlükçe, TESLIM.md · son tutarlılık denetimi | Teslim paketi tam | ADR'leri okuyun. Hoca "bu kararı neden aldın?" diye soracak; cevap ADR'de yazılı olmalı ve **sizin ağzınızdan** çıkmalı |

### 9.2 Bu planın kırılma noktaları

| Risk | Ne zaman belli olur | Plan B |
|---|---|---|
| **Ollama kurulu/çalışır değil** | Gün 3 sabahı | Kayıtlı yanıt (fixture) modunda devam; doğruluk ölçümü daha küçük bir kümeyle ve "LLM yerine ikinci bir kural seti" ile yapılır — İster 1 zarar görmez, İster 4 zayıflar |
| **PDF ayrıştırma beklenenden uzun sürer** | Gün 4 öğleden sonra | PDF düzenini biz ürettiğimiz için denetimimizde; yine de sıkışırsa tek sayfalık sade düzene inilir |
| **İnceleme geride kalır** | Gün 2 sonu | Gün 5'teki dokümantasyonun bir kısmı Gün 4'e çekilir, 2 uçtan uca test 1'e iner |
| **Gün 5'e sığmaz** | Gün 4 akşamı | Kalıp fişleri tabloya indirilir; ADR tam metin sayısı 6 → 4'e düşer (hocanın alt sınırı 4) |

### 9.3 Aşama ayrıntıları

Her aşama sonunda **çalışan bir şey** olur. Aşamalar birbirinin üstüne biner.

| # | Aşama | Ne yazılır | Hangi ister | Aşama sonunda ne çalışır | Gün |
|---|---|---|---|---|---|
| **A0** | Sentetik ekstre üreteci | `araclar/ekstre_uret.py` — iki CSV profili (farklı tarih biçimi, ondalık ayracı, sütun adları, borç/alacak işareti) + bir PDF düzeni; sabit tohumla tekrarlanabilir | 2, 4 | `python -m araclar.ekstre_uret` test verisi üretir | 1 |
| **A1** | İskelet ve alan modeli | Katman klasörleri, `Para`, `Islem`, `Kategori`, mimari bağımlılık testi | 1 | `pytest` yeşil; bağımlılık yönü testi çalışıyor | 1 |
| **A2** | CSV içe aktarma + Repository + idempotentlik | `EkstreOkuyucu` portu, CSV adaptörü, `SqliteIslemDeposu`, 3 seviyeli idempotentlik, çift anahtar kolonu, anahtar sürümleme, dönem mutabakatı | 2, 3 | `iceaktar --hesap ev ekstre.csv` çalışır; iki kez çalıştırınca sayı değişmez; düzeltilmiş ekstre `MUTABAKAT_GEREKLI` verir | 1 |
| **A3** | ⭐ Sınıflandırıcı portu + sözleşme testi | Port, `KuralTabanliSiniflandirici`, `VarsayilanSiniflandirici`, **soyut sözleşme testi**, kaotik alt bileşen fixture'ları | **1** | `siniflandir` çalışır; iki gerçekleme aynı testi geçer | 2 |
| **A4** | Bütçe + Specification + rapor | `ButceKurali`, `IslemSecici`, Composite birleşim, Markdown rapor | 2 | `rapor` komutu bütçe aşımı raporu üretir | 2 |
| **A5** | ⭐ LLM sınıflandırıcı + maskeleme | `LlmSiniflandirici` (Ollama), `MaskeleyenSiniflandirici`, `ZincirSiniflandirici`, çevrimdışı oynatma modu | **1, 4** | LLM açıkken de kapalıyken de hat çalışır; sızıntı testi yeşil | 3 |
| **A6** | ⭐ Altın küme ve doğruluk ölçümü | 60 işlemlik sentetik altın kümenin etiketlenmesi, `DogrulukDegerlendirici`, `olcum dogruluk` | **4** | Karşılaştırma raporu üretilir | 3 |
| **A7a** | Command / geri alma | `KategoriDuzeltKomutu`, `MakroKomut`, komut geçmişi | 2 | `duzelt` ve `geri-al` çalışır | 4 |
| **A7b** | **PDF + ikinci banka** *(zorunlu — İster 2 PDF'i adıyla sayıyor)* | `PdfOkuyucu`, `IsBankasiCsvOkuyucu`, biçim tanıma | 2 | İki biçim daha okunur; aynı kanonik modele çevrilir | 4 |
| **A8** | Dosya izleyici + olay hattı + uçtan uca | `KlasorIzleyici`, `OlayKanali`, `HatOrkestratoru`, 2 uçtan uca test | 3 | Klasöre dosya atınca zincir kendiliğinden işler | 4 |
| **A9** | Dokümantasyon | 16 ADR (6'sı tam metin), C4 (ok yönü denetimiyle), 4+1 + durum diyagramları, 11 kalıp fişi, arc42 özeti, sözlükçe | **5** | Teslim paketi tam | 5 |

### 9.4 Kırpma sırası

Beş isterin hepsi yapılacağı için **aşama kırpılmaz, derinlik kırpılır**.
Sıkışma olursa yukarıdan aşağı uygulanır:

| Sıra | Kırpılacak | Nasıl | Hangi istere dokunur |
|---|---|---|---|
| 1 | Kalıp fişlerinin uzunluğu | 11 fiş birer sayfadan tek bir tabloya iner | 2 — sayıyı değil derinliği düşürür |
| 2 | ADR tam metin sayısı | 6 → 4 (hocanın alt sınırı 4) | 5 — alt sınırın altına inilmez |
| 3 | PDF kapsamı | Tek sayfalık sade düzen | 2 — Adapter yine PDF'le kanıtlanır |
| 4 | A8'deki olay kanalı | CLI adımları sıralı çağırır, Observer yalnızca bütçe dalında kalır | 3 — adımlar yine ayrı |
| 5 | Uçtan uca test sayısı | 2 → 1 senaryo | — |

**A3, A5, A6 asla kırpılmaz** — İster 1 ve İster 4'ün kanıtı oradadır.
**Hiçbir ister tamamen düşürülmez**; düşürmek gerekirse bu bir karardır,
ADR'ye yazılır, sessizce yapılmaz.

---

## 10. Kapsam

### 10.1 Kapsam içi

Ekstre okuma (**CSV ve PDF**, en az iki farklı banka), kategorilendirme (kural + LLM),
bütçe kuralları, rapor üretimi, kategori düzeltme ve geri alma, klasör izleme,
doğruluk ölçümü, maskeleme, tam dokümantasyon paketi.

### 10.2 Kapsam dışı (ve neden)

| Kapsam dışı | Neden |
|---|---|
| Gerçek banka API entegrasyonu | Kimlik doğrulama ve yasal izin gerektirir; isterlerin hiçbirinde yok |
| Web / masaüstü grafik arayüz | Mimari ödevinin konusu arayüz değil; CLI katman ayrımını daha net gösterir |
| Çok kullanıcılı çalışma, kimlik doğrulama | Tek kullanıcı, tek makine varsayımı; ADR-0001'de kayıtlı |
| Para birimi dönüşümü | Tek para birimi (TRY) varsayımı |
| Outbox deseni, üstel geri çekilme, parçalı commit | Tek süreçte aşırı mühendislik; arc42 Bölüm 11'e "gelecek iş" olarak yazılır |
| LLM yanıt önbelleği | ADR-0014'te gerekçeli red; v1 kapsamı dışı |
| Gerçek zamanlı bildirim (e-posta, push) | Rapor dosya olarak üretilir, yeter |

### 10.3 Veri gerçekliği — tüm veri sentetiktir

Tasarım taslağı "üç farklı bankadan altı aylık gerçek ekstre" varsayıyordu.
**Gerçek durum: elde hiç ekstre dosyası yok.** Karar:

| Ne | Nasıl |
|---|---|
| Ekstre dosyaları | A0 aşamasındaki `ekstre_uret.py` üretir: iki CSV profili + bir PDF düzeni |
| Profiller arası farklar | Tarih biçimi (`14.03.2026` ↔ `2026-03-14`), ondalık ayracı (`,` ↔ `.`), sütun adları, borç/alacak işareti, referans numarası olan/olmayan — **Adapter kalıbının gerçek yükü buradan gelir** |
| Altın küme | Aynı üreteçten, 60 işlem, elle etiketli |
| Tekrarlanabilirlik | Sabit tohum; üreteç her çalıştığında aynı dosyaları verir, testler deterministik kalır |

**Bunun bedeli:** Üreteci de biz yazdığımız için ayrıştırıcı, *kendi ürettiğimiz*
biçimi okur — gerçek bir bankanın beklenmedik kenar durumları (birleşik hücre,
satır ortasında sayfa sonu, eksik sütun) sınanmaz. Doğruluk ölçümü de bundan
etkilenir (§7.2 uyarısı).

**Azaltma:** Üreteç bilinçli olarak "kötü huylu" satırlar da üretir — boş
açıklama, çok uzun açıklama, aynı gün aynı tutarda iki işlem, referans numarası
olmayan satırlar, taksit ekli açıklamalar. Böylece idempotentlik ve sözleşme
testleri gerçek dünyadaki zorlukların bir kısmını yine de görür.

Gerçek ekstre bulursanız sisteme eklemek bir dosya kopyalamak kadar kolaydır;
mimari zaten biçim bağımsızdır. Bu durum ADR-0005'in eksi maddesinde kayıtlı.

---

## 11. Riskler

| # | Risk | Etki | Önlem |
|---|---|---|---|
| **R1** | **Projeyi savunamama** — kod hızlı üretildiği için siz yetişemezsiniz | **En büyük risk.** Teslim olur, savunma olmaz | §9.1'deki "sizin yapmanız gereken" sütunu her gün yapılır. Gün 2'nin sonunda sözleşme testini kendi cümlelerinizle anlatabiliyor olmalısınız |
| R2 | **"Belgede var, kodda yok"** — dokümantasyon kodun önüne geçer | Ağır eleştiri (h1: Drift / Erosion) | Her ADR'ye "kanıt" satırı: hangi test/dosya. Her gün sonunda o günün ADR'leri yazılır, hepsi Gün 5'e bırakılmaz |
| R3 | **Sentetik veri gerçeği temsil etmiyor** | İster 4'ün ölçümü zayıf kalır | Sınır raporun başına ve ADR-0012'ye yazılır (§7.2); üreteç bilinçli olarak "kötü huylu" satırlar da üretir |
| R4 | Ollama kurulu değil veya model indirilemiyor | A5 ve A6 bloke olur | Gün 3'ten önce kontrol (§13.1); fixture modu varsayılan, çevrimdışı çalışır |
| R5 | PDF ayrıştırma kırılgan çıkar | A7b uzar, Gün 4 taşar | PDF düzenini biz üretiyoruz → denetimimizde; sıkışırsa tek sayfalık sade düzen |
| R6 | 5 gün yetmez | İsterlerden biri eksik kalır | Kırpma sırası önceden yazıldı (§9.4); A3/A5/A6 dokunulmaz; her günün sonunda çalışan bir şey var, yani en kötü durumda bile elde teslim edilebilir bir şey olur |
| R7 | Beş isterin hepsi yüzeysel kalır | Not düşer | Hoca ikisini yeterli görüyor; derinlik kırpılırken önce **belge uzunluğu** kırpılır, kanıt testleri değil |

---

## 12. Teslim paketi

```
README.md                          Projenin ne olduğu, kurulum, komutlar
PROJE-PLANI.md                     Bu belge
docs/
├── mimari.md                      arc42 özeti: bağlam, kısıtlar, çözüm stratejisi
├── adr/                           0001 … 0016 + README.md (indeks tablosu)
├── c4/                            workspace.dsl + generated/
├── gorunumler/                    4+1: 01-mantiksal, 02-gelistirme.puml, 03-surec,
│                                  04-fiziksel, 05-senaryolar.puml, 06-durum
├── kaliplar/                      11 kalıp fişi + kullanılmayanlar
├── kalite/                        Kalite senaryoları, trade-off tablosu
└── sozlukce.md                    İdempotentlik, doğal anahtar, altın küme, port...
evaluation/
└── siniflandirici-karsilastirma.md   Doğruluk raporu (üretilmiş, elle yazılmamış)
src/finans_ajani/                  Kaynak kod
tests/
├── sozlesme/                      ⭐ İster 1'in kanıtı
├── idempotentlik/                 ⭐ İster 3'ün kanıtı
├── gizlilik/                      ⭐ İster 4'ün kanıtı
├── mimari/                        ⭐ Bağımlılık yönünün kanıtı
├── birim/
└── uctan_uca/
```

### 12.1 İster → kanıt eşlemesi (TESLIM.md'nin özü)

| İster | Belge | Kod | Test |
|---|---|---|---|
| 1 | ADR-0003, C4 C3, Mantıksal görünüm | `uygulama/portlar/siniflandirici.py` | `tests/sozlesme/`, `tests/mimari/` |
| 2 | `docs/kaliplar/` (11 fiş + redler) | `altyapi/okuyucu/`, `alan/kurallar/`, `uygulama/komutlar/` | `tests/birim/` |
| 3 | ADR-0009, ADR-0011, Süreç görünümü | `uygulama/kullanim_durumlari/ekstreyi_ice_aktar.py` | `tests/idempotentlik/` |
| 4 | ADR-0010, ADR-0012, Kalite senaryoları | `altyapi/siniflandirici/maskeleyen.py`, `DogrulukDegerlendirici` | `tests/gizlilik/`, `evaluation/` |
| 5 | `docs/` tamamı | — | `adr_kontrol.py` (numara benzersizliği) |

---

## 13. Kararlar — hepsi verildi

| # | Karar | Sonucu |
|---|---|---|
| 1 | **Dil: Python 3.12** | `Protocol` ile port tanımı, kalıtımsız DIP; yol haritası bu varsayımla yazıldı |
| 2 | **Arayüz: yalnızca CLI** *(ADR-0020 ve ADR-0024 ile değişti: yalnızca web)* | Grafik arayüz kapsam dışı; katman ayrımı CLI ile daha net görünür |
| 3 | **Beş isterin beşi de yapılacak** | PDF kapsama girdi (İster 2 adıyla sayıyor); kırpma aşama değil derinlik üzerinden (§9.4) |
| 4 | **LLM: yerel model (Ollama)** | API ücreti yok → doğruluk ölçümü gerçek çağrılarla çalışır; `temperature=0` ile S7 kararlılığı yüksek; maskeleme yine zorunlu ve gerekçesi güçlendi (§7.1) |
| 5 | **Veri: tamamen sentetik** | A0 aşamasında ekstre üreteci yazılır; altın küme 60 işlem; sınır raporun başına yazılır (§7.2, §10.3) |
| 6 | **Önbellek v1 dışı** | ADR-0014'te gerekçeli red |
| 7 | **Süre: 5 gün** | Kapsam korundu, derinlik kısıldı; günlük plan §9.1, kırılma noktaları §9.2 |

### 13.1 Başlamadan önce tek bir teknik kontrol

```powershell
ollama --version
```

Kurulu değilse Gün 3'te `LlmSiniflandirici` gerçek bir modele bağlanamaz.
İki seçenek var ve ikisi de planı bozmaz:

- **Ollama kurun** (`ollama pull llama3.2` gibi küçük bir model yeter) — tercih edilen.
- **Kurmayın:** kayıtlı yanıt (fixture) modunda geliştiririz. İster 1 hiç zarar
  görmez; İster 4'ün doğruluk ölçümü "ikinci bir kural seti"yle yapılır ve bu
  sınır raporda yazılır.

Gün 1 ve Gün 2'nin hiçbir adımı Ollama'ya bağlı değildir — kontrolü Gün 3'e
kadar yapmanız yeterli.
