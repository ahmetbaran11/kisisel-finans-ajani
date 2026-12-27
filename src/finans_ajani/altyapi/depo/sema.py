"""SQLite şeması.

DİKKAT — bilinçli olarak YOK olan kolon: `aciklama_maskeli`.
Maskeleme çalışma anında, LLM dalının çıkış sınırında yapılır (ADR-0010).
Ham ve maskeli metni aynı satırda yan yana saklamak, token -> ham eşlemesini
fiilen diske yazmak olurdu ve "geri eşleme tablosu bellekte kalır" güvencesini
anlamsızlaştırırdı.

UNIQUE kısıtı (grup_anahtari, ordinal) üzerindedir, yalnızca grup üzerinde
DEĞİL: aynı gün aynı tutardaki iki gerçek işlem aynı gruba düşer ve ordinal
olmadan ikincisi sessizce kaybolurdu (ADR-0009).
"""
from __future__ import annotations

SEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS ekstre (
    icerik_ozeti      TEXT PRIMARY KEY,
    hesap_id          TEXT NOT NULL,
    ilk_gorulen_ad    TEXT NOT NULL,
    boyut             INTEGER NOT NULL,
    kaynak_profil     TEXT NOT NULL,
    durum             TEXT NOT NULL,
    deneme_sayisi     INTEGER NOT NULL DEFAULT 0,
    dosya_yolu        TEXT NOT NULL DEFAULT '',
    ilk_isleme_zamani TEXT,
    son_isleme_zamani TEXT,
    donem_baslangic   TEXT,
    donem_bitis       TEXT,
    not_metni         TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS islem (
    islem_anahtari      TEXT PRIMARY KEY,
    grup_anahtari       TEXT NOT NULL,
    ordinal             INTEGER NOT NULL,
    anahtar_surumu      TEXT NOT NULL,
    banka_ref_anahtari  TEXT,
    banka_referans_no   TEXT,
    hesap_id            TEXT NOT NULL,
    tarih               TEXT NOT NULL,
    aciklama            TEXT NOT NULL,
    tutar_kurus         INTEGER NOT NULL CHECK (tutar_kurus >= 0),
    para_birimi         TEXT NOT NULL DEFAULT 'TRY',
    yon                 TEXT NOT NULL CHECK (yon IN ('BORC', 'ALACAK')),
    karsi_taraf         TEXT,
    kanal               TEXT,
    kategori            TEXT,
    guven               REAL,
    kategori_kaynagi    TEXT,
    kaynak_ekstre_ozeti TEXT NOT NULL,
    UNIQUE (grup_anahtari, ordinal)
);

CREATE UNIQUE INDEX IF NOT EXISTS ix_islem_ref
    ON islem (banka_ref_anahtari)
    WHERE banka_ref_anahtari IS NOT NULL;

CREATE TABLE IF NOT EXISTS komut_gunlugu (
    kayit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tur      TEXT NOT NULL,
    hedef    TEXT NOT NULL,
    onceki   TEXT NOT NULL,
    yeni     TEXT NOT NULL,
    zaman    TEXT NOT NULL,
    durum    TEXT NOT NULL CHECK (durum IN ('UYGULANDI','GERI_ALINDI','IPTAL'))
);

-- Kullanıcının elle girdikleri (web arayüzü). ay='' her ay için geçerli
-- varsayılan maaştır.
CREATE TABLE IF NOT EXISTS maas (
    ay             TEXT PRIMARY KEY,
    tutar_kurus    INTEGER NOT NULL CHECK (tutar_kurus >= 0),
    islem_anahtari TEXT
);

CREATE TABLE IF NOT EXISTS butce_limiti (
    kategori    TEXT PRIMARY KEY,
    limit_kurus INTEGER NOT NULL CHECK (limit_kurus > 0)
);

CREATE TABLE IF NOT EXISTS hedef (
    hedef_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    ad            TEXT NOT NULL,
    tutar_kurus   INTEGER NOT NULL CHECK (tutar_kurus > 0),
    biriken_kurus INTEGER NOT NULL DEFAULT 0 CHECK (biriken_kurus >= 0),
    son_tarih     TEXT
);

CREATE TABLE IF NOT EXISTS ayar (
    ad    TEXT PRIMARY KEY,
    deger TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_gunluk_durum ON komut_gunlugu (durum, kayit_id);

CREATE INDEX IF NOT EXISTS ix_islem_grup  ON islem (grup_anahtari);
CREATE INDEX IF NOT EXISTS ix_islem_donem ON islem (hesap_id, tarih);
"""
