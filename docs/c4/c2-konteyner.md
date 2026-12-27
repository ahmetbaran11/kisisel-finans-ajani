# C2 — Konteyner diyagramı

Soru: **Sistem hangi dağıtılabilir parçalardan oluşuyor?**

C4'te "konteyner" ayrı çalıştırılabilen/dağıtılabilen bir birimdir —
Docker konteyneri demek değildir. Bu sistemde **tek süreç** ve birkaç
dosya var (web arayüzünün eklediği konteynerler:
[08-web.md](../gorunumler/08-web.md)); tek süreçte 10 kutu çizmek C4'ün tanımına aykırı olurdu
(adaptörler C3'e iner).

![C2 — Konteyner diyagramı](gorseller/c2-konteyner.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
graph TB
    kullanici["<b>Kullanıcı</b><br/><i>[Kişi]</i>"]

    subgraph sistem ["Kişisel Finans Otomasyon Ajanı"]
        web["<b>Web sunucusu</b><br/><i>[Konteyner: Python 3.12, tek süreç]</i><br/>İçe aktarma, sınıflandırma, bütçe raporu,<br/>klasör izleme — hepsi aynı süreçte"]
        db[("<b>finans.db</b><br/><i>[Konteyner: SQLite dosyası]</i><br/>İşlemler, ekstreler, komut günlüğü<br/><b>KİŞİ BAŞINA BİR TANE</b>")]
        klasor["<b>İzlenen klasör</b><br/><i>[Konteyner: Dosya sistemi]</i><br/>Gelen ekstreler (CSV, PDF)"]
        ayar["<b>Yapılandırma</b><br/><i>[Konteyner: JSON dosyaları]</i><br/>kurallar.json · markalar.json"]
    end

    llm["<b>Ollama</b><br/><i>[Dış sistem]</i><br/>localhost:11434"]

    kullanici -->|"kullanır<br/>[tarayıcı]"| web
    kullanici -->|"ekstre dosyası bırakır"| klasor
    web -->|"okur/yazar<br/>[SQL, tek dosya]"| db
    web -->|"yoklar<br/>[dosya sistemi, 1 sn]"| klasor
    web -->|"okur<br/>[JSON]"| ayar
    web -->|"maskelenmiş istem<br/>[HTTP/JSON]"| llm

    style web fill:#1168bd,stroke:#0b4884,color:#fff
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

## Kullanıcı başına bir veritabanı

Her web kullanıcısının **kendi** `finans.db` dosyası vardır. Diyagramdaki
tek silindir, kullanıcı sayısı kadar çoğalır. Ayrım bu çoğalmadan gelir:
bir kullanıcının bağlantısı diğerinin verisini göremez, çünkü o veri o
dosyada değildir ([ADR-0021](../adr/0021-kimlik-ve-kullanici-veritabani.md)).

Kural dosyaları **ortaktır** — kişisel veri değil, yapılandırmadır.
Bütçe limitleri ise kullanıcının kendi veritabanındadır.

## İzlenen klasör isteğe bağlıdır

`python web.py --izle KLASOR --kullanici AD` ile açılır; klasöre düşen
ekstre o kullanıcının hesabına yüklenir
([ADR-0024](../adr/0024-komut-satirinin-kaldirilmasi.md)).

## Yapılandırma neden ayrı konteyner?

`kurallar.json`, `markalar.json` ve `odeme-kurallari.json` **veri**, kod
değil. Yeni bir işyeri tanıtmak yeniden dağıtım gerektirmez. Kişiye özel
kurallar `kisisel-kurallar.json` dosyasındadır ve sürüm kontrolünün
dışındadır.
