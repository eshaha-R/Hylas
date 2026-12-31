"""Hylas: predict tomorrow's max temperature (HKO) and flag very hot days.
Put the HKO daily CSVs in data/raw/ (they are on the repo's DATA-1.0--initial branch), then run: python pipeline.py

Split is by calendar year, never random:
  train       first common date .. VAL_START - 1 day   (fit models, seasonal average)
  validation  VAL_START .. TEST_START - 1 day          (pick the model)
  test        TEST_START .. last date                  (reported once, after refitting on train + validation)
The forecast written to demo/forecast.js uses the chosen model refitted on all data."""
import itertools, json, re, warnings
from pathlib import Path
from joblib import Parallel, delayed
import numpy as np, pandas as pd
from scipy.stats import norm
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import report

HERE = Path(__file__).parent
RAW, OUT = HERE / "data" / "raw", HERE / "demo" / "forecast.js"
REPORT = HERE / "reports" / "model_report.html"
STATIONS_DIR = HERE / "data" / "stations"  # filled by fetch_data.py
USE_STATIONS = False                   # add HKO minimum and Ta Kwu Ling / Waglan temperatures (README 7.10); False = without
STATIONS = ["TKL", "WGL"]              # Ta Kwu Ling (inland, north), Waglan Island (sea, south-east)
FORECASTS = HERE / "data" / "forecasts" / "HKO_9DAY_FORECAST_ARCHIVE.csv"  # filled by fetch_forecasts.py
USE_HKO_FORECAST = True                # combine our forecast with HKO's own, if the file above exists (README 7.11)
GFS_FILE = HERE / "data" / "forecasts" / "GFS_DAY1.csv"  # filled by fetch_gfs.py
GFS_OLD = HERE / "data" / "forecasts" / "GFS_DAY1_TMAX.csv"  # older fetch_gfs.py output (maximum only), read if GFS_FILE is missing
USE_GFS = True                         # add NOAA GFS's forecast to HKO's, if the file above exists (README 7.13)
USE_GFS_SUN = True                     # also add GFS's forecast sunshine (README 7.15); False = HKO + GFS as before
USE_GFS_LAND = True                    # also add GFS's highest maximum over land near Hong Kong (gland, from GFS_GRID) to that
                                       # line (README 7.26); False = HKO + GFS + sunshine as before
RETRAIN_ALL = True                     # live forecast: refit the HQ and district lines (and their alert levels) on every day with
                                       # observations, 2021 to the latest; test scores stay from 2021-2023 fits (README 7.24)
HQ_NEW = STATIONS_DIR / "CLMMAXT_HKO.csv"  # HKO headquarters maximum from fetch_data.py: days newer than data/raw (README 7.24)
HOT = 33.0                             # very-hot-day threshold (HKO climatological definition)
HOT_NIGHT = 28.0                       # hot night: HKO minimum of 28 °C or more (HKO's definition); README 7.17
NIGHT_RANGE = (25.0, 30.0)             # alert levels searched for hot nights
# District forecasts (README 7.16): HKO stations near where people live. Each gets its own straight line from the live
# forecast for HKO headquarters (plus the DIST_* inputs below) to the station's maximum, fitted on the validation years;
# one alert level for all stations.
# Mountain tops (Tai Mo Shan, Tate's Cairn, Ngong Ping) and Waglan Island are left out: nobody lives there.
DISTRICTS = {"CCH": ("Cheung Chau", 22.201, 114.027), "HKA": ("Chek Lap Kok (airport)", 22.309, 113.922),
             "CWB": ("Clear Water Bay", 22.263, 114.300), "HKP": ("Central (Hong Kong Park)", 22.278, 114.162),
             "HPV": ("Happy Valley", 22.271, 114.184), "SE1": ("Kai Tak", 22.305, 114.217), "KSC": ("Kau Sai Chau", 22.370, 114.312),
             "KP": ("King's Park", 22.312, 114.173), "KLT": ("Kowloon City", 22.335, 114.185), "KTG": ("Kwun Tong", 22.319, 114.225),
             "LFS": ("Lau Fau Shan", 22.469, 113.984), "TYW": ("Pak Tam Chung", 22.403, 114.323), "PEN": ("Peng Chau", 22.291, 114.043),
             "SKG": ("Sai Kung", 22.376, 114.274), "SHA": ("Sha Tin", 22.402, 114.210), "SSP": ("Sham Shui Po", 22.336, 114.137),
             "SKW": ("Shau Kei Wan", 22.282, 114.236), "SEK": ("Shek Kong", 22.436, 114.085), "SSH": ("Sheung Shui", 22.502, 114.111),
             "TW": ("Shing Mun Valley (Tsuen Wan)", 22.376, 114.127), "STY": ("Stanley", 22.214, 114.219),
             "TKL": ("Ta Kwu Ling", 22.529, 114.157), "PLC": ("Tai Mei Tuk", 22.475, 114.237), "YCT": ("Tai Po", 22.448, 114.177),
             "VP1": ("The Peak", 22.264, 114.155), "WLP": ("Tin Shui Wai (Wetland Park)", 22.467, 114.009),
             "JKB": ("Tseung Kwan O", 22.316, 114.256), "TY1": ("Tsing Yi", 22.344, 114.110), "TWN": ("Tsuen Wan Ho Koon", 22.384, 114.108),
             "TU1": ("Tuen Mun", 22.386, 113.964), "HKS": ("Wong Chuk Hang", 22.248, 114.174), "WTS": ("Wong Tai Sin", 22.339, 114.205),
             "YLP": ("Yuen Long", 22.441, 114.018)}
# Extra inputs for the district lines (README 7.20, 7.22); set any to False to leave it out. Days missing an input fall
# back to a line without it (no live reading: without today's reading; no grid: also without the grid; else HQ alone).
DIST_SUN = True                        # GFS's forecast sunshine for tomorrow (gfs_sun)
DIST_SEASON = True                     # time of year (sine and cosine of the day of the year)
DIST_RAIN = True                       # HKO's chance of rain (PSR) for tomorrow, Low 0 .. High 4
DIST_WIND = True                       # GFS's 10 m wind at 14:00 HKT tomorrow (gfs_u, gfs_v and the speed)
DIST_TODAY = True                      # today's maximum at the station minus at headquarters (live: HKO_TODAY_MAXMIN.csv)
DIST_GRID = True                       # GFS's maximum at the station minus at headquarters, from GFS_GRID (README 7.22)
DIST_TODAY_RAIN = True                 # today's difference x tomorrow's chance of rain (d0r; needs DIST_TODAY, DIST_RAIN; README 7.25)
# Two tiers per district (README 7.23): a "watch" (heads-up) and an "alert" (act now), both levels chosen on the
# validation years: the watch is the highest level that misses at most DIST_WATCH_MISS of very hot station-days, the
# alert the lowest level at which at most DIST_ALERT_FALSE of alerts are false. tier in forecast.js; al keeps one level.
DIST_WATCH_MISS = 0.06
DIST_ALERT_FALSE = 0.20
GFS_GRID = HERE / "data" / "forecasts" / "GFS_DAY1_GRID.csv"  # GFS maximum on a grid over Hong Kong, from fetch_gfs.py
GFS_EARLY = HERE / "data" / "forecasts" / "GFS_DAY1_EARLY.csv"  # today from an earlier GFS run while the 00 UTC run is not out (fetch_gfs.py, README 4.8)
GFS_LAND = ["t_22.5_114.0", "t_22.5_114.25", "t_22.5_114.5", "t_22.75_113.75", "t_22.75_114.0", "t_22.75_114.25",
            "t_22.75_114.5"]  # GFS_GRID points that are land in GFS (its 22.0 and 22.25 N rows and 22.5 N 113.75 E are sea)
TODAY_FILE = HERE / "data" / "forecasts" / "HKO_TODAY_MAXMIN.csv"  # today's readings so far, written by fetch_forecasts.py
TODAY_FROM = 16                        # use today's readings only from 16:00 HKT, when the day's maximum is normally past
PSR = {"Low": 0, "Medium Low": 1, "Medium": 2, "Medium High": 3, "High": 4}
# Names in HKO's live readings (latest_since_midnight_maxmin.csv) for HKO headquarters and each DISTRICTS station
FEED_NAMES = {"HKO": "HK Observatory", "CCH": "Cheung Chau", "HKA": "Chek Lap Kok", "CWB": "Clear Water Bay", "HKP": "HK Park",
              "HPV": "Happy Valley", "SE1": "Kai Tak Runway Park", "KSC": "Kau Sai Chau", "KP": "King's Park", "KLT": "Kowloon City",
              "KTG": "Kwun Tong", "LFS": "Lau Fau Shan", "TYW": "Pak Tam Chung", "PEN": "Peng Chau", "SKG": "Sai Kung", "SHA": "Sha Tin",
              "SSP": "Sham Shui Po", "SKW": "Shau Kei Wan", "SEK": "Shek Kong", "SSH": "Sheung Shui", "TW": "Tsuen Wan Shing Mun Valley",
              "STY": "Stanley", "TKL": "Ta Kwu Ling", "PLC": "Tai Mei Tuk", "YCT": "Tai Po", "VP1": "The Peak", "WLP": "Wetland Park",
              "JKB": "Tseung Kwan O", "TY1": "Tsing Yi", "TWN": "Tsuen Wan Ho Koon", "TU1": "Tuen Mun", "HKS": "Wong Chuk Hang",
              "WTS": "Wong Tai Sin", "YLP": "Yuen Long Park"}
# Alert level: chosen per model on the validation years as the level with the lowest
# MISS_COST x (very hot days missed) + (false alarms) there (searched over ALERT_RANGE in 0.1 °C steps).
# Both errors hurt the app; a missed hot day hurts more (README 8).
MISS_COST = 3
ALERT_RANGE = (30.0, 34.0)
ALERT_AT = 32.0                        # the previous fixed level, still printed for comparison
VAL_START, TEST_START = "2021-01-01", "2024-01-01"  # train < 2021, validate 2021-2023, test 2024 onwards
LAGS = (0, 1, 2)                       # today, yesterday, the day before
FILL_DAYS = 3                          # carry a value forward over gaps of up to this many days
SEED = 0
WARMING_TREND = True                   # add a linear warming trend (fitted on the training years) to the seasonal average
# Hyperparameter grids, searched on the validation years only (train < VAL_START, score VAL_START..TEST_START).
DEFAULTS = {"ridge": dict(alpha=10.0),
            "boost": dict(learning_rate=0.05, max_iter=300, max_leaf_nodes=31, min_samples_leaf=20, l2_regularization=0.0),
            "ann": dict(hidden_layer_sizes=(64,), alpha=0.0001, max_iter=200),
            "rf": dict(n_estimators=200, max_features=1.0, min_samples_leaf=1)}
GRID = {"ridge": dict(alpha=[0.1, 1.0, 10.0, 100.0, 1000.0]),
        "boost": dict(learning_rate=[0.02, 0.05, 0.1], max_iter=[200, 500], max_leaf_nodes=[15, 31],
                      min_samples_leaf=[20, 80], l2_regularization=[0.0, 1.0]),
        # neural network: hidden layer sizes, L2 penalty, training epochs (a fixed epoch count replaces early stopping)
        "ann": dict(hidden_layer_sizes=[(32,), (64,), (64, 32)], alpha=[0.1, 1.0, 3.0], max_iter=[50, 200]),
        # random forest: share of features tried per split, minimum days per leaf (small grid: each fit takes 10-40 s)
        "rf": dict(n_estimators=[200], max_features=[0.33, 0.6], min_samples_leaf=[2, 5, 10])}
INCLUDE_RF = False                     # random forest: weakest model and the slowest; set True to compare it (README 7.8)
if not INCLUDE_RF:
    GRID.pop("rf"), DEFAULTS.pop("rf")
ANN_SEEDS = 5                          # random starts averaged in "ann5" (and shown as the single network's spread)
# Combined models, built from the tuned settings above (not tuned themselves):
#   ann5   the network trained from ANN_SEEDS random starts, predictions averaged
#   blend  the average of boosting and ann5
# Models that may be chosen for the live forecast, on validation MAE. The single network ("ann") is left out because
# its result depends on its random start; ann5 is the stable version of it.
LIVE_CANDIDATES = ("ridge", "boost", "ann5", "blend")
# Column is chosen by keywords in the file name (letters only, lowercase), checked in order.
# HKO file codes: MAXT max temp, MSLP mean pressure, RF rainfall, RH humidity, CLD cloud, DEW dew point,
# WET wet-bulb temperature, GSR global solar radiation, SUN sunshine, WSPD wind speed. Edit if your files differ.
RULES = [("dew", ["dew"]), ("wet", ["wetbulb", "hkowet"]), ("tmax", ["maxt", "maximum"]), ("tmin", ["mint", "minimum"]),
         ("humi", ["humid", "rhum", "hkorh"]), ("cloud", ["cloud", "cld"]), ("pres", ["pres", "mslp"]),
         ("solar", ["solar", "gsr"]), ("sun", ["sunshine", "kpsun"]), ("wind", ["wind", "wspd"]),
         ("rain", ["rain", "hkorf"]), ("tmean", ["temp"])]
# Wind direction is left out: it did not help on the validation years (README 4.3).
EXCLUDE = ["heat", "uv", "sea", "grass", "spatial", "direction", "prevailing", "pdir"]


def read_csv(path):
    """Read HKO rows 'year,month,day,value,completeness'; skips headers/footers.
    '***' (unavailable) becomes NaN, 'Trace' rain (< 0.05 mm) becomes 0. Incomplete days ('#') are kept."""
    rows = []
    for line in open(path, encoding="utf-8-sig", errors="ignore"):
        m = re.match(r"\s*(\d{4}),(\d{1,2}),(\d{1,2}),([^,]*)", line.replace('"', ""))
        if m:
            y, mo, d, v = m.groups()
            v = v.strip().lower()
            rows.append((int(y), int(mo), int(d), 0.0 if v.startswith("trace") else pd.to_numeric(v, errors="coerce")))
    t = pd.DataFrame(rows, columns=["year", "month", "day", "v"])
    return pd.Series(t.v.values, index=pd.to_datetime(t[["year", "month", "day"]], errors="coerce")).dropna()


def load():
    if not RAW.is_dir() or not any(RAW.glob("*.csv")):
        raise SystemExit(f"No CSV files in {RAW}. Copy the HKO daily files there "
                         "(e.g. from the DATA-1.0--initial branch), at least the daily maximum temperature.")
    parts = {}
    for p in sorted(RAW.glob("*.csv")):
        name = re.sub(r"[^a-z]", "", p.stem.lower())
        col = None if any(k in name for k in EXCLUDE) else next((c for c, ks in RULES if any(k in name for k in ks)), None)
        print(f"{p.name[:60]:60} -> {col or 'IGNORED'}")
        if col:
            parts.setdefault(col, []).append(read_csv(p))
    if "tmax" not in parts:
        raise SystemExit("No daily max temperature file found in data/raw/")
    if USE_STATIONS:
        files = {"tmin": "CLMMINT_HKO_.csv", **{f"{k}_{s}": f"CLM{k[1:].upper()}T_{s}.csv" for s in STATIONS for k in ("tmax", "tmin")}}
        missing = [f for f in files.values() if not (STATIONS_DIR / f).is_file()]
        if missing:
            raise SystemExit(f"Missing in {STATIONS_DIR}: {', '.join(missing)}. Run python fetch_data.py, or set USE_STATIONS = False.")
        for col, f in files.items():
            print(f"{'stations/' + f:60} -> {col}")
            parts[col] = [read_csv(STATIONS_DIR / f)]  # replaces any minimum file in data/raw, so tmin has one source
    df = pd.DataFrame({c: pd.concat(s)[lambda x: ~x.index.duplicated(keep="last")].sort_index() for c, s in parts.items()})
    df = df[df.index.notna()].asfreq("D")
    df = df.loc[:df.tmax.last_valid_index()]  # files can run past the last maximum; the forecast starts from it
    first = {c: df[c].first_valid_index() for c in df}
    print("first date per variable:", {c: str(d.date()) for c, d in first.items()})
    return df.loc[max(first.values()):]  # keep only the period where every variable exists


def climatology(tmax):
    """Smoothed average max temperature per day of year (1..366), from the series given."""
    m = tmax.groupby(tmax.index.dayofyear).mean().reindex(range(1, 367)).interpolate(limit_direction="both")
    ext = pd.concat([m.iloc[-15:], m, m.iloc[:15]])
    return ext.rolling(31, center=True).mean().iloc[15:-15]


def features(obs, norm):
    """Features known at the end of day t. obs is already gap-filled forward only (no future values).
    norm is the normal maximum for each day (seasonal average, plus warming trend if on)."""
    X = pd.DataFrame(index=obs.index)
    for c in [c for c in obs if "_" in c]:  # other stations: today's difference from HKO headquarters only (README 7.10)
        X[f"d{c}"] = obs[c] - obs[c.split("_")[0]]
    for c in [c for c in obs if "_" not in c]:
        for k in LAGS:
            X[f"{c}_{k}"] = obs[c].shift(k)
    if "pres" in obs:
        X["dpres"] = obs.pres - obs.pres.shift(1)  # falling pressure often precedes weather change
    doy = obs.index.dayofyear
    X["sin"], X["cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    anom = obs.tmax - norm
    X["anom0"], X["anom7"] = anom, anom.rolling(7).mean()  # today's and last week's departure from normal
    return X


class Average:
    """Fits several models on the same data and predicts the mean of their predictions."""
    def __init__(self, models):
        self.models = models

    def fit(self, X, y):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ConvergenceWarning)
            # separate processes: threads would fight over the CPU with numpy's own threads
            self.models = Parallel(n_jobs=min(len(self.models), 4))(delayed(fit)(m, X, y) for m in self.models)
        return self

    def predict(self, X):
        return np.mean([m.predict(X) for m in self.models], axis=0)


def make_model(name, params, seed=SEED, jobs=-1):
    if name == "ann5":
        return Average([make_model("ann", params, s) for s in range(seed, seed + ANN_SEEDS)])
    if name == "blend":
        return Average([make_model("boost", params["boost"], seed, jobs), make_model("ann5", params["ann"], seed)])
    if name == "ridge":
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(**params))
    if name == "rf":  # averages many deep trees, each grown on a bootstrap resample of the training days
        return make_pipeline(SimpleImputer(strategy="median"), RandomForestRegressor(**params, n_jobs=jobs, random_state=seed))
    if name == "ann":  # multilayer perceptron (ReLU, Adam). early_stopping off for the same reason as boosting
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                             MLPRegressor(**params, early_stopping=False, random_state=seed))
    # early_stopping off: scikit-learn's default would hold out a *random* 10% of days, which mixes time
    return HistGradientBoostingRegressor(**params, early_stopping=False, random_state=seed)


def fit(model, X, y):
    with warnings.catch_warnings():  # the network stops at a set epoch count on purpose, so "not converged" is expected
        warnings.simplefilter("ignore", ConvergenceWarning)
        return model.fit(X, y)


def tune(df):
    """Grid search per model: fit before VAL_START, score MAE on VAL_START..TEST_START. Never sees the test years."""
    val, test = pd.Timestamp(VAL_START), pd.Timestamp(TEST_START)
    X, base, truth = design(df, val)
    y, ok = truth - base, truth.notna()
    tr, ev = ok & (df.index < val), ok & (df.index >= val) & (df.index < test)

    def one(name, params):
        p = base[ev] + fit(make_model(name, params, jobs=1), X[tr], y[tr]).predict(X[ev])
        return dict(model=name, **params, val_mae=float((truth[ev] - p).abs().mean()))
    jobs = [(n, dict(zip(g, v))) for n, g in GRID.items() for v in itertools.product(*g.values())]
    rows = pd.DataFrame(Parallel(n_jobs=-1)(delayed(one)(n, p) for n, p in jobs)).sort_values("val_mae")
    best = {n: {k: v for k, v in rows[rows.model == n].iloc[0].items() if k in GRID[n]} for n in GRID}
    for n in best:  # back to plain Python types (pandas gives floats for int columns)
        best[n] = {k: (int(v) if k in ("max_iter", "max_leaf_nodes", "min_samples_leaf", "n_estimators") else
                       tuple(v) if k == "hidden_layer_sizes" else float(v)) for k, v in best[n].items()}
        r = rows[rows.model == n]
        print(f"  {n}: {len(r)} settings, validation MAE {r.val_mae.max():.3f} .. {r.val_mae.min():.3f}, best {best[n]}")
    return best, rows


def warming(tmax, clim):
    """Linear trend (°C per year) of the yearly mean departure from the seasonal average. Returns slope, intercept."""
    a = tmax - clim.reindex(tmax.index.dayofyear).values
    yr = a.groupby(a.index.year).agg(["mean", "count"])
    yr = yr[yr["count"] >= 300]  # whole years only
    return np.polyfit(yr.index.values.astype(float), yr["mean"].values, 1)


def normal(dates, clim, k):
    """Normal maximum for each date: seasonal average plus the warming trend at that date."""
    trend = np.polyval(k, dates.year + (dates.dayofyear - 0.5) / 365.25) if k is not None else 0.0
    return pd.Series(clim.reindex(dates.dayofyear).values + trend, index=dates)


def design(df, fit_end):
    """Features, normal and target. Seasonal average and warming trend come from data before fit_end only."""
    fit_tmax = df.tmax[df.index < fit_end].dropna()
    clim = climatology(fit_tmax)
    k = warming(fit_tmax, clim) if WARMING_TREND else None
    obs = df.ffill(limit=FILL_DAYS)
    X = features(obs, normal(df.index, clim, k).values)
    base = pd.Series(normal(df.index + pd.Timedelta(days=1), clim, k).values, index=df.index)
    truth = df.tmax.shift(-1)  # observed max tomorrow (NaN if missing, so never filled)
    return X, base, truth


def run(df, fit_end, params, eval_end=None):
    """Fit on days before fit_end, predict days from fit_end up to eval_end. Returns truth and predictions."""
    X, base, truth = design(df, fit_end)
    y, ok = truth - base, truth.notna()
    tr = ok & (df.index < fit_end)
    ev = ok & (df.index >= fit_end) & (df.index < (eval_end or df.index[-1] + pd.Timedelta(days=1)))
    preds = {"persistence": df.tmax.ffill()[ev]}  # baseline: tomorrow = today
    for n, prm in params.items():
        if n == "blend" and {"boost", "ann5"} <= set(params):  # same as fitting it, without training the networks twice
            continue
        preds[n] = base[ev] + fit(make_model(n, prm), X[tr], y[tr]).predict(X[ev])
    if "blend" in params and {"boost", "ann5"} <= set(params):
        preds["blend"] = (preds["boost"] + preds["ann5"]) / 2
    print(f"  fit {df.index[tr][0].date()} .. {df.index[tr][-1].date()} ({tr.sum()} days), "
          f"evaluate {df.index[ev][0].date()} .. {df.index[ev][-1].date()} ({ev.sum()} days)")
    return truth[ev], preds


def seed_spread(df, fit_end, params, t):
    """Test MAE of the network for several random initialisations (boosting and Ridge do not vary)."""
    X, base, truth = design(df, fit_end)
    y, ok = truth - base, truth.notna()
    tr = ok & (df.index < fit_end)
    def one(seed):
        return float((t - (base[t.index] + fit(make_model("ann", params, seed), X[tr], y[tr]).predict(X.loc[t.index]))).abs().mean())
    return Parallel(n_jobs=-1)(delayed(one)(s) for s in range(SEED, SEED + ANN_SEEDS))


def score(t, p, ref_mae=None, alert_at=ALERT_AT, hot_at=HOT):
    alert, hot = p >= alert_at, t >= hot_at
    a, b, c, d = (int(x.sum()) for x in (alert & hot, alert & ~hot, ~alert & hot, ~alert & ~hot))
    summer = t.index.month.isin(range(5, 11)) | (t.index + pd.Timedelta(days=1)).month.isin(range(5, 11))
    mae = float((t - p).abs().mean())
    return dict(mae=mae, rmse=float(np.sqrt(((t - p) ** 2).mean())),
                skill=(1 - mae / ref_mae) if ref_mae else 0.0,
                mae_may_oct=float((t - p)[summer].abs().mean()),
                recall=a / max(a + c, 1), false=b / max(a + b, 1), csi=a / max(a + b + c, 1),
                hits=a, false_alarms=b, misses=c, correct_neg=d, hot_days=a + c)


def choose_alert(t, p, hot_at=HOT, search=ALERT_RANGE):
    """Alert level (0.1 °C steps) with the lowest MISS_COST x missed + false alarms on these days (ties: the lower level)."""
    levels = np.round(np.arange(search[0], search[1] + 1e-9, 0.1), 1)
    def cost(a):
        r = score(t, p, alert_at=a, hot_at=hot_at)
        return MISS_COST * r["misses"] + r["false_alarms"]
    return float(min(levels, key=cost))


def chance_model(t, p):
    """Margin of error from one model's validation errors: mean (bias) and spread of actual minus predicted."""
    r = t - p
    return float(r.mean()), float(r.std())


def chance(pred, margin, hot_at=HOT):
    """Chance that the maximum reaches HOT, assuming errors are normal with the validation bias and spread.
    Tested on 2021-2023: as good as the alert level at catching hot days, and the stated chances come true
    about as often as they say (README 8.1). Smarter margins (by month, by weather) did not do better."""
    b, s = margin
    return 1 - norm.cdf((hot_at - np.asarray(pred) - b) / s)


def read_forecasts():
    """The archive plus today's bulletin from HKO's live API, if fetch_forecasts.py saved one; sorted by issue time."""
    files = [FORECASTS] + [f for f in [FORECASTS.with_name("HKO_9DAY_FORECAST_LATEST.csv")] if f.is_file()]
    fc = pd.concat([pd.read_csv(f, parse_dates=["issue_time", "forecast_date"]) for f in files])
    return fc.drop_duplicates(["issue_time", "forecast_date"]).sort_values("issue_time", kind="stable").reset_index(drop=True)


def hko_forecast(index, col="max_temp"):
    """HKO's forecast maximum (col="min_temp": minimum; "psr": chance of rain as 0 to 4) for tomorrow as issued on each day of index (its last bulletin
    that day, normally 16:30), or NaN where none was archived. None if the archive is missing or USE_HKO_FORECAST is off."""
    if not (USE_HKO_FORECAST and FORECASTS.is_file()):
        return None
    fc = read_forecasts()
    issued = fc.issue_time.dt.normalize()
    fc = fc[fc.forecast_date == issued + pd.Timedelta(days=1)]
    v = fc.groupby(issued[fc.index])[col].last()
    return (v.map(PSR) if col == "psr" else v).astype(float).reindex(index)


def combine(t_val, X, fallback=None):
    """A straight line through the forecasts in the columns of X (e.g. ours and HKO's), fitted on the validation
    years, where every forecast is out of sample. Also returns honest validation predictions: each year predicted
    by the line fitted on the other validation years. Days missing any input take fallback (NaN if None)."""
    ok, yr = X.notna().all(axis=1).values, t_val.index.year
    Xv = X.values
    cv = pd.Series(np.nan, index=t_val.index) if fallback is None else fallback.copy()
    for y in np.unique(yr):
        m = LinearRegression().fit(Xv[ok & (yr != y)], t_val[ok & (yr != y)])
        cv[ok & (yr == y)] = m.predict(Xv[ok & (yr == y)])
    return LinearRegression().fit(Xv[ok], t_val[ok]), cv


def apply_combine(comb, X, fallback):
    out = fallback.copy()
    ok = X.notna().all(axis=1).values
    out[ok] = comb.predict(X.values[ok])
    return out


def with_early(g):
    """g (a GFS file read by issue_date) plus the row of GFS_EARLY if its issue day is newer than all of g's: today
    from an earlier run while the 00 UTC run is not out. Older days always keep the 00 UTC run (README 4.8)."""
    if GFS_EARLY.is_file():
        e = pd.read_csv(GFS_EARLY, parse_dates=["issue_date"])
        e = e[e.issue_date > g.issue_date.max()]
        if len(e):
            g = pd.concat([g, e[[c for c in g.columns if c in e]]], ignore_index=True)
    return g


def gfs_run(day):
    """The GFS run used for issue day day: "00Z" if GFS_FILE has it, else the earlier run named in GFS_EARLY, else None."""
    if GFS_FILE.is_file() and (pd.read_csv(GFS_FILE, usecols=["issue_date"]).issue_date == f"{day:%Y-%m-%d}").any():
        return "00Z"
    if GFS_EARLY.is_file():
        e = pd.read_csv(GFS_EARLY)
        e = e[e.issue_date == f"{day:%Y-%m-%d}"]
        if len(e):
            return str(e.gfs_run.iloc[-1])
    return None


def gfs_land(index):
    """GFS's highest forecast maximum over the land points of GFS_GRID (GFS_LAND) for tomorrow, per issue day of index
    (README 7.26). gfs_tmax is interpolated at headquarters, mostly from GFS's sea points just south of it, which barely
    warm on a hot day. None if the grid file is missing or USE_GFS / USE_GFS_LAND is off."""
    if not (USE_GFS and USE_GFS_LAND and GFS_GRID.is_file()):
        return None
    g = with_early(pd.read_csv(GFS_GRID, parse_dates=["issue_date"])).drop_duplicates("issue_date", keep="last").set_index("issue_date")
    return g[GFS_LAND].astype(float).max(axis=1, skipna=False).reindex(index) if set(GFS_LAND) <= set(g.columns) else None


def gfs_forecast(index, col="gfs_tmax"):
    """NOAA GFS's forecast for tomorrow from the 00 UTC run of each day of index (README 4.8), or NaN: col is gfs_tmax
    (maximum), gfs_sun (sunshine), gfs_tmin (minimum) or gfs_u / gfs_v (wind). None if the file or the column is missing, or USE_GFS is off.
    Today, before its 00 UTC run is out, comes from the earlier run in GFS_EARLY (with_early)."""
    f = GFS_FILE if GFS_FILE.is_file() else GFS_OLD
    if not (USE_GFS and f.is_file()):
        return None
    g = with_early(pd.read_csv(f, parse_dates=["issue_date"])).drop_duplicates("issue_date", keep="last")
    return g.set_index("issue_date")[col].astype(float).reindex(index) if col in g else None


def outlook(tmax, val, test):
    """HKO's latest 9-day forecast, each day corrected by a straight line fitted on the validation years for that
    lead time (forecasts issued 1 to 9 days before). Alert level and chance margin per lead also from the
    validation years (each year predicted from the other two), test scores per lead for information."""
    fc = read_forecasts()
    fc["issued"] = fc.issue_time.dt.normalize()
    fc["lead"] = (fc.forecast_date - fc.issued).dt.days
    fc = fc.groupby(["issued", "lead"]).last().reset_index()  # last bulletin of each day
    fc["truth"], fc["max_temp"] = tmax.reindex(fc.forecast_date).values, fc.max_temp.astype(float)
    newest = fc.issued.max()
    days = []
    for lead, d in fc.groupby("lead"):
        if lead < 1:
            continue
        d = d.set_index("forecast_date")
        v = d[(d.index >= val) & (d.index < test)].dropna(subset=["truth"])
        t = d[d.index >= test].dropna(subset=["truth"])
        comb, cv = combine(v.truth, v[["max_temp"]])
        lv, (bias, spread) = choose_alert(v.truth, cv), chance_model(v.truth, cv)
        pt = pd.Series(comb.predict(np.c_[t.max_temp]), index=t.index)
        now = d[d.issued == newest]
        if now.empty:
            continue
        pred = float(comb.predict(np.c_[now.max_temp])[0])
        r = score(t.truth, pt, alert_at=lv)
        days.append(dict(d=str(now.index[0].date()), lead=int(lead), hko=float(now.max_temp.iloc[0]), p=round(pred, 1),
                         c=round(float(chance(pred, (bias, spread))), 2), al=int(pred >= lv), alert_at=lv,
                         mae=round(r["mae"], 3), hits=r["hits"], misses=r["misses"], false_alarms=r["false_alarms"]))
    return str(newest.date()), days


def hot_nights(val, test, asof):
    """Tonight's minimum: HKO headquarters' minimum on the day after asof (it normally falls around dawn), from straight
    lines through HKO's forecast minimum and GFS's, fitted on the validation years (README 7.17). Alert level by the
    same miss-cost rule, for a hot night (HOT_NIGHT). None without HKO's forecasts or the HKO minimum file."""
    f = STATIONS_DIR / "CLMMINT_HKO_.csv"
    if not (USE_HKO_FORECAST and FORECASTS.is_file() and f.is_file()):
        return None
    tmin = read_csv(f)
    idx = pd.date_range(val, asof)  # issue days
    y = pd.Series(tmin.reindex(idx + pd.Timedelta(days=1)).values, index=idx)
    gm = gfs_forecast(idx, "gfs_tmin")
    X = pd.DataFrame({"hko": hko_forecast(idx, "min_temp"), "gfs": gm if gm is not None else np.nan}, index=idx)
    v, t = (idx < test) & y.notna().values, (idx >= test) & y.notna().values
    fits = {}
    m, cv = combine(y[v], X.loc[v, ["hko"]])
    fits["hko_cal"] = (m, ["hko"], cv)
    if X.gfs[v].notna().mean() > 0.9:
        m2, cv2 = combine(y[v], X.loc[v, ["hko", "gfs"]], cv)
        fits["hko_gfs"] = (m2, ["hko", "gfs"], cv2)
    now = X.loc[asof]
    usable = [n for n, (_, cols, _) in fits.items() if now[cols].notna().all()]
    if not usable:
        return None
    mae = {n: float((c - y[v]).abs().mean()) for n, (_, _, c) in fits.items()}
    name = min(usable, key=mae.get)
    model, cols, cv = fits[name]
    ok = cv.notna()
    lv = choose_alert(y[v][ok], cv[ok], hot_at=HOT_NIGHT, search=NIGHT_RANGE)
    margin = chance_model(y[v][ok], cv[ok])
    pt = apply_combine(fits["hko_cal"][0], X.loc[t, ["hko"]], pd.Series(np.nan, index=idx[t]))
    if name != "hko_cal":
        pt = apply_combine(model, X.loc[t, cols], pt)  # days without GFS fall back to HKO alone
    okt = pt.notna()
    r = score(y[t][okt], pt[okt], alert_at=lv, hot_at=HOT_NIGHT)
    pred = float(model.predict([now[cols].values])[0])
    print(f"  hot nights ({name}, validation MAE {mae[name]:.3f}): tonight's minimum {pred:.1f}°C (alert at {lv}); "
          f"test {y.index[t][0]:%Y-%m-%d}..{y.index[t][-1]:%Y-%m-%d}: MAE {r['mae']:.3f}, caught {r['hits']}/{r['hot_days']}, "
          f"false alarms {r['false_alarms']}")
    return dict(night_of=str(asof.date()), date=str((asof + pd.Timedelta(days=1)).date()), pred=round(pred, 1),
                hot_at=HOT_NIGHT, alert_at=lv, alert=bool(pred >= lv), chance=round(float(chance(pred, margin, HOT_NIGHT)), 2),
                model=name, hko_forecast=None if pd.isna(now.hko) else float(now.hko),
                gfs_forecast=None if pd.isna(now.gfs) else round(float(now.gfs), 1),
                weights={**{c: round(float(w), 3) for c, w in zip(cols, model.coef_)}, "intercept": round(float(model.intercept_), 3)},
                val_mae=round(mae[name], 3), test_from=str(y.index[t][0].date()), test_to=str(y.index[t][-1].date()),
                **{k: (round(r[k], 3) if isinstance(r[k], float) else r[k]) for k in ("mae", "hits", "misses", "false_alarms", "hot_days")})


def today_readings(asof):
    """Today's maximum so far at HKO headquarters ("HKO") and each DISTRICTS station, from HKO's live readings saved by
    fetch_forecasts.py, if they are from asof at TODAY_FROM:00 HKT or later; else {} (README 7.20)."""
    if not TODAY_FILE.is_file():
        return {}
    t = pd.read_csv(TODAY_FILE, dtype=str)
    if t.empty:
        return {}
    when = pd.to_datetime(t.iloc[0, 0], format="%Y%m%d%H%M", errors="coerce")
    if pd.isna(when) or when.normalize() != asof or when.hour < TODAY_FROM:
        return {}
    mx = dict(zip(t.iloc[:, 1].str.strip(), pd.to_numeric(t.iloc[:, 2], errors="coerce")))
    return {c: float(mx[n]) for c, n in FEED_NAMES.items() if pd.notna(mx.get(n))}


def gfs_at(grid, lat, lon):
    """GFS's maximum at (lat, lon), bilinear between the 4 surrounding points of GFS_GRID (columns t_<lat>_<lon>)."""
    lats = sorted({float(c.split("_")[1]) for c in grid.columns}); lons = sorted({float(c.split("_")[2]) for c in grid.columns})
    i, j = np.searchsorted(lats, lat) - 1, np.searchsorted(lons, lon) - 1
    fy, fx = (lat - lats[i]) / (lats[i + 1] - lats[i]), (lon - lons[j]) / (lons[j + 1] - lons[j])
    g = lambda a, b: grid[f"t_{lats[a]}_{lons[b]}"]
    return g(i, j) * (1 - fy) * (1 - fx) + g(i, j + 1) * (1 - fy) * fx + g(i + 1, j) * fy * (1 - fx) + g(i + 1, j + 1) * fy * fx


def gfs_grid(idx):
    """GFS_GRID for issue days idx, or None if the file is missing or DIST_GRID / USE_GFS is off."""
    if not (DIST_GRID and USE_GFS and GFS_GRID.is_file()):
        return None
    g = with_early(pd.read_csv(GFS_GRID, parse_dates=["issue_date"])).drop_duplicates("issue_date", keep="last").set_index("issue_date")
    return g.filter(regex=r"^t_").astype(float).reindex(idx)


def district_inputs(idx, val_idx):
    """The extra district inputs switched on above (DIST_*) for issue days idx. An input missing on more than 10% of
    the validation days val_idx (file or column absent, e.g. an older GFS file without wind) is left out."""
    X = pd.DataFrame(index=idx)
    sun, psr = gfs_forecast(idx, "gfs_sun"), hko_forecast(idx, "psr")
    u, v = gfs_forecast(idx, "gfs_u"), gfs_forecast(idx, "gfs_v")
    if DIST_SUN and sun is not None:
        X["sun"] = sun
    if DIST_SEASON:
        doy = idx.dayofyear.values
        X["s1"], X["c1"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    if DIST_RAIN and psr is not None:
        X["psr"] = psr
    if DIST_WIND and u is not None and v is not None:
        X["u"], X["v"], X["spd"] = u, v, np.hypot(u, v)
    return X.loc[:, X.loc[val_idx].notna().mean() >= 0.9]


def observed_hq(tmax):
    """Observed headquarters maximum: data/raw, plus the newer days in HQ_NEW (fetch_data.py) after data/raw ends."""
    if not HQ_NEW.is_file():
        return tmax
    s = read_csv(HQ_NEW)
    return pd.concat([tmax, s[s.index > tmax.last_valid_index()]]).asfreq("D")


CHAIN = ("hko_cal", "hko_gfs", "hko_gfs_sun")  # fallback order of the published-forecast lines


def retrain_hq(lines, best, t_val, t_test, ours, inputs, hq_obs):
    """README 7.24. Forecasts by the 2021-2023 lines for issue days after the test days whose tomorrow is observed
    (hq_obs runs past data/raw), for the district lines; and every line refitted on all days 2021 to the latest, with
    its alert level and chance margin chosen on leave-one-year-out predictions over all those days.
    Returns (extra days' forecasts of best, refitted lines, levels, margins, last issue day used)."""
    day = pd.Timedelta(days=1)
    start, end = t_test.index[-1] + day, hq_obs.last_valid_index() - day
    ext = pd.date_range(start, end) if end >= start else pd.DatetimeIndex([])
    t_ext = pd.Series(hq_obs.reindex(ext + day).values, index=ext).dropna()
    pe = pd.Series(np.nan, index=t_ext.index)
    if best in CHAIN and len(t_ext):
        I = inputs(t_ext.index, np.nan)
        for n in CHAIN[:CHAIN.index(best) + 1]:
            if n in lines:
                pe = apply_combine(lines[n][0], I[lines[n][1]], pe)
    pe = pe.dropna()
    t_all = pd.concat([t_val, t_test, t_ext])
    I = inputs(t_all.index, ours.reindex(t_all.index))
    new, lv, mg = {}, {}, {}
    for n, (m, cols) in lines.items():
        ok = I[cols].notna().all(axis=1).values
        refit, cv = combine(t_all[ok], I.loc[ok, cols])
        new[n] = (refit, cols)
        lv[n], mg[n] = choose_alert(t_all[ok], cv), chance_model(t_all[ok], cv)
    return pe, new, lv, mg, t_all.index[-1]


def districts(pv, pt, latest, level, hq_obs, asof, pe=None):
    """Tomorrow's maximum at each DISTRICTS station: a straight line from the live HKO-headquarters forecast (pv on the
    validation days, pt on the test days, latest for asof) and the DIST_* inputs to the station's maximum, fitted on the
    validation years (README 7.16, 7.20). hq_obs is the observed headquarters maximum (for today's reading, DIST_TODAY).
    Days missing an input use the line without it: first without today's reading, then also without the GFS grid,
    then the headquarters forecast alone.
    One alert level for all districts (miss-cost rule on all stations' validation days together: a station alone has
    too few very hot days to set its own level reliably). Test scores are compared with the headquarters forecast as it
    is (what the app did first) and with the line from the headquarters forecast alone (the previous version). Stations
    without a file in data/stations or with under a year of data in either period are skipped.
    With RETRAIN_ALL (README 7.24), tomorrow's value, al, tier and the chance come from the same lines refitted on every
    day with observations (validation, test and pe, the days after the test days), with the levels chosen again on
    leave-one-year-out predictions over all those days; the test scores are unchanged (lines fitted on 2021-2023)."""
    day, fits = pd.Timedelta(days=1), {}
    pe = pd.Series(dtype=float) if pe is None else pe
    H = pd.concat([pv, pt, pe]).rename("hq")
    idx = H.index.union(pd.DatetimeIndex([asof]))
    E = district_inputs(idx, pv.index)
    X0 = pd.concat([H.reindex(idx), E], axis=1)
    X0.loc[asof, "hq"] = latest
    reads = today_readings(asof) if DIST_TODAY else {}
    grid = gfs_grid(idx)
    if grid is not None and grid.loc[pv.index].notna().all(axis=1).mean() < 0.9:
        grid = None  # too little of it on the validation days
    for code in DISTRICTS:
        f = STATIONS_DIR / f"CLMMAXT_{code}.csv"
        if not f.is_file():
            continue
        st = read_csv(f)
        X = X0.copy()
        if grid is not None:
            X["gd"] = gfs_at(grid, DISTRICTS[code][1], DISTRICTS[code][2]) - gfs_at(grid, 22.302, 114.174)
        if DIST_TODAY:
            X["d0"] = st.reindex(idx).values - hq_obs.reindex(idx).values
            if "HKO" in reads and code in reads:
                X.loc[asof, "d0"] = reads[code] - reads["HKO"]
            if DIST_TODAY_RAIN and "psr" in X:
                X["d0r"] = X.d0 * X.psr  # a showery day tomorrow washes out today's local difference
        y = pd.Series(st.reindex(idx + day).values, index=idx)
        isv, ist, ise = idx.isin(pv.index), idx.isin(pt.index), idx.isin(pe.index)
        sets = [list(X.columns), [c for c in X.columns if c not in ("d0", "d0r")],
                [c for c in X.columns if c not in ("d0", "d0r", "gd")], ["hq"]]
        # full; without today's reading; also without the GFS grid; the headquarters forecast alone
        sets = [c for i, c in enumerate(sets) if c not in sets[:i]]
        lines, lines_all = [], []
        for cols in sets:
            v = isv & y.notna().values & X[cols].notna().all(axis=1).values
            if v.sum() < 365:
                continue
            m, cv = combine(y[v], X.loc[v, cols])
            lines.append((cols, m, y[v], cv))
            if RETRAIN_ALL:
                a = (isv | ist | ise) & y.notna().values & X[cols].notna().all(axis=1).values
                m, cv = combine(y[a], X.loc[a, cols])
                lines_all.append((cols, m, y[a], cv))
        t = ist & y.notna().values & X.hq.notna().values
        if not lines or lines[-1][0] != ["hq"] or t.sum() < 365:  # at least a year in each period
            continue
        ps = pd.Series(np.nan, index=idx[t])
        for cols, m, _, _ in reversed(lines):  # plain first, then overwrite with the fuller lines where they have inputs
            ok = X.loc[t, cols].notna().all(axis=1).values
            ps[ok] = m.predict(X.loc[t, cols].values[ok])
        plain = lines[-1][1]
        p0 = pd.Series(plain.predict(X.loc[t, ["hq"]].values), index=idx[t])
        live = lines_all or lines
        now = next((c, m) for c, m, _, _ in live if X.loc[asof, c].notna().all())
        fits[code] = dict(lines=lines, live=live, yt=y[t], ps=ps, p0=p0, hq=X.hq[t], now=now,
                          p=float(now[1].predict(X.loc[[asof], now[0]].values)[0]))
    if not fits:
        return []
    # levels for tomorrow: from the live lines' leave-one-year-out predictions (all years with RETRAIN_ALL)
    yl, pl = pd.concat([f["live"][0][2] for f in fits.values()]), pd.concat([f["live"][0][3] for f in fits.values()])
    lv_now, (watch_now, alert_now) = choose_alert(yl, pl), two_tiers(yl, pl)
    lv = choose_alert(pd.concat([f["lines"][0][2] for f in fits.values()]), pd.concat([f["lines"][0][3] for f in fits.values()]))
    lv0 = choose_alert(pd.concat([f["lines"][-1][2] for f in fits.values()]), pd.concat([f["lines"][-1][3] for f in fits.values()]))
    watch_at, alert_at = two_tiers(pd.concat([f["lines"][0][2] for f in fits.values()]), pd.concat([f["lines"][0][3] for f in fits.values()]))
    out = []
    for code, f in fits.items():
        name, lat, lon = DISTRICTS[code]
        r, h, b = score(f["yt"], f["ps"], alert_at=lv), score(f["yt"], f["hq"], alert_at=level), score(f["yt"], f["p0"], alert_at=lv0)
        cols, m = f["now"]
        _, _, yv, cv = f["live"][0]
        tw, ta, hot = f["ps"] >= watch_at, f["ps"] >= alert_at, f["yt"] >= HOT
        out.append(dict(code=code, name=name, lat=lat, lon=lon, p=round(f["p"], 1), alert_at=lv, al=int(f["p"] >= lv_now),
                        watch_at=watch_at, alert2_at=alert_at,
                        tier="alert" if f["p"] >= alert_now else "watch" if f["p"] >= watch_now else "none",
                        live_alert_at=lv_now, live_watch_at=watch_now, live_alert2_at=alert_now,
                        trained_to=str(yv.index[-1].date()) if RETRAIN_ALL else None,
                        t_alert_hits=int((ta & hot).sum()), t_false_alerts=int((ta & ~hot).sum()),
                        t_watch_hot=int((tw & ~ta & hot).sum()), t_watch_not_hot=int((tw & ~ta & ~hot).sum()),
                        t_missed=int((~tw & hot).sum()),
                        c=round(float(chance(f["p"], chance_model(yv, cv))), 2), inputs=",".join(cols),
                        a=round(float(m.coef_[0]), 3), b=round(float(m.intercept_), 3),
                        mae=round(r["mae"], 3), hits=r["hits"], misses=r["misses"], false_alarms=r["false_alarms"], hot_days=r["hot_days"],
                        hq_mae=round(h["mae"], 3), hq_hits=h["hits"], hq_misses=h["misses"], hq_false_alarms=h["false_alarms"],
                        plain_mae=round(b["mae"], 3), plain_hits=b["hits"], plain_misses=b["misses"], plain_false_alarms=b["false_alarms"]))
    tot = {k: sum(d[k] for d in out) for k in ("hits", "misses", "false_alarms", "hq_hits", "hq_misses", "hq_false_alarms",
                                              "plain_hits", "plain_misses", "plain_false_alarms", "hot_days", "t_alert_hits",
                                              "t_false_alerts", "t_watch_hot", "t_watch_not_hot", "t_missed")}
    print(f"  districts ({len(out)} stations, inputs {fits[next(iter(fits))]['lines'][0][0]}, alert at {lv}; today's readings "
          f"{'used' if reads else 'not available'}), test average error {np.mean([d['mae'] for d in out]):.3f}°C (headquarters "
          f"forecast alone: {np.mean([d['plain_mae'] for d in out]):.3f}; as it is: {np.mean([d['hq_mae'] for d in out]):.3f}); station "
          f"very hot days {tot['hot_days']}: caught {tot['hits']}, missed {tot['misses']}, false alarms {tot['false_alarms']} "
          f"(headquarters forecast alone, alert at {lv0}: caught {tot['plain_hits']}, missed {tot['plain_misses']}, false alarms "
          f"{tot['plain_false_alarms']}; headquarters alert for everyone: caught {tot['hq_hits']}, missed {tot['hq_misses']}, "
          f"false alarms {tot['hq_false_alarms']})")
    print(f"  two tiers (watch from {watch_at}, alert from {alert_at}, chosen on validation): missed entirely {tot['t_missed']}, "
          f"alerts {tot['t_alert_hits'] + tot['t_false_alerts']} ({tot['t_false_alerts']} false), watch only "
          f"{tot['t_watch_hot'] + tot['t_watch_not_hot']} ({tot['t_watch_not_hot']} not very hot)")
    print(f"  tomorrow's district forecasts: lines {'refitted on all days to ' + out[0]['trained_to'] if RETRAIN_ALL else 'fitted on validation'}"
          f" ({len(fits[next(iter(fits))]['live'][0][2])} days at {next(iter(fits))}); levels: one {lv_now}, watch {watch_now}, alert {alert_now}")
    return out


def two_tiers(t, p):
    """(watch level, alert level) for the districts, chosen on validation days t, p (README 7.23): the watch is the
    highest level (0.1 °C steps) missing at most DIST_WATCH_MISS of very hot days; the alert the lowest level at which
    at most DIST_ALERT_FALSE of alerts are false."""
    levels = np.round(np.arange(ALERT_RANGE[0], ALERT_RANGE[1] + 1e-9, 0.1), 1)
    hot = (t >= HOT).values
    watch = max(a for a in levels if (hot & (p.values < a)).sum() <= DIST_WATCH_MISS * hot.sum())
    alert = min(a for a in levels if (p.values >= a).sum() and (~hot & (p.values >= a)).sum() <= DIST_ALERT_FALSE * (p.values >= a).sum())
    return float(watch), float(max(alert, watch))


def table(t, preds, levels):
    ref = float((t - preds["persistence"]).abs().mean())
    res = {n: dict(score(t, p, ref, alert_at=levels[n]), alert_at=levels[n]) for n, p in preds.items()}
    print(pd.DataFrame(res).T.round(3).to_string())
    return res


def main():
    np.random.seed(SEED)
    df = load()
    val, test = pd.Timestamp(VAL_START), pd.Timestamp(TEST_START)
    print(f"\n1) Tuning: train before {VAL_START}, score on {VAL_START} .. {test - pd.Timedelta(days=1):%Y-%m-%d} (validation)")
    params, tuning = tune(df)
    params["ann5"], params["blend"] = params["ann"], {"boost": params["boost"], "ann": params["ann"]}

    print(f"\n2) Model selection on validation (tuned settings; these scores are slightly optimistic because tuning used them)")
    t_val, p_val = run(df, val, params, test)
    core = min(LIVE_CANDIDATES, key=lambda n: float((t_val - p_val[n]).abs().mean()))  # our best model on its own
    # Second step (README 7.11 to 7.13): straight lines through our forecast and other published forecasts, fitted on
    # the validation years. lines[name] = (fitted line, input names); inputs(part) gives the inputs on those days.
    ext = pd.date_range(df.index[0], max(df.index[-1], pd.Timestamp.now(tz="Asia/Hong_Kong").tz_localize(None).normalize()))
    hko, gfs = hko_forecast(ext), gfs_forecast(ext)
    sun = gfs_forecast(ext, "gfs_sun") if USE_GFS_SUN else None
    land = gfs_land(ext) if USE_GFS_SUN else None
    lines = {}
    def inputs(idx, ours):
        return pd.DataFrame({"ours": ours, "hko": hko.reindex(idx) if hko is not None else np.nan,
                             "gfs": gfs.reindex(idx) if gfs is not None else np.nan,
                             "sun": sun.reindex(idx) if sun is not None else np.nan,
                             "gland": land.reindex(idx) if land is not None else np.nan}, index=idx)
    I = inputs(t_val.index, p_val[core])
    if hko is not None and I.hko.notna().mean() > 0.9:
        p_val["hko"] = I.hko.fillna(p_val[core])
        lines["hko_cal"], cv = combine(t_val, I[["hko"]])  # HKO alone, corrected
        p_val["hko_cal"] = cv.fillna(p_val[core])
        lines["combo"], p_val["combo"] = combine(t_val, I[["ours", "hko"]], p_val[core])
        if gfs is not None and I.gfs.notna().mean() > 0.9:
            lines["gfs_cal"], gv = combine(t_val, I[["gfs"]])
            p_val["gfs_cal"] = gv.fillna(p_val[core])
            lines["hko_gfs"], p_val["hko_gfs"] = combine(t_val, I[["hko", "gfs"]], p_val["hko_cal"])
            # README 7.26: plus GFS's maximum over land (gland), if it exists on most validation days
            sun_cols = ["hko", "gfs", "sun"] + (["gland"] if I.gland.notna().mean() > 0.9 else [])
            if sun is not None and I.sun.notna().mean() > 0.9:
                lines["hko_gfs_sun"], p_val["hko_gfs_sun"] = combine(t_val, I[sun_cols], p_val["hko_gfs"])
        lines = {n: (m, {"hko_cal": ["hko"], "gfs_cal": ["gfs"], "combo": ["ours", "hko"], "hko_gfs": ["hko", "gfs"],
                         "hko_gfs_sun": sun_cols}[n]) for n, m in lines.items()}
        print(f"HKO's forecast for {I.hko.notna().sum()}, GFS's for {I.gfs.notna().sum()} (sunshine {I.sun.notna().sum()}, over land {I.gland.notna().sum()}) of {len(I)} validation days. Lines "
              f"(validation scores below are from lines fitted on the other two years):")
        for n, (m, cols) in lines.items():
            print(f"  {n} = " + " + ".join(f"{w:.2f} x {c}" if abs(w) >= 0.05 else f"{w:.4f} x {c}" for c, w in zip(cols, m.coef_))
                  + f" {m.intercept_:+.2f}°C" + (" (sun in W/m², so its weight is small)" if "sun" in cols else ""))
    else:
        print("no HKO forecast archive (run python fetch_forecasts.py) or USE_HKO_FORECAST off: our model alone")
    levels = {n: choose_alert(t_val, p) for n, p in p_val.items()}
    margins = {n: chance_model(t_val, p) for n, p in p_val.items()}
    print(f"alert levels chosen on validation (lowest {MISS_COST} x missed + false alarms): "
          + ", ".join(f"{n} {a}" for n, a in levels.items()))
    res_val = table(t_val, p_val, levels)
    cands = LIVE_CANDIDATES + tuple(n for n in ("combo", "hko_cal", "hko_gfs", "hko_gfs_sun") if n in lines)
    best = min(cands, key=lambda n: res_val[n]["mae"])
    print(f"chosen on validation MAE among {', '.join(cands)}: {best}")

    print(f"\n3) Test (reported once): refit on everything before {TEST_START}, test on {TEST_START} onwards")
    t_test, p_test = run(df, test, params)
    if lines:
        I = inputs(t_test.index, p_test[core])
        p_test["hko"] = I.hko.fillna(p_test[core])
        p_test["hko_cal"] = apply_combine(lines["hko_cal"][0], I[["hko"]], p_test[core])
        p_test["combo"] = apply_combine(lines["combo"][0], I[["ours", "hko"]], p_test[core])
        if "hko_gfs" in lines:
            p_test["gfs_cal"] = apply_combine(lines["gfs_cal"][0], I[["gfs"]], p_test[core])
            p_test["hko_gfs"] = apply_combine(lines["hko_gfs"][0], I[["hko", "gfs"]], p_test["hko_cal"])
        if "hko_gfs_sun" in lines:
            p_test["hko_gfs_sun"] = apply_combine(lines["hko_gfs_sun"][0], I[lines["hko_gfs_sun"][1]], p_test["hko_gfs"])
        print(f"  HKO's forecast found for {I.hko.notna().sum()}, GFS's for {I.gfs.notna().sum()} (sunshine {I.sun.notna().sum()}) of {len(I)} "
              f"test days; days without them fall back (HKO + GFS + sunshine -> HKO + GFS -> HKO alone -> {core})")
    res_test = table(t_test, p_test, levels)
    fixed = score(t_test, p_test[best], alert_at=ALERT_AT)
    print(f"  {best} at the old fixed level {ALERT_AT}: caught {fixed['hits']}/{fixed['hot_days']}, false alarms {fixed['false_alarms']}, "
          f"CSI {fixed['csi']:.3f}; at the chosen {levels[best]}: caught {res_test[best]['hits']}, false alarms {res_test[best]['false_alarms']}, "
          f"CSI {res_test[best]['csi']:.3f}")
    t_def, p_def = run(df, test, DEFAULTS)
    res_def = {n: score(t_def, p_def[n], res_test["persistence"]["mae"], alert_at=levels[n]) for n in DEFAULTS}
    print("  before tuning (default settings), test MAE: " + ", ".join(f"{n} {r['mae']:.3f}" for n, r in res_def.items()))
    spread = seed_spread(df, test, params["ann"], t_test)
    print(f"  neural network over {ANN_SEEDS} random starts, test MAE: {min(spread):.3f} .. {max(spread):.3f} (mean {np.mean(spread):.3f})")
    print(f"\nalert level sweep for {best} on the TEST years (for information; the level is chosen on validation):")
    for a in sorted({31, 31.5, 32, 32.5, 33, levels[best]}):
        r = score(t_test, p_test[best], alert_at=a)
        print(f"  alert at {a}: recall {r['recall']:.2f}, false alarm ratio {r['false']:.2f}, "
              f"hits {r['hits']}, false alarms {r['false_alarms']}, misses {r['misses']}")

    print("\n4) Forecast: refit on all data")
    last = df.index[-1]
    X, base, truth = design(df, last + pd.Timedelta(days=1))
    ok = truth.notna()
    model = fit(make_model(core, params[core]), X[ok], (truth - base)[ok])
    ours = float(base.iloc[-1] + model.predict(X.iloc[[-1]])[0])
    issued, days = outlook(df.tmax, val, test) if lines else (None, [])
    # The forecast is made from the newest day with a forecast to work from: HKO's newest bulletin (the daily
    # observation files arrive about monthly, so it is usually weeks after our last observation), else our last day.
    asof = max(pd.Timestamp(issued), last) if issued else last
    target = asof + pd.Timedelta(days=1)
    now = inputs(pd.DatetimeIndex([asof]), ours if asof == last else np.nan).iloc[0]
    usable = [n for n in cands if (n in lines and now[lines[n][1]].notna().all()) or (n == core and asof == last)]
    live = min(usable, key=lambda n: res_val[n]["mae"]) if usable else core  # best on validation among those with inputs today
    hq_obs, pe, lines_now, lv_now, mg_now, trained_to = observed_hq(df.tmax), None, lines, levels, margins, None
    if RETRAIN_ALL and lines:  # README 7.24: tomorrow's forecast from lines refitted on every day with observations
        pe, lines_now, lv_all, mg_all, trained_to = retrain_hq(lines, best, t_val, t_test,
                                                               pd.concat([p_val[core], p_test[core]]), inputs, hq_obs)
        lv_now, mg_now = {**levels, **lv_all}, {**margins, **mg_all}
        m, cols = lines_now[live] if live in lines_now else (None, None)
        print(f"  retrained on all days to {trained_to:%Y-%m-%d} ({len(t_val) + len(t_test) + len(pe)} issue days; {len(pe)} after data/raw ends)"
              + (f": {live} = " + " + ".join(f"{w:.4g} x {c}" for c, w in zip(cols, m.coef_)) + f" {m.intercept_:+.2f}°C, "
                 f"alert at {lv_now[live]} (was {levels[live]} fitted on 2021-2023)" if m is not None else ""))
    latest = float(lines_now[live][0].predict([now[lines_now[live][1]].values])[0]) if live in lines_now else ours
    h_now, g_now = (None if pd.isna(now.hko) else float(now.hko)), (None if pd.isna(now.gfs) else round(float(now.gfs), 1))
    s_now = None if pd.isna(now.sun) else round(float(now.sun))
    l_now = None if pd.isna(now.gland) else round(float(now.gland), 1)
    print(f"  {core}: {ours:.1f}°C for {last + pd.Timedelta(days=1):%Y-%m-%d} (observations end {last:%Y-%m-%d}); "
          f"HKO's newest bulletin {issued}; for {target:%Y-%m-%d}: HKO {h_now}, GFS {g_now} ({gfs_run(asof) if g_now is not None else "none"}), GFS sunshine {s_now} W/m², GFS over land {l_now}; live ({live}): {latest:.1f}°C")
    for r in days:
        print(f"    outlook {r['d']} (+{r['lead']}): HKO {r['hko']:.0f}, corrected {r['p']}, chance {r['c']:.0%}, alert at {r['alert_at']}, "
              f"test MAE {r['mae']:.2f}, caught {r['hits']}, missed {r['misses']}, false alarms {r['false_alarms']}")
    p_hot = float(chance(latest, mg_now[live]))
    hot = (t_test >= HOT).values
    brier_clim = float(np.mean((hot.mean() - hot) ** 2))
    c_best = chance(p_test[best], margins[best])  # the report describes the model chosen on validation
    brier_best = float(np.mean((c_best - hot) ** 2))
    c_test = chance(p_test[live], margins[live])  # forecast.js describes the model that made today's forecast
    brier = float(np.mean((c_test - hot) ** 2))
    print(f"  chance of a very hot day ({live}, margin from validation: bias {margins[live][0]:+.2f}, spread {margins[live][1]:.2f} °C): "
          f"test Brier {brier:.3f}, skill {1 - brier / brier_clim:+.2f} vs always saying {hot.mean():.0%}")
    night = hot_nights(val, test, asof) if lines else None
    # Districts are fitted and scored on the history of the model chosen on validation (best), not tonight's live one:
    # otherwise a night without GFS (the 03:17 HKT runs, before GFS is published) refits every district on HKO alone
    # (README 7.16). Tonight's value (latest) is still the live model's; without GFS the district falls back to its
    # line from the headquarters forecast alone.
    dist = districts(p_val[best], p_test[best], latest, levels[best], hq_obs, asof, pe)
    rb = res_test[live]  # metrics and replay describe the model that made today's forecast
    out = dict(asof=str(asof.date()), target=str(target.date()), pred=round(latest, 1), obs_to=str(last.date()),
               hko_issued=issued, outlook=days,
               alert_at=lv_now[live], very_hot_at=HOT, alert=latest >= lv_now[live], model=live, params=params[core],
               trained_to=str(trained_to.date()) if trained_to is not None else None, test_alert_at=levels[live],
               ours=round(ours, 1) if asof == last else None, hko_forecast=h_now, gfs_forecast=g_now, gfs_sun=s_now, gfs_land=l_now, gfs_run=gfs_run(asof) if g_now is not None else None, core=core,
               weights=({**{c: round(float(w), 4) for c, w in zip(lines_now[live][1], lines_now[live][0].coef_)},
                         "intercept": round(float(lines_now[live][0].intercept_), 3)} if live in lines_now else None),
               miss_cost=MISS_COST, chance_very_hot=round(p_hot, 2), hot_night=night, districts=dist,
               chance_brier=round(brier, 3), chance_skill=round(1 - brier / brier_clim, 3),
               test_from=str(test.date()), test_to=str(t_test.index[-1].date()),
               persistence_mae=round(res_test["persistence"]["mae"], 3),
               **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in rb.items() if k != "alert_at"},
               replay=[dict(d=str((i + pd.Timedelta(days=1)).date()), p=round(float(p_test[live][i]), 1), a=round(float(t_test[i]), 1),
                            c=round(float(c), 2), al=int(p_test[live][i] >= levels[live]))  # al from the unrounded forecast
                       for i, c in zip(t_test.index, c_test)])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("// Generated by pipeline.py. Do not edit by hand.\nwindow.FORECAST = " + json.dumps(out) + ";\n")
    report.write(REPORT, report.build(t_test, p_test, best, res_test, res_def, tuning, params, spread, dict(core=core,
        hot=HOT, n_vars=df.shape[1], chance=[round(float(c), 3) for c in c_best], brier=brier_best, brier_clim=brier_clim,
        margin=margins[best], alert_at=levels[best], levels=levels, miss_cost=MISS_COST, live=live, night=night, districts=dist, land="gland" in lines.get("hko_gfs_sun", (None, []))[1], test_from=out["test_from"], test_to=out["test_to"],
        train=f"{df.index[0]:%b %Y} to {val - pd.Timedelta(days=1):%Y}", val=f"{val:%Y} to {test - pd.Timedelta(days=1):%Y}")))
    print(f"wrote {REPORT}")
    print(f"forecast for {out['target']}: {out['pred']}°C, chance of {HOT:.0f}°C or more {p_hot:.0%} (alert {'ON' if out['alert'] else 'off'}). model: {live}. wrote {OUT}")


if __name__ == "__main__":
    main()
