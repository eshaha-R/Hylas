"""Download HKO's past 9-day forecasts, as issued, from data.gov.hk's Historical Archive API (free, no key).
Run: python fetch_forecasts.py        (safe to rerun: days already saved are skipped)

Writes data/forecasts/HKO_9DAY_FORECAST_ARCHIVE.csv with one row per (issue_time, forecast_date):
issue_time, forecast_date, max_temp, min_temp, max_rh, min_rh, psr, weather.
The archive only holds days up to yesterday (Hong Kong time), so today's newest bulletin is also read from HKO's
live API (data.weather.gov.hk, dataType=fnd) into HKO_9DAY_FORECAST_LATEST.csv, same columns, replaced on every run.
It also saves HKO's live readings of each station's maximum and minimum since midnight into HKO_TODAY_MAXMIN.csv
(replaced on every run; the district forecasts use today's maximums from 16:00 HKT on, README 7.20).
For each day it keeps the last bulletin archived that day (normally HKO's 16:30 update), so a forecast for
tomorrow is one that was really available the evening before. README Part A, 4.7.

The archive holds the old feed (SeveralDaysWeatherForecast.xml) from 2018-12-07 to 2021-04-13 and the
current feed (SeveralDaysWeatherForecast_v2.xml) from 2021-04-13; both have the same text layout."""
import csv, html, json, re, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

OUT = Path(__file__).parent / "data" / "forecasts" / "HKO_9DAY_FORECAST_ARCHIVE.csv"
LATEST = OUT.with_name("HKO_9DAY_FORECAST_LATEST.csv")
LIVE = "https://data.weather.gov.hk/weatherAPI/opendata/weather.php?dataType=fnd&lang=en"
TODAY = OUT.with_name("HKO_TODAY_MAXMIN.csv")
TODAY_URL = "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_since_midnight_maxmin.csv"
HKT = timezone(timedelta(hours=8))
API = "https://api.data.gov.hk/v1/historical-archive/"
FEEDS = [("https://rss.weather.gov.hk/rss/SeveralDaysWeatherForecast.xml", date(2018, 12, 7), date(2021, 4, 12)),
         ("https://rss.weather.gov.hk/rss/SeveralDaysWeatherForecast_v2.xml", date(2021, 4, 13), None)]
FIELDS = ["issue_time", "forecast_date", "max_temp", "min_temp", "max_rh", "min_rh", "psr", "weather"]


def api(call, raw=False, **q):
    """Call the archive API. get-file redirects to the archived file itself, which urllib follows, so raw=True returns text."""
    url = API + call + "?" + urllib.parse.urlencode(q)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return r.read().decode("utf-8", "replace") if raw else json.load(r)
        except Exception as e:  # the archive API times out now and then
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))


def versions(feed, start, end):
    """Last archived timestamp of each day between start and end, month by month."""
    last = {}
    d = start.replace(day=1)
    while d <= end:
        nxt = (d + timedelta(days=32)).replace(day=1)
        res = api("list-file-versions", url=feed, start=f"{max(d, start):%Y%m%d}", end=f"{min(nxt - timedelta(days=1), end):%Y%m%d}")
        for ts in res.get("timestamps", []):
            last[ts[:8]] = max(last.get(ts[:8], ""), ts)
        d = nxt
    return last


def parse(text):
    """Issue time and the 9 daily forecasts from one bulletin."""
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(text)))
    m = re.search(r"Bulletin updated at (\d\d:\d\d) HKT (\d\d/\w{3}/\d{4})", t)
    if not m:
        return None, []
    issued = datetime.strptime(m.group(2) + " " + m.group(1), "%d/%b/%Y %H:%M")
    rows = []
    for part in t.split("Date/Month:")[1:]:
        dm = re.match(r" (\d\d)/(\d\d)", part)
        tr = re.search(r"Temp range: (\d+) - (\d+) C", part)
        if not (dm and tr):
            continue
        day = date(issued.year, int(dm.group(2)), int(dm.group(1)))
        if day < issued.date():  # forecast runs into the next year
            day = date(issued.year + 1, day.month, day.day)
        rh = re.search(r"R\.H\. range: (\d+) - (\d+)", part)
        psr = re.search(r"PSR: ([A-Za-z ]+?)(?: Date/Month| $|$)", part)
        wx = re.search(r"Weather: (.*?) Temp range", part)
        rows.append(dict(issue_time=f"{issued:%Y-%m-%d %H:%M}", forecast_date=str(day), max_temp=tr.group(2), min_temp=tr.group(1),
                         max_rh=rh.group(2) if rh else "", min_rh=rh.group(1) if rh else "",
                         psr=psr.group(1).strip() if psr else "", weather=wx.group(1).strip() if wx else ""))
    return issued, rows


def latest():
    """Today's newest 9-day forecast from HKO's live API."""
    with urllib.request.urlopen(LIVE, timeout=60) as r:
        d = json.load(r)
    issued = datetime.fromisoformat(d["updateTime"]).astimezone(HKT)
    return [dict(issue_time=f"{issued:%Y-%m-%d %H:%M}", forecast_date=f"{f['forecastDate'][:4]}-{f['forecastDate'][4:6]}-{f['forecastDate'][6:]}",
                 max_temp=f["forecastMaxtemp"]["value"], min_temp=f["forecastMintemp"]["value"], max_rh=f["forecastMaxrh"]["value"],
                 min_rh=f["forecastMinrh"]["value"], psr=f.get("PSR", ""), weather=f.get("forecastWeather", ""))
            for f in d["weatherForecast"]]


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        with OUT.open() as f:
            done = {r["issue_time"][:10] for r in csv.DictReader(f)}
    new = not OUT.exists()
    with OUT.open("a", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        if new:
            w.writeheader()
        for feed, start, end in FEEDS:
            end = end or datetime.now(HKT).date() - timedelta(days=1)  # the archive refuses later end dates
            last = versions(feed, start, end)
            print(f"{feed.rsplit('/', 1)[1]}: {len(last)} days archived")
            for i, (day, ts) in enumerate(sorted(last.items())):
                if f"{day[:4]}-{day[4:6]}-{day[6:]}" in done:
                    continue
                issued, rows = parse(api("get-file", raw=True, url=feed, time=ts))
                if rows:
                    w.writerows(rows); f.flush(); done.add(str(issued.date()))
                if i % 100 == 0:
                    print(f"  {day}: {len(rows)} days forecast")
                time.sleep(0.2)  # be gentle with the archive
    print(f"wrote {OUT}")
    rows = latest()
    with LATEST.open("w", newline="") as f:
        w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(rows)
    print(f"wrote {LATEST}: bulletin of {rows[0]['issue_time']} HKT")
    try:  # today's readings so far; optional, so a failure here does not stop the run
        with urllib.request.urlopen(TODAY_URL, timeout=60) as r:
            text = r.read().decode("utf-8-sig")
        lines = text.strip().splitlines()
        if len(lines) < 2:
            raise ValueError("no readings")
        TODAY.write_text(text, encoding="utf-8")
        print(f"wrote {TODAY}: {len(lines) - 1} stations at {lines[1].split(',')[0]}")
    except Exception as e:
        print(f"today's readings not saved ({type(e).__name__}: {e}); district forecasts will do without them")


if __name__ == "__main__":
    sys.exit(main())
