"""Hylas: predict tomorrow's max temperature (HKO) and flag very hot days.
Put the HKO daily CSVs in data/raw/ (they are on the repo's DATA-1.0--initial branch), then run: python pipeline.py

Split is by calendar year, never random:
  train       first common date .. VAL_START - 1 day   (fit models, seasonal average)
  validation  VAL_START .. TEST_START - 1 day          (pick the model)
  test        TEST_START .. last date                  (reported once, after refitting on train + validation)
The forecast written to demo/forecast.js uses the chosen model refitted on all data."""
import json, re
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).parent
RAW, OUT = HERE / "data" / "raw", HERE / "demo" / "forecast.js"
HOT, ALERT_AT = 33.0, 32.0             # very-hot-day threshold (HKO climatological definition), alert trigger
VAL_START, TEST_START = "2021-01-01", "2024-01-01"  # train < 2021, validate 2021-2023, test 2024 onwards
LAGS = (0, 1, 2)                       # today, yesterday, the day before
FILL_DAYS = 3                          # carry a value forward over gaps of up to this many days
SEED = 0
# Column is chosen by keywords in the file name (letters only, lowercase), checked in order.
# HKO file codes: MAXT max temp, MSLP mean pressure, RF rainfall, RH humidity, CLD cloud,
# GSR global solar radiation, SUN sunshine, WSPD wind speed. Edit if your files differ.
RULES = [("tmax", ["maxt", "maximum"]), ("tmin", ["mint", "minimum"]),
         ("humi", ["humid", "rhum", "hkorh"]), ("cloud", ["cloud", "cld"]), ("pres", ["pres", "mslp"]),
         ("solar", ["solar", "gsr"]), ("sun", ["sunshine", "kpsun"]), ("wind", ["wind", "wspd"]),
         ("rain", ["rain", "hkorf"]), ("tmean", ["temp"])]
EXCLUDE = ["heat", "uv", "dew", "wet", "sea", "grass", "spatial", "direction", "prevailing", "pdir"]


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
    df = pd.DataFrame({c: pd.concat(s)[lambda x: ~x.index.duplicated(keep="last")].sort_index() for c, s in parts.items()})
    df = df[df.index.notna()].asfreq("D")
    first = {c: df[c].first_valid_index() for c in df}
    print("first date per variable:", {c: str(d.date()) for c, d in first.items()})
    return df.loc[max(first.values()):]  # keep only the period where every variable exists


def climatology(tmax):
    """Smoothed average max temperature per day of year (1..366), from the series given."""
    m = tmax.groupby(tmax.index.dayofyear).mean().reindex(range(1, 367)).interpolate(limit_direction="both")
    ext = pd.concat([m.iloc[-15:], m, m.iloc[:15]])
    return ext.rolling(31, center=True).mean().iloc[15:-15]


def features(obs, clim):
    """Features known at the end of day t. obs is already gap-filled forward only (no future values)."""
    X = pd.DataFrame(index=obs.index)
    for c in obs:
        for k in LAGS:
            X[f"{c}_{k}"] = obs[c].shift(k)
    if "pres" in obs:
        X["dpres"] = obs.pres - obs.pres.shift(1)  # falling pressure often precedes weather change
    doy = obs.index.dayofyear
    X["sin"], X["cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    anom = obs.tmax - clim.reindex(doy).values
    X["anom0"], X["anom7"] = anom, anom.rolling(7).mean()  # today's and last week's departure from normal
    return X


def make_models():
    return {"ridge": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=10)),
            "boost": HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, random_state=SEED)}


def design(df, fit_end):
    """Features, seasonal baseline and target, with the seasonal average taken from data before fit_end only."""
    clim = climatology(df.tmax[df.index < fit_end].dropna())
    obs = df.ffill(limit=FILL_DAYS)
    X = features(obs, clim)
    base = pd.Series(clim.reindex((df.index + pd.Timedelta(days=1)).dayofyear).values, index=df.index)
    truth = df.tmax.shift(-1)  # observed max tomorrow (NaN if missing, so never filled)
    return X, base, truth


def run(df, fit_end, eval_end=None):
    """Fit on days before fit_end, predict days from fit_end up to eval_end. Returns truth and predictions."""
    X, base, truth = design(df, fit_end)
    y, ok = truth - base, truth.notna()
    tr = ok & (df.index < fit_end)
    ev = ok & (df.index >= fit_end) & (df.index < (eval_end or df.index[-1] + pd.Timedelta(days=1)))
    preds = {"persistence": df.tmax.ffill()[ev]}  # baseline: tomorrow = today
    for n, m in make_models().items():
        m.fit(X[tr], y[tr])
        preds[n] = base[ev] + m.predict(X[ev])
    print(f"  fit {df.index[tr][0].date()} .. {df.index[tr][-1].date()} ({tr.sum()} days), "
          f"evaluate {df.index[ev][0].date()} .. {df.index[ev][-1].date()} ({ev.sum()} days)")
    return truth[ev], preds


def score(t, p, ref_mae=None, alert_at=ALERT_AT):
    alert, hot = p >= alert_at, t >= HOT
    a, b, c, d = (int(x.sum()) for x in (alert & hot, alert & ~hot, ~alert & hot, ~alert & ~hot))
    summer = t.index.month.isin(range(5, 11)) | (t.index + pd.Timedelta(days=1)).month.isin(range(5, 11))
    mae = float((t - p).abs().mean())
    return dict(mae=mae, rmse=float(np.sqrt(((t - p) ** 2).mean())),
                skill=(1 - mae / ref_mae) if ref_mae else 0.0,
                mae_may_oct=float((t - p)[summer].abs().mean()),
                recall=a / max(a + c, 1), false=b / max(a + b, 1), csi=a / max(a + b + c, 1),
                hits=a, false_alarms=b, misses=c, correct_neg=d, hot_days=a + c)


def table(t, preds):
    ref = float((t - preds["persistence"]).abs().mean())
    res = {n: score(t, p, ref) for n, p in preds.items()}
    print(pd.DataFrame(res).T.round(3).to_string())
    return res


def main():
    np.random.seed(SEED)
    df = load()
    val, test = pd.Timestamp(VAL_START), pd.Timestamp(TEST_START)
    print(f"\n1) Model selection: train before {VAL_START}, validate {VAL_START} .. {test - pd.Timedelta(days=1):%Y-%m-%d}")
    t_val, p_val = run(df, val, test)
    res_val = table(t_val, p_val)
    best = min(make_models(), key=lambda n: res_val[n]["mae"])
    print(f"chosen on validation MAE: {best}")

    print(f"\n2) Test (reported once): refit on everything before {TEST_START}, test on {TEST_START} onwards")
    t_test, p_test = run(df, test)
    res_test = table(t_test, p_test)
    print(f"\nalert threshold sweep for {best} on the TEST years (for information; ALERT_AT stays {ALERT_AT}):")
    for a in (31, 31.5, 32, 32.5, 33):
        r = score(t_test, p_test[best], alert_at=a)
        print(f"  alert at {a}: recall {r['recall']:.2f}, false alarm ratio {r['false']:.2f}, "
              f"hits {r['hits']}, false alarms {r['false_alarms']}, misses {r['misses']}")

    print("\n3) Forecast: refit on all data")
    last = df.index[-1]
    X, base, truth = design(df, last + pd.Timedelta(days=1))
    ok = truth.notna()
    model = make_models()[best].fit(X[ok], (truth - base)[ok])
    latest = float(base.iloc[-1] + model.predict(X.iloc[[-1]])[0])
    rb = res_test[best]
    out = dict(asof=str(last.date()), target=str((last + pd.Timedelta(days=1)).date()), pred=round(latest, 1),
               alert_at=ALERT_AT, very_hot_at=HOT, alert=latest >= ALERT_AT, model=best,
               test_from=str(test.date()), test_to=str(t_test.index[-1].date()),
               persistence_mae=round(res_test["persistence"]["mae"], 3),
               **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in rb.items()},
               replay=[dict(d=str((i + pd.Timedelta(days=1)).date()), p=round(float(p_test[best][i]), 1), a=round(float(t_test[i]), 1))
                       for i in t_test.index])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("// Generated by pipeline.py. Do not edit by hand.\nwindow.FORECAST = " + json.dumps(out) + ";\n")
    print(f"forecast for {out['target']}: {out['pred']}°C (alert {'ON' if out['alert'] else 'off'}). model: {best}. wrote {OUT}")


if __name__ == "__main__":
    main()
