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
A file from an older version without some of these columns is renamed GFS_DAY1.csv.old and fetched again in full.

Also writes data/forecasts/GFS_DAY1_GRID.csv: the same maximum (gfs_tmax) at the 16 grid points of the box
22.0-22.75 N, 113.75-114.5 E (columns t_<lat>_<lon>, degrees C), so the district forecasts can use GFS's maximum at
each station (README 7.22). Days already in both files are skipped; a day missing from one is fetched for that one.

If today's 00 UTC run is not out yet (it is published around 11:30 HKT), writes data/forecasts/GFS_DAY1_EARLY.csv:
one row for today with the same columns of both files, read from the newest earlier run (18, 12, 06 or 00 UTC of the
day before) for the same hours, and the run used (gfs_run). The pipeline uses it only for issue days newer than
GFS_DAY1.csv, so the history keeps the 00 UTC run only (README 4.8). Deleted once today's 00 UTC run is saved."""
import csv, re, sys, time, urllib.error, urllib.request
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
GRID_OUT = OUT.with_name("GFS_DAY1_GRID.csv")
GRID_LATS, GRID_LONS = (22.0, 22.25, 22.5, 22.75), (113.75, 114.0, 114.25, 114.5)
GRID_COLS = [f"t_{la}_{lo}" for la in GRID_LATS for lo in GRID_LONS]
EARLY_OUT = OUT.with_name("GFS_DAY1_EARLY.csv")
BACKS = (6, 12, 18, 24)  # earlier runs tried, newest first, when today's 00 UTC run is not out yet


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


def read_idx(day, step, hour=0):
    """(file URL, lines of its .idx inventory) of the run at hour UTC on day, or None if the file is not archived."""
    for sub in ("atmos/", ""):  # the folder layout gained "atmos/" in March 2021
        base = f"{BUCKET}/gfs.{day:%Y%m%d}/{hour:02d}/{sub}gfs.t{hour:02d}z.pgrb2.0p25.f{step}"
        try:
            return base, get(base + ".idx").decode().splitlines()
        except Exception:
            pass
    return None


def field(base, idx, label):
    """The first field whose .idx line contains label, as the global 0.25-degree grid (raw units; rows 90N..90S,
    columns 0..359.75E), or None if the file has no such field."""
    for i, line in enumerate(idx):
        if label in line:
            start = int(line.split(":")[1])
            end = int(idx[i + 1].split(":")[1]) - 1 if i + 1 < len(idx) else ""
            msg = eccodes.codes_new_from_message(get(base, (start, end)))
            try:
                return eccodes.codes_get_values(msg).reshape(721, 1440)
            finally:
                eccodes.codes_release(msg)
    return None


def at_hko(vals):
    """Bilinear interpolation of a global grid at HKO headquarters."""
    y, x = (90 - LAT) / 0.25, LON / 0.25
    y0, x0 = int(y), int(x)
    fy, fx = y - y0, x - x0
    return float(vals[y0, x0] * (1 - fy) * (1 - fx) + vals[y0, x0 + 1] * (1 - fy) * fx
                 + vals[y0 + 1, x0] * fy * (1 - fx) + vals[y0 + 1, x0 + 1] * fy * fx)


def shift(step, label, back):
    """Forecast hour and .idx label of the same valid time in the run back hours before 00 UTC: hour 030 of the
    00 UTC run is hour 042 of the 12 UTC run of the day before, and its "24-30 hour ave" is "36-42 hour ave"."""
    if not back:
        return step, label
    label = re.sub(r":(\d+)-(\d+) hour", lambda m: f":{int(m[1]) + back}-{int(m[2]) + back} hour", label)
    return f"{int(step) + back:03d}", label


def one(day, main=True, grid=True, back=0):
    """(row for GFS_DAY1.csv or None, row for GFS_DAY1_GRID.csv or None); main / grid: which ones are wanted.
    back = 0 reads the 00 UTC run of day; 6, 12, 18 or 24 read the run that many hours earlier, for the same hours."""
    try:
        files, cache = {}, {}
        run = datetime(day.year, day.month, day.day) - timedelta(hours=back)
        dates = dict(issue_date=str(day), forecast_date=str(day + timedelta(days=1)))
        def get_field(step, label):
            step, label = shift(step, label, back)
            if (step, label) not in cache:
                if step not in files:
                    files[step] = read_idx(run.date(), step, run.hour)
                cache[step, label] = None if files[step] is None else field(*files[step], label)
            return cache[step, label]
        row = None
        if main:
            row = dict(dates)
            for col, parts in FIELDS.items():
                vals = [get_field(step, label) for step, label in parts]
                if any(v is None for v in vals):
                    row = None  # not archived, not yet published, or a field missing
                    break
                v = COMBINE[col]([at_hko(f) for f in vals])
                row[col] = round(v - 273.15 if col in KELVIN else v, 2)
        grow = None
        if grid:
            vals = [get_field(step, label) for step, label in FIELDS["gfs_tmax"]]
            if all(v is not None for v in vals):
                t = np.maximum(*vals) - 273.15
                grow = dict(dates, **{f"t_{la}_{lo}": round(float(t[int(round((90 - la) / 0.25)), int(round(lo / 0.25))]), 2)
                                      for la in GRID_LATS for lo in GRID_LONS})
        return row, grow
    except Exception as e:  # a damaged or unusual file: skip the day, a rerun tries it again
        print(f"  {day}: skipped ({type(e).__name__})")
        return None, None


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
    gdone = set()
    if GRID_OUT.exists():
        with GRID_OUT.open() as f:
            gdone = {r["issue_date"] for r in csv.DictReader(f)}
    today = datetime.now(HKT).date()
    days = [START + timedelta(days=i) for i in range((today - START).days + 1)]
    days = [d for d in days if str(d) not in done or str(d) not in gdone]
    new, gnew = not OUT.exists(), not GRID_OUT.exists()
    n = gn = 0
    with OUT.open("a", newline="") as f, GRID_OUT.open("a", newline="") as gf, ThreadPoolExecutor(12) as ex:
        w = csv.DictWriter(f, ["issue_date", "forecast_date", *FIELDS])
        gw = csv.DictWriter(gf, ["issue_date", "forecast_date", *GRID_COLS])
        if new:
            w.writeheader()
        if gnew:
            gw.writeheader()
        for row, grow in ex.map(lambda d: one(d, str(d) not in done, str(d) not in gdone), days):
            if row:
                w.writerow(row); f.flush(); n += 1
                if n % 200 == 0:
                    print(f"  {row['issue_date']}: {n} days saved")
            if grow:
                gw.writerow(grow); gf.flush(); gn += 1
    print(f"wrote {OUT}: {n} new days; {GRID_OUT.name}: {gn} new days ({len(days)} tried; the rest not archived or not yet published)")
    early(today)


def early(today):
    """GFS_DAY1_EARLY.csv for today from the newest earlier run, if today's 00 UTC run is not saved yet."""
    with OUT.open() as f:
        saved = any(r["issue_date"] == str(today) for r in csv.DictReader(f))
    if saved:
        EARLY_OUT.unlink(missing_ok=True)
        return
    for back in BACKS:
        row, grow = one(today, back=back)
        if row and grow:
            run = datetime(today.year, today.month, today.day) - timedelta(hours=back)
            with EARLY_OUT.open("w", newline="") as f:
                w = csv.DictWriter(f, ["issue_date", "forecast_date", "gfs_run", *FIELDS, *GRID_COLS])
                w.writeheader(); w.writerow({**row, **grow, "gfs_run": f"{run:%Y-%m-%d %H}Z"})
            print(f"today's 00 UTC run is not out yet: wrote {EARLY_OUT.name} from the {run:%Y-%m-%d %H} UTC run")
            return
    EARLY_OUT.unlink(missing_ok=True)
    print("today's 00 UTC run is not out yet and no earlier run was found")


if __name__ == "__main__":
    sys.exit(main())
