# ADR-0015 — Diyagram araçları: karma yaklaşım

## Durum
**Kabul edildi** · 2026-12-16

## Bağlam
Hoca h6'da Structurizr DSL ve PlantUML öğretiyor, Mermaid'i "daha
kullanıcı dostu alternatif" olarak anıyor. Her birinin bedeli farklı.

## Değerlendirilen seçenekler
| Araç | Kazanç | Bedel |
|---|---|---|
| Structurizr DSL | Tek modelden çok görünüm; hocanın aracı | Render için Java/Docker gerekir |
| PlantUML | Port, sağlanan/gerekli arayüz notasyonu **var**; use case diyagramı var | Java + Graphviz gerekir |
| Mermaid | GitHub doğrudan render eder, kurulum yok | Port/arayüz notasyonu **yok** |

## Karar
**Karma.** Kaynak olarak hocanın araçları (`docs/c4/workspace.dsl`,
`docs/c4/bilesen.puml`) depoda; **görüntülenebilirlik için** aynı
içeriğin Mermaid karşılıkları Markdown'a gömülü.

**Üretilmiş görseller depoda YOK.** Plan bunları commit etmeyi
öngörüyordu; bu ortamda Java/Graphviz kurulu olmadığı için diyagramlar
üretilemedi. Var olmayan dosyaya atıf vermektense durumu yazmak
seçildi — render komutları `docs/c4/README.md` içinde.

### Düzeltme (2026-12-19) — görseller artık depoda

Yukarıdaki gerekçe eksikti: **Mermaid Java da Graphviz de istemez.**
Tarayıcıda koşan bir JavaScript kütüphanesidir; eksik olan tek şey onu
başsız bir tarayıcıda çizdiren araçtı. `araclar/diyagram_bas.py` yazıldı
ve 11 diyagramın hepsi `gorseller/` altına SVG olarak basıldı. Belgelere
resim olarak gömüldüler; Mermaid kaynağı hemen altlarında `<details>`
içinde **duruyor** — tek doğruluk kaynağı hâlâ o.

Karar iki yerde değişti:

| Önce | Şimdi |
|---|---|
| Görsel yok, "ortamda araç kurulu değil" | 11 SVG depoda, komutla yeniden üretilebilir |
| GitHub'ın kendi Mermaid çizicisine bağımlı | Dosya kendi başına da açılır (PDF'e, sunuma konabilir) |

**Mermaid kütüphanesi depoya girmedi.** 3,5 MB'lık bir JavaScript
dosyası yalnızca belge üretmek için depoda tutulmayı hak etmiyor; yolu
araca dışarıdan verilir. Üretilen SVG'ler ise teslimin parçası olduğu
için depoda.

**Bedeli.** Diyagram kaynağı değişince görselin elle yeniden basılması
gerekir; unutulursa görsel ile kaynak birbirinden ayrı düşer. Bunu
otomatik tutan bir denetim yazılmadı — maliyeti (her testte başsız
tarayıcı koşturmak) kazancından büyük görüldü.

**Yeniden değerlendirme koşulu.** Diyagram sayısı artar ya da kaynak
sık değişirse, görselin kaynağıyla tutarlılığını denetleyen bir test
(ya da commit kancası) eklenmelidir.

## Sonuçlar
**İyi.** Teslimde araç çalışmasa bile her diyagram GitHub'da görünür.
**Kötü.** Aynı içerik iki yerde: kaynaklar ve Mermaid karşılıkları
elle tutarlı tutulmalı.
**Kötü.** Mermaid karşılıklarında port/arayüz notasyonu kaybı var;
PlantUML kaynağı bunu telafi eder ama render edilmemiştir.
**Kötü.** Görseller elle yeniden basılır; kaynak değişince unutulabilir.

## Kanıt
`docs/c4/` · `docs/gorunumler/` · `docs/c4/gorseller/` ·
`docs/gorunumler/gorseller/` · `araclar/diyagram_bas.py`
