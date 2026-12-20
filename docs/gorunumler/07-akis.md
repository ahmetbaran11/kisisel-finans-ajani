# Akış diyagramı — ana senaryo adım adım

Sıra diyagramı (03) **kimin kimi çağırdığını** gösterir. Akış diyagramı
aynı senaryoyu başka bir soruyla anlatır: **hangi kararlar veriliyor ve
hangi koşulda hangi dala gidiliyor?** İkisi birbirinin yerine geçmez;
sıra diyagramında karar kutusu yoktur, akış diyagramında kim-kime oku
yoktur.

Burada çizilen senaryo projenin ana senaryosudur: *klasöre bir ekstre
düşer, rapor çıkar.*

---

## 1. İçe aktarma akışı

Buradaki her elmas, koddaki gerçek bir `if`e karşılık gelir; kaynağı
[`ekstreyi_ice_aktar.py`](../../src/finans_ajani/uygulama/kullanim_durumlari/ekstreyi_ice_aktar.py).

![İçe aktarma akış diyagramı](gorseller/07-akis-1.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
flowchart TD
    basla(["Klasöre dosya düştü"]) --> ozet[/"SHA-256 özeti al"/]
    ozet --> gorulduMu{"Bu özet<br/>daha önce<br/>görüldü mü?"}

    gorulduMu -- "hayır" --> oku
    gorulduMu -- "evet" --> durum{"Kayıtlı durum<br/>ne diyor?<br/><i>(State kalıbı)</i>"}

    durum -- "TAMAMLANDI<br/>→ ATLA" --> atlandi(["ATLANDI<br/>hiçbir şey yazılmaz"])
    durum -- "KARANTINA / MUTABAKAT<br/>→ ELLE_MUDAHALE" --> elle(["Kullanıcı kararı<br/>beklenir (--zorla)"])
    durum -- "BASLAT / KURTAR" --> oku

    oku[/"Biçimi tanı, dosyayı oku<br/><i>(Adapter + OkuyucuSecici)</i>"/]
    oku --> okunduMu{"Okunabildi<br/>ve satır<br/>var mı?"}
    okunduMu -- "hayır" --> karantina(["KARANTINA<br/>sebep kaydedilir"])

    okunduMu -- "evet" --> seviye2["Seviye 2: banka referans<br/>numarası bilinenlerde mi?<br/>eşleşenler elenir"]
    seviye2 --> seviye3["Seviye 3: doğal anahtar + ordinal<br/>aynı gün/tutar/açıklama kaç kez<br/>var, kaçı zaten kayıtlı?"]
    seviye3 --> yaz[("Kalan satırlar<br/>veritabanına yazılır")]

    yaz --> toplam{"Dönem toplamı<br/>ekstreyle<br/>tutuyor mu?"}
    toplam -- "evet" --> tamam(["TAMAMLANDI"])
    toplam -- "hayır" --> mutabakat(["MUTABAKAT_GEREKLI<br/>fark kullanıcıya bildirilir<br/>satır SİLİNMEZ"])

    style atlandi fill:#e8e8e8,stroke:#888
    style karantina fill:#fdf2ef,stroke:#c0502e
    style mutabakat fill:#fdf2ef,stroke:#c0502e
    style tamam fill:#eef8f1,stroke:#2f8f54
    style elle fill:#fff6e5,stroke:#c08a2e
```

</details>

### Nasıl okunur?

**Üç elmas, üç idempotentlik seviyesi.** Aynı dosyayı iki kez
yüklerseniz ilk elmas sizi `ATLANDI`ya çıkarır — dosya hiç açılmaz bile.
Dosya farklı ama **içindeki satırlar** aynıysa (bankadan aynı dönem
yeniden indirildi) ikinci ve üçüncü elmas onları eler. Üç seviye de ayrı
soru sorar, biri diğerinin yerini tutmaz.

**Hiçbir dal "sessizce sil" demiyor.** Kötü giden her yol ya kullanıcıya
sorar (`MUTABAKAT_GEREKLI`, `ELLE_MUDAHALE`) ya da sebebini yazar
(`KARANTINA`). Veri kaybı kararı programın değil, kullanıcınındır.

---

## 2. Sınıflandırma akışı

Kaynağı [`zincir.py`](../../src/finans_ajani/altyapi/siniflandirici/zincir.py)
ve [`maskeleyen.py`](../../src/finans_ajani/altyapi/siniflandirici/maskeleyen.py).

![Sınıflandırma akış diyagramı](gorseller/07-akis-2.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
flowchart TD
    basla(["Kategorisi olmayan<br/>bir işlem"]) --> halka["Zincirin sıradaki halkasını çağır"]

    halka --> patladiMi{"Halka hata<br/>attı mı?"}
    patladiMi -- "evet" --> yut["Hata gerekçeye yazılır,<br/>halka atlanır"]
    yut --> kaldiMi

    patladiMi -- "hayır" --> karar{"Karar verdi<br/><b>ve</b> güven ≥ 0,5<br/>mi?"}
    karar -- "evet" --> kabul(["Kategori yazılır<br/>KAYNAK = o halka"])
    karar -- "hayır" --> kaldiMi{"Başka halka<br/>kaldı mı?"}

    kaldiMi -- "evet" --> halka
    kaldiMi -- "hayır" --> varsayilan(["Kategori yazılmaz<br/>KAYNAK = VARSAYILAN<br/><i>'karar veremedim'</i>"])

    style kabul fill:#eef8f1,stroke:#2f8f54
    style varsayilan fill:#e8e8e8,stroke:#888
```

</details>

### LLM halkasının içi — maskeleme burada durur

![LLM halkası ve fail-closed maskeleme](gorseller/07-akis-3.svg)

<details>
<summary>Diyagramın Mermaid kaynağı</summary>

```mermaid
flowchart TD
    gir(["LLM halkası çağrıldı"]) --> maskele["Açıklamayı maskele<br/><i>(Decorator)</i><br/>IBAN, TCKN, kart, telefon,<br/>e-posta, uzun sayı"]

    maskele --> oldiMu{"Maskeleme<br/>başarılı mı?"}
    oldiMu -- "hayır" --> kapali(["MaskelemeHatasi<br/><b>MODEL HİÇ ÇAĞRILMAZ</b><br/>zincir bir sonraki halkaya geçer"])

    oldiMu -- "evet" --> gonder["Maskelenmiş metin<br/>Ollama'ya gider<br/>HTTP/JSON · localhost"]
    gonder --> yanit{"Geçerli yanıt<br/>geldi mi?"}
    yanit -- "hayır" --> hata(["SiniflandirmaHatasi<br/>zincir halkayı atlar"])
    yanit -- "evet" --> dogrula{"Kategori<br/>sözlükte<br/>var mı?"}
    dogrula -- "hayır" --> hata
    dogrula -- "evet" --> don(["Kategori + güven<br/>zincire döner"])

    style kapali fill:#fdf2ef,stroke:#c0502e
    style hata fill:#fdf2ef,stroke:#c0502e
    style don fill:#eef8f1,stroke:#2f8f54
```

</details>

### Nasıl okunur?

**Maskeleme bir kapıdır, bir filtre değil.** Soldaki "hayır" dalına
dikkat: maskeleme patlarsa program modeli çağırmayı *denemez*. Varsayılan
davranış "yine de gönder" değil, "gönderme"dir — fail-closed. Bu, tek
bir satırın yerinden kaynaklanır: `self._ic.siniflandir` çağrısı
`maskele` çağrısının **altındadır** ve hata yukarı çıkar.

**Zincir hiç durmaz.** Hangi halka patlarsa patlasın işlem
sınıflandırılmamış kalır, program çökmez; sebep gerekçeye yazılır ve
`kaynak dağılımı` satırında `VARSAYILAN` olarak görünür.

**Eşik 0,5.** Bir halka karar verse bile güveni eşiğin altındaysa karar
sayılmaz ve zincir devam eder. "Emin olmadığında tahmin etme" ilkesinin
koddaki karşılığı bu tek karşılaştırmadır.

---

## Kanıt

Diyagramdaki her dal denetleniyor; çizilen ama sınanmayan bir dal
belgeyi süse çevirir.

| Diyagramdaki dal | Nerede denetleniyor |
|---|---|
| Aynı özet → `ATLANDI` | `tests/idempotentlik/...py::TestSeviye1DosyaOzeti` |
| Dosya okunamadı → `KARANTINA` | `tests/idempotentlik/...py::TestKarantina` |
| Toplam tutmuyor → `MUTABAKAT_GEREKLI`, satır silinmez | `...::TestDonemMutabakati::test_duzeltilmis_ekstre_isaretlenir_satir_silinmez` |
| `ELLE_MUDAHALE` zorlanmadan geçilmez | `...::TestDonemMutabakati::test_mutabakat_gerekli_dosya_zorlanmadan_tekrar_islenmez` |
| Seviye 3: doğal anahtar + ordinal | `tests/idempotentlik/...py::TestSeviye3CokKumeliFark` |
| Maskeleme patlarsa model çağrılmaz | `tests/gizlilik/test_maskeleme.py::TestFailClosed::test_maskeleme_patlarsa_model_CAGRILMAZ` |
| Güven < eşik → devredilir | `tests/birim/test_zincir.py::TestEsikKarari` |
| Güven = eşik → kabul edilir | `...::TestEsikKarari::test_esige_ESIT_guven_kabul_edilir` |
| Halka patlasa da zincir sürer | `...::TestDevretmeSebepleri::test_patlayan_halka_zinciri_durdurmaz` |
| Hiçbiri karar veremezse `VARSAYILAN` | `...::TestDevretmeSebepleri::test_hicbiri_karar_veremezse_VARSAYILAN` |

Eşik sınırı (`>=` mi `>` mü) deneyerek doğrulandı: karşılaştırma `>`
yapılınca `test_esige_ESIT_guven_kabul_edilir` ve `test_sinirin_iki_yani[0.5]`
kırılıyor. `tests/birim/test_zincir.py` bu yüzden yazıldı — zincirin
devretme kararı başka hiçbir yerde doğrudan sınanmıyordu.
