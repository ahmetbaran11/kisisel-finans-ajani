# ADR-0016 — C4'ün dördüncü düzeyi (Code) modellenmiyor

## Durum
**Kabul edildi** · 2026-12-16

## Bağlam
C4 dört düzey tanımlar: Context, Container, Component, **Code**. İlk üçü
çizildi. Dördüncüsü sınıf düzeyinde diyagram demek.

## Neden modellenmiyor
1. **Erozyon.** Kod düzeyi diyagramı her yeniden adlandırmada bayatlar;
   elle bakımı pratikte yapılmaz ve yanlış belge, belgesizlikten kötüdür.
2. **IDE zaten üretiyor.** Sınıf ilişkileri araçtan anında alınabilir.
3. **Simon Brown'ın kendi tavsiyesi** bu yönde: Code düzeyi isteğe
   bağlıdır ve çoğu takım için gereksizdir.

## Karar
C1, C2, C3 çizilir. C4 (Code) yerine, 4+1'in **mantıksal görünümünde**
yalnızca alan modelinin çekirdek kavramları bir sınıf diyagramıyla
verilir — bu diyagram kodun tamamını değil, kavram haritasını anlatır
ve o yüzden daha yavaş bayatlar.

## Sonuçlar
**İyi.** Bakım yükü yok.
**Kötü.** Sınıf düzeyi ayrıntı arayan okuyucu koda bakmak zorunda;
bu yüzden kod yorumları Türkçe ve gerekçe odaklı yazıldı.

## Kanıt
`docs/c4/` (üç düzey) · `docs/gorunumler/01-mantiksal.md`
