# Süreç görünümü — çalışırken ne oluyor?

## Senaryo: klasöre ekstre düşüyor, rapor çıkıyor

![Süreç görünümü — sıra diyagramı](gorseller/03-surec.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
sequenceDiagram
    actor K as Kullanıcı
    participant KL as İzlenen klasör
    participant IZ as KlasorIzleyici
    participant AJ as FinansAjani<br/>(Facade)
    participant IA as EkstreyiIceAktar
    participant SE as OkuyucuSecici
    participant AD as PdfEkstreOkuyucu
    participant DP as SqliteIslemDeposu
    participant SN as IslemleriSiniflandir
    participant ZN as Zincir
    participant MS as Maskeleyen
    participant LM as Ollama
    participant RP as ButceRaporuUret

    K->>KL: ekstre.pdf kopyalar
    loop her saniye
        IZ->>KL: boyutu yokla
    end
    Note over IZ: boyut 2 sn değişmedi<br/>→ DURULDU
    IZ->>AJ: dosya_hazir(olay)

    AJ->>IA: calistir(yol)
    IA->>SE: sec(yol)
    SE->>AD: tanir(yol)?
    AD-->>SE: evet
    IA->>AD: oku(yol)
    AD-->>IA: HamSatir akışı
    IA->>DP: grup_sayilari(anahtarlar)
    DP-->>IA: {anahtar: adet}
    Note over IA: ÇOK KÜMELİ FARK<br/>dosyada 2, veritabanında 1 → 1 ekle
    IA->>DP: ekle_toplu(yeni satırlar)
    IA-->>AJ: eklenen=33

    AJ->>SN: calistir()
    SN->>DP: siniflandirilmamislar()
    loop her işlem
        SN->>ZN: siniflandir(istek)
        ZN->>ZN: kural halkası
        alt kural karar verdi
            ZN-->>SN: MARKET, güven 0.95, kaynak=KURAL
        else kural devretti
            ZN->>MS: siniflandir(istek)
            MS->>MS: maskele + DENETLE
            Note over MS: denetim patlarsa<br/>LM HİÇ ÇAĞRILMAZ
            MS->>LM: maskelenmiş istem
            LM-->>MS: {"kategori": "...", "guven": ...}
            MS-->>ZN: sonuç, kaynak=LLM
        end
        SN->>DP: kategori_guncelle(...)
    end
    SN-->>AJ: özet

    AJ->>RP: calistir(donem)
    RP->>DP: donem_islemleri(baslangic, bitis)
    Note over RP: kendi hesabına transferler<br/>giderden ÇIKARILIR
    RP-->>AJ: DonemRaporu
    AJ-->>K: rapor
```

</details>

## Diyagramın söylediği

**Facade sıralar, yapmaz.** `FinansAjani` kutusundan çıkan üç ok var ve
üçü de farklı use-case'e gidiyor. Facade'ın kendisi ne dosya okuyor ne
SQL yazıyor. Silinirse üç adım da tek tek çalışmaya devam eder
([ADR-0011](../adr/0011-hat-ve-observer.md)).

**İzleyici ajanı tanımıyor.** `IZ → AJ` oku bir port üzerinden geçiyor
(`OlayDinleyicisi`). `tests/hat/` içindeki `test_izleyici_ajani_tanimaz`
izleyicinin kaynak kodunda `FinansAjani` kelimesinin geçmediğini
doğruluyor.

**Maskeleme modelden ÖNCE ve denetimli.** `MS → LM` okuna gelmeden önce
maskeleme ve denetim var; denetim patlarsa ok hiç çizilmez
([ADR-0010](../adr/0010-maskeleme.md)).

**Durulma gecikmesi bilinçlidir.** Yarım inmiş dosyayı okumak, hiç
okumamaktan kötüdür: eksik içe aktarma "tamamlandı" sayılır ve
idempotentlik katmanı bir daha denemez.

## Eşzamanlılık

Tek süreç, tek iş parçacığı, eşzamanlılık **yok**
([ADR-0009](../adr/0009-idempotentlik.md)). Veritabanı yazımları
transaction içinde; `UNIQUE` kısıtları son savunma hattı.
