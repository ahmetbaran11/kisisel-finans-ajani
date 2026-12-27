// Reaktif çekirdek. Bir sinyal okunduğu yeri HATIRLAR; değeri değişince
// yalnızca onu okuyan ekran parçası yeniden çizilir. Kütüphane yok:
// proje harici bağımlılık almıyor (ADR-0002, ADR-0020).

let etkin = null;
const bekleyen = new Set();

function planla(etki) {
  if (!bekleyen.size) queueMicrotask(bosalt);
  bekleyen.add(etki);
}

function bosalt() {
  const sira = [...bekleyen];
  bekleyen.clear();
  for (const etki of sira) if (etki.canli) etki.kos();
}

export function sinyal(deger) {
  const aboneler = new Set();
  const oku = () => {
    if (etkin) { aboneler.add(etkin); etkin.kaynaklar.add(aboneler); }
    return deger;
  };
  oku.bak = () => deger;                 // abone olmadan oku
  oku.yaz = (yeni) => {
    if (Object.is(yeni, deger)) return;
    deger = yeni;
    aboneler.forEach(planla);
  };
  return oku;
}

export function etki(islev) {
  const e = {
    canli: true, kaynaklar: new Set(), cocuklar: [],
    temizle() {
      e.kaynaklar.forEach((k) => k.delete(e));
      e.kaynaklar.clear();
      // Yeniden çizilen parçanın içindeki eski etkiler de ölmeli, yoksa
      // ekranda olmayan düğümleri güncellemeye devam ederlerdi.
      e.cocuklar.forEach((c) => c.durdur());
      e.cocuklar = [];
    },
    durdur() { e.canli = false; e.temizle(); },
    kos() {
      e.temizle();
      const onceki = etkin;
      etkin = e;
      try { islev(); } finally { etkin = onceki; }
    },
  };
  if (etkin) etkin.cocuklar.push(e);
  e.kos();
  return e;
}

const SVG = new Set(["svg", "path", "circle", "line", "text", "g", "rect",
  "polyline", "title", "ellipse"]);

// h("div", {class: "x", onclick: f}, "metin", dugum, () => reaktif)
// Metin daima metin düğümüdür: ekstreden gelen hiçbir açıklama HTML
// olarak yorumlanmaz.
export function h(ad, ozellikler, ...cocuklar) {
  const el = SVG.has(ad)
    ? document.createElementNS("http://www.w3.org/2000/svg", ad)
    : document.createElement(ad);
  for (const [k, v] of Object.entries(ozellikler ?? {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "value" || k === "checked") el[k] = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  ekle(el, cocuklar);
  return el;
}

function ekle(el, cocuklar) {
  for (const c of cocuklar.flat(Infinity)) {
    if (c == null || c === false) continue;
    if (typeof c === "function") {
      const kap = document.createElement("div");
      kap.className = "parca";
      el.append(kap);
      etki(() => {
        const yeni = document.createDocumentFragment();
        ekle(yeni, [c()]);
        kap.replaceChildren(yeni);
      });
    } else el.append(c);
  }
}

export async function api(yontem, yol, veri, ham) {
  const secenek = { method: yontem, headers: {} };
  if (ham) {
    secenek.body = ham;
    secenek.headers["Content-Type"] = "application/octet-stream";
  } else if (yontem !== "GET") {
    secenek.body = JSON.stringify(veri ?? {});
    secenek.headers["Content-Type"] = "application/json";
  }
  let yanit;
  try {
    yanit = await fetch(yol, secenek);
  } catch {
    throw new Error("Sunucuya ulaşılamadı. Uygulama hâlâ çalışıyor mu?");
  }
  const govde = await yanit.json().catch(() => ({}));
  if (!yanit.ok) {
    const hata = new Error(govde.hata ?? "Beklenmeyen bir hata oluştu.");
    hata.kod = yanit.status;
    throw hata;
  }
  return govde;
}

// ---- biçimler ----------------------------------------------------------
const paraBicimi = new Intl.NumberFormat("tr-TR",
  { style: "currency", currency: "TRY" });
export const tl = (kurus) => paraBicimi.format(kurus / 100);
export const yuzde = (oran) => "%" + Math.round(oran * 100);
export const gun = (iso) => new Date(iso + "T00:00").toLocaleDateString(
  "tr-TR", { day: "numeric", month: "short", year: "numeric" });
export const an = (iso) => new Date(iso).toLocaleString("tr-TR",
  { dateStyle: "short", timeStyle: "short" });
export const ayAdi = (ay, kisa) => new Date(ay + "-01T00:00")
  .toLocaleDateString("tr-TR",
    { month: kisa ? "short" : "long", year: kisa ? "2-digit" : "numeric" });

// "30.000", "30.000,50", "30000.5" -> kuruş; anlaşılmazsa null.
export function kurusaCevir(metin) {
  let m = String(metin).replace(/[\s₺]|TL/gi, "");
  if (m.includes(",")) m = m.replaceAll(".", "").replace(",", ".");
  else if (/^\d{1,3}(\.\d{3})+$/.test(m)) m = m.replaceAll(".", "");
  return /^\d+(\.\d{1,2})?$/.test(m) ? Math.round(Number(m) * 100) : null;
}
export const kurusMetni = (kurus) => kurus == null ? "" :
  (kurus / 100).toLocaleString("tr-TR",
    { minimumFractionDigits: kurus % 100 ? 2 : 0 });

export const KATEGORILER = {
  EGITIM: ["Eğitim", "#2f6bf2"], ULASIM: ["Ulaşım", "#26b3e8"],
  MARKET: ["Market", "#4fb866"], FATURA: ["Faturalar", "#f5a623"],
  SAGLIK: ["Sağlık", "#8b5fe0"], EGLENCE: ["Eğlence", "#dd4fae"],
  YEMEK: ["Yemek", "#e8643c"], GIYIM: ["Giyim", "#14a08d"],
  TAKSIT: ["Taksitler", "#c2375a"],
  KANTIN: ["Kantin", "#c9b037"],
  KIRA: ["Kira", "#a0522d"], DIGER: ["Diğer", "#8394b0"],
  GELIR: ["Gelir", "#1f9254"], TRANSFER: ["Transfer", "#5b6785"],
  SINIFLANDIRILMAMIS: ["Sınıflandırılmamış", "#c3cad8"],
};
export const katAdi = (k) => (KATEGORILER[k] ?? [k])[0];
export const katRengi = (k) => (KATEGORILER[k] ?? ["", "#8394b0"])[1];

const YOLLAR = {
  ev: "M4 11l8-7 8 7v9h-5v-6H9v6H4z",
  rapor: "M5 4h14v16H5zM9 16v-4M12 16V8M15 16v-6",
  belge: "M6 3h8l4 4v14H6zM14 3v4h4M9 13h6M9 17h4",
  islem: "M5 8h13l-3-3M19 16H6l3 3",
  butce: "M4 7h16v12H4zM4 11h16M8 4v3M16 4v3",
  hedef: "M12 12m-8 0a8 8 0 1 0 16 0a8 8 0 1 0-16 0M12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0",
  ayar: "M4 7h10M18 7h2M4 17h2M10 17h10M16 7m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0M8 17m-2 0a2 2 0 1 0 4 0a2 2 0 1 0-4 0",
  cikis: "M10 4H5v16h5M14 8l4 4-4 4M18 12H9",
  zil: "M6 17V11a6 6 0 0 1 12 0v6l1.500 1h-15zM10 21h4",
  kisi: "M12 8m-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0M4 21c1-5 4-7 8-7s7 2 8 7",
  kilit: "M6 11h12v9H6zM8 11V8a4 4 0 0 1 8 0v3",
  goz: "M2 12c3-5 6-7 10-7s7 2 10 7c-3 5-6 7-10 7s-7-2-10-7zM12 12m-3 0a3 3 0 1 0 6 0a3 3 0 1 0-6 0",
  bulut: "M7 18a4.500 4.500 0 0 1-.5-9A6 6 0 0 1 18 8.500a4.800 4.800 0 0 1-.5 9.500M12 21v-9M8.500 15l3.500-3.500 3.500 3.500",
  indir: "M12 4v11M8 11l4 4 4-4M5 20h14",
  yukari: "M5 17l5-6 4 3 5-8M14 6h5v5", asagi: "M5 7l5 6 4-3 5 8M14 18h5v-5",
  menu: "M4 7h16M4 12h16M4 17h16", geri: "M9 7L5 11l4 4M5 11h9a5 5 0 0 1 0 10h-3",
  cop: "M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13",
  yildiz: "M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z",
};
export const simge = (ad, sinif = "simge") => h("svg",
  { viewBox: "0 0 24 24", class: sinif, "aria-hidden": "true" },
  h("path", { d: YOLLAR[ad] }));
