"""Writes reports/model_report.html: a self-contained page (no server, no build) showing how well the model works
on the test years. Called by pipeline.py; the data is embedded as JSON and drawn as SVG in the browser."""
import json
import numpy as np, pandas as pd


def build(t, preds, best, res_test, res_def, tuning, params, meta):
    """t: observed next-day max on test days, preds: {name: predictions}, indexed by the 'today' date."""
    p, q = preds[best], preds["persistence"]
    day = t.index + pd.Timedelta(days=1)  # the date being forecast
    daily = [dict(d=str(d.date()), a=round(float(a), 1), p=round(float(b), 2), q=round(float(c), 1))
             for d, a, b, c in zip(day, t.values, p.values, q.values)]
    hot = t >= meta["hot"]
    sweep = []
    for thr in np.arange(30.0, 34.01, 0.25):
        al = p >= thr
        a, b, c = int((al & hot).sum()), int((al & ~hot).sum()), int((~al & hot).sum())
        sweep.append(dict(t=float(thr), recall=a / max(a + c, 1), far=b / max(a + b, 1), hits=a, fa=b, miss=c))
    err_m, err_q = (p - t).abs(), (q - t).abs()
    monthly = [dict(m=int(m), model=float(err_m[day.month == m].mean()), pers=float(err_q[day.month == m].mean()),
                    n=int((day.month == m).sum())) for m in range(1, 13) if (day.month == m).any()]
    tun = tuning[tuning.model == best].drop(columns="model")
    tun = [dict(mae=float(r.val_mae), params={k: (v.item() if hasattr(v, "item") else v) for k, v in r.items()
                                               if k != "val_mae" and pd.notna(v)}) for _, r in tun.iterrows()]
    keep = ["mae", "rmse", "skill", "mae_may_oct", "recall", "false", "csi", "hits", "false_alarms", "misses", "correct_neg"]
    metrics = {n: {k: r[k] for k in keep} for n, r in res_test.items()}
    metrics.update({f"{n} (before tuning)": {k: r[k] for k in keep} for n, r in res_def.items() if n == best})
    return dict(meta=dict(meta, best=best, params=params[best], n=len(t), hot_days=int(hot.sum())),
                daily=daily, sweep=sweep, monthly=monthly, tuning=tun, metrics=metrics)


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(PAGE.replace("/*DATA*/", json.dumps(data, default=float)), encoding="utf-8")


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hylas forecast model: how well it works</title>
<style>
:root{color-scheme:light;--page:#f9f9f9;--surface:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--axis:#c2c2c2;
--s1:#257de0;--s2:#f47230;--ring:rgba(11,11,11,.10);--good:#006c10}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--page:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;
--grid:#303030;--axis:#474747;--s1:#338ced;--s2:#e76624;--ring:rgba(255,255,255,.10);--good:#53c556}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:980px;margin:0 auto;padding:28px 20px 60px}
h1{font-size:1.5rem;margin:0 0 4px}h2{font-size:1.1rem;margin:0 0 2px}
.sub{color:var(--ink2);margin:0 0 14px}
.card{background:var(--surface);border-radius:8px;box-shadow:0 0 0 1px var(--ring);padding:18px 20px;margin:16px 0;position:relative}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:16px 0}
.tile{background:var(--surface);border-radius:8px;box-shadow:0 0 0 1px var(--ring);padding:14px 16px}
.tile .l{color:var(--ink2);font-size:.85rem}.tile .v{font-size:1.9rem;font-weight:600;line-height:1.2}
.tile .d{font-size:.85rem;color:var(--ink2)}.tile .d b{color:var(--good);font-weight:600}
.legend{display:flex;gap:16px;flex-wrap:wrap;color:var(--ink2);font-size:.85rem;margin:6px 0 4px}
.legend span::before{content:"";display:inline-block;width:14px;height:2px;border-radius:1px;background:var(--c);vertical-align:middle;margin-right:6px}
.legend span.dot::before{width:8px;height:8px;border-radius:50%}
.chips{display:flex;gap:6px;margin:8px 0}
.chips button{font:inherit;font-size:.85rem;padding:3px 12px;border-radius:999px;border:1px solid var(--axis);background:transparent;color:var(--ink);cursor:pointer}
.chips button[aria-pressed=true]{background:var(--ink);color:var(--surface);border-color:var(--ink)}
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
th,td{padding:5px 8px;border-bottom:1px solid var(--grid);text-align:right}th:first-child,td:first-child{text-align:left}
th{color:var(--ink2);font-weight:500}
details summary{cursor:pointer;color:var(--ink2);font-size:.85rem;margin-top:8px}
.note{color:var(--ink2);font-size:.85rem;margin:8px 0 0}
</style>
</head>
<body>
<main>
<h1>Hylas forecast model: how well it works</h1>
<p class="sub" id="intro"></p>
<div class="tiles" id="tiles"></div>

<div class="card">
  <h2>Predicted vs actual daily maximum</h2>
  <p class="sub">Each line is one day's maximum temperature. The model's forecast was made the evening before.</p>
  <div class="chips" id="years"></div>
  <div class="legend"><span style="--c:var(--s1)">Actual</span><span style="--c:var(--s2)">Predicted the day before</span></div>
  <div id="line"></div>
</div>

<div class="card">
  <h2>Did the alert fire on very hot days?</h2>
  <p class="sub" id="scsub"></p>
  <div id="scatter"></div>
  <p class="note">Top right: very hot days the alert caught. Top left: very hot days it missed. Bottom right: false alarms. The diagonal is a perfect forecast.</p>
</div>

<div class="card">
  <h2>Choosing the alert level</h2>
  <p class="sub">Lower the alert level and it catches more very hot days, but more alerts turn out to be false. Measured on the test years, so use it to understand the trade-off, not to pick the level.</p>
  <div class="legend"><span style="--c:var(--s1)">Very hot days caught</span><span style="--c:var(--s2)">Alerts that were false</span></div>
  <div id="sweep"></div>
</div>

<div class="two">
  <div class="card">
    <h2>How big are the errors?</h2>
    <p class="sub">Predicted minus actual, number of days. Left of zero: the forecast was too cool.</p>
    <div id="hist"></div>
  </div>
  <div class="card">
    <h2>Average error by month</h2>
    <p class="sub">Model vs the baseline "tomorrow = today", °C.</p>
    <div class="legend"><span class="dot" style="--c:var(--s1)">Model</span><span class="dot" style="--c:var(--s2)">Tomorrow = today</span></div>
    <div id="month"></div>
  </div>
</div>

<div class="card">
  <h2>Hyperparameter tuning</h2>
  <p class="sub" id="tunsub"></p>
  <div id="tuning"></div>
</div>

<div class="card">
  <h2>All test numbers</h2>
  <div id="table"></div>
  <p class="note">Hit rate = very hot days caught ÷ very hot days. False alarm ratio = false alarms ÷ alerts. CSI = hits ÷ (hits + misses + false alarms). Skill = error reduction vs "tomorrow = today".</p>
</div>
<p class="note">Research prototype. It does not replace official Hong Kong Observatory warnings.</p>
</main>
<script>
const D = /*DATA*/;
const M = D.meta, NS = "http://www.w3.org/2000/svg";
const $ = id => document.getElementById(id);
const css = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const f1 = x => x.toFixed(1), pct = x => Math.round(x * 100) + "%";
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
  const out = []; for (let v = Math.ceil(a / step) * step; v <= b + 1e-9; v += step) out.push(+v.toFixed(6)); return out;
}
// frame: svg with margins, horizontal gridlines and y ticks
function frame(host, W, H, m, y, yt, yfmt) {
  host.innerHTML = "";
  host.style.position = "relative";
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
function showTip(host, svg, tip, x, y, html) {
  tip.innerHTML = ""; html.forEach(n => tip.appendChild(n)); tip.style.opacity = 1;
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

// ---------- intro and tiles
const mt = D.metrics[M.best], mp = D.metrics.persistence, md = D.metrics[M.best + " (before tuning)"];
$("intro").textContent = `Gradient-boosted trees (scikit-learn), trained on ${M.train}, tuned and chosen on ${M.val}, ` +
  `then tested once on ${fmtD(M.test_from)} to ${fmtD(M.test_to)} (${M.n.toLocaleString()} days, ${M.hot_days} very hot days of ${M.hot}°C or more). ` +
  `The alert fires when the predicted maximum is ${M.alert_at}°C or more.`;
const tiles = [
  ["Average error", mt.mae.toFixed(2) + "°C", `<b>${pct(mt.skill)} better</b> than "tomorrow = today" (${f1(mp.mae)}°C)`],
  ["Within 2°C of actual", pct(D.daily.filter(r => Math.abs(r.p - r.a) <= 2).length / D.daily.length), "of test days"],
  ["Very hot days caught", `${mt.hits} of ${mt.hits + mt.misses}`, `${pct(mt.recall)} hit rate; ${mt.misses} missed`],
  ["Alerts that were false", `${mt.false_alarms} of ${mt.hits + mt.false_alarms}`, `${pct(mt.false)} false alarm ratio`],
];
$("tiles").innerHTML = tiles.map(([l, v, d]) => `<div class="tile"><div class="l">${l}</div><div class="v">${v}</div><div class="d">${d}</div></div>`).join("");

// ---------- line chart: actual vs predicted, filter by year
const years = [...new Set(D.daily.map(r => r.d.slice(0, 4)))];
let year = years.includes("2025") ? "2025" : years[0];
$("years").innerHTML = ["All", ...years].map(y => `<button aria-pressed="${y === year}" data-y="${y}">${y}</button>`).join("");
$("years").onclick = e => { const b = e.target.closest("button"); if (!b) return; year = b.dataset.y;
  $("years").querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", x === b)); drawLine(); };
function drawLine() {
  const rows = D.daily.filter(r => year === "All" || r.d.startsWith(year));
  const W = 900, H = 320, m = {l: 40, r: 70, t: 12, b: 28};
  const t0 = +new Date(rows[0].d), t1 = +new Date(rows[rows.length - 1].d);
  const lo = Math.floor(Math.min(...rows.map(r => Math.min(r.a, r.p))) - 1), hi = Math.ceil(Math.max(...rows.map(r => Math.max(r.a, r.p))) + 1);
  const x = lin(t0, t1, m.l, W - m.r), y = lin(lo, hi, H - m.b, m.t);
  const {svg, g, tip} = frame($("line"), W, H, m, y, ticks(lo, hi, 5), v => v + "°");
  // month ticks
  for (const r of rows) if (r.d.endsWith("-01")) {
    const mo = +r.d.slice(5, 7); if (year === "All" && mo % 3 !== 1) continue;
    el("text", {x: x(+new Date(r.d)), y: H - 8, "text-anchor": "middle"}, g, MON[mo - 1] + (mo === 1 || year !== "All" && r === rows[0] ? "" : "") + (year === "All" && mo === 1 ? " " + r.d.slice(0, 4) : ""));
  }
  el("line", {x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, stroke: css("--axis")}, g);
  if (hi > M.hot) {
    el("line", {x1: m.l, x2: W - m.r, y1: y(M.hot), y2: y(M.hot), stroke: css("--ink2"), "stroke-width": 1, "stroke-dasharray": "0"}, g).style.opacity = .6;
    el("text", {x: W - m.r + 6, y: y(M.hot) + 4, class: "lbl"}, g, `Very hot ${M.hot}°`);
  }
  const path = key => rows.map((r, i) => (i ? "L" : "M") + x(+new Date(r.d)).toFixed(1) + "," + y(r[key]).toFixed(1)).join("");
  el("path", {d: path("a"), fill: "none", stroke: css("--s1"), "stroke-width": year === "All" ? 1.2 : 2, "stroke-linejoin": "round"}, g);
  el("path", {d: path("p"), fill: "none", stroke: css("--s2"), "stroke-width": year === "All" ? 1.2 : 2, "stroke-linejoin": "round"}, g);
  const cross = el("line", {y1: m.t, y2: H - m.b, stroke: css("--axis"), opacity: 0}, g);
  const d1 = el("circle", {r: 4, fill: css("--s1"), stroke: css("--surface"), "stroke-width": 2, opacity: 0}, g);
  const d2 = el("circle", {r: 4, fill: css("--s2"), stroke: css("--surface"), "stroke-width": 2, opacity: 0}, g);
  const hit = el("rect", {x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent"}, svg);
  hit.onpointermove = ev => {
    const p = pointer(svg, ev), tt = x.inv(p.x);
    let r = rows[0]; for (const q of rows) if (Math.abs(+new Date(q.d) - tt) < Math.abs(+new Date(r.d) - tt)) r = q;
    const X = x(+new Date(r.d));
    cross.setAttribute("x1", X); cross.setAttribute("x2", X); cross.setAttribute("opacity", 1);
    d1.setAttribute("cx", X); d1.setAttribute("cy", y(r.a)); d1.setAttribute("opacity", 1);
    d2.setAttribute("cx", X); d2.setAttribute("cy", y(r.p)); d2.setAttribute("opacity", 1);
    const err = r.p - r.a;
    showTip($("line"), svg, tip, X, Math.min(y(r.a), y(r.p)), [head(fmtD(r.d)), row(css("--s1"), f1(r.a) + "°C", "actual"),
      row(css("--s2"), f1(r.p) + "°C", "predicted"), row(null, (err > 0 ? "+" : "") + f1(err) + "°C", "error"),
      ...(r.a >= M.hot || r.p >= M.alert_at ? [row(null, r.p >= M.alert_at ? (r.a >= M.hot ? "Hit" : "False alarm") : "Missed", "very hot day alert")] : [])]);
  };
  hit.onpointerleave = () => { tip.style.opacity = 0; [cross, d1, d2].forEach(e => e.setAttribute("opacity", 0)); };
}
drawLine();

// ---------- scatter: predicted (x) vs actual (y), quadrants by alert level and very hot threshold
(function () {
  const W = 900, H = 420, m = {l: 40, r: 20, t: 12, b: 36};
  const lo = Math.floor(Math.min(...D.daily.map(r => Math.min(r.a, r.p)))) - 1, hi = Math.ceil(Math.max(...D.daily.map(r => Math.max(r.a, r.p)))) + 1;
  const x = lin(lo, hi, m.l, W - m.r), y = lin(lo, hi, H - m.b, m.t);
  const {svg, g, tip} = frame($("scatter"), W, H, m, y, ticks(lo, hi, 6), v => v + "°");
  for (const v of ticks(lo, hi, 8)) el("text", {x: x(v), y: H - m.b + 16, "text-anchor": "middle"}, g, v + "°");
  el("text", {x: (m.l + W - m.r) / 2, y: H - 2, "text-anchor": "middle"}, g, "Predicted maximum");
  el("text", {x: m.l + 4, y: m.t + 10}, g, "Actual maximum");
  el("line", {x1: x(lo), y1: y(lo), x2: x(hi), y2: y(hi), stroke: css("--axis")}, g);
  el("line", {x1: x(M.alert_at), x2: x(M.alert_at), y1: m.t, y2: H - m.b, stroke: css("--ink2"), opacity: .6}, g);
  el("line", {x1: m.l, x2: W - m.r, y1: y(M.hot), y2: y(M.hot), stroke: css("--ink2"), opacity: .6}, g);
  el("text", {x: x(M.alert_at) + 4, y: H - m.b - 6}, g, `Alert at ${M.alert_at}°`);
  el("text", {x: m.l + 4, y: y(M.hot) - 6}, g, `Very hot ${M.hot}°`);
  const ds = [];
  for (const r of D.daily) ds.push([el("circle", {cx: x(r.p), cy: y(r.a), r: 3, fill: css("--s1"), "fill-opacity": .45}, g), r]);
  el("text", {x: W - m.r - 4, y: m.t + 14, "text-anchor": "end", class: "lbl"}, g, `Caught: ${mt.hits}`);
  el("text", {x: x(M.alert_at) - 6, y: m.t + 14, "text-anchor": "end", class: "lbl"}, g, `Missed: ${mt.misses}`);
  el("text", {x: W - m.r - 4, y: y(M.hot) + 18, "text-anchor": "end", class: "lbl"}, g, `False alarms: ${mt.false_alarms}`);
  const ring = el("circle", {r: 5, fill: css("--s1"), stroke: css("--surface"), "stroke-width": 2, opacity: 0}, g);
  const hit = el("rect", {x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent"}, svg);
  hit.onpointermove = ev => {
    const p = pointer(svg, ev); let best = null, bd = 400;
    for (const [c, r] of ds) { const dx = x(r.p) - p.x, dy = y(r.a) - p.y, dd = dx * dx + dy * dy; if (dd < bd) { bd = dd; best = r; } }
    if (!best) { tip.style.opacity = 0; ring.setAttribute("opacity", 0); return; }
    ring.setAttribute("cx", x(best.p)); ring.setAttribute("cy", y(best.a)); ring.setAttribute("opacity", 1);
    showTip($("scatter"), svg, tip, x(best.p), y(best.a), [head(fmtD(best.d)), row(null, f1(best.p) + "°C", "predicted"), row(null, f1(best.a) + "°C", "actual")]);
  };
  hit.onpointerleave = () => { tip.style.opacity = 0; ring.setAttribute("opacity", 0); };
  $("scsub").textContent = `Each dot is one test day. ${mt.hits} of ${mt.hits + mt.misses} very hot days were caught; ${mt.false_alarms} alerts were false alarms.`;
})();

// ---------- threshold sweep
(function () {
  const S = D.sweep, W = 900, H = 300, m = {l: 44, r: 150, t: 12, b: 36};
  const x = lin(S[0].t, S[S.length - 1].t, m.l, W - m.r), y = lin(0, 1, H - m.b, m.t);
  const {svg, g, tip} = frame($("sweep"), W, H, m, y, [0, .25, .5, .75, 1], v => Math.round(v * 100) + "%");
  for (const s of S) if (s.t % 1 === 0 || s.t % 1 === .5) el("text", {x: x(s.t), y: H - m.b + 16, "text-anchor": "middle"}, g, s.t + "°");
  el("text", {x: (m.l + W - m.r) / 2, y: H - 2, "text-anchor": "middle"}, g, "Alert fires when predicted maximum is at least");
  el("line", {x1: x(M.alert_at), x2: x(M.alert_at), y1: m.t, y2: H - m.b, stroke: css("--ink2"), opacity: .6}, g);
  el("text", {x: x(M.alert_at) + 4, y: m.t + 10}, g, `Current: ${M.alert_at}°`);
  for (const [k, c, name] of [["recall", "--s1", "caught"], ["far", "--s2", "false"]]) {
    el("path", {d: S.map((s, i) => (i ? "L" : "M") + x(s.t) + "," + y(s[k])).join(""), fill: "none", stroke: css(c), "stroke-width": 2, "stroke-linejoin": "round"}, g);
    const last = S[S.length - 1];
    el("circle", {cx: x(last.t), cy: y(last[k]), r: 4, fill: css(c), stroke: css("--surface"), "stroke-width": 2}, g);
    el("text", {x: x(last.t) + 10, y: y(last[k]) + 4, class: "lbl"}, g, `${pct(last[k])} ${name}`);
  }
  const cross = el("line", {y1: m.t, y2: H - m.b, stroke: css("--axis"), opacity: 0}, g);
  const hit = el("rect", {x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: "transparent"}, svg);
  hit.onpointermove = ev => {
    const p = pointer(svg, ev), tt = x.inv(p.x); let s = S[0]; for (const q of S) if (Math.abs(q.t - tt) < Math.abs(s.t - tt)) s = q;
    cross.setAttribute("x1", x(s.t)); cross.setAttribute("x2", x(s.t)); cross.setAttribute("opacity", 1);
    showTip($("sweep"), svg, tip, x(s.t), y(Math.max(s.recall, s.far)), [head(`Alert at ${s.t}°C`),
      row(css("--s1"), pct(s.recall), `very hot days caught (${s.hits}, ${s.miss} missed)`), row(css("--s2"), pct(s.far), `alerts false (${s.fa})`)]);
  };
  hit.onpointerleave = () => { tip.style.opacity = 0; cross.setAttribute("opacity", 0); };
})();

// ---------- error histogram (single series)
(function () {
  const W = 440, H = 260, m = {l: 40, r: 10, t: 12, b: 36}, step = .5;
  const bins = new Map(); for (const r of D.daily) { const b = Math.max(-6, Math.min(5.5, Math.floor((r.p - r.a) / step) * step)); bins.set(b, (bins.get(b) || 0) + 1); }
  const keys = []; for (let b = -6; b <= 5.5; b += step) keys.push(b);
  const top = Math.max(...bins.values());
  const x = lin(-6, 6, m.l, W - m.r), y = lin(0, top * 1.05, H - m.b, m.t);
  const {svg, g, tip} = frame($("hist"), W, H, m, y, ticks(0, top, 4), v => v);
  for (const v of [-6, -4, -2, 0, 2, 4, 6]) el("text", {x: x(v), y: H - m.b + 16, "text-anchor": "middle"}, g, (v > 0 ? "+" : "") + v + "°");
  el("line", {x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, stroke: css("--axis")}, g);
  const bw = x(step) - x(0) - 2;
  for (const b of keys) {
    const n = bins.get(b) || 0; if (!n) continue;
    const X = x(b) + 1, Y = y(n), h = H - m.b - Y, r = Math.min(4, h, bw / 2);
    const bar = el("path", {d: `M${X},${H - m.b}V${Y + r}Q${X},${Y} ${X + r},${Y}H${X + bw - r}Q${X + bw},${Y} ${X + bw},${Y + r}V${H - m.b}Z`, fill: css("--s1")}, g);
    bar.onpointermove = () => showTip($("hist"), svg, tip, X + bw, Y, [row(null, n, "days"), head(`error ${b >= 0 ? "+" : ""}${b} to ${b + step >= 0 ? "+" : ""}${b + step}°C`)]);
    bar.onpointerleave = () => tip.style.opacity = 0;
  }
})();

// ---------- monthly MAE, grouped columns (model vs persistence)
(function () {
  const R = D.monthly, W = 440, H = 260, m = {l: 34, r: 10, t: 12, b: 28};
  const top = Math.max(...R.map(r => Math.max(r.model, r.pers)));
  const band = (W - m.l - m.r) / R.length, y = lin(0, Math.ceil(top * 2) / 2, H - m.b, m.t);
  const {svg, g, tip} = frame($("month"), W, H, m, y, ticks(0, Math.ceil(top * 2) / 2, 4), v => v + "°");
  el("line", {x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, stroke: css("--axis")}, g);
  const bw = Math.min(12, band / 2 - 4);
  R.forEach((r, i) => {
    const cx = m.l + band * (i + .5);
    el("text", {x: cx, y: H - m.b + 16, "text-anchor": "middle"}, g, MON[r.m - 1][0]);
    [["model", "--s1", -bw - 1], ["pers", "--s2", 1]].forEach(([k, c, off]) => {
      const X = cx + off, Y = y(r[k]), rr = Math.min(4, bw / 2);
      const bar = el("path", {d: `M${X},${H - m.b}V${Y + rr}Q${X},${Y} ${X + rr},${Y}H${X + bw - rr}Q${X + bw},${Y} ${X + bw},${Y + rr}V${H - m.b}Z`, fill: css(c)}, g);
      bar.onpointermove = () => showTip($("month"), svg, tip, X + bw, Y, [head(MON[r.m - 1] + ` (${r.n} days)`), row(css("--s1"), f1(r.model) + "°C", "model"), row(css("--s2"), f1(r.pers) + "°C", "tomorrow = today")]);
      bar.onpointerleave = () => tip.style.opacity = 0;
    });
  });
})();

// ---------- tuning: every setting's validation error, sorted
(function () {
  const T = D.tuning.slice().sort((a, b) => b.mae - a.mae), W = 900, H = 240, m = {l: 44, r: 170, t: 12, b: 28};
  const lo = Math.min(...T.map(t => t.mae)), hi = Math.max(...T.map(t => t.mae)), pad = (hi - lo) * .1;
  const x = lin(0, T.length - 1, m.l + 6, W - m.r), y = lin(lo - pad, hi + pad, H - m.b, m.t);
  const {svg, g, tip} = frame($("tuning"), W, H, m, y, ticks(lo - pad, hi + pad, 4), v => v.toFixed(2) + "°");
  el("text", {x: (m.l + W - m.r) / 2, y: H - 4, "text-anchor": "middle"}, g, `${T.length} settings tried, worst to best`);
  T.forEach((t, i) => {
    const best = i === T.length - 1;
    const c = el("circle", {cx: x(i), cy: y(t.mae), r: best ? 5 : 4, fill: css(best ? "--s2" : "--s1"), stroke: css("--surface"), "stroke-width": 2}, g);
    if (best) el("text", {x: x(i) + 10, y: y(t.mae) + 4, class: "lbl"}, g, `Chosen: ${t.mae.toFixed(3)}°C`);
    const hitc = el("circle", {cx: x(i), cy: y(t.mae), r: 9, fill: "transparent"}, g);
    hitc.onpointermove = () => showTip($("tuning"), svg, tip, x(i), y(t.mae), [row(null, t.mae.toFixed(3) + "°C", "validation error"),
      ...Object.entries(t.params).map(([k, v]) => head(`${k.replace(/_/g, " ")}: ${v}`))]);
    hitc.onpointerleave = () => tip.style.opacity = 0;
  });
  const p = M.params;
  $("tunsub").textContent = `Each dot is one combination of settings, scored on the validation years (${M.val}) only. ` +
    `Chosen: learning rate ${p.learning_rate}, ${p.max_iter} trees, ${p.max_leaf_nodes} leaves per tree, at least ${p.min_samples_leaf} days per leaf, ` +
    `L2 penalty ${p.l2_regularization}. On the test years, tuning moved the average error from ${f1(md.mae)}°C to ${f1(mt.mae)}°C ` +
    `(${md.mae.toFixed(3)} → ${mt.mae.toFixed(3)}) and very hot days caught from ${md.hits} to ${mt.hits}.`;
})();

// ---------- table
(function () {
  const cols = [["mae", "Avg error °C", 2], ["rmse", "RMSE °C", 2], ["skill", "Skill", "%"], ["mae_may_oct", "Avg error May–Oct", 2],
    ["recall", "Hit rate", "%"], ["false", "False alarm ratio", "%"], ["csi", "CSI", 2], ["hits", "Caught", 0], ["misses", "Missed", 0], ["false_alarms", "False alarms", 0]];
  const names = {persistence: "Tomorrow = today", ridge: "Ridge (tuned)", boost: "Boosting (tuned)"};
  let h = "<table><thead><tr><th>Model</th>" + cols.map(c => `<th>${c[1]}</th>`).join("") + "</tr></thead><tbody>";
  for (const [n, r] of Object.entries(D.metrics))
    h += `<tr><td>${names[n] || n.replace("boost", "Boosting").replace("ridge", "Ridge")}${n === M.best ? " ✓" : ""}</td>` +
      cols.map(([k, , d]) => `<td>${d === "%" ? pct(r[k]) : (+r[k]).toFixed(d)}</td>`).join("") + "</tr>";
  $("table").innerHTML = h + "</tbody></table>";
})();
</script>
</body>
</html>
"""
