# ADR-0004 — Kural → LLM → varsayılan hibrit zinciri

## Durum
**Kabul edildi** · 2026-12-15

## Bağlam
Kural tabanlı sınıflandırıcı ucuz ve kesin ama kapsamı dar; LLM geniş ama
pahalı, yavaş ve kararsız. İkisinden birini seçmek, diğerinin kazancını
tamamen feda etmek demek.

## Değerlendirilen seçenekler
- **Yalnız kural:** işlemlerin %40'ı sınıflandırılmadan kalıyor.
- **Yalnız LLM:** her işlem için model çağrısı; kural ile bedavaya
  çözülebilecek `MIGROS` satırı da modele gidiyor.
- **Oylama (ikisini de çalıştır, uzlaştır):** iki kat maliyet, ve
  anlaşmazlık hâlinde hakem kuralı yazmak gerekir.
- **Chain of Responsibility:** seçildi.

## Karar
Halkalar sırayla denenir; ilk **yeterli güvenle** karar veren kazanır:
```
kural-tabanli -> maskeleyen(llm(...)) -> varsayilan
```
Güven eşiği `VARSAYILAN_ESIK = 0.5`. Son halka Null Object
(`VarsayilanSiniflandirici`): daima `DIGER` döndürür, böylece "karar
çıkmadı" durumu çağıranda `None` kontrolü gerektirmez.

Zincir, halka hatalarını **yutar** (`hatalari_yut=True`) ve gerekçeye
"atlanan halkalar" yazar: bozuk bir LLM hattı durdurmaz.

## Sonuçlar
**İyi.** Ölçülen: kapsam %60 → %65; LLM çağrısı yalnızca kuralın
devrettiği işlemler için yapılıyor.
**Kötü (T-2).** Sonucun hangi halkadan geldiğini bilmek gerekiyor; bu
yüzden her sonuç `kaynak` (KURAL/LLM/VARSAYILAN) ve `gerekce` taşıyor.
**Kötü.** Sıra önemlidir ve sıralama bileşim kökünde gizlidir;
zincirin adı (demo ve ölçüm araçları yazar) bunu görünür kılar.

## Kanıt
`src/finans_ajani/altyapi/siniflandirici/zincir.py` ·
`tests/sozlesme/test_sozlesme_gerceklemeler.py` (zincir de sözleşmeden geçer)
