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

## Sonuçlar
**İyi.** Teslimde araç çalışmasa bile her diyagram GitHub'da görünür.
**Kötü.** Aynı içerik iki yerde: kaynaklar ve Mermaid karşılıkları
elle tutarlı tutulmalı.
**Kötü.** Mermaid karşılıklarında port/arayüz notasyonu kaybı var;
PlantUML kaynağı bunu telafi eder ama render edilmemiştir.

## Kanıt
`docs/c4/` · `docs/gorunumler/`
