# C2 — Konteyner diyagramı

Soru: **Sistem hangi dağıtılabilir parçalardan oluşuyor?**

C4'te "konteyner" ayrı çalıştırılabilen/dağıtılabilen bir birimdir —
Docker konteyneri demek değildir. Bu sistemde **tek süreç** ve birkaç
dosya var; tek süreçte 10 kutu çizmek C4'ün tanımına aykırı olurdu
(adaptörler C3'e iner).

![C2 — Konteyner diyagramı](gorseller/c2-konteyner.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
graph TB
    kullanici["<b>Kullanıcı</b><br/><i>[Kişi]</i>"]

    subgraph sistem ["Kişisel Finans Otomasyon Ajanı"]
        cli["<b>CLI uygulaması</b><br/><i>[Konteyner: Python 3.12, tek süreç]</i><br/>İçe aktarma, sınıflandırma, bütçe raporu,<br/>klasör izleme — hepsi aynı süreçte"]
        db[("<b>finans.db</b><br/><i>[Konteyner: SQLite dosyası]</i><br/>İşlemler, ekstreler, komut günlüğü<br/><b>PROFİL BAŞINA BİR TANE</b>")]
        klasor["<b>İzlenen klasör</b><br/><i>[Konteyner: Dosya sistemi]</i><br/>Gelen ekstreler (CSV, PDF)"]
        ayar["<b>Yapılandırma</b><br/><i>[Konteyner: JSON dosyaları]</i><br/>kurallar.json · butce.json<br/>profil.json (kişisel, git dışı)"]
    end

    llm["<b>Ollama</b><br/><i>[Dış sistem]</i><br/>localhost:11434"]

    kullanici -->|"komut verir<br/>[terminal]"| cli
    kullanici -->|"ekstre dosyası bırakır"| klasor
    cli -->|"okur/yazar<br/>[SQL, tek dosya]"| db
    cli -->|"yoklar<br/>[dosya sistemi, 1 sn]"| klasor
    cli -->|"okur<br/>[JSON]"| ayar
    cli -->|"maskelenmiş istem<br/>[HTTP/JSON]"| llm

    style cli fill:#1168bd,stroke:#0b4884,color:#fff
    style db fill:#1168bd,stroke:#0b4884,color:#fff
    style klasor fill:#1168bd,stroke:#0b4884,color:#fff
    style ayar fill:#1168bd,stroke:#0b4884,color:#fff
    style kullanici fill:#08427b,stroke:#052e56,color:#fff
    style llm fill:#999,stroke:#6b6b6b,color:#fff
```

</details>

## Neden tek süreç?

[ADR-0001](../adr/0001-mimari-stil.md): tek kullanıcı, yılda birkaç bin
işlem. Mikroservis bölünmesi bu iş yükü için bedelini çıkarmaz. Modüllerin
ayrılığı **dizin ve import kuralıyla** sağlanıyor, ağ ile değil — ve
`tests/mimari/` bu ayrımı her koşuda denetliyor.

## Profil başına bir veritabanı

Birden çok kişi izleniyorsa her profilin **kendi** `finans.db` dosyası
vardır (`veri/profiller/<ad>/`). Diyagramdaki tek silindir, profil
sayısı kadar çoğalır. İzolasyon bu çoğalmadan gelir: bir profilin
bağlantısı diğerinin verisini göremez, çünkü o veri o dosyada değildir
([ADR-0018](../adr/0018-profil-izolasyonu.md)).

Bütçe ve kural dosyaları **ortak kalır** — bunlar kişisel veri değil,
yapılandırmadır.

## Yapılandırma neden ayrı konteyner?

`kurallar.json` ve `butce.json` **veri**, kod değil. Yeni bir işyeri
tanıtmak ya da bütçe limitini değiştirmek yeniden dağıtım gerektirmez.
`profil.json` (kendi IBAN ve adınız) kişisel veri olduğu için sürüm
kontrolünün dışındadır.
