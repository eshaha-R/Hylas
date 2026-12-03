/* Hylas phone linking (README B.11).
   Keeps the shared state (localStorage "hylas-checkin-v1") the same on every phone and tablet that has the
   family's code, through the Supabase functions in supabase/setup.sql. Plain fetch, no library.
   - Without a family code, or offline, nothing changes: the app works on its own as before.
   - Saves are sent shortly after each change; other phones' changes are fetched every 3 seconds.
   - If two phones change things at once, the changes are merged (see merge below).
   Per-device settings (language, text size, theme, "who is using this phone") are not shared. */
(() => {
  // Public project address and publishable key: meant to sit in a web page. The tables are locked;
  // only the hylas_* functions can be called, and they need the family code.
  const SUPA = "https://portbfxoxteezsekefqf.supabase.co";
  const KEY = "sb_publishable_d5ey_yP4ATUsPmWeftYWlA_Gzae-3Ap";
  const STATE = "hylas-checkin-v1", LINK = "hylas-family-v1";
  const POLL_MS = 3000, POLL_HIDDEN_MS = 15000;

  const read = k => { try { return JSON.parse(localStorage.getItem(k) || "null"); } catch (e) { return null; } };
  const write = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
  const J = v => JSON.stringify(v === undefined ? null : v);
  const clean = c => String(c || "").toUpperCase().replace(/[^0-9A-Z]/g, "");

  let hooks = {onRemote() {}, onStatus() {}};
  let status = "off", lastSync = 0, busy = false, again = false, timer = 0, pollT = 0;
  const link = () => read(LINK);           // {code, rev, base}; read fresh so several tabs agree
  const setStatus = s => { if (s === "ok") lastSync = Date.now(); if (s !== status || s === "ok") { status = s; hooks.onStatus(); } };

  async function rpc(fn, args) {
    const r = await fetch(`${SUPA}/rest/v1/rpc/${fn}`, {
      method: "POST", headers: {apikey: KEY, "Content-Type": "application/json"}, body: JSON.stringify(args)});
    if (!r.ok) { const e = new Error(fn + " " + r.status); e.http = r.status; throw e; }
    const txt = await r.text();
    return txt ? JSON.parse(txt) : null;
  }

  /* Three-way merge, one top-level field at a time. base = last state both sides agreed on.
     A field only one side changed takes that side. A field both changed: the log and daily histories are
     combined, everything else takes this phone's version (the most recent action here). */
  function merge(base, mine, theirs) {
    base = base || {}; mine = mine || {}; theirs = theirs || {};
    const out = {};
    for (const k of new Set([...Object.keys(mine), ...Object.keys(theirs), ...Object.keys(base)])) {
      const b = J(base[k]), m = J(mine[k]), t = J(theirs[k]);
      let v;
      if (m === b) v = theirs[k];
      else if (t === b || t === m) v = mine[k];
      else if (k === "log") {
        const seen = new Set();
        v = [...(mine.log || []), ...(theirs.log || [])].filter(e => { const id = e.t + "|" + e.k; if (seen.has(id)) return false; seen.add(id); return true; })
          .sort((x, y) => y.t - x.t).slice(0, 50);
      } else if (k === "history") {
        v = Object.assign({}, theirs.history);
        for (const [day, h] of Object.entries(mine.history || {})) {
          const o = v[day]; if (!o) { v[day] = h; continue; }
          const n = Object.assign({}, o, h);
          for (const f of ["asked", "ok", "missed", "help", "rem", "remOk"]) n[f] = Math.max(o[f] || 0, h[f] || 0);
          n.resp = (h.resp || []).length >= (o.resp || []).length ? h.resp : o.resp;
          v[day] = n;
        }
      } else if (k === "slotsDone" || k === "remDone") {
        v = Object.assign({}, theirs[k]);
        for (const [day, a] of Object.entries(mine[k] || {})) v[day] = [...new Set([...(v[day] || []), ...a])];
      } else v = mine[k];
      if (v !== undefined) out[k] = v;
    }
    return out;
  }

  // Take the server's state (merging in anything this phone hasn't sent yet) and tell the app.
  function takeRemote(L, rev, theirs) {
    const mine = read(STATE) || {}, dirty = J(mine) !== J(L.base);
    const next = dirty ? merge(L.base, mine, theirs) : theirs;
    write(LINK, {code: L.code, rev, base: theirs});       // link first, so other tabs see the new base
    write(STATE, next);
    hooks.onRemote();
    return J(next) !== J(theirs);                          // true: this phone still has changes to send
  }

  async function push() {
    let L = link(); if (!L) return;
    if (busy) { again = true; return; }
    busy = true; setStatus("busy");
    try {
      for (let tries = 0; tries < 4; tries++) {
        L = link(); if (!L) break;
        const mine = read(STATE) || {};
        if (J(mine) === J(L.base)) { setStatus("ok"); break; }
        const r = await rpc("hylas_save_family", {p_code: L.code, p_state: mine, p_base_rev: L.rev});
        if (r && r.ok) { write(LINK, {code: L.code, rev: r.rev, base: mine}); setStatus("ok"); continue; }
        if (!r || r.missing) { setStatus("gone"); break; }
        if (!takeRemote(L, r.rev, r.state)) { setStatus("ok"); break; }   // clash: merged, then try again
      }
    } catch (e) { setStatus("offline"); }
    busy = false;
    if (again) { again = false; push(); }
  }

  async function poll() {
    clearTimeout(pollT);
    const L = link();
    if (L && !busy) {
      try {
        const rev = await rpc("hylas_family_rev", {p_code: L.code});
        if (rev == null) setStatus("gone");
        else if (rev > L.rev) {
          const g = await rpc("hylas_get_family", {p_code: L.code});
          if (!g) setStatus("gone");
          else if (takeRemote(link() || L, g.rev, g.state)) push(); else setStatus("ok");
        } else if (J(read(STATE)) !== J(L.base)) push();
        else setStatus("ok");
      } catch (e) { setStatus("offline"); }
    }
    pollT = setTimeout(poll, document.hidden ? POLL_HIDDEN_MS : POLL_MS);
  }

  window.HylasSync = {
    init(h) {
      hooks = Object.assign(hooks, h);
      // ?family=CODE in the address joins that family once, then the code is taken out of the address bar.
      const q = new URLSearchParams(location.search), c = clean(q.get("family"));
      if (c) {
        q.delete("family");
        history.replaceState(null, "", location.pathname + (q.toString() ? "?" + q : "") + location.hash);
        const L = link();
        if (!L || L.code !== c) this.join(c).catch(() => {});
      }
      if (link()) { status = "busy"; poll(); } else pollT = setTimeout(poll, POLL_MS);
      document.addEventListener("visibilitychange", () => { if (!document.hidden) poll(); });
      window.addEventListener("online", () => poll());
    },
    changed() { if (!link()) return; clearTimeout(timer); timer = setTimeout(push, 400); },
    info() { const L = link(); return {code: L ? L.code : "", status: L ? status : "off", at: lastSync}; },
    async create() {
      const mine = read(STATE) || {};
      const r = await rpc("hylas_create_family", {p_state: mine});
      write(LINK, {code: r.code, rev: r.rev, base: mine});
      setStatus("ok"); poll();
      return r.code;
    },
    async join(code) {
      code = clean(code);
      if (code.length !== 12) throw Object.assign(new Error("bad code"), {bad: true});
      const g = await rpc("hylas_get_family", {p_code: code});
      if (!g) throw Object.assign(new Error("not found"), {bad: true});
      write(LINK, {code, rev: g.rev, base: g.state});
      write(STATE, g.state);
      hooks.onRemote(); setStatus("ok"); poll();
      return code;
    },
    async leave(deleteOnline) {
      const L = link();
      write(LINK, null); status = "off"; hooks.onStatus();
      if (L && deleteOnline) { try { await rpc("hylas_delete_family", {p_code: L.code}); } catch (e) {} }
    },
    shareUrl() { const L = link(); return L ? location.origin + location.pathname + "?family=" + L.code : ""; },
    merge,   // exposed for tests
  };
})();
