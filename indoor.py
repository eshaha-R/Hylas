"""Hylas indoor model: hour-by-hour temperature inside one flat (README Part A, Section 7.14).
Run: python indoor.py            (evaluation on simulated homes driven by real HKO weather; prints a table)

Why not plain machine learning: there are no indoor readings yet. So this is a small physics ("grey box") model
whose few numbers start from the home details the family enters (floor, window direction, cooling), and are then
refitted for each home from its own sensor readings once a sensor is installed.

Each hour:
    T_in[t+1] = T_in[t] + a * (T_out[t] - T_in[t]) + w * sun_on_windows[t] + r * sun_on_roof[t] + g
    then, while the AC is on, T_in is capped at its setting.
  a  how fast the flat follows the outdoor air (1 / hours; concrete flats are slow, about 0.08 to 0.15)
  w  heating from sun on the window side (°C per hour per kW/m2 on that wall)
  r  heating from sun on the roof (top floor only)
  g  heat from people and appliances (°C per hour)

Inputs that need no indoor data:
  - outdoor hourly temperature: from the daily maximum and minimum (lowest at 06:00, highest at 14:00);
  - sun on each wall and on the roof: from HKO's daily global solar radiation at King's Park, spread over the day
    by the sun's position over Hong Kong, split into direct and diffuse light.

All starting values (PRIOR, FLOOR_SUN, AC) are assumptions to be replaced by sensor data. With them, on a sunny
33 °C August day (King's Park sun 22 MJ/m2), a top-floor west-facing flat without AC peaks at about 33.7 °C in the
evening and a low-floor north-facing one at about 32.3 °C. [unverified: real Hong Kong flats may differ by much more;
check against published indoor measurements and the first sensor readings]"""
import sys
from pathlib import Path
import numpy as np, pandas as pd

HERE = Path(__file__).parent
RAW = HERE / "data" / "raw"
LAT, LON, TZ_MERIDIAN = 22.30, 114.17, 120.0      # Hong Kong; clocks run on UTC+8
FACING = {"n": 0.0, "e": 90.0, "s": 180.0, "w": 270.0}
INDOOR_HOT = 32.0                                  # same "very hot indoors" level as the app (README B.4, provisional)
PRIOR = {"a": 0.10, "w": 0.30, "r": 0.22, "g": 0.06}
FLOOR_SUN = {"low": 0.55, "mid": 0.8, "high": 1.0, "top": 1.0}   # neighbouring blocks shade lower floors
AC = {"yes": (13, 24, 27.0), "rare": (19, 23, 28.5), "fan": None, "no": None, "": None}  # (from hour, to hour, setting °C)


# ---------- sun and outdoor air ----------
def sun_position(day_of_year, hours):
    """Sun elevation and azimuth (degrees, azimuth clockwise from north) at local clock time `hours` (+0.5 = mid-hour)."""
    d = np.radians(360 / 365 * (day_of_year - 81))
    eot = 9.87 * np.sin(2 * d) - 7.53 * np.cos(d) - 1.5 * np.sin(d)          # equation of time, minutes
    solar = hours + (4 * (LON - TZ_MERIDIAN) + eot) / 60
    h = np.radians(15 * (solar - 12))
    dec = np.radians(23.44) * np.sin(np.radians(360 / 365 * (284 + day_of_year)))
    lat = np.radians(LAT)
    sin_el = np.sin(lat) * np.sin(dec) + np.cos(lat) * np.cos(dec) * np.cos(h)
    el = np.arcsin(np.clip(sin_el, -1, 1))
    az = np.degrees(np.arctan2(np.sin(h), np.cos(h) * np.sin(lat) - np.tan(dec) * np.cos(lat))) + 180
    return np.degrees(el), az


def sun_on_surfaces(day_of_year, gsr_mj):
    """Hourly sun (kW/m2) on a roof and on walls facing N, E, S, W, from the day's global solar radiation (MJ/m2)."""
    hrs = np.arange(24) + 0.5
    el, az = sun_position(day_of_year, hrs)
    s = np.clip(np.sin(np.radians(el)), 0, None)
    i0 = 1.367 * (1 + 0.033 * np.cos(np.radians(360 * day_of_year / 365)))  # kW/m2 above the atmosphere
    h0 = (i0 * s).sum() * 3.6                                                  # MJ/m2 per day above the atmosphere
    kt = np.clip(gsr_mj / h0 if h0 > 0 else 0, 0, 0.8)                         # how clear the day was
    kd = np.clip(1.39 - 4.03 * kt + 5.53 * kt ** 2 - 3.11 * kt ** 3, 0.15, 1)  # diffuse share (Collares-Pereira and Rabl)
    glob = gsr_mj / 3.6 * s / s.sum() if s.sum() > 0 else np.zeros(24)        # kW/m2 each hour on flat ground
    diff = kd * glob
    beam = np.where(s > 0.05, (glob - diff) / np.maximum(s, 0.05), 0)          # direct sun, kW/m2 facing the sun
    out = {"roof": glob}
    for k, f in FACING.items():
        cos_i = np.cos(np.radians(el)) * np.cos(np.radians(az - f))
        out[k] = beam * np.clip(cos_i, 0, None) + 0.5 * diff + 0.1 * glob   # direct + sky + ground reflection
    return out


def outdoor_hours(tmax, tmin, tmin_next):
    """Hourly outdoor temperature: lowest at 06:00, highest at 14:00, then falling towards the next morning."""
    h = np.arange(24)
    up = tmin + (tmax - tmin) * (1 - np.cos(np.pi * (h - 6) / 8)) / 2
    down = tmin_next + (tmax - tmin_next) * (1 + np.cos(np.pi * (h - 14) / 16)) / 2
    early = tmin + 0.12 * (tmax - tmin) * (6 - h) / 6                     # midnight to 06:00: still cooling to the minimum
    return np.where(h < 6, early, np.where(h <= 14, up, down))


# ---------- the home ----------
def params_for(profile):
    """Starting numbers for a home from the family's answers (floor, facing, ac). Missing answers use middle values."""
    fl = FLOOR_SUN.get(profile.get("floor") or "mid", 0.8)
    return {"a": PRIOR["a"], "w": PRIOR["w"] * fl, "r": PRIOR["r"] if profile.get("floor") == "top" else 0.0,
            "g": PRIOR["g"]}


def window_sun(sun, facing):
    """Sun on the window side; unknown or mixed directions use the average of east and west."""
    return sun[facing] if facing in FACING else (sun["e"] + sun["w"]) / 2


def simulate(p, t_out, win, roof, ac=None, t0=None):
    """Run the model hour by hour. Arrays can be (hours,) or (hours, homes); p values scalars or (homes,)."""
    t = np.empty_like(t_out)
    cur = t_out[0] + 1.0 if t0 is None else t0
    for i in range(len(t_out)):
        if ac is not None and ac[i % 24] is not None:
            cur = np.minimum(cur, ac[i % 24])
        t[i] = cur
        a = p["a"] + (p.get("v", 0) if (i % 24 >= 20 or i % 24 < 7) else 0)   # v: windows opened at night (test only)
        cur = cur + a * (t_out[i] - cur) + p["w"] * win[i] + p["r"] * roof[i] + p["g"]
    return t


def ac_hours(kind):
    a = AC.get(kind or "")
    return None if a is None else [a[2] if a[0] <= h < a[1] else None for h in range(24)]


def fit(t_in, t_out, win, roof, prior, strength=24.0, top=False, ac=None):
    """Refit a, w, r, g from a home's hourly readings, pulled towards `prior` (strength = hours of evidence the prior
    is worth). Left out: hours when the AC may be holding the room (its hours, when the room is near its setting)
    and hours when the room cooled fast (AC switched on, windows opened)."""
    dy = np.diff(t_in)
    X = np.column_stack([t_out[:-1] - t_in[:-1], win[:-1], roof[:-1] if top else np.zeros(len(dy)), np.ones(len(dy))])
    keep = dy > -0.6
    if ac is not None:
        hour = np.arange(len(dy)) % 24
        for hh in range(24):
            nxt = (hh + 1) % 24
            for lim, sel in ((ac[hh], hour == hh), (ac[nxt], hour == hh)):
                if lim is not None:
                    near = np.r_[t_in[1:]] <= lim + 0.5
                    keep &= ~(sel & (near | (t_in[:-1] <= lim + 0.5)))
    X, y = X[keep], dy[keep]
    th0 = np.array([prior["a"], prior["w"], prior["r"], prior["g"]])
    scale = np.array([1.0, 1.0, 1.0, 1.0])
    lam = strength * np.diag(scale)
    if not top:
        lam[2, 2] = 1e6                                   # no roof term below the top floor
    th = np.linalg.solve(X.T @ X + lam, X.T @ y + lam @ th0)
    th[0] = np.clip(th[0], 0.01, 0.6)
    return dict(zip("awrg", th))


# ---------- evaluation on simulated homes ----------
def load_weather():
    def read(name):
        df = pd.read_csv(RAW / name, skiprows=2, encoding="utf-8-sig", on_bad_lines="skip")
        df.columns = ["y", "m", "d", "v", "c"][: len(df.columns)]
        df = df[pd.to_numeric(df["y"], errors="coerce").notna()]
        idx = pd.to_datetime(dict(year=df.y.astype(int), month=df.m.astype(int), day=df.d.astype(int)), errors="coerce")
        return pd.Series(pd.to_numeric(df["v"], errors="coerce").values, index=idx).dropna()
    w = pd.DataFrame({"tmax": read("CLMMAXT_HKO_.csv"), "gsr": read("daily_KP_GSR_ALL.csv"),
                      "cloud": read("daily_HKO_CLD_ALL.csv")}).dropna()
    # The daily minimum is not in data/raw: approximate it from cloud (clear days have a wider range).
    w["tmin"] = w.tmax - (2.5 + 4.5 * (1 - w.cloud / 100))
    return w


def evaluate(n_homes=300, seed=0, years=(2019, 2023), hard=False):
    """hard=True: the simulated homes also open windows at night, something the model does not contain."""
    rng = np.random.default_rng(seed)
    w = load_weather()
    w = w[(w.index.year >= years[0]) & (w.index.year <= years[1]) & (w.index.month >= 5) & (w.index.month <= 10)]
    gsr_month = w.gsr.groupby(w.index.month).mean()
    floors, facings, acs = list(FLOOR_SUN), ["n", "e", "s", "w", "x"], ["yes", "rare", "fan", "no"]
    homes = [{"floor": rng.choice(floors), "facing": rng.choice(facings), "ac": rng.choice(acs, p=[.35, .3, .2, .15])}
             for _ in range(n_homes)]
    # Each simulated home's true numbers differ from the starting values (about ±35%), and the readings carry
    # sensor noise and slow unexplained drift: the model never matches a home exactly.
    truth = []
    for h in homes:
        p = params_for(h)
        tp = {k: v * float(np.exp(rng.normal(0, 0.35))) for k, v in p.items()}
        if hard and rng.random() < 0.6:
            tp["v"] = float(rng.uniform(0.05, 0.25))
        truth.append(tp)
    true_face = [h["facing"] if h["facing"] in FACING else rng.choice(list(FACING)) for h in homes]

    days = []
    for season in sorted(set(w.index.year)):
        s = w[w.index.year == season]
        for i in range(len(s) - 1):
            r, nx = s.iloc[i], s.iloc[i + 1]
            doy = s.index[i].dayofyear
            days.append((s.index[i], outdoor_hours(r.tmax, r.tmin, nx.tmin), sun_on_surfaces(doy, r.gsr),
                         sun_on_surfaces(doy, gsr_month[s.index[i].month]), r.tmax))
    # Simulate each home through every summer (true numbers, true window side, noise).
    T = len(days) * 24
    t_out = np.concatenate([d[1] for d in days])
    results = {k: [] for k in ["outdoor", "generic", "profile", "fit3", "fit7", "fit14", "fit30"]}
    hot_hits = {k: [0, 0, 0] for k in results}             # caught, missed, false alarm (indoor very hot days)
    for j, h in enumerate(homes):
        win_true = np.concatenate([d[2][true_face[j]] for d in days])
        roof = np.concatenate([d[2]["roof"] for d in days])
        ac = ac_hours(h["ac"])
        drift = np.zeros(T)
        e = rng.normal(0, 0.08, T)
        for i in range(1, T):
            drift[i] = 0.97 * drift[i - 1] + e[i]
        clean = simulate(truth[j], t_out, win_true, roof, ac)
        real = clean + drift
        seen = real + rng.normal(0, 0.15, T)                 # what a sensor would report
        # Forecast each day from 31 days into each summer, with a next-day outdoor forecast error like the live
        # model's (about 1.1 °C spread) and the month's average sunshine instead of the day's.
        prior = params_for(h)
        generic = params_for({})                          # middle floor, no roof term
        win_generic = np.concatenate([window_sun(d[3], "x") for d in days])
        win_guess = np.concatenate([window_sun(d[3], h["facing"]) for d in days])   # forecast: average sun, stated side
        roof_guess = np.concatenate([d[3]["roof"] for d in days])
        win_fit = np.concatenate([window_sun(d[2], h["facing"]) for d in days])       # past days: measured sun
        start = 31
        fits = {}
        for k in (3, 7, 14, 30):
            sl = slice((start - k) * 24, start * 24)
            fits[k] = fit(seen[sl], t_out[sl], win_fit[sl], roof[sl], prior, top=h["floor"] == "top", ac=ac)
        for di in range(start, len(days), 3):
            sl = slice(di * 24, di * 24 + 24)
            err = rng.normal(0, 1.1)
            fo = t_out[sl] + err
            t0 = seen[di * 24 - 1]                            # last sensor reading (homes with a sensor)
            truth_day = real[sl]
            # Without a sensor the starting temperature is unknown: run the model through the previous 3 days
            # (observed outdoor air, average sun) and continue into tomorrow.
            back = slice((di - 3) * 24, di * 24)
            def nosensor(p, wins, roofs, acs):
                x = np.r_[t_out[back], fo]
                return simulate(p, x, np.r_[wins[back], wins[sl]], np.r_[roofs[back], roofs[sl]], acs)[-24:]
            preds = {"outdoor": fo,
                     "generic": nosensor(generic, win_generic, roof_guess, None),   # r = 0 in generic
                     "profile": nosensor(prior, win_guess, roof_guess, ac)}
            for k in (3, 7, 14, 30):
                preds["fit%d" % k] = simulate(fits[k], fo, win_guess[sl], roof_guess[sl], ac, t0)
            for k, p in preds.items():
                results[k].append((np.abs(p - truth_day).mean(), p.max() - truth_day.max()))
                hot, al = truth_day.max() >= INDOOR_HOT, p.max() >= INDOOR_HOT - 0.5   # alert half a degree early
                if hot: hot_hits[k][0 if al else 1] += 1
                elif al: hot_hits[k][2] += 1
    rows = []
    for k, v in results.items():
        v = np.array(v)
        c, m, f = hot_hits[k]
        rows.append({"model": k, "hourly MAE": v[:, 0].mean(), "daily max MAE": np.abs(v[:, 1]).mean(),
                     "daily max bias": v[:, 1].mean(), "very hot caught": c / max(c + m, 1),
                     "share of alerts false": f / max(c + f, 1)})
    return pd.DataFrame(rows), homes


LABEL = {"outdoor": "Outdoor forecast only (no indoor model)", "generic": "Indoor model, home details not asked",
         "profile": "Indoor model, home details from the family", "fit3": "+ 3 days of sensor readings",
         "fit7": "+ 7 days of sensor readings", "fit14": "+ 14 days of sensor readings", "fit30": "+ 30 days of sensor readings"}

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    for hard in (False, True):
        df, _ = evaluate(n, hard=hard)
        df["model"] = df.model.map(LABEL)
        print("\nSimulated homes " + ("that also open windows at night (not in the model)" if hard else "that follow the model's form"))
        with pd.option_context("display.width", 160, "display.float_format", "{:.2f}".format):
            print(df.to_string(index=False))
