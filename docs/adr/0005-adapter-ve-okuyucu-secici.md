# ADR-0005 — Ekstre biçimleri için Adapter + okuyucu seçici

## Durum
**Kabul edildi** · 2026-12-15

## Bağlam
İster 2 açıkça istiyor: *"ekstre biçimleri (CSV, PDF, farklı bankalar)
için Adapter."* Her bankanın tarih biçimi, ondalık ayracı, sütun düzeni
ve borç/alacak gösterimi farklı.

## Karar
Tek port: `EkstreOkuyucu` (`tanir(yol)`, `oku(yol) -> Iterator[HamSatir]`).
Bütün biçimler **kanonik** `HamSatir`'a indirgenir; biçim farkları
adaptörde kalır. `OkuyucuSecici` profilleri sırayla dener (Chain of
Responsibility) — beş profil var:

| Profil | Ayırt edici özellik |
|---|---|
| `vakif-csv` | `;` ayraç, `gg.aa.yyyy`, virgül ondalık, **işaretli tek tutar**, referans yok |
| `is-csv` | `,` ayraç, ISO tarih, nokta ondalık, **ayrı Borç/Alacak sütunu**, referans var |
| `akdeniz-pdf` | Sütun yok, yalnızca **sayfadaki konum** |
| `kredi-karti-pdf` | Tek bankaya bağlı değil: tarih/açıklama/tutar iskeletini **başlıktan** bulur; işaretli tutar ödemedir |
| `hesap-ozeti-pdf` | Genel hesap/banka kartı özeti; yönü **bakiyeden**, yoksa Borç/Alacak sütunundan, yoksa işaretten bulur. Listede sondur, her PDF'i dener ve okuyamazsa asıl nedeni söyler |

PDF'in farkı yapısal: tutarın borç mu alacak mı olduğu sütun adından
değil, hizasından anlaşılır. Okuyucu sütun sınırlarını **başlık
satırından öğrenir**, sabit sayı gömmez; bankanın bir punto değiştirmesi
bütün ekstreyi borç kaydına çevirirdi.

**Adaptör tanımadığını reddeder.** Yarım okumak, hatadan kötüdür: eksik
içe aktarma "tamamlandı" sayılır ve idempotentlik katmanı bir daha
denemez.

## Sonuçlar
**İyi.** Yeni banka eklemek = yeni sınıf + bileşim kökünde bir satır.
**Kötü.** `kredi-karti-pdf` ve `hesap-ozeti-pdf` yalnızca sentetik
özetlerle sınandı; bankanın
düzeni iskelete uymuyorsa dosya nedeni söylenerek reddedilir.
**Kötü.** PDF metin katmanı elde yazıldı (ADR-0002 bağımlılıksızlık
kuralı); taranmış görüntü-PDF desteklenmiyor, OCR kapsam dışı.
**Nötr.** Gerçek PDF'ler (10 dekont) elle doğrulandı; otomatik test
sentetik PDF üzerinden koşuyor çünkü gerçekler kişisel veri içeriyor.

## Kanıt
`src/finans_ajani/altyapi/okuyucu/` · `tests/birim/test_okuyucular.py` ·
`tests/birim/test_pdf_okuyucu.py` ·
`tests/birim/test_kredi_karti_pdf.py` ·
`tests/birim/test_hesap_ozeti_pdf.py`
