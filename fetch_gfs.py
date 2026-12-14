"""Download NOAA GFS forecasts for tomorrow at HKO headquarters, as issued, from the NOAA Open Data Dissemination
archive on AWS (noaa-gfs-bdp-pds, public domain, no key). Archive from 2021-01-01.
Run: python fetch_gfs.py          (safe to rerun: days already saved are skipped; first run about 30 minutes)

For each issue day D it reads the 00 UTC run of D (08:00 HKT; published around 12:00 HKT, before HKO's 16:30
bulletin) and, for D+1, five values (README 4.8):
  gfs_tmax  2 m maximum temperature over forecast hours 24-30 and 30-36 (08:00-20:00 HKT), degrees C
  gfs_sun   sunshine: downward solar radiation at the surface, mean of the 24-30 and 30-36 hour averages, W/m2
  gfs_tmin  2 m minimum temperature over forecast hours 18-24 and 24-30 (02:00-14:00 HKT), degrees C (hot nights)
  gfs_u, gfs_v  10 m wind towards the east and towards the north at forecast hour 30 (14:00 HKT), m/s (districts)
Only those fields are fetched (byte ranges from the .idx file), and only the value at HKO headquarters is kept
(bilinear interpolation between the 4 surrounding 0.25-degree grid points).

Writes data/forecasts/GFS_DAY1.csv: issue_date, forecast_date, gfs_tmax, gfs_sun, gfs_tmin, gfs_u, gfs_v.
A file from an older version without some of these columns is renamed GFS_DAY1.csv.old and fetched again in full."""
import csv, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import eccodes, numpy as np

OUT = Path(__file__).parent / "data" / "forecasts" / "GFS_DAY1.csv"
BUCKET = "https://noaa-gfs-bdp-pds.s3.amazonaws.com"
START = date(2021, 1, 1)
LAT, LON = 22.302, 114.174  # HKO headquarters
# column: (forecast hour, .idx label) pairs; hours after 00 UTC (= 08:00 HKT on D), so 024 is 08:00 HKT on D+1
FIELDS = {"gfs_tmax": [("030", ":TMAX:2 m above ground:"), ("036", ":TMAX:2 m above ground:")],
          "gfs_sun": [("030", ":DSWRF:surface:24-30 hour ave"), ("036", ":DSWRF:surface:30-36 hour ave")],
          "gfs_tmin": [("024", ":TMIN:2 m above ground:"), ("030", ":TMIN:2 m above ground:")],
          "gfs_u": [("030", ":UGRD:10 m above ground:")], "gfs_v": [("030", ":VGRD:10 m above ground:")]}
COMBINE = {"gfs_tmax": max, "gfs_sun": lambda v: sum(v) / len(v), "gfs_tmin": min, "gfs_u": max, "gfs_v": max}
KELVIN = {"gfs_tmax", "gfs_tmin"}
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


def read_idx(day, step):
    """(file URL, lines of its .idx inventory), or None if the file is not archived."""
    for sub in ("atmos/", ""):  # the folder layout gained "atmos/" in March 2021
        base = f"{BUCKET}/gfs.{day:%Y%m%d}/00/{sub}gfs.t00z.pgrb2.0p25.f{step}"
        try:
            return base, get(base + ".idx").decode().splitlines()
        except Exception:
            pass
    return None


def value_at_hko(base, idx, label):
    """The first field whose .idx line contains label, at HKO (raw units), or None if the file has no such field."""
    for i, line in enumerate(idx):
        if label in line:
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
            return float(vals[y0, x0] * (1 - fy) * (1 - fx) + vals[y0, x0 + 1] * (1 - fy) * fx
                         + vals[y0 + 1, x0] * fy * (1 - fx) + vals[y0 + 1, x0 + 1] * fy * fx)
    return None


def one(day):
    try:
        files, row = {}, dict(issue_date=str(day), forecast_date=str(day + timedelta(days=1)))
        for col, parts in FIELDS.items():
            vals = []
            for step, label in parts:
                if step not in files:
                    files[step] = read_idx(day, step)
                if files[step] is None:
                    return None  # not archived or not yet published
                vals.append(value_at_hko(*files[step], label))
            if any(v is None for v in vals):
                return None
            v = COMBINE[col](vals)
            row[col] = round(v - 273.15 if col in KELVIN else v, 2)
        return row
    except Exception as e:  # a damaged or unusual file: skip the day, a rerun tries it again
        print(f"  {day}: skipped ({type(e).__name__})")
        return None


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        with OUT.open() as f:
            r = csv.DictReader(f)
            if set(FIELDS) - set(r.fieldnames or []):  # written by an older version: keep it aside, fetch everything again
                old = OUT.with_name(OUT.name + ".old")
                print(f"{OUT.name} lacks {sorted(set(FIELDS) - set(r.fieldnames or []))}: renamed to {old.name}, fetching again")
            else:
                done = {row["issue_date"] for row in r}
                old = None
        if old:
            OUT.replace(old)
    today = datetime.now(HKT).date()
    days = [START + timedelta(days=i) for i in range((today - START).days + 1) if str(START + timedelta(days=i)) not in done]
    new = not OUT.exists()
    n = 0
    with OUT.open("a", newline="") as f, ThreadPoolExecutor(12) as ex:
        w = csv.DictWriter(f, ["issue_date", "forecast_date", *FIELDS])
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
