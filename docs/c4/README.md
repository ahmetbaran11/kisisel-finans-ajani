# C4 modeli

Üç düzey modellendi. Dördüncü düzey (Code) bilinçli olarak dışarıda —
gerekçe [ADR-0016](../adr/0016-c4-kod-duzeyi.md).

| Düzey | Dosya | Soru |
|---|---|---|
| C1 Context | [c1-baglam.md](c1-baglam.md) | Sistem kiminle konuşuyor? |
| C2 Container | [c2-konteyner.md](c2-konteyner.md) | Hangi dağıtılabilir parçalar var? |
| C3 Component | [c3-bilesen.md](c3-bilesen.md) | Süreç içinde hangi bileşenler var? |

## Kaynak dosyalar ve render

Hocanın h6'da öğrettiği araçların kaynakları depoda:

- `workspace.dsl` — Structurizr DSL (C1–C3)
- `bilesen.puml` — PlantUML bileşen diyagramı (port ve arayüz notasyonuyla)

**Üretilmiş görseller depoda yok**; bu ortamda Java/Graphviz kurulu
değil. Gerekçe [ADR-0015](../adr/0015-diyagram-araclari.md). Render için:

```powershell
java -jar plantuml.jar docs/c4/bilesen.puml
```

```powershell
docker run --rm -p 8080:8080 -v "${PWD}/docs/c4:/usr/local/structurizr" structurizr/lite
```

Markdown dosyalarındaki Mermaid karşılıkları GitHub'da **doğrudan**
görünür; araç kurmadan okunabilmesi için oradalar.

## Ok yönü denetimi

C3 diyagramında use-case kutusundan altyapı kutusuna **doğrudan ok
çizilmez**. Ok, use-case'ten *porta*, adaptörden *porta* (gerçekleme)
gider. Aksi hâlde diyagram "use-case altyapıya bağlı" der, metin
"bağlı değil" der; İster 1'in görsel kanıtı kendi iddiasını çürütür.

Bu kural **testle** denetleniyor:
`tests/belgeler/test_belge_tutarliligi.py::test_c3_diyagraminda_use_case_altyapiya_baglanmaz`
