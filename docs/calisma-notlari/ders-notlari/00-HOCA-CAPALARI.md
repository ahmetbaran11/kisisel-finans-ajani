# Hocanın sunumlarından birebir doğrulanmış çapalar

Bunlar PDF metninden doğrudan okundu; plan ve proje bu adlandırmalara birebir uymalı.

## ADR şablonu (h12, s.25-26) — dosya adı örneği: `docs/adr/0001-mimari-stil.md`

```
# ADR-0001: <konu>: <karar>

## Durum
Önerildi · Kabul edildi · Yerini bıraktı

## Bağlam
Hangi sorun, hangi kısıt, hangi öncelik?

## Değerlendirilen seçenekler
A. <seçenek> — <tek satır artı/eksi>
B. <seçenek> — <tek satır artı/eksi>
C. <seçenek> — <tek satır artı/eksi>

## Karar
Ne yapacağız? Tek ve net bir cümle.

## Sonuçlar
+ Ne kazandık
− Neyden vazgeçtik
```

Hocanın sözü: "Kod neyi yaptığını, ADR nedenini söyler."

## Kalite niteliği senaryosu şablonu (h12, s.11) — üç parçalı

| Parça | Soru | İçerik |
|---|---|---|
| HANGİ DURUMDA? | Koşul ve ortam | "Kayıt haftasında, 5.000 öğrenci bağlıyken" |
| NE OLUYOR? | Olay | "Bir öğrenci ders listesini açıyor" |
| NE KADAR İYİ? | Ölçülebilir cevap | "Liste 2 saniye içinde geliyor" |

Hocanın sözü: "Ölçemediğimiz şeyi test edemeyiz." / "'Hızlı olsun' bir gereksinim değildir."

## Altı kalite niteliği (h12, s.9)

1. Performans (Performance) — Ne kadar hızlı cevap veriyor?
2. Ölçeklenebilirlik (Scalability) — Yük artınca ayakta kalıyor mu?
3. Erişilebilirlik (Availability) — İhtiyaç olduğunda çalışıyor mu?
4. Güvenlik (Security) — Yetkisiz kişi veriye ulaşabiliyor mu?
5. Değiştirilebilirlik (Modifiability) — Yeni istek ne kadar kolay ekleniyor?
6. Test edilebilirlik (Testability) — Doğruluğu kolayca sınanabiliyor mu?

Uyarı (s.10): "Altı niteliğin hepsi birden birinci öncelik olamaz." → her modül için en önemli üç niteliği seç.

## İyi bölmenin iki ölçüsü (h11 → h12 özeti)

- **Cohesion · iç uyum** — istenen: YÜKSEK. Sınama: "Ne iş yaptığını 've' demeden söyleyebiliyor muyum?"
- **Coupling · bağımlılık** — istenen: DÜŞÜK. Sınama: "Bunu değiştirirsem kaç yer daha değişir?"

## Beş mimari stil, kazanç/bedel (h11, h12 özeti)

| # | Stil | KAZANÇ | BEDEL |
|---|---|---|---|
| 01 | Layered | Basit, herkesin bildiği yapı | Bir özellik bütün katmanlara dağılır |
| 02 | Modular Monolith | Değişiklik modülün içinde kalır | Sınırı disiplin korur; ayrı ölçeklenemez |
| 03 | Hexagonal | Çekirdek veritabanı olmadan denenir | Daha çok arayüz ve sınıf |
| 04 | Event-Driven | Yeni dinleyici eklemek kolay | Akışı izlemek zorlaşır |
| 05 | Mikroservis | Ayrı ayrı ölçeklenir ve yayına alınır | Ağ ve işletme yükü yüksek |

## C4 (h6, Köhler 3.4)

- C1 **System Context** (Düzey 1)
- C2 **Container** (Düzey 2) — "kaba taneli teknik bileşenler"
- C3 **Component** (Düzey 3)
- C4 **Code** (Düzey 4)

Doc-as-code araçları (3.5): **AsciiDoc** (3.5.1), **PlantUML** (3.5.2), **Structurizr** (3.5.3).
Mermaid, PlantUML'e "daha kullanıcı dostu" alternatif olarak anılıyor ama hocanın birincil aracı PlantUML/Structurizr.

## UML — hocanın işlediği beş diyagram (h4/h5, Köhler 3.3)

1. Use case diyagramı (3.3.1)
2. Sınıf diyagramı (3.3.2)
3. Sıra diyagramı (3.3.3)
4. Durum diyagramı (3.3.4)
5. Bileşen diyagramı (3.3.5)

## 4+1 görünüm (h12, s.33)

| # | Görünüm | İngilizce | Sorusu |
|---|---|---|---|
| 01 | Mantıksal | Logical view | Hangi kavramlar var? |
| 02 | Geliştirme | Development view | Kod nasıl bölünmüş? |
| 03 | Süreç | Process view | Çalışırken ne oluyor? |
| 04 | Fiziksel | Physical view | Hangi makinede çalışıyor? |
| +1 | Senaryolar | Use cases | Kullanım durumları |

Mantıksal görünüm "çoğu zaman sınıf diyagramıyla çizilir".

## Kaynak kitap

Kristian Köhler, *Software Architecture and Design: The Practical Guide to Design Patterns*,
Rheinwerk Publishing, 2025. Hocanın slaytları bu kitabın bölüm numaralarını izliyor.

## Ders metinlerinin konumu

`C:\Users\baran\AppData\Local\Temp\claude\s\425194367732\scratchpad\ders\*.txt`
(9 sunum, 366 slayt, PDF'lerden düz metin olarak çıkarıldı)
