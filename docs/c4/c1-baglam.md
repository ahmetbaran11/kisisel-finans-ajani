# C1 — Sistem bağlam diyagramı

Soru: **Finans Ajanı kiminle konuşuyor?**

![C1 — Sistem bağlam diyagramı](gorseller/c1-baglam.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
graph TB
    kullanici["<b>Kullanıcı</b><br/><i>[Kişi]</i><br/>Harcamalarını izlemek isteyen<br/>banka müşterisi"]

    subgraph sinir [" "]
        ajan["<b>Kişisel Finans Otomasyon Ajanı</b><br/><i>[Yazılım Sistemi]</i><br/>Banka ekstrelerini okur, harcamaları<br/>sınıflandırır, bütçeye göre raporlar"]
    end

    banka["<b>Banka</b><br/><i>[Dış sistem — insan aracılı]</i><br/>Ekstre dosyası üretir<br/>(CSV, PDF)"]
    llm["<b>Yerel LLM servisi</b><br/><i>[Dış sistem]</i><br/>Ollama · localhost:11434<br/>Kural tanımayan açıklamaları sınıflandırır"]

    kullanici -->|"Ekstreyi klasöre indirir;<br/>rapor ister, kategori düzeltir"| ajan
    banka -.->|"Kullanıcı indirir<br/>(otomatik bağlantı YOK)"| kullanici
    ajan -->|"MASKELENMİŞ açıklama gönderir<br/>HTTP/JSON"| llm

    style ajan fill:#1168bd,stroke:#0b4884,color:#fff
    style kullanici fill:#08427b,stroke:#052e56,color:#fff
    style banka fill:#999,stroke:#6b6b6b,color:#fff
    style llm fill:#999,stroke:#6b6b6b,color:#fff
    style sinir fill:none,stroke:none
```

</details>

## Okunması gereken üç şey

**Bankaya giden ok yok.** Sistem bankaya bağlanmaz, internet bankacılığı
kimlik bilgisi istemez, hesap sorgulamaz. Dosyayı kullanıcı indirir ve
izlenen klasöre koyar. Bu bir eksiklik değil, bilinçli bir sınır: kimlik
bilgisi tutmayan bir sistem onu sızdıramaz.

**LLM'e giden okta "MASKELENMİŞ" yazıyor.** IBAN, ad-soyad, telefon ve
TCKN modele ulaşmadan silinir ([ADR-0010](../adr/0010-maskeleme.md)).
Model yerelde koşsa bile maskeleme uygulanır: sınır ağ sınırı değil,
port sınırıdır.

**LLM kesikli bir oktur, zorunlu değil.** `--dizilim kural` ile sistem
LLM'siz tam olarak çalışır.
