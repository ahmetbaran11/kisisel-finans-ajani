# Geliştirme görünümü — kod nasıl bölünmüş?

```
src/finans_ajani/
├── alan/                 SAF iş kuralları. Hiçbir şeyi import etmez.
│   ├── deger_nesneleri/  Para, KategoriKodu, GuvenSkoru, IslemYonu,
│   │                     normalizasyon, dogal_anahtar
│   ├── varliklar/        Islem, Ekstre, EkstreDurumu (State)
│   ├── kurallar/         Belirtim (Specification + Composite)
│   └── butce/            ButceKalemi, Donem
│
├── uygulama/             Use-case'ler ve PORTLAR. alan/ dışında bir şey
│   ├── portlar/          bilmez.
│   │                     EkstreOkuyucu · Siniflandirici · IslemDeposu
│   │                     Maskeleyici · LlmIstemcisi · Saat · Izleyici
│   ├── kullanim_durumlari/  EkstreyiIceAktar · IslemleriSiniflandir
│   │                        ButceRaporuUret
│   ├── komutlar/         Komut, KomutGecmisi (Command)
│   └── ajan.py           FinansAjani (Facade)
│
├── altyapi/              Portların gerçeklemeleri. uygulama/ ve alan/
│   ├── okuyucu/          tanır; tersi YASAK.
│   ├── siniflandirici/
│   ├── depo/
│   ├── gizlilik/
│   ├── kimlik/           scrypt parola özeti
│   └── llm/
│
├── arayuz/               Web ve dosya izleyici.
│   ├── web/              WSGI uygulaması, canlı yayın, statik/ ön yüz
│   └── izleyici/
│
└── kurulum/              BİLEŞİM KÖKÜ — tek istisna, her şeyi tanır.
```

## Bağımlılık kuralı ve nasıl zorlandığı

![Geliştirme görünümü — katman bağımlılıkları](gorseller/02-gelistirme.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
graph LR
    arayuz --> uygulama
    altyapi --> uygulama
    altyapi --> alan
    uygulama --> alan
    kurulum -.->|"TEK İSTİSNA"| arayuz
    kurulum -.-> altyapi
    kurulum -.-> uygulama
    kurulum -.-> alan

    style alan fill:#e8f5e9,stroke:#4caf50
    style uygulama fill:#e3f2fd,stroke:#2196f3
    style altyapi fill:#fce4ec,stroke:#e91e63
    style arayuz fill:#f3e5f5,stroke:#9c27b0
    style kurulum fill:#ffe4b5,stroke:#cd853f
```

</details>

Kural **yorum satırı değil**: `tests/mimari/test_bagimlilik_yonu.py` her
modülün `import` ifadelerini AST ile okur ve izin tablosuyla
karşılaştırır.

Bu test iki gerçek ihlal yakaladı:

| Ne zaman | İhlal | Çözüm |
|---|---|---|
| Gün 2 | CLI → `altyapi.siniflandirici.kural_tabanli` | Kural dökümü bileşim köküne taşındı |
| Gün 3 | CLI → `altyapi.llm.ollama_istemcisi` | `VARSAYILAN_MODEL` bileşim kökünden yeniden dışa verildi |

İkisi de "küçük bir import" gibi görünüyordu. Testin değeri burada. (CLI sonradan kaldırıldı:
[ADR-0024](../adr/0024-komut-satirinin-kaldirilmasi.md); kural web için de geçerli.)

## Test ağacı — her ister için ayrı klasör

```
tests/
├── mimari/          bağımlılık kuralını zorlar            (İster 1)
├── sozlesme/        İKİ gerçekleme AYNI testten geçer     (İster 1)
├── birim/           değer nesneleri, okuyucular, kurallar (İster 2)
├── idempotentlik/   "aynı ekstre iki kez işlenmez"        (İster 3)
├── hat/             Observer ve Facade ayrı kalıyor mu    (İster 3)
├── gizlilik/        maskelenmemiş veri modele ulaşmaz     (İster 4)
├── butce/           bütçe kuralları ve raporun dürüstlüğü (İster 2/4)
├── dogruluk/        ölçüm hattının kendisi                (İster 4)
├── belgeler/        belge ↔ kod tutarlılığı               (İster 5)
└── ollama/          gerçek modelle isteğe bağlı koşu
```
