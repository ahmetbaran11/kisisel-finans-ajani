# 4+1 Mimari Görünüm Modeli

Hoca h1'de mimariyi **üç yapı türüyle** tanımlıyor — Modül yapıları,
Bileşen ve Konnektör (C&C), Dağıtım (Allocation) — ve şunu söylüyor:
*"bir sistemin tek bir mimarisi yoktur; tek bir diyagramla 'mimariyi
belgeledim' demek eksik sayılır."* Son sütun 4+1'i o çerçeveye bağlar.

| Görünüm | Sorusu | Dosya | h1'deki yapı türü |
|---|---|---|---|
| **Mantıksal** | Hangi kavramlar var? | [01-mantiksal.md](01-mantiksal.md) | Modül |
| **Geliştirme** | Kod nasıl bölünmüş? | [02-gelistirme.md](02-gelistirme.md) | Modül |
| **Süreç** | Çalışırken ne oluyor? | [03-surec.md](03-surec.md) | Bileşen ve Konnektör |
| **Fiziksel** | Hangi makinede koşuyor? | [04-fiziksel.md](04-fiziksel.md) | Dağıtım |
| **+1 Senaryolar** | Kim ne yapıyor? | [05-senaryolar.md](05-senaryolar.md) | — |
| *(ek)* **Durum** | Nesneler hangi hâllerde? | [06-durum.md](06-durum.md) | Bileşen ve Konnektör |
| *(ek)* **Akış** | Hangi kararlar veriliyor? | [07-akis.md](07-akis.md) | — |
| *(ek)* **Web** | Web arayüzü ne ekledi? | [08-web.md](08-web.md) | Bileşen ve Konnektör |

Durum diyagramları 4+1'in parçası değildir; hoca h4/h5'te iki türünü de
öğrettiği ve bu projede State ile Command kalıplarının kanıtı oldukları
için ayrı dosya olarak eklendi.

Akış diyagramı da 4+1'in parçası değildir. Ders isterlerinde UML
diyagramlarının **yanı sıra** akış diyagramı isteniyor; sıra diyagramı
(03) kim-kimi çağırıyor sorusunu, akış diyagramı (07) hangi koşulda
hangi dala gidiliyor sorusunu yanıtlar. İkisi aynı senaryoyu anlatır,
aynı şeyi göstermez: sıra diyagramında karar kutusu yoktur.
