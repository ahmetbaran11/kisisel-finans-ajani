# C3 — Bileşen diyagramı (CLI konteynerinin içi)

Soru: **Süreç içinde hangi bileşenler var ve bağımlılık hangi yöne akıyor?**

Bu diyagram İster 1'in **görsel kanıtıdır**. Dikkat edilecek tek şey ok
yönüdür: use-case kutularından altyapı kutularına **doğrudan ok yoktur**.
Oklar use-case'ten *porta*, adaptörden *porta* gider.

![C3 — Bileşen diyagramı](gorseller/c3-bilesen.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
graph TB
    subgraph arayuz ["arayuz/ — sunum"]
        cli["CLI<br/><i>ana.py</i>"]
        izleyici["KlasorIzleyici<br/><i>Observer öznesi</i>"]
    end

    subgraph uygulama ["uygulama/ — use-case ve portlar"]
        ajan["FinansAjani<br/><i>Facade</i>"]
        ua["EkstreyiIceAktar"]
        us["IslemleriSiniflandir"]
        ur["ButceRaporuUret"]
        uk["KomutGecmisi"]

        pOku(["«port»<br/>EkstreOkuyucu"])
        pSin(["«port»<br/>Siniflandirici"])
        pDep(["«port»<br/>IslemDeposu"])
        pMas(["«port»<br/>Maskeleyici"])
        pLlm(["«port»<br/>LlmIstemcisi"])
        pSaat(["«port»<br/>Saat"])
    end

    subgraph alan ["alan/ — saf iş kuralları"]
        varlik["Islem · Ekstre<br/>Para · KategoriKodu"]
        belirtim["Belirtim<br/><i>Specification</i>"]
        butce["ButceKalemi · Donem"]
    end

    subgraph altyapi ["altyapi/ — gerçeklemeler"]
        aCsv["VakifCsvOkuyucu<br/>IsCsvOkuyucu"]
        aPdf["PdfEkstreOkuyucu"]
        aKural["KuralTabanliSiniflandirici"]
        aLlm["LlmSiniflandirici"]
        aMask["MaskeleyenSiniflandirici<br/><i>Decorator</i>"]
        aZincir["SiniflandiriciZinciri<br/><i>Chain of Responsibility</i>"]
        aDepo["SqliteIslemDeposu"]
        aOllama["OllamaIstemcisi"]
        aSaat["SistemSaati"]
    end

    kok["kurulum/konteyner.py<br/><b>Bileşim kökü</b><br/><i>her şeyi tanıyan tek yer</i>"]

    cli --> ajan
    izleyici -.->|"bildirir"| ajan
    ajan --> ua
    ajan --> us
    ajan --> ur

    ua --> pOku
    ua --> pDep
    ua --> pSaat
    us --> pSin
    us --> pDep
    ur --> pDep
    uk --> pDep

    ua --> varlik
    ur --> butce
    us --> varlik
    butce --> belirtim

    aCsv -.->|"gerçekler"| pOku
    aPdf -.->|"gerçekler"| pOku
    aKural -.->|"gerçekler"| pSin
    aLlm -.->|"gerçekler"| pSin
    aMask -.->|"gerçekler"| pSin
    aZincir -.->|"gerçekler"| pSin
    aDepo -.->|"gerçekler"| pDep
    aMask --> pMas
    aLlm --> pLlm
    aOllama -.->|"gerçekler"| pLlm
    aSaat -.->|"gerçekler"| pSaat
    aKural --> belirtim

    kok -.->|"bağlar"| aZincir
    kok -.->|"bağlar"| aDepo
    kok -.->|"bağlar"| ajan

    style pOku fill:#f5deb3,stroke:#8b7355
    style pSin fill:#f5deb3,stroke:#8b7355
    style pDep fill:#f5deb3,stroke:#8b7355
    style pMas fill:#f5deb3,stroke:#8b7355
    style pLlm fill:#f5deb3,stroke:#8b7355
    style pSaat fill:#f5deb3,stroke:#8b7355
    style kok fill:#ffe4b5,stroke:#cd853f
    style alan fill:#e8f5e9,stroke:#4caf50
    style uygulama fill:#e3f2fd,stroke:#2196f3
    style altyapi fill:#fce4ec,stroke:#e91e63
    style arayuz fill:#f3e5f5,stroke:#9c27b0
```

</details>

## Diyagramın söylediği

**Bütün oklar içe akıyor.** `altyapi/` kutularından çıkan oklar portlara
gidiyor (kesikli = "gerçekler"), portlardan altyapıya hiç ok yok. Bu,
Bağımlılığı Tersine Çevirme ilkesinin resmidir.

**`IslemleriSiniflandir` dört farklı gerçeklemeyle çalışabilir** ve
hiçbirini tanımaz. Sınıfın kaynağında "kural" ve "LLM" kelimeleri
geçmiyor.

**Bileşim kökü tek istisnadır.** `kurulum/` her şeyi tanır, çünkü işi
bağlamaktır. `tests/mimari/test_bagimlilik_yonu.py` bu istisnayı açıkça
tanımlar ve başka hiçbir modüle izin vermez.

**`MaskeleyenSiniflandirici` hem port gerçekler hem port kullanır** —
Decorator'ın imzası budur. Zincirde yalnızca LLM halkasını sarar, zincirin
tamamını değil ([ADR-0010](../adr/0010-maskeleme.md)).
