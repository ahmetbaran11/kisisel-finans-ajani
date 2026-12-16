# Trade-off tablosu

Her mimari karar bir şeyi kazanıp bir şeyi kaybeder. "Bedeli yok" denen
karar, bedeli henüz görülmemiş karardır.

| # | Takas | KAZANÇ | BEDEL | Nerede |
|---|---|---|---|---|
| **T-1** | LLM'e maskeli veri gönderme | Kişisel veri port sınırını geçmez; adaptör değişse de güvence kalır. **Ölçülen doğruluk bedeli: 0 puan** (65% / 65%) | Maskelenmiş metin bilgi kaybeder. Ölçümün tabanı dar: 43 satırın yalnızca 2'sinde maskeleme metni değiştiriyor | [ADR-0010](adr/0010-maskeleme.md) |
| **T-2** | Kural → LLM zinciri | Ucuz durumlar bedavaya çözülür. Gerçek modelle ölçüldü: kapsam %60 → **%100**, doğruluk %72 → **%79** | Sonuç iki kaynaklı; hata ayıklaması zorlaşır (bu yüzden her sonuç `kaynak` ve `gerekce` taşır) | [ADR-0004](adr/0004-hibrit-zincir.md) |
| **T-3** | Çok kümeli fark ile idempotentlik | Gerçek mükerrer harcama (iki kahve) kaybolmaz | Düzeltilmiş ekstrede değişen satır yakalanmaz; dönem mutabakatı bunu *görünür* kılar ama *çözmez* | [ADR-0009](adr/0009-idempotentlik.md) |
| **T-4** | SQLite + elle eşleyici (ORM yok) | Alan modeli kalıcılıktan bağımsız; harici bağımlılık yok | Eşleyici elle yazılır, şema değişince güncellenmeli | [ADR-0006](adr/0006-repository.md) |
| **T-5** | Program içi Observer (dış kuyruk yok) | Adımlar gevşek bağlı; yeni dinleyici eklemek bir satır | Akışı uçtan uca izlemek zorlaşır (`izle` sonunda hat geçmişi basılarak hafifletildi); yoklama anlıktan yavaş (1 sn + 2 sn durulma) | [ADR-0011](adr/0011-hat-ve-observer.md) |
| **T-6** | LLM yanıt önbelleği **yok** | Güncellik garantisi; ölçüm kirlenmez; kararlılık sahte biçimde 1.0 çıkmaz | Aynı işlem yeniden sınıflandırılırsa model yeniden çağrılır | [ADR-0014](adr/0014-llm-onbellegi-reddi.md) |
| **T-7** | Beş isterin **beşini de** yapmak | Hocanın tablosundaki her maddeye karşılık gelen bir kanıt var | Her birinin derinliği azalır; PDF ayrıştırma gibi kırılgan bir kalem zorunlu hâle gelir | PROJE-PLANI §7.4 |
| **T-8** | Filtrelemeyi SQL'e değil Belirtim'e bırakmak | Bütçe kuralları altyapıya sızmaz; veritabanısız test edilebilir | "Hepsini belleğe al, Python'da filtrele" büyük veride ölçeklenmez | [ADR-0006](adr/0006-repository.md) |
| **T-9** | Kapalı kategori sözlüğü | LLM halüsinasyonu tip düzeyinde imkânsız | Yeni kategori eklemek kod değişikliği ve yeniden dağıtım demek | [ADR-0003](adr/0003-siniflandirici-portu.md) |
| **T-10** | Kararlılığın **eşik** olarak sorulması (1.0 değil 0.8) | LLM sözleşmeyi dürüstçe geçebilir; fark yasaklanmaz, görünür kılınır | Sözleşme, kural tabanlının sunabileceğinden daha zayıf bir söz veriyor | [ADR-0003](adr/0003-siniflandirici-portu.md) |
| **T-11** | Tek yönlü maskeleme (geri eşleme tablosu yok) | Maskelenen veri hiçbir yerde yeniden toplanmaz | Maskelenmiş bir raporda "bu kimdi?" sorusu cevaplanamaz | [ADR-0010](adr/0010-maskeleme.md) |
| **T-12** | Diyagramlarda karma araç | Her diyagram GitHub'da görünür; hocanın araçlarının kaynağı da depoda | Aynı içerik iki yerde; elle tutarlı tutulmalı; üretilmiş görsel yok | [ADR-0015](adr/0015-diyagram-araclari.md) |

| **T-13** | Profil başına ayrı veritabanı | İzolasyon bağlantı düzeyinde; filtre unutma riski yok, şema göçü yok | Profiller arası (hane halkı) toplam **mümkün değil**; bütçe ve kural dosyaları hâlâ ortak | [ADR-0018](adr/0018-profil-izolasyonu.md) |

## En pahalı üç bedel

**T-3 — düzeltilmiş ekstre.** Banka bir tutarı düzeltip aynı dosyayı
yeniden yayınlarsa, yeni satır *yeni işlem* sayılır. Sistem bunu
**sessizce** yapmıyor: dönem toplamı tutmazsa içe aktarma
`MUTABAKAT_GEREKLI` ile biter (ölçülen örnek: −782,13 TL fark). Ama
otomatik çözümü yok; kullanıcı kararı gerekiyor.

**T-7 — kapsam derinliğe karşı.** Beş isterin beşini de yapmak, her
birinde "yeterince iyi" ile yetinmek demekti. En görünür sonucu: gerçek
model (Ollama) ile doğruluk ölçümü tamamlanamadı; LLM sütunu sahte
istemciyle üretildi.

**T-1 — maskelemenin bedeli ölçüldü: 0 puan.** Maskeli ve maskesiz kol
aynı doğruluğu verdi (65%), bant kırılımları bile aynı. Ama sonucun
tabanı dar: altın kümenin 43 satırından yalnızca **2'sinde** maskeleme
metni değiştiriyor. Doğru okuma "maskelemenin bedeli yoktur" değil,
*"maskelemenin devreye girdiği iki satırda model fikrini değiştirmedi"*.
