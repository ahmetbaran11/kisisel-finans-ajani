# Mantıksal görünüm — hangi kavramlar var?

Alan modelinin çekirdeği. Kodun tamamı değil, **kavram haritası**
([ADR-0016](../adr/0016-c4-kod-duzeyi.md): kod düzeyi diyagramı
modellenmiyor, çünkü elle bakımı erozyona uğrar).

![Mantıksal görünüm — sınıf diyagramı](gorseller/01-mantiksal.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
classDiagram
    class Islem {
        +str islem_anahtari
        +str grup_anahtari
        +int ordinal
        +date tarih
        +str aciklama
        +Para tutar
        +IslemYonu yon
        +KategoriKodu kategori
        +GuvenSkoru guven
        +str kategori_kaynagi
        +tutar_kurus() int
        +isaretli_kurus() int
        +kategorilendir() Islem
    }

    class Para {
        +int kurus
        +str birim
        +metinden(str) Para
    }

    class KategoriKodu {
        <<enumeration>>
        MARKET, ULASIM, FATURA
        EGLENCE, SAGLIK, GIYIM
        EGITIM, YEMEK, KANTIN
        KIRA, TAKSIT, GELIR
        TRANSFER, DIGER
    }

    class IslemYonu {
        <<enumeration>>
        BORC
        ALACAK
        +giderdir() bool
    }

    class GuvenSkoru {
        +float deger
        +yok() GuvenSkoru
        +kesin() GuvenSkoru
    }

    class Ekstre {
        +str icerik_ozeti
        +str dosya_adi
        +Durum durum
        +date donem_baslangic
        +date donem_bitis
    }

    class Belirtim {
        <<abstract>>
        +saglar(aday) bool
        +metin() str
        +__and__() Ve
        +__or__() Veya
        +__invert__() Degil
    }

    class ButceKalemi {
        +str ad
        +Belirtim kapsam
        +Para limit
        +DonemTuru tur
        +kapsiyor_mu(Islem) bool
    }

    class Donem {
        +date baslangic
        +date bitis
        +str etiket
        +ay(yil, ay) Donem
        +icerir(date) bool
    }

    class ButceDurumu {
        +Para harcanan
        +oran() float
        +seviye() ButceSeviyesi
        +asildi_mi() bool
    }

    Islem "1" *-- "1" Para : tutar
    Islem "1" --> "1" IslemYonu
    Islem "1" --> "0..1" KategoriKodu
    Islem "1" --> "0..1" GuvenSkoru
    Ekstre "1" --> "*" Islem : üretir
    ButceKalemi "1" *-- "1" Belirtim : kapsam
    ButceKalemi "1" *-- "1" Para : limit
    ButceDurumu "1" --> "1" ButceKalemi
    ButceDurumu "1" --> "1" Donem
    Belirtim <|-- Ve
    Belirtim <|-- Veya
    Belirtim <|-- Degil
    Belirtim <|-- KategoriEsittir
    Belirtim <|-- AciklamaIcerir
    Belirtim <|-- AciklamaKesikIcerir
    Belirtim <|-- KendiHesabina
```

</details>

## Üç tasarım kararı bu diyagramda görünüyor

**`Para` daima pozitiftir; yön ayrı alandadır.** İşaretli tutar ile yön
alanını birlikte tutmak iki ayrı doğruluk kaynağı yaratır ve bütçe
toplamlarını sessizce bozar. Gider/gelir ayrımını `IslemYonu` taşır,
hesaplama anında `isaretli_kurus` üretilir.

**`KategoriKodu` kapalı bir sözlüktür.** LLM'in uydurduğu kategori tip
düzeyinde imkânsızdır ([ADR-0003](../adr/0003-siniflandirici-portu.md)).

**`Belirtim` hem sınıflandırmada hem bütçede kullanılır.** `Ve`/`Veya`/
`Degil` birleştiricileri iki alan için yeniden yazılmaz
([ADR-0007](../adr/0007-specification.md)). Bedeli de var: yapraklar
ördek tiplidir ve zorunlu bir alan eksikse sessiz kalmamaları için
açıkça hata atmaları gerekti.

**`Islem` değişmezdir (frozen).** `kategorilendir()` yeni bir nesne
döndürür. Varlık kimliği `islem_anahtari`dir; alanları değişse bile
aynı işlemdir.
