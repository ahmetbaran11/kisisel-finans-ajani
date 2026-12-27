# Tasarım kalıpları — kalıp fişleri

Hocanın İster 2'si dört kalıbı adıyla istiyor: **Repository**,
**Specification**, **Command**, **Adapter**. Dördü de var. Yanlarında,
zorlamadan ortaya çıkan yedi kalıp daha var.

> **Kalıp şişirmesine karşı uyarı.** Bir kalıp, çözdüğü bir sorun varsa
> kalıptır; yoksa süstür. Aşağıdaki her fişte "hangi sorunu çözdü"
> satırı zorunludur. Bu projede **Strategy ayrı bir kalıp olarak
> sayılmadı**: sınıflandırıcı seçimi zaten port + bileşim kökü ile
> çözülüyor ve ona ayrıca "Strategy" demek, aynı şeyi iki kez saymak
> olurdu.

| # | Kalıp | Hangi sorunu çözdü | Kod | Test |
|---|---|---|---|---|
| 1 | **Repository** | Alan modeli SQL tanımasın | [↓](#1-repository) | `tests/idempotentlik/` |
| 2 | **Adapter** | Beş ekstre biçimi, tek use-case | [↓](#2-adapter) | `tests/birim/test_okuyucular.py` |
| 3 | **Specification** | Bütçe kuralı veri olsun, kod olmasın | [↓](#3-specification--composite) | `tests/butce/` |
| 4 | **Composite** | Kurallar `&` `\|` `~` ile birleşsin | [↓](#3-specification--composite) | `tests/birim/test_belirtim.py` |
| 5 | **Command** | Düzeltme geri alınabilsin | [↓](#4-command) | `tests/birim/test_komutlar.py` |
| 6 | **Chain of Responsibility** | Ucuz çözümü önce dene | [↓](#5-chain-of-responsibility) | `tests/sozlesme/` |
| 7 | **Decorator** | Maskeleme unutulamasın | [↓](#6-decorator) | `tests/gizlilik/` |
| 8 | **State** | Tamamlanmış ekstre yeniden işlenmesin | [↓](#7-state) | `tests/birim/test_ekstre_durumu.py` |
| 9 | **Observer** | İzleme ile işleme ayrı kalsın | [↓](#8-observer) | `tests/hat/` |
| 10 | **Facade** | Dört adım tek çağrıda sıralansın | [↓](#9-facade) | `tests/hat/` |
| 11 | **Template Method** | İki gerçekleme aynı testten geçsin | [↓](#10-template-method) | `tests/sozlesme/` |
| 12 | **Null Object** | "Karar çıkmadı" kontrolü kalksın | [↓](#11-null-object) | `tests/sozlesme/` |

---

## 1. Repository

**Sorun.** Use-case SQL yazarsa alan modeli şemaya yapışır; veritabanını
değiştirmek iş kurallarını değiştirmek demek olur.

**Çözüm.** `IslemDeposu` ve `EkstreDeposu` portları `uygulama/portlar/`
altında, SQLite gerçeklemeleri `altyapi/depo/` altında. Alan nesnesi ↔
satır dönüşümü `esleyiciler.py` içinde elle.

**Kod.** `uygulama/portlar/islem_deposu.py` · `altyapi/depo/sqlite_depolar.py`

**Bedeli.** ORM yok, eşleyici elle yazılıyor ([ADR-0006](../adr/0006-repository.md)).

---

## 2. Adapter

**Sorun.** Üç banka, üç biçim: `;` ayraçlı işaretli tutar; `,` ayraçlı
ayrı borç/alacak sütunu; ve sütun kavramı olmayan PDF. Use-case bunların
hiçbirini bilmemeli.

**Çözüm.** `EkstreOkuyucu` portu; bütün biçimler kanonik `HamSatir`'a
indirgenir. `OkuyucuSecici` profilleri sırayla dener.

**Kod.** `altyapi/okuyucu/{vakif_csv,is_csv,pdf_ekstre}.py`

**Dikkat çekici.** PDF adaptörü sütun sınırlarını **başlık satırından
öğrenir**, sabit sayı gömmez — bankanın bir punto değiştirmesi bütün
ekstreyi borç kaydına çevirirdi.

---

## 3. Specification + Composite

**Sorun.** "EGLENCE ama abonelikler hariç" gibi bir bütçe kuralı, kod
değişikliği olmadan ifade edilebilmeli.

**Çözüm.** `Belirtim` soyutlaması; `Ve`/`Veya`/`Degil` Composite
düğümleri; yapraklar JSON'dan okunur.

```json
{ "tur": "ve", "ogeler": [
    { "tur": "kategori_esittir", "deger": "EGLENCE" },
    { "tur": "degil", "oge": { "tur": "aciklama_icerir", "deger": "abonelik" } } ] }
```

**Kod.** `alan/kurallar/belirtim.py` · `veri/butce.json` · `veri/kurallar.json`

**Aynı soyutlama iki yaşam evresinde.** Sınıflandırma anında işlemin
kategorisi *yoktur*; bütçe anında *vardır*. Bu yüzden kategori yaprakları
bütçe okuyucusuna eklendi, kural okuyucusuna bir uzantı noktası açılarak.

**Bedeli.** Yapraklar ördek tiplidir ve bu gerçek bir hataya yol açtı:
`TutarAraliginda` `Islem` üzerinde sessizce `False` dönüyordu
([ADR-0007](../adr/0007-specification.md)).

---

## 4. Command

**Sorun.** Kategori düzeltmesi geri alınabilmeli; sunucu yeniden
başlatılsa bile.

**Çözüm.** `Komut` protokolü (`yap`/`geri_al`), `KomutGecmisi`, ve günlük
**diskte** (`komut_gunlugu` tablosu).

**Kod.** `uygulama/komutlar/` · `altyapi/depo/sqlite_komut_gunlugu.py`

**Protokol durumu.** BOS / GERI_ALINABILIR / YINELENEBILIR / HER_IKISI —
diyagramı [06-durum.md](../gorunumler/06-durum.md).

---

## 5. Chain of Responsibility

**Sorun.** Kural ucuz ve kesin ama dar; LLM geniş ama pahalı. Birini
seçmek diğerinin kazancını feda etmek.

**Çözüm.** Halkalar sırayla denenir, ilk yeterli güvenle karar veren
kazanır. Zincir halka hatalarını yutar: bozuk bir LLM hattı durdurmaz.

**Kod.** `altyapi/siniflandirici/zincir.py` · ayrıca `OkuyucuSecici` aynı
kalıbı ekstre biçimleri için kullanır.

**Ölçülen kazanç.** Kapsam %60 → %65; LLM yalnızca kuralın devrettiği
işlemler için çağrılıyor.

---

## 6. Decorator

**Sorun.** Maskeleme LLM adaptörünün içine konulursa her yeni adaptör onu
yeniden yazmak zorunda; unutulursa kişisel veri sessizce sızar.

**Çözüm.** `MaskeleyenSiniflandirici` hem `Siniflandirici` portunu
gerçekler hem bir `Siniflandirici` sarar. Zincirde **yalnızca LLM
halkasını** sarar:

```
zincir(kural-tabanli -> maskeleyen(llm(qwen2.5:7b)) -> varsayilan)
```

**Kod.** `altyapi/siniflandirici/maskeleyen.py`

**Fail-closed.** Maskeleme patlarsa `self._ic.siniflandir(...)` satırına
hiç gelinmez. Testte `CasusIstemci` bunu kanıtlıyor: `casus.istemler == []`.

---

## 7. State

**Sorun.** Tamamlanmış bir ekstrenin yeniden işlenmemesi gerekiyor, ama
bu kontrolü çağıran tarafa serpiştirmek bir yerde unutulur.

**Çözüm.** Her durum kendi `isle()` davranışını taşır; `Tamamlandi`
durumunda çağrı sessizce yutulur — idempotentliğin nesne yönelimli
ifadesi.

**Kod.** `alan/varliklar/ekstre_durumu.py`

---

## 8. Observer

**Sorun.** Dosya izleme ile içe aktarma ayrı kalmalı (İster 3), ve bu
ayrımın *kanıtlanabilir* olması gerek.

**Çözüm.** `KlasorIzleyici` yalnızca "şu dosya hazır" der; dinleyiciler
`OlayDinleyicisi` portunu gerçekler. Dönüş değeri yoktur: dinleyici
izleyiciyi yönlendiremez. Patlayan bir dinleyici diğerlerini susturmaz.

**Kod.** `arayuz/izleyici/klasor_izleyici.py` · `uygulama/portlar/izleyici.py`

**Kanıt.** `test_izleyici_ajani_tanimaz` izleyicinin kaynağında
`FinansAjani` kelimesinin geçmediğini doğrular.

---

## 9. Facade

**Sorun.** Dört adımı sırayla çalıştırmak gerekiyor ama adımlar ayrı
kalmalı.

**Çözüm.** `FinansAjani` adımları **sıralar, birleştirmez**. Silinirse
üç adım da tek tek çalışmaya devam eder — bütün testler öyle koşuyor.

**Kod.** `uygulama/ajan.py`

---

## 10. Template Method

**Sorun.** İki gerçeklemenin aynı sözleşmeyi geçtiğini kanıtlamak; ve
yeni bir gerçekleme eklendiğinde testin kopyalanmaması.

**Çözüm.** `SiniflandiriciSozlesmesi` taban sınıfı S0–S10 maddelerini
yazar; alt sınıf yalnızca `siniflandirici` fikstürünü doldurur.

**Kod.** `tests/sozlesme/sozlesme_temeli.py`

**Kaç gerçekleme geçiyor.** Kural, varsayılan, zincir, LLM, maskeleyen
LLM, hibrit zincir — artı kasten bozuk "kaotik" istemcilerle kurulmuş
varyantlar.

---

## 11. Null Object

**Sorun.** Zincirin sonunda hiçbir halka karar vermezse çağıran `None`
kontrolü yapmak zorunda kalır ve bu kontrol bir yerde unutulur.

**Çözüm.** `VarsayilanSiniflandirici` daima `DIGER` döndürür. Aynı fikir
`ButceRaporuUret` içinde de var: IBAN girilmemişse "hiçbir işlem kendi hesabım
değildir" diyen bir Belirtim takılır.

**Kod.** `altyapi/siniflandirici/varsayilan.py`

**Bedeli.** `DIGER` dönen bir sonuç, "karar veremedim" ile "gerçekten
DIGER" arasındaki farkı gizleyebilirdi. Bu yüzden sonuç nesnesi ayrıca
`kaynak` (KURAL/LLM/VARSAYILAN) taşıyor ve doğruluk ölçümü **tesadüfi
isabeti** ayrı sayıyor ([ADR-0012](../adr/0012-dogruluk-olcumu.md)).
