# Supabase setup (about 15 minutes)

Supabase is the online database that lets every phone see the same family, and lets the HomeHeat
device send readings and button presses. How it fits together is in README B.13.

```
ESP32 device ──readings, button presses──▶ Supabase ◀──live sync──▶ demo/index.html and demo/bot.html
tools/fake_device.py (simulated) ────────▶            (every phone)
```

## 1. Create the project (one person, once)

1. Go to https://supabase.com and sign up with the **shared team email**, not a personal account.
2. **New project**:
   - Name: `hylas-homeheat`
   - Database password: generate one and keep it in the team's password manager. The website and the device never use it.
   - Region: the one closest to Hong Kong (Singapore if Hong Kong is not offered).
   - Plan: Free.
3. When it has finished setting up: **Project Settings → Team** (or Organization → Members) and invite the other three.

## 2. Create the tables

1. Left menu: **SQL Editor → New query**.
2. Paste the whole of [`schema.sql`](schema.sql) and press **Run**. It should say "Success. No rows returned".
3. Left menu: **Table Editor**. You should see `households`, `devices`, `readings`, `checkins` and
   `household_state`, with one household (`demo`) and two devices (`homeheat-01` for the real
   breadboard prototype, `sim-01` for the fake device).

Running the file again later is safe. To add a second real device, add a row in `devices` in the Table Editor.

## 3. Connect the website

1. **Project Settings → API** (in newer dashboards: **Project Settings → API Keys** and **Data API**).
2. Copy the **Project URL** and the **anon public** key (a long text starting `eyJ`, or a
   "publishable" key starting `sb_publishable_`).
3. Put them in [`demo/config.js`](../demo/config.js):
   ```js
   supabaseUrl: "https://abcdefghijkl.supabase.co",
   supabaseAnonKey: "eyJ...",
   ```
4. Commit and push. GitHub Pages serves the new config within a minute or two.

**Never** copy the `service_role` (or "secret") key anywhere in the repo, the website or the device.
It skips every security rule.

## 4. Check it works (no hardware needed)

1. Open https://eshaha-r.github.io/Hylas/demo/?view=family on your phone and go through setup
   (use fake names). Your phone now creates the shared household.
2. Open https://eshaha-r.github.io/Hylas/demo/?view=home on a laptop or a second phone. It should
   show the same family. Press **Check on Mum now** on the phone: the other screen asks within a second.
3. Send simulated sensor readings from a laptop (run from the repo root):
   ```
   python tools/fake_device.py --every 5 --start 29 --step 0.5
   ```
   The family heat card shows "Sensor now 29.0° · humidity 70% · 14:05 (simulated)".
4. Press **Check on Mum now** again, then press the simulated device button:
   ```
   python tools/fake_device.py --press ok
   ```
   The family log says "Mum pressed OK on the HomeHeat button."
5. Stop the fake device (Ctrl+C). After three missed readings the card says "Sensor offline since …".

If nothing syncs, open the browser console (desktop Chrome: F12). Lines starting `[hylas-sync]` say why.

## What the device sends (for the ESP32 firmware)

The fake device makes exactly these requests, so `tools/fake_device.py` is the reference.
Every request has these headers:

```
apikey: <anon key>
Authorization: Bearer <anon key>      (only for the classic anon key that starts with eyJ)
Content-Type: application/json
```

| What | Request | Body |
|---|---|---|
| A reading, every 60 s | `POST https://<project>.supabase.co/rest/v1/readings` (+ header `Prefer: return=minimal`) | `{"device_id":"homeheat-01","seq":42,"uptime_s":2520,"measured_at":"2026-12-03T14:05:00+0800","temp_c":29.4,"rh_pct":71.2,"state":"AMBER","fw":"0.1.0","source":"device"}` |
| Button pressed | `POST .../rest/v1/checkins` (+ `Prefer: return=minimal`) | `{"household_id":"demo","device_id":"homeheat-01","method":"button","status":"ok","source":"device"}`, with `"status":"help"` for a long press |
| Has the family asked? Every 5–10 s | `POST .../rest/v1/rpc/device_status` | `{"p_device_id":"homeheat-01"}` → answer `{"waiting":true,"due":"…"}` |

When `waiting` is true, the device chimes and lights up until the button is pressed. The family app
handles the rest: it marks the check-in answered, logs it and stops the no-reply alarm.

## Security in this prototype

- **No login yet.** Anyone with the URL and the anon key, both of which are in the public website,
  can read and change the `demo` household. Only use **fake names and test data** until Supabase
  Auth (family sign-in) is added.
- What the anon key **cannot** do (enforced by the rules in `schema.sql`): delete anything, change
  a reading after it is stored, store a reading for an unregistered device, or store a reading
  marked `manual_reference`.
- Readings get the server's time (`received_at`), so a device cannot backdate them.

## Free plan notes

- A free project is **paused after about a week without activity**. Open the dashboard, or leave
  the fake device or a real device running, before a demo. A paused project can be restored from
  the dashboard.
- Limits (database size, realtime connections) are far above what a prototype uses.
