// Hylas sync (README B.13). Mirrors the app's localStorage state to Supabase so every phone sees
// the same family, and brings in the HomeHeat sensor's readings and button presses.
//
// Load order in a page: config.js, then this file, then the page script. This file loads the
// supabase-js library itself, only when sync is on.
// The page scripts are unchanged in how they save: they still call localStorage.setItem. This file
// notices those writes and uploads them, and when another phone changes something it writes the
// new state into localStorage and fires the same "storage" event the pages already listen to.
//
// Sync is off (the page behaves exactly as before) when config.js has no URL or key, when the
// library cannot load, or for ?sample=..., ?embed=... and ?sync=off (the landing page previews
// must never overwrite a real household).
(() => {
  const C = window.HYLAS_CONFIG || {};
  const q = new URLSearchParams(location.search);
  const KEYS = {"hylas-checkin-v1": "checkin", "hylas-bot-v1": "bot"};   // localStorage key -> household_state.key
  const API = window.HYLAS_SYNC = {
    on: false, status: "off", household: q.get("household") || C.householdId || "demo",
    reading: null,                 // latest sensor reading: {device_id, temp_c, rh_pct, at, source}
    everySec: Number(C.readingEverySec) || 60,
    sensorState() {                // "none" | "live" | "offline"
      const r = API.reading; if (!r) return "none";
      return Date.now() - r.at <= 3 * API.everySec * 1000 ? "live" : "offline";
    },
    onCheckin: null                // set by the family app: fn(row) applies a device button press
  };
  const why = !C.supabaseUrl || !C.supabaseAnonKey ? "no Supabase URL or key in config.js"
            : q.has("sample") || q.has("embed") || q.get("sync") === "off" ? "preview page" : "";
  if (why) { console.info("[hylas-sync] off:", why); return; }

  let db = null;
  const H = API.household, me = Math.random().toString(36).slice(2, 10);
  const setRaw = Storage.prototype.setItem;
  const known = {};               // localStorage key -> canonical JSON the server has
  const timers = {};
  let ready = false;
  API.on = true; API.status = "connecting";
  const fire = (name, detail) => window.dispatchEvent(new CustomEvent(name, {detail}));
  const setStatus = s => { if (API.status !== s) { API.status = s; fire("hylas:sync", s); } };

  // Same JSON whatever the key order (Postgres jsonb reorders keys).
  const canon = v => JSON.stringify(v, (k, x) => x && typeof x === "object" && !Array.isArray(x)
    ? Object.keys(x).sort().reduce((o, k2) => (o[k2] = x[k2], o), {}) : x);
  const parse = s => { try { return JSON.parse(s); } catch (e) { return undefined; } };

  // 1. Local changes -> server (debounced, and only when the content really changed).
  Storage.prototype.setItem = function (k, v) {
    setRaw.call(this, k, v);
    if (this === window.localStorage && KEYS[k] && ready) schedule(k);
  };
  function schedule(k) { clearTimeout(timers[k]); timers[k] = setTimeout(() => upload(k), 400); }
  async function upload(k) {
    const value = parse(localStorage.getItem(k));
    if (value === undefined || value === null) return;
    const c = canon(value);
    if (c === known[k]) return;
    known[k] = c;
    const {error} = await db.from("household_state")
      .upsert({household_id: H, key: KEYS[k], value, updated_by: me}, {onConflict: "household_id,key"});
    if (error) { known[k] = undefined; setStatus("error"); console.warn("[hylas-sync] upload failed", error); }
    else setStatus("live");
  }

  // 2. Server changes -> this page (as if another tab had saved).
  function apply(k, value) {
    const c = canon(value);
    known[k] = c;
    const old = localStorage.getItem(k);
    if (old !== null && canon(parse(old)) === c) return;
    const v = JSON.stringify(value);
    setRaw.call(localStorage, k, v);
    window.dispatchEvent(new StorageEvent("storage", {key: k, oldValue: old, newValue: v, storageArea: localStorage, url: location.href}));
  }
  const lsKey = name => Object.keys(KEYS).find(k => KEYS[k] === name);

  // 3. Sensor readings.
  function takeReading(r) {
    const at = new Date(r.received_at).getTime();
    if (API.reading && API.reading.at >= at) return;
    API.reading = {device_id: r.device_id, temp_c: r.temp_c, rh_pct: r.rh_pct, at, source: r.source, state: r.state};
    fire("hylas:reading", API.reading);
  }

  // 4. Device button presses: claim each one once (the first open family app wins), then apply it.
  async function claim(row) {
    if (!API.onCheckin || row.handled_at) return;
    const {data, error} = await db.from("checkins").update({handled_at: new Date().toISOString()})
      .eq("id", row.id).is("handled_at", null).select();
    if (error) { console.warn("[hylas-sync] claim failed", error); return; }
    if (data && data.length) API.onCheckin(data[0]);
  }
  API.claimPending = async () => {
    const {data} = await db.from("checkins").select("*").eq("household_id", H).is("handled_at", null).order("at");
    for (const row of data || []) await claim(row);
  };

  async function start() {
    // Subscribe first, so nothing is missed between loading and listening.
    db.channel("hylas-" + H + "-" + me)
      .on("postgres_changes", {event: "*", schema: "public", table: "household_state", filter: "household_id=eq." + H}, p => {
        if (!p.new || !p.new.key || p.new.updated_by === me || !ready) return;
        apply(lsKey(p.new.key), p.new.value);
      })
      .on("postgres_changes", {event: "INSERT", schema: "public", table: "readings"}, p => {
        if (p.new && devices.has(p.new.device_id)) takeReading(p.new);
      })
      .on("postgres_changes", {event: "INSERT", schema: "public", table: "checkins", filter: "household_id=eq." + H}, p => {
        if (ready && p.new) claim(p.new);
      })
      .subscribe(s => { if (s === "SUBSCRIBED") setStatus(ready ? "live" : "connecting");
                        if (s === "CHANNEL_ERROR" || s === "TIMED_OUT") setStatus("error"); });

    const [st, dv] = await Promise.all([
      db.from("household_state").select("key, value").eq("household_id", H),
      db.from("devices").select("device_id").eq("household_id", H)
    ]);
    if (st.error || dv.error) { setStatus("error"); console.warn("[hylas-sync] load failed", st.error || dv.error); return; }
    for (const d of dv.data) devices.add(d.device_id);

    // The server is the truth for a household that already exists. A new household is seeded from this browser.
    const have = {};
    for (const row of st.data) { have[row.key] = true; apply(lsKey(row.key), row.value); }
    ready = true;
    for (const k of Object.keys(KEYS)) if (!have[KEYS[k]] && localStorage.getItem(k)) upload(k);
    setStatus("live");

    if (devices.size) {
      const {data} = await db.from("readings").select("*").in("device_id", [...devices]).order("received_at", {ascending: false}).limit(1);
      if (data && data[0]) takeReading(data[0]);
    }
    API.claimPending();
  }
  const devices = new Set();
  // Load supabase-js only when sync is on, so the pages download nothing extra without it.
  const lib = document.createElement("script");
  lib.src = "https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2";
  lib.onload = () => {
    db = window.supabase.createClient(C.supabaseUrl, C.supabaseAnonKey);
    start().catch(e => { setStatus("error"); console.warn("[hylas-sync]", e); });
  };
  lib.onerror = () => { API.on = false; setStatus("off"); console.info("[hylas-sync] off: supabase-js did not load (offline?)"); };
  document.head.appendChild(lib);
  // Re-check the sensor's offline state every 30 s, even when no reading arrives.
  setInterval(() => { if (API.reading) fire("hylas:reading", API.reading); }, 30000);
})();
