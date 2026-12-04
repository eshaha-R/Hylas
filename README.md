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
├── fetch_data.py      optional: downloads HKO station files into data/stations/, used only with USE_STATIONS = True (4.2)
├── fetch_forecasts.py downloads HKO's past 9-day forecasts into data/forecasts/ (4.7); used by default when present
├── fetch_gfs.py       downloads NOAA GFS forecasts of tomorrow's maximum at HKO into data/forecasts/ (4.8); being tested, not read by the pipeline yet
├── index.html         demo page (see Section 12 on its location)
└── Demo/              demo folder (capital D; see Section 12)
```

Written by `pipeline.py` and committed so the family app on `ui` can use it:

```
demo/forecast.js       latest forecast, test metrics and day-by-day replay of the test years
reports/model_report.html  charts of how well the model works on the test years (open in a browser)
```

`report.py` builds that page; `pipeline.py` calls it.

Created locally and **not** committed (listed in `.gitignore`):

```
data/
├── raw/               HKO daily CSV files (copy them from the DATA-1.0--initial branch, see Quick start)
├── stations/          optional HKO station temperature files, from `python fetch_data.py` (4.2)
└── forecasts/         HKO's past forecasts, from `python fetch_forecasts.py` (4.7)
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
   Only if you set `USE_STATIONS = True` in `pipeline.py` (off by default, see 7.10), also download the station files:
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

`STATIONS` in `pipeline.py` lists the stations. `fetch_data.py` also downloads 5 more stations (Sha Tin, Lau Fau Shan, Sai Kung, Tseung Kwan O, Cheung Chau) that the pipeline does not use. Any minimum temperature file in `data/raw/` is replaced by the one in `data/stations/`, so `tmin` has one source. No daily mean temperature file yet; the code would pick one up as `tmean`.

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

Downloaded on 3 December 2026: 2,725 issue days from 2018-12-07, 24,525 rows. 2019 has gaps (181 of 365 days). Every day from 2020 to 2026-12-02 has a forecast for the next day except 10 in October and November 2026 (7 of them in the test period); the archive itself is missing those days. The bulletin kept is normally the 16:30 one; on about 1 day in 6 a later update (around 18:00, 19:00 or 23:20) is the last of the day and is used instead. Either way it is issued before the day being forecast.


### 4.8 NOAA GFS forecasts (archive)

`python fetch_gfs.py` downloads, for each day from 2021-01-01, the US weather service's global model (GFS, 0.25°) forecast of tomorrow's maximum at HKO headquarters, from NOAA's open archive on AWS (`noaa-gfs-bdp-pds`, public domain, no key). It reads the 00 UTC run (08:00 HKT, published around 12:00 HKT, before HKO's 16:30 bulletin) and the 2 m maximum temperature over 08:00 to 20:00 HKT the next day, fetching only those two fields and interpolating between the 4 surrounding grid points. Output: `data/forecasts/GFS_DAY1_TMAX.csv` (`issue_date`, `forecast_date`, `gfs_tmax`), not committed. About 25 minutes the first time; reruns add new days only. Being tested as a second independent forecast to combine with HKO's; the pipeline does not read it yet.
---

## 5. Pipeline, step by step

Functions in `pipeline.py`, in the order `main()` uses them:

1. **Load** (`load`, `read_csv`). Read every CSV in `data/raw/`, map it to a variable, merge files for the same variable (later file wins on duplicate dates), join on date, and start the table at the latest variable start date (1992-07-01, set by wind speed).
2. **Design** (`design`, `climatology`, `features`). Seasonal average from the fitting period only, target = next-day maximum minus seasonal average, features as in [Section 6](#6-target-and-features).
3. **Tune** (`tune`). Grid search over `GRID` for each model: fit on 1992-07 to 2020, score MAE on 2021 to 2023 (validation). The best setting per model is kept.
4. **Select** (`run`, `table`, `hko_forecast`, `combine`). Score the tuned models and persistence on the validation years. The best of our models (`core`, lowest validation MAE) is then combined with HKO's own forecast (7.11): weights fitted on the validation years, scored with each validation year predicted from weights fitted on the other two. The lowest validation MAE among `LIVE_CANDIDATES` and the combination wins, then each model's alert level and chance margin are chosen on the same years (Section 8). Our models' validation scores are slightly optimistic because tuning used the same years.
5. **Test** (`run`, `apply_combine`, `table`). Refit on 1992-07 to 2023, apply the combination weights from step 4, and score everything on 2024-01-01 to the end of the data. Reported once; nothing is chosen on these numbers. Also prints the untuned (`DEFAULTS`) test error for comparison, and a sweep of alert thresholds on the test years, for information only.
6. **Forecast.** Refit our best model on all data, predict the day after the last date, add the normal back, combine it with HKO's forecast issued on the last date, and compare to the combination's alert level. If HKO's forecast for that day is missing, our model alone is used, with its own alert level and margin.
   **If HKO has issued a bulletin after our last observation** (usual: the daily observation files arrive about once a month), the forecast for tomorrow comes instead from HKO's newest bulletin, corrected (`hko_cal`, 7.12), so the forecast is always for the day after HKO's latest bulletin. The 9-day outlook (`outlook`, 7.12) is written either way.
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
| Network, 5 starts averaged (`ann5`) | The tuned network trained from `ANN_SEEDS = 5` random starts; predictions averaged (`Average` class) | Stable version of the network. Live candidate; our best model alone, used inside `combo` |
| Blend (`blend`) | Average of `boost` and `ann5` predictions | Live candidate |
| HKO's own forecast (`hko`) | HKO's published maximum for tomorrow, issued on the evening before (4.7) | Reported for comparison |
| Ours + HKO (`combo`) | `a × ours + b × HKO + c`, a straight line fitted on the validation years (7.11) | Live candidate when the forecast archive exists; **live now** |
| Random forest (`rf`) | scikit-learn `RandomForestRegressor`: many deep trees, each grown on a bootstrap resample of training days, averaged | Off by default (`INCLUDE_RF = False`): weakest and slowest (7.8) |

`LIVE_CANDIDATES` lists our models that may be chosen for the live forecast; the one with the lowest validation MAE is `core`, and `combo` is added as a further candidate when HKO's forecast archive exists. The lowest validation MAE wins.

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

Data to 2026-10-31, test period 2024-01-01 to 2026-10-30 (1,034 days, 142 very hot days), with the warming trend and 10 variables. Validation MAE: ours + HKO 0.940 (each year predicted from weights fitted on the other two), HKO alone 0.953, network 5 starts averaged 1.292, blend 1.294, single network 1.302, boosting 1.330, Ridge 1.379 °C. Our best model alone is the averaged network (it beat the blend by only 0.002 °C, a tie); the live forecast combines it with HKO's forecast (7.11).

| Test | Alert level °C | MAE °C | RMSE °C | Skill vs persistence | MAE May–Oct | Hit rate | False alarm ratio | CSI | Hits / false alarms / misses |
|---|---|---|---|---|---|---|---|---|---|
| Persistence | 32.1 | 1.60 | 2.10 | 0 | 1.37 | 0.80 | 0.49 | 0.45 | 113 / 108 / 29 |
| Ridge (tuned) | 31.9 | 1.37 | 1.75 | 0.15 | 1.27 | 0.85 | 0.46 | 0.49 | 121 / 104 / 21 |
| Boosting (tuned) | 31.8 | 1.35 | 1.73 | 0.16 | 1.21 | 0.87 | 0.45 | 0.51 | 123 / 101 / 19 |
| Network, single start | 31.9 | 1.28 | 1.64 | 0.20 | 1.18 | 0.85 | 0.47 | 0.49 | 120 / 105 / 22 |
| **Ours + HKO forecast (live)** | 32.0 | 0.91 | 1.15 | 0.44 | 0.89 | 0.91 | 0.45 | 0.52 | 129 / 106 / 13 |
| HKO's own forecast | 32.0 | 0.93 | 1.18 | 0.42 | 0.90 | 0.94 | 0.50 | 0.48 | 134 / 135 / 8 |
| Network, 5 starts averaged (ours alone) | 32.0 | 1.27 | 1.64 | 0.21 | 1.16 | 0.85 | 0.44 | 0.51 | 120 / 93 / 22 |
| Blend (boosting + averaged network) | 31.8 | 1.29 | 1.66 | 0.19 | 1.17 | 0.90 | 0.46 | 0.51 | 128 / 107 / 14 |

Alert metrics are at each model's alert level, chosen on the validation years (Section 8). HKO's forecast is missing for 7 of the 1,034 test days; on those days both HKO rows use our network. See 7.9 for how each change moved these numbers.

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

`reports/model_report.html` is a single static page (no server; works from `file://`, light and dark mode) comparing boosting, the averaged neural network, their blend and persistence: head-to-head table; predicted vs actual by year (models toggle on and off); hit rate against false alarm ratio as the alert level moves; every test day split into caught / missed / false alarms, per model; error by month; error distribution; every tuning setting's validation error; whether the stated chance of a very hot day comes true (8.1); and the full metric table. Hover any chart for exact values. Each model keeps one colour throughout: boosting blue, averaged network orange, blend green, persistence grey, actual black (white in dark mode). Four categorical colours cannot all be told apart under colour blindness, so persistence and the actual temperature are neutral.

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

Overall since November: test MAE 1.424 → 0.905 °C (−36%); very hot days caught 100 → 129 of 142, with false alarms 59 → 106.

### 7.10 Other inputs tried (December 2026)

**Other HKO stations.** `fetch_data.py` downloads daily maximum and minimum temperature for 7 stations with records from 1992 or earlier (Ta Kwu Ling, Sha Tin, Lau Fau Shan, Waglan Island, Sai Kung, Tseung Kwan O, Cheung Chau) plus the HKO headquarters minimum, from HKO's Open Data API. Missing days since 1992 are 0.4% to 3.4% per station. Tested on the validation years with the averaged network (fit before 2021, score 2021 to 2023):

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
| 1 | 0.98 × HKO + 0.62 | 0.929 → 0.914 | 32.0 | 134 / 8 / 135 |
| 2 | 0.98 × HKO + 0.61 | 1.038 → 1.028 | 32.0 | 129 / 13 / 133 |
| 3 | 0.99 × HKO + 0.61 | 1.127 → 1.120 | 32.1 | 127 / 15 / 127 |
| 4 | 0.99 × HKO + 0.68 | 1.191 → 1.187 | 31.2 | 134 / 8 / 230 |
| 5 | 0.98 × HKO + 0.81 | 1.258 → 1.249 | 31.2 | 135 / 7 / 224 |
| 6 | 0.98 × HKO + 0.84 | 1.328 → 1.317 | 31.2 | 134 / 8 / 234 |
| 7 | 0.98 × HKO + 0.92 | 1.434 → 1.419 | 31.3 | 136 / 6 / 232 |
| 8 | 0.98 × HKO + 0.88 | 1.546 → 1.519 | 31.3 | 135 / 7 / 238 |
| 9 | 0.97 × HKO + 1.12 | 1.671 → 1.640 | 31.2 | 136 / 6 / 251 |

The correction mainly adds 0.6 to 1.1 °C, because HKO's forecasts run slightly low on hot days. It lowers the error a little but changes no alert: HKO forecasts in whole degrees and the line keeps their order. HKO's 3-day-ahead forecast (1.12 °C) is more accurate than our network's next-day one (1.27). From 4 days ahead, catching 85% of very hot days needs an alert from about 31 °C, with about 230 false alarms in 3 years, so days 4 to 9 are a heads-up rather than an alert.

**Also tried, not adopted (December 2026).** Added to ours + HKO and scored the same way: HKO's previous-day forecast for the same day, HKO's chance of rain (`psr`), separate summer weights, an extra lift when HKO forecasts above 31 °C, and today's observed maximum. Test MAE changed by at most 0.007 °C and, at the same number of missed very hot days on validation, false alarms moved by a few days either way: within chance on 3 summers. About a third of the days with errors of 2 °C or more have HKO's chance of rain at medium or higher. Better accuracy now needs new information (14, item 5), not more tuning.

---

## 8. Alert logic

| Constant | Value | Meaning |
|---|---|---|
| `HOT` | 33°C | Very hot day: HKO's climatological definition (maximum temperature of 33°C or above). **Verified** on the HKO climate change page, see [References](#17-references). |
| `TARGET_HIT_RATE` | 0.85 | Share of very hot days the alert must catch on the validation years |
| `ALERT_RANGE` | 30 to 34°C | Levels searched, in 0.1°C steps |
| `ALERT_AT` | 32°C | The previous fixed level. No longer used for the alert; printed for comparison |

The alert level is **chosen on the validation years** (2021 to 2023), separately for each model (`choose_alert`): the highest level whose hit rate there is at least `TARGET_HIT_RATE`. A higher level gives fewer false alarms, so this is the fewest false alarms that still catch 85% of very hot days. Missing a hot day costs more for older people than an unnecessary warning, which is why the rule fixes the hit rate rather than balancing the two.

Chosen now: ours + HKO 32.0°C (live), HKO alone 32.0, averaged network 32.0, blend 31.8, boosting 31.8, single network 31.9, Ridge 31.9, persistence 32.1. On the test years ours + HKO at 32.0°C catches 129 of 142 very hot days (91%) with 106 false alarms (45% of alerts). HKO forecasts in whole degrees, so the combination moves in steps of about 0.9°C: 32.5°C would catch only 112.

### 8.1 Chance of a very hot day

Alongside the yes/no alert, the pipeline gives a chance that tomorrow reaches 33°C (`chance`, `chance_model`). On the validation years the live model's errors (actual minus predicted) have a bias of 0.00°C and a spread (standard deviation) of 1.18°C (each year predicted from weights fitted on the other two). Treating tomorrow's error as normal with that bias and spread gives the chance: a forecast of 31.0°C is about a 5% chance, 32.0°C about 20%, 33.0°C about 50%. (Our network alone: bias +0.15, spread 1.65°C.)

On the test years the stated chances come true about as often as they say:

| Chance stated | Days | Average stated | Share that were very hot |
|---|---|---|---|
| Under 5% | 694 | 0% | 1% (4 days) |
| 5 to 20% | 101 | 9% | 9% |
| 20 to 40% | 82 | 22% | 21% |
| 40 to 60% | 90 | 51% | 58% |
| 60 to 80% | 28 | 77% | 86% |
| 80% and above | 39 | 85% | 92% |

Brier score 0.052 (0 is perfect) against 0.118 for always stating the base rate of 14%: skill +0.56 (our network alone: 0.064, +0.46). Above 40% the chances are slightly cautious: more of those days were very hot than stated. Ranking days by the chance is the same as ranking them by the predicted temperature, so the chance does not change which days get an alert; the alert level stays as above. Margins by month or by weather type were tried on validation and did no better. The chance is for explaining an alert (for example "about a 1 in 2 chance of 33°C") and for providers who prefer their own cut-off.

Do not confuse the 33°C climatological definition with HKO's **Very Hot Weather Warning**. The warning is issued by forecasters using their own judgement and criteria, not by a fixed 33°C rule. **[unverified: read HKO's page on the Very Hot Weather Warning before quoting how it is issued]**

---

## 9. Output: `forecast.js`

`pipeline.py` writes `demo/forecast.js`, which the demo page loads with a plain `<script>` tag. Using a `.js` file rather than `.json` lets the page work when opened straight from disk (`file://`), where browsers block `fetch` of local JSON.

The file sets `window.FORECAST` (one line of JSON). Fields as written today:

```js
// Generated by pipeline.py. Do not edit by hand.
window.FORECAST = {
  asof: "2026-12-04",        // day the forecast was made from: HKO's newest bulletin, or our last observation
  target: "2026-12-05",      // the day being forecast
  obs_to: "2026-10-31",      // last day of observed data
  hko_issued: "2026-12-04",  // day of HKO's newest bulletin (null without the archive)
  pred: 27.1,                // predicted maximum temperature, °C (the live model's)
  alert_at: 32.0,            // alert level chosen on the validation years (Section 8)
  very_hot_at: 33.0,         // very hot day threshold
  alert: false,              // pred >= alert_at
  target_hit_rate: 0.85,     // TARGET_HIT_RATE used to choose alert_at
  chance_very_hot: 0.0,      // chance that target reaches very_hot_at (Section 8.1)
  chance_brier: 0.053, chance_skill: 0.554,   // test-year Brier score of that chance, and skill vs the base rate
  model: "hko_cal",          // live model: "hko_cal" (HKO's newest bulletin, corrected, 7.12) when HKO is ahead of our
                             // observations; "combo" (ours + HKO, 7.11) when they reach the bulletin's day; core if no HKO forecast
  core: "ann5",              // our best model alone, chosen on the validation years
  params: { hidden_layer_sizes: [64, 32], alpha: 1.0, max_iter: 200 },  // core's tuned settings
  ours: 28.7,                // core's forecast for target
  hko_forecast: 27,          // HKO's forecast for target, issued on asof (null if missing)
  combine: { ours: 0.127, hko: 0.863, intercept: 0.385 },  // combo weights (null without the archive), 7.11
  test_from: "2024-01-01", test_to: "2026-10-30",   // test period (dates of the "today" side)
  persistence_mae: 1.602,    // baseline on the same test days
  mae: 0.914, rmse: 1.162, skill: 0.429, mae_may_oct: 0.896,   // test metrics of the live model (model above)
  recall: 0.944, false: 0.502, csi: 0.484,                    // hit rate, false alarm ratio, CSI at alert_at
  hits: 134, false_alarms: 135, misses: 8, correct_neg: 757, hot_days: 142,
  replay: [{ d: "2024-01-02", p: 20.6, a: 20.5, c: 0, al: 0 }, ...], // every test day of the live model: date forecast, predicted, actual, chance of very hot, alert (1/0)
  outlook: [{ d: "2026-12-05", lead: 1, hko: 27, p: 27.1, c: 0, al: 0, alert_at: 32.0,  // HKO's newest 9-day forecast, corrected
              mae: 0.914, hits: 134, misses: 8, false_alarms: 135 }, ...]           // per lead (7.12); [] without the archive
};
```

In `replay`, `p` is rounded to 0.1°C, so `p >= alert_at` can differ from the real alert for forecasts just under the level (e.g. 31.96 shows as 32.0): use `al`, which is computed before rounding and matches the hit and false alarm counts.

`asof`, `target`, `pred`, `alert_at`, `mae`, `recall`, `false`, `hot_days` and `replay` are read by the family app on `ui`; do not rename them without changing that page in the same change.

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

- **Depends on HKO's forecast.** Most of the live forecast's accuracy comes from HKO's own forecast (7.11). Without it (archive not downloaded or a day missing) the pipeline falls back to our network, which is about 0.37 °C less accurate.
- **Our observations are not live.** HKO's daily files update roughly monthly. The forecast for tomorrow is current only because it comes from HKO's newest bulletin (7.12), which needs `python fetch_forecasts.py` before each run. Our network then contributes nothing to it; it does when the observations catch up.
- **Tuning reuses the validation years.** Settings and model are both chosen on 2021 to 2023, so validation scores are optimistic; test scores are not.
- **Warming trend is a straight line.** It is extrapolated up to three years past the fitting period; an unusually hot or cool run of years will bend it. Refit (rerun the pipeline) when new data arrives.
- **Test scores are from one period.** The model is chosen on 2021 to 2023 and tested once on 2024 onwards, so the test numbers are honest, but three years of summers is still a small sample of very hot days.
- **One location.** HKO headquarters is in urban Tsim Sha Tsui. Temperatures in the New Territories and in older, poorly ventilated flats can differ a lot.
- **Outdoor, not indoor.** Indoor heat in a flat can lag and exceed outdoor heat, especially at night. This model does not capture that.
- **Maximum temperature only.** Humidity and hot nights also drive heat stress. A hot night (minimum of 28°C or above, per HKO) is not modelled yet.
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
3. **Hot nights:** add a second target for next-day minimum temperature and flag nights of 28°C or above.
4. **Multi-day lead:** forecast 2 to 3 days ahead, since a provider needs time to call or visit. Partly done: 9-day outlook from HKO's bulletin (7.12); the family app does not show it yet.
5. **Live inputs:** replace the monthly files with HKO's open data API for current observations and HKO's own multi-day forecast as a feature. **[unverified: check the HKO Open Data API documentation for available endpoints and terms of use]**
   - ~~HKO's past forecasts~~ Done: `fetch_forecasts.py` (4.7), archive from December 2018, combined with our model (7.11). Today's bulletin is fetched from the live API (4.7), so the forecast is for tomorrow. Still to do: run fetch and pipeline automatically every day and put the result where the app can read it; real-time observations so our network can contribute day to day; a second weather-model forecast (for example ECMWF via Open-Meteo, whose archive of past forecasts appears to start in January 2024 and whose commercial use needs a paid plan) to average with HKO's. **[unverified: whether the terms of use allow commercial use]**
6. **Indoor heat estimate:** model indoor temperature from outdoor forecast plus home characteristics (floor, orientation, insulation, air conditioning) and, where available, a cheap indoor sensor. AlphaEarth satellite embeddings (7.10) could describe each home's surroundings. This is the main product differentiator against outdoor-only alerts.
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
- Keep constants (`HOT`, `TARGET_HIT_RATE`, `VAL_START`, `TEST_START`, lags) as named module-level constants near the top of the file.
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

The family app lives on the `ui` branch. Its section is written there and comes into `main` when that branch is merged.
