# Durum diyagramları

Hoca h4/h5'te **iki tür** durum diyagramı öğretiyor: davranışsal durum
makinesi (nesne hangi hâllerden geçer) ve protokol durum makinesi (hangi
metot çağrısına ne zaman izin var). İkisi de burada.

---

## 1. Davranışsal — `Ekstre` işleme durumu

![Ekstre işleme durumu](gorseller/06-durum-1.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
stateDiagram-v2
    [*] --> Beklemede: dosya klasöre düştü

    Beklemede --> Isleniyor: içe aktarma başladı
    Isleniyor --> Tamamlandi: bütün satırlar yazıldı
    Isleniyor --> Karantina: dosya okunamadı
    Isleniyor --> MutabakatGerekli: dönem toplamı tutmadı

    Tamamlandi --> Tamamlandi: isle() — SESSİZCE YUTULUR
    Karantina --> Isleniyor: kullanıcı yeniden dener
    MutabakatGerekli --> Isleniyor: kullanıcı onaylar

    Isleniyor --> Beklemede: çökme + bayatlık eşiği (10 dk)

    Tamamlandi --> [*]

    note right of Tamamlandi
        İdempotentliğin nesne
        yönelimli ifadesi:
        tamamlanmış ekstre
        yeniden işlenmez.
    end note

    note right of MutabakatGerekli
        Satır SİLİNMEZ.
        Fark kullanıcıya bildirilir
        (ölçülen örnek: −782,13 TL).
    end note
```

</details>

### `Tamamlandi.isle()` neden hiçbir şey yapmaz?

Bu, **State kalıbının** kanıtıdır. Her durum kendi `isle()` davranışını
taşır; `Tamamlandi` durumundaki bir ekstre için `isle()` çağrısı sessizce
yutulur. Alternatif, çağıran tarafta `if ekstre.durum == TAMAMLANDI:
return` kontrolü serpiştirmekti — o kontrol bir yerde unutulurdu.

### Bayatlık eşiği neden var?

Süreç `ISLENIYOR` durumundayken çökerse, ekstre sonsuza kadar o durumda
kalırdı ve bir daha hiç işlenemezdi. 10 dakikadan eski bir `ISLENIYOR`
kaydı bayat sayılır ve yeniden denenebilir. `ISLENIYOR` durumu ayrı bir
transaction'da yazılır ki çökme anında diskte görünür olsun.

---

## 2. Davranışsal — `Islem` yaşam döngüsü

![Islem yaşam döngüsü](gorseller/06-durum-2.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
stateDiagram-v2
    [*] --> IceAktarildi: ekstreden okundu

    IceAktarildi --> Siniflandirildi: kural veya LLM karar verdi
    IceAktarildi --> IceAktarildi: hiçbir halka karar veremedi

    Siniflandirildi --> ElleDuzeltildi: kullanıcı düzeltti
    ElleDuzeltildi --> Siniflandirildi: geri alındı
    ElleDuzeltildi --> ElleDuzeltildi: yeniden düzeltildi

    Siniflandirildi --> Siniflandirildi: yeniden sınıflandırma
    ElleDuzeltildi --> ElleDuzeltildi: yeniden sınıflandırma EZMEZ

    note right of ElleDuzeltildi
        kategori_kaynagi = ELLE
        Makine kararı insan
        kararını ezmez.
    end note

    note left of IceAktarildi
        Kategorisi olmayan işlem
        raporda AYRI gösterilir,
        DIGER'e karıştırılmaz.
    end note
```

</details>

---

## 3. Protokol durumu — `KomutGecmisi`

Davranışsal diyagramdan farkı: nesnenin *hâlleri* değil, **hangi çağrıya
ne zaman izin verildiği** anlatılır.

![KomutGecmisi protokol durumu](gorseller/06-durum-3.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
stateDiagram-v2
    [*] --> Bos

    Bos --> GeriAlinabilir: yap(komut)
    Bos --> Bos: geri_al() — HATA
    Bos --> Bos: yinele() — HATA

    GeriAlinabilir --> HerIkisi: geri_al()
    GeriAlinabilir --> GeriAlinabilir: yap(komut)

    HerIkisi --> HerIkisi: geri_al() / yinele()
    HerIkisi --> GeriAlinabilir: yap(komut) — YİNELEME DALI KESİLİR

    note right of HerIkisi
        Hem geri alınacak hem
        yinelenecek komut var.
    end note

    note left of GeriAlinabilir
        Yeni bir düzeltme yapılınca
        yineleme dalı kesilir —
        metin düzenleyicilerin
        standart davranışı.
    end note
```

</details>

### Bu diyagram neden Command kalıbının kanıtı?

Geri alma, "eski değeri bir yere yazayım" ile de yapılabilirdi. Komut
nesnesi olarak modellemenin kazancı, **protokolün kendisinin test
edilebilir olması**: boş yığında `geri_al()` çağrısının hata vermesi,
düzeltme sonrası tam bir kez geçerli olması, yeni komutun yineleme
dalını kesmesi — hepsi `GecmisDurumu` üzerinden sorulabiliyor.

Geçmiş **bellekte değil diskte** (`komut_gunlugu` tablosu): sunucu
yeniden başlatılsa da son düzeltme geri alınabilir.

## Kanıt

| Diyagram | Kod | Test |
|---|---|---|
| Ekstre durumu | `alan/varliklar/ekstre_durumu.py` | `tests/birim/test_ekstre_durumu.py` |
| Islem yaşam döngüsü | `alan/varliklar/islem.py` | `tests/birim/test_komutlar.py` |
| KomutGecmisi protokolü | `uygulama/komutlar/gecmis.py` | `tests/birim/test_komutlar.py` |
