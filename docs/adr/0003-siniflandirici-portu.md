# ADR-0003 — Tek sınıflandırıcı portu ve Bağımlılığı Tersine Çevirme

## Durum

**Kabul edildi** · 2026-12-15

## Bağlam

İster 1'in çekirdeği: *"Use-case katmanı tek sınıflandırıcı portuna bağlı;
kural tabanlı ve LLM tabanlı aynı sözleşme testini geçer."*

Bu, iki gerçeklemenin **aynı sözü vermesini** gerektiriyor. Zorluk, ikisinin
doğası gereği farklı olması:

| | Kural tabanlı | LLM tabanlı |
|---|---|---|
| Kararlılık | Aynı girdi → daima aynı çıktı | `temperature=0` ile bile garanti yok |
| Kapsam | Bilmediğine karar vermez (devreder) | Her şeye cevap vermeye çalışır |
| Hata türü | Yapılandırma hatası | Ağ, zaman aşımı, bozuk JSON, uydurma kategori |
| Süre | Mikrosaniye | Saniyeler |

Naif bir port tasarımı bu farkları ya yok sayar (ve LLM'in uydurduğu
kategori veritabanına girer) ya da LLM'e özel alanlar ekler (ve kural
tabanlı gerçekleme bu alanları doldurmak zorunda kalır).

## Değerlendirilen seçenekler

| Seçenek | Değerlendirme |
|---|---|
| **İki ayrı port** (`KuralPortu`, `LlmPortu`) | Use-case ikisini de tanımak ve aralarında seçim yapmak zorunda kalır. İster 1'in istediğinin tam tersi: bağımlılık ikiye çıkar. |
| **Tek port, serbest metin kategori** | LLM "ABUR CUBUR" döndürür, veritabanına girer, rapor bozulur. Kapalı sözlük olmadan halüsinasyon yapısal olarak engellenemez. |
| **Tek port, kapalı sözlük + "karar veremedim"** | Seçildi. |

## Karar

Tek `Siniflandirici` protokolü. Üç tasarım kararı onu iki gerçeklemeye de
uygulanabilir kılıyor:

1. **Kapalı kategori sözlüğü** (`KategoriKodu` enum). Sözlük dışı bir
   değer dönmek *mümkün değil*; LLM adaptörü sözlük dışı yanıtı
   `LlmYanitHatasi`'na çevirir. Halüsinasyon tip sisteminde engellenir.
2. **"Karar veremedim" birinci sınıf bir cevaptır** (`karar_veremedim()`).
   Devretmek bir hata değil, geçerli bir sonuçtur. Kural tabanlı bunu sık
   kullanır, LLM nadiren.
3. **Yetenek beyanı** (`Yetenek.DAIMA_KARAR_VERIR` / `BAZEN_DEVREDER`).
   Sözleşme testi, gerçeklemenin kendi beyanına uyduğunu doğrular —
   davranış farkını yasaklamaz, **görünür kılar**.

Kararlılık (S7) bir **eşik** olarak sorulur, eşitlik olarak değil: kural
tabanlı 1.0, gerçek model 0.8. Eşitlik istenseydi LLM sözleşmeyi
geçemezdi ve port yalan söylemiş olurdu.

## Sonuçlar

**İyi.** `IslemleriSiniflandir` use-case'inin kaynağında "kural" ve "LLM"
kelimeleri **hiç geçmiyor**. Dizilim bileşim kökünde bir
parametredir (`kural`, `llm`, `hibrit`); use-case değişmiyor.

**İyi.** Sözleşme testi bir taban sınıf (Template Method); yeni bir
gerçekleme eklemek, testi *miras almak* demek. Altı gerçekleme aynı
testten geçiyor: kural, varsayılan, zincir, hafıza, LLM, maskeleyen LLM — artı
kasten bozuk "kaotik" istemciler.

**Kötü.** Kapalı sözlük esnek değil: yeni kategori eklemek enum
değişikliği, yani kod değişikliği ve yeniden dağıtım gerektirir.

**Kötü.** Her iki gerçeklemenin de uyması gereken en geniş sözleşme,
kural tabanlı için fazla geniş: `sure_butcesi_sn` alanı kural tabanlı
gerçeklemede fiilen anlamsız.

## Kanıt

- Port: `src/finans_ajani/uygulama/portlar/siniflandirici.py` (S1–S10 maddeleri docstring'de)
- Sözleşme temeli: `tests/sozlesme/sozlesme_temeli.py`
- Gerçeklemeler aynı testten geçiyor: `tests/sozlesme/test_sozlesme_gerceklemeler.py`
- Use-case'in bağımsızlığı testle zorlanıyor: `tests/sozlesme/` içindeki
  `test_use_case_gerceklemeyi_tanimaz`
