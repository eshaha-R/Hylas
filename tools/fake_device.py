"""Pretend to be a HomeHeat device, so the app can be tested before the hardware works.

Everything it writes is marked source = "simulated" in the database, so it can never be shown
or reported as a real measurement. It uses the device "sim-01", which supabase/schema.sql creates.

It talks to Supabase exactly the way the ESP32 will (same URLs, same JSON), so it also documents
what the firmware has to send. Uses only the Python standard library.

Examples (run from the repository root):
    python tools/fake_device.py                      # a reading every 60 s, room slowly warming up
    python tools/fake_device.py --every 5 --start 29 --step 0.5    # get hot quickly for a demo
    python tools/fake_device.py --press ok           # press the button once ("I'm OK"), then exit
    python tools/fake_device.py --press help         # long press: "I need help", then exit
    python tools/fake_device.py --once               # send one reading and exit

The Supabase URL and anon key are read from demo/config.js, or from the SUPABASE_URL and
SUPABASE_ANON_KEY environment variables, which win if set.
"""
import argparse
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEVICE_ID = "sim-01"
CONFIG_JS = Path(__file__).resolve().parent.parent / "demo" / "config.js"


def read_config():
    url, key, household = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_ANON_KEY", ""), "demo"
    if CONFIG_JS.exists():
        text = CONFIG_JS.read_text(encoding="utf-8")

        def field(name):
            m = re.search(name + r'\s*:\s*"([^"]*)"', text)
            return m.group(1) if m else ""
        url, key, household = url or field("supabaseUrl"), key or field("supabaseAnonKey"), field("householdId") or household
    if not url or not key:
        sys.exit("No Supabase URL or anon key. Fill in demo/config.js (see supabase/README.md) "
                 "or set SUPABASE_URL and SUPABASE_ANON_KEY.")
    return url.rstrip("/"), key, household


def call(base, key, path, body):
    """POST JSON to the Supabase REST API, the same request the ESP32 makes."""
    req = urllib.request.Request(
        base + "/rest/v1/" + path, data=json.dumps(body).encode(), method="POST",
        headers={"apikey": key, "Content-Type": "application/json",
                 # The classic anon key is a JWT and also goes in Authorization; newer publishable keys only use apikey.
                 **({"Authorization": "Bearer " + key} if key.startswith("eyJ") else {}),
                 **({} if path.startswith("rpc/") else {"Prefer": "return=minimal"})})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        sys.exit(f"Supabase refused {path}: HTTP {e.code} {e.read().decode(errors='replace')}")
    except urllib.error.URLError as e:
        print(f"  network error ({e.reason}); will retry", file=sys.stderr)
        return None


def state_for(temp, waiting):
    # Same placeholder levels as the family app (IN_WATCH 29, IN_BAD 32 in demo/index.html).
    if waiting:
        return "ALERT"
    return "ALERT" if temp >= 32 else "AMBER" if temp >= 29 else "NORMAL"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--every", type=float, default=60, help="seconds between readings (default 60)")
    ap.add_argument("--start", type=float, default=27.0, help="first indoor temperature in °C (default 27)")
    ap.add_argument("--step", type=float, default=0.1, help="°C added per reading, can be negative (default 0.1)")
    ap.add_argument("--max", type=float, default=34.0, help="stop warming at this temperature (default 34)")
    ap.add_argument("--rh", type=float, default=70.0, help="relative humidity in %% (default 70)")
    ap.add_argument("--press", choices=["ok", "help"], help="press the button once and exit")
    ap.add_argument("--once", action="store_true", help="send one reading and exit")
    args = ap.parse_args()

    base, key, household = read_config()
    print(f"Simulated device {DEVICE_ID} -> {base} (household '{household}'). All data is marked simulated.")

    if args.press:
        call(base, key, "checkins", {"household_id": household, "device_id": DEVICE_ID,
                                     "method": "button", "status": args.press, "source": "simulated"})
        print(f"Button pressed: {args.press}")
        return

    seq, temp, started = 0, args.start, time.time()
    while True:
        seq += 1
        status = call(base, key, "rpc/device_status", {"p_device_id": DEVICE_ID}) or {}
        waiting = bool(status.get("waiting"))
        reading = {
            "device_id": DEVICE_ID, "seq": seq, "uptime_s": int(time.time() - started),
            "measured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "temp_c": round(temp + random.uniform(-0.05, 0.05), 2),
            "rh_pct": round(min(100, max(0, args.rh + random.uniform(-0.5, 0.5))), 1),
            "state": state_for(temp, waiting), "fw": "sim", "source": "simulated"}
        call(base, key, "readings", reading)
        print(f"#{seq} {reading['temp_c']:.2f}°C {reading['rh_pct']:.0f}% {reading['state']}"
              + ("  <- family asked for a check-in: run with --press ok" if waiting else ""))
        if args.once:
            return
        temp = min(args.max, temp + args.step) if args.step >= 0 else temp + args.step
        time.sleep(args.every)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
