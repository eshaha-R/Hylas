"""Writes reports/model_report.html: a self-contained page (no server, no build) comparing the models
on the test years. Called by pipeline.py; the data is embedded as JSON and drawn as SVG in the browser."""
import json
import numpy as np, pandas as pd

SHOWN = ["hko_gfs_sun", "hko_gfs", "combo", "hko", "boost", "ann5", "blend", "persistence"]  # models drawn in the charts, if present (the others are in the table only)
ML = ["hko_gfs_sun", "hko_gfs", "combo", "hko", "boost", "ann5", "blend"]  # compared head to head; combo and hko only when HKO's forecast archive exists
NAMES = {"combo": "Ours + HKO forecast", "hko": "HKO's own forecast", "hko_cal": "HKO forecast, corrected", "hko_gfs": "HKO + GFS forecasts", "hko_gfs_sun": "HKO + GFS + GFS sunshine", "gfs_cal": "GFS forecast, corrected",
         "boost": "Boosting (decision trees)", "ann5": "Neural network (5 starts averaged)", "blend": "Boosting + network average",
         "ann": "Neural network (single start)", "rf": "Random forest", "persistence": "Tomorrow = today", "ridge": "Ridge"}


def build(t, preds, best, res_test, res_def, tuning, params, spread, meta):
    """t: observed next-day max on test days, preds: {name: predictions}, indexed by the 'today' date."""
    shown, ml = [n for n in SHOWN if n in preds], [n for n in ML if n in preds]
    day = t.index + pd.Timedelta(days=1)  # the date being forecast
    daily = [dict(d=str(d.date()), a=round(float(t.iloc[i]), 1), **{n: round(float(preds[n].iloc[i]), 2) for n in shown})
             for i, d in enumerate(day)]
    for r, c in zip(daily, meta.get("chance", [])):
        r["c"] = c  # chance of a very hot day from the live model
    hot = t >= meta["hot"]
    sweep = {}
    for n in shown:
        sweep[n] = []
        for thr in np.round(np.arange(30.0, 34.01, 0.1), 1):
            al = preds[n] >= thr
            a, b, c = int((al & hot).sum()), int((al & ~hot).sum()), int((~al & hot).sum())
            sweep[n].append(dict(t=float(thr), recall=a / max(a + c, 1), far=b / max(a + b, 1), hits=a, fa=b, miss=c))
    monthly = [dict(m=int(m), n=int((day.month == m).sum()),
                    **{n: float((preds[n] - t).abs()[day.month == m].mean()) for n in shown})
               for m in range(1, 13) if (day.month == m).any()]
    tuned = [n for n in ("boost", "ann", "rf") if n in set(tuning.model)]  # models with a hyperparameter search
    tun = {}
    for n in tuned:
        r = tuning[tuning.model == n]
        tun[n] = [dict(mae=float(x.val_mae), params={k: (list(v) if isinstance(v, tuple) else v.item() if hasattr(v, "item") else v)
                                                     for k, v in x.items() if k in params[n]}) for _, x in r.iterrows()]
    keep = ["alert_at", "mae", "rmse", "skill", "mae_may_oct", "recall", "false", "csi", "hits", "false_alarms", "misses", "correct_neg"]
    metrics = {n: {k: r.get(k) for k in keep} for n, r in res_test.items()}
    for n in tuned:
        metrics[f"{n}_default"] = {k: res_def[n].get(k, meta["levels"][n]) for k in keep}
    for n in metrics:
        metrics[n]["within2"] = float(((preds[n.replace("_default", "")] - t).abs() <= 2).mean()) if n in preds else None
    meta = {k: v for k, v in meta.items() if k != "chance"}
    return dict(meta=dict(meta, best=best, n=len(t), hot_days=int(hot.sum())), names=NAMES, shown=shown, ml=ml, tuned=tuned,
                params={n: {k: (list(v) if isinstance(v, tuple) else v) for k, v in params[n].items()} for n in tuned},
                spread=spread, daily=daily, sweep=sweep, monthly=monthly, tuning=tun, metrics=metrics)


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(PAGE.replace("/*DATA*/", json.dumps(data, default=float)), encoding="utf-8")


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hylas forecast models</title>
<style>
:root{color-scheme:light;--page:#f9f9f9;--surface:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--axis:#c2c2c2;
--hko_gfs_sun:#0b7285;--hko_gfs:#b07d00;--combo:#c2255c;--hko:#7048e8;--boost:#257de0;--ann5:#f47230;--blend:#00b894;--persistence:#9a9a9a;--actual:#191919;--ring:rgba(11,11,11,.10);--good:#006c10}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--page:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;
--grid:#303030;--axis:#474747;--hko_gfs_sun:#3bc9db;--hko_gfs:#e0aa1f;--combo:#f06595;--hko:#9775fa;--boost:#338ced;--ann5:#e76624;--blend:#00a888;--persistence:#6e6e6e;--actual:#efefef;--ring:rgba(255,255,255,.10);--good:#53c556}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 20px 60px}
h1{font-size:1.5rem;margin:0 0 4px}h2{font-size:1.1rem;margin:0 0 2px}
.sub{color:var(--ink2);margin:0 0 12px}
.card{background:var(--surface);border-radius:8px;box-shadow:0 0 0 1px var(--ring);padding:18px 20px;margin:16px 0;position:relative}
.legend{display:flex;gap:16px;flex-wrap:wrap;color:var(--ink2);font-size:.85rem;margin:6px 0 4px}
.legend span::before{content:"";display:inline-block;width:14px;height:2px;border-radius:1px;background:var(--c);vertical-align:middle;margin-right:6px}
.legend span.dot::before{width:8px;height:8px;border-radius:50%}
.chips{display:flex;gap:6px;margin:8px 0;flex-wrap:wrap;align-items:center}
.chips .lab{color:var(--ink2);font-size:.85rem;margin-right:4px}
.chips button{font:inherit;font-size:.85rem;padding:3px 12px;border-radius:999px;border:1px solid var(--axis);background:transparent;color:var(--ink);cursor:pointer}
.chips button[aria-pressed=true]{background:var(--ink);color:var(--surface);border-color:var(--ink)}
.chips button .sw{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--c);margin-right:6px}
svg{width:100%;height:auto;display:block;overflow:visible}
svg text{fill:var(--ink2);font-size:11px;font-variant-numeric:tabular-nums}
svg .lbl{fill:var(--ink);font-size:12px}
.tip{position:absolute;pointer-events:none;background:var(--surface);color:var(--ink);box-shadow:0 0 0 1px var(--ring),0 4px 14px rgba(0,0,0,.15);
border-radius:6px;padding:8px 10px;font-size:.8rem;line-height:1.45;white-space:nowrap;opacity:0;transition:opacity .08s;z-index:5}
.tip .k{display:inline-block;width:12px;height:2px;background:var(--c);vertical-align:middle;margin-right:6px}
.tip b{font-weight:600}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}.two .card{margin:0}
@media (max-width:760px){.two{grid-template-columns:1fr}}
table{border-collapse:collapse;width:100%;font-size:.85rem;font-variant-numeric:tabular-nums}
th,td{padding:6px 8px;border-bottom:1px solid var(--grid);text-align:right}th:first-child,td:first-child{text-align:left}
th{color:var(--ink2);font-weight:500}
td .sw{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--c);margin-right:8px}
td.win{font-weight:600}
.verdict{font-size:1.05rem;margin:4px 0 12px}
.note{color:var(--ink2);font-size:.85rem;margin:8px 0 0}
/* Big numbers first; long explanations and full tables fold away under "Details". */
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:14px 0}
@media (max-width:560px){.kpis{grid-template-columns:1fr 1fr}.kpi b{font-size:1.45rem}}
.kpi b.sm{font-size:1.45rem}
.kpi{background:var(--surface);border-radius:8px;box-shadow:0 0 0 1px var(--ring);padding:14px 16px}
.kpi b{display:block;font-size:1.9rem;line-height:1.1;font-variant-numeric:tabular-nums}
.kpi span{color:var(--ink2);font-size:.85rem}
.kpis.in{margin:10px 0 4px}.kpis.in .kpi{box-shadow:none;background:var(--page)}
details.more{margin:10px 0 0}details.more>summary{cursor:pointer;color:var(--ink2);font-size:.85rem}
details.more[open]>summary{margin-bottom:8px}
details.tech{margin:16px 0}details.tech>summary{cursor:pointer;font-weight:600;padding:8px 0}
</style>
</head>
<body>
<main>
<h1>Hylas forecast models on the test years</h1>
<p class="sub" id="lead"></p>
<div class="kpis" id="kpis"></div>
<details class="more"><summary>How it was tested</summary><p class="sub" id="intro"></p></details>

<div class="card">
  <h2>Average error by model</h2>
  <p class="sub">°C, lower is better. Coloured bar = live forecast.</p>
  <div id="bars"></div>
  <details class="more"><summary>Full table</summary><p class="verdict" id="verdict"></p><div id="cmp" style="overflow-x:auto"></div><p class="note" id="cmpnote"></p></details>
</div>

<div class="card" id="distcard" hidden>
  <h2>Districts: tomorrow's maximum where people live</h2>
  <div class="kpis in" id="distkpis"></div>
  <details class="more"><summary>Details and every district</summary><p class="sub" id="distsub"></p><p class="verdict" id="distverdict"></p>
  <div id="dist" style="overflow-x:auto"></div>
  <p class="note">A very hot day here means 33°C or more at that station. "Before" = the headquarters forecast and alert used for everyone, as the app did until now. Sorted by the number of very hot days at the station.</p></details>
</div>

<div class="card" id="nightcard" hidden>
  <h2>Hot nights</h2>
  <div class="kpis in" id="nightkpis"></div>
  <details class="more"><summary>Details</summary><p class="sub" id="nightsub"></p><div id="night"></div></details>
</div>

<div class="card">
  <h2>Predicted vs actual daily maximum</h2>
  <p class="sub">Each forecast was made the evening before.</p>
  <div class="chips" id="years"></div>
  <div class="chips" id="lineModels"></div>
  <div id="line"></div>
</div>

<div class="card">
  <h2>Catching very hot days: the trade-off</h2>
  <p class="sub">Higher and further left is better. Dots mark <span id="alertat"></span>.</p>
  <div class="legend" id="sweepLegend"></div>
  <div id="sweep"></div>
  <details class="more"><summary>How to read it</summary><p class="note">Each line moves the alert level from 30°C (top right: catches almost every very hot day, many false alarms) upwards (towards bottom left), stopping where fewer than 15 alerts fire.</p></details>
</div>

<div class="card">
  <h2>Chance of a very hot day: does it come true?</h2>
  <div id="rel"></div>
  <details class="more"><summary>How to read it</summary><p class="sub" id="relsub"></p><p class="note">Each dot groups test days by the chance the model gave. On the diagonal, a stated chance comes true exactly that often; above it, the model was too cautious. Dot size shows how many days are in the group.</p></details>
</div>

<div class="card">
  <h2>Every test day</h2>
  <div class="chips" id="scModels"></div>
  <p class="sub" id="scsub"></p>
  <div id="scatter"></div>
  <details class="more"><summary>How to read it</summary><p class="note">Top right: very hot days the alert caught. Top left: very hot days it missed. Bottom right: false alarms. The diagonal is a perfect forecast.</p></details>
</div>

<div class="two">
  <div class="card">
    <h2>Average error by month</h2>
    <p class="sub">°C, lower is better.</p>
    <div class="legend" id="monthLegend"></div>
    <div id="month"></div>
  </div>
  <div class="card">
    <h2>How big are the errors?</h2>
    <p class="sub">Share of test days by size of error (predicted minus actual).</p>
    <div class="legend" id="histLegend"></div>
    <div id="hist"></div>
  </div>
</div>

<details class="tech"><summary>Technical details: tuning and all test numbers</summary>
<div class="card">
  <h2>Hyperparameter tuning</h2>
  <p class="sub" id="tunsub"></p>
  <div id="tunwrap" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:20px"></div>
</div>

<div class="card">
  <h2>All test numbers</h2>
  <div id="table"></div>
  <p class="note">Hit rate = very hot days caught ÷ very hot days. False alarm ratio = false alarms ÷ alerts. CSI = hits ÷ (hits + misses + false alarms). Skill = error reduction vs "tomorrow = today".</p>
</div>
</details>
<p class="note">Research prototype. It does not replace official Hong Kong Observatory warnings.</p>
</main>
<script>
const D = /*DATA*/;
const M = D.meta, N = D.names, NS = "http://www.w3.org/2000/svg";
const $ = id => document.getElementById(id);
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const col = n => css("--" + n);
const f1 = x => x.toFixed(1), f2 = x => x.toFixed(2), pct = x => Math.round(x * 100) + "%";
const fmtD = s => new Date(s + "T00:00").toLocaleDateString("en-GB", {day: "numeric", month: "short", year: "numeric"});
const MON = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];

function el(tag, attrs, parent, text) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text != null) e.textContent = text;
  if (parent) parent.appendChild(e);
  return e;
}
function lin(d0, d1, r0, r1) { const f = x => r0 + (x - d0) / (d1 - d0) * (r1 - r0); f.inv = y => d0 + (y - r0) / (r1 - r0) * (d1 - d0); return f; }
function ticks(a, b, n) {
  const step0 = (b - a) / n, mag = 10 ** Math.floor(Math.log10(step0));
  const step = [1, 2, 2.5, 5, 10].map(s => s * mag).find(s => s >= step0);
  const out = []; for (let v = Math.ceil(a / step - 1e-9) * step; v <= b + 1e-9; v += step) out.push(+v.toFixed(6)); return out;
}
function frame(host, W, H, m, y, yt, yfmt) {
  host.innerHTML = ""; host.style.position = "relative";
  const svg = el("svg", {viewBox: `0 0 ${W} ${H}`, role: "img"}, host);
  const g = el("g", {}, svg);
  for (const v of yt) {
    el("line", {x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: css("--grid"), "stroke-width": 1}, g);
    el("text", {x: m.l - 8, y: y(v) + 4, "text-anchor": "end"}, g, yfmt(v));
  }
  const tip = document.createElement("div"); tip.className = "tip"; host.appendChild(tip);
  return {svg, g, tip};
}
function pointer(svg, ev) { const p = svg.createSVGPoint(); p.x = ev.clientX; p.y = ev.clientY; return p.matrixTransform(svg.getScreenCTM().inverse()); }
function showTip(host, svg, tip, x, y, nodes) {
  tip.innerHTML = ""; nodes.forEach(n => tip.appendChild(n)); tip.style.opacity = 1;
  const s = svg.getBoundingClientRect(), h = host.getBoundingClientRect(), k = s.width / svg.viewBox.baseVal.width;
  let left = s.left - h.left + x * k + 14; const top = s.top - h.top + y * k - 10;
  if (left + tip.offsetWidth > h.width) left -= tip.offsetWidth + 28;
  tip.style.left = left + "px"; tip.style.top = Math.max(0, top) + "px";
}
function row(color, value, label) {
  const d = document.createElement("div");
  if (color) { const k = document.createElement("span"); k.className = "k"; k.style.setProperty("--c", color); d.appendChild(k); }
  const b = document.createElement("b"); b.textContent = value; d.appendChild(b);
  d.appendChild(document.createTextNode(" " + label)); return d;
}
function head(text) { const d = document.createElement("div"); d.textContent = text; d.style.color = css("--ink2"); return d; }
function bar(g, X, base, Y, w, fill) {  // column with 4px rounded data end, square at the baseline
  const r = Math.min(4, w / 2, base - Y);
  return el("path", {d: `M${X},${base}V${Y + r}Q${X},${Y} ${X + r},${Y}H${X + w - r}Q${X + w},${Y} ${X + w},${Y + r}V${base}Z`, fill}, g);
}
function legend(id, keys, dot) { $(id).innerHTML = keys.map(k => `<span class="${dot ? "dot" : ""}" style="--c:var(--${k})">${N[k]}</span>`).join(""); }
// chip group; multi = toggle each, else single select. onChange(selected array)
function chips(id, label, items, selected, multi, onChange) {
  const host = $(id); let sel = [...selected];
  const draw = () => host.innerHTML = `<span class="lab">${label}</span>` + items.map(([k, name, c]) =>
    `<button data-k="${k}" aria-pressed="${sel.includes(k)}">${c ? `<span class="sw" style="--c:var(--${c})"></span>` : ""}${name}</button>`).join("");
  host.onclick = e => { const b = e.target.closest("button"); if (!b) return; const k = b.dataset.k;
    sel = multi ? (sel.includes(k) ? (sel.length > 1 ? sel.filter(x => x !== k) : sel) : [...sel, k]) : [k];
    draw(); onChange(sel); };
  draw();
}

// ---------- intro and head-to-head
const B = D.metrics.boost, A = D.metrics.ann, P = D.metrics.persistence;
$("intro").textContent = `Our models get the same inputs (${M.n_vars} HKO weather variables over the last 3 days), are trained on ${M.train}, ` +
  `tuned on ${M.val}, and tested once on ${fmtD(M.test_from)} to ${fmtD(M.test_to)}: ${M.n.toLocaleString()} days, ${M.hot_days} of them very hot (${M.hot}°C or more). ` +
  `Each model's alert level is chosen on ${M.val}: the level with the fewest ${M.miss_cost} × missed very hot days + false alarms there (` +
  [...D.ml, "persistence"].map(n => `${N[n]} ${M.levels[n].toFixed(1)}°C`).join(", ") + `). The live forecast alerts at ${M.alert_at.toFixed(1)}°C.`;
const rank = D.ml.slice().sort((a, b) => D.metrics[a].mae - D.metrics[b].mae);
{ const L = D.metrics[M.best];
  $("lead").textContent = `Live forecast: ${N[M.best]}. Tested on ${fmtD(M.test_from)} to ${fmtD(M.test_to)}, days it never saw.`;
  const k = (v, l) => `<div class="kpi"><b>${v}</b><span>${l}</span></div>`;
  $("kpis").innerHTML = k(L.mae.toFixed(2) + "°C", "average error, tomorrow's maximum") +
    k(`${L.hits}<small style="font-size:1rem;font-weight:400"> / ${M.hot_days}</small>`, `very hot days (${M.hot}°C+) caught`) +
    k(L.false_alarms, "false alarms in " + Math.round(M.n / 365.25 * 10) / 10 + " years") +
    k(Math.round(L.within2 * 100) + "%", "of days within 2°C"); }
// bar chart: average error per model, live model dark, others light
(function () {
  const ms = [...rank, "persistence"], W = Math.max(330, Math.min(640, $("bars").clientWidth || 640)), rh = 26, lw = W < 500 ? 180 : 210, H = ms.length * rh + 6, mx = Math.max(...ms.map(n => D.metrics[n].mae)) * 1.12;
  const svg = el("svg", {viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Average error by model"}, $("bars"));
  const x = v => lw + v / mx * (W - lw - 50);
  ms.forEach((n, i) => { const v = D.metrics[n].mae, y = i * rh + 4, live = n === M.best;
    el("text", {x: lw - 10, y: y + 13, "text-anchor": "end", class: live ? "lbl" : ""}, svg, N[n]);
    const r = el("rect", {x: lw, y, width: Math.max(2, x(v) - lw), height: rh - 8, rx: 4, fill: live ? col("hko_gfs_sun") : col("axis")}, svg);
    el("title", {}, r, `${N[n]}: ${v.toFixed(3)}°C average error`);
    el("text", {x: x(v) + 6, y: y + 13, class: live ? "lbl" : ""}, svg, v.toFixed(2) + "°C"); });
})();
$("verdict").textContent = `Average error, best first: ` + rank.map(n => `${N[n]} ${D.metrics[n].mae.toFixed(3)}°C`).join(", ") +
  `; "tomorrow = today" ${f2(P.mae)}°C. Very hot days caught at each model's alert level: ` + D.ml.map(n => `${N[n]} ${D.metrics[n].hits}`).join(", ") + ` of ${M.hot_days}.`;
(function () {
  const f3 = x => x.toFixed(3);
  const rows = [["Alert level (chosen on validation)", "alert_at", x => x.toFixed(1), 0, "°C"], ["Average error", "mae", f3, -1, "°C"], ["Large-miss error (RMSE)", "rmse", f3, -1, "°C"], ["Average error May–Oct", "mae_may_oct", f3, -1, "°C"],
    ["Within 2°C of actual", "within2", pct, 1, ""], ["Very hot days caught", "hits", x => `${x} of ${M.hot_days}`, 1, ""],
    ["False alarms", "false_alarms", x => x, -1, ""], ["Alerts that were false", "false", pct, -1, ""], ["CSI (alert quality)", "csi", f2, 1, ""]];
  const ms = [...D.ml, "persistence"];
  let h = `<table><thead><tr><th></th>${ms.map(n => `<th><span class="sw" style="--c:var(--${n});display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--c);margin-right:6px"></span>${N[n]}${n === M.best ? " ✓" : ""}</th>`).join("")}</tr></thead><tbody>`;
  for (const [label, k, f, dir, u] of rows) {
    const vals = D.ml.map(n => D.metrics[n][k]), bestv = dir === 0 ? null : dir < 0 ? Math.min(...vals) : Math.max(...vals);
    h += `<tr><td>${label}</td>` + ms.map(n => { const v = D.metrics[n][k];
      return `<td class="${n !== "persistence" && v === bestv && new Set(vals).size > 1 ? "win" : ""}">${f(v)}${u}</td>`; }).join("") + "</tr>";
  }
  $("cmp").innerHTML = h + "</tbody></table>";
  const s = D.spread;
  $("cmpnote").textContent = (D.ml.includes("combo") ? `${N.hko}: HKO's maximum for tomorrow as issued that day (its last bulletin, normally 16:30). ${N.combo}: a straight line through ${N[M.core]} and HKO's forecast, fitted on ${M.val}. ` : "") +
    (D.ml.includes("hko_gfs") ? `${N.hko_gfs}: a straight line through HKO's forecast and the US weather service's GFS model forecast (08:00 HKT run), fitted on ${M.val}. ` : "") +
    (D.ml.includes("hko_gfs_sun") ? `${N.hko_gfs_sun}: the same plus GFS's forecast sunshine for tomorrow (solar radiation reaching the ground, 08:00-20:00 HKT)${M.land ? " and GFS's hottest forecast maximum over land near Hong Kong" : ""}. ` : "") +
    `Bold = best of the models. ✓ = chosen for the live forecast (lower error on ${M.val}). ` +
    `A neural network starts from random weights; retrained from ${s.length} different random starts, its test error ranged ${s.map(x => x).sort()[0].toFixed(3)} to ${Math.max(...s).toFixed(3)}°C ` +
    `(boosting ${B.mae.toFixed(3)}°C). Averaging the ${s.length} starts gives ${D.metrics.ann5.mae.toFixed(3)}°C, steadier than any single start.`;
})();

// ---------- districts and hot nights
(function () {
  const ds = M.districts || [];
  if (ds.length) {
    $("distcard").hidden = false;
    const sum = k => ds.reduce((a, d) => a + d[k], 0), avg = k => sum(k) / ds.length;
    const IN = {hq: "the headquarters forecast", sun: "sunshine", s1: "time of year", psr: "chance of rain", u: "wind", gd: "GFS at the station", d0: "today's reading at the station"};
    const used = (ds[0].inputs || "hq").split(",").map(k => IN[k]).filter(Boolean);
    const hasPlain = ds[0].plain_mae !== undefined, tl = (k, b) => sum(b + k).toLocaleString();
    $("distsub").textContent = `Each of ${ds.length} HKO stations gets its own straight line from ${used.join(", ")} (headquarters forecast: ${N[M.live] || M.live}) to the station's maximum, ` +
      `fitted on ${M.val}, and one alert level for all districts (${f1(ds[0].alert_at)}°C at the station, by the same ${M.miss_cost} × missed + false alarms rule on all stations' ${M.val} days together). Scored on the test years.` +
      (ds[0].trained_to ? ` Tomorrow's district forecasts use the same lines refitted on every day up to ${ds[0].trained_to}, with the levels chosen again on all those days (one ${f1(ds[0].live_alert_at)}°C, watch ${f1(ds[0].live_watch_at)}°C, alert ${f1(ds[0].live_alert2_at)}°C).` : "");
    $("distverdict").textContent = `Average error at the stations: ${avg("mae").toFixed(2)}°C now` +
      (hasPlain ? `, ${avg("plain_mae").toFixed(2)}°C from the headquarters forecast alone (first district version)` : "") +
      `, ${avg("hq_mae").toFixed(2)}°C using the headquarters forecast as it is. Of ${sum("hot_days").toLocaleString()} station very hot days: ` +
      `caught ${tl("hits", "")}, missed ${tl("misses", "")}, false alarms ${tl("false_alarms", "")}` +
      (hasPlain ? ` (first district version: ${tl("hits", "plain_")}, ${tl("misses", "plain_")}, ${tl("false_alarms", "plain_")}` : " (") +
      `${hasPlain ? "; " : ""}headquarters forecast as it is: ${tl("hits", "hq_")}, ${tl("misses", "hq_")}, ${tl("false_alarms", "hq_")}).` +
      (ds[0].watch_at !== undefined ? ` Two tiers (watch from ${f1(ds[0].watch_at)}°C, alert from ${f1(ds[0].alert2_at)}°C, chosen on ${M.val}): ` +
        `missed entirely ${tl("t_missed", "")}, ${(sum("t_alert_hits") + sum("t_false_alerts")).toLocaleString()} alerts of which ${tl("t_false_alerts", "")} false, ` +
        `${(sum("t_watch_hot") + sum("t_watch_not_hot")).toLocaleString()} watch-only days of which ${tl("t_watch_not_hot", "")} not very hot.` : "");
    { const k = (v, l) => `<div class="kpi"><b>${v}</b><span>${l}</span></div>`, two = ds[0].watch_at !== undefined;
      $("distkpis").innerHTML = k(ds.length, "districts, each with its own forecast") +
        `<div class="kpi"><b class="sm">${avg("hq_mae").toFixed(2)} → ${avg("mae").toFixed(2)}°C</b><span>average error, city forecast → district</span></div>` +
        (two ? k(tl("t_missed", ""), "very hot days missed (watch or alert)") + k(tl("t_false_alerts", ""), "false alerts")
             : k(tl("misses", ""), "very hot days missed") + k(tl("false_alarms", ""), "false alarms")); }
    const rows = ds.slice().sort((a, b) => b.hot_days - a.hot_days);
    let h = `<table><thead><tr><th>District (station)</th><th>Very hot days there</th><th>Avg error, before → now</th><th>Caught, before → now</th>` +
      `<th>Missed, before → now</th><th>False alarms, before → now</th><th>Tomorrow</th></tr></thead><tbody>`;
    for (const d of rows) h += `<tr><td>${d.name}</td><td>${d.hot_days}</td><td>${f2(d.hq_mae)} → <b>${f2(d.mae)}</b></td>` +
      `<td>${d.hq_hits} → ${d.hits}</td><td>${d.hq_misses} → ${d.misses}</td><td>${d.hq_false_alarms} → ${d.false_alarms}</td>` +
      `<td>${f1(d.p)}°C${d.tier ? (d.tier === "none" ? "" : " · " + d.tier) : d.al ? " · alert" : ""}</td></tr>`;
    $("dist").innerHTML = h + "</tbody></table>";
  }
  const n = M.night;
  if (n) {
    $("nightcard").hidden = false;
    $("nightsub").textContent = `Tonight's minimum at HKO headquarters (a hot night is ${f1(n.hot_at)}°C or more), from a straight line through ` +
      (n.model === "hko_gfs" ? "HKO's forecast minimum and GFS's" : "HKO's forecast minimum") + `, fitted on ${M.val}; alert level by the same rule.`;
    { const k = (v, l) => `<div class="kpi"><b>${v}</b><span>${l}</span></div>`;
      $("nightkpis").innerHTML = k(f2(n.mae) + "°C", "average error, tonight's minimum") + k(`${n.hits} / ${n.hot_days}`, `hot nights (${f1(n.hot_at)}°C+) caught`) +
        k(n.false_alarms, "false alarms") + k(`${f1(n.pred)}°C`, `night of ${fmtD(n.night_of)}${n.alert ? " · alert" : ""}`); }
    $("night").innerHTML = `<table><tbody>` +
      `<tr><td>Test years (${fmtD(n.test_from)} to ${fmtD(n.test_to)}): average error</td><td>${f2(n.mae)}°C</td></tr>` +
      `<tr><td>Hot nights caught</td><td>${n.hits} of ${n.hot_days}</td></tr><tr><td>Missed</td><td>${n.misses}</td></tr>` +
      `<tr><td>False alarms</td><td>${n.false_alarms}</td></tr><tr><td>Alert level</td><td>${f1(n.alert_at)}°C</td></tr>` +
      `<tr><td>Night of ${fmtD(n.night_of)}</td><td>${f1(n.pred)}°C, chance of a hot night ${pct(n.chance)}${n.alert ? " · alert" : ""}</td></tr></tbody></table>`;
  }
})();

// ---------- line chart
const years = [...new Set(D.daily.map(r => r.d.slice(0, 4)))];
let year = years.includes("2025") ? "2025" : years[0], lineSel = D.shown.includes(M.best) && D.shown.includes("hko") && M.best !== "hko" ? [M.best, "hko"] : D.shown.includes("hko_gfs") ? ["hko_gfs", "hko"] : D.shown.includes("combo") ? ["combo", M.core] : ["boost", "blend"];
chips("years", "Year", ["All", ...years].map(y => [y, y]), [year], false, s => { year = s[0]; drawLine(); });
chips("lineModels", "Show", [["actual", "Actual", "actual"], ...D.shown.map(n => [n, N[n], n])], ["actual", ...lineSel], true,
  s => { lineSel = s.filter(k => k !== "actual"); showActual = s.includes("actual"); drawLine(); });
let showActual = true;
function drawLine() {
  const rows = D.daily.filter(r => year === "All" || r.d.startsWith(year));
  const keys = [...(showActual ? ["a"] : []), ...lineSel];
  const W = 900, H = 320, m = {l: 40, r: 70, t: 12, b: 28};
  const t0 = +new Date(rows[0].d), t1 = +new Date(rows[rows.length - 1].d);
  const vals = rows.flatMap(r => keys.map(k => r[k]));
  const lo = Math.floor(Math.min(...vals) - 1), hi = Math.ceil(Math.max(...vals) + 1);
  const x = lin(t0, t1, m.l, W - m.r), y = lin(lo, hi, H - m.b, m.t);
  const {svg, g, tip} = frame($("line"), W, H, m, y, ticks(lo, hi, 5), v => v + "°");
  for (const r of rows) if (r.d.endsWith("-01")) {
    const mo = +r.d.slice(5, 7); if (year === "All" && mo % 3 !== 1) continue;
    el("text", {x: x(+new Date(r.d)), y: H - 8, "text-anchor": "middle"}, g, MON[mo - 1] + (year === "All" && mo === 1 ? " " + r.d.slice(0, 4) : ""));
  }
  el("line", {x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, stroke: css("--axis")}, g);
  if (hi > M.hot) {
    el("line", {x1: m.l, x2: W - m.r, y1: y(M.hot), y2: y(M.hot), stroke: css("--ink2"), opacity: .6}, g);
    el("text", {x: W - m.r + 6, y: y(M.hot) + 4, class: "lbl"}, g, `Very hot ${M.hot}°`);
  }
  const cname = k => k === "a" ? "actual" : k;
  for (const k of keys)
    el("path", {d: rows.map((r, i) => (i ? "L" : "M") + x(+new Date(r.d)).toFixed(1) + "," + y(r[k]).toFixed(1)).join(""),
      fill: "none", stroke: col(cname(k)), "stroke-width": year === "All" ? 1.1 : (k === "a" ? 2 : 1.6), "stroke-linejoin": "round", "stroke-linecap": "round"}, g);
  const cross = el("line", {y1: m.t, y2: H - m.b, stroke: css("--axis"), opacity: 0}, g);
  const dots = keys.map(k => el("circle", {r: 4, fill: col(cname(k)), stroke: css("--surface"), "stroke-width": 2, opacity: 0}, g));
  const hit = el("rect", {x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent"}, svg);
  hit.onpointermove = ev => {
    const p = pointer(svg, ev), tt = x.inv(p.x);
    let r = rows[0]; for (const q of rows) if (Math.abs(+new Date(q.d) - tt) < Math.abs(+new Date(r.d) - tt)) r = q;
    const X = x(+new Date(r.d));
    cross.setAttribute("x1", X); cross.setAttribute("x2", X); cross.setAttribute("opacity", 1);
    keys.forEach((k, i) => { dots[i].setAttribute("cx", X); dots[i].setAttribute("cy", y(r[k])); dots[i].setAttribute("opacity", 1); });
    showTip($("line"), svg, tip, X, Math.min(...keys.map(k => y(r[k]))), [head(fmtD(r.d)),
      row(col("actual"), f1(r.a) + "°C", "actual"),
      ...lineSel.map(n => row(col(n), f1(r[n]) + "°C", `${N[n]} (${r[n] - r.a >= 0 ? "+" : ""}${f1(r[n] - r.a)})`)),
      ...(r.c != null ? [row(null, pct(r.c), `chance of ${M.hot}°C or more (${N[M.best]})`)] : [])]);
  };
  hit.onpointerleave = () => { tip.style.opacity = 0; cross.setAttribute("opacity", 0); dots.forEach(d => d.setAttribute("opacity", 0)); };
}
drawLine();

// ---------- trade-off curves: false alarm ratio (x) vs hit rate (y), one line per model
(function () {
  $("alertat").textContent = "each model's alert level chosen on " + M.val;
  legend("sweepLegend", D.shown);
  const W = 900, H = 380, m = {l: 44, r: 150, t: 12, b: 40};
  const x = lin(0, .7, m.l, W - m.r), y = lin(0, 1, H - m.b, m.t);
  const {svg, g, tip} = frame($("sweep"), W, H, m, y, [0, .25, .5, .75, 1], v => pct(v));
  for (const v of [0, .1, .2, .3, .4, .5, .6, .7]) el("text", {x: x(v), y: H - m.b + 16, "text-anchor": "middle"}, g, pct(v));
  el("text", {x: (m.l + W - m.r) / 2, y: H - 4, "text-anchor": "middle"}, g, "Alerts that were false →");
  el("text", {x: m.l + 4, y: m.t + 10}, g, "↑ Very hot days caught");
  const pts = [];
  D.shown.forEach(n => {
    const S = D.sweep[n].filter(s => s.hits + s.fa >= 15);  // fewer alerts than this make the ratio noise
    el("path", {d: S.map((s, i) => (i ? "L" : "M") + x(s.far) + "," + y(s.recall)).join(""), fill: "none", stroke: col(n), "stroke-width": 2, "stroke-linejoin": "round"}, g);
    S.forEach(s => pts.push([n, s]));
    const cur = S.find(s => Math.abs(s.t - M.levels[n]) < 1e-6);
    if (cur) el("circle", {cx: x(cur.far), cy: y(cur.recall), r: 5, fill: col(n), stroke: css("--surface"), "stroke-width": 2}, g);
  });
  const ring = el("circle", {r: 5, fill: "none", stroke: css("--ink"), "stroke-width": 1.5, opacity: 0}, g);
  const hit = el("rect", {x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent"}, svg);
  hit.onpointermove = ev => {
    const p = pointer(svg, ev); let best = null, bd = 900;
    for (const [n, s] of pts) { const dx = x(s.far) - p.x, dy = y(s.recall) - p.y, dd = dx * dx + dy * dy; if (dd < bd) { bd = dd; best = [n, s]; } }
    if (!best) { tip.style.opacity = 0; ring.setAttribute("opacity", 0); return; }
    const [n, s] = best;
    ring.setAttribute("cx", x(s.far)); ring.setAttribute("cy", y(s.recall)); ring.setAttribute("opacity", 1);
    showTip($("sweep"), svg, tip, x(s.far), y(s.recall), [row(col(n), N[n], ""), head(`Alert at ${s.t.toFixed(1)}°C`),
      row(null, pct(s.recall), `very hot days caught (${s.hits} of ${s.hits + s.miss})`), row(null, pct(s.far), `alerts false (${s.fa} of ${s.hits + s.fa})`)]);
  };
  hit.onpointerleave = () => { tip.style.opacity = 0; ring.setAttribute("opacity", 0); };
})();

// ---------- reliability of the stated chance (live model)
(function () {
  if (D.daily[0].c == null) { $("rel").closest(".card").remove(); return; }
  const bins = [[0, .05], [.05, .2], [.2, .4], [.4, .6], [.6, .8], [.8, 1.001]];
  const R = bins.map(([lo, hi]) => { const d = D.daily.filter(r => r.c >= lo && r.c < hi);
    return {lo, hi, n: d.length, said: d.reduce((a, r) => a + r.c, 0) / Math.max(d.length, 1), hot: d.filter(r => r.a >= M.hot).length / Math.max(d.length, 1)}; }).filter(b => b.n);
  const W = 900, H = 360, m = {l: 48, r: 20, t: 14, b: 40}, x = lin(0, 1, m.l, W - m.r), y = lin(0, 1, H - m.b, m.t);
  const {svg, g, tip} = frame($("rel"), W, H, m, y, [0, .25, .5, .75, 1], v => pct(v));
  for (const v of [0, .2, .4, .6, .8, 1]) el("text", {x: x(v), y: H - m.b + 16, "text-anchor": "middle"}, g, pct(v));
  el("text", {x: (m.l + W - m.r) / 2, y: H - 4, "text-anchor": "middle"}, g, "Chance the model gave →");
  el("text", {x: m.l + 4, y: m.t + 10}, g, "↑ Share of those days that were very hot");
  el("line", {x1: x(0), y1: y(0), x2: x(1), y2: y(1), stroke: css("--axis")}, g);
  const c = col(M.best), maxn = Math.max(...R.map(b => b.n));
  el("path", {d: R.map((b, i) => (i ? "L" : "M") + x(b.said) + "," + y(b.hot)).join(""), fill: "none", stroke: c, "stroke-width": 2}, g);
  for (const b of R) {
    const dot = el("circle", {cx: x(b.said), cy: y(b.hot), r: 5 + 9 * Math.sqrt(b.n / maxn), fill: c, stroke: css("--surface"), "stroke-width": 2}, g);
    dot.onpointermove = () => showTip($("rel"), svg, tip, x(b.said), y(b.hot), [head(`Chance given ${pct(b.lo)}–${pct(Math.min(b.hi, 1))}`),
      row(null, b.n, "test days"), row(null, pct(b.said), "average chance given"), row(null, pct(b.hot), "were actually very hot")]);
    dot.onpointerleave = () => tip.style.opacity = 0;
  }
  $("relsub").textContent = `${N[M.best]}: chance that tomorrow's maximum reaches ${M.hot}°C, from its forecast and the size of its errors on ${M.val}. ` +
    `Scored on the test years it is ${pct(1 - M.brier / M.brier_clim)} better than always quoting the average chance (Brier score ${M.brier.toFixed(3)} vs ${M.brier_clim.toFixed(3)}). ` +
    `It sorts days in the same order as the forecast itself, so it does not change which days get an alert; it says how sure the alert is.`;
})();

// ---------- scatter, one model at a time
let scModel = M.best;
chips("scModels", "Model", D.shown.map(n => [n, N[n], n]), [scModel], false, s => { scModel = s[0]; drawScatter(); });
function drawScatter() {
  const n = scModel, mm = D.metrics[n], L = M.levels[n], W = 900, H = 420, m = {l: 40, r: 20, t: 12, b: 36};
  const all = D.daily.flatMap(r => [r.a, ...D.shown.map(k => r[k])]);
  const lo = Math.floor(Math.min(...all)) - 1, hi = Math.ceil(Math.max(...all)) + 1;
  const x = lin(lo, hi, m.l, W - m.r), y = lin(lo, hi, H - m.b, m.t);
  const {svg, g, tip} = frame($("scatter"), W, H, m, y, ticks(lo, hi, 6), v => v + "°");
  for (const v of ticks(lo, hi, 8)) el("text", {x: x(v), y: H - m.b + 16, "text-anchor": "middle"}, g, v + "°");
  el("text", {x: (m.l + W - m.r) / 2, y: H - 2, "text-anchor": "middle"}, g, "Predicted maximum");
  el("text", {x: m.l + 4, y: m.t + 10}, g, "Actual maximum");
  el("line", {x1: x(lo), y1: y(lo), x2: x(hi), y2: y(hi), stroke: css("--axis")}, g);
  el("line", {x1: x(L), x2: x(L), y1: m.t, y2: H - m.b, stroke: css("--ink2"), opacity: .6}, g);
  el("line", {x1: m.l, x2: W - m.r, y1: y(M.hot), y2: y(M.hot), stroke: css("--ink2"), opacity: .6}, g);
  el("text", {x: x(L) + 4, y: H - m.b - 6}, g, `Alert at ${L}°`);
  el("text", {x: m.l + 4, y: y(M.hot) - 6}, g, `Very hot ${M.hot}°`);
  for (const r of D.daily) el("circle", {cx: x(r[n]), cy: y(r.a), r: 3, fill: col(n), "fill-opacity": .45}, g);
  el("text", {x: W - m.r - 4, y: m.t + 14, "text-anchor": "end", class: "lbl"}, g, `Caught: ${mm.hits}`);
  el("text", {x: x(L) - 6, y: m.t + 14, "text-anchor": "end", class: "lbl"}, g, `Missed: ${mm.misses}`);
  el("text", {x: W - m.r - 4, y: y(M.hot) + 18, "text-anchor": "end", class: "lbl"}, g, `False alarms: ${mm.false_alarms}`);
  const ring = el("circle", {r: 5, fill: col(n), stroke: css("--surface"), "stroke-width": 2, opacity: 0}, g);
  const hit = el("rect", {x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent"}, svg);
  hit.onpointermove = ev => {
    const p = pointer(svg, ev); let best = null, bd = 400;
    for (const r of D.daily) { const dx = x(r[n]) - p.x, dy = y(r.a) - p.y, dd = dx * dx + dy * dy; if (dd < bd) { bd = dd; best = r; } }
    if (!best) { tip.style.opacity = 0; ring.setAttribute("opacity", 0); return; }
    ring.setAttribute("cx", x(best[n])); ring.setAttribute("cy", y(best.a)); ring.setAttribute("opacity", 1);
    showTip($("scatter"), svg, tip, x(best[n]), y(best.a), [head(fmtD(best.d)), row(null, f1(best[n]) + "°C", "predicted"), row(null, f1(best.a) + "°C", "actual")]);
  };
  hit.onpointerleave = () => { tip.style.opacity = 0; ring.setAttribute("opacity", 0); };
  $("scsub").textContent = `${N[n]}: each dot is one test day. ${mm.hits} of ${mm.hits + mm.misses} very hot days caught; ${mm.false_alarms} false alarms.`;
}
drawScatter();

// ---------- monthly error, grouped columns
(function () {
  legend("monthLegend", D.shown, true);
  const R = D.monthly, W = 440, H = 260, m = {l: 34, r: 6, t: 12, b: 28};
  const top = Math.ceil(Math.max(...R.flatMap(r => D.shown.map(n => r[n]))) * 2) / 2;
  const band = (W - m.l - m.r) / R.length, y = lin(0, top, H - m.b, m.t);
  const {svg, g, tip} = frame($("month"), W, H, m, y, ticks(0, top, 4), v => v + "°");
  el("line", {x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, stroke: css("--axis")}, g);
  const k = D.shown.length, bw = Math.min(8, (band - 4) / k - 2);
  R.forEach((r, i) => {
    const cx = m.l + band * (i + .5);
    el("text", {x: cx, y: H - m.b + 16, "text-anchor": "middle"}, g, MON[r.m - 1][0]);
    D.shown.forEach((n, j) => {
      const X = cx + (j - k / 2) * (bw + 2) + 1, b = bar(g, X, H - m.b, y(r[n]), bw, col(n));
      b.onpointermove = () => showTip($("month"), svg, tip, X + bw, y(r[n]), [head(`${MON[r.m - 1]} (${r.n} days)`),
        ...D.shown.map(k => row(col(k), f2(r[k]) + "°C", N[k]))]);
      b.onpointerleave = () => tip.style.opacity = 0;
    });
  });
})();

// ---------- error distribution: share of days per 0.5°C bin, a line per model
(function () {
  const ms = D.ml; legend("histLegend", ms);
  const step = .5, keys = []; for (let b = -6; b <= 6; b += step) keys.push(b);
  const dist = {}; for (const n of ms) { dist[n] = keys.map(() => 0);
    for (const r of D.daily) { const e = Math.max(-6, Math.min(6, Math.round((r[n] - r.a) / step) * step)); dist[n][keys.indexOf(e)] += 1 / D.daily.length; } }
  const top = Math.max(...ms.flatMap(n => dist[n]));
  const W = 440, H = 260, m = {l: 40, r: 10, t: 12, b: 36};
  const x = lin(-6, 6, m.l, W - m.r), y = lin(0, top * 1.08, H - m.b, m.t);
  const {svg, g, tip} = frame($("hist"), W, H, m, y, ticks(0, top, 4), v => pct(v));
  for (const v of [-6, -4, -2, 0, 2, 4, 6]) el("text", {x: x(v), y: H - m.b + 16, "text-anchor": "middle"}, g, (v > 0 ? "+" : "") + v + "°");
  el("text", {x: (m.l + W - m.r) / 2, y: H - 2, "text-anchor": "middle"}, g, "← too cool   error   too warm →");
  el("line", {x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, stroke: css("--axis")}, g);
  for (const n of ms) el("path", {d: keys.map((b, i) => (i ? "L" : "M") + x(b) + "," + y(dist[n][i])).join(""), fill: "none", stroke: col(n), "stroke-width": 2, "stroke-linejoin": "round"}, g);
  const cross = el("line", {y1: m.t, y2: H - m.b, stroke: css("--axis"), opacity: 0}, g);
  const hit = el("rect", {x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent"}, svg);
  hit.onpointermove = ev => {
    const p = pointer(svg, ev), b = Math.max(-6, Math.min(6, Math.round(x.inv(p.x) / step) * step)), i = keys.indexOf(b);
    cross.setAttribute("x1", x(b)); cross.setAttribute("x2", x(b)); cross.setAttribute("opacity", 1);
    showTip($("hist"), svg, tip, x(b), y(Math.max(...ms.map(n => dist[n][i]))), [head(`error ${b > 0 ? "+" : ""}${b}°C (±0.25)`),
      ...ms.map(n => row(col(n), (dist[n][i] * 100).toFixed(1) + "%", "of days, " + N[n]))]);
  };
  hit.onpointerleave = () => { tip.style.opacity = 0; cross.setAttribute("opacity", 0); };
})();

// ---------- tuning: each model's settings, sorted worst to best, on a shared y scale
(function () {
  $("tunwrap").innerHTML = D.tuned.map(n => `<div id="tun_${n}"></div>`).join("");
  const all = D.tuned.flatMap(n => D.tuning[n]).map(t => t.mae);
  const lo = Math.min(...all), hi = Math.max(...all), pad = (hi - lo) * .1;
  for (const [n, id] of D.tuned.map(n => [n, "tun_" + n])) { const c = col({ann: "ann5"}[n] || n) || css("--ink2");
    const T = D.tuning[n].slice().sort((a, b) => b.mae - a.mae), W = D.tuned.length > 2 ? 300 : 440, H = 230, m = {l: 44, r: 12, t: 26, b: 28};
    const x = lin(0, T.length - 1, m.l + 8, W - m.r - 8), y = lin(lo - pad, hi + pad, H - m.b, m.t);
    const {svg, g, tip} = frame($(id), W, H, m, y, ticks(lo - pad, hi + pad, 4), v => v.toFixed(2) + "°");
    el("text", {x: m.l, y: 12, class: "lbl"}, g, N[n]);
    el("text", {x: (m.l + W - m.r) / 2, y: H - 4, "text-anchor": "middle"}, g, `${T.length} settings, worst to best`);
    T.forEach((t, i) => {
      const last = i === T.length - 1;
      el("circle", {cx: x(i), cy: y(t.mae), r: last ? 5 : 4, fill: c, "fill-opacity": last ? 1 : .55, stroke: css("--surface"), "stroke-width": 2}, g);
      if (last) el("text", {x: x(i), y: y(t.mae) + 20, "text-anchor": "end", class: "lbl"}, g, `Chosen ${t.mae.toFixed(3)}°`);
      const hc = el("circle", {cx: x(i), cy: y(t.mae), r: 9, fill: "transparent"}, g);
      hc.onpointermove = () => showTip($(id), svg, tip, x(i), y(t.mae), [row(null, t.mae.toFixed(3) + "°C", "validation error"),
        ...Object.entries(t.params).map(([k, v]) => head(`${k.replace(/_/g, " ")}: ${Array.isArray(v) ? v.join(" × ") : v}`))]);
      hc.onpointerleave = () => tip.style.opacity = 0;
    });
  }
  const pb = D.params.boost, pa = D.params.ann, pr = D.params.rf;
  $("tunsub").textContent = `Each dot is one combination of settings, scored on ${M.val} only. ` +
    `Chosen boosting: learning rate ${pb.learning_rate}, ${pb.max_iter} trees of ${pb.max_leaf_nodes} leaves, at least ${pb.min_samples_leaf} days per leaf. ` +
    (pr ? `Chosen random forest: ${pr.n_estimators} trees, ${Math.round(pr.max_features * 100)}% of inputs tried per split, at least ${pr.min_samples_leaf} days per leaf. ` : "") +
    `Chosen network: hidden layers ${pa.hidden_layer_sizes.join(" × ")} neurons, L2 penalty ${pa.alpha}, ${pa.max_iter} training epochs. ` +
    `The averaged network and the blend reuse these settings. Test error before → after tuning: ` + D.tuned.map(n => `${N[n]} ${D.metrics[n + "_default"].mae.toFixed(3)} → ${D.metrics[n].mae.toFixed(3)}°C`).join("; ") + ".";
})();

// ---------- table
(function () {
  const cols = [["alert_at", "Alert level °C", 1], ["mae", "Avg error °C", 2], ["rmse", "RMSE °C", 2], ["skill", "Skill", "%"], ["mae_may_oct", "Avg error May–Oct", 2],
    ["recall", "Hit rate", "%"], ["false", "False alarm ratio", "%"], ["csi", "CSI", 2], ["hits", "Caught", 0], ["misses", "Missed", 0], ["false_alarms", "False alarms", 0]];
  const order = ["hko_gfs_sun", "hko_gfs", "combo", "hko", "hko_cal", "gfs_cal", "blend", "ann5", "boost", "ann", "rf", "ridge", "persistence", "boost_default", "ann_default", "rf_default"];
  const name = n => n.endsWith("_default") ? N[n.replace("_default", "")] + ", before tuning" : N[n] + (["persistence", "hko", "hko_cal", "gfs_cal", "combo", "hko_gfs", "hko_gfs_sun"].includes(n) ? "" : ", tuned");
  let h = "<table><thead><tr><th>Model</th>" + cols.map(c => `<th>${c[1]}</th>`).join("") + "</tr></thead><tbody>";
  for (const n of order) { const r = D.metrics[n]; if (!r) continue;
    h += `<tr><td>${name(n)}${n === M.best ? " ✓" : ""}</td>` + cols.map(([k, , d]) => `<td>${d === "%" ? pct(r[k]) : (+r[k]).toFixed(d)}</td>`).join("") + "</tr>"; }
  $("table").innerHTML = h + "</tbody></table>";
})();
</script>
</body>
</html>
"""
