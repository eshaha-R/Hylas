# Model update, 13 December 2026: summary for the team

## In one minute

- **Tomorrow's temperature forecast got a bit more accurate** (average error 0.884 → 0.859 °C) and gives **8 fewer false alarms** over 3 summers, by adding a sunshine forecast.
- **New: a forecast for each of 33 areas of Hong Kong**, so a family in Sheung Shui no longer gets the city-centre forecast. **40% fewer false alarms**, but some cooler coastal areas now miss more hot days.
- **New: hot-night warnings** (nights that stay at 28 °C or above).
- **The city-centre forecast is close to as good as it can get** with free data. The big wins left are **inside the home**: an indoor sensor reading cut the error by more than half in a test on real homes.
- **The app does not show the new forecasts yet** (job for the `ui` team, see the end).

## Words used here

- **Error**: how many °C the forecast was off, on average. Lower is better.
- **Very hot day**: 33 °C or more (HKO's definition). **Hot night**: the lowest temperature stays at 28 °C or more.
- **Caught / missed**: very hot days we did / did not warn about. **False alarm**: we warned, but it did not reach 33 °C.
- **Test years**: 2024 to October 2026. The model never saw these years while it was being built, so the results are honest. (It was trained on 1992–2020 and tuned on 2021–2023.)
- **GFS**: the free global weather model of the US weather service (NOAA).

## 1. Tomorrow's forecast for Hong Kong (HKO headquarters)

**What changed:** the forecast now also uses GFS's **sunshine forecast**: a sunny day gets hotter than a cloudy one, even when the temperature forecasts are the same.

| Test years | Before | Now |
|---|---|---|
| Average error | 0.884 °C | **0.859 °C** |
| Very hot days caught (of 142) | 131 | 130 |
| False alarms | 102 | **94** |

- It was better in every one of the 6 years checked, so this is not luck.
- **Alert rule unchanged:** warn when the forecast is **31.9 °C or more**. A miss counts as 3 false alarms when this level is chosen, because missing a hot day is worse.
- **Safe to undo:** setting `USE_GFS_SUN = False` in `pipeline.py` gives exactly the old forecast. If the sunshine data is missing on a day, the pipeline falls back to the old forecast automatically.

## 2. New: forecast for each area (33 HKO weather stations)

**Why:** HKO headquarters is in Tsim Sha Tsui. Inland areas are much hotter: Sheung Shui had 305 very hot days in the test years, headquarters 142, The Peak 0. Warning everyone from one station gives the wrong answer for many families.

**How:** each area gets its own correction of the main forecast, learned from that station's past temperatures. One alert level applies to all areas: **32.3 °C** forecast for that area.

| Test years, all 33 areas together | One forecast for everyone (before) | Forecast per area (now) |
|---|---|---|
| Average error | 1.33 °C | **1.12 °C** |
| Hot days caught (of 4,743 area-days) | 4,075 | 3,977 |
| Missed | 668 | 766 |
| False alarms | 3,203 | **1,921** (−40%) |

**Trade-off to know about:** misses shift between areas.
- Hot inland areas miss far fewer: Sheung Shui 92 → 23, Yuen Long 77 → 21, Ta Kwu Ling 46 → 17, airport 38 → 16.
- Cooler coastal areas miss more: Wong Chuk Hang 9 → 49, Stanley 11 → 43. These were caught before only because the city-centre alert went off for them on most warm days. Some were also unusually hot in the test years: Wong Chuk Hang had 104 very hot days in 2024–26 against 50 in 2021–23, which the area correction could not know.

Full table per area: the "Districts" section of [`model_report.html`](model_report.html).

## 3. New: hot-night warning

Nights without relief are dangerous for older people. The pipeline now forecasts **tonight's lowest temperature** from HKO's and GFS's forecasts.

| Test years | Result |
|---|---|
| Average error | 0.64 °C |
| Hot nights caught | 105 of 144 |
| False alarms | 55 |
| Alert level | 27.6 °C or more forecast |

Hot nights are harder to catch than hot days. If we want fewer misses: an alert level of 27.0 °C would catch 138 of 144, with 133 false alarms. That is a decision for the team.

## 4. What we tried that did not help

| Idea | Result |
|---|---|
| Cloud and humidity forecasts (GFS and HKO) | No gain once sunshine is in |
| Words in HKO's forecast ("sunny", "showers"...) | Tiny gain; sunshine does it better |
| Correcting for HKO's mistakes over the last few days | No real gain |
| Adding back our own neural network | No gain |
| Retraining on more recent years | Same result: the model is stable |
| Other ways to compute the "chance of a very hot day" | Same result |
| A separate alert level for each area | Missed more: too few hot days per area to set it |
| Height and distance to the sea of each area | Helps places with **no** weather station (1.35 → 1.19 °C); not needed where a station exists |
| Today's temperature at each area's station | Best area result (1.07 °C against 1.14 without it, in the same test), but needs HKO's live data read every afternoon. Possible later |

**Conclusion:** each of these changed the error by about 0.01 °C or less. The city-centre forecast is close to its limit with free data. The one outside source that could still help is the European weather model (ECMWF), which we cannot download from our setup yet.

## 5. Indoor temperature: first test on real homes

No free indoor data from Hong Kong homes exists, so we used an open dataset from **43 homes of people aged 65+ in Bath, UK** (University of Bath, CC BY 4.0). Task: forecast tomorrow's highest temperature indoors.

| | Error | Indoor hot days caught (of 301) |
|---|---|---|
| Using only the outdoor forecast | 1.94 °C | 79 |
| Outdoor forecast **+ today's indoor reading** | **0.77 °C** | 239 |

- **The indoor sensor is the most valuable thing we can add.** It works even in homes the model has never seen.
- Homes differ a lot: some heat up 3 times more than others when it gets hot outside.
- Caution: UK homes have no air conditioning and milder summers. These are lessons, not Hong Kong numbers. Our own physics model, `indoor.py` (README 7.14), has only been tested on simulated homes.

## 6. Data to collect in the pilot (besides indoor temperature)

1. **District or nearest street of each home.** This picks the right area forecast. Most important.
2. **Indoor humidity.** Most sensors record it anyway; it matters for heat stress.
3. **Home details:** floor (top floor or not), which way the windows face, air conditioning (has it, when it is used). The app already asks.
4. **Sensor setup:** a reading every 10 minutes, ideally in the bedroom, away from direct sun.
5. **When the AC is on**, if a smart plug or the sensor can record it (optional).
6. **Alert log:** each alert sent, whether the family replied, any health events. This shows the service works.

All weather data we use is free and open; nothing needs to be bought.

## 7. For the app team (`ui` branch)

- **Urgent:** `demo/forecast.js` was deleted on `ui` in the commit "'I need help' escalation in test mode" (f2b375d), probably by accident, so the live app may show "No forecast". It is back on `main`; please restore it on `ui`.
- **New in `demo/forecast.js`**, not shown in the app yet. Existing fields are unchanged.
  - `districts`: forecast, alert and chance of 33 °C for each area.
  - `hot_night`: tonight's lowest temperature and alert.
  - `gfs_sun`: the sunshine forecast used.
  - Exact format: README Part A, section 9.

## 8. How to refresh the forecast

```
python fetch_forecasts.py   # HKO's forecasts (a few minutes)
python fetch_gfs.py         # NOAA GFS: max, sunshine, min (first run about 30 minutes, then seconds)
python fetch_data.py        # HKO station data for areas and hot nights (about 2 minutes, monthly)
python pipeline.py          # writes demo/forecast.js and reports/model_report.html
```

More detail: README Part A, sections 7.15 to 7.19.
