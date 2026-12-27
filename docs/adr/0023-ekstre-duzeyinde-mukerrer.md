# ADR-0023 — Başka hesaptaki aynı ekstre: idempotentliğin 4. seviyesi

## Durum
**Kabul edildi** · 2026-12-25 · ADR-0009'u genişletir

## Bağlam
ADR-0009'un üç seviyesi tek hesabın içinde çalışır; hesap doğal anahtarın
parçasıdır. Web'de kullanıcı hesap adı yazmazsa hesap, dosyanın biçiminden
tahmin edilir. Aynı ekstre bir kez PDF, bir kez CSV olarak ya da iki ayrı
adla yüklenirse anahtarlar tutmaz ve her harcama **iki kez** sayılır.

## Değerlendirilen seçenekler
**A. Hesabı anahtardan çıkarmak.** İki ayrı bankadaki aynı gün, aynı
tutarlı iki gerçek işlemden biri kaybolurdu.
**B. Kullanıcıdan her yüklemede hesap seçmesini istemek.** Doğru, ama işi
kullanıcıya bırakır; yanlış seçim aynı hatayı üretir.
**C. Satırı değil EKSTREYİ karşılaştırmak.**

## Karar
**C.** Tek bir işlemin iki hesapta aynı gün ve tutarda olması olağandır; bir
ekstrenin çoğunun aynı olması değildir. Başka hesaptaki bir belgeyle gün,
tutar ve yön olarak **en az 5 ve %80** ortaklık varsa o satırlar eklenmez,
yalnızca eksik olanlar eklenir. Açıklamaya bakılmaz: banka aynı işlemi
PDF'te ve CSV'de farklı yazar. Listeyi baştan sona iki kez basan belge de
bir kez sayılır.

**Son söz kullanıcınındır.** Belge, kaç satırın atlandığını söyler; "Yine de
hepsini ekle" denirse hepsi eklenir ve bir daha sorulmaz.

**Önceden kaydedilmiş tekrarlar otomatik silinmez.** Uygulama kaç işlemin
iki kez göründüğünü ve etkisini gösterir; silme, onay ister. Elle
düzeltilmiş kopya varsa korunan odur.

## Sonuçlar
**İyi.** Kural saf bir alan işlevidir (`alan/mukerrer.py`); yeni yüklemede
ve eski veride aynısı çalışır. Klasörden gelen ekstre de aynı korumayı alır.
**Kötü.** %80 ve 5 yargıyla seçildi, gerçek veriyle ölçülmedi. Beşten az
ortak satırı olan kısa ekstrenin tekrarı yakalanmaz.
**Nötr.** Satır atlanan belgede dönem mutabakatı yapılmaz; o satırlar başka
hesapta durduğu için toplam zaten tutmaz.

## Kanıt
`src/finans_ajani/alan/mukerrer.py` ·
`src/finans_ajani/uygulama/kullanim_durumlari/ekstreyi_ice_aktar.py` ·
`tests/web/test_mukerrer.py`
