import {
  h, tl, yuzde, katAdi, katRengi, ayAdi, sinyal, etki,
} from "./cekirdek.js";

// Halka grafik. Dilim renkleri tek bilgi taşıyıcısı DEĞİL: her ekranda
// yanında adları ve tutarları yazan bir liste vardır.
export function halka(pano, secili, ac) {
  const r = 70, cevre = 2 * Math.PI * r;
  let kayma = 0;
  const dilimler = pano.dilimler.map((d) => {
    const boy = d.oran * cevre;
    const bosluk = pano.dilimler.length > 1 ? Math.min(1.5, boy / 2) : 0;
    const parca = h("circle", {
      cx: 100, cy: 100, r, fill: "none", stroke: katRengi(d.kategori),
      "stroke-width": 42, "stroke-dasharray": `${boy - bosluk} ${cevre}`,
      "stroke-dashoffset": -kayma, transform: "rotate(-90 100 100)",
      class: "dilim", "data-kategori": d.kategori,
      onmouseenter: () => secili.yaz(d.kategori),
      onmouseleave: () => secili.yaz(null),
      onfocus: () => secili.yaz(d.kategori), onblur: () => secili.yaz(null),
      onclick: () => ac(d.kategori), tabindex: 0, role: "button",
      "aria-label": `${katAdi(d.kategori)} harcamalarını göster`,
      onkeydown: (o) => {
        if (o.key !== "Enter" && o.key !== " ") return;
        o.preventDefault(); ac(d.kategori);
      },
    });
    const aci = ((kayma + boy / 2) / cevre) * 2 * Math.PI - Math.PI / 2;
    kayma += boy;
    const etiket = d.oran >= 0.07 && h("text", {
      x: 100 + r * Math.cos(aci), y: 100 + r * Math.sin(aci) + 2.5,
      class: "dilim-etiket",
    }, yuzde(d.oran));
    return [parca, etiket];
  });
  return h("div", { class: "halka" },
    h("svg", { viewBox: "0 0 200 200", role: "group",
      "aria-label": "Harcamaların kategorilere dağılımı" }, dilimler),
    h("div", { class: "halka-orta" }, () => {
      const d = pano.dilimler.find((x) => x.kategori === secili());
      return [h("span", {}, d ? katAdi(d.kategori) : "Toplam Gider"),
        h("strong", {}, tl(d ? d.kurus : pano.gider))];
    }));
}

// Kategori trendleri. On çizgiyi üst üste bindirmek yerine her kategori
// KENDİ kartındadır: ad ve tutar yazıyla yanında durur, renk ayırt etmek
// için gerekmez. Bir ayın üstüne gelince bütün kartlar o ayı gösterir.
const tam = (kurus) => (kurus / 100).toLocaleString("tr-TR",
  { style: "currency", currency: "TRY", maximumFractionDigits: 0 });
const ILK_KART = 8;

export function trendler(egilim) {
  // Ekstresi yüklenmemiş baştaki aylar "0 harcama" gibi çizilmesin.
  const ilk = egilim.findIndex((a) => a.islem_sayisi > 0);
  const aylar = ilk < 0 ? [] : egilim.slice(ilk);
  const son = aylar.length - 1;
  const deger = (k, i) => aylar[i]?.islem_sayisi
    ? aylar[i].toplamlar[k] ?? 0 : null;             // null: ekstre yok
  const giderler = aylar.map((a) => a.islem_sayisi
    ? Object.values(a.toplamlar).reduce((x, y) => x + y, 0) : null);
  const toplam = {};
  for (const a of aylar) for (const [k, v] of Object.entries(a.toplamlar))
    toplam[k] = (toplam[k] ?? 0) + v;
  const sirali = Object.keys(toplam).sort((a, b) => toplam[b] - toplam[a]);
  if (!sirali.length) return h("p", { class: "bos" }, "Bu aralıkta harcama yok.");
  if (son < 1) return h("p", { class: "bos" }, "Trend görmek için en az iki "
    + "ayın ekstresini yükleyin.");

  const imlec = sinyal(null), hepsi = sinyal(false);
  const birak = () => imlec.yaz(null);
  return h("div", { class: "trend", onpointerleave: birak },
    h("div", { class: "trend-ust" }, sutunlar(aylar, giderler, imlec),
      degisenler(sirali, deger, son)),
    () => h("div", { class: "trend-kartlar" },
      (hepsi() ? sirali : sirali.slice(0, ILK_KART))
        .map((k) => trendKarti(k, aylar, deger, imlec))),
    sirali.length > ILK_KART && (() => h("button", { class: "sade trend-tumu",
      onclick: () => hepsi.yaz(!hepsi.bak()) }, hepsi() ? "Daha az göster"
      : `${sirali.length - ILK_KART} kategori daha göster`)));
}

function sutunlar(aylar, giderler, imlec) {
  const tavan = Math.max(1, ...giderler);
  return h("div", { class: "trend-sutunlar", role: "group",
    "aria-label": "Aylık toplam gider" }, aylar.map((a, i) => {
    const kol = h("button", { type: "button", class: "trend-sutun",
      "aria-label": `${ayAdi(a.ay)}: ${giderler[i] == null ? "ekstre yok"
        : tl(giderler[i])}`,
      onpointerenter: () => imlec.yaz(i), onclick: () => imlec.yaz(i),
      onfocus: () => imlec.yaz(i), onblur: () => imlec.yaz(null) },
    h("b", {}, giderler[i] == null ? "–" : tam(giderler[i])),
    h("i", {}, h("span", {
      style: `height:${((giderler[i] ?? 0) / tavan) * 100}%` })),
    h("small", {}, ayAdi(a.ay, true)));
    etki(() => kol.classList.toggle("secili",
      (imlec() ?? aylar.length - 1) === i));
    return kol;
  }));
}

function degisenler(sirali, deger, son) {
  const farklar = sirali.map((k) => [k, deger(k, son - 1) == null ? 0
    : deger(k, son) - deger(k, son - 1)]).sort((a, b) => b[1] - a[1]);
  const satir = (baslik, [k, fark]) => h("div", { class: "trend-degisen" },
    h("small", {}, baslik), h("b", {},
      h("i", { class: "nokta", style: `background:${katRengi(k)}` }),
      katAdi(k)),
    h("span", { class: fark > 0 ? "kotu" : "iyi" },
      (fark > 0 ? "+" : "−") + tam(Math.abs(fark))));
  const artan = farklar[0], azalan = farklar.at(-1);
  if (artan[1] <= 0 && azalan[1] >= 0) return null;
  return h("div", { class: "trend-degisenler" },
    artan[1] > 0 && satir("Geçen aya göre en çok artan", artan),
    azalan[1] < 0 && satir("Geçen aya göre en çok azalan", azalan));
}

function trendKarti(k, aylar, deger, imlec) {
  const EN = 240, BOY = 62, UST = 7, ALT = 3, KENAR = 6, son = aylar.length - 1;
  const seri = aylar.map((_, i) => deger(k, i));
  const tavan = Math.max(1, ...seri);
  const x = (i) => KENAR + (i * (EN - 2 * KENAR)) / son;
  const y = (v) => UST + (1 - v / tavan) * (BOY - UST - ALT);
  const nokta = seri.map((v, i) => v == null ? null : [x(i), y(v)])
    .filter(Boolean);
  // Yatay teğetli eğri: iki ay arasında olmayan bir tepe uydurmaz.
  const egri = nokta.map(([a, b], i) => {
    if (!i) return `M${a},${b}`;
    const [oa, ob] = nokta[i - 1], orta = (oa + a) / 2;
    return `C${orta},${ob} ${orta},${b} ${a},${b}`;
  }).join("");
  const alan = `${egri}L${nokta.at(-1)[0]},${BOY}L${nokta[0][0]},${BOY}Z`;
  const secili = () => imlec() ?? son;
  return h("article", { class: "trend-kart", style: `--renk:${katRengi(k)}` },
    h("header", {}, h("span", {}, h("i", { class: "nokta",
      style: `background:${katRengi(k)}` }), katAdi(k)),
    () => fark(seri, secili())),
    () => h("strong", {}, seri[secili()] == null ? "ekstre yok"
      : tl(seri[secili()])),
    h("div", { class: "trend-cizim" },
      h("svg", { viewBox: `0 0 ${EN} ${BOY}`, role: "img",
        "aria-label": `${katAdi(k)}: ` + aylar.map((a, i) =>
          `${ayAdi(a.ay)} ${seri[i] == null ? "yok" : tl(seri[i])}`)
          .join(", ") },
      h("path", { d: alan, class: "trend-alan" }),
      h("path", { d: egri, class: "trend-cizgi" }),
      aylar.map((_, i) => h("rect", { x: x(i) - (EN / son) / 2, y: 0,
        width: EN / son, height: BOY, fill: "transparent",
        onpointerenter: () => imlec.yaz(i) }))),
      () => seri[secili()] == null ? null : h("i", { class: "trend-nokta",
        style: `left:${(x(secili()) / EN) * 100}%;`
          + `top:${(y(seri[secili()]) / BOY) * 100}%` })),
    h("footer", {}, h("small", {}, ayAdi(aylar[0].ay, true)),
      () => imlec() != null && imlec() !== 0 && imlec() !== son
        && h("small", {}, ayAdi(aylar[imlec()].ay, true)),
      h("small", {}, ayAdi(aylar[son].ay, true))));
}

function fark(seri, i) {
  const once = i ? seri[i - 1] : null, simdi = seri[i];
  if (once == null || simdi == null || (!once && !simdi)) return null;
  if (!once) return h("em", { class: "artis" }, "yeni");
  const oran = Math.round(((simdi - once) / once) * 100);
  if (!oran) return h("em", {}, "aynı");
  return h("em", { class: oran > 0 ? "artis" : "azalis",
    title: "bir önceki aya göre" },
  `${oran > 0 ? "▲" : "▼"} %${Math.abs(oran).toLocaleString("tr-TR")}`);
}
