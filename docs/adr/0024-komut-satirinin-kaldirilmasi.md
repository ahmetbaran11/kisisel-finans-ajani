# ADR-0024 — Komut satırı kaldırıldı; klasör izleyici web'e bağlandı

## Durum
**Kabul edildi** · 2026-12-27 · ADR-0018'i (kişi profilleri) geçersiz
kılar; ADR-0020'deki "CLI silinmedi" maddesinin yerini alır.

## Bağlam
Web arayüzü (ADR-0020) geldikten sonra programın iki yüzü oldu. Komut
satırı bir süre "aynı kullanım durumlarının ikinci sunum adaptörü" olarak
tutuldu. Zamanla üç sorun çıktı:

1. **İki ayrı kimlik düzeni.** Komut satırı parolasız *profil*, web ise
   parolalı *kullanıcı* tanıyordu. Aynı kişinin verisi iki yerde ayrı ayrı
   duruyordu.
2. **Kullanılmayan kod.** Kişi profilleri yalnızca komut satırı içindi;
   web bunlara hiç dokunmuyordu.
3. **Eksik kalan ister.** Klasör izleyici yalnızca komut satırından
   çalışıyordu. Komut satırı doğrudan silinseydi hocanın 3. isterindeki
   "dosya izleme" adımı da programdan düşerdi.

## Değerlendirilen seçenekler

| | (A) İkisi de kalsın | (B) CLI gitsin, izleyici de gitsin | (C) CLI gitsin, izleyici web'e bağlansın |
|---|---|---|---|
| Bakım | iki yüz, iki kimlik | tek yüz | **tek yüz** |
| Dosya izleme isteri | karşılanır | **karşılanmaz** | karşılanır |
| Terminalden otomasyon | var | yok | yalnızca `--izle` |

## Karar
**(C).**

- Komut satırı arayüzü ve kişi profilleri kaldırıldı. Kişi ayrımını
  yalnızca web kullanıcıları sağlıyor (ADR-0021): yine kişi başına ayrı
  veritabanı, bu kez parolayla.
- `KlasorIzleyici` **değişmedi**. Yanına yeni bir dinleyici yazıldı:
  `KlasordenYukle`. Dosyayı, elle yüklenmiş gibi aynı iş kuyruğuna
  bırakır. Observer'ın vaadi buydu: özne, kimin dinlediğini bilmez.
- `python web.py --izle KLASOR --kullanici AD` ile açılır. İkisi birlikte
  verilir; izleyici dosyanın kimin olduğunu **tahmin etmez**.
- Ölçüm araçları (`araclar/dogruluk_olc.py`, `araclar/web_dogruluk.py`) ve
  sınıflandırıcı dizilimleri kaldı: 1. ve 4. isterin kanıtı onlardır.
- `araclar/demo.py` konteyneri doğrudan kurar.

`alan/` ve `uygulama/` katmanlarında hiçbir davranış değişmedi. Bir sunum
adaptörünün tümüyle sökülüp çekirdeğin yerinde kalması, katman ayrımının
en ucuz sınavıdır.

## Sonuçlar
**İyi.** Tek giriş, tek kimlik düzeni; öğrenilecek komut listesi yok.
**İyi.** Klasörden gelen ekstre de ilerleme penceresini, yapay zekâ
adımını ve maaş sorusunu alır; eskiden yalnızca terminale yazılıyordu.
**Kötü.** Terminalden tek adım (yalnız sınıflandır, yalnız raporla)
koşturulamaz.
**Kötü.** Eski profillerin verisi diskte durur ama onu açan bir komut
artık yoktur; ekstreler web'e yeniden yüklenmelidir.
**Nötr.** Yineleme (`KomutGecmisi.yinele`) çekirdekte ve testlerde duruyor;
web ekranı yalnızca geri almayı sunuyor.

## Kanıt
`src/finans_ajani/arayuz/web/klasorden.py` ·
`src/finans_ajani/arayuz/web/sunucu.py` ·
`tests/web/test_klasorden.py` · `tests/birim/test_demo_araci.py`
(demo uçtan uca, komut satırı olmadan koşar)
