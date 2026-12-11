"""Download NOAA GFS forecasts of tomorrow's maximum temperature at HKO headquarters, as issued, from the NOAA
Open Data Dissemination archive on AWS (noaa-gfs-bdp-pds, public domain, no key). Archive from 2021-01-01.
Run: python fetch_gfs.py          (safe to rerun: days already saved are skipped; first run about 20 minutes)

For each issue day D it reads the 00 UTC run of D (08:00 HKT; published around 12:00 HKT, before HKO's 16:30
bulletin) and the 2 m maximum temperature over forecast hours 24-30 and 30-36, i.e. 08:00-20:00 HKT on D+1, the
hours when the daily maximum occurs. Only those two fields are fetched (byte ranges from the .idx file), and only
the value at HKO headquarters is kept (bilinear interpolation between the 4 surrounding 0.25-degree grid points).

Writes data/forecasts/GFS_DAY1_TMAX.csv: issue_date, forecast_date, gfs_tmax (degrees C). README Part A, 4.8."""
import csv, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import eccodes, numpy as np

OUT = Path(__file__).parent / "data" / "forecasts" / "GFS_DAY1_TMAX.csv"
BUCKET = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
START = date(2021, 1, 1)
LAT, LON = 22.302, 114.174  # HKO headquarters
STEPS = ("030", "036")       # TMAX 24-30 h and 30-36 h after 00 UTC = 08:00-20:00 HKT tomorrow
HKT = timezone(timedelta(hours=8))


def get(url, rng=None):
    req = urllib.request.Request(url, headers={"Range": f"bytes={rng[0]}-{rng[1]}"} if rng else {})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or attempt == 4:  # not archived: no point retrying
                raise
            time.sleep(5 * (attempt + 1))
        except Exception:  # timeouts and dropped connections
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))


def tmax_at_hko(day, step):
    """2 m maximum temperature (degrees C) at HKO from one GFS field, or None if the file is not archived."""
    for sub in ("atmos/", ""):  # the folder layout gained "atmos/" in March 2021
        base = f"{BUCKET}/gfs.{day:%Y%m%d}/00/{sub}gfs.t00z.pgrb2.0p25.f{step}"
        try:
            idx = get(base + ".idx").decode().splitlines()
            break
        except Exception:
            idx = None
    if not idx:
        return None
    for i, line in enumerate(idx):
        if ":TMAX:2 m above ground:" in line:
            start = int(line.split(":")[1])
            end = int(idx[i + 1].split(":")[1]) - 1 if i + 1 < len(idx) else ""
            msg = eccodes.codes_new_from_message(get(base, (start, end)))
            try:
                vals = eccodes.codes_get_values(msg).reshape(721, 1440)  # 90N..90S, 0..359.75E
            finally:
                eccodes.codes_release(msg)
            y, x = (90 - LAT) / 0.25, LON / 0.25
            y0, x0 = int(y), int(x)
            fy, fx = y - y0, x - x0
            v = (vals[y0, x0] * (1 - fy) * (1 - fx) + vals[y0, x0 + 1] * (1 - fy) * fx
                 + vals[y0 + 1, x0] * fy * (1 - fx) + vals[y0 + 1, x0 + 1] * fy * fx)
            return float(v) - 273.15
    return None


def one(day):
    try:
        vals = [tmax_at_hko(day, s) for s in STEPS]
    except Exception as e:  # a damaged or unusual file: skip the day, a rerun tries it again
        print(f"  {day}: skipped ({type(e).__name__})")
        return None
    if any(v is None for v in vals):
        return None
    return dict(issue_date=str(day), forecast_date=str(day + timedelta(days=1)), gfs_tmax=round(max(vals), 2))


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        with OUT.open() as f:
            done = {r["issue_date"] for r in csv.DictReader(f)}
    today = datetime.now(HKT).date()
    days = [START + timedelta(days=i) for i in range((today - START).days + 1) if str(START + timedelta(days=i)) not in done]
    new = not OUT.exists()
    n = 0
    with OUT.open("a", newline="") as f, ThreadPoolExecutor(8) as ex:
        w = csv.DictWriter(f, ["issue_date", "forecast_date", "gfs_tmax"])
        if new:
            w.writeheader()
        for row in ex.map(one, days):
            if row:
                w.writerow(row); f.flush(); n += 1
                if n % 200 == 0:
                    print(f"  {row['issue_date']}: {n} days saved")
    print(f"wrote {OUT}: {n} new days ({len(days) - n} not archived or not yet published)")


if __name__ == "__main__":
    sys.exit(main())
