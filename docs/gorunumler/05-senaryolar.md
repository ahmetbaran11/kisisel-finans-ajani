# +1 Senaryolar görünümü

Bu belge çekirdeğin senaryolarını anlatır. Kayıt, giriş, ekstre yükleme ve
maaş girişi için: [08-web.md](08-web.md).

## Kullanım durumu diyagramı

![Senaryolar — kullanım durumu diyagramı](gorseller/05-senaryolar.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
graph LR
    K((Kullanıcı))

    U1["Ekstre içe aktar"]
    U2["İşlemleri sınıflandır"]
    U3["Kategori düzelt"]
    U4["Düzeltmeyi geri al"]
    U5["Dönem raporu al"]
    U6["Bütçe durumunu gör"]
    U7["Klasörü izle"]
    U8["Doğruluk ölç"]

    S((Ollama))

    K --- U1
    K --- U2
    K --- U3
    K --- U4
    K --- U5
    K --- U6
    K --- U7
    K --- U8

    U2 -.->|"«extend»<br/>yalnızca hibrit/llm diziliminde"| S
    U7 -.->|"«include»"| U1
    U7 -.->|"«include»"| U2
    U5 -.->|"«include»"| U6
    U4 -.->|"«extend»<br/>düzeltme varsa"| U3

    style K fill:#08427b,color:#fff
    style S fill:#999,color:#fff
```

</details>

> PlantUML karşılığı: `docs/c4/bilesen.puml` ile aynı dizinde değil;
> Mermaid'de «include»/«extend» yalnızca etiketle taklit edilebiliyor
> ([ADR-0015](../adr/0015-diyagram-araclari.md)).

---

## Senaryo 1 — "Aynı ekstreyi yanlışlıkla iki kez indirdim"

**Aktör:** Kullanıcı · **Ön koşul:** Mart ekstresi zaten içe aktarılmış

| # | Adım | Sistem ne yapar |
|---|---|---|
| 1 | Kullanıcı `vakif_2026_03.csv` dosyasını tekrar klasöre kopyalar | İzleyici dosyayı görür, 2 sn durulma bekler |
| 2 | İzleyici `dosya_hazir` duyurur | Facade içe aktarmayı çağırır |
| 3 | İçe aktarma dosyanın SHA-256 özetini hesaplar | **Seviye 1** eşleşir: bu dosya daha önce işlenmiş |
| 4 | — | Durum `ATLANDI`, veritabanına dokunulmaz |
| 5 | Facade `eklenen == 0` görür | Sınıflandırma ve rapor **çalıştırılmaz** |

**Sonuç:** 0 yeni kayıt, 0 LLM çağrısı. İdempotentliğin görünür kazancı.

**Varyant — dosya adı farklı (`vakif_2026_03 (1).csv`):** Seviye 1 yine
eşleşir, çünkü anahtar addan değil **içerikten** üretilir.

---

## Senaryo 2 — "Ocak-Mart ekstresi indirdim, Mart zaten vardı"

**Ön koşul:** Mart'ın 47 işlemi veritabanında

| # | Adım | Sistem ne yapar |
|---|---|---|
| 1 | `vakif_2026_02_03.csv` (79 satır) gelir | Seviye 1 eşleşmez: yeni dosya |
| 2 | Her satır için doğal anahtar üretilir | Normalize açıklama + tarih + tutar + yön |
| 3 | Veritabanına "bu gruplardan kaç tane var?" sorulur | **Çok kümeli fark** |
| 4 | Mart satırları: dosyada 1, veritabanında 1 → eklenmez | 47 satır atlanır |
| 5 | Şubat satırları: dosyada 1, veritabanında 0 → eklenir | 32 satır eklenir |
| 6 | Dönem toplamı mutabakatı yapılır | Tutuyor → `TAMAMLANDI` |

**Sonuç:** okunan 79, eklenen 32, atlanan 47. Mükerrer kayıt yok, veri
kaybı yok.

**Kritik varyant — iki gerçek kahve:** 16.03'te aynı kafede aynı tutarda
iki harcama varsa, ikisinin de doğal anahtarı aynıdır ama **ordinal**
farklıdır (1 ve 2). Dosyada 2, veritabanında 0 → **ikisi de eklenir**.
"Aynı görünen satırları birleştir" yaklaşımı burada veri kaybettirirdi.

---

## Senaryo 3 — "Sınıflandırıcı yanlış kategori verdi"

| # | Adım | Sistem ne yapar |
|---|---|---|
| 1 | İşlemler sayfasında `EGLENCE` altında olmaması gereken bir satır görülür | — |
| 2 | Satırın kategorisini listeden `EGITIM` yapar | `KategoriDuzelt` komutu oluşturulur |
| 3 | — | Eski kategori günlüğe yazılır, yeni kategori uygulanır, `kategori_kaynagi = ELLE` |
| 4 | Kullanıcı fikir değiştirir: **Geri al** | Günlükten son komut okunur, eski kategori geri yazılır |

**Neden diskte günlük?** Bellekteki komut yığını sunucu yeniden
başlatıldığında kaybolurdu
([ADR-0008](../adr/0008-command.md)).

**Neden `ELLE` damgası?** Yeniden sınıflandırma kullanıcı kararını
ezmemeli. Makine kararı ile insan kararı ayırt edilebilir olmalı.
