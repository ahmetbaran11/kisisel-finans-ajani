import {
  sinyal, etki, h, api, tl, yuzde, gun, an, ayAdi, kurusaCevir, kurusMetni,
  katAdi, katRengi, simge, KATEGORILER,
} from "./cekirdek.js";
import { halka, trendler } from "./grafik.js";

// ==== durum ==============================================================
const kullanici = sinyal(undefined);        // undefined: henüz bilinmiyor
const sayfa = sinyal(location.hash.slice(1) || "ana");
const donem = sinyal(null);                 // null: verisi olan son ay
const surum = sinyal(0);                    // artınca açık ekran tazelenir
const bildirimler = sinyal([]);
const okunmamis = sinyal(false);
const maasSorulari = sinyal([]);
const menuAcik = sinyal(false);
const kurtarmaKodu = sinyal(null);
const analizler = sinyal([]);               // yüklenen belgelerin ilerlemesi
const analizAcik = sinyal(false);           // ilerleme penceresi
const kategoriDetayi = sinyal(null);        // dairede tıklanan dilim
const SON_ASAMALAR = ["BITTI", "HATA", "MODEL_YOK"];
const bittiMi = (a) => SON_ASAMALAR.includes(a.asama);

const tazele = () => surum.yaz(surum.bak() + 1);
addEventListener("hashchange", () => {
  sayfa.yaz(location.hash.slice(1) || "ana");
  menuAcik.yaz(false);
  kategoriDetayi.yaz(null);
});

// Bir uca bağlı veri. Eski veri yenisi gelene kadar ekranda kalır; cevap
// değişmediyse hiçbir şey yeniden çizilmez (yazılan form silinmesin).
function kaynak(sayfalar, yol) {
  const deger = sinyal(null);
  let sira = 0, sonMetin = "";
  etki(() => {
    surum();
    const k = kullanici();
    if (!k) { sira++; sonMetin = ""; deger.yaz(null); return; }
    if (!sayfalar.includes(sayfa())) return;
    const d = donem(), no = ++sira;
    api("GET", yol + (d ? `?donem=${d}` : "")).then((v) => {
      const metin = JSON.stringify(v);
      if (no !== sira || metin === sonMetin) return;
      sonMetin = metin;
      deger.yaz(v);
    }).catch((hata) => { if (no === sira) hataGoster(hata); });
  });
  return deger;
}
const HEPSI = ["ana", "rapor", "belge", "islem", "butce", "hedef", "ayar"];
const pano = kaynak(HEPSI, "/api/pano");
const egilim = kaynak(["rapor"], "/api/egilim");
const islemler = kaynak(["islem"], "/api/islemler");
const belgeler = kaynak(["ana", "belge"], "/api/belgeler");
const tekrarlar = kaynak(["ana", "islem", "belge"], "/api/tekrarlar");
const limitler = kaynak(["butce"], "/api/butce");
const hedefler = kaynak(["hedef"], "/api/hedefler");
const ayarlar = kaynak(["ayar"], "/api/ayarlar");

// ==== bildirim ===========================================================
const tostlar = h("div", { class: "tostlar", role: "status" });
function bildir(metin, tur = "iyi", kalici = false) {
  const el = h("div", { class: "tost " + tur }, metin);
  tostlar.append(el);
  setTimeout(() => el.remove(), 6000);
  if (kalici) bildirimeEkle(metin, tur);
}
function bildirimeEkle(metin, tur) {
  bildirimler.yaz([{ metin, tur, zaman: new Date().toISOString() },
    ...bildirimler.bak()].slice(0, 20));
  okunmamis.yaz(true);
}
function hataGoster(hata) {
  if (hata.kod === 401 && kullanici.bak()) {
    kullanici.yaz(null);
    bildir("Oturumunuz sona erdi, yeniden giriş yapın.", "uyari");
  } else bildir(hata.message, "hata");
}
// Bir isteği gönderir; hata olursa gösterir, düğmeyi o sırada kilitler.
async function gonder(dugme, islev) {
  if (dugme) dugme.disabled = true;
  try { await islev(); return true; }
  catch (hata) { hataGoster(hata); return false; }
  finally { if (dugme) dugme.disabled = false; }
}

// ==== canlı yayın ========================================================
let akis = null;
etki(() => {
  const k = kullanici();
  akis?.close();
  akis = null;
  if (!k) return;
  akis = new EventSource("/api/olaylar");
  let ilk = true;
  akis.onopen = async () => {
    if (!ilk) tazele();
    try {
      // Sayfa yenilendiyse ya da bağlantı koptuysa kaldığı yerden göster.
      const suren = await api("GET", "/api/ilerleme");
      const adlar = new Set(suren.map((a) => a.id));
      analizler.yaz([...analizler.bak().filter((a) => bittiMi(a)
        && !adlar.has(a.id)), ...suren]);
      if (ilk) await kalanlariSurdur(false);
    } catch (hata) { hataGoster(hata); }
    ilk = false;
  };
  akis.onmessage = (m) => olayIsle(JSON.parse(m.data));
});

// Açıkta kalmış işlem varsa kullanıcıya iş çıkarmadan tamamlar.
async function kalanlariSurdur(sorulduMu) {
  const y = await api("POST", "/api/siniflandir");
  if (y.durum === "MODEL_YOK") {
    bildir(MODEL_YOK_METNI(y.kalan), "uyari", !sorulduMu);
  } else if (sorulduMu && y.durum !== "BITTI") analizAcik.yaz(true);
}
const MODEL_YOK_METNI = (kalan) => `${kalan} işlem yapay zekâyı bekliyor: `
  + "Ollama çalışmıyor. Açtığınızda kaldığı yerden devam eder.";

function ilerlemeIsle(o) {
  const l = analizler.bak(), var_ = l.some((a) => a.id === o.id);
  analizler.yaz(var_ ? l.map((a) => (a.id === o.id ? o : a)) : [...l, o]);
  // İşlemler sayfasında kategori seçiliyken tablo her cevapta yenilenmesin.
  if (bittiMi(o) || sayfa.bak() !== "islem") tazele();
}

function olayIsle(o) {
  if (o.tur === "ilerleme") return ilerlemeIsle(o);
  if (o.tur === "bitti") {
    const [metin, tur] = {
      TAMAMLANDI: [`${o.ad}: ${o.eklenen} yeni işlem eklendi.`, "iyi"],
      ATLANDI: [`${o.ad} daha önce yüklenmiş, tekrar eklenmedi.`, "uyari"],
      MUTABAKAT_GEREKLI: [`${o.ad}: ${o.eklenen} işlem eklendi ama dönem `
        + "toplamı ekstreyle tutmuyor; kontrol edin.", "uyari"],
    }[o.durum] ?? [`${o.ad} okunamadı. ${o.mesaj.replace(o.ad + ": ", "")}`,
      "hata"];
    if (analizAcik.bak()) bildirimeEkle(metin, tur);   // pencere zaten söylüyor
    else bildir(metin, tur, true);
    if (o.ay && o.eklenen) donem.yaz(o.ay);   // yeni gelen ayı göster
    if (o.eksik_maaslar?.length) {
      const var_ = new Set(maasSorulari.bak().map((m) => m.ay));
      maasSorulari.yaz([...maasSorulari.bak(),
        ...o.eksik_maaslar.filter((m) => !var_.has(m.ay))]);
    }
  }
  tazele();
}

// ==== ortak parçalar =====================================================
const kart = (baslik, icerik, ek, sinif = "") => h("section",
  { class: "kart " + sinif },
  (baslik || ek) && h("header", {}, h("h2", {}, baslik), ek), icerik);
const bos = (metin, ...ek) => h("div", { class: "bos" }, h("p", {}, metin), ek);
const nokta = (k) => h("i", { class: "nokta",
  style: `background:${katRengi(k)}` });
const alan = (etiket, girdi, not) => h("label", { class: "alan" },
  h("span", {}, etiket), girdi, not && h("small", {}, not));
const cubuk = (oran, renk) => h("div", { class: "cubuk" },
  h("div", { style: `width:${Math.min(100, oran * 100)}%`
    + (renk ? `;background:${renk}` : "") }));

function paraGirdisi(kurus, ek = {}) {
  return h("input", { type: "text", inputmode: "decimal", autocomplete: "off",
    placeholder: "0", value: kurusMetni(kurus), ...ek });
}
function girdidenKurus(girdi, bosDeger) {
  if (!girdi.value.trim() && bosDeger !== undefined) return bosDeger;
  const k = kurusaCevir(girdi.value);
  if (k == null) {
    girdi.focus();
    throw new Error("Tutarı 30000 ya da 30.000,50 biçiminde yazın.");
  }
  return k;
}

const donemSecici = () => {
  const p = pano();
  return p && h("select", { class: "secim", "aria-label": "Dönem",
    onchange: (o) => donem.yaz(o.target.value) },
    p.aylar.map((a) => h("option", { value: a, selected: a === p.donem },
      ayAdi(a))));
};

function dosyaSec() {
  const girdi = h("input", { type: "file", multiple: true, accept: ".csv,.pdf",
    onchange: () => yukle([...girdi.files]) });
  girdi.click();
}
async function yukle(dosyalar, hesap = "") {
  for (const d of dosyalar) {
    if (!/\.(csv|pdf)$/i.test(d.name)) {
      bildir(`${d.name}: yalnızca CSV ve PDF ekstreleri okunabiliyor.`, "hata");
    } else if (d.size > 10 * 1024 * 1024) {
      bildir(`${d.name}: dosya 10 MB'tan büyük.`, "hata");
    } else {
      if (!analizAcik.bak()) {
        analizler.yaz(analizler.bak().filter((a) => !bittiMi(a)));
      }
      if (await gonder(null, () => api("POST", "/api/belgeler?" +
        new URLSearchParams({ ad: d.name, hesap }), null, d))) {
        analizAcik.yaz(true);
      }
    }
  }
}

// ==== ilerleme penceresi =================================================
// Okuma ve kurallar saniyenin altında biter; asıl süre yapay zekânındır.
const analizOrani = (a) => (a.asama === "BITTI" ? 1
  : a.toplam ? (a.toplam - a.kalan) / a.toplam : 0);
const sureMetni = (sn) => (sn == null ? "süre hesaplanıyor"
  : sn < 60 ? "bir dakikadan az kaldı"
    : `yaklaşık ${Math.round(sn / 60)} dakika kaldı`);
const ASAMALAR = {
  SIRADA: () => "Sırada bekliyor",
  OKUNUYOR: () => "Belge okunuyor",
  YAPAY_ZEKA: (a) => "Yapay zekâ kalan işyerlerini inceliyor, "
    + sureMetni(a.tahmini_sn),
  BITTI: (a) => (a.toplam ? `${a.toplam} işlemin tamamı sınıflandırıldı`
    + (a.mukerrer ? `; ${a.mukerrer} işlem başka belgeden zaten kayıtlıydı`
      : "") : "Bu belgedeki işlemler zaten kayıtlıydı"),
  MODEL_YOK: (a) => MODEL_YOK_METNI(a.kalan),
  HATA: (a) => a.mesaj.replace(a.ad + ": ", ""),
};
function analizSatiri(a) {
  const say = (n, ad) => n > 0 && h("li", {}, h("b", {}, n), " " + ad);
  const oran = analizOrani(a);
  return h("li", { class: "analiz " + a.asama },
    h("header", {}, h("b", {}, a.ad), a.asama !== "HATA"
      && h("strong", {}, yuzde(Math.floor(oran * 100) / 100))),
    a.asama !== "HATA" && h("div", { role: "progressbar",
      "aria-label": a.ad, "aria-valuemin": 0, "aria-valuemax": 100,
      "aria-valuenow": Math.floor(oran * 100) }, cubuk(oran)),
    h("p", {}, ASAMALAR[a.asama](a)),
    a.toplam > 0 && h("ul", {}, say(a.kural, "kurallarla"),
      say(a.hafiza, "önceki kararlardan"), say(a.model, "yapay zekâyla"),
      say(a.kalan, "bekliyor")));
}
function analizPenceresi() {
  if (!analizAcik()) return null;
  const kapat = () => analizAcik.yaz(false);
  return pencere(h("div", { class: "analizler" },
    h("h2", {}, () => (analizler().every(bittiMi) ? "Analiz tamamlandı"
      : "Ekstreniz analiz ediliyor")),
    h("ul", { "aria-live": "polite" }, () => analizler().map(analizSatiri)),
    h("div", { class: "dugmeler" }, () => (analizler().every(bittiMi)
      ? [analizler().some((a) => a.asama !== "HATA") && h("button", {
        class: "ana", onclick: () => { kapat(); location.hash = "ana"; } },
      "Analizi gör"),
      h("button", { class: "ikincil", onclick: kapat }, "Kapat")]
      : h("button", { class: "ikincil", onclick: kapat },
        "Arka planda sürdür")))), kapat);
}
function analizRozeti() {
  const suren = analizler().filter((a) => !bittiMi(a));
  if (!suren.length || analizAcik()) return null;
  const toplam = suren.reduce((t, a) => t + (a.toplam ?? 0), 0);
  const kalan = suren.reduce((t, a) => t + (a.kalan ?? 0), 0);
  return h("button", { class: "rozet", onclick: () => analizAcik.yaz(true) },
    simge("yildiz"), "Analiz " + yuzde(toplam
      ? Math.floor((toplam - kalan) / toplam * 100) / 100 : 0));
}

// ==== maaş penceresi =====================================================
// Ekstreden maaş çıkmayan her ay için bir kez sorar.
function maasPenceresi() {
  const m = maasSorulari()[0];
  if (!m || analizAcik()) return null;      // pencereler üst üste binmesin
  const sonraki = () => maasSorulari.yaz(maasSorulari.bak().slice(1));
  const tutar = paraGirdisi(m.kurus || null, { id: "maas-tutar",
    autofocus: true, oninput: () => form.querySelectorAll("[name=aday]")
      .forEach((a) => { a.checked = false; }) });
  const herAy = h("input", { type: "checkbox" });
  const kaydet = async (dugme, kurus) => {
    const aday = kurus === undefined
      && form.querySelector("[name=aday]:checked")?.value;
    const tamam = await gonder(dugme, () => api("PUT", "/api/maas",
      aday ? { ay: m.ay, islem: aday }
        : { ay: m.ay, kurus: kurus ?? girdidenKurus(tutar),
          her_ay: herAy.checked }));
    if (!tamam) return;
    bildir(`${ayAdi(m.ay)} maaşı kaydedildi.`);
    if (!aday && herAy.checked) maasSorulari.yaz([]); else sonraki();
    tazele();
  };
  const form = h("form", { onsubmit: (o) => {
    o.preventDefault(); kaydet(o.submitter);
  } },
    h("h2", {}, `${ayAdi(m.ay)} maaşınız`),
    h("p", {}, m.kaynak === "EKSIK"
      ? "Yüklenen ekstrede maaş satırı bulunamadı. Gelirinizin doğru "
        + "görünmesi için bu ayın maaşını girin."
      : "Bu ay için kayıtlı maaşı değiştirin."),
    m.adaylar.length > 0 && h("fieldset", {},
      h("legend", {}, "Bu gelirlerden biri maaşınız mı?"),
      m.adaylar.map((a) => h("label", { class: "aday" },
        h("input", { type: "radio", name: "aday", value: a.id,
          onchange: () => { tutar.value = ""; } }),
        h("span", {}, a.aciklama, h("small", {}, gun(a.tarih))),
        h("b", {}, tl(a.kurus))))),
    alan(m.adaylar.length ? "Hiçbiri değilse tutarı yazın (₺)"
      : "Net maaş (₺)", tutar),
    h("label", { class: "onay" }, herAy,
      "Maaşın yazmadığı diğer aylarda da bu tutarı kullan"),
    h("div", { class: "dugmeler" },
      h("button", { class: "ana" }, "Kaydet"),
      h("button", { type: "button", class: "ikincil",
        onclick: (o) => kaydet(o.target, 0) }, "Maaşım yok"),
      h("button", { type: "button", class: "sade", onclick: sonraki },
        "Daha sonra")));
  return pencere(form, sonraki);
}
function pencere(icerik, kapat) {
  const d = h("dialog", { oncancel: (o) => { o.preventDefault(); kapat(); } },
    icerik);
  queueMicrotask(() => { if (d.isConnected) d.showModal(); });
  return d;
}
// ==== kategori penceresi: dairede tıklanan dilimin harcamaları ===========
async function kategoriyiAc(kategori) {
  const { donem: ay } = pano.bak();
  try {
    const v = await api("GET", `/api/islemler?donem=${ay}`);
    // `harcama`: iade ve kendi hesaplarınız arası aktarım dilime girmez.
    kategoriDetayi.yaz({ kategori, ay, liste: v.islemler.filter((i) =>
      i.harcama && (i.kategori ?? "SINIFLANDIRILMAMIS") === kategori)
      .sort((a, b) => a.kurus - b.kurus) });
  } catch (hata) { hataGoster(hata); }
}
function kategoriPenceresi() {
  const k = kategoriDetayi();
  if (!k || !kullanici()) return null;
  const kapat = () => kategoriDetayi.yaz(null);
  const d = pencere(h("div", { class: "kategori-detay" },
    h("h2", {}, nokta(k.kategori), katAdi(k.kategori)),
    h("p", {}, `${ayAdi(k.ay)} · ${k.liste.length} harcama · `,
      h("b", {}, tl(-k.liste.reduce((t, i) => t + i.kurus, 0)))),
    h("ul", { tabindex: 0, "aria-label": "Harcamalar" }, k.liste.map((i) =>
      h("li", {}, h("span", {}, i.aciklama, h("small", {}, gun(i.tarih))),
        h("b", {}, tl(-i.kurus))))),
    h("div", { class: "dugmeler" },
      h("button", { class: "ana", autofocus: true, onclick: kapat }, "Kapat"),
      h("button", { class: "ikincil", onclick: () => {
        arama.yaz(""); suzgec.yaz(k.kategori); location.hash = "islem";
      } }, "İşlemlerde düzelt"))), kapat);
  d.addEventListener("click", (o) => {           // dışarı tıklayınca kapan
    const r = d.getBoundingClientRect();
    if (o.target === d && (o.clientX < r.left || o.clientX > r.right
      || o.clientY < r.top || o.clientY > r.bottom)) kapat();
  });
  return d;
}
const maasiDuzenle = (m) => maasSorulari.yaz([m]);

// ==== giriş ekranı =======================================================
function girisEkrani() {
  const kip = sinyal("giris");
  const cizim = h("svg", { viewBox: "0 0 260 180", class: "cizim",
    "aria-hidden": "true" },
    h("ellipse", { cx: 130, cy: 160, rx: 112, ry: 12, fill: "#e3ebfd" }),
    h("rect", { x: 48, y: 22, width: 118, height: 132, rx: 14, fill: "#d5e2ff" }),
    h("rect", { x: 58, y: 34, width: 98, height: 108, rx: 8, fill: "#fff" }),
    h("rect", { x: 68, y: 44, width: 46, height: 7, rx: 3.5, fill: "#2f6bf2" }),
    [[70, 30, "#9cbcff"], [88, 46, "#8b5fe0"], [106, 36, "#9cbcff"],
      [124, 62, "#2f6bf2"]].map(([x, b, f]) => h("rect",
      { x, y: 128 - b, width: 12, height: b, rx: 3, fill: f })),
    h("circle", { cx: 198, cy: 58, r: 27, fill: "#26b3e8" }),
    h("path", { d: "M198 58V31a27 27 0 0 1 25 37z", fill: "#dd4fae" }),
    h("path", { d: "M198 58l25 10a27 27 0 0 1-34 15z", fill: "#f5a623" }),
    h("rect", { x: 156, y: 106, width: 84, height: 52, rx: 8, fill: "#2f6bf2" }),
    h("rect", { x: 156, y: 117, width: 84, height: 9, fill: "#1d4cc0" }),
    h("rect", { x: 165, y: 138, width: 26, height: 7, rx: 3, fill: "#a9c4ff" }),
    [146, 137, 128].map((y) => h("ellipse", { cx: 40, cy: y, rx: 21, ry: 8,
      fill: "#f5a623", stroke: "#d98a0b" })));
  return h("div", { class: "giris" },
    h("aside", {}, marka(), h("p", {}, "Gelir ve giderlerinizi analiz edin, "
      + "harcamalarınızı akıllı şekilde yönetin."), cizim),
    h("main", {}, () => ({ giris: girisFormu, kayit: kayitFormu,
      yenile: yenileFormu })[kip()](kip)));
}
const marka = () => h("div", { class: "marka" },
  h("img", { src: "logo.svg", alt: "" }), "Kişisel Finans Ajanı");

function kimlikFormu(baslik, alt, alanlar, dugme, gonderilen, ...ek) {
  const hata = h("p", { class: "form-hata", role: "alert" });
  return h("form", { class: "kimlik", onsubmit: async (o) => {
    o.preventDefault();
    const d = o.submitter, v = Object.fromEntries(new FormData(o.target));
    hata.textContent = "";
    if (d) d.disabled = true;
    try { await gonderilen(v); }
    catch (e) { hata.textContent = e.message; }
    finally { if (d) d.disabled = false; }
  } }, h("h1", {}, baslik), h("p", {}, alt), alanlar, hata,
    h("button", { class: "ana" }, dugme), ek);
}
function simgeliGirdi(simgeAdi, ozellik) {
  const girdi = h("input", { required: true, "aria-label": ozellik.placeholder,
    ...ozellik });
  return h("div", { class: "simgeli" }, simge(simgeAdi), girdi,
    ozellik.type === "password" && h("button", { type: "button", class: "goz",
      "aria-label": "Şifreyi göster", onclick: () => {
        girdi.type = girdi.type === "password" ? "text" : "password";
      } }, simge("goz")));
}
const adAlani = () => simgeliGirdi("kisi", { name: "kullanici_adi",
  placeholder: "Kullanıcı adı", autocomplete: "username",
  autocapitalize: "none", maxlength: 32 });
const sifreAlani = (yer, tam) => simgeliGirdi("kilit", { name: "parola",
  type: "password", placeholder: yer, autocomplete: tam,
  minlength: tam === "new-password" ? 8 : null, maxlength: 128 });
const ayrac = () => h("div", { class: "ayrac" }, "veya");

function oturumuBaslat(y) {
  donem.yaz(null);
  bildirimler.yaz([]);
  okunmamis.yaz(false);
  maasSorulari.yaz([]);
  analizler.yaz([]);
  analizAcik.yaz(false);
  if (y.kurtarma_kodu) kurtarmaKodu.yaz(y.kurtarma_kodu);
  kullanici.yaz(y.kullanici);
}
const girisFormu = (kip) => kimlikFormu("Hesabınıza giriş yapın",
  "Devam etmek için bilgilerinizi girin.",
  [adAlani(), sifreAlani("Şifre", "current-password"),
    h("div", { class: "satir" },
      h("label", { class: "onay" }, h("input", { type: "checkbox",
        name: "hatirla" }), "Beni hatırla"),
      h("button", { type: "button", class: "baglanti",
        onclick: () => kip.yaz("yenile") }, "Şifremi unuttum?"))],
  "Giriş Yap",
  async (v) => oturumuBaslat(await api("POST", "/api/giris",
    { ...v, hatirla: v.hatirla === "on" })),
  ayrac(), h("button", { type: "button", class: "ikincil",
    onclick: () => kip.yaz("kayit") }, "Yeni hesap oluştur"));

const kayitFormu = (kip) => kimlikFormu("Yeni hesap oluşturun",
  "Verileriniz yalnızca bu bilgisayarda saklanır.",
  [simgeliGirdi("kisi", { name: "ad_soyad", placeholder: "Ad soyad",
    autocomplete: "name", maxlength: 80 }), adAlani(),
  simgeliGirdi("belge", { name: "eposta", type: "email", required: false,
    placeholder: "E-posta (isteğe bağlı)", autocomplete: "email" }),
  sifreAlani("Şifre (en az 8 karakter)", "new-password")],
  "Hesap Oluştur",
  async (v) => oturumuBaslat(await api("POST", "/api/kayit", v)),
  ayrac(), h("button", { type: "button", class: "ikincil",
    onclick: () => kip.yaz("giris") }, "Zaten hesabım var"));

const yenileFormu = (kip) => kimlikFormu("Şifrenizi yenileyin",
  "Kayıt olurken size gösterilen kurtarma kodunu girin.",
  [adAlani(), simgeliGirdi("kilit", { name: "kurtarma_kodu",
    placeholder: "Kurtarma kodu", autocomplete: "off" }),
  sifreAlani("Yeni şifre (en az 8 karakter)", "new-password")],
  "Şifreyi Yenile",
  async (v) => {
    const y = await api("POST", "/api/sifre-yenile", v);
    kurtarmaKodu.yaz(y.kurtarma_kodu);
    kip.yaz("giris");
    bildir("Şifreniz yenilendi, giriş yapabilirsiniz.");
  },
  h("button", { type: "button", class: "sade",
    onclick: () => kip.yaz("giris") }, "Girişe dön"));

const kodPenceresi = () => kurtarmaKodu() && pencere(h("div", {},
  h("h2", {}, "Kurtarma kodunuz"),
  h("p", {}, "Şifrenizi unutursanız hesabınızı yalnızca bu kodla "
    + "açabilirsiniz. Kod bir daha gösterilmeyecek, bir yere not edin."),
  h("output", { class: "kod" }, kurtarmaKodu()),
  h("div", { class: "dugmeler" }, h("button", { class: "ana",
    onclick: () => kurtarmaKodu.yaz(null) }, "Not ettim"))), () => {});

// ==== sayfalar ===========================================================
const degisim = (d, artisIyi) => d == null ? null : h("small",
  { class: (d >= 0) === artisIyi ? "iyi" : "kotu" },
  simge(d >= 0 ? "yukari" : "asagi"),
  `%${Math.abs(d).toLocaleString("tr-TR", { maximumFractionDigits: 1 })} `
    + (d >= 0 ? "artış, geçen aya göre" : "azalış, geçen aya göre"));

const MAAS_METNI = {
  ELLE: "maaş elle girildi", VARSAYILAN: "varsayılan maaşla",
  EKSTRE: "maaş ekstreden okundu", ISARETLI: "maaş ekstrede işaretli",
};
// Silme yalnızca kullanıcının onayıyla: iki kopyayı makine bulur, insan siler.
function tekrarSeridi() {
  const t = tekrarlar();
  if (!t?.adet) return null;
  return h("div", { class: "serit" },
    `${t.adet} işlem iki kez kayıtlı görünüyor; gideriniz ${tl(t.gider)} `
    + "fazla çıkıyor olabilir.", h("button", { class: "ikincil",
      onclick: async (o) => {
        const dugme = o.currentTarget;
        if (!confirm(`${t.adet} işlemin fazla kopyası silinecek; birer `
          + "kopyası kalacak. Bu işlem geri alınamaz. Devam edilsin mi?")) {
          return;
        }
        if (await gonder(dugme, () => api("POST", "/api/tekrarlar/kaldir"))) {
          bildir("Fazla kopyalar silindi.");
          tazele();
        }
      } }, "Tekrarları kaldır"));
}
function maasSeridi(p) {
  if (!p.maas.sorulmali || !p.islem_sayisi) return null;
  return h("div", { class: "serit" },
    `${ayAdi(p.donem)} ekstresinde maaş bulunamadı; gelir eksik görünüyor `
    + "olabilir.", h("button", { class: "ikincil",
      onclick: () => maasiDuzenle(p.maas) }, "Maaş gir"));
}
const dilimListesi = (p, secili) => h("ul", { class: "dilimler" },
  p.dilimler.map((d) => h("li", { onclick: () => kategoriyiAc(d.kategori),
    onmouseenter: () => secili.yaz(d.kategori),
    onmouseleave: () => secili.yaz(null) },
    nokta(d.kategori), h("span", {}, katAdi(d.kategori)),
    h("b", {}, tl(d.kurus)), h("em", {}, yuzde(d.oran)))));

function anaSayfa() {
  const p = pano();
  if (!p) return null;
  if (!p.islem_sayisi && p.aylar.length <= 1) return kart(null, bos(
    "Henüz ekstre yüklemediniz. Bankanızdan indirdiğiniz CSV veya PDF "
    + "ekstresini yükleyin; işlemler kendiliğinden kategorilere ayrılsın.",
    h("button", { class: "ana", onclick: dosyaSec }, "Ekstre Yükle")));
  const secili = sinyal(null), oran = p.limit ? p.gider / p.limit : null;
  const ozet = (s, baslik, alt, deger) => h("li", {}, simge(s),
    h("span", {}, baslik, h("small", {}, alt)), h("b", {}, deger));
  return [tekrarSeridi, maasSeridi(p),
    h("div", { class: "kutular" },
      h("section", { class: "kutu yesil" }, h("h2", {}, "Toplam Gelir"),
        h("strong", {}, tl(p.gelir)), degisim(p.gelir_degisimi, true),
        p.maas.kaynak !== "EKSIK" && h("button", { class: "baglanti",
          onclick: p.maas.kaynak === "EKSTRE" ? null
            : () => maasiDuzenle(p.maas), disabled:
            p.maas.kaynak === "EKSTRE" }, MAAS_METNI[p.maas.kaynak])),
      h("section", { class: "kutu kirmizi" }, h("h2", {}, "Toplam Gider"),
        h("strong", {}, tl(p.gider)), degisim(p.gider_degisimi, false)),
      h("section", { class: "kutu mavi" }, h("h2", {}, "Net Bakiye"),
        h("strong", {}, tl(p.net)), h("small", {}, "gelir − gider")),
      h("section", { class: "kutu mor" }, h("h2", {}, "Bütçe Kullanımı"),
        oran == null
          ? [h("strong", {}, "—"), h("a", { href: "#butce" }, "Limit belirle")]
          : [h("strong", {}, yuzde(oran)),
            cubuk(oran, oran > 1 ? "#d64545" : null),
            h("small", { class: oran > 1 ? "kotu" : "" },
              `${tl(p.gider)} / ${tl(p.limit)}`)])),
    h("div", { class: "izgara2" },
      kart("Harcama Dağılımı", p.dilimler.length
        ? h("div", { class: "dagilim" }, halka(p, secili, kategoriyiAc),
          dilimListesi(p, secili))
        : bos("Bu ayda harcama yok.")),
      kart("Aylık Özet", h("ul", { class: "ozet" },
        p.en_yuksek && ozet("yukari", "En yüksek harcama",
          `${gun(p.en_yuksek.tarih)} · ${p.en_yuksek.aciklama}`,
          tl(-p.en_yuksek.kurus)),
        p.en_dusuk && ozet("asagi", "En düşük harcama",
          `${gun(p.en_dusuk.tarih)} · ${p.en_dusuk.aciklama}`,
          tl(-p.en_dusuk.kurus)),
        ozet("butce", "Ortalama günlük harcama", null, tl(p.gunluk_ortalama)),
        ozet("islem", "Toplam işlem sayısı", null, p.islem_sayisi),
        p.kendi_transferi > 0 && ozet("cikis", "Kendi hesaplarınıza",
          "gidere sayılmadı", tl(p.kendi_transferi))))),
    h("div", { class: "izgara2" },
      kart("Son İşlemler", islemTablosu(p.son_islemler),
        h("a", { href: "#islem" }, "Tümünü gör")),
      kart("Hızlı İşlemler", h("div", { class: "hizli" },
        h("button", { class: "ikincil", onclick: dosyaSec }, simge("belge"),
          "Belge Yükle"),
        h("a", { class: "dugme yesil", href: raporYolu(p) }, simge("rapor"),
          "Rapor Oluştur"))))];
}
const raporYolu = (p) => `/api/rapor.pdf?donem=${p.donem}`;

function islemTablosu(liste, duzenle) {
  if (!liste.length) return bos("Gösterilecek işlem yok.");
  return h("div", { class: "tablo-kap" }, h("table", { class: "islemler" },
    h("thead", {}, h("tr", {}, h("th", {}, "Tarih"), h("th", {}, "Açıklama"),
      h("th", {}, "Kategori"), h("th", { class: "sag" }, "Tutar"))),
    h("tbody", {}, liste.map((i) => h("tr", {},
      h("td", { class: "dar" }, gun(i.tarih)),
      h("td", { class: "aciklama" }, i.aciklama),
      h("td", { class: "dar" }, duzenle ? kategoriSecici(i)
        : [nokta(i.kategori ?? "SINIFLANDIRILMAMIS"),
          katAdi(i.kategori ?? "SINIFLANDIRILMAMIS")]),
      h("td", { class: "sag dar " + (i.kurus < 0 ? "kotu" : "iyi") },
        tl(i.kurus)))))));
}
const kategoriSecici = (i) => h("select", { class: "secim kucuk"
  + (i.kategori ? "" : " bilinmeyen"),
  "aria-label": `${i.aciklama} kategorisi`,
  onchange: async (o) => {
    const tamam = await gonder(o.target, () => api("PUT",
      `/api/islemler/${i.id}/kategori`, { kategori: o.target.value }));
    if (!tamam) o.target.value = i.kategori ?? "";
  } },
  !i.kategori && h("option", { value: "", selected: true, disabled: true },
    "Sınıflandırılmamış"),
  Object.keys(KATEGORILER).filter((k) => k !== "SINIFLANDIRILMAMIS").map((k) =>
    h("option", { value: k, selected: k === i.kategori }, katAdi(k))));

const arama = sinyal(""), suzgec = sinyal("");
function islemSayfasi() {
  const bilinmeyen = () => (islemler()?.islemler ?? [])
    .filter((i) => !i.kategori).length;
  return [tekrarSeridi, kart(null, [
    h("div", { class: "araclar" },
      h("input", { type: "search", placeholder: "Açıklamada ara",
        "aria-label": "Açıklamada ara", value: arama.bak(),
        oninput: (o) => arama.yaz(o.target.value) }),
      h("select", { class: "secim", "aria-label": "Kategori süzgeci",
        onchange: (o) => suzgec.yaz(o.target.value) },
        h("option", { value: "" }, "Tüm kategoriler"),
        Object.keys(KATEGORILER).map((k) => h("option", { value: k,
          selected: k === suzgec.bak() }, katAdi(k)))),
      () => islemler()?.geri_alinabilir && h("button", { class: "ikincil",
        onclick: (o) => gonder(o.currentTarget, () =>
          api("POST", "/api/geri-al")) }, simge("geri"), "Düzeltmeyi geri al"),
      () => bilinmeyen() > 0 && analizler().every(bittiMi) && h("button", { class: "ikincil",
        onclick: (o) => gonder(o.currentTarget, async () => {
          await kalanlariSurdur(true);
        }) }, simge("yildiz"), `${bilinmeyen()} işlem bekliyor, yeniden dene`)),
    () => {
      const v = islemler();
      if (!v) return null;
      const aranan = arama().toLocaleLowerCase("tr");
      return islemTablosu(v.islemler.filter((i) =>
        i.aciklama.toLocaleLowerCase("tr").includes(aranan)
        && (!suzgec() || (i.kategori ?? "SINIFLANDIRILMAMIS") === suzgec())),
        true);
    }])];
}

const DURUMLAR = { TAMAMLANDI: "Tamamlandı", ANALIZ: "Analiz ediliyor",
  KONTROL: "Kontrol gerekli", HATA: "Okunamadı" };
function belgeSayfasi() {
  const hesap = h("input", { type: "text", maxlength: 40,
    placeholder: "Otomatik (bankaya göre)" });
  const alanEl = h("div", { class: "birak",
    ondragover: (o) => { o.preventDefault(); alanEl.classList.add("ustunde"); },
    ondragleave: () => alanEl.classList.remove("ustunde"),
    ondrop: (o) => {
      o.preventDefault();
      alanEl.classList.remove("ustunde");
      yukle([...o.dataTransfer.files], hesap.value);
    } }, simge("bulut", "simge buyuk"),
    h("p", {}, "Dosyalarınızı buraya sürükleyin veya"),
    h("button", { class: "ana", onclick: () => {
      const g = h("input", { type: "file", multiple: true,
        accept: ".csv,.pdf", onchange: () => yukle([...g.files], hesap.value) });
      g.click();
    } }, "Dosya Seçin"),
    h("small", {}, "CSV ve PDF ekstreleri desteklenir (en fazla 10 MB)"));
  const say = (l, d) => l.filter((b) => b.durum === d).length;
  return [tekrarSeridi, h("div", { class: "izgara2" },
    h("div", {}, alanEl, h("div", { class: "hesap-alani" }, alan("Hesap adı",
      hesap, "Aynı bankada iki hesabınız varsa ayırt etmek için doldurun."))),
    kart("Analiz Durumu", () => {
      const l = belgeler() ?? [];
      return h("ul", { class: "durumlar" },
        h("li", { class: "TOPLAM" }, "Toplam yüklenen",
          h("b", {}, `${l.length} belge`)),
        Object.keys(DURUMLAR).map((d) => h("li", { class: d }, DURUMLAR[d],
          h("b", {}, `${say(l, d)} belge`))));
    })),
  kart("Yüklenen Belgeler", () => {
    const l = belgeler();
    if (!l) return null;
    if (!l.length) return bos("Henüz belge yok.");
    return h("div", { class: "tablo-kap" }, h("table", {},
      h("thead", {}, h("tr", {}, ["Dosya Adı", "Tür", "Yüklenme Tarihi",
        "Durum", "İşlemler"].map((b) => h("th", {}, b)))),
      h("tbody", {}, l.map((b) => h("tr", {}, h("td", {}, b.ad,
        b.not && h("small", { class: "not" }, b.not.replace(b.ad + ": ", ""))),
      h("td", {}, b.tur), h("td", { class: "dar" }, b.zaman && an(b.zaman)),
      h("td", { class: "dar" }, h("span", { class: "durum " + b.durum },
        DURUMLAR[b.durum])),
      h("td", {}, ["HATA", "KONTROL"].includes(b.durum)
        && h("button", { class: "baglanti", onclick: (o) =>
          gonder(o.target, () => api("POST",
            `/api/belgeler/${b.id}/yeniden`)) }, "Yeniden dene"),
      // Notu olan tamamlanmış belge: bazı satırları başka hesapta bulundu.
      b.durum === "TAMAMLANDI" && b.not && h("button", { class: "baglanti",
        onclick: (o) => gonder(o.target, () => api("POST",
          `/api/belgeler/${b.id}/yeniden`)) }, "Yine de hepsini ekle")))))));
  })];
}

function raporSayfasi() {
  const p = pano();
  if (!p) return null;
  const secili = sinyal(null);
  return [maasSeridi(p), kart(null, p.dilimler.length
    ? h("div", { class: "rapor" }, halka(p, secili, kategoriyiAc),
      h("div", { class: "tablo-kap" }, h("table", {},
        h("thead", {}, h("tr", {}, h("th", {}, "Kategori"),
          h("th", { class: "sag" }, "Tutar"), h("th", { class: "sag" },
            "Yüzde"), h("th", {}))),
        h("tbody", {}, p.dilimler.map((d) => h("tr", { class: "tiklanir",
          onclick: () => kategoriyiAc(d.kategori),
          onmouseenter: () => secili.yaz(d.kategori),
          onmouseleave: () => secili.yaz(null) },
          h("td", {}, nokta(d.kategori), katAdi(d.kategori)),
          h("td", { class: "sag dar" }, tl(d.kurus)),
          h("td", { class: "sag" }, yuzde(d.oran)),
          h("td", { class: "genis" }, cubuk(d.oran, katRengi(d.kategori)))))),
        h("tfoot", {}, h("tr", {}, h("td", {}, "Toplam"),
          h("td", { class: "sag dar" }, tl(p.gider)),
          h("td", { class: "sag" }, "%100"), h("td", {}))))))
    : bos("Bu ayda harcama yok.")),
  kart("Kategori Trendleri", () => egilim() && trendler(egilim()),
    h("small", {}, "son 6 ay; her kartın ölçeği kendine göredir"))];
}

function butceSayfasi() {
  const l = limitler();
  if (!l) return null;
  const kodlar = Object.keys(KATEGORILER).filter((k) =>
    !["GELIR", "TRANSFER", "SINIFLANDIRILMAMIS"].includes(k));
  const girdiler = {};
  const satir = (kod, ad) => {
    girdiler[kod] = paraGirdisi(l[kod], { placeholder: "limit yok",
      "aria-label": `${ad} limiti` });
    return h("li", {}, h("span", {}, kod !== "TOPLAM" && nokta(kod), ad), () => {
      const p = pano();
      if (!p) return null;
      const harcanan = kod === "TOPLAM" ? p.gider
        : p.dilimler.find((d) => d.kategori === kod)?.kurus ?? 0;
      const oran = l[kod] ? harcanan / l[kod] : 0;
      return [cubuk(oran, oran > 1 ? "#d64545" : oran >= 0.8 ? "#f5a623" : null),
        h("small", { class: oran > 1 ? "kotu" : "" }, `${tl(harcanan)} harcandı`
          + (oran > 1 ? `, limit ${tl(harcanan - l[kod])} aşıldı`
            : l[kod] ? `, ${tl(l[kod] - harcanan)} kaldı` : ""))];
    }, girdiler[kod]);
  };
  return kart("Aylık limitler", h("form", { onsubmit: (o) => {
    o.preventDefault();
    gonder(o.submitter, async () => {
      const v = {};
      for (const [k, g] of Object.entries(girdiler)) {
        const kurus = girdidenKurus(g, 0);
        if (kurus) v[k] = kurus;
      }
      await api("PUT", "/api/butce", v);
      bildir("Limitler kaydedildi.");
    });
  } }, h("ul", { class: "limitler" }, satir("TOPLAM", "Toplam bütçe"),
    kodlar.map((k) => satir(k, katAdi(k)))),
  h("button", { class: "ana" }, "Kaydet")));
}

function hedefSayfasi() {
  const ad = h("input", { type: "text", required: true, maxlength: 60,
    placeholder: "Örn. Tatil" }), tutar = paraGirdisi(null),
    biriken = paraGirdisi(null), tarih = h("input", { type: "date" });
  return h("div", { class: "izgara2" }, kart("Hedefleriniz", () => {
    const l = hedefler();
    if (!l) return null;
    if (!l.length) return bos("Henüz hedef eklemediniz.");
    return h("ul", { class: "hedefler" }, l.map((x) => {
      const g = paraGirdisi(x.biriken, { "aria-label": `${x.ad} birikimi` });
      return h("li", {}, h("header", {}, h("b", {}, x.ad), h("small", {},
        x.son_tarih && `${gun(x.son_tarih)} tarihine kadar`),
      h("button", { class: "sade", "aria-label": `${x.ad} hedefini sil`,
        onclick: (o) => confirm(`"${x.ad}" hedefi silinsin mi?`)
          && gonder(o.currentTarget, () =>
            api("DELETE", `/api/hedefler/${x.id}`)) }, simge("cop"))),
      cubuk(x.oran, x.oran >= 1 ? "#4fb866" : null),
      h("small", {}, `${tl(x.biriken)} / ${tl(x.tutar)} · ${yuzde(x.oran)}`),
      h("form", { class: "satir-form", onsubmit: (o) => {
        o.preventDefault();
        gonder(o.submitter, () => api("PUT", `/api/hedefler/${x.id}`,
          { biriken: girdidenKurus(g) }));
      } }, g, h("button", { class: "ikincil" }, "Birikimi güncelle")));
    }));
  }), kart("Yeni hedef", h("form", { onsubmit: (o) => {
    o.preventDefault();
    const f = o.target;
    gonder(o.submitter, async () => {
      await api("POST", "/api/hedefler", { ad: ad.value,
        tutar: girdidenKurus(tutar), biriken: girdidenKurus(biriken, 0),
        son_tarih: tarih.value });
      f.reset();
    });
  } }, alan("Hedefin adı", ad), alan("Hedef tutar (₺)", tutar),
  alan("Şu ana kadar biriken (₺)", biriken), alan("Son tarih", tarih),
  h("button", { class: "ana" }, "Hedef Ekle"))));
}

function ayarSayfasi() {
  const a = ayarlar(), k = kullanici.bak();
  if (!a) return null;
  const maas = paraGirdisi(a.varsayilan_maas, { placeholder: "belirtilmedi" });
  const ibanlar = h("textarea", { rows: 3, value: a.ibanlar.join("\n"),
    placeholder: "TR…", spellcheck: "false" });
  return h("div", { class: "izgara2" }, kart("Ayarlar", h("form", {
    onsubmit: (o) => {
      o.preventDefault();
      gonder(o.submitter, async () => {
        await api("PUT", "/api/ayarlar", { ibanlar: ibanlar.value,
          varsayilan_maas: girdidenKurus(maas, null) });
        bildir("Ayarlar kaydedildi.");
      });
    } },
  alan("Varsayılan aylık maaş (₺)", maas, "Ekstrede maaş yazmayan aylarda "
    + "bu tutar gelire eklenir. Boş bırakırsanız her seferinde sorulur."),
  alan("Kendi IBAN'larınız", ibanlar, "Her satıra bir tane. Bu hesaplara "
    + "yaptığınız transferler gider sayılmaz."),
  h("button", { class: "ana" }, "Kaydet"))),
  kart("Hesabınız", h("dl", {}, h("dt", {}, "Ad soyad"), h("dd", {}, k.ad_soyad),
    h("dt", {}, "Kullanıcı adı"), h("dd", {}, k.kullanici_adi),
    h("dt", {}, "E-posta"), h("dd", {}, k.eposta || "—"))));
}

// ==== çerçeve ============================================================
const SAYFALAR = {
  ana: ["Ana Sayfa", "ev", () => anaSayfa],
  rapor: ["Raporlar", "rapor", () => raporSayfasi],
  belge: ["Belgelerim", "belge", belgeSayfasi],
  islem: ["İşlemler", "islem", islemSayfasi],
  butce: ["Bütçe", "butce", () => butceSayfasi],
  hedef: ["Hedeflerim", "hedef", hedefSayfasi],
  ayar: ["Ayarlar", "ayar", () => ayarSayfasi],
};
const DONEMLI = ["ana", "rapor", "islem", "butce"];
const etkinSayfa = () => (sayfa() in SAYFALAR ? sayfa() : "ana");

function cerceve() {
  const k = kullanici.bak();
  const harfler = k.ad_soyad.split(" ").filter(Boolean)
    .map((s) => s[0]).filter((_, i, l) => i === 0 || i === l.length - 1)
    .join("").toLocaleUpperCase("tr");
  const zilAcik = sinyal(false);
  const kenar = h("nav", { class: "kenar" }, marka(),
    () => Object.entries(SAYFALAR).map(([kod, [ad, s]]) => h("a", {
      href: "#" + kod, class: "gezinme",
      "aria-current": kod === etkinSayfa() ? "page" : null }, simge(s), ad)),
    h("div", { class: "kimlik-kutusu" },
      h("span", { class: "yuz", "aria-hidden": "true" }, harfler),
      h("div", {}, h("b", {}, k.ad_soyad), h("small", {},
        k.eposta || k.kullanici_adi))),
    h("button", { class: "gezinme", onclick: (o) =>
      gonder(o.currentTarget, async () => {
        await api("POST", "/api/cikis");
        kullanici.yaz(null);
      }) }, simge("cikis"), "Çıkış Yap"));
  etki(() => kenar.classList.toggle("acik", menuAcik()));
  return h("div", { class: "cerceve" }, kenar,
    () => menuAcik() && h("div", { class: "perde",
      onclick: () => menuAcik.yaz(false) }),
    h("main", {}, h("header", { class: "ust" },
      h("button", { class: "sade menu", "aria-label": "Menü",
        onclick: () => menuAcik.yaz(true) }, simge("menu")),
      h("h1", {}, () => SAYFALAR[etkinSayfa()][0]),
      () => DONEMLI.includes(etkinSayfa()) && donemSecici(),
      () => etkinSayfa() === "rapor" && pano()?.islem_sayisi > 0
        && h("a", { class: "dugme", href: raporYolu(pano()) },
          simge("indir"), "Raporu İndir"),
      analizRozeti,
      h("div", { class: "zil" }, h("button", { class: "sade",
        "aria-label": "Bildirimler", onclick: () => {
          zilAcik.yaz(!zilAcik.bak()); okunmamis.yaz(false);
        } }, simge("zil"), () => okunmamis() && h("i", { class: "yeni" })),
      () => zilAcik() && h("div", { class: "zil-liste" },
        bildirimler().length ? bildirimler().map((b) => h("p",
          { class: b.tur }, b.metin, h("small", {}, an(b.zaman))))
          : h("p", {}, "Yeni bildirim yok.")))),
    () => {
      const uret = SAYFALAR[etkinSayfa()][2]();
      return h("div", { class: "icerik" }, uret);
    }), analizPenceresi, maasPenceresi, kategoriPenceresi);
}

document.getElementById("kok").append(h("div", {}, () => {
  const k = kullanici();
  return k === undefined ? null : k ? cerceve() : girisEkrani();
}, kodPenceresi), tostlar);

api("GET", "/api/ben").then((y) => kullanici.yaz(y.kullanici))
  .catch((hata) => { kullanici.yaz(null); hataGoster(hata); });
