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
├── index.html         demo page (see Section 12 on its location)
└── Demo/              demo folder (capital D; see Section 12)
```

Created locally and **not** committed:

```
data/
└── raw/               HKO daily CSV files from data.gov.hk (you download these)
demo/forecast.js       written by pipeline.py (path as given in the original README)
```

`data/raw/` should stay out of git. Add it to `.gitignore` if that file does not exist yet.

---

## 3. Quick start

### Local

1. Download the HKO daily CSV files listed in [Section 4](#4-data) from data.gov.hk and put them in `data/raw/`. Use the "All Year" files. Add the "Current Year" files to top up the most recent months.
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run the pipeline:
   ```
   python pipeline.py
   ```
   It prints which file became which variable and the first date of each variable, compares the three models on the last two years, and writes `demo/forecast.js`.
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

| Variable | Station | Notes |
|---|---|---|
| Daily maximum temperature | HKO headquarters | Also the forecast target (next day) |
| Daily mean temperature | HKO headquarters | |
| Daily minimum temperature | HKO headquarters | |
| Mean relative humidity | HKO headquarters **[confirm in code]** | |
| Mean pressure | HKO headquarters **[confirm in code]** | Also used for day-on-day pressure change |
| Cloud amount | HKO headquarters **[confirm in code]** | |
| Total rainfall | HKO headquarters **[confirm in code]** | |
| Mean wind speed | **[confirm in code: station]** | |
| Global solar radiation | King's Park | Not measured at HKO headquarters |

### 4.3 Files deliberately ignored

Files for heat index, dew point, wet bulb temperature, UV index, sea temperature, grass temperature and wind direction are skipped on purpose. If you add any of them, document why, and check that the variable is actually available at forecast time (see leakage rules in [Section 15](#15-guidance-for-ai-coding-assistants)).

### 4.4 How files are matched to variables

The pipeline recognises each CSV and maps it to a variable, then prints the mapping. **[confirm in code: whether matching is by filename pattern or by header text, and what happens to an unrecognised file]**. Always read that printout after adding or renaming files.

### 4.5 File format to expect

HKO daily CSVs typically have a few header lines of title text (often in both Chinese and English), then columns for year, month, day, value and a data-completeness flag, and footer remarks. **[unverified: confirm the exact header row count, column names and flag codes against a downloaded file]**. Specific things to handle:

- Missing values appear as `***` or blank. **[unverified]**
- Rainfall can be recorded as `Trace` for amounts below the measurable minimum. **[unverified: confirm the exact token and decide whether to map it to 0 or a small value]**
- The completeness flag marks days computed from incomplete data. **[confirm in code: whether these rows are kept]**

### 4.6 Variable start dates

Variables begin in different years. The training window starts when the **latest-starting** variable starts, so one short series shortens the whole training period. The script prints each variable's start date. If the window looks too short, the fix is usually to drop the late-starting variable, not to impute decades of it.

---

## 5. Pipeline, step by step

The order below is inferred from the original README. **[confirm in code: function names and exact order]**

1. **Load.** Read every CSV in `data/raw/`, parse dates, and coerce values to numbers.
2. **Merge flavours.** For each variable, combine the All Year and Current Year files and drop duplicate dates.
3. **Join.** Join all variables on date into one daily table.
4. **Trim.** Start the table at the latest variable start date. Print each variable's start date.
5. **Climatology.** Compute the seasonal average maximum temperature for each day of the year.
6. **Target.** Next-day maximum temperature minus that seasonal average (an anomaly).
7. **Features.** Lags 0, 1 and 2 of each variable, pressure change and day of year (see [Section 6](#6-target-and-features)).
8. **Split.** Last 730 days are the test set. Everything before is training.
9. **Fit and compare.** Persistence, Ridge regression and gradient boosting.
10. **Select.** Pick the better model on the test set (see the caveat in [Section 11](#11-known-limits)).
11. **Forecast.** Predict the day after the last date in the data, add the seasonal average back, and compare to `ALERT_AT`.
12. **Export.** Write `demo/forecast.js`.

---

## 6. Target and features

### 6.1 Target

$$
y_t = T^{\max}_{t+1} - \overline{T}^{\max}_{\mathrm{doy}(t+1)}
$$

where $T^{\max}_{t+1}$ is tomorrow's HKO maximum temperature and $\overline{T}^{\max}_{\mathrm{doy}}$ is the seasonal average maximum for that day of year. Forecasting the anomaly removes the strong seasonal cycle so the model spends its capacity on day-to-day weather.

The predicted temperature is recovered as

$$
\hat{T}^{\max}_{t+1} = \hat{y}_t + \overline{T}^{\max}_{\mathrm{doy}(t+1)}
$$

**[confirm in code]**
- How the seasonal average is computed: a raw day-of-year mean, a smoothed curve (rolling window or harmonics), or something else.
- Whether it is computed **on training data only**. If it uses the test years, that is mild leakage and should be fixed.
- How 29 February is handled.

### 6.2 Features

For each variable $v$ and lag $k \in \{0, 1, 2\}$: $v_{t-k}$ (today, yesterday and the day before).

Plus:
- **Pressure change:** $p_t - p_{t-1}$ **[confirm in code: one-day difference, or another span]**
- **Day of year:** **[confirm in code: raw integer or sine and cosine encoding]**. Sine and cosine is preferred because it keeps 31 December next to 1 January.

All features use only data available at the end of day $t$. Do not add anything measured on day $t+1$.

---

## 7. Models and evaluation

### 7.1 Models compared

| Model | Description | Role |
|---|---|---|
| Persistence | Tomorrow's max equals today's max (equivalently, today's anomaly carried forward **[confirm in code]**) | Baseline. Any model must beat it to be worth using. |
| Ridge | Linear regression with L2 penalty | Simple, stable, interpretable |
| Boosting | Gradient-boosted trees **[confirm in code: scikit-learn `GradientBoostingRegressor`, `HistGradientBoostingRegressor`, or XGBoost/LightGBM]** | Captures non-linear effects |

### 7.2 Split

Time-based, not random. The last 730 days (about two years) are the test set. Random splits would leak information between neighbouring days and inflate scores.

### 7.3 Metrics

**[confirm in code: which metrics are printed today]**. The set below is what the project should report. Items not yet printed by the script are worth adding.

Temperature accuracy, in °C on the test set:
- **MAE** (mean absolute error), the headline number.
- **RMSE**, which punishes large misses.
- **Skill versus persistence:** $1 - \mathrm{MAE}_{\mathrm{model}} / \mathrm{MAE}_{\mathrm{persistence}}$.

Very hot day detection, treating "observed max of 33°C or more" as the event and "predicted max of `ALERT_AT` or more" as the alert:

| | Observed very hot | Observed not very hot |
|---|---|---|
| Alert | hit $a$ | false alarm $b$ |
| No alert | miss $c$ | correct negative $d$ |

- **Probability of detection (hit rate):** $a / (a + c)$. The priority metric for a safety product.
- **False alarm ratio:** $b / (a + b)$. Too high and users stop trusting alerts.
- **Critical success index:** $a / (a + b + c)$.
- Report the counts $a, b, c, d$ as well as the ratios, because very hot days are rare outside summer and small counts make ratios noisy.

Also useful: MAE restricted to May to October, when alerts matter.

---

## 8. Alert logic

| Constant | Value | Meaning |
|---|---|---|
| Very hot day threshold | 33°C | HKO's climatological definition of a very hot day (maximum temperature of 33°C or above). **Verified** on the HKO climate change page, see [References](#17-references). |
| `ALERT_AT` | 32 | Predicted maximum at which the alert fires, one degree below the threshold |

The one-degree margin is deliberate. It trades more false alarms for fewer missed hot days, because a missed hot day costs more for older people than an unnecessary warning.

`ALERT_AT` is defined in `pipeline.py` **[confirm in code: as a module-level constant]**. If you change it, re-run the pipeline and report the new hit rate and false alarm ratio, not just MAE.

Do not confuse the 33°C climatological definition with HKO's **Very Hot Weather Warning**. The warning is issued by forecasters using their own judgement and criteria, not by a fixed 33°C rule. **[unverified: read HKO's page on the Very Hot Weather Warning before quoting how it is issued]**

---

## 9. Output: `forecast.js`

`pipeline.py` writes `demo/forecast.js`, which the demo page loads with a plain `<script>` tag. Using a `.js` file rather than `.json` lets the page work when opened straight from disk (`file://`), where browsers block `fetch` of local JSON.

**[confirm in code: the actual variable name and fields]**. The intended contract is:

```js
// Generated by pipeline.py. Do not edit by hand.
const FORECAST = {
  generated_at: "2026-11-30T12:00:00+08:00", // when the pipeline ran
  last_data_date: "2026-10-31",             // last day of observed data
  forecast_date: "2026-11-01",              // the day being forecast
  predicted_max_c: 27.4,                    // predicted maximum temperature
  seasonal_avg_max_c: 26.8,                 // climatology for forecast_date
  alert_at_c: 32,                           // ALERT_AT
  very_hot_threshold_c: 33,
  alert: false,                             // predicted_max_c >= alert_at_c
  model: "ridge",                           // selected model
  test_metrics: { mae_c: 1.1, rmse_c: 1.4, pod: 0.8, far: 0.3 } // example values only
};
```

The values above are placeholders, not results. If the real file differs, update this section to match the code, not the other way round, unless you are deliberately changing the contract (in which case update `pipeline.py`, the demo page and this section together).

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

- **Not live.** The daily files update roughly monthly, so the "latest" forecast is for the day after the last data date, which can be weeks ago.
- **Optimistic test scores.** The better model is picked on the test years, so the test numbers are slightly optimistic. A clean fix is a three-way split: train, validation (for selection and tuning), test (reported once).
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
4. **`data/raw/` is not in the repo.** That is intended, but the script should fail with a clear message listing the expected variables if the folder is missing or empty. **[confirm in code: current behaviour]**

---

## 13. Open questions to resolve in the code

Whoever next reads `pipeline.py` should answer these, then delete the **[confirm in code]** markers above:

- [ ] Function names and their order (Section 5).
- [ ] How files are matched to variables, and what happens to an unknown file (4.4).
- [ ] Handling of `***`, blanks, `Trace` and the completeness flag (4.5).
- [ ] How the seasonal average is computed, and whether it uses test years (6.1).
- [ ] Day-of-year encoding and pressure change span (6.2).
- [ ] Which boosting library (7.1).
- [ ] Which metrics are printed (7.3).
- [ ] Exact name and fields of the object in `forecast.js` (9).
- [ ] Random seeds set for reproducibility.
- [ ] Python version used.
- [ ] Whether `requirements.txt` pins versions.

---

## 14. Roadmap

Ordered by what most helps the January 2027 mid-term review. Items 1 to 4 are small and should come first.

1. **Fix the repository inconsistencies** in Section 12.
2. **Clean evaluation:** add a validation split for model selection, and print hit rate, false alarm ratio and the contingency counts alongside MAE.
3. **Hot nights:** add a second target for next-day minimum temperature and flag nights of 28°C or above.
4. **Multi-day lead:** forecast 2 to 3 days ahead, since a provider needs time to call or visit.
5. **Live inputs:** replace the monthly files with HKO's open data API for current observations and HKO's own multi-day forecast as a feature. **[unverified: check the HKO Open Data API documentation for available endpoints and terms of use]**
6. **Indoor heat estimate:** model indoor temperature from outdoor forecast plus home characteristics (floor, orientation, insulation, air conditioning) and, where available, a cheap indoor sensor. This is the main product differentiator against outdoor-only alerts.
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
- Keep constants (`ALERT_AT`, the 33°C threshold, test length 730 days, lags) as named module-level constants near the top of the file.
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

The heat forecast on Today is a weather-app style card:

- **Colour follows the temperature**, not just the level: blue when cool, amber when warm, orange to deep red as it gets hotter (`heatRGB()` in the script). The same colour tints the page background, the week view and the tablet.
- **A drawn Hong Kong scene** (Lion Rock style ridge, tower blocks, sun): the sun grows and the heat haze appears on hot days; clouds show on mild days.
- **Big number:** the predicted indoor maximum when an indoor forecast exists, otherwise the outdoor maximum. One word under it: Very hot / Hot / No heat risk.
- **One plain sentence**, for example "Hottest indoors 13:00 to 22:00. Fan or air conditioning on."
- **Hourly row** (06:00 to 23:00), current slot underlined.

**Home screen (tablet):** the top third is a drawn sky in the day's heat colour with a big clock, the indoor temperature and the voice button, and the day's heat in one word ("今天酷熱 / Very hot"). Below it, one short message with a big icon (hot day, check-in request, reminder, help sent, checked in), the big green **我沒事 I'm OK** button and the **我需要幫助 I need help** button.

**Today tab** is kept short and visual: status (avatar with a tick, clock or warning), the check button, the heat card, the last three log entries with an icon each (tap to show all), and the forecast notes and accuracy folded into "About this forecast". The heat card's advice is shown as chips with a picture each, for example a clock with "Hottest 13:00–22:00" and a fan with "Fan or AC on"; the strings are split at " · ".

**Indoor forecast (planned field, `ai` branch).** `pipeline.py` does not write this yet. The page reads it when present:

```js
indoor: { hours: [24 numbers, °C for 00:00 to 23:00 on the forecast date], max_c: 33.1 }
```

Indoor levels are provisional until the team agrees thresholds: very hot at 32°C or more, hot at 29°C or more. (WHO Europe heat-health guidance suggests keeping indoor temperatures below 32°C by day; **[unverified: confirm source and threshold]**.) The day's risk is the worse of indoor and outdoor, and automatic check-ins run when that is very hot. Without `indoor`, the card shows the outdoor forecast and says an indoor forecast needs a home sensor. **Make today very hot** includes a sample indoor curve, labelled as a sample.

## B.5 Family account, setup and privacy

**One account per family.** The first time the app opens it walks through four steps:

1. **Create the family account:** family name, your name and your role (Mum, Dad, Grandma, Grandpa, Daughter, Son, Grandchild, Helper, Family member).
2. **How Hylas helps, and consent:** what is kept, where, who sees it, and how to delete it. Both boxes must be ticked: the person looked after knows and agrees, and you have read how data is used.
3. **Who you look after:** their role, name (optional; the role is used if empty) and phone.
4. **About their home** (can be skipped): floor, which way the windows face, cooling, and whether they live alone.

The **Family** tab starts with a picture of the family (the person looked after, a heart, and the family members' avatars), then one row per topic: family members, the person we look after, check-ins and reminders, about the home, link phones, alerts on this phone, privacy. Each row has a coloured icon and a one-line summary (for example "Higher heat risk · 4 reasons", "Only on this phone"); the form opens when the row is tapped. **Photos (optional).** Tap a family member's face, or the photo spot under "The person we look after", to pick a photo from the camera or gallery. It is cropped to a 160-pixel square JPEG (a few KB), saved with the family's shared state (so linked phones see it) and shown in the family picture, the member list and the Today status. "Remove photo" brings the initial back. Without a photo, each person keeps a coloured initial. Under **Family** you can add and remove family members, pick **who is using this phone** (saved per device, so one login works for everyone), edit the person looked after and their home, and **delete the account and all data** (tap twice). The home details show a short heat-exposure note, for example "Top-floor flats heat up most under the roof"; they are stored for the future indoor model and do not change the forecast yet.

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
