# Demo planı — 5 dakikalık sunum ve 15 dakikalık video

Bu dosya iki teslim maddesi içindir: sınıftaki **5 dakikalık canlı demo**
ve OBS'e yüklenecek **15 dakikayı geçmeyen video kaydı**. İkisi farklı
şeylerdir: canlı demoda yazılımın çalıştığını göstermek yeter, videoda
mimariyi de anlatmak gerekir.

---

## Hazırlık (sunumdan önce, bir kez)

```powershell
cd "C:\Users\baran\OneDrive\Masaüstü\ders dosyalar\yazalimtasarim_finans-ajani_proje"
```

```powershell
$env:PYTHONPATH="src"
```

Yapay zekâ halkasını da göstermek istiyorsanız Ollama'yı önceden açın ve
modelin **belleğe yüklenmiş** olmasını sağlayın — ilk çağrı 20 saniye
sürer, ikinci çağrı 3 saniye. Demodan hemen önce bir kez boşa koşturun.

> **Yapay zekâ olmadan da çalışır.** Ollama kapalıyken program hata
> vermez, kural tabanlı sınıflandırmayla devam eder. Sunumda sunucu
> açılmazsa bunu *kusur değil, tasarım kararı* olarak anlatın: ADR-0004.

---

## 5 dakikalık canlı demo

Tek komut, dokuz adım, geçici klasörde çalışır ve çıkışta kendini siler:

```powershell
python araclar/demo.py
```

| Dk | Adım | Söylenecek tek cümle |
|---|---|---|
| 0:00 | 1 — Sentetik ekstre | "Gerçek banka dekontu kullanmıyorum; veri üretiliyor." |
| 0:30 | 2 — İçe aktarma | "47 satır okundu, 47'si eklendi." |
| 1:00 | 3 — **Aynı dosya ikinci kez** | "Eklenen sıfır. Aynı ekstreyi iki kez saymıyor." |
| 1:30 | 4 — Sınıflandırma | "47 adaydı, 45'ine karar verdi, 2'sinde 'bilmiyorum' dedi — tahmin etmiyor." |
| 2:00 | 5 — **Aynı port, iki gerçekleme** | "Çağıran kod değişmedi; takılan sınıflandırıcı değişti." |
| 2:45 | 6 — Maskeleme | "IBAN ve TC kimlik modele gitmeden siliniyor." |
| 3:15 | 7 — Dönem raporu | "Kategori dağılımı ve aşılan bütçeler." |
| 4:00 | 8 — Düzelt / geri al | "Kategoriyi EGITIM'den MARKET'e çevirdim, geri aldım, eski haline döndü — Command kalıbı." |
| 4:30 | 9 — PDF | "Rapor dosyaya da yazılıyor — `ciktilar/` klasöründe kalıyor." (rapor tekrar basılmaz, yalnızca dosya satırı) |

**Üçü atlanmaz:** adım 3 (idempotentlik), adım 5 (tek port — projenin
mimari tezi), adım 6 (gizlilik). Zaman daralırsa 7 ve 9 kısa kesilir.

---

## 15 dakikalık video kaydı

Canlı demo "çalışıyor mu?" sorusuna cevap verir. Video "neden böyle
tasarlandı?" sorusuna cevap vermelidir — not da oradan gelir.

| Süre | Bölüm | İçerik | Ekranda ne var |
|---|---|---|---|
| 0:00–1:30 | **Problem** | Ekstre okunabilir ama anlaşılmaz; üç satır örnek | `demo-sunumu.pdf` slayt 1–2 |
| 1:30–3:30 | **Mimari** | Dört katman, okların yalnızca içeri bakması, tek port | `docs/gorunumler/gorseller/02-gelistirme.svg` · `c2-konteyner.svg` |
| 3:30–5:00 | **Mimari tez** | İki sınıflandırıcı aynı sözleşmeyi imzalar; use-case hangisinin takılı olduğunu bilmez | `uygulama/portlar/siniflandirici.py` — S1–S10 listesi |
| 5:00–7:30 | **Canlı demo** | Yukarıdaki dokuz adım, hızlandırılmış | `python araclar/demo.py` |
| 7:30–9:00 | **İdempotentlik** | Üç seviye; aynı dosya / aynı referans / doğal anahtar | `docs/gorunumler/gorseller/07-akis-1.svg` |
| 9:00–10:30 | **Gizlilik** | Maskeleme bir kapıdır; patlarsa model çağrılmaz | `07-akis-3.svg` · `tests/gizlilik/test_maskeleme.py::TestFailClosed` |
| 10:30–12:00 | **Ölçüm** | Kuralın "%100 isabet"i şanstı; dört ölçü neden gerekti | `araclar/dogruluk_olc.py` çıktısı · TESLIM.md 4b |
| 12:00–13:30 | **Kararlar** | İki ADR seçin ve **bedelini** okuyun (ADR-0010 ve ADR-0015 düzeltme notları iyi örnek) | `docs/adr/` |
| 13:30–15:00 | **Kapanış** | Sayılar, neyin yapılmadığı, dürüst sınırlar | `demo-sunumu.pdf` slayt 3 |

### Videoda mutlaka söylenecek üç şey

1. **"Bu sayı yanlış çıkmıştı."** Kural tabanlı sınıflandırmanın ilk
   ölçümü %100 isabet gösterdi; ölçüm aracının kendisi yanlış ölçüyordu.
   Hatayı bulup düzelttiğinizi anlatmak, doğru sayıyı göstermekten daha
   değerlidir.
2. **"Bunu yapmadım, çünkü…"** Yapılmayanlar listesi savunmanın en
   güçlü parçasıdır (TESLIM.md, *Neler yapılmadı*).
3. **"Bu kararın bedeli şu."** Her ADR'de yazılı; bedeli olmayan karar
   karar değil, tercihtir.

### Kayıt için pratik notlar

- Terminal yazı tipini büyütün (PowerShell: Ctrl + fare tekerleği).
- Ekranda kişisel klasör adı görünüyorsa kayıttan önce proje klasörünü
  kısa bir yola kopyalayın — video OBS'e yüklenecek.
- `demo.py` geçici klasörde çalışır; kendi `veri/profiller/` klasörünüz
  kayda girmez. Yine de gerçek ekstrelerinizin olduğu pencereleri
  kapatın.
- 15 dakika **üst sınır**. 12–13 dakikada bitirmek güvenlidir.

---

## İlgili dosyalar

| Ne | Nerede |
|---|---|
| 3 slaytlık demo sunumu | [demo-sunumu.html](demo-sunumu.html) · `demo-sunumu.pdf` |
| Geniş sunum (15 slayt) | [sunum.html](sunum.html) · `sunum.pdf` |
| Kullanım kılavuzu | [kilavuz.html](kilavuz.html) · `kilavuz.pdf` |
| Demo aracı | `araclar/demo.py` |
| Diyagram görselleri | `docs/c4/gorseller/` · `docs/gorunumler/gorseller/` |
