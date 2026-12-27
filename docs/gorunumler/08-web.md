# Web arayüzü görünümleri

Web arayüzü sonradan eklendi ([ADR-0020](../adr/0020-web-arayuzu.md)).
01–07 numaralı görünümler çekirdeği anlatır. Bu belge web'in **eklediğini**
gösterir. Komut satırı kaldırıldı
([ADR-0024](../adr/0024-komut-satirinin-kaldirilmasi.md)).

## Konteynerler

![Web arayüzü — konteyner diyagramı](gorseller/08-web-1.svg)

Klasör izleyici ayrı bir süreç değil, web sunucusunun içinde bir iş
parçacığıdır. Bulduğu dosyayı, elle yüklenmiş gibi aynı kuyruğa bırakır.

## Kullanım durumları

![Web arayüzü — kullanım durumu diyagramı](gorseller/08-web-2.svg)

"Ziyaretçi" oturum açmamış kişidir. Kullanıcının bütün durumlarının ön
koşulu giriş yapmış olmaktır.

Maaş girişi, ekstre yüklemenin **«extend»** ilişkisidir: yalnızca ekstrede
maaş satırı bulunamadıysa devreye girer.

## Ana senaryo: ekstre yükleme ve maaşın sorulması

![Web arayüzü — sıra diyagramı](gorseller/08-web-3.svg)

| # | Adım | Sistem ne yapar |
|---|---|---|
| 1 | Kullanıcı ekstreyi bırakır | Ad, uzantı ve boyut denetlenir; dosya kullanıcının klasörüne yazılır |
| 2 | — | İstek hemen `202` ile döner; analiz kuyrukta yürür |
| 3 | — | İçe aktarma ve sınıflandırma `FinansAjani` (Facade) üzerinden |
| 4 | İlerleme penceresinde yüzdeyi izler | Kuralların tanımadığı işyerleri ayrı kuyrukta yerel modele sorulur; her cevap SSE ile yüzdeyi ilerletir ([ADR-0022](../adr/0022-kendiliginden-siniflandirma.md)) |
| 5 | — | `MaasServisi` ekstrenin kapsadığı her ay için maaşı arar |
| 6 | Maaş bulunamadıysa, ilerleme penceresi kapanınca maaş penceresi açılır | Ekstredeki gelirler aday olarak listelenir |
| 7 | Kullanıcı tutar yazar **ya da** adaylardan birini seçer | Yazılan tutar gelire eklenir; seçilen satır zaten gelirde olduğu için **eklenmez** |

**Varyant — aynı ekstre başka hesap adıyla gelirse:** ortak satırlar
eklenmez, belge kaç tanesinin atlandığını söyler
([ADR-0023](../adr/0023-ekstre-duzeyinde-mukerrer.md)).

**Varyant — model kapalıysa:** kurallar yine çalışır, pencere kaç işlemin
beklediğini söyler. Kalanlar bir sonraki oturum açılışında kendiliğinden
sürer.

**Varyant — maaşlı ekstre sonradan gelirse:** elle girilen tutar
kendiliğinden devre dışı kalır; maaş iki kez sayılmaz.

**Varyant — aynı ekstre ikinci kez yüklenirse:** 05 numaralı belgedeki
Senaryo 1'in aynısı. Hiçbir satır eklenmez.
