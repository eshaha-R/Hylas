# Hylas heat alert (minimal)

Predicts tomorrow's maximum temperature in Hong Kong from Hong Kong Observatory (HKO) daily data and flags very hot days (maximum temperature of 33°C or more) so that older people and the people who care for them can be warned in advance.

This repository is the forecasting core of **Hylas HomeHeat**. It is a prototype, not an operational warning service.

The README has two parts, matching the two branches the team works on:

| Part | Covers | Branch |
|---|---|---|
| [Part A: AI forecasting](#part-a-ai-forecasting) | Data, `pipeline.py`, model, evaluation, `forecast.js` | `ai` |
| [Part B: Family app (UI)](#part-b-family-app-ui) | The page families and older people use: heat alerts, check-ins, escalation | `ui` |

Merge each branch into `main` through a pull request when it works.

---

# Part A: AI forecasting

---

## Contents

1. [Project context](#1-project-context)
2. [Repository structure](#2-repository-structure)
3. [Quick start](#3-quick-start)
4. [Data](#4-data)
5. [Pipeline, step by step](#5-pipeline-step-by-step)
6. [Target and features](#6-target-and-features)
7. [Models and evaluation](#7-models-and-evaluation)
8. [Alert logic](#8-alert-logic)
9. [Output: `forecast.js`](#9-output-forecastjs)
10. [Demo page](#10-demo-page)
11. [Known limits](#11-known-limits)
12. [Known inconsistencies in this repository](#12-known-inconsistencies-in-this-repository)
13. [Open questions to resolve in the code](#13-open-questions-to-resolve-in-the-code)
14. [Roadmap](#14-roadmap)
15. [Guidance for AI coding assistants](#15-guidance-for-ai-coding-assistants)
16. [Glossary](#16-glossary)
17. [References](#17-references)

---

## 1. Project context

**Product.** Hylas HomeHeat is a home heat-risk forecasting service for older people. The plan is to sell it business-to-business-to-consumer (B2B2C) through telecare and personal alarm providers in Europe and Asia: the provider buys or licenses the service and passes alerts to the older person, their family or a responder. Hong Kong is the first test market because HKO publishes long, clean daily records.

**Programme.** Hylas is part of the HKUST x HKSTP ideation programme. Funding is released milestone by milestone. The mid-term review (Milestone 2) falls in January 2027 and needs a working MVP plus evidence of market traction, so the team has less than two months to get this from a script to something a provider or user can try.

**What this repository does today.** One script (`pipeline.py`) trains a next-day maximum temperature model on HKO data for a single location (the HKO headquarters series, plus King's Park for solar radiation), and writes the latest forecast into a JavaScript file that a static web page displays.

**What it does not do yet.** It does not forecast indoor temperature, does not personalise anything to a home or a person, does not run live, and does not send alerts. Those are on the [roadmap](#14-roadmap).

**Why it matters.** Older people are at higher risk in heat, and much of that risk is indoors at home, where an outdoor forecast underestimates exposure. The longer-term product value is turning an outdoor forecast into a per-home risk estimate with a response workflow. This repository is step one: a credible, evaluated outdoor forecast.

---

## 2. Repository structure

As committed at the time of writing:

```
Hylas/
├── README.md          this file
├── pipeline.py        data loading, feature building, training, evaluation, export
├── requirements.txt   Python dependencies
├── fetch_data.py      downloads HKO station files into data/stations/: district forecasts (7.16), hot nights (7.17), newest headquarters maximum (7.24), USE_STATIONS (4.2)
├── fetch_forecasts.py downloads HKO's past 9-day forecasts and today's station readings into data/forecasts/ (4.7); used by default when present
├── fetch_gfs.py       downloads NOAA GFS forecasts for tomorrow at HKO (maximum, sunshine, minimum, wind) and the maximum on a grid over Hong Kong into data/forecasts/ (4.8); used by default when present
├── indoor.py          indoor temperature of one flat from the outdoor forecast, sun and home details; `python indoor.py` tests it on simulated homes (7.14)
├── index.html         demo page (see Section 12 on its location)
└── Demo/              demo folder (capital D; see Section 12)
```

Written by `pipeline.py` and committed so the family app on `ui` can use it:

```
demo/forecast.js       latest forecast, test metrics and day-by-day replay of the test years
reports/model_report.html  charts of how well the model works on the test years (open in a browser)
reports/model-update-*.md  short summaries of each model update for the team
```

`report.py` builds that page; `pipeline.py` calls it.

Created locally and **not** committed (listed in `.gitignore`):

```
data/
├── raw/               HKO daily CSV files (copy them from the DATA-1.0--initial branch, see Quick start)
├── stations/          HKO station temperature files, from `python fetch_data.py` (4.2, 7.16, 7.17)
└── forecasts/         HKO's past forecasts and NOAA GFS forecasts, from `python fetch_forecasts.py` (4.7) and `python fetch_gfs.py` (4.8)
```

---

## 3. Quick start

### Local

1. Put the HKO daily CSV files listed in [Section 4](#4-data) in `data/raw/`. The team keeps a copy on the `DATA-1.0--initial` branch:
   ```
   git fetch origin DATA-1.0--initial
   mkdir -p data/raw
   for f in $(git ls-tree --name-only origin/DATA-1.0--initial | grep csv); do git show origin/DATA-1.0--initial:$f > data/raw/$f; done
   ```
   To refresh, download the "All Year" files from data.gov.hk (and "Current Year" files to top up recent months).
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
   Download HKO's past forecasts (about 30 minutes the first time; rerun it to add new days, which takes seconds). Without this file the pipeline still runs, on our model alone (7.11):
   ```
   python fetch_forecasts.py
   ```
   and NOAA's GFS forecasts (about 30 minutes the first time, seconds after that; without it the pipeline uses HKO's forecast alone, 7.13):
   ```
   python fetch_gfs.py
   ```
   and HKO's station temperature files (about 2 minutes; rerun about monthly). Without them the pipeline still runs, without district forecasts (7.16) and hot nights (7.17):
   ```
   python fetch_data.py
   ```
3. Run the pipeline:
   ```
   python pipeline.py
   ```
   It prints which file became which variable and the first date of each variable, picks a model on the validation years (2021 to 2023), reports it once on the test years (2024 onwards), and writes `demo/forecast.js` and `reports/model_report.html`. Runs in about 100 seconds on 4 cores, most of it the hyperparameter search and the network's 5 random starts.
4. Open the demo page in a browser (see [Section 12](#12-known-inconsistencies-in-this-repository) for which `index.html` and folder).

### Google Colab

```
!git clone https://github.com/eshaha-R/Hylas.git
%cd Hylas
!pip install -r requirements.txt
# upload the HKO CSVs into data/raw/ first
!python pipeline.py
```

Then download `demo/forecast.js` and commit it. Note the folder is `Hylas` with a capital H; the original README said `hylas`, which fails on Colab because Linux paths are case-sensitive.

The repository is private, so cloning on Colab needs a GitHub personal access token or a manual upload.

---

## 4. Data

### 4.1 Source

All inputs are HKO daily climate data published as open data on data.gov.hk (also served from HKO's own open data site). Files come in two flavours per variable:

| Flavour | Covers | Use |
|---|---|---|
| All Year | Full history up to the last update | Main training data |
| Current Year | The current calendar year | Tops up recent months not yet in the All Year file |

The daily files are updated about monthly, not daily. **[unverified: check the update frequency stated on each data.gov.hk dataset page]**

### 4.2 Variables used

Files on the `DATA-1.0--initial` branch, all ending 2026-10-31:

| Variable (column) | File | Station | Starts |
|---|---|---|---|
| Daily maximum temperature (`tmax`) | `CLMMAXT_HKO_.csv` | HKO headquarters | 1884. Also the forecast target (next day) |
| Mean pressure (`pres`) | `daily_HKO_MSLP_ALL.csv` | HKO headquarters | 1884. Also used for day-on-day pressure change |
| Total rainfall (`rain`) | `daily_HKO_RF_ALL.csv` | HKO headquarters | 1884 |
| Mean relative humidity (`humi`) | `daily_HKO_RH_ALL.csv` | HKO headquarters | 1947 |
| Mean wet-bulb temperature (`wet`) | `daily_HKO_WET_ALL.csv` | HKO headquarters | 1947 |
| Mean dew point (`dew`) | `daily_HKO_DEW_ALL.csv` | HKO headquarters | 1961 |
| Mean cloud amount (`cloud`) | `daily_HKO_CLD_ALL.csv` | HKO headquarters | 1949 |
| Bright sunshine (`sun`) | `daily_KP_SUN_ALL.csv` | King's Park | 1961 |
| Global solar radiation (`solar`) | `daily_KP_GSR_ALL.csv` | King's Park | 1978 |
| Mean wind speed (`wind`) | `daily_KP_WSPD_ALL.csv` | King's Park | 1992-07, so training starts 1992-07-01 |

From other stations, downloaded by `fetch_data.py` into `data/stations/` (HKO Open Data API) and read only when `USE_STATIONS = True` (off by default: tried in December 2026, see 7.10):

| Variable (column) | File | Station | Starts | Used as |
|---|---|---|---|---|
| Daily minimum temperature (`tmin`) | `CLMMINT_HKO_.csv` | HKO headquarters | 1884 | Today, yesterday, the day before, like the variables above |
| Daily maximum and minimum (`tmax_TKL`, `tmin_TKL`) | `CLMMAXT_TKL.csv`, `CLMMINT_TKL.csv` | Ta Kwu Ling (inland, north) | 1988-06 | Today's difference from HKO headquarters (`dtmax_TKL`, `dtmin_TKL`) |
| Daily maximum and minimum (`tmax_WGL`, `tmin_WGL`) | `CLMMAXT_WGL.csv`, `CLMMINT_WGL.csv` | Waglan Island (sea, south-east) | 1989-09 | Today's difference from HKO headquarters (`dtmax_WGL`, `dtmin_WGL`) |

`STATIONS` in `pipeline.py` lists the stations used as inputs. `fetch_data.py` also downloads 5 more stations' maximum and minimum (Sha Tin, Lau Fau Shan, Wong Chuk Hang, Tseung Kwan O, Cheung Chau) and the daily maximum of every district station (7.16); the HKO minimum is also the truth for hot nights (7.17), and the HKO maximum (`CLMMAXT_HKO.csv`) adds the days after `data/raw` ends to the retraining of tomorrow's forecast (7.24). These are not model inputs. Any minimum temperature file in `data/raw/` is replaced by the one in `data/stations/`, so `tmin` has one source. No daily mean temperature file yet; the code would pick one up as `tmean`.

### 4.3 Files deliberately ignored

Files for heat index, UV index, sea temperature, grass temperature and wind direction are skipped on purpose. Wind direction (`daily_KP_PDIR_ALL.csv`, on the data branch) was tried and did not lower validation error. Dew point and wet bulb were added in December 2026 because they lowered validation MAE from 1.388 to 1.370 °C on their own; both are measured on day $t$, so they are known at forecast time. If you add any other file, document why, and check that the variable is actually available at forecast time (see leakage rules in [Section 15](#15-guidance-for-ai-coding-assistants)).

### 4.4 How files are matched to variables

The pipeline maps each CSV to a variable by keywords in its file name (`RULES` and `EXCLUDE` in `pipeline.py`, matching both words like `rain` and HKO codes like `RF`, `RH`, `MSLP`, `GSR`, `WSPD`). An unrecognised file is printed as `IGNORED` and skipped. Always read that printout after adding or renaming files.

### 4.5 File format to expect

Checked against the files on `DATA-1.0--initial`: two title lines (Chinese, then English), a header `年/Year,月/Month,日/Day,數值/Value,數據完整性/data Completeness`, data rows, then footer remarks. The reader keeps any line starting `year,month,day,` and ignores the rest.

- Missing values are `***` and become NaN.
- Rainfall below 0.05 mm is `Trace` and becomes 0.
- The completeness flag is `C` (complete) or `#` (incomplete). `#` rows are kept; they are rare except for King's Park wind (about 800 days).
- Feature gaps of up to 3 days are filled forward (never from later days). Days with a missing observed maximum are never used as a target.

### 4.6 Variable start dates

Variables begin in different years. The training window starts when the **latest-starting** variable starts, so one short series shortens the whole training period. The script prints each variable's start date. If the window looks too short, the fix is usually to drop the late-starting variable, not to impute decades of it.

### 4.7 HKO's past forecasts (archive)

`python fetch_forecasts.py` downloads HKO's 9-day forecasts as issued from data.gov.hk's Historical Archive API (`api.data.gov.hk`, free, no key) into `data/forecasts/HKO_9DAY_FORECAST_ARCHIVE.csv` (not committed). Columns: `issue_time`, `forecast_date`, `max_temp`, `min_temp`, `max_rh`, `min_rh`, `psr`, `weather`; whole degrees, as HKO publishes them. One bulletin per day: the last one archived that day, so a forecast for tomorrow is one that was available the evening before.

Coverage: the old feed (`SeveralDaysWeatherForecast.xml`) from 2018-12-07 to 2021-04-13 (674 days archived, so some gaps), then the current feed (`SeveralDaysWeatherForecast_v2.xml`). Nothing earlier is archived, so the forecast cannot be used in the 1992 to 2020 training years; it is used as a second step fitted on the validation years (7.11). `pipeline.py` reads it when the file exists and `USE_HKO_FORECAST = True` (the default). Rerunning the script skips days already saved and takes about 4 minutes.

The archive only serves days up to yesterday (Hong Kong time). The script therefore also saves today's newest bulletin from HKO's live API (`data.weather.gov.hk`, `weather.php?dataType=fnd`) as `data/forecasts/HKO_9DAY_FORECAST_LATEST.csv`, with the same columns, replaced on every run. `pipeline.py` reads both files (`read_forecasts`). Run late in the afternoon: before HKO's 16:30 update, the live bulletin is the 11:30 one, slightly less accurate than the last-of-day bulletins the corrections were fitted on. Once that day is archived (next run), its last bulletin is used instead, because the pipeline keeps the latest bulletin of each day.

It also saves HKO's live readings of every station's maximum and minimum since midnight (`data.weather.gov.hk/weatherAPI/hko_data/regional-weather/latest_since_midnight_maxmin.csv`) as `data/forecasts/HKO_TODAY_MAXMIN.csv`, replaced on every run. The district forecasts use today's maximums from it (7.20), but only if the readings are from the day of HKO's newest bulletin and from 16:00 HKT on (`TODAY_FROM`), when the day's maximum has normally passed; otherwise they do without. There is no archive of this feed: past days come from the stations' daily files (`fetch_data.py`). If the feed cannot be read, the script says so and carries on.

Downloaded on 3 December 2026: 2,725 issue days from 2018-12-07, 24,525 rows. 2019 has gaps (181 of 365 days). Every day from 2020 to 2026-12-02 has a forecast for the next day except 10 in October and November 2026 (7 of them in the test period); the archive itself is missing those days. The bulletin kept is normally the 16:30 one; on about 1 day in 6 a later update (around 18:00, 19:00 or 23:20) is the last of the day and is used instead. Either way it is issued before the day being forecast.


### 4.8 NOAA GFS forecasts (archive)

`python fetch_gfs.py` downloads, for each day from 2021-01-01, the US weather service's global model (GFS, 0.25°) forecast for tomorrow at HKO headquarters, from NOAA's open archive on AWS (`noaa-gfs-bdp-pds`, public domain, no key). It reads the 00 UTC run (08:00 HKT, published around 12:00 HKT, before HKO's 16:30 bulletin), fetches only the fields below (byte ranges from the `.idx` inventory) and interpolates between the 4 surrounding grid points:

| Column | GFS field | Hours (HKT, tomorrow) | Used for |
|---|---|---|---|
| `gfs_tmax` | 2 m maximum temperature, °C | 08:00 to 20:00 | Tomorrow's maximum (7.13) |
| `gfs_sun` | Downward solar radiation at the surface (sunshine reaching the ground), mean of two 6-hour averages, W/m² | 08:00 to 20:00 | Tomorrow's maximum (7.15) |
| `gfs_tmin` | 2 m minimum temperature, °C | 02:00 to 14:00 | Tonight's minimum, hot nights (7.17) |
| `gfs_u`, `gfs_v` | 10 m wind towards the east and towards the north, m/s | 14:00 | District forecasts (7.20) |

Output: `data/forecasts/GFS_DAY1.csv` (`issue_date`, `forecast_date`, `gfs_tmax`, `gfs_sun`, `gfs_tmin`, `gfs_u`, `gfs_v`), not committed. About 30 to 50 minutes the first time; reruns add new days only. A file from the previous version (without the wind columns) is renamed `GFS_DAY1.csv.old` and fetched again in full; until then the pipeline runs without wind (the values in the other columns come out the same: checked on 14 December 2026, all 2,171 days).

The same run also writes `data/forecasts/GFS_DAY1_GRID.csv`: GFS's maximum (as `gfs_tmax`, hours 24 to 36) at the 16 grid points of the box 22.0 to 22.75 °N, 113.75 to 114.5 °E (`t_<lat>_<lon>`, °C), for the district forecasts (7.22) and, as the highest of its 7 land points (`gland`), the headquarters line (7.26). It costs no extra download (the whole field is read anyway). Days missing from either file are fetched for that file only, so an existing `GFS_DAY1.csv` is kept. Checked on 15 December 2026: 6 days fetched again matched a separate download exactly. `pipeline.py` reads it when the file exists and `USE_GFS = True` (the default). Files from the older version of the script (`GFS_DAY1_TMAX.csv`, maximum only) are still read for the maximum if the new file is missing, so the pipeline then runs as before, without sunshine. One day (2022-11-30) has a damaged file in the archive and is skipped; on such days the pipeline falls back to HKO alone.


**Before today's 00 UTC run is out** (it is published around 11:30 HKT, so a run in the night or morning comes before it), `fetch_gfs.py` also writes `data/forecasts/GFS_DAY1_EARLY.csv`: one row for today, with the columns of both files above, read from the newest earlier run (18, 12, 06 or 00 UTC of the day before, `gfs_run`) for the same hours. The pipeline uses it only for an issue day newer than every day of `GFS_DAY1.csv`, so the history (and every fitted line and score) keeps the 00 UTC run only; the file is deleted once today's 00 UTC run is saved. Until 29 December 2026 such a run dropped GFS altogether and fell back to HKO alone (the forecast of 26 December did). Scored on the test years, with every test day's GFS swapped for the earlier run and the 2021 to 2023 lines unchanged:

| GFS run used for every test day | Headquarters error °C | Caught / missed / false alarms (of 142) | District error °C | Two tiers: missed / false alerts | Hot nights error °C |
|---|---|---|---|---|---|
| 00 UTC of the issue day (normal) | 0.859 | 130 / 12 / 94 | 0.984 | 386 / 563 | 0.642 |
| 18 UTC the day before (out about 05:30 HKT) | 0.867 | 130 / 12 / 99 | 0.997 | 371 / 566 | 0.650 |
| 12 UTC the day before (out about 23:30 HKT) | 0.867 | 129 / 13 / 104 | 1.004 | 386 / 570 | 0.645 |
| 00 UTC the day before | 0.899 | 129 / 13 / 96 | 1.040 | 472 / 615 | 0.664 |
| None: HKO alone (before this change) | 0.914 | 134 / 8 / 135 | 1.173 | 620 / 724 | 0.672 |

Every earlier run beats dropping GFS: at headquarters 3 × missed + false alarms is 135 to 143 against 159 without GFS, and the districts keep their full lines (without GFS they fall back to the headquarters forecast alone). The 06 UTC run of the day before was not scored; it lies between the 12 UTC and 00 UTC rows. `forecast.js` names the run used in `gfs_run`.

---

## 5. Pipeline, step by step

Functions in `pipeline.py`, in the order `main()` uses them:

1. **Load** (`load`, `read_csv`). Read every CSV in `data/raw/`, map it to a variable, merge files for the same variable (later file wins on duplicate dates), join on date, and start the table at the latest variable start date (1992-07-01, set by wind speed).
2. **Design** (`design`, `climatology`, `features`). Seasonal average from the fitting period only, target = next-day maximum minus seasonal average, features as in [Section 6](#6-target-and-features).
3. **Tune** (`tune`). Grid search over `GRID` for each model: fit on 1992-07 to 2020, score MAE on 2021 to 2023 (validation). The best setting per model is kept.
4. **Select** (`run`, `table`, `hko_forecast`, `gfs_forecast`, `combine`). Score the tuned models and persistence on the validation years. The best of our models (`core`, lowest validation MAE) and the published forecasts are then combined by straight lines (`hko_cal`: HKO alone, corrected; `combo`: ours + HKO, 7.11; `hko_gfs`: HKO + GFS, 7.13; `hko_gfs_sun`: HKO + GFS + GFS sunshine, 7.15, plus GFS's maximum over land, 7.26): weights fitted on the validation years, scored with each validation year predicted from weights fitted on the other two. The lowest validation MAE among `LIVE_CANDIDATES` and these lines wins, then each model's alert level and chance margin are chosen on the same years (Section 8). Our models' validation scores are slightly optimistic because tuning used the same years.
5. **Test** (`run`, `apply_combine`, `table`). Refit on 1992-07 to 2023, apply the lines from step 4 (a day missing an input falls back: HKO + GFS + sunshine → HKO + GFS → HKO alone → our network), and score everything on 2024-01-01 to the end of the data. Reported once; nothing is chosen on these numbers. Also prints the untuned (`DEFAULTS`) test error for comparison, and a sweep of alert thresholds on the test years, for information only.
6. **Forecast.** The forecast is made from the newest day with something to work from (`asof`): HKO's newest bulletin, usually weeks after our last observation because the daily observation files arrive about once a month, otherwise our last observation. Refit our best model on all data. Among the candidates whose inputs exist for that day (our network only if our observations reach it), the one with the lowest validation MAE makes the forecast for the next day, with its own alert level and chance margin. Now that is HKO + GFS + sunshine; without GFS that day, HKO alone, corrected; without HKO, our network. Also written: the 9-day outlook (`outlook`, 7.12), tonight's minimum and hot-night alert (`hot_nights`, 7.17), and tomorrow's maximum and alert for 33 districts (`districts`, 7.16).
7. **Export.** Write `demo/forecast.js` and `reports/model_report.html` (`report.py`).

---

## 6. Target and features

### 6.1 Target

$$
y_t = T^{\max}_{t+1} - N_{t+1}, \qquad N_d = \overline{T}^{\max}_{\mathrm{doy}(d)} + a + b \cdot \mathrm{year}(d)
$$

where $T^{\max}_{t+1}$ is tomorrow's HKO maximum temperature and $N_d$ is the **normal** maximum for date $d$: the seasonal average for that day of year plus a linear warming trend. Forecasting the departure from normal removes the seasonal cycle and the long-term warming, so the model spends its capacity on day-to-day weather. The predicted temperature is $\hat{T}^{\max}_{t+1} = \hat{y}_t + N_{t+1}$.

- **Seasonal average:** the mean maximum for each day of year (1 to 366), smoothed with a 31-day centred window that wraps around the new year. Day of year is used as is; in leap years dates after 28 February are one slot off, which is negligible on a 31-day smoothed curve.
- **Warming trend** (`WARMING_TREND = True`, functions `warming` and `normal`): a straight line through each whole year's mean departure from the seasonal average, extrapolated forward. Fitted on 1992 to 2020 it rises 0.41 °C per decade; fitted on 1992 to 2023, 0.50 °C per decade.
- Both are computed **only from the period the model is fitted on** (before 2021 for validation, before 2024 for test, all data for the live forecast).

Why the trend: without it the normal comes from 1992 to 2020, but 2021 to 2023 averaged 1.15 °C and 2024 to 2026 1.28 °C above that normal. The models inherited that cold start: they were on average 0.4 °C too cool and 1.3 °C too cool on very hot days.

### 6.2 Features

For each variable $v$ and lag $k \in \{0, 1, 2\}$: $v_{t-k}$ (today, yesterday and the day before).

Plus:
- **Pressure change:** $p_t - p_{t-1}$ (one day).
- **Day of year:** sine and cosine encoding, so 31 December sits next to 1 January.
- **Today's departure from normal** (`anom0`): today's maximum minus the normal (6.1), and its **7-day trailing mean** (`anom7`).

All features use only data available at the end of day $t$. Do not add anything measured on day $t+1$.

---

## 7. Models and evaluation

### 7.1 Models compared

| Model | Description | Role |
|---|---|---|
| Persistence | Tomorrow's max equals today's max | Baseline. Any model must beat it to be worth using. |
| Ridge | Linear regression with L2 penalty (scikit-learn `Ridge`, `alpha` tuned) | Simple, stable, interpretable |
| Boosting (`boost`) | scikit-learn `HistGradientBoostingRegressor`, settings tuned (see 7.5), `random_state=0`, `early_stopping=False` | Captures non-linear effects. Live candidate |
| Neural network (`ann`) | scikit-learn `MLPRegressor` (multilayer perceptron, ReLU, Adam) on standardised features, settings tuned (see 7.5), `early_stopping=False` | Single random start: reported, not a live candidate, because its result depends on the start (7.7) |
| Network, 5 starts averaged (`ann5`) | The tuned network trained from `ANN_SEEDS = 5` random starts; predictions averaged (`Average` class) | Stable version of the network. Live candidate; our best model alone (`core`), used inside `combo` |
| Blend (`blend`) | Average of `boost` and `ann5` predictions | Live candidate |
| HKO's own forecast (`hko`) | HKO's published maximum for tomorrow, issued on the evening before (4.7) | Reported for comparison |
| HKO, corrected (`hko_cal`) | `a × HKO + c`, fitted on the validation years (7.12) | Live candidate; used when GFS is missing for the day |
| GFS, corrected (`gfs_cal`) | `a × GFS + c`, fitted on the validation years (4.8) | Reported for comparison |
| Ours + HKO (`combo`) | `a × ours + b × HKO + c`, a straight line fitted on the validation years (7.11) | Live candidate when the forecast archive exists |
| HKO + GFS (`hko_gfs`) | `a × HKO + b × GFS + c`, fitted on the validation years (7.13) | Live candidate when both archives exist; used when GFS sunshine is missing |
| HKO + GFS + sunshine (`hko_gfs_sun`) | `a × HKO + b × GFS + c × GFS sunshine + e × GFS over land + d`, fitted on the validation years (7.15, 7.26) | Live candidate when `USE_GFS_SUN = True` (default); **live now** |
| Random forest (`rf`) | scikit-learn `RandomForestRegressor`: many deep trees, each grown on a bootstrap resample of training days, averaged | Off by default (`INCLUDE_RF = False`): weakest and slowest (7.8) |

`LIVE_CANDIDATES` lists our models that may be chosen for the live forecast; the one with the lowest validation MAE is `core`; `hko_cal`, `combo`, `hko_gfs` and `hko_gfs_sun` are added as further candidates when the forecast archives exist. The lowest validation MAE wins, among the candidates whose inputs exist for the day being forecast.

Early stopping is off on purpose for boosting and the network: with more than 10,000 rows scikit-learn turns it on by default and holds out a *random* 10% of training days, which mixes time. The number of trees (boosting) and training epochs (network) are tuned instead.

### 7.2 Split

By calendar year, not random. Earlier years train the model, recent years test it:

| Set | Dates | Used for |
|---|---|---|
| Train | 1992-07-01 to 2020-12-31 | Fitting, seasonal average |
| Validation | 2021-01-01 to 2023-12-31 | Choosing between Ridge and boosting |
| Test | 2024-01-01 to end of data (2026-10-30 as target dates allow) | Reported once, after refitting on train + validation |

The boundaries are `VAL_START` and `TEST_START` at the top of `pipeline.py`. Random splits would leak information between neighbouring days and inflate scores.

### 7.3 Metrics

The script prints all of these for validation and test, for every model.

Temperature accuracy, in °C on the test set:
- **MAE** (mean absolute error), the headline number.
- **RMSE**, which punishes large misses.
- **Skill versus persistence:** $1 - \mathrm{MAE}_{\mathrm{model}} / \mathrm{MAE}_{\mathrm{persistence}}$.

Very hot day detection, treating "observed max of 33°C or more" as the event and "predicted max at or above the model's alert level" (Section 8) as the alert:

| | Observed very hot | Observed not very hot |
|---|---|---|
| Alert | hit $a$ | false alarm $b$ |
| No alert | miss $c$ | correct negative $d$ |

- **Probability of detection (hit rate):** $a / (a + c)$. The priority metric for a safety product.
- **False alarm ratio:** $b / (a + b)$. Too high and users stop trusting alerts.
- **Critical success index:** $a / (a + b + c)$.
- Report the counts $a, b, c, d$ as well as the ratios, because very hot days are rare outside summer and small counts make ratios noisy.

Also printed: MAE restricted to May to October (`mae_may_oct`), when alerts matter.

### 7.4 Current results

Data to 2026-10-31, test period 2024-01-01 to 2026-10-30 (1,034 days, 142 very hot days), with the warming trend and 10 variables. Validation MAE: HKO + GFS + sunshine (with GFS over land, 7.26) 0.867, HKO + GFS 0.904, ours + HKO 0.940 (each year predicted from weights fitted on the other two), HKO alone corrected 0.948, as published 0.953, GFS alone corrected 1.140, network 5 starts averaged 1.292, blend 1.294, single network 1.302, boosting 1.330, Ridge 1.379 °C. Our best model alone is the averaged network (it beat the blend by only 0.002 °C, a tie); the live forecast is HKO + GFS + sunshine (7.15), which does not use it; our network adds nothing measurable once both are in (weight 0.05).

| Test | Alert level °C | MAE °C | RMSE °C | Skill vs persistence | MAE May–Oct | Hit rate | False alarm ratio | CSI | Hits / false alarms / misses |
|---|---|---|---|---|---|---|---|---|---|
| Persistence | 31.6 | 1.60 | 2.10 | 0 | 1.37 | 0.88 | 0.54 | 0.44 | 125 / 144 / 17 |
| Ridge (tuned) | 31.6 | 1.37 | 1.75 | 0.15 | 1.27 | 0.89 | 0.51 | 0.46 | 126 / 131 / 16 |
| Boosting (tuned) | 31.6 | 1.35 | 1.73 | 0.16 | 1.21 | 0.91 | 0.48 | 0.49 | 129 / 121 / 13 |
| Network, single start | 31.9 | 1.28 | 1.64 | 0.20 | 1.18 | 0.85 | 0.47 | 0.49 | 120 / 105 / 22 |
| Network, 5 starts averaged (ours alone) | 31.7 | 1.27 | 1.64 | 0.21 | 1.16 | 0.89 | 0.48 | 0.49 | 127 / 119 / 15 |
| Blend (boosting + averaged network) | 31.7 | 1.29 | 1.66 | 0.19 | 1.17 | 0.91 | 0.48 | 0.50 | 129 / 117 / 13 |
| GFS, corrected | 31.6 | 1.12 | 1.41 | 0.30 | 1.11 | 0.94 | 0.51 | 0.48 | 133 / 138 / 9 |
| HKO's own forecast | 31.1 | 0.93 | 1.18 | 0.42 | 0.90 | 0.94 | 0.50 | 0.48 | 134 / 135 / 8 |
| HKO, corrected | 31.1 | 0.91 | 1.16 | 0.43 | 0.90 | 0.94 | 0.50 | 0.48 | 134 / 135 / 8 |
| Ours + HKO | 32.0 | 0.91 | 1.15 | 0.44 | 0.89 | 0.91 | 0.45 | 0.52 | 129 / 106 / 13 |
| HKO + GFS | 31.9 | 0.88 | 1.12 | 0.45 | 0.87 | 0.92 | 0.44 | 0.54 | 131 / 102 / 11 |
| **HKO + GFS + sunshine + GFS over land (live)** | 32.0 | 0.85 | 1.09 | 0.47 | 0.84 | 0.90 | 0.40 | 0.56 | 128 / 86 / 14 |

Alert metrics are at each model's alert level, chosen on the validation years (Section 8). HKO's forecast is missing for 7 of the 1,034 test days; on those days the HKO rows use our network. Alert levels are from the miss-cost rule (Section 8), so they differ from the 85% rule used before December 2026. See 7.9 for how each change moved these numbers.

### 7.5 Hyperparameter tuning

`GRID` in `pipeline.py`, searched on the validation years only (fit before 2021, score 2021 to 2023), run in parallel with joblib:

| Model | Grid | Chosen |
|---|---|---|
| Ridge | `alpha` 0.1, 1, 10, 100, 1000 | 100 |
| Boosting | `learning_rate` 0.02, 0.05, 0.1 × `max_iter` 200, 500 × `max_leaf_nodes` 15, 31 × `min_samples_leaf` 20, 80 × `l2_regularization` 0, 1 (48 settings) | 0.1, 200, 31, 80, 1 |
| Random forest | `n_estimators` 200 × `max_features` 0.33, 0.6 × `min_samples_leaf` 2, 5, 10 (6 settings; each fit takes 10 to 40 s) | 200, 0.6, 5 |
| Neural network | `hidden_layer_sizes` (32), (64), (64, 32) × `alpha` 0.1, 1, 3 × `max_iter` (epochs) 50, 200 (18 settings) | (64, 32), 1, 200 |

Larger networks and weak regularisation overfit (validation MAE up to 1.50 °C in a trial run), so the grid favours small, strongly regularised networks.

Tuning matters little: on the test years the tuned settings moved MAE by 0.04 °C at most (boosting 1.350 untuned vs 1.352 tuned, network 1.314 vs 1.280, random forest 1.377 vs 1.370). The features and the target, not the settings, limit accuracy.

### 7.6 Visual report

`reports/model_report.html` is a single static page (no server; works from `file://`, light and dark mode). It opens with four big numbers for the live forecast (average error, very hot days caught, false alarms, days within 2 °C) and a bar chart of every model's average error; districts and hot nights also lead with big numbers. Long explanations, the full tables and the tuning results are folded under "Details" links, so the page shows about 350 words instead of about 2,300. It covers: head-to-head table; predicted vs actual by year (models toggle on and off); hit rate against false alarm ratio as the alert level moves; every test day split into caught / missed / false alarms, per model; error by month; error distribution; every tuning setting's validation error; whether the stated chance of a very hot day comes true (8.1); and the full metric table. Hover any chart for exact values. Each model keeps one colour throughout: boosting blue, averaged network orange, blend green, persistence grey, actual black (white in dark mode). Four categorical colours cannot all be told apart under colour blindness, so persistence and the actual temperature are neutral.

### 7.7 Decision trees vs neural network

Before the warming trend (7.9) the two tied on test MAE (network 1.419, boosting 1.424 °C) and boosting caught more very hot days (100 vs 87), so the network was kept out of the live candidates. With the trend the network is ahead: test MAE 1.280 vs 1.352 °C. A single network's result depends on its random start (test MAE 1.280 to 1.311 °C over 5 starts), so the live candidate is the average of the 5 (`ann5`, test MAE 1.273 °C). With alert levels chosen per model (Section 8), the averaged network also has the fewest false alarms (93) at an 85% hit rate.

The blend of boosting and the averaged network ties with it on validation (1.294 vs 1.292 °C). On the test years it caught more very hot days (128 vs 120) with more false alarms (107 vs 93); that difference is in the test years, so it is not used to choose.

### 7.8 Random forest

The random forest is the weakest model on average error, before the trend (1.438 °C) and after (1.370 °C), and the slowest to train. Boosting fits each tree to the errors of the previous ones, which suits this small, mostly linear signal better than averaging independent deep trees. It is off by default (`INCLUDE_RF = False`); set it to `True` to include it in the tuning, test table and report table.

### 7.9 Improvement log

Each change is chosen on the validation years (2021 to 2023); test numbers are reported after the change, not used to choose it.

| Change | Live model | Validation MAE, live model | Test MAE, live model | Live model on test: alert level, caught, false alarms |
|---|---|---|---|---|
| Tuned models, 8 variables (November 2026) | Boosting | 1.388 | 1.424 | 32.0, 100 of 142, 59 |
| 1. Warming trend in the normal, + dew point and wet bulb | Boosting | 1.330 | 1.352 | 32.0, 115 of 142, 82 |
| 2. Alert level chosen on validation for an 85% hit rate | Boosting | 1.330 | 1.352 | 31.8, 123 of 142, 101 |
| 3. HKO 9-day forecast as an input | Done as change 9 | | | |
| 4. Network averaged over 5 starts and blend as live candidates; random forest off by default | Network, 5 starts averaged | 1.292 | 1.273 | 32.0, 120 of 142, 93 |
| 5. Chance of a very hot day added as an output (8.1) | Network, 5 starts averaged | 1.292 | 1.273 | Unchanged (the chance is an extra output, not a new alert rule) |
| 6. HKO minimum + Ta Kwu Ling and Waglan as inputs (7.10) | Network, 5 starts averaged | 1.268 | 1.282 | 32.0, 107 of 142, 88 |
| 6b. Station data switched off again (`USE_STATIONS = False`): fewer very hot days caught | Network, 5 starts averaged | 1.292 | 1.273 | 32.0, 120 of 142, 93 |
| 7. Open-Meteo weather-model forecasts as inputs | Not adopted (7.10) | | | |
| 8. TimesFM (Google's pretrained time-series model), alone or mixed in | Not adopted (7.10) | | | |
| 9. Combined with HKO's own forecast (7.11) | Ours + HKO forecast | 0.940 | 0.905 | 32.0, 129 of 142, 106 |
| 10. Daily forecast from HKO's newest bulletin (7.12) | HKO, corrected (when our observations are behind) | 0.948 | 0.914 | 32.0, 134 of 142, 135 |
| 11. NOAA GFS forecast added to HKO's (7.13), alert level by miss cost (MISS_COST = 3, Section 8) | HKO + GFS | 0.904 | 0.884 | 31.9, 131 of 142, 102 |
| 12. GFS forecast sunshine added (7.15) | HKO + GFS + sunshine | 0.870 | 0.859 | 31.9, 130 of 142, 94 |
| 13. GFS's hottest maximum over land added (7.26) | HKO + GFS + sunshine + GFS over land | 0.867 | 0.847 | 32.0, 128 of 142, 86 (at 31.9: 131, 92) |

Overall since November: test MAE 1.424 → 0.847 °C (−41%); very hot days caught 100 → 128 of 142, with false alarms 59 → 86.

New outputs in December 2026, outside this table because they forecast other things: district forecasts (7.16; improved with more inputs in 7.20 and 7.22: average error at the stations 1.12 → 0.99 °C, missed 766 → 685, false alarms 1,921 → 1,536) and hot nights (7.17).

### 7.10 Other inputs tried (December 2026)

**Other HKO stations.** `fetch_data.py` downloads daily maximum and minimum temperature for 7 stations with records from 1992 or earlier (Ta Kwu Ling, Sha Tin, Lau Fau Shan, Waglan Island, Wong Chuk Hang, Tseung Kwan O, Cheung Chau) plus the HKO headquarters minimum, from HKO's Open Data API. Missing days since 1992 are 0.4% to 3.4% per station. Tested on the validation years with the averaged network (fit before 2021, score 2021 to 2023):

| Version | Inputs | Validation MAE °C | False alarms at 85% caught |
|---|---|---|---|
| A. Before (10 variables at HKO headquarters and King's Park) | 35 | 1.292 | 91 |
| B. A + HKO headquarters minimum | 38 | 1.281 | 98 |
| C. B + the 7 stations' maximum and minimum, lags 0 to 2 | 80 | 1.263 | 101 |
| D. B + each station's difference from HKO headquarters, today only | 52 | 1.284 | 95 |
| E. B + Ta Kwu Ling and Waglan differences, today only | 42 | 1.273 | 88 |

Boosting did not improve with any version in this test (1.330 → 1.334 to 1.340). E is the best balance, but its gain over A is small: 0.018 °C, 95% interval 0.000 to 0.038 °C (paired block bootstrap, 30-day blocks), so it may be noise.

E was added to the pipeline at the team's request (`USE_STATIONS = True`). Full run, before → after, on the test years 2024 to 2026 (each model with its own alert level chosen on validation):

| Model | Validation MAE °C | Test MAE °C | Very hot days caught (of 142) | False alarms |
|---|---|---|---|---|
| Network, 5 starts averaged (live) | 1.292 → 1.268 | 1.273 → 1.282 | 120 → 107 | 93 → 88 |
| Blend | 1.294 → 1.284 | 1.293 → 1.290 | 128 → 120 | 107 → 93 |
| Boosting (retuned: learning rate 0.1 → 0.05) | 1.330 → 1.330 | 1.352 → 1.330 | 123 → 124 | 101 → 101 |
| Ridge | 1.379 → 1.381 | 1.365 → 1.351 | 121 → 125 | 104 → 119 |

The validation gain for the live network did not carry over to the test years: its error rose slightly and it caught 13 fewer very hot days, because hot days are forecast about 0.1°C lower and many sit just under its 32.0°C alert level. Boosting and Ridge improved on test. Counts of very hot days caught move a lot with small shifts near the alert level, so neither direction is conclusive on 3 summers. It was switched off again (`USE_STATIONS = False`, the default), since catching very hot days matters most; set it to `True` to retest, for example after another summer of data.

**Open-Meteo weather-model forecasts.** The Previous Runs API (`previous-runs-api.open-meteo.com`, `temperature_2m_previous_day1`) returns archived next-day forecasts for 2023 and 2024 but none for 2016, so it covers about the last 3 years at most. That is too short to train on with this split (the training years end in 2020). A request covering several years hit Open-Meteo's daily request limit, so the exact start date is not confirmed. **[unverified: archive start date, and whether the free tier allows commercial use]** Revisit when the archive covers enough years, or fit a small correction on top of the current model once 2 to 3 years of overlap exist.

**TimesFM.** Google Research's pretrained time-series model, `google/timesfm-2.5-200m-pytorch` (Apache-2.0; TimesFM 3.0 is under a non-commercial licence, so it was not used). Tested zero-shot: for each day, the last 1,024 days of HKO maximum temperature in, tomorrow's maximum out, no other variables. Run outside the pipeline (PyTorch, about 0.3 s per forecast on 4 CPU cores).

| | Validation MAE °C | Test MAE °C | Test: alert level, caught of 142, false alarms |
|---|---|---|---|
| Persistence | 1.567 | 1.602 | 32.1, 113, 108 |
| TimesFM alone | 1.472 | 1.479 | 32.1, 114, 92 |
| Averaged network, with station data (live at the time) | 1.268 | 1.282 | 32.0, 107, 88 |
| Mix, weight chosen on validation (0.95 network + 0.05 TimesFM) | 1.268 | 1.282 | 32.0, 109, 89 |

TimesFM beats persistence but not the network, which also sees humidity, cloud, wind and the other stations. Its errors move with the network's (correlation 0.81), so mixing adds nothing (test gain 0.000 °C, 95% interval −0.004 to 0.003). Not adopted: it would add PyTorch and a 200-million-parameter model download for no gain.

**AlphaEarth Foundations** (Google DeepMind satellite embeddings, Earth Engine `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`, CC-BY 4.0). One 64-number description of each 10 m square of land per year (2017 onwards), not a daily weather series, so it cannot inform tomorrow's temperature at one station. It fits roadmap item 6 instead: describing a client's surroundings (building density, greenery, nearness to water) for district- or home-level heat risk. Needs a Google Earth Engine account.

**HKO's own forecast.** Adopted, see 7.11.

### 7.11 Combined with HKO's own forecast (December 2026)

HKO's forecasters publish a maximum for tomorrow every afternoon, built from numerical weather models we do not have. Its archive starts in December 2018 (4.7), after our training years, so it cannot be an input to the networks. Instead it is a second step: `combo = a × ours + b × HKO + c`, with `a`, `b`, `c` fitted by least squares on the validation years 2021 to 2023, where our network's predictions are out of sample (trained before 2021). The alert level and chance margin are chosen from validation predictions where each year uses weights fitted on the other two years, so they are not fitted to the same days they are scored on. Test years untouched.

Weights now: 0.13 × averaged network + 0.86 × HKO + 0.39 °C. Mostly HKO, with a small correction from our model and a lift for HKO forecasting hot days about 0.6 °C too low.

| Test 2024 to 2026 (1,034 days, 142 very hot) | MAE °C | Within 1 °C | Within 2 °C | Very hot days: bias °C | Alert level, caught, false alarms |
|---|---|---|---|---|---|
| Persistence | 1.602 | | 70% | −0.74 | 32.1, 113, 108 |
| Our network alone | 1.273 | 51% | 80% | −1.03 | 32.0, 120, 93 |
| HKO's own forecast | 0.929 | | 92% | −0.61 | 32.0, 134, 135 |
| **Ours + HKO (live)** | **0.905** | 64% | 92% | −0.60 | 32.0, 129, 106 |

Ours + HKO against our network alone: 0.367 °C better on average, 95% interval 0.29 to 0.44 (paired block bootstrap, 30-day blocks). Against HKO alone the gain is small (0.024 °C) but it trades 5 more missed very hot days for 29 fewer false alarms; 85% of its 106 false alarms still reached 31 °C. Per year (caught / missed / false alarms): 2024 47 / 5 / 34, 2025 48 / 5 / 39, 2026 to October 34 / 3 / 33.

Also tested on validation and not adopted: adding HKO's forecast minimum and humidity range (validation MAE 0.941, no better).

What this means for the product: on next-day outdoor maximum, HKO is hard to beat and we should not claim to. Our forecast adds value as a small correction and, more importantly, as the base for what HKO does not forecast: a chance of a very hot day, indoor heat in a client's home (roadmap item 6) and personal risk (item 7).

**Live use.** HKO's daily observation files arrive about once a month (on 4 December 2026 they ended on 31 October), so our network's inputs are usually weeks old. Day to day, the live forecast therefore uses HKO's newest bulletin, corrected (7.12): 0.914 °C test error against 0.905 for ours + HKO, with 5 fewer very hot days missed and 29 more false alarms. Ours + HKO is used only when our observations reach the bulletin's day. Run `python fetch_forecasts.py` before `python pipeline.py`. If no HKO forecast exists for the day, the pipeline falls back to our network alone, with its own alert level and margin (`model` in `forecast.js` then says `ann5`).

Terms: data.gov.hk allows redistribution, including commercial, with acknowledgement of the Government, the data provider and data.gov.hk ([terms](https://data.gov.hk/en/terms-and-conditions)). HKO's own conditions for commercial use of its publications require prior written authorisation ([HKO](https://www.hko.gov.hk/en/publica/commercialuse.htm)). **[unverified: which of the two applies to the 9-day forecast feed; ask HKO (mailbox@hko.gov.hk) before selling the service]**

### 7.12 Daily forecast and 9-day outlook from HKO's bulletin

For each lead time (forecast issued 1 to 9 days before the day), HKO's maximum is corrected by a straight line fitted on 2021 to 2023 (`outlook`): two numbers per lead, fitted on about 1,100 days, so there is little room to overfit. The alert level and chance margin per lead come from validation predictions where each year uses the line fitted on the other two. Test 2024 to 2026 (142 very hot days):

| Days ahead | Correction | Test MAE °C, HKO as published → corrected | Alert level °C | Caught / missed / false alarms |
|---|---|---|---|---|
| 1 | 0.98 × HKO + 0.62 | 0.929 → 0.914 | 31.1 | 134 / 8 / 135 |
| 2 | 0.98 × HKO + 0.61 | 1.038 → 1.028 | 31.2 | 129 / 13 / 133 |
| 3 | 0.99 × HKO + 0.61 | 1.127 → 1.120 | 31.3 | 127 / 15 / 127 |
| 4 | 0.99 × HKO + 0.68 | 1.191 → 1.187 | 31.3 | 126 / 16 / 123 |
| 5 | 0.98 × HKO + 0.81 | 1.258 → 1.249 | 31.3 | 122 / 20 / 122 |
| 6 | 0.98 × HKO + 0.84 | 1.328 → 1.317 | 31.3 | 134 / 8 / 234 |
| 7 | 0.98 × HKO + 0.92 | 1.434 → 1.419 | 30.4 | 136 / 6 / 232 |
| 8 | 0.98 × HKO + 0.88 | 1.546 → 1.519 | 30.4 | 135 / 7 / 238 |
| 9 | 0.97 × HKO + 1.12 | 1.671 → 1.640 | 31.3 | 136 / 6 / 251 |

Alert levels are from the miss-cost rule (Section 8). Because HKO forecasts in whole degrees, any level between two of its steps gives the same alerts.

The correction mainly adds 0.6 to 1.1 °C, because HKO's forecasts run slightly low on hot days. It lowers the error a little but changes no alert: HKO forecasts in whole degrees and the line keeps their order. HKO's 3-day-ahead forecast (1.12 °C) is more accurate than our network's next-day one (1.27). From 6 days ahead, keeping misses low costs about 230 false alarms in 3 years, so days 4 to 9 are a heads-up rather than an alert. The daily forecast for tomorrow uses HKO + GFS (7.13); the outlook is HKO only, because only the next-day GFS forecast is downloaded.

**Also tried, not adopted (December 2026).** Added to ours + HKO and scored the same way: HKO's previous-day forecast for the same day, HKO's chance of rain (`psr`), separate summer weights, an extra lift when HKO forecasts above 31 °C, and today's observed maximum. Test MAE changed by at most 0.007 °C and, at the same number of missed very hot days on validation, false alarms moved by a few days either way: within chance on 3 summers. About a third of the days with errors of 2 °C or more have HKO's chance of rain at medium or higher. Better accuracy now needs new information (14, item 5), not more tuning; the first such source is GFS (7.13).

### 7.13 HKO + NOAA GFS (December 2026)

GFS is the US weather service's global weather model; its past runs are on NOAA's open archive from 2021 (4.8). Its forecast for HKO headquarters is less accurate than HKO's but makes different mistakes (error correlation 0.53 on 2021 to 2023; HKO and our network: 0.61), so it adds information HKO's bulletin does not already carry. `hko_gfs = a × HKO + b × GFS + c`, fitted on 2021 to 2023 like the other lines; three numbers fitted on about 1,100 days.

Weights now: 0.69 × HKO + 0.33 × GFS + 0.07 °C. Test 2024 to 2026, with each line's alert level chosen on validation by the same miss-cost rule:

| Test 2024 to 2026 (1,034 days, 142 very hot) | MAE °C | Within 1 °C | Within 2 °C | Alert level, caught, missed, false alarms | 3 × missed + false alarms |
|---|---|---|---|---|---|
| GFS alone, corrected | 1.118 | | | 31.6, 133, 9, 138 | 165 |
| HKO alone, corrected (live before) | 0.914 | | 92% | 31.1, 134, 8, 135 | 159 |
| Ours + HKO | 0.905 | 64% | 92% | 32.0, 129, 13, 106 | 145 |
| **HKO + GFS (live)** | **0.884** | 66% | 93% | 31.9, 131, 11, 102 | **135** |

HKO + GFS against HKO alone, corrected: 0.030 °C better on average, 95% interval 0.007 to 0.054 (paired block bootstrap, 30-day blocks); against ours + HKO: 0.022, interval 0.002 to 0.040. Small, but the intervals exclude zero. At the same number of missed very hot days it has fewer false alarms: with 8 missed on test, 123 against 135 for HKO alone; with 11 to 13 missed, 96 to 102 against 107 to 126 for ours + HKO. Its predictions are no longer in whole-degree steps, so the alert level can be set more finely. Per year (caught / missed / false alarms): 2024 50 / 2 / 37, 2025 49 / 4 / 35, 2026 to October 32 / 5 / 30. 87% of its false alarms still reached 31 °C. Very hot days are still forecast 0.67 °C low on average.

Also tested: ours + HKO + GFS (validation 0.904, test 0.880; our network gets weight 0.05). Not adopted: no better on validation, and it would need our observations, which are usually weeks behind.

**ECMWF** (European model, usually more accurate than GFS): tested in December 2026 from its open data, mirrored on Google Cloud from July 2023 (`storage.googleapis.com/ecmwf-open-data`; the AWS copy throttles this environment). Not adopted: it adds almost nothing to HKO + GFS + sunshine (7.21).

### 7.14 Indoor temperature model (`indoor.py`, December 2026)

The outdoor forecast is close to what HKO and GFS allow (7.12, 7.13). The product's real question is how hot it gets **inside one older person's flat**, and there are no indoor readings yet. So `indoor.py` is a small physics ("grey box") model rather than a learned one. It is not used by `pipeline.py` or the app yet.

**The model, each hour:** `T_in[t+1] = T_in[t] + a·(T_out − T_in) + w·sun on the window side + r·sun on the roof + g`, then capped at the AC setting while the AC is on.
- `a` is how fast the flat follows the outdoor air. `w` and `r` are heating from the sun through the windows and, on the top floor, through the roof. `g` is heat from people and appliances.
- The outdoor hourly curve comes from the daily maximum and minimum. Sun on each wall (N, E, S, W) and on the roof comes from HKO's daily global solar radiation at King's Park (`daily_KP_GSR_ALL.csv`), spread over the day by the sun's position over Hong Kong and split into direct and diffuse light.
- **Starting numbers come from the home details the app already asks for:** floor (lower floors are shaded by neighbouring blocks; the top floor adds the roof), window direction, and cooling (AC schedule). They are assumptions. With them, on a sunny 33 °C August day, a top-floor west-facing flat without AC peaks at about 33.7 °C in the evening and a low-floor north-facing one at about 32.3 °C: a gap of about 1.5 °C. (An earlier version of this section said the top-floor flat peaks 2 to 3 °C above the outdoor maximum; that was wrong.) **[unverified: real flats may differ by much more; check against published Hong Kong indoor measurements and the first sensor readings]**
- **With a sensor**, the four numbers are refitted for each home by least squares, pulled towards the starting numbers (worth about a day of readings). Hours when the AC may be holding the room, and hours when the room cooled fast, are left out of the fit.

**Evaluation on simulated homes** (`python indoor.py`, about 3 minutes). Real HKO weather for May to October 2019 to 2023 drives 300 simulated flats with random floor, window side and AC use. Each flat's true numbers differ from the starting values by about ±35%. The readings carry sensor noise and slow unexplained drift. The forecast for each day uses an outdoor forecast with an error like the live model's (about 1.1 °C spread) and the month's average sunshine, because tomorrow's sunshine is not forecast. "Very hot" indoors is 32 °C or more, and the alert fires from 31.5 °C.

| Next-day indoor forecast | Peak error, homes like the model | Peak error, homes that also open windows at night | Very hot days caught | Share of alerts false |
|---|---|---|---|---|
| Outdoor forecast only (no indoor model) | 1.57 °C | 1.54 °C | 85–88% | 53–55% |
| Indoor model, home details not asked | 1.39 | 1.43 | 95% | 54–57% |
| **Indoor model, home details from the family** | **0.71** | **0.77** | 90% | 28–34% |
| + 3 days of sensor readings | 0.65 | 0.71 | 91–92% | 28–33% |
| + 7 days | 0.64 | 0.71 | 92–93% | 29–33% |
| + 30 days | 0.63 | 0.69 | 91–93% | 28–32% |

Peak error is the mean absolute error of the day's highest indoor temperature. The hourly errors are 0.59 °C with home details and 0.51 °C with sensor readings.

What this shows, and what it does not:
- **The method works** if real flats behave roughly like this model. The home details halve the peak error and cut false alerts from over half to about a third. A few days of sensor readings add a little more, and after about 3 days extra readings barely help.
- **It does not show how much floor and window direction matter in real Hong Kong flats.** The simulated homes are built so that they matter. Only real readings can measure that, and the first sensor homes should cover different floors and window directions.
- Both tables are on simulated homes. Real accuracy is unknown until there are indoor readings: none of these numbers should be quoted as measured performance.
- Not yet in the model: humidity, hot nights as a separate risk, curtains and shading, windows opened by day, and neighbouring flats' heat. The second table shows one of these (night ventilation, which the model lacks) costs about 0.06 °C.

**Next steps:**
1. Put sensors in a few homes (ideally different floors and window sides) as early as possible in the hot season, and refit `PRIOR` and `FLOOR_SUN` from them.
2. Then let `pipeline.py` write the hourly outdoor curve and sun on each wall into `forecast.js`, so the app can compute each home's indoor forecast from its saved home details. The app already shows `indoor.hours` (README Part B, B.4).

### 7.15 GFS sunshine (December 2026)

GFS also forecasts how much sunshine reaches the ground (downward solar radiation, 4.8). A sunny day heats up more than a cloudy one at the same forecast maximum, and HKO's whole-degree forecast does not carry that detail. `hko_gfs_sun = a × HKO + b × GFS + c × sunshine + d`, fitted on 2021 to 2023 like the other lines; four numbers fitted on about 1,100 days. Weights now: 0.65 × HKO + 0.34 × GFS + 0.0019 × sunshine (W/m²) + 0.23 °C: a sunny summer day (about 600 W/m²) gets about 0.9 °C more than an overcast one (about 150 W/m²) with the same HKO and GFS maxima.

| Test 2024 to 2026 (1,034 days, 142 very hot) | Validation MAE °C | Test MAE °C | Within 1 °C | Very hot days: bias °C | Alert level, caught, missed, false alarms | 3 × missed + false alarms |
|---|---|---|---|---|---|---|
| HKO + GFS (live before) | 0.904 | 0.884 | 66% | −0.67 | 31.9, 131, 11, 102 | 135 |
| **HKO + GFS + sunshine (live)** | **0.870** | **0.859** | 69% | −0.62 | 31.9, 130, 12, 94 | **130** |

Better in every year: validation 2021 0.878 → 0.845, 2022 0.920 → 0.874, 2023 0.913 → 0.891; test 2024 0.887 → 0.871, 2025 0.917 → 0.884, 2026 0.838 → 0.813 °C. Test gain 0.025 °C, 95% interval 0.001 to 0.051 (paired block bootstrap, 30-day blocks). Refitted on 2021 to 2024 and tested on 2025 to 2026 the gain holds (0.883 → 0.854). Per year (caught / missed / false alarms): 2024 50 / 2 / 31, 2025 48 / 5 / 32, 2026 to October 32 / 5 / 31. Chance of a very hot day: Brier 0.052, skill +0.56 (was 0.053, +0.55). Switch it off with `USE_GFS_SUN = False`, which gives exactly the previous results. The indoor model (7.14) uses the month's average sunshine because tomorrow's was not forecast; `gfs_sun` could now replace it.

Other GFS fields tested the same way and not adopted: cloud cover (validation 0.884, test 0.878; adds nothing once sunshine is in), humidity at 14:00 (0.899, 0.885), minimum temperature (0.899, 0.885), and cloud + sunshine + humidity together (0.868, 0.855, but 4 more missed very hot days at its level: no better than sunshine alone).

### 7.16 District forecasts (December 2026)

An older person in Sheung Shui and one in Stanley do not get the same day. HKO headquarters is one urban station; on the test years the 33 district stations below had between 0 (The Peak) and 305 (Sheung Shui) very hot days each, against 142 at headquarters. `districts` gives each station its own straight line from the live headquarters forecast to that station's maximum (`a × forecast + b`, fitted on 2021 to 2023), and one alert level for all districts, chosen by the same miss-cost rule on all stations' validation days together (32.3 °C at the station now, 7.25). Since 14 December 2026 the line also takes sunshine, time of year, chance of rain, wind and today's reading at the station (7.20); the numbers in this section are for the headquarters forecast alone. One level is used because a station alone has too few very hot days to set its own reliably: per-station levels were tried and missed more (797 against 766 on test, with a few coastal stations far worse).

**History used (fixed 20 December 2026).** The district lines are fitted and scored on the history of the headquarters model chosen on validation (HKO + GFS + sunshine), whatever model makes tonight's forecast. Before, they used the history of tonight's live model, so on a night when GFS had not yet published tomorrow's run (the daily 03:17 HKT runs) every district was refitted on HKO alone: station error 1.013 instead of 0.986 °C, and the levels in `forecast.js` moved (watch 31.9 / alert 33.1 instead of 32.0 / 33.0). Now both cases give the numbers in 7.22 and 7.23 (checked by rerunning with tomorrow's GFS removed). On such a night each district uses its line from the headquarters forecast alone, fed with the fallback forecast.

Stations: the HKO automatic weather stations with daily maximum records in both periods, except mountain tops (Tai Mo Shan, Tate's Cairn, Ngong Ping) and Waglan Island, where nobody lives. Codes, names and coordinates are in `DISTRICTS` in `pipeline.py`; `fetch_data.py` downloads their files. Data from 2021, or from when the station opened (Tai Po: April 2022).

Test 2024 to 2026, summed over the 33 stations ("very hot" = 33 °C or more at that station):

| | Average error °C | Station very hot days caught | Missed | False alarms | 3 × missed + false alarms |
|---|---|---|---|---|---|
| Headquarters forecast and alert for everyone (before) | 1.33 | 4,075 of 4,743 | 668 | 3,203 | 5,207 |
| **District lines, one level (now)** | **1.12** | 3,977 | 766 | 1,921 | **4,219** |

False alarms fall by 40%; misses rise by 15%, and they move: hot inland districts now miss far fewer (Sheung Shui 92 → 23, Yuen Long 77 → 21, Ta Kwu Ling 46 → 17, Tin Shui Wai 35 → 11, Shek Kong 32 → 11, airport 38 → 16), cooler coastal ones miss more because the headquarters alert used to fire for them on most warm days (Wong Chuk Hang 9 → 49, Stanley 11 → 43, Cheung Chau 9 → 31, Kai Tak 6 → 27). Part of the coastal increase is that 2024 to 2026 were hotter there relative to headquarters than 2021 to 2023 (Wong Chuk Hang: 50 very hot days in validation, 104 in test), which a line fitted on 2021 to 2023 cannot know. The per-district numbers are in the visual report.

Also tested (scratch scripts, not in the pipeline):
- **Location attributes for places without a station.** Elevation, distance to the sea and the share of sea within 3 and 10 km, from the Copernicus GLO-30 elevation model (30 m, open), plus latitude and longitude. One model for all stations, each station predicted by a model that never saw it: average error 1.19 °C, between the headquarters forecast as it is (1.35) and the station's own line (1.14). So location explains about three quarters of the district difference; a client near a station should use that station.
- **Today's difference between the station and headquarters** as a second input: 1.07 °C (best). Adopted in 7.20, read live from HKO's "maximum since midnight" feed.
- **Boosting on the attributes**: 1.26 °C, worse than the straight line.

### 7.17 Hot nights (December 2026)

A hot night is a minimum of 28 °C or more at HKO headquarters (HKO's definition). Nights without relief matter for older people as much as hot days. `hot_nights` forecasts tonight's minimum (the minimum of the next day, which normally falls around dawn) from straight lines through HKO's forecast minimum and GFS's (`gfs_tmin`, 4.8), fitted on 2021 to 2023, with the alert level by the same miss-cost rule (searched over 25 to 30 °C). Truth is HKO's daily minimum (`CLMMINT_HKO_.csv` from `fetch_data.py`).

| Test 2024 to 2026 (144 hot nights) | Validation MAE °C | Test MAE °C | Alert level | Caught | Missed | False alarms |
|---|---|---|---|---|---|---|
| Today's minimum again (persistence) | 1.039 | 1.087 | 27.0 | 119 | 25 | 107 |
| HKO's forecast minimum, corrected | 0.640 | 0.672 | 27.2 | 104 | 40 | 59 |
| **HKO + GFS minimum (live)** | **0.600** | **0.642** | 27.6 | 105 | 39 | 55 |

Weights now: 0.69 × HKO + 0.31 × GFS + 0.14 °C. Without GFS for the day it falls back to HKO alone. Adding today's minimum or HKO's forecast maximum helped by under 0.01 °C (not adopted: today's minimum is usually weeks behind). Hot nights are harder to catch than hot days: 39 of 144 are missed at the cost-chosen level; with the same forecasts, 27.2 °C catches 125 with 98 false alarms and 27.0 °C catches 138 with 133 (test, for information; the level is chosen on validation). The app does not show hot nights yet (Part B).

### 7.18 Other ideas tested, not adopted (December 2026)

All on the live line, fitted on 2021 to 2023, tested on 2024 to 2026. None beat the change it was compared with on validation by enough to matter, or it traded misses for false alarms rather than reducing both.

| Idea | Validation MAE °C | Test MAE °C | Verdict |
|---|---|---|---|
| HKO's forecast humidity range | 0.901 (from 0.904) | 0.879 | Within noise |
| Words in HKO's forecast ("sunny", "showers", "thunderstorms", "very hot"...) | 0.885 to 0.890 | 0.873 to 0.875 | Small; sunshine (7.15) does the same job better |
| Correcting by HKO's own errors over the last 3 or 7 days | 0.900 to 0.904 | 0.876 to 0.879 | Within noise; needs today's observation |
| Our network added to HKO + GFS | 0.904 | 0.880 | No gain on validation |
| Refitting the line on more recent years (2021 to 2024, or 2022 to 2024; tested on 2025 to 2026) | | 0.882 to 0.883 (now 0.882) | Same: the line is stable |
| Chance of a very hot day by logistic or isotonic calibration instead of the normal curve | | Brier 0.052 to 0.053 (now 0.053) | Within noise |
| Alerting directly on the chance (yes/no classifier) | | caught 125 to 130, false alarms 76 to 94 | Same trade-off curve as the temperature level |

Conclusion: with these sources the headquarters forecast is close to its limit (about 0.86 °C average error). The remaining gains are in forecasting the right thing: the district (7.16), the night (7.17) and, most of all, the inside of the home (7.19).

### 7.19 Indoor temperature: first test on open data (December 2026)

No open dataset of indoor temperatures in Hong Kong homes was found (web search covering university data repositories, Hugging Face and GitHub; Hong Kong studies of subdivided units describe measurements but do not publish them). The closest open one is from the University of Bath: living-room and bedroom temperatures every 90 minutes in 43 homes of people aged 65 or more, Bath, UK, summers 2017 and 2018, with outdoor temperature (CC BY 4.0, [doi:10.15125/BATH-00562](https://doi.org/10.15125/BATH-00562)). Used only to learn what an indoor model needs, not for Hong Kong numbers: UK homes have no air conditioning and much milder summers. Unlike 7.14 these are real homes, but the data has no home details (floor, window side), so it cannot test those.

Task: tomorrow's indoor maximum per room. Fit on summer 2017, test on summer 2018 (2,209 room-days, after each home's first week). Pooled models are scored on homes they never saw.

| Method | Test MAE °C | Indoor 27 °C or more: caught of 301, false alarms |
|---|---|---|
| Outdoor forecast only (no sensor) | 1.94 | 79, 111 |
| Tomorrow = today indoors | 0.79 | 252, 192 |
| **Today indoors + outdoor forecast, one model for all homes** | **0.77** | 239, 125 |
| Same + each home's offset from its first week | 0.81 | 241, 134 |
| Each home's own line, fitted on its previous summer | 0.85 | 227, 127 |

(Alert levels here were set on the test summer, the same way for every method, so compare the rows with each other only.)

What it shows:
- **The indoor reading is what matters.** Without a sensor, the outdoor forecast explains little of indoor heat (error 1.9 °C; most indoor hot days missed). With today's reading, a simple model shared by all homes reaches 0.8 °C, even in a home it has never seen.
- **Homes differ a lot.** Indoor maximum rises 0.18 to 0.61 °C per 1 °C of outdoor maximum (10th to 90th percentile across rooms), and sits 0.6 to 4.2 °C above the outdoor maximum. A home profile helps explain that spread, but a sensor measures it.
- **A model per home does not pay off yet.** One summer per home is too little; the shared model was better. Pool homes and add home attributes as inputs.

---

### 7.20 District forecasts: more inputs (December 2026)

Each district line (7.16) now also takes, for tomorrow: GFS's sunshine (`gfs_sun`), the time of year (sine and cosine of the day of the year), HKO's chance of rain (`psr`, Low 0 to High 4), GFS's 10 m wind at 14:00 HKT (`gfs_u`, `gfs_v` and the speed) and today's maximum at the station minus at headquarters (`d0`). Wind matters because a sea breeze cools coastal districts and an offshore wind heats them; today's difference carries what the forecast misses about each place on the day. Each input has a switch (`DIST_SUN`, `DIST_SEASON`, `DIST_RAIN`, `DIST_WIND`, `DIST_TODAY` in `pipeline.py`); all off gives back 7.16 exactly (checked). Days missing an input use the line without it: first without today's reading, then the headquarters forecast alone. One alert level for all districts, as before.

Chosen on 2021 to 2023 (validation, each year predicted from lines fitted on the other two), tested on 2024 to 2026; sums over the 33 stations (4,743 station very hot days). Rows other than the first and last are from a scratch script with the same lines.

| Inputs added to the headquarters forecast | Validation error °C | Test error °C | Caught | Missed | False alarms | False alarms at 4,000 caught |
|---|---|---|---|---|---|---|
| None (7.16, previous version) | 1.087 | 1.117 | 3,977 | 766 | 1,921 | 2,003 |
| Sunshine | 1.076 | 1.103 | 3,966 | 764 | 1,890 | 1,991 |
| Time of year | 1.057 | 1.092 | 3,980 | 750 | 1,885 | 1,919 |
| Chance of rain | 1.060 | 1.099 | 3,966 | 764 | 1,744 | 1,848 |
| Wind | 1.046 | 1.075 | 3,874 | 856 | 1,507 | 1,721 |
| Today's reading at the station | 1.018 | 1.040 | 4,064 | 666 | 1,879 | 1,734 |
| All but today's reading (fallback) | 1.016 | 1.053 | 3,964 | 766 | 1,622 | 1,724 |
| **All five (now)** | **0.984** | **1.007** | **4,021** | **722** | **1,577** | 1,545 |
| HKO's forecast day range (max − min), not adopted | 1.075 | 1.107 | 3,960 | 770 | 1,898 | 1,994 |

Against the previous version: average error 1.117 → 1.007 °C, 44 fewer misses and 344 fewer false alarms (−18%). The last column compares the inputs at the same number of very hot days caught, so it does not depend on where the alert level lands: 2,003 → 1,545 false alarms (−23%). All five also had the best validation alert cost (3 × missed + false alarms: 3,575 against 4,024). Sunshine alone barely helps, but it helped in the full set on validation, so it stays.

Live, today's reading needs `HKO_TODAY_MAXMIN.csv` from `fetch_forecasts.py` run after 16:00 HKT on the bulletin day (4.7). In the test it is the station's full-day maximum from the daily files; live it is the maximum since midnight, which after 16:00 is normally the same. Without it the fallback line is used (test error 1.053 °C). Each district in `forecast.js` lists the inputs used for tomorrow (`inputs`).

### 7.21 Fewer false alarms at headquarters: what was tested (December 2026)

Goal: fewer than the 94 false alarms of HKO + GFS + sunshine (test 2024 to 2026, 130 of 142 very hot days caught, 12 missed) without more misses. Every idea was added to the live line, fitted on 2021 to 2023 and tested on 2024 to 2026. The fair test is the number of false alarms at the same number of very hot days caught (sweeping the level on the test days, for diagnosis only): an input that really helps has fewer at every count.

| Idea (source) | Test error °C | False alarms at 125 / 128 / 130 / 135 caught | Verdict |
|---|---|---|---|
| Live line (HKO + GFS + sunshine) | 0.859 | 84 / 89 / 94 / 114 | |
| + GEFS ensemble mean (NOAA's 31-member ensemble, AWS `noaa-gefs-pds`) | 0.849 | 76 / 85 / 96 / 122 | Mixed |
| + GFS 06 UTC run (published about 17:30 HKT) | 0.865 | 78 / 83 / 103 / 112 | Mixed |
| + GEFS mean + GFS 06 UTC | 0.857 | 71 / 84 / 97 / 115 | Mixed |
| HKO + GFS 06 UTC + its sunshine (instead of the 00 UTC run) | 0.868 | 72 / 79 / 104 / 123 | Mixed |
| + ECMWF 2 m temperature (open data, from July 2023; fitted on 2023 only) | 0.870 (live line on the same days: 0.876) | | Under 0.01 °C better |
| Ensemble spread to hold back unsure alerts (chance with a day-by-day spread) | | 100 false alarms, 14 missed | Worse |
| Yes/no classifier on forecast, spread and model disagreement | | 70 to 74 false alarms, 20 to 22 missed | Same trade-off |

None separates very hot days from 32.x °C days better at every count: the gains at 125 caught are lost at 130. The ensemble spread does say how wrong a day may be (average error 0.76 °C on the quarter of days with the lowest spread, 1.00 °C on the highest), but unsure days are as likely to be hotter as cooler, so it cannot remove alerts without adding misses. With these sources the headquarters forecast is at its limit; the remaining choice is the trade-off itself:

| Miss counted as (`MISS_COST`) | Alert level | Caught | Missed | False alarms |
|---|---|---|---|---|
| **3 false alarms (now)** | 31.9 | 130 | 12 | 94 |
| 2 or 2.5 | 32.4 | 117 | 25 | 51 |
| 1.5 | 32.6 | 111 | 31 | 46 |
| 1 | 33.2 | 71 | 71 | 13 |

(Level chosen on 2021 to 2023 for each cost; scored on 2024 to 2026.) Halving false alarms costs 13 more missed very hot days. Not changed: misses matter more.

What does cut false alarms without more misses:
- **Score per district** (7.16, 7.20, 7.22): 3,203 → 1,536 false alarms at the stations, with fewer misses than the first district version.
- **Two tiers.** Keep the 31.9 °C level as a "watch" and send an "alert" only when the chance of 33 °C (8.1) is high. Test 2024 to 2026: with the alert from a 40% chance, 143 alerts of which 37 false (instead of 94), plus 81 watch-only days (24 of them very hot); still 12 days missed entirely. With 50%: 26 false alerts, 114 watch days (46 very hot). Nothing more is missed; days move from "alert" to "watch". It is a decision for the app and the providers (Part B), so it is not switched on here: `chance_very_hot` in `forecast.js` already carries what is needed.
- **Most false alarms are hot anyway.** Of the 94: 57 reached 32 to 33 °C, 28 reached 31 to 32 °C, 9 reached 30 to 31 °C, none stayed below 30 °C.

### 7.22 District forecasts: GFS at each station, and what else was tried (December 2026)

**Adopted: GFS's maximum at the station** (`gd`): GFS's forecast maximum interpolated at the station minus at headquarters, from `GFS_DAY1_GRID.csv` (4.8). GFS's grid is 25 km, coarse, but it knows that on a sunny day with a northerly wind the inland north warms far more than the south coast. Switch: `DIST_GRID`; off gives back 7.20 exactly (checked). Without the grid file for a day, the line without it is used.

Same method as 7.20 (lines fitted on 2021 to 2023, tested on 2024 to 2026, 33 stations). "False alarms at 500 missed" moves the level until exactly 500 very hot station-days are missed (diagnosis only).

| Inputs (all with those of 7.20) | Validation error °C | Test error °C | Caught | Missed | False alarms | False alarms at 500 missed |
|---|---|---|---|---|---|---|
| 7.20 (previous version) | 0.984 | 1.007 | 4,021 | 722 | 1,577 | 2,134 |
| **+ GFS at the station (now)** | **0.977** | **0.986** | **4,058** | **685** | **1,536** | 2,012 |
| + GFS at the station + GFS sunshine at the station | 0.978 | 0.987 | | | | 1,938 |
| + yesterday's station-minus-headquarters difference | 0.982 | 1.002 | | | | 2,129 |
| + today's minimum, station minus headquarters | 0.984 | 1.005 | | | | 2,151 |
| + today's maximum at headquarters | 0.985 | 1.004 | | | | 2,126 |
| One boosted-tree model for all stations (with station location, elevation and distance to sea) | 1.02 to 1.12 | 1.01 to 1.06 | | | | 2,147 to 2,408 |

Rows without counts are from a scratch script; only the adopted row was run through the pipeline. Yesterday's difference would also need yesterday's live readings saved; it is within noise anyway. HKO's own location-specific forecasts would likely help most, but no archive of past ones was found, so they cannot be tested.

**Targets of under 500 missed and under 1,000 false alarms (asked 15 December 2026).** With one alert level, not reached: at 500 missed the best model still gives about 2,000 false alarms. Both counts fall only as the error falls, and a next-day error of about 1 °C at a station leaves many days between 32 and 34 °C that can go either way. Two levels get closer: a "watch" at 32.3 °C and an "alert" at 33.0 °C predicted (both chosen on 2021 to 2023: watch misses at most 10% of very hot days there, false alerts at most 20%) give on the test years 573 very hot station-days missed entirely, 3,251 alerted and 906 with a watch only, against 571 false alerts and 1,188 watch-only days that were not very hot. So: under 1,000 false *alerts*, but just over 500 missed, and the watch days come on top. A lower watch level would miss fewer (at 32.0 °C: 380 on test, 282 on validation) at the cost of more watch days (2,454 not very hot). This is the same choice as at headquarters (7.21) and is for the app and providers to make; it is not switched on.

### 7.23 District forecasts: two tiers to meet the missed / false alarm targets (December 2026)

Goal (asked 15 December 2026): under 500 very hot station-days missed and under 1,000 false alarms on the test years. Every option below was fitted and its alert level chosen on 2021 to 2023, then scored once on 2024 to 2026 (33 stations, 4,743 very hot station-days). "False at 500 missed" slides the level on the test days until 500 are missed (diagnosis only).

| Option (one alert level) | Test error °C | Missed | False alarms | False at 500 missed |
|---|---|---|---|---|
| **Live line (7.22)** | **0.986** | **685** | **1,536** | **2,031** |
| Alert from each station's own chance of 33 °C (validation bias and spread) | 0.986 | 561 | 1,828 | 1,998 |
| Weighted fit, days of 31 °C or more × 3 / × 10 | 0.986 / 1.005 | 637 / 576 | 1,601 / 1,848 | 2,037 / 2,113 |
| Quantile line, 60% / 75% | 0.988 / 1.130 | 615 / 604 | 1,717 / 1,728 | 2,061 / 2,058 |
| Yes/no logistic classifier, all stations together (balanced classes) | | 557 | 1,834 | 2,032 |
| Boosted-tree classifier, all stations together | | 662 | 1,732 | 2,197 |
| Per-station alert levels | | 605 | 1,791 | |
| Curve above 30 °C; GFS-difference × sunshine and × forecast | 0.979 to 0.986 | 580 to 691 | 1,519 to 1,772 | 2,012 to 2,043 |
| GFS at the station minus at headquarters: 14:00 temperature, humidity, cloud, sunshine, mixing height, wind (each and all 7) | 0.981 to 0.989 | 577 to 708 | 1,535 to 1,767 | 1,999 to 2,071 |
| *Check: perfect headquarters forecast (impossible)* | 0.737 | 651 | 1,316 | 1,623 |
| *Check: every error cut by 25%* | 0.740 | 501 | 1,156 | 1,164 |

None beats the live line by more than about 2% at 500 missed: they only move along the same trade-off. Missed days were forecast at 31.9 °C (median) and reached 33.4 °C; about half of that gap is the headquarters forecast, half the station-minus-headquarters difference. With one level both targets need every error about 25% smaller; even a perfect headquarters forecast is not enough. The extra GFS fields came from a scratch download, not from `fetch_gfs.py`.

**Adopted: two tiers per district.** A "watch" (heads-up) from `watch_at` and an "alert" (act now) from `alert2_at`, both chosen on 2021 to 2023 on all stations' validation days: the watch is the highest level that misses at most 6% of very hot station-days (`DIST_WATCH_MISS`; 282 of 4,961 there), the alert the lowest level at which at most 20% of alerts are false (`DIST_ALERT_FALSE`; 19.6% there). Now 32.0 and 33.0 °C. Test 2024 to 2026:

| Rule | Missed entirely | False alerts | Watch-only days (not very hot) |
|---|---|---|---|
| One level, 32.4 °C (`al`) | 685 | 1,536 | 0 |
| **Watch 32.0, alert 33.0 (`tier`)** | **391** | **571** | 2,985 (1,885) |
| Watch 32.2, alert 33.0 (for comparison) | 518 | 571 | 2,387 (1,414) |
| Watch 31.8, alert 33.0 (for comparison) | 279 | 571 | 3,670 (2,458) |

Both targets are met if a watch-only day is not counted as a false alarm. The cost is about 1,900 watch days that were not very hot (about 20 per station per summer). `al` and `alert_at` are unchanged, so the app keeps working; it does not show `tier` yet (Part B).

### 7.24 Retrain on all the latest data for tomorrow's forecast (December 2026)

**Before.** The test scores come from lines fitted on 2021 to 2023 and scored once on 2024 to 2026, which keeps them honest. But tomorrow's forecast used those same lines: the HKO + GFS + sunshine line at headquarters and the 33 district lines were never refitted, so nearly three years of newer data (2024 to now) did not reach the live forecast. Only our own network was refitted on all data, and it is not the live model.

**Now (`RETRAIN_ALL = True`).** For tomorrow's forecast only:
- The headquarters lines are refitted on every issue day from 2021 whose next-day maximum is observed, and the live alert level (`alert_at`) and chance margin are chosen again by the same rules on leave-one-year-out predictions over all those years. The level chosen on 2021 to 2023 stays in `forecast.js` as `test_alert_at`; `trained_to` is the last issue day used.
- The district lines are refitted the same way (2,038 days per station instead of 986), with the one-level, watch and alert levels chosen again by the same rules on all years (`live_alert_at`, `live_watch_at`, `live_alert2_at`; `al` and `tier` use them; `alert_at`, `watch_at`, `alert2_at` stay the ones the test scores use; `trained_to` per district).
- `fetch_data.py` also downloads HKO headquarters' daily maximum (`data/stations/CLMMAXT_HKO.csv`), so the days after `data/raw` ends (it stops at October 2026; the station files reach the end of last month) are used too: headquarters forecasts for those days come from the 2021-2023 lines (out of sample), and they join the refit.

Test scores and everything chosen on validation are unchanged; switching `RETRAIN_ALL` off gives back the previous forecast exactly.

**Does it help? Walk-forward check** (scratch script `walk.py`): each test year is predicted by lines refitted on all years before it (2024 from 2021-2023, 2025 from 2021-2024, 2026 from 2021-2025), the way the daily run now works, against the lines fitted on 2021-2023 only.

| Districts, test 2024 to October 2026 | Station error °C | One level: missed / false alarms | Two tiers: missed / false alerts / watch-only not hot |
|---|---|---|---|
| Lines fitted on 2021-2023 only (before) | 0.986 (2026: 0.970) | 685 / 1,536 | 391 / 571 / 1,885 |
| Lines refitted each year, levels kept | 0.980 (2026: 0.949) | 675 / 1,544 | 379 / 573 / 1,904 |
| **Lines and levels refitted each year (now)** | **0.980 (2026: 0.949)** | **609 / 1,687** | **336 / 573 / 2,081** |

2024 is the same in every row (same training years); 2025 is the same error, 2026 is 2% better, so the gain grows as data is added. Choosing the levels on more years lowers them (watch 32.0 → 31.9, one level 32.4 → 32.3): 55 fewer very hot station-days missed entirely with the same false alerts, at the cost of 196 more watch-only days that were not very hot (about 2 per station per summer). At headquarters refitting changes nothing that matters (0.859 → 0.860 °C, 130 caught, 12 missed, 94 → 93 false alarms): the HKO + GFS + sunshine line is stable.

### 7.25 District forecasts: today's difference × tomorrow's chance of rain (December 2026)

**Adopted (`DIST_TODAY_RAIN`, daily run of 26 December 2026).** Each district line also takes `d0r`, today's station-minus-headquarters difference (`d0`) times HKO's chance of rain for tomorrow (`psr`, Low 0 to High 4). Today's difference is mostly sunshine and wind on the day; if tomorrow is showery it washes out, so the line should lean on it less. This lets each station weigh `d0` by tomorrow's rain chance instead of with one fixed weight. Days without today's reading drop `d0r` with `d0` (same fallback lines as before). Off gives back 7.24 exactly.

Chosen on 2021 to 2023 against `d0` × GFS sunshine, × wind speed, × sunshine and rain, and × all three (scratch script); `d0` × rain had the best validation error (0.9771 → 0.9749 °C). Test 2024 to October 2026, levels by the existing rules on validation:

| Districts | Station error °C | Two tiers 32.0 / 33.0: missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 500 / 685 missed |
|---|---|---|---|---|---|---|
| Before (7.24) | 0.986 | 391 / 571 / 1,885 | 571 | 1,885 | 685 / 1,536 (32.4) | 2,031 / 1,533 |
| **With `d0r` (now)** | **0.984** | **386 / 563 / 1,873** | 552 | 1,842 | 582 / 1,746 (32.3) | 2,046 / 1,538 |

The two-tier counts that the app will use all improve a little (23 of 33 stations have a lower error) with the same levels, and at the same operating points they improve too (−3% false alerts at the same very hot days alerted). It is a small gain: most of the remaining error is still the hot-day bias (very hot station-days forecast −0.67 °C low). The one-level alert (`al`) moves along its own trade-off (level 32.4 → 32.3: 103 fewer missed, 210 more false alarms; at the same number missed the false alarms are within 1%). Tomorrow's levels, refitted on all years (7.24): one 32.4, watch 31.9, alert 32.9 °C.

### 7.26 GFS's hottest maximum over land in the headquarters line (January 2027)

**Adopted (`USE_GFS_LAND`, daily run of 1 January 2027).** `gfs_tmax` is GFS's maximum interpolated at headquarters (22.302 °N), about 79% from GFS's 22.25 °N row, which is sea in GFS's 25 km grid (its land mask, checked from GFS's `LAND` field on 23 December 2026). A sea point barely warms on a hot afternoon, while headquarters is in the city. `gland` = the highest of GFS's forecast maxima at the 7 land points of `GFS_DAY1_GRID.csv` (22.5 °N 114.0 to 114.5 °E and the 22.75 °N row: the New Territories and Shenzhen) is added to the line: `hko_gfs_sun = a × HKO + b × GFS + c × sunshine + e × gland + d`. Weights on 2021 to 2023: 0.61 × HKO + 0.30 × GFS + 0.0014 × sunshine + 0.08 × gland + 0.18 °C. No new download (same file as the district grid, 4.8). Days without the grid fall back to HKO + GFS. Off gives back 7.25 exactly (checked).

Chosen on 2021 to 2023 (each year predicted from the line fitted on the other two) among: GFS at headquarters' longitude on the first land row, the mean of that row, the mean or the highest of all land points, the mean of all 16 points, land minus sea, the sea mean, and the land value instead of `gfs_tmax`. The highest land point was the only one better on validation. Test 2024 to October 2026, levels by the existing rules on validation:

| | HQ validation / test error °C | HQ level: caught / missed / false | HQ false at 12 / 15 / 20 missed | Districts validation / test error °C | Two tiers 32.0 / 33.0: missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|---|
| Before | 0.870 / 0.859 | 31.9: 130 / 12 / 94 | 94 / 86 / 67 | 0.9749 / 0.9844 | 386 / 563 / 1,873 | 552 | 1,842 | 582 / 1,746 (32.3) | 2,405 / 2,046 / 1,538 |
| **+ GFS over land (now)** | **0.867 / 0.847** | **32.0: 128 / 14 / 86** (at 31.9: 131 / 11 / 92) | **90 / 84 / 63** | **0.9711 / 0.9778** | **376 / 543 / 1,864** | **538** | **1,810** | **590 / 1,723** (32.3) | **2,353 / 2,017 / 1,468** |

Headquarters test error better in every year (2024 0.871 → 0.863, 2025 0.884 → 0.867, 2026 0.815 → 0.804 °C); gain 0.012 °C, 95% interval 0.005 to 0.017 (paired block bootstrap, 30-day blocks). Chance of a very hot day: Brier 0.052 → 0.051. Districts (which take the headquarters forecast as `hq`): lower error at 32 of 33 stations. The validation rule moves the headquarters level up 0.1 °C to 32.0, so at that level 2 more very hot days are missed (12 → 14) for 8 fewer false alarms; at the old level 31.9 it is better on both (131 caught, 92 false alarms), and at every same number missed it has fewer false alarms. Very hot days are still forecast about 0.6 °C low at headquarters and 0.67 °C at the stations: most of the gain is outside the hot season (test May to October 0.0077 °C, other months 0.018 °C). Tomorrow's levels refitted on all years (7.24): headquarters 32.1 °C (unchanged); districts one 32.3, watch 31.9, alert 32.9 °C.

## 8. Alert logic

**Thresholds in use now (pipeline run of 13 December 2026).** The alert for tomorrow is on when the predicted maximum is at or above the live model's alert level (`alert = pred >= alert_at` in `forecast.js`):

| Live model (whichever has inputs for the day, in this order) | Alert when predicted maximum is |
|---|---|
| HKO + GFS + sunshine + GFS over land (`hko_gfs_sun`, normal case; 7.26) | **32.0 °C or more** (32.1 refitted on all years, 7.24) |
| HKO + GFS (`hko_gfs`, if GFS sunshine or the GFS grid is missing) | 31.9 °C or more |
| HKO alone, corrected (`hko_cal`, if GFS is missing) | 31.1 °C or more |
| Our network alone (`ann5`, if HKO is missing) | 31.7 °C or more |

- A very hot day, the thing being warned about, is a maximum of 33 °C or more at HKO headquarters.
- The alert level sits below 33 °C on purpose: forecasts of hot days run low, and a miss counts as 3 false alarms (`MISS_COST`).
- The levels are recomputed on every pipeline run from the 2021 to 2023 validation years, so they can move by 0.1 °C or so when the data changes. `alert_at` in `forecast.js` is always the one in force.
- The 9-day outlook has its own level per day ahead (31.1 to 31.3 °C, and 30.4 °C for 7 and 8 days ahead; 7.12). Days 4 to 9 are a heads-up, not an alarm.
- District alerts (7.16, 7.20, 7.22, 7.25): one level for all districts, **32.3 °C** predicted at the district station (very hot there = 33 °C or more at that station).
- Hot-night alert (7.17): tonight's predicted minimum **27.6 °C or more** (hot night = minimum of 28 °C or more at HKO headquarters).
- The family app (Part B) shows "bad" (alert) at `pred >= alert_at` and "watch" from 2 °C below it (29.9 °C now). The watch band is a display choice, not tested like the alert.

| Constant | Value | Meaning |
|---|---|---|
| `HOT` | 33°C | Very hot day: HKO's climatological definition (maximum temperature of 33°C or above). **Verified** on the HKO climate change page, see [References](#17-references). |
| `MISS_COST` | 3 | A missed very hot day counts as this many false alarms when choosing the alert level |
| `ALERT_RANGE` | 30 to 34°C | Levels searched, in 0.1°C steps |
| `ALERT_AT` | 32°C | The previous fixed level. No longer used for the alert; printed for comparison |
| `HOT_NIGHT` | 28°C | Hot night: HKO's definition (minimum temperature of 28°C or above) |
| `NIGHT_RANGE` | 25 to 30°C | Hot-night alert levels searched |

The alert level is **chosen on the validation years** (2021 to 2023), separately for each model (`choose_alert`): the level with the lowest `MISS_COST` × missed very hot days + false alarms there (ties: the lower level). Both errors hurt the service: a missed hot day can put an older person at risk, and false alarms make families stop responding. A miss counts more. Until December 2026 the rule was "the highest level that still catches 85% of very hot days"; with HKO + GFS that rule would set 32.2 °C and miss 21 test days, against 11 now. `MISS_COST = 3` was set before testing, from the trade-off at the time (a miss worth 3 to 4 false alarms gave the levels then in use); 3 and 4 give the same level for HKO + GFS.

Chosen now: HKO + GFS + sunshine + GFS over land 32.0°C (live, 7.26), HKO + GFS 31.9, ours + HKO 32.0, HKO alone 31.1, GFS alone 31.6, averaged network 31.7, blend 31.7, boosting 31.6, single network 31.9, Ridge 31.6, persistence 31.6. On the test years it catches 128 of 142 very hot days (90%) with 86 false alarms (40% of alerts); at the previous 31.9°C it would catch 131 with 92.

### 8.2 Why there are so many false alarms (December 2026)

Analysis done with the live model of early December 2026 (HKO + GFS) on the test years 2024 to 2026, alert at 31.9 °C: 131 very hot days caught, 11 missed, 102 false alarms. With sunshine added (7.15) it is 130, 12 and 94; the reasons below are unchanged.

- **Most false alarms are near misses.** Actual maximum at HKO on the 102 days: 59 reached 32 to 33 °C, 30 reached 31 to 32 °C, 13 stayed below 31 °C.
- **A sharp line with about 1 °C of uncertainty.** Typical error is about ±1.1 °C, and in summer many days are between 31 and 34 °C. A forecast of 32 °C is about a 1 in 5 chance of 33 °C, so catching most very hot days means alerting on many days that end at 32.x °C. The forecasts are not biased for a given forecast value (−0.15 to +0.19 °C). Very hot days come out about 0.6 to 0.8 °C low because the hottest days are the hardest to see coming, which is why the alert level sits below 33 °C.
- **The level is a trade-off, not a mistake.** With the same forecasts: alert at 32.5 °C → 28 missed, about 49 false alarms; at 33.0 °C → 55 missed, about 27 false alarms. With a miss counted as 3 false alarms (`MISS_COST`), 31.9 °C is the best level on the validation years.
- **Accuracy helps, but slowly.** Illustration on the test days, with each error scaled down and the best level chosen on the same days: at today's error, about 19 missed and 70 false alarms; with errors cut by a quarter, 12 and 53; with errors halved (far beyond any weather service), 5 and 53. A yes/no line at 33 °C with any forecast error leaves dozens of false alarms per 3 summers.
- **Many "false" days are hot spells, not isolated mistakes.** 55 false alarms are the day before or after a very hot day. Of 48 alert episodes (runs of consecutive alert days), 31 included a very hot day; 71 false-alarm days fall inside those. Only 17 episodes had no very hot day at all.
- **Many were very hot where people live.** On 86 of the 97 false-alarm days with station data, at least one other HKO station reached 33 °C (Ta Kwu Ling on 70, Lau Fau Shan 65, Sha Tin 40), against 78 of the 790 days with no alert. The count of false alarms depends on judging everything at one urban station.

What would reduce them, in order of effect:
1. Score and alert per client district (nearest station) and per heat episode, not per day at HKO headquarters. District alerts are in `forecast.js` (7.16, 7.20, 7.22): 52% fewer false alarms at the stations than the headquarters alert for everyone (3,203 → 1,536).
2. Two levels: a "watch" from the chance of a very hot day, and an "alert" only when it is high (tested in 7.21: 94 → 37 false alerts at a 40% chance, no more misses).
3. Indoor sensor readings, which is what matters for the person (roadmap 6).
4. More forecast accuracy; this helps least. GEFS ensemble, the later GFS run and ECMWF were tested in December 2026 and did not reduce false alarms at equal misses (7.21).

### 8.1 Chance of a very hot day

Alongside the yes/no alert, the pipeline gives a chance that tomorrow reaches 33°C (`chance`, `chance_model`). On the validation years the live model's errors (actual minus predicted) have a bias of 0.00°C and a spread (standard deviation) of 1.11°C (each year predicted from weights fitted on the other two). Treating tomorrow's error as normal with that bias and spread gives the chance: a forecast of 31.0°C is about a 4% chance, 32.0°C about 18%, 33.0°C about 50%. (Our network alone: bias +0.15, spread 1.65°C.)

On the test years the stated chances come true about as often as they say:

| Chance stated | Days | Average stated | Share that were very hot |
|---|---|---|---|
| Under 5% | 721 | 0% | 1% (4 days) |
| 5 to 20% | 105 | 11% | 13% |
| 20 to 40% | 62 | 28% | 26% |
| 40 to 60% | 69 | 50% | 59% |
| 60 to 80% | 42 | 72% | 81% |
| 80% and above | 35 | 87% | 94% |

Brier score 0.052 (0 is perfect) against 0.118 for always stating the base rate of 14%: skill +0.56 (HKO + GFS: 0.053, +0.55; our network alone: 0.064, +0.46). Logistic and isotonic calibration were tried and did no better (7.18). Above 40% the chances are slightly cautious: more of those days were very hot than stated. Ranking days by the chance is the same as ranking them by the predicted temperature, so the chance does not change which days get an alert; the alert level stays as above. Margins by month or by weather type were tried on validation and did no better. The chance is for explaining an alert (for example "about a 1 in 2 chance of 33°C") and for providers who prefer their own cut-off.

Do not confuse the 33°C climatological definition with HKO's **Very Hot Weather Warning**. The warning is issued by forecasters using their own judgement and criteria, not by a fixed 33°C rule. **[unverified: read HKO's page on the Very Hot Weather Warning before quoting how it is issued]**

---

## 9. Output: `forecast.js`

`pipeline.py` writes `demo/forecast.js`, which the demo page loads with a plain `<script>` tag. Using a `.js` file rather than `.json` lets the page work when opened straight from disk (`file://`), where browsers block `fetch` of local JSON.

The file sets `window.FORECAST` (one line of JSON). Fields as written today:

```js
// Generated by pipeline.py. Do not edit by hand.
window.FORECAST = {
  asof: "2026-12-13",        // day the forecast was made from: HKO's newest bulletin, or our last observation
  target: "2026-12-14",      // the day being forecast
  obs_to: "2026-10-31",      // last day of observed data
  hko_issued: "2026-12-13",  // day of HKO's newest bulletin (null without the archive)
  pred: 23.8,                // predicted maximum temperature, °C (the live model's)
  alert_at: 31.9,            // alert level chosen on the validation years (Section 8)
  very_hot_at: 33.0,         // very hot day threshold
  alert: false,              // pred >= alert_at
  miss_cost: 3,              // MISS_COST used to choose alert_at
  chance_very_hot: 0.0,      // chance that target reaches very_hot_at (Section 8.1)
  chance_brier: 0.051, chance_skill: 0.569,   // test-year Brier score of that chance, and skill vs the base rate
  model: "hko_gfs_sun",      // live model: best on validation among those with inputs for asof (step 6 of Section 5):
                             // "hko_gfs_sun" (7.15), else "hko_gfs" (7.13), else "hko_cal" (7.12), else "combo" (7.11) or core
  core: "ann5",              // our best model alone, chosen on the validation years
  params: { hidden_layer_sizes: [64, 32], alpha: 1.0, max_iter: 200 },  // core's tuned settings
  ours: null,                // core's forecast for target (null when our observations do not reach asof)
  hko_forecast: 23,          // HKO's forecast for target, issued on asof (null if missing)
  gfs_forecast: 23.2,        // GFS's forecast maximum for target, 00 UTC run of asof (null if missing)
  gfs_sun: 347,              // GFS's forecast sunshine for target, W/m² (null if missing; 4.8)
  gfs_land: 23.9,            // GFS's highest forecast maximum over land near Hong Kong, °C (null if missing; 7.26)
  gfs_run: "00Z",           // GFS run used: "00Z" of asof, or an earlier run such as "2026-12-28 18Z" before it is out (null if no GFS; 4.8)
  weights: { hko: 0.6155, gfs: 0.2659, sun: 0.0008, gland: 0.1169, intercept: 0.215 },  // the live model's line (null for core)
  test_from: "2024-01-01", test_to: "2026-10-30",   // test period (dates of the "today" side)
  persistence_mae: 1.602,    // baseline on the same test days
  mae: 0.847, rmse: 1.090, skill: 0.471, mae_may_oct: 0.838,   // test metrics of the live model (model above)
  recall: 0.915, false: 0.42, csi: 0.551,                     // hit rate, false alarm ratio, CSI at alert_at
  hits: 130, false_alarms: 94, misses: 12, correct_neg: 798, hot_days: 142,
  replay: [{ d: "2024-01-02", p: 20.2, a: 20.5, c: 0, al: 0 }, ...], // every test day of the live model: date forecast, predicted, actual, chance of very hot, alert (1/0)
  outlook: [{ d: "2026-12-14", lead: 1, hko: 23, p: 23.2, c: 0, al: 0, alert_at: 31.1,  // HKO's newest 9-day forecast, corrected
              mae: 0.914, hits: 134, misses: 8, false_alarms: 135 }, ...],          // per lead (7.12); [] without the archive
  hot_night: {               // tonight's minimum at HKO headquarters (7.17); null without the HKO minimum file or HKO's forecast
    night_of: "2026-12-13", date: "2026-12-14",   // the night after night_of; the minimum is that of date
    pred: 18.8, hot_at: 28.0, alert_at: 27.6, alert: false, chance: 0.0,   // predicted minimum, hot-night threshold, alert level, alert, chance
    model: "hko_gfs", hko_forecast: 18, gfs_forecast: 20.1, weights: { hko: 0.689, gfs: 0.312, intercept: 0.136 },
    val_mae: 0.6, test_from: "2024-01-01", test_to: "2026-10-30",
    mae: 0.642, hits: 105, misses: 39, false_alarms: 55, hot_days: 144 },   // test scores (hot_days = hot nights)
  districts: [{ code: "SSH", name: "Sheung Shui", lat: 22.502, lon: 114.111,   // one per district station (7.16); [] without station files
                p: 21.3, alert_at: 32.4, al: 0, c: 0.0,     // tomorrow's maximum there, alert level (same for all), alert (1/0), chance of 33 °C there
                watch_at: 32.0, alert2_at: 33.0, tier: "none",  // two tiers (7.23): watch and alert levels (same for all); tomorrow "alert", "watch" or "none"
                t_alert_hits: 245, t_false_alerts: 30, t_watch_hot: 50, t_watch_not_hot: 70, t_missed: 10,  // two-tier test counts (example values)
                inputs: "hq,sun,s1,c1,psr,u,v,spd,gd,d0,d0r",    // inputs of the line used for tomorrow (7.20, 7.22, 7.25); fewer when one is missing today
                a: 0.998, b: 0.812,                          // that line's weight on pred and its constant (it has one weight per input)
                mae: 1.294, hits: 279, misses: 26, false_alarms: 65, hot_days: 305,              // test scores with the district line
                hq_mae: 2.239, hq_hits: 213, hq_misses: 92, hq_false_alarms: 11,                 // the same using pred and alert_at as they are
                plain_mae: 1.545, plain_hits: 282, plain_misses: 23, plain_false_alarms: 87 }, ...]  // the line from pred alone (previous version, 7.16)
};
```

In `replay`, `p` is rounded to 0.1°C, so `p >= alert_at` can differ from the real alert for forecasts just under the level (e.g. 31.96 shows as 32.0): use `al`, which is computed before rounding and matches the hit and false alarm counts.

`asof`, `target`, `pred`, `alert_at`, `mae`, `recall`, `false`, `hot_days` and `replay` are read by the family app on `ui`; do not rename them without changing that page in the same change. `gfs_sun`, `hot_night` and `districts` are new in December 2026, `gfs_land` in January 2027; the app does not read them yet.

---

## 10. Demo page

A static HTML page with no build step and no server. It reads the `FORECAST` object from `forecast.js` and shows **[confirm in code]**:

- the forecast date and the last data date,
- the predicted maximum temperature,
- whether an alert is on, with plain-language advice for older people when it is.

Design rules for the demo:
- Large type and high contrast. The audience includes older people and their families.
- Always show the forecast date and the last data date, so nobody mistakes a stale forecast for today's.
- Always show a line saying this is not an official warning and pointing to HKO.
- Keep it a single static page so it can be hosted anywhere (GitHub Pages, Vercel, a USB stick at a pitch).

---

## 11. Known limits

- **Depends on published forecasts.** Most of the live forecast's accuracy comes from HKO's and GFS's forecasts (7.13, 7.15). Without GFS sunshine the pipeline falls back to HKO + GFS (0.025 °C less accurate); without GFS, to HKO alone (about 0.055 °C less accurate); without HKO, to our network (about 0.41 °C less accurate). Run `python fetch_forecasts.py` and `python fetch_gfs.py` before each run, and `python fetch_data.py` about monthly.
- **Our observations are not live.** HKO's daily files update roughly monthly. The forecast for tomorrow is current only because it comes from HKO's newest bulletin (7.12), and GFS (7.13). Our network contributes nothing to the live forecast now; it is kept as the fallback without HKO and as the base for the indoor model.
- **Tuning reuses the validation years.** Settings and model are both chosen on 2021 to 2023, so validation scores are optimistic; test scores are not.
- **Warming trend is a straight line.** It is extrapolated up to three years past the fitting period; an unusually hot or cool run of years will bend it. Refit (rerun the pipeline) when new data arrives.
- **Test scores are from one period.** The model is chosen on 2021 to 2023 and tested once on 2024 onwards, so the test numbers are honest, but three years of summers is still a small sample of very hot days.
- **District lines are fitted on 2021 to 2023 only.** Some coastal districts warmed relative to headquarters in 2024 to 2026 and now miss more very hot days than the headquarters alert did (7.16). Refit when the station files are refreshed; a client between stations gets the nearest station's forecast. Today's reading at each station (7.20) is only used when `fetch_forecasts.py` runs after 16:00 HKT on the bulletin day.
- **Outdoor, not indoor.** Indoor heat in a flat can lag and exceed outdoor heat, especially at night. This model does not capture that.
- **Humidity is not in the alert.** Hot nights are now forecast (7.17), but only at HKO headquarters. Humidity also drives heat stress; HKO's and GFS's humidity forecasts did not improve the maximum (7.15, 7.18), and a humidity-based target (such as a heat index) has not been tested.
- **Not a replacement for official HKO warnings.**

---

## 12. Known inconsistencies in this repository

Fix these before adding features. Each one has broken or will break a run.

1. **Folder casing.** The committed folder is `Demo/` but the pipeline writes `demo/forecast.js`. On macOS and Windows these usually resolve to the same folder. On Linux and Colab they are two different folders, so the page in `Demo/` will not see the new forecast. Pick lowercase `demo/` and rename with `git mv Demo demo-tmp && git mv demo-tmp demo` (two steps, so case-insensitive file systems register the change).
2. **Demo page location.** The original README says to open `demo/index.html`, but `index.html` is at the repository root. Either move it into `demo/` or update the script tag path and these instructions. Keep `index.html` and `forecast.js` in the same folder so the relative `<script src="forecast.js">` works.
3. **Colab folder name.** `%cd hylas` should be `%cd Hylas`.
4. **`data/raw/` is not in the repo.** That is intended (it is in `.gitignore`). If the folder is missing or empty the script stops with a message saying where to get the files.

---

## 13. Open questions to resolve in the code

Whoever next reads `pipeline.py` should answer these, then delete the **[confirm in code]** markers above:

- [x] Function names and their order (Section 5).
- [x] How files are matched to variables, and what happens to an unknown file (4.4).
- [x] Handling of `***`, blanks, `Trace` and the completeness flag (4.5).
- [x] How the seasonal average is computed, and whether it uses test years (6.1): training period only.
- [x] Day-of-year encoding and pressure change span (6.2).
- [x] Which boosting library (7.1).
- [x] Which metrics are printed (7.3).
- [x] Exact name and fields of the object in `forecast.js` (9).
- [x] Random seeds set for reproducibility (`SEED = 0`).
- [x] Python version used: 3.13.
- [x] Whether `requirements.txt` pins versions: yes, minimum versions.

---

## 14. Roadmap

Ordered by what most helps the January 2027 mid-term review. Items 1 to 4 are small and should come first.

1. **Fix the repository inconsistencies** in Section 12.
2. ~~**Clean evaluation:** add a validation split for model selection, and print hit rate, false alarm ratio and the contingency counts alongside MAE.~~ Done.
3. ~~**Hot nights:** add a second target for next-day minimum temperature and flag nights of 28°C or above.~~ Done at HKO headquarters (7.17). Still to do: show it in the app; district hot nights from the stations' minimum files.
4. **Multi-day lead:** forecast 2 to 3 days ahead, since a provider needs time to call or visit. Partly done: 9-day outlook from HKO's bulletin (7.12); the family app does not show it yet.
5. **Live inputs:** replace the monthly files with HKO's open data API for current observations and HKO's own multi-day forecast as a feature. **[unverified: check the HKO Open Data API documentation for available endpoints and terms of use]**
   - ~~HKO's past forecasts~~ Done: `fetch_forecasts.py` (4.7), archive from December 2018, combined with our model (7.11). Today's bulletin is fetched from the live API (4.7), so the forecast is for tomorrow. Still to do: run fetch and pipeline automatically every day and put the result where the app can read it; real-time observations so our network can contribute day to day; ~~a second weather-model forecast~~ done with NOAA GFS (7.13); ECMWF and the GEFS ensemble tested, no gain (7.21). **[unverified: whether the terms of use allow commercial use]**
6. **Indoor heat estimate** (started: `indoor.py`, 7.14): model indoor temperature from outdoor forecast plus home characteristics (floor, orientation, insulation, air conditioning) and, where available, a cheap indoor sensor. AlphaEarth satellite embeddings (7.10) could describe each home's surroundings. This is the main product differentiator against outdoor-only alerts. First test on open UK data (7.19): the sensor reading matters most; a shared model works on new homes. Next: Hong Kong pilot sensor data, tested leaving whole homes out. District forecasts (7.16) give each home's outdoor input.
7. **Personal risk:** combine indoor heat with simple personal factors (age, living alone, relevant conditions, medication) supplied by the provider, to rank who to contact first.
8. **Delivery:** alerts via SMS, WhatsApp or a provider's dashboard, and a provider-facing API.
9. **Pilot logging:** record every alert, whether it was acted on and the outcome. This is the traction evidence the programme weighs most heavily.
10. **Other cities:** generalise data loading so a European or other Asian city's national weather service data can be plugged in.

---

## 15. Guidance for AI coding assistants

Read this section before changing anything.

### 15.1 Before you start

- Read `pipeline.py` and `index.html` in full. Then check Section 13: if your task touches an open question, answer it from the code and update this README.
- Run `python pipeline.py` once on the current code and save the printed output. That is your baseline.

### 15.2 Do

- Keep the pipeline runnable as a single command: `python pipeline.py`.
- Keep the demo a static page with no build step that works from `file://`.
- Keep the time-based split. Any new feature must use only data available at the end of day $t$.
- Compare every model change against persistence and against the previous best, using MAE **and** very hot day hit rate and false alarm ratio.
- Keep constants (`HOT`, `MISS_COST`, `VAL_START`, `TEST_START`, lags) as named module-level constants near the top of the file.
- Print what the script did: files read, variable start dates, rows used, metrics, the forecast written.
- Set random seeds for anything stochastic.
- Update this README in the same change whenever you change behaviour, file paths, constants or the `forecast.js` contract.
- Pin new dependencies in `requirements.txt`.

### 15.3 Do not

- Do not use a random train/test split or shuffle across time.
- Do not tune hyperparameters or pick models on the test set without saying so in the output.
- Do not add features built from future data, including centred rolling windows, or a seasonal average computed with test years.
- Do not change the 33°C threshold or describe it as HKO's warning criterion. It is HKO's climatological definition of a very hot day.
- Do not commit `data/raw/`, large CSVs, notebooks with outputs, API keys or tokens.
- Do not invent HKO file names, column names, station codes or API endpoints. Check a real file or HKO's documentation, or mark it **[unverified]**.
- Do not present demo numbers as validated performance in pitch material without the test-set caveat in Section 11.
- Do not add a backend, database, framework or build tool to the demo without the team agreeing.

### 15.4 How to verify a change

1. `python pipeline.py` runs end to end with no errors and no new warnings.
2. The file-to-variable printout and start dates match what you expect.
3. Test metrics are printed and compared with your saved baseline. State in your summary whether each got better or worse.
4. `forecast.js` is written to the folder that holds `index.html`, and its fields match Section 9.
5. Open `index.html` from disk in a browser. It loads with no console errors and shows the new forecast date.
6. Edge cases still work: a missing Current Year file, a variable with a gap, a forecast date of 1 January or 29 February.
7. Summarise what you changed, which files, and the before and after metrics.

---

## 16. Glossary

| Term | Meaning |
|---|---|
| HKO | Hong Kong Observatory, the government weather service |
| Very hot day | A day with maximum temperature of 33°C or above (HKO climatological definition) |
| Hot night | A day with minimum temperature of 28°C or above (HKO) |
| Anomaly | Observed value minus the seasonal average for that day of year |
| Persistence | Baseline forecast that tomorrow will be like today |
| POD / hit rate | Share of very hot days that got an alert |
| FAR | Share of alerts that were not followed by a very hot day |
| CSI | Hits divided by hits plus misses plus false alarms |
| Telecare | Remote care services for older people, such as personal alarms and monitored sensors |
| B2B2C | Selling to a business (the telecare provider) that serves the end consumer |

---

## 17. References

- Hong Kong Observatory, *Climate Change in Hong Kong: Extreme weather events*. Defines very hot days (maximum of 33°C or above) and hot nights (minimum of 28°C or above). https://www.hko.gov.hk/en/climate_change/obs_hk_extreme_weather.htm (checked 30 November 2026)
- Hong Kong Observatory, *Knowing more about Very Hot Weather Warning* (blog). https://www.hko.gov.hk/en/Observatorys-Blog/101805/Knowing-more-about-Very-Hot-Weather-Warning (not yet read; listed as the place to check warning criteria)
- data.gov.hk, HKO daily climate datasets (search "Hong Kong Observatory daily" on https://data.gov.hk).

---

# Part B: Family app (UI)

`demo/index.html` is a single static page with two screens:

| Screen | Who uses it | What it does |
|---|---|---|
| Family app | Adult children or other carers, on their phone | Shows the heat forecast, a one-tap **Check on Mum now** button, the check-in status, and an alert with a call button when there's no reply |
| Home screen | The older person, on a tablet or simple screen at home | Shows the time, a heat advice message in Traditional Chinese and English, a large **I'm OK** button and an **I need help** button |

## B.1 How a check-in works

1. A check-in starts in one of two ways: the family taps **Check on Mum now**, or, on a day the forecast flags as very hot, Hylas asks automatically at the set times (default 10:00, 14:00, 18:00).
2. The home screen asks the older person to press **I'm OK**.
3. One of three things happens:
   - **I'm OK** pressed: the family app turns green and shows the time.
   - **I need help** pressed: the family app alerts at once.
   - **No reply** within the reply window (1 minute in the demo, 10 to 30 minutes in real use): the family app alerts.
4. An alert shows a red status with buttons to call the older person and a backup contact, flashes the tab title, plays a sound, vibrates where the phone allows, and shows a system notification if the family allowed notifications in Settings.
5. The family taps **I've reached them** to close the alert. Every step goes into the **Today** log.

**"I need help" escalation** (`ESC_MIN` in `demo/index.html`):
- At once: the family is alerted, and the alarm sounds again every minute.
- 3 minutes with nobody tapping **I'm on it**: everyone is alerted again, plus the backup contact.
- 8 minutes (5 more): the **emergency step**. **Prototype: test mode only.** It shows and logs what a real service would do (contact the telecare provider); Hylas never dials, links or messages 999 or any emergency number.
- **I'm on it** stops the escalation, shows "Ka Yan is on it" to everyone, and tells the home screen "Your family is on it". The status card shows the three steps as done, coming (with the time) or not needed.
- The steps only advance while a linked phone or the home screen has the app open; a real service needs a server to run them.

The older person can also press **I'm OK** without being asked. That counts as a check-in.

## B.2 Running the demo

**One link for now:** https://eshaha-r.github.io/Hylas/demo/ opens the clean user app (family phone, no demo tools or prototype notes). Dev mode is separate and shows everything. The mode is remembered per device, so an installed app keeps it.

| Mode | Link | Shows |
|---|---|---|
| User (default) | `demo/` | Only the family app, no demo tools or prototype notes |
| User, older person's screen | `demo/?mode=user&view=home` | Only the home screen |
| Dev | `demo/?mode=dev` | Everything: header, **Demo tools**, Family / Home screen / Chats tabs, prototype notes |

The bottom of the **Family** tab has a small link to switch: **Developer mode** in user mode; in dev mode, links back to the clean family phone or the clean older person's screen. A `?view=` in the link without `?mode=` (as the landing page uses) is not remembered.

In dev mode both screens appear side by side (on a phone, switch between them with the tabs at the top). The demo tools (sample-data buttons, and the **Chats** tab for the message bot on phones) fold away behind the **Demo tools** button. They start open on wide screens and closed on phones, and the choice is saved per device. They are for presenting and testing only; a real release removes them. The demo strip has:

- **Make today very hot**: uses a sample 34.6°C day so the heat advice and automatic check-ins show in winter.
- **Trigger automatic check-in**: runs a hot-day check-in now instead of waiting for 10:00.
- **Use model forecast**: goes back to `demo/forecast.js` from `pipeline.py`.
- **Simulate sensor reading**: puts a made-up "inside now" reading on the Today card (near the indoor estimate for this hour), marked "simulated". Dev mode only.
- **Reset demo**: clears everything.

To show the two screens on separate tabs, open `demo/index.html?view=family` and `demo/index.html?view=home` in the same browser. They stay in sync.

Pitch script that takes about a minute: **Make today very hot**, **Check on Mum now**, wait out the 1-minute window, and show the red alert and the call button. Then **Check on Mum now** again and press **I'm OK** on the home screen.

**Landing page.** `index.html` at the repo root is a product page for GitHub Pages: a hero with the live family app, then the phone and home screen side by side (both live and synced), features, and how the forecast works. It embeds `demo/index.html?view=family&sample=hot` and `?view=home&sample=hot`; `?sample=hot` (or `mild`) starts the demo with the sample family and a sample day, once.

## B.3 How the forecast gets in

The page loads `demo/forecast.js` written by `pipeline.py` (Part A, Section 9). It reads either field set: `target`, `pred`, `alert_at`, `asof` (what `pipeline.py` writes today) or `forecast_date`, `predicted_max_c`, `alert_at_c`, `last_data_date` (the contract in Section 9). If the file is missing, the page says so and the check-in flow still works.

Heat levels on the page: **Very hot** at or above `alert_at` (32°C), **Hot** within 2°C below it, otherwise **No heat risk**.

**Old forecasts.** The HKO daily files update about monthly, so the forecast date is often in the past. The page treats a forecast as current only if it is for today or tomorrow. Otherwise:

- the family app greys out the forecast, labels the date "Past date", and shows how many days old the data is, with a pointer to HKO;
- automatic check-ins stay off;
- the home screen does not show a heat warning.

When the forecast is current but built on data two or more days old, the family app says how old the data is. The age is today minus `asof` (or `last_data_date`).

**Forecast accuracy.** When `forecast.js` has test results (`mae`, `recall`, `false`, `hot_days`), the family app shows a collapsed **How accurate is the forecast?** section. It gives the hit rate, false alarm ratio and average error from the two test years, with the caveat from Part A Section 11 that the model was picked on those years. You can replay any of the 40 hottest test days: it shows the forecast from the day before, what actually happened, and whether the alert caught it, missed it or was a false alarm. Whether a day counts as alerted comes from the replay's `al` flag (computed before rounding, so it matches the hit and false alarm counts); older `forecast.js` files without `al` fall back to `p >= alert_at`. The section is hidden when there is no forecast file.

## B.4 Look and heat forecast card

The demo page shows the two screens as a phone and a tablet side by side, with the demo buttons in the header. Below 1020px wide it switches to tabs; `?view=family` or `?view=home` shows one screen full size, for use on a real phone or tablet.

The family app has three tabs at the bottom: **Today**, **Week** and **Family**.

**Style (family app).** Minimal and quiet: the Inter typeface in light weights (Noto Sans HK for Chinese), flat white cards with a hairline edge on an off-white page, small upper-case section labels, thin numerals on the heat card, and soft tinted icons in the Family rows. The main action, **Check on Mum now**, is a dark pill with an orange bell and an arrow (light pill in dark mode). The home screen keeps Atkinson Hyperlegible in bold for the older person.

The heat forecast on Today is a weather-app style card:

- **Colour follows the temperature**, not just the level: blue when cool, amber when warm, orange to deep red as it gets hotter (`heatRGB()` in the script). The same colour tints the page background, the week view and the tablet.
- **A drawn Hong Kong scene** (Lion Rock style ridge, tower blocks, sun): the sun grows and the heat haze appears on hot days; clouds show on mild days.
- **Big number:** the predicted indoor maximum when an indoor forecast exists, otherwise the outdoor maximum. One word under it: Very hot / Hot / No heat risk.
- **One plain sentence**, for example "Hottest indoors 13:00 to 22:00. Fan or air conditioning on."
- **Hourly row** (06:00 to 23:00), current slot underlined.

**Home screen (tablet):** two big buttons and today's temperature; both buttons fit on a phone screen without scrolling. The top is a drawn sky in the day's heat colour with a big clock, a short date (Chinese, then a small English one), a large temperature ("29° 家中": the sensor reading if there is one, else the indoor forecast for this hour, else today's outdoor maximum as "室外") and an icon-only voice button. A message appears only when there is something to do or know: a check-in, a reminder, help sent, or a very hot day (one Chinese and one English line plus two picture tiles, 飲水 Water and 開冷氣 Cool). On a calm day there is no message at all. Then the big green **我沒事 I'm OK** button and the **我需要幫助 I need help** button. After help is pressed it shows 已通知家人 / Family told with an "緊急 Emergency 999" label (text only, not a link), and 家人正在聯絡你 once someone taps "I'm on it".

**Today tab** is kept short and visual: status (avatar with a tick, clock or warning), the check button, the heat card, the last three log entries with an icon each (tap to show all), and the forecast notes and accuracy folded into "About this forecast". The heat card's advice is shown as chips with a picture each, for example a clock with "Hottest 13:00–22:00" and a fan with "Fan or AC on"; the strings are split at " · ".

**Indoor forecast (planned field, `ai` branch).** `pipeline.py` does not write this yet. The page reads it when present:

```js
indoor: { hours: [24 numbers, °C for 00:00 to 23:00 on the forecast date], max_c: 33.1 }
```

Indoor levels are provisional until the team agrees thresholds: very hot at 32°C or more, hot at 29°C or more. (WHO Europe heat-health guidance suggests keeping indoor temperatures below 32°C by day; **[unverified: confirm source and threshold]**.) The day's risk is the worse of indoor and outdoor, and automatic check-ins run when that is very hot. Without `indoor`, the app **estimates the indoor temperature itself** from the home details saved under Family (floor, window side, cooling), using the same model as `indoor.py` (Part A 7.14): the day's low is taken as 4.5 °C below the forecast maximum, and the sun is the month's average at King's Park. The card then says "Mum's home, indoors · estimate", the forecast notes say it is estimated, not measured, and the day's risk, automatic check-ins and reminders use it like a real indoor forecast. The hottest stretch is the run of hours at or above 32 °C around the peak, and may run past midnight ("Hottest 14:00–04:00"); 20 hours or more shows "Hot day and night". With neither `indoor` nor home details, the card shows the outdoor forecast and asks for the home details. **Make today very hot** includes a sample indoor curve, labelled as a sample.

**Live sensor reading.** When the home has a sensor, its latest reading is saved in the shared state as `sensor: {temp, at, sim}` (°C, time in ms, whether simulated) and the Today card shows it above the chips: "29.7° inside now · 5 min ago · sensor". At 32 °C or more the number is marked red. A reading older than 30 minutes is greyed and shown as "Last reading 30.4° · 2 h ago". A reading from the last 30 minutes counts in the day's risk, because it is the real temperature in the flat: the risk is the worst of the outdoor forecast, the indoor forecast and the reading now. If the reading is warmer than the forecast for that hour, the rest of today's hours are raised by the gap, fading over about 6 hours (an assumption until real sensor data refits it), and the card says so. If it is cooler, the forecast is **not** lowered, since the AC may be on or the windows open right now and that can change; the card says "Cooler than estimated (AC on or windows open?)". A fresh reading of 32 °C or more makes it a very hot day (check-ins and reminders run, even with no forecast) and starts a check-in at once, at most once every 3 hours ("Sensor: home is 33.0° now"). No real sensor is connected yet; dev mode has a button to simulate one.

## B.5 Family account, setup and privacy

**One account per family.** The first time the app opens it walks through four steps:

1. **Create the family account:** family name, your name and your role (Mum, Dad, Grandma, Grandpa, Daughter, Son, Grandchild, Helper, Family member).
2. **How Hylas helps, and consent:** what is kept, where, who sees it, and how to delete it. Both boxes must be ticked: the person looked after knows and agrees, and you have read how data is used.
3. **Who you look after:** their role, name (optional; the role is used if empty) and phone.
4. **About their home** (can be skipped): floor, which way the windows face, cooling, and whether they live alone.

The **Family** tab starts with a picture of the family (the person looked after, a heart, and the family members' avatars), then one row per topic. The normal app (user mode) shows only four: family members, the person we look after, about the home, link phones. Check-ins and reminders use fixed defaults (check-ins at 10:00, 14:00 and 18:00 on very hot days, reminders on), and alert permission is asked on the first "Check on Mum now" tap; dev mode still shows those rows. Privacy and **delete all data** open from a small "Privacy and delete data" link at the bottom. Each row has a coloured icon and a one-line summary (for example "Higher heat risk · 4 reasons", "Only on this phone"); the form opens when the row is tapped. **Photos (optional).** Tap a family member's face, or the photo spot under "The person we look after", to pick a photo from the camera or gallery. It is cropped to a 160-pixel square JPEG (a few KB), saved with the family's shared state (so linked phones see it) and shown in the family picture, the member list and the Today status. "Remove photo" brings the initial back. Without a photo, each person keeps a coloured initial. Under **Family** you can add and remove family members, pick **who is using this phone** (saved per device, so one login works for everyone), edit the person looked after and their home, and **delete the account and all data** (tap twice). The home details (in setup and under Family) are **picture tiles**, not drop-down lists: a building with the floor lit, a compass for the window side, AC/fan/none, one or two people. Tap a tile to choose it, tap again to clear. They show a short heat-exposure note, for example "Top-floor flats heat up most under the roof", and feed the indoor estimate on Today (B.4).

Alerts say who they were sent to ("Alert sent to: Ka Yan, Ming"), and the Today log says who did what ("Ka Yan asked Mum to check in").

**Prototype limit:** there is no server, so the account lives in this browser only and there is no password or real sign-in. Real use needs sign-in with a phone number and a code, and a backend (Part A Section 15.3: the team must agree first).

## B.6 Week view

The **Week** tab shows the last 7 days (temperatures indoors where known). It looks like a weather app's 7-day list: the card takes the colour and drawn scene of the week's hottest day, with that temperature in large type ("Hottest: Tue", "2 very hot days"). Below: one plain sentence, for example "Mum missed a check-in this week. Worth a call to see how they're coping with the heat.", then one row per day (weather icon, a bar for the day's highest temperature, the temperature, and Mum's mark: tick all answered, amber or red "!" for a missed check-in or help), and a small line with check-ins answered, average reply time and help presses. Daily totals are kept for 35 days. **Fill a sample week** adds six made-up days, labelled "Sample data".

## B.7 Hot-day reminders and Cantonese voice (home screen)

On a very hot day, with reminders on (Family tab), the home screen shows:

- a **water reminder** at 10:00, 12:00, 14:00, 16:00, 18:00 and 20:00;
- a **cooling reminder** (fan or air conditioning) when the home starts to be hottest, from the indoor forecast, or 13:00 without one.

Each has a big **好 · Done** button. The family log records whether it was confirmed; an unconfirmed reminder disappears after an hour and is logged as not confirmed. A check-in request always takes priority over a reminder.

**Voice:** the **聲音 / Voice** button on the home screen reads prompts aloud in Cantonese (check-in request, reminders, thank you, help sent), with a **再聽一次** (repeat) button. It uses the device's own Cantonese (zh-HK) voice; if the device has none it says so and stays silent rather than speak Mandarin. Browsers only allow speech after a tap, so the voice is off until someone taps the button. The spoken text is in written Cantonese (for example 「記得飲水呀」) so it sounds natural; **[have a native speaker check it]**.

## B.8 Language, text size and light or dark mode

The family app can be shown in Traditional Chinese or English. Three buttons in its top corner control how it looks:

- **中文 / English** switches the language. On first open the page picks Chinese if the browser or phone is set to Chinese, otherwise English.
- **A+** makes all text about 25% larger.
- **Sun / moon button** switches the theme: **Light** (the default), **Dark**, or **Auto**, which follows the phone's own light or dark setting. The theme is applied before the page draws, so a phone in dark mode doesn't flash dark first. It covers the family app and the home screen; the message bot page still follows the phone's setting.

All three choices are saved on that device only, so the family's phone and the older person's screen can differ. The **Today** log, alerts and accuracy section all follow the chosen language. If no name is set in Settings, the app calls the older person "Mum" in English and "媽媽" in Chinese. The home screen always shows Chinese and English together, and the demo strip stays in English for presenters.

## B.9 Message bot (`demo/bot.html`)

Not every family will install an app, and many older people only use chat or SMS. `demo/bot.html` shows the same service as messages. It reads and writes the same local storage as `demo/index.html`, so a reply in the chat turns the family app green, and a check-in started in the app appears in the chat. The page has two phones: the older person's chat with Hylas and the family group chat. Nothing is sent to a real phone.

**Risk score (rules, provisional).** The bot scores the day from the forecast and the home profile, and shows the level with its reasons ("Severe because: 35°C outdoors, home up to 33°C, warm night, top floor, lives alone"):

| Points | Rule |
|---|---|
| 1 / 2 / 3 / 4 | Outdoor max 30 / 32 / 33 / 35°C or more |
| +0.5 / +1 / +1.5 | Indoor max 29 / 32 / 34°C or more (only with the planned `indoor` field) |
| +1 | Warm night: indoor 00:00 to 06:00 stays at 28°C or more |
| +0.5 each | Top floor, west-facing windows, little or no cooling, lives alone. Only added when the weather already scores 1 or more. |

Low below 2, Moderate below 3.5, High below 5, Severe from 5. These thresholds are placeholders chosen for the prototype [unverified]: they need checking against health guidance, and a doctor or pharmacist should review any medicine or age factors before they are added. The score only covers one day, because `forecast.js` has one day; a 3 to 5 day outlook needs a multi-day model.

**Messages.**

| When | To the older person (Traditional Chinese, English under it) | To the family group (reader's language) |
|---|---|---|
| 18:00 the evening before a High or Severe day | Heads-up with the outdoor max, the hottest hours at home, 2 to 3 actions (close curtains by 11am, drink water every 2 hours, go to a cooled place or use the air-con), and "Not medical advice. In an emergency call 999." | Same, plus the level, the reasons and the check-in times |
| 08:00 on a High or Severe day | Morning reminder, starting with "Drink a glass of water now" | Same summary |
| Moderate day | Nothing | One line, no alert to the older person |
| No current forecast | "We couldn't get today's heat forecast. Please check the HKO weather yourself." (fail-safe, not silence) | Same note |
| Check-in (from the app, the bot or the set times) | "Reply 1 = I'm OK, 2 = I need help" | "Hylas asked Mum to check in" |
| Reply 1 | Thanks | "Mum replied OK at 10:03 (by message / on the tablet)" |
| Reply 2 | "Your family has been told... In an emergency call 999." | Help alert with the phone number. Members tap **I'll call** (others see who is calling) and **Reached, all fine** to close it |
| No reply in the window | "We haven't heard from you. Your family will call you." | No-reply alert, same buttons |
| STOP / START | Messages stop or restart | The family is told, and later heads-ups ask them to pass the advice on |

Hylas starts at most 6 messages a day with the older person; replies to them and alerts don't count. The **channel** menu shows the same messages as WhatsApp, SMS, WeChat or an automated phone call (press 1 or 2). The bot's own chats are stored under `hylas-bot-v1`, and new app log entries (`lOkMsg`, `lHelpMsg`, `lBotAck` and others) show bot events in the app's Today log.

**Which channel.** A real version keeps one bot core and sends through several channels: WhatsApp (WhatsApp Business API through a provider) first, SMS as the fallback that works on every phone, and an automated voice call for people who don't read messages. iMessage has no bot API for this. WeChat needs an official account and is better kept for families in the mainland. Every one of these needs a backend and a paid messaging provider, which Part A Section 15.3 says the team has to agree first.

The landing page embeds `demo/bot.html?embed=1&sample=hot`; with `?sample=` an empty chat starts with an example evening heads-up. `?view=elder` or `?view=family` shows one phone.

## B.10 Testing on a phone

The demo is an installable web app, so it can sit on a phone's home screen and open full screen like an app. Nothing has to be plugged in and there is no app store step.

1. Open **https://eshaha-r.github.io/Hylas/demo/** on the phone.
2. iPhone: open it in **Safari**, tap **Share**, then **Add to Home Screen**. Android: in **Chrome**, tap the **⋮** menu, then **Add to Home screen** or **Install app**.
3. Open **Hylas** from the home screen. The tabs at the top switch between **Family** and **Home screen**; **Chats** (the bot preview) also appears when **Demo tools** is open.

Install it once, from `demo/`. The family app, the home screen and the bot then share one storage and stay in sync. On an iPhone, an app on the home screen keeps its own storage, separate from Safari, so the sample family has to be set up again inside it.

Files: `demo/manifest.webmanifest` (name, icon, start page), `demo/icon-192.png`, `demo/icon-512.png`, `demo/apple-touch-icon.png`, and `demo/sw.js`. `sw.js` is a small service worker: it always asks the network first, so every push to `ui` shows on the phone the next time the app opens online, and it keeps the last copy so the app still opens offline.

Two phones (for example yours for the family and another one for Mum) will **not** sync with each other yet. That needs a family code (B.11).

## B.11 Linking phones (Supabase)

The team agreed to a small backend on 3 December 2026. Phones and tablets that share a **family code** now keep the same state through a Supabase project: the family's phones, and the older person's tablet showing the Home screen tab.

**Setting it up (once per Supabase project).** Open the project, go to **SQL Editor → New query**, paste all of `supabase/setup.sql`, and press **Run**. It's safe to run again. It creates:

- `families`: one row per family, holding the app's shared state as JSON and a revision number;
- `sensor_readings`: empty for now, for the indoor sensors later;
- five functions: `hylas_create_family`, `hylas_get_family`, `hylas_family_rev`, `hylas_save_family` and `hylas_delete_family`.

Both tables have row level security on, no policies and no grants. The publishable key in `demo/sync.js` therefore can't read or change them directly; it can only call the functions, and each function needs the family code. The code is 12 characters from 32 letters and digits (no 0, O, 1 or I), about 60 bits of randomness.

**Using it.**

1. On the first phone, go to **Family → Link phones → Create family code**.
2. On every other phone or tablet, either:
   - open the shared link, which ends in `?family=CODE`; or
   - type the code under **Already have a family code?** in first-run setup, or in **Family → Link phones**.

**Joining replaces whatever was on that phone.**

**How it syncs** (`demo/sync.js`, plain `fetch`, no library):

- **Sending.** About 0.4 s after a change, the phone saves the whole state together with the revision it last saw.
- **Clashes.** If another phone saved in between, the server sends its copy back. The phone merges field by field and saves again:
  - a field only one side changed keeps that side's version;
  - if both sides changed the log or the daily history, the two are combined;
  - for anything else, this phone's latest action wins.
- **Receiving.** Every 3 seconds (every 15 seconds while the app is in the background), the phone asks for the revision number, and fetches the full state only when it has changed. A check-in started on one phone reached the other in about 2 to 3 seconds in testing.
- **Offline.** The app keeps working. The card says "Offline", and changes are sent when the connection comes back.
- **Not synced.** Language, text size, theme and "Who is using this phone?" stay per device.
- **Delete.** **Delete the family account** on a linked phone also deletes the online copy. The other phones then show "This family code no longer exists".

Tested with Playwright against a stand-in that behaves like the SQL functions, with two and three separate browser profiles. The cloud session used for development can't reach the real Supabase project, so the first real test is on a phone.

Still to do: live push instead of 3-second polling, real sign-in instead of a shared code, and the WhatsApp bot running as a Supabase function (B.9).

## B.12 Limits of this prototype

- **Simple sync, no real sign-in.** Without a family code, everything stays in this browser's local storage. With one (B.11), phones sync through Supabase every few seconds, but anyone with the code can see and change the family's data. Use made-up or consented test data only. Real alerts also need push notifications.
- **Alerts need the page open.** A closed tab can't alert. System notifications also need the page served over https or localhost.
- **Outdoor forecast only.** No indoor sensor is connected, and the page says so.
- **Not an emergency service.** The page tells the family to call 999 in an emergency.
- **The bot sends nothing.** `demo/bot.html` only shows what the messages would look like; the app and the bot also use slightly different "very hot" rules until the app adopts the risk score (B.9).

## B.13 Changes in this branch

- Moved the page to `demo/index.html` and deleted the stray 1-byte `Demo` file, so the page sits next to `demo/forecast.js` written by `pipeline.py`. This fixes items 1 and 2 in Part A Section 12.
- Added `.gitignore` with `data/raw/`.
- Show how old the forecast data is, and stop treating an old forecast as current. Before this, a hot forecast for a past date made the home screen say "Tomorrow will be very hot".
- Added `CLAUDE.md` with project context for AI coding sessions.
- Brought back the forecast accuracy figures and the hot-day replay from the old demo page, as a collapsed section in the family app.
- Fixed a blank green box covering "No heat risk" in the family app: the home screen's I'm OK button styles were also applied to the forecast label.
- Added Traditional Chinese and a larger-text mode to the family app (B.8).
- Redesigned the page: phone and tablet frames, warm heat colour scheme, weather-app style forecast card with an hourly row (B.4).
- The help alert on the family phone is now a full red card with a call button. Fixed a bug where an automatic hot-day check-in could replace an open help or no-reply alert.
- The page reads an optional indoor forecast from `forecast.js` (B.4).
- Family account with members and roles, first-run setup with consent, home profile, privacy and delete (B.5).
- Week view (B.6), hot-day reminders and Cantonese voice on the home screen (B.7).
- Forecast colour now follows the actual temperature, with a drawn Hong Kong scene in the card (B.4). New demo buttons: Sample family, Make today mild, Show a reminder, Fill a sample week.
- Redesigned the home screen (drawn sky, short messages with icons, bigger buttons) and cut the text on the Today tab and in setup.
- Added the landing page `index.html` for GitHub Pages.
- Added the message bot `demo/bot.html` with the risk score, family group chat, STOP, daily message cap and forecast fail-safe (B.9), linked from the app and the landing page.
- Made the demo installable on a phone (manifest, icons, offline service worker) with Family / Home screen / Chats tabs on small screens (B.10).
- Added a Light / Dark / Auto theme button to the family app, with Light as the default (B.8). Before this the app always followed the phone, so a phone in dark mode always showed it dark.
- Linked phones through Supabase with a family code: `supabase/setup.sql`, `demo/sync.js`, a Link phones card in Family and a join option in setup (B.11). Privacy text updated to say what is stored online.
- Demo tools fold away behind one button (closed by default on phones); the Today tab now starts with the check-in and goes straight to the forecast, with the two small tiles replaced by one line on hot days. The home screen drawing no longer grows behind the text on tall phones.
- Dev and user modes (`?mode=dev`, `?mode=user`, `?mode=user&view=home`), remembered per device (B.2).
- The plain link now opens the clean user app; dev mode is reached by its link or from the bottom of the Family tab (B.2).
- Family app made more visual: Family tab as a family picture plus tap-to-open rows, icon chips on the heat card, icons in the log, Week tab as a weather-style 7-day card (B.4–B.6).
- Optional profile photos for family members and the person looked after (B.5).
