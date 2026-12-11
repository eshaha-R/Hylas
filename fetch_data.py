"""Download HKO station temperature files into data/stations/, read by pipeline.py only when USE_STATIONS = True (off by default).
Run: python fetch_data.py            (or: python fetch_data.py <folder> to save somewhere else)

Gets daily maximum (CLMMAXT) and minimum (CLMMINT) temperature for the stations in STATIONS, plus the
HKO headquarters minimum, from HKO's Open Data API (data.weather.gov.hk, opendata.php). Station codes and
year ranges are from the HKO Open Data API documentation. Files are saved as CLMMAXT_<STATION>.csv etc.

pipeline.py uses the HKO minimum, Ta Kwu Ling (TKL) and Waglan Island (WGL); the other stations are downloaded
for later work (district-level forecasts, hot nights). README Part A, 4.2 and 7.10."""
import sys, time, urllib.request
from pathlib import Path

RAW = Path(__file__).parent / "data" / "stations"  # kept apart from data/raw so the file-name rules there do not mix them up
URL = "https://data.weather.gov.hk/weatherAPI/opendata/opendata.php?dataType={kind}&rformat=csv&station={station}"
# Stations with records from 1992 or earlier, spread around Hong Kong (README 7.10 explains the choice).
STATIONS = ["TKL", "SHA", "LFS", "WGL", "HKS", "JKB", "CCH"]
KINDS = ["CLMMAXT", "CLMMINT"]


def get(kind, station, name):
    path = RAW / name
    with urllib.request.urlopen(URL.format(kind=kind, station=station), timeout=60) as r:
        data = r.read()
    if b"Year" not in data[:400]:  # HKO files start with a title and a Year/Month/Day header
        raise SystemExit(f"{name}: unexpected response, not saved")
    path.write_bytes(data)
    print(f"{name:22} {len(data):>8,} bytes")
    time.sleep(1)  # be gentle with HKO's server


def main():
    global RAW
    if len(sys.argv) > 1:
        RAW = Path(sys.argv[1])
    RAW.mkdir(parents=True, exist_ok=True)
    get("CLMMINT", "HKO", "CLMMINT_HKO_.csv")  # same naming as the existing CLMMAXT_HKO_.csv, read as tmin
    for station in STATIONS:
        for kind in KINDS:
            get(kind, station, f"{kind}_{station}.csv")


if __name__ == "__main__":
    sys.exit(main())
