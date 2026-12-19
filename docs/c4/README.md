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

**Mermaid diyagramlarının SVG'leri `gorseller/` altında depoda** ve
belgelere gömülü. Yeniden üretmek için önce Mermaid kütüphanesini
indirin, sonra aracı çalıştırın:

```powershell
curl.exe -L -o "$env:TEMP\mermaid.min.js" "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"
```

```powershell
python araclar/diyagram_bas.py --mermaid "$env:TEMP\mermaid.min.js"
```

Araç kurulu Chrome ya da Edge'i başsız çalıştırır; başka bir şey
gerektirmez. Kütüphane depoda tutulmaz (3,5 MB), üretilen SVG'ler
tutulur.

**Structurizr ve PlantUML görselleri depoda yok**; bu ortamda
Java/Graphviz kurulu değil. Gerekçe ve düzeltme notu
[ADR-0015](../adr/0015-diyagram-araclari.md). Onları render için:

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
