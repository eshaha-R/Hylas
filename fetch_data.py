"""Download HKO station temperature files into data/stations/ for pipeline.py (README Part A, 4.2, 7.10, 7.16, 7.17).
Run: python fetch_data.py            (or: python fetch_data.py <folder> to save somewhere else; about 2 minutes)

Gets daily maximum (CLMMAXT) and minimum (CLMMINT) temperature for the stations in STATIONS, the daily maximum
for the district stations in pipeline.DISTRICTS, and the HKO headquarters minimum and maximum, from HKO's Open Data API
(data.weather.gov.hk, opendata.php). Files are saved as CLMMAXT_<STATION>.csv etc.

pipeline.py uses: the HKO minimum for hot nights; the HKO maximum for the days after data/raw ends (README 7.24); the district maxima for district forecasts; and, only when
USE_STATIONS = True (off by default), the HKO minimum, Ta Kwu Ling (TKL) and Waglan Island (WGL) as model inputs."""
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
        if sys.argv[1].startswith("-"):  # e.g. --help: print the description instead of saving into a folder called "--help"
            print(__doc__)
            return
        RAW = Path(sys.argv[1])
    RAW.mkdir(parents=True, exist_ok=True)
    get("CLMMINT", "HKO", "CLMMINT_HKO_.csv")  # same naming as the existing CLMMAXT_HKO_.csv, read as tmin
    get("CLMMAXT", "HKO", "CLMMAXT_HKO.csv")  # headquarters maximum up to last month: pipeline.py retrains on the days after data/raw
    for station in STATIONS:
        for kind in KINDS:
            get(kind, station, f"{kind}_{station}.csv")
    from pipeline import DISTRICTS  # station codes for the district forecasts
    for station in DISTRICTS:
        if station not in STATIONS:
            get("CLMMAXT", station, f"CLMMAXT_{station}.csv")


if __name__ == "__main__":
    sys.exit(main())
