"""Hylas: predict tomorrow's max temperature (HKO) and flag very hot days.
Put the HKO daily CSVs from data.gov.hk in data/raw/, then run: python pipeline.py"""
import json, re
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).parent
RAW, OUT = HERE / "data" / "raw", HERE / "demo" / "forecast.js"
HOT, ALERT_AT, TEST_DAYS = 33.0, 32.0, 730  # very-hot threshold, alert trigger, test window
# Column is chosen by keywords in the file name (letters only, lowercase). Edit if yours differ.
RULES = [("tmax", ["maxt", "maximum"]), ("tmin", ["mint", "minimum"]),
         ("humi", ["humid", "rhum"]), ("cloud", ["cloud", "cld"]), ("pres", ["pres"]),
         ("solar", ["solar"]), ("sun", ["sunshine"]), ("wind", ["wind"]),
         ("rain", ["rain"]), ("tmean", ["temp"])]
EXCLUDE = ["heat", "uv", "dew", "wet", "sea", "grass", "spatial", "direction", "prevailing"]


def read_csv(path):
    """Read HKO rows 'year,month,day,value,completeness'; skips headers/footers."""
    rows = []
    for line in open(path, encoding="utf-8-sig", errors="ignore"):
        m = re.match(r"\s*(\d{4}),(\d{1,2}),(\d{1,2}),([^,]*)", line.replace('"', ""))
        if m:
            y, mo, d, v = m.groups()
            v = v.strip().lower()
            rows.append((int(y), int(mo), int(d), 0.0 if v.startswith("trace") else pd.to_numeric(v, errors="coerce")))
    t = pd.DataFrame(rows, columns=["year", "month", "day", "v"])
    return pd.Series(t.v.values, index=pd.to_datetime(t[["year", "month", "day"]], errors="coerce")).dropna(axis=0, how="all")


def load():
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
    df = df[df.index.notna()].asfreq("D").interpolate(limit=3)  # fill gaps up to 3 days
    first = {c: df[c].first_valid_index() for c in df}
    print("first date per variable:", {c: str(d.date()) for c, d in first.items()})
    return df.loc[max(first.values()):]  # keep only the period where every variable exists


def climatology(tmax):
    m = tmax.groupby(tmax.index.dayofyear).mean().reindex(range(1, 367)).interpolate(limit_direction="both")
    ext = pd.concat([m.iloc[-15:], m, m.iloc[:15]])
    return ext.rolling(31, center=True).mean().iloc[15:-15]  # smooth seasonal average per day of year


def features(df, clim):
    X = pd.DataFrame(index=df.index)
    for c in df:
        for k in (0, 1, 2):
            X[f"{c}_{k}"] = df[c].shift(k)
    if "pres" in df:
        X["dpres"] = df.pres - df.pres.shift(1)  # falling pressure often precedes weather change
    doy = df.index.dayofyear
    X["sin"], X["cos"] = np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)
    X["anom0"] = df.tmax.values - clim.reindex(doy).values
    return X


def main():
    df = load()
    last, cut = df.index[-1], df.index[-1] - pd.Timedelta(days=TEST_DAYS)
    clim = climatology(df.tmax[:cut])  # climatology from training years only (no leakage)
    X = features(df, clim)
    base = pd.Series(clim.reindex((df.index + pd.Timedelta(days=1)).dayofyear).values, index=df.index)
    truth = df.tmax.shift(-1)
    y = truth - base  # model predicts the anomaly vs the seasonal average
    ok = y.notna()
    tr, te = ok & (df.index < cut), ok & (df.index >= cut)
    models = {"ridge": make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=10)),
              "boost": HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05)}
    preds = {"persistence": df.tmax[te]}  # baseline: tomorrow = today

    def score(p):
        t = truth[te]
        alert, hot = p >= ALERT_AT, t >= HOT
        return dict(mae=mean_absolute_error(t, p), recall=(alert & hot).sum() / max(hot.sum(), 1),
                    false=(alert & ~hot).sum() / max(alert.sum(), 1), hot_days=int(hot.sum()))
    for n, m in models.items():
        m.fit(X[tr], y[tr])
        preds[n] = base[te] + m.predict(X[te])
    res = {n: score(p) for n, p in preds.items()}
    print(pd.DataFrame(res).T.round(3))
    best = min(models, key=lambda n: res[n]["mae"])
    for a in (31, 31.5, 32, 32.5, 33):
        r = (preds[best] >= a) & (truth[te] >= HOT)
        print(f"alert at {a}: recall {r.sum() / max((truth[te] >= HOT).sum(), 1):.2f}, "
              f"false alarms {((preds[best] >= a) & (truth[te] < HOT)).sum() / max((preds[best] >= a).sum(), 1):.2f}")
    latest = float(base.iloc[-1] + models[best].predict(X.iloc[[-1]])[0])
    out = dict(asof=str(last.date()), target=str((last + pd.Timedelta(days=1)).date()), pred=round(latest, 1),
               alert_at=ALERT_AT, model=best, **{k: round(float(v), 3) for k, v in res[best].items()},
               replay=[dict(d=str((i + pd.Timedelta(days=1)).date()), p=round(float(preds[best][i]), 1), a=round(float(truth[i]), 1))
                       for i in preds[best].index])
    OUT.write_text("window.FORECAST = " + json.dumps(out) + ";")
    print(f"best model: {best}. wrote {OUT}")


if __name__ == "__main__":
    main()
