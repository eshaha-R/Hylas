# Model update, 14 December 2026: fewer false alarms (summary for the team)

## In one minute

- **The area forecasts got better:** average error **1.12 → 1.01 °C**, **344 fewer false alarms** (−18%) and **44 fewer missed hot days** over 3 summers, across 33 areas.
- How: each area's forecast now also uses **wind** (sea breeze), **today's temperature at that area's station**, HKO's **chance of rain**, **sunshine** and the **time of year**.
- **The city-centre forecast is unchanged** (0.859 °C, 94 false alarms). Better weather models (a 31-run ensemble, a later GFS run, the European ECMWF model) were tried and **did not reduce false alarms** without adding misses.
- **The biggest remaining cut is a design choice for the app:** two levels, "watch" and "alert". Tested: **false alerts 94 → 37, no extra misses** (section 3).

## Words used here

- **Error**: how many °C the forecast was off, on average. Lower is better.
- **Very hot day**: 33 °C or more. **Caught / missed**: very hot days we did / did not warn about. **False alarm**: we warned, but it did not reach 33 °C.
- **Area-days**: one area on one day. 33 areas × about 1,000 test days, of which 4,743 were very hot at that area.
- **Test years**: 2024 to October 2026, never seen while building the model. Choices were made on 2021–2023 only.

## 1. Area forecasts: what changed

| Test years, 33 areas together | City-centre forecast for everyone | Area forecast, 13 Dec | **Area forecast, now** |
|---|---|---|---|
| Average error | 1.33 °C | 1.12 °C | **1.01 °C** |
| Very hot area-days caught (of 4,743) | 4,075 | 3,977 | **4,021** |
| Missed | 668 | 766 | **722** |
| False alarms | 3,203 | 1,921 | **1,577** |

What each new input brings (added alone to the 13 December version, test error): wind 1.12 → 1.08, today's station reading → 1.04, chance of rain → 1.10, time of year → 1.09, sunshine → 1.10. Together: 1.01.

- **Coastal areas improved most.** The 13 December version missed more there: Wong Chuk Hang 49 → **36** missed, Stanley 43 → **28**, Cheung Chau 31 → **21**. Hot inland areas stay good (Sheung Shui 26, Yuen Long 22 missed of about 300 very hot days each).
- **Today's reading** comes live from HKO's "highest since midnight" feed. It is used only when `python fetch_forecasts.py` runs **after 16:00**, before the 18:00 heads-up. Without it, the area forecast uses the other inputs (error 1.05 °C).
- **Wind** comes from the GFS download (`python fetch_gfs.py`), which now also saves the wind. The first run re-downloads everything once (about 30–50 minutes); the old values come out identical.
- **Safe to undo:** each input has an on/off switch in `pipeline.py` (`DIST_SUN`, `DIST_SEASON`, `DIST_RAIN`, `DIST_WIND`, `DIST_TODAY`). All off gives exactly the 13 December numbers.
- Area alert level: **32.4 °C** forecast for that area (was 32.3).

## 2. City-centre forecast: tried, not adopted

| Tried | Result |
|---|---|
| NOAA's ensemble (31 versions of GFS): average and spread | Error 0.849 instead of 0.859, but **no fewer false alarms** for the same number caught |
| GFS's later run (ready about 17:30) | Same: fewer false alarms at some settings, more at others |
| European model ECMWF (free data from 2023) | Under 0.01 °C better |
| Holding back an alert when the ensemble is unsure | More false alarms and more misses |

Why: on days forecast at 32–33 °C, the weather really can go either way. **Of the 94 false alarms, 57 reached 32–33 °C and none stayed below 30 °C.** No free data separates them better.

The alert level is a trade-off. Same forecasts, test years:

| A miss counts as | Alert at | Caught (of 142) | Missed | False alarms |
|---|---|---|---|---|
| **3 false alarms (now)** | 31.9 °C | 130 | 12 | 94 |
| 2 false alarms | 32.4 °C | 117 | 25 | 51 |
| 1 false alarm | 33.2 °C | 71 | 71 | 13 |

Halving false alarms would mean 13 more missed very hot days, so the rule is unchanged.

## 3. For the app team: "watch" and "alert"

`forecast.js` already has what is needed (`pred`, `alert_at`, `chance_very_hot`). Suggested rule, tested on 2024–2026:

- **Watch** (gentle: "it will be hot, keep water ready"): forecast ≥ `alert_at` (31.9 °C).
- **Alert** (call / check-in): `chance_very_hot` ≥ 40%.

| Test years | One level (now) | Watch + alert at 40% | Watch + alert at 50% |
|---|---|---|---|
| Alerts that were false | 94 | **37** | 26 |
| Very hot days given only a "watch" | 0 | 24 | 46 |
| Very hot days missed entirely | 12 | 12 | 12 |

Nothing more is missed entirely; days move from "alert" to "watch". Which cut-off to use is a product decision (families, providers).

## Where to look

- Per-area numbers: "Districts" section of [`model_report.html`](model_report.html).
- Details: README Part A, sections 7.20 (area inputs) and 7.21 (false alarms).
- Still for the `ui` team: `demo/forecast.js` is missing on `ui` (see the 13 December summary), and the app does not show area forecasts or hot nights yet.
