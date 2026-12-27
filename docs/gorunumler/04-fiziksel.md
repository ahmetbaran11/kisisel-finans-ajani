# Fiziksel görünüm — hangi makinede koşuyor?

![Fiziksel görünüm — yerleşim diyagramı](gorseller/04-fiziksel.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
graph TB
    subgraph makine ["Kullanıcının bilgisayarı · Windows 11"]
        subgraph surec ["Python 3.12 süreci"]
            app["finans_ajani<br/><i>web, izleyici</i>"]
        end
        subgraph ollama_s ["Ollama servisi (isteğe bağlı)"]
            model["qwen2.5:7b<br/><i>GPU: RTX 4060</i>"]
        end
        subgraph fs ["Dosya sistemi"]
            db[("finans.db<br/><i>SQLite</i><br/>kişi başına bir tane")]
            gelen["--izle klasörü<br/><i>izlenen klasör</i>"]
            ayar["veri/*.json<br/><i>kurallar, markalar</i>"]
        end
    end

    app -->|"dosya G/Ç"| db
    app -->|"yoklama, 1 sn"| gelen
    app -->|"okur"| ayar
    app -->|"HTTP · 127.0.0.1:11434"| model

    style makine fill:#f5f5f5,stroke:#666
    style surec fill:#e3f2fd,stroke:#2196f3
    style ollama_s fill:#fff3e0,stroke:#ff9800
    style fs fill:#e8f5e9,stroke:#4caf50
```

</details>

## Dağıtım kararları

**Her şey tek makinede.** Sunucu, konteyner orkestrasyonu, bulut
hizmeti yok. Kişisel finans verisi kullanıcının diskinde kalır.

**Ollama ayrı bir süreçtir ama aynı makinede.** `127.0.0.1:11434`
dinler; dışarıdan erişilemez. Yine de maskeleme uygulanır
([ADR-0010](../adr/0010-maskeleme.md)): gizlilik sınırı ağ sınırı değil,
port sınırıdır.

**Ollama zorunlu değil.** Kapalıysa kural halkası tek başına
çalışır, tanınmayanlar model açılınca tamamlanır; `tests/ollama/` model inmemişse kendini atlar.

**Kullanıcılar diskte ayrı klasörlerde.** `veri/kullanicilar/` altında her
kullanıcının rastgele adlı bir klasörü ve kendi `finans.db` dosyası durur.
Bu klasör tamamen `.gitignore`'dadır: gerçek kişilerin banka verisi sürüm
kontrolüne girmez.

**Kurulum = dosya kopyalama.** Harici bağımlılık yok
([ADR-0002](../adr/0002-dil-ve-bagimlilik-denetimi.md)); Python 3.12
yeterli. Veritabanı tek dosya, yedekleme = kopyalama.

## Ölçülen ortam

| | |
|---|---|
| İşlemci | Intel i7-12650H |
| Bellek | 32 GB |
| GPU | NVIDIA RTX 4060 Laptop |
| Python | 3.12 |
| Test süresi | 1872 test ≈ 7 sn |
