/* The campaign page's client script, in TypeScript.
 *
 * Compiled to ui/dist/page.js by `npm run build` and inlined into the page by app/ui.py, so the
 * browser runs this file's output and nothing else. The payload shape is what /api/campaign returns.
 */

interface Campaign {
  threshold: number;
  contacted: number;
  churners_reached: number;
  churners_missed: number;
  revenue_kept: number;
  offer_cost: number;
  net: number;
  best_threshold: number;
  [key: string]: number;
}

type Fmt = "" | "num" | "money" | "pct";

interface KpiDef { key: string; label: string; fmt: Fmt; value?: (d: Campaign) => number | string | null }
interface ColDef { k: string; label: string; fmt?: Fmt }
interface TableDef { title: string; rows: (d: Campaign) => Array<Record<string, unknown>>; limit?: number; cols: ColDef[] }
interface DownloadDef { label: string; href: () => string }

interface Cfg {
  url: () => string;
  kpis: KpiDef[];
  tables: TableDef[];
  downloads: DownloadDef[];
  bind?: (load: () => void) => void;
}

function byId<E extends HTMLElement = HTMLElement>(id: string): E {
  const el = document.getElementById(id);
  if (!el) throw new Error("missing element #" + id);
  return el as E;
}

const CFG: Cfg = {
  url: function () {
    const u = "/api/campaign?threshold=" + byId<HTMLInputElement>("thr").value
      + "&cost=" + byId<HTMLInputElement>("cost").value
      + "&success=" + byId<HTMLInputElement>("succ").value;
    return u;
  },
  kpis: [
    {key: "contacted", label: "عملاء يتم التواصل معهم", fmt: "num", value: function (d) { return d.contacted; }},
    {key: "reached", label: "منسحبون فعليون تم الوصول إليهم", fmt: "num", value: function (d) { return d.churners_reached; }},
    {key: "kept", label: "إيراد محفوظ $", fmt: "money", value: function (d) { return d.revenue_kept; }},
    {key: "net", label: "صافي الربح $", fmt: "money", value: function (d) { return d.net; }},
    {key: "best", label: "أفضل حد بهذه الافتراضات", fmt: "", value: function (d) { return d.best_threshold; }}
  ],
  tables: [],
  downloads: [
    {label: "تنزيل قائمة المخاطر (CSV)", href: function () { return "/api/customers.csv"; }},
    {label: "تنزيل تحليل الحملة (CSV)", href: function () {
      return "/api/campaign.csv?cost=" + byId<HTMLInputElement>("cost").value + "&success=" + byId<HTMLInputElement>("succ").value;
    }}
  ],
  bind: function (load) {
    load();
    ["thr", "cost", "succ"].forEach(function (i) { byId(i).addEventListener("change", load); });
  }
};

function fmt(v: unknown, f: Fmt): string {
  if (v == null) return "-";
  if (f === "money") return Number(v).toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2});
  if (f === "pct") return (Number(v) * 100).toFixed(1) + "%";
  if (f === "num") return Number(v).toLocaleString("en-US");
  return String(v);
}

async function load(): Promise<void> {
  let d: Campaign;
  try {
    d = await (await fetch(CFG.url())).json() as Campaign;
  } catch (e) {
    byId("kpis").innerHTML = '<div class="kpi"><b>!</b><span>تعذر تحميل البيانات</span></div>';
    byId("tables").innerHTML = '<p style="padding:12px">تعذر تحميل الجداول، جرّب تحديث الصفحة.</p>';
    return;
  }
  const k = byId("kpis");
  k.innerHTML = "";
  CFG.kpis.forEach(function (def) {
    const el = document.createElement("div");
    el.className = "kpi";
    el.innerHTML = "<b>" + fmt(def.value ? def.value(d) : d[def.key], def.fmt) + "</b><span>" + def.label + "</span>";
    k.appendChild(el);
  });
  const t = byId("tables");
  t.innerHTML = "";
  CFG.tables.forEach(function (def) {
    const h = document.createElement("h2");
    h.textContent = def.title;
    t.appendChild(h);
    const rows = (def.rows(d) || []).slice(0, def.limit || 10);
    const tb = document.createElement("table");
    let html = "<tr>" + def.cols.map(function (c) { return "<th>" + c.label + "</th>"; }).join("") + "</tr>";
    rows.forEach(function (r) {
      html += "<tr>" + def.cols.map(function (c) { return "<td>" + fmt(r[c.k], c.fmt || "") + "</td>"; }).join("") + "</tr>";
    });
    tb.innerHTML = html;
    t.appendChild(tb);
  });
  const dl = byId("dls");
  dl.innerHTML = "";
  CFG.downloads.forEach(function (def) {
    const a = document.createElement("a");
    a.className = "dl";
    a.textContent = def.label;
    a.href = def.href();
    dl.appendChild(a);
  });
}

document.addEventListener("DOMContentLoaded", function () {
  (CFG.bind || function () { /* no binding needed */ })(load);
  if (!CFG.bind) load();
});
