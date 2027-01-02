# Changelog: `ai` branch (forecast and indoor models)

One entry per commit, newest first: what changed and what improved on the previous version, in one or two sentences. Each commit adds its own entry. Error figures are test-year mean absolute error (2024 to October 2026) unless stated; details in README Part A, Section 7.

## 2027-01-03

- **Daily experiment log, 2027-01-03 (GFS's land points for the station difference in the district lines, not adopted).** Tried GFS's district difference from the land points only (inverse-distance or nearest), the land-only difference beside `gd`, GFS's land-minus-sea contrast and contrast × `gd`: land-only is worse (0.978 → 0.990 °C); the best on validation (contrast × `gd`, 0.9711 → 0.9694 °C) cuts test error to 0.976 °C but misses 11 more very hot station-days (376 → 387); model unchanged.
- **Refresh the forecast for 4 January.** Data refetched (HKO bulletin of 3 January, GFS to the 12 UTC run of 2 January, used early because today's 00 UTC run is not out yet): live model HKO + GFS + sunshine + GFS over land, 20.0 °C for 4 January 2027; test scores unchanged (0.847 °C, 128 caught / 14 missed / 86 false alarms; districts 0.978 °C).

## 2027-01-02

- **Daily experiment log, 2027-01-02 (time of year in the headquarters line, not adopted).** Tried a hot-season flag, the time of year (one or two harmonics) and their products with GFS and HKO in the headquarters line: the best on validation (flag + GFS × flag, 0.867 → 0.860 °C) gains only 0.004 °C on test (within noise), worsens the hot-day bias (−0.62 → −0.65 °C) and is worse at the same operating points (false alerts 538 → 544, watch-only days 1,810 → 1,842); model unchanged.
- **Refresh the forecast for 3 January.** Data refetched (HKO bulletin of 2 January, GFS to the 12 UTC run of 1 January, used early because today's 00 UTC run is not out yet): live model HKO + GFS + sunshine + GFS over land, 17.9 °C for 3 January 2027; test scores unchanged (0.847 °C, 128 caught / 14 missed / 86 false alarms; districts 0.978 °C).

## 2027-01-01

- **Daily experiment log, 2027-01-01 (GFS's hottest maximum over land in the headquarters line, adopted).** Screened 10 ways of adding GFS's grid over Hong Kong to the HKO + GFS + sunshine line; the highest land point was the only one better on validation (0.870 → 0.867 °C) and was adopted in the commit below: headquarters 0.859 → 0.847 °C, districts 0.984 → 0.978 °C, two tiers 386 → 376 missed, 563 → 543 false alerts.
- **GFS's hottest maximum over land in the headquarters line.** `gfs_tmax` at headquarters comes mostly from GFS's sea points, so the HKO + GFS + sunshine line now also takes the highest GFS maximum at the 7 land points of `GFS_DAY1_GRID.csv` (`USE_GFS_LAND`, README 7.26): headquarters error 0.859 → 0.847 °C (better every year), level 31.9 → 32.0 with 128 / 14 / 86 caught / missed / false alarms (was 130 / 12 / 94; fewer false alarms at every same number missed), districts 0.984 → 0.978 °C, two tiers 386 → 376 missed, 563 → 543 false alerts, 1,873 → 1,864 watch-only days.

## 2026-12-31

- **Daily experiment log, 2026-12-31 (GFS wind in the headquarters line, not adopted).** Tried GFS's 10 m wind (u, v, speed, × sunshine, westerly part) and GFS's minimum in the HKO + GFS + sunshine line: wind × sunshine cuts headquarters error 0.859 → 0.846 °C, but the hot-day bias worsens (−0.62 → −0.67 °C), 12 → 17 very hot days missed at its level, no better at the same misses (94 → 96 false alarms), and district error rises 0.984 → 0.990 °C; other variants within noise; model unchanged.
- **Refresh the forecast for 1 January.** Data refetched (HKO bulletin of 31 December, GFS to the 12 UTC run of 30 December, used early because today's 00 UTC run is not out yet): live model HKO + GFS + sunshine, 20.4 °C for 1 January 2027; test scores unchanged (0.859 °C, 130 caught / 12 missed / 94 false alarms; districts 0.984 °C).

## 2026-12-30

- **Daily experiment log, 2026-12-30 (neighbouring stations' difference today in the district lines, not adopted).** Tried the mean of today's station-minus-headquarters difference at the 3 or 6 nearest stations, the mean over all stations (and its spread), and a station's own difference averaged with its neighbours': every variant worse on validation (0.9749 → 0.9752 to 0.9817 °C), test error 0.984 °C at best 0.9835, two-tier counts within noise (missed 383–391, false alerts 550–597), hot-day bias unchanged at −0.67 °C; model unchanged.
- **Refresh the forecast for 31 December.** Data refetched (HKO bulletin of 30 December, GFS to the 12 UTC run of 29 December, used early because today's 00 UTC run is not out yet): live model HKO + GFS + sunshine, 23.9 °C for 31 December; test scores unchanged (0.859 °C, 130 caught / 12 missed / 94 false alarms; districts 0.984 °C).

## 2026-12-29

- **Refresh the forecast for 30 December.** Data refetched (HKO bulletin of 29 December 11:30, GFS to the 00 UTC run of 29 December): live model back to HKO + GFS + sunshine (21.9 °C for 30 December) after the 26 December forecast had fallen back to HKO alone; test scores unchanged (0.859 °C, 130 caught / 12 missed / 94 false alarms; districts 0.984 °C).
- **Use an earlier GFS run when today's is not out yet.** A forecast made before about 11:30 HKT (like the one for 26 December) used to drop GFS and fall back to HKO alone; it now takes GFS from the newest earlier run (`GFS_DAY1_EARLY.csv`, today only). On the test years the 18 or 12 UTC run of the day before gives 0.867 °C instead of 0.914 °C at headquarters (missed 12–13 instead of 8, false alarms 99–104 instead of 135) and 1.00 instead of 1.17 °C in the districts (two tiers missed 371–386 instead of 620); the 00 UTC history and all test scores are unchanged.
- **Daily experiment log, 2026-12-29 (HKO's day-night range and humidity in the district lines, not adopted).** Tried HKO's forecast maximum minus minimum, its forecast minimum and its humidity in the district lines: best validation gain 0.9749 → 0.9747 °C (noise), test 0.984 °C unchanged, two-tier misses 386 → 376 within the daily spread of null variants, only 11 of 33 stations better, hot-day bias unchanged at −0.67 °C; model unchanged.

## 2026-12-28

- **Daily experiment log, 2026-12-28 (sunshine × wind in the district lines, not adopted).** Tried sea-breeze interactions (sunshine × wind speed, × onshore/offshore wind, × calm, and squared wind terms) in the district lines: validation error at best 0.9749 → 0.9746 °C (noise), two-tier counts within noise or false alerts up 1.6%, hot-day bias unchanged at −0.67 °C; model unchanged.

## 2026-12-27

- **Daily experiment log, 2026-12-27 (HKO's forecast trend, not adopted).** Tried HKO's day-after-tomorrow minus tomorrow maximum from the same bulletin as an input to the headquarters and district lines: worse on validation everywhere (headquarters 0.8699 → 0.8704 °C, districts 0.9749 → 0.9756 °C or more), weight about zero at headquarters, test counts within noise; model unchanged.

## 2026-12-26

- **Daily experiment log, 2026-12-26 (today's district difference × chance of rain, adopted).** Tried scaling today's station-minus-headquarters difference by tomorrow's chance of rain, sunshine or wind; the rain version, chosen on validation, was adopted (station error 0.986 → 0.984 °C, two-tier missed 391 → 386, false alerts 571 → 563, false alerts at the same very hot days alerted 571 → 552). No further model change.
- **District lines: today's difference × tomorrow's chance of rain (DIST_TODAY_RAIN).** Each district line also takes today's station-minus-headquarters difference times HKO's chance of rain for tomorrow, so a showery tomorrow leans less on today's local difference. Station error 0.986 → 0.984 °C; two tiers (32.0 / 33.0, unchanged): missed 391 → 386, false alerts 571 → 563, watch-only days not very hot 1,885 → 1,873.

## 2026-12-25

- **Daily experiment log, 2026-12-25 (robust district lines, not adopted).** Tried fitting each district line to absolute error (Huber, chosen on validation, or the median) instead of squared error, so showery days pull the lines down less: station error 0.986 → 0.984 °C and two-tier false alerts 571 → 488 at the levels chosen, but only because the alert level moved up to 33.1 °C; watch-only days rose 1,885 → 1,984 and at the same levels false alerts rose 571 → 594, so it is the same trade-off. No model change.

## 2026-12-24

- **Daily experiment log, 2026-12-24 (warm-season district lines, not adopted).** Tried giving each district station a separate line for May to October and for the rest of the year: two-tier misses 391 → 346 and false alerts 571 → 499 (error 0.986 → 0.983 °C), but watch-only days rose 1,885 → 2,121 and at equal operating points it is the same trade-off (false alerts at the same very hot days alerted 571 → 567), with validation error worse (0.977 → 0.983 °C). No model change.

## 2026-12-23

- **Daily experiment log: GFS soil moisture, not adopted.** Tried GFS's forecast soil moisture over Hong Kong (top 10 cm and 10 to 40 cm), on the idea that dry ground makes hot days hotter: at headquarters no gain (validation 0.870 → 0.871 °C or worse); in the districts station error 0.986 → 0.982 °C and two-tier misses 391 → 366, but false alerts 571 → 581 (+1.8%, beyond the 1% allowance), and the weights point the wrong way physically, so not adopted. No model change.

## 2026-12-21

- **Daily experiment log: GFS upper-air temperature, not adopted.** Tried adding GFS's 925 hPa temperature and 500 hPa height (chosen on 2021 to 2023 over 850 / 925 hPa and 500 hPa) to the headquarters line: test error 0.859 → 0.838 °C (district 0.986 → 0.976), but almost all of it in winter; at headquarters misses rose 12 → 20 with no fewer false alarms at the same misses, and district false alerts rose 571 → 589. No model change.

## 2026-12-20

- **Daily experiment log: HKO's earlier forecast, not adopted.** Tried adding HKO's two-day-ahead forecast for the same day to the headquarters line, so it could use how HKO's forecast was revised: weight 0.02, validation error 0.870 → 0.871 °C, test 0.859 °C unchanged, districts 0.986 °C unchanged, two tiers 391 → 389 missed and 571 → 572 false alerts (noise); the one-level counts only moved along the same trade-off. No model change.
- **Retrain tomorrow's forecast on all the latest data.** The live headquarters and district lines, and their alert levels, are now refitted every run on every day from 2021 to the latest observation (district lines: 2,038 days instead of 986), and `fetch_data.py` adds HKO's newest headquarters maximum; test scores unchanged. Walk-forward check (each test year refitted on all years before it): district error 0.986 → 0.980 °C (2026: 0.970 → 0.949), two tiers 391 → 336 missed, 571 → 573 false alerts, 1,885 → 2,081 watch-only days not very hot (README 7.24).
- **Model report: big numbers and charts, less text.** The report now opens with four headline numbers and a bar chart of average error per model, and districts and hot nights lead with big numbers; explanations and full tables fold under "Details". Visible text 2,307 → about 355 words; same data, no model change.
- **District forecasts: same history whether or not GFS is out yet.** Districts are now fitted on the history of the model chosen on validation (HKO + GFS + sunshine) instead of tonight's live model, which is HKO alone when the pipeline runs before GFS publishes. Without tomorrow's GFS the districts went from station error 0.986 to 1.013 °C and the levels moved; now both cases give 0.986 °C, 685 missed / 1,536 false alarms, two tiers 391 / 571 / 1,885 (README 7.16).
- **Daily experiment log: GFS minus HKO rechecked, not adopted.** Adopting the 18 December district input as the team asked, the rerun with GFS present showed no gain (station error 0.986 → 0.987 °C, two-tier misses 391 → 401): it had only looked good because the 17 to 20 December runs fitted the districts on the HKO-only history (GFS for tomorrow was not yet published at run time). Logged; no model change.
- **Daily experiment log, 2026-12-20.** Tried adding GFS's station-minus-headquarters difference for today to each district line, so it keeps only the part of today's difference GFS did not expect: validation error 1.0130 → 1.0150 °C (worse), test 1.013 → 1.012 °C, two tiers 333 → 328 missed and 620 → 615 false alerts (within noise), so not adopted.

## 2026-12-19

- **Daily experiment log, 2026-12-19.** Tried correcting each district by its own error over a past window (120 days, ending 62 days back because the station files arrive monthly, weight 0.25, chosen on 2021 to 2023): station error 1.013 → 1.008 °C, but misses 586 → 539 came with false alarms 1,932 → 2,017 (two tiers: 333 → 310 missed, 620 → 663 false alerts) and no change at the same number missed (2,925 → 2,926), so not adopted.

## 2026-12-18

- **Daily experiment log, 2026-12-18.** Tried adding GFS minus HKO at headquarters to each district line: station error 1.013 → 0.987 °C and 8 to 12% fewer false alarms at the same number missed, but at the levels today's rules choose, misses rise (two tiers 333 → 404), so not adopted; with levels held at today's validation misses it would give 332 missed, 556 false alerts (was 620). The decision is left to the team.

## 2026-12-17

- **Daily experiment log, 2026-12-17.** New `reports/experiment-log.md` (listed in CLAUDE.md). Tried shrinking each district line toward one shared line: best on validation 1.0130 → 1.0120 °C, but on test 1.013 → 1.016 °C and 1,932 → 1,949 false alarms at about the same misses, so not adopted. Today's baseline with fresh station files is 1.013 °C, 586 missed, 1,932 false alarms (15 Dec: 0.986, 685, 1,536).

## 2026-12-16

- **District forecasts: two tiers (watch and alert).** Each district now also gets a watch from 32.0 °C and an alert from 33.0 °C (both chosen on 2021 to 2023), in `forecast.js` as `tier`: test missed 685 → 391 and false alerts 1,536 → 571, both under the targets, at the cost of 1,885 watch-only days that were not very hot. Also tried, none better than the live line (README 7.23): per-station chance alerts, weighted and quantile lines, logistic and boosted classifiers, and 7 more GFS fields at each station; the one-level `al` is unchanged.

## 2026-12-15

- **District forecasts: add GFS's maximum at each station.** `fetch_gfs.py` also saves GFS's maximum on a 4 × 4 grid over Hong Kong (`GFS_DAY1_GRID.csv`), and each district line uses GFS at the station minus at headquarters: station error 1.007 → 0.986 °C (now under 1 °C), missed 722 → 685, false alarms 1,577 → 1,536. Also tried, not adopted: yesterday's and the minimum's station difference, GFS sunshine at the station, one boosted-tree model for all stations; the asked targets (under 500 missed and 1,000 false alarms) are not reached with one alert level (about 2,000 false alarms at 500 missed), README 7.22.

## 2026-12-14

- **Team summary of the 14 December update.** New `reports/model-update-2026-12-14.md`: the area-forecast gains (1.12 → 1.01 °C, 1,921 → 1,577 false alarms), what was tried for the city-centre forecast, and the watch/alert rule for the app team (94 → 37 false alerts, no extra misses). Documentation only.
- **Headquarters false alarms: ensemble, later GFS run, ECMWF and two tiers tested (README 7.21).** None of NOAA's GEFS ensemble mean or spread, the 06 UTC GFS run or ECMWF open data cut false alarms at the same number of very hot days caught (best test error 0.849 vs 0.859 °C, but e.g. 96 vs 94 false alarms at 130 caught), so the live model stays. Documented the trade-off (a miss counted as 2 false alarms: 51 false alarms but 25 misses) and a two-tier watch/alert that cuts false alerts 94 → 37 with no extra misses, for the app team to decide. Documentation only.
- **District forecasts: add sunshine, season, chance of rain, wind and today's reading.** Each district line now also uses GFS sunshine, the time of year, HKO's chance of rain, GFS 10 m wind and today's station-minus-headquarters maximum (live from HKO's since-midnight feed after 16:00): station error 1.117 → 1.007 °C, misses 766 → 722, false alarms 1,921 → 1,577 (−18%); at the same number caught, 23% fewer false alarms. `fetch_gfs.py` gains wind (old file refetched, other values unchanged), `fetch_forecasts.py` saves today's readings; each input has a switch and all off gives the old numbers exactly. Headquarters forecast unchanged (0.859 °C, 130 / 12 / 94).

## 2026-12-13

- **Team summary rewritten in plain language.** Same facts, now with a one-minute overview, a glossary and short sections per change, plus the alert levels, the hot-night trade-off and the urgent note for the app team. Documentation only.
- **Team summary of the 13 December model update.** New `reports/model-update-2026-12-13.md`: one page on what worked, what didn't, the indoor test on open data and what data to collect in the pilot. Documentation only; the model is unchanged.
- **Add GFS sunshine to the live forecast, district forecasts and hot nights.** Live model now HKO + GFS + GFS sunshine: error 0.884 → 0.859 °C, false alarms 102 → 94 (caught 131 → 130), better in all six years. New in `forecast.js`: tomorrow's maximum and alert for 33 districts (station error 1.33 → 1.12 °C, 40% fewer false alarms, 15% more misses, moved from hot inland to cool coastal districts) and a hot-night forecast (0.64 °C, 105 of 144 hot nights caught). Tried and not adopted: GFS cloud and humidity, HKO humidity and weather words, recent-error correction, refitting on more years, other chance calibrations (README 7.18); first indoor test on open data from 43 UK elderly homes (7.19).
- **Indoor model: corrected the stated example.** The docs said a top-floor west-facing flat peaks 2–3 °C above outdoors on a sunny 33 °C day; the model actually gives about 33.7 °C (low-floor north-facing: 32.3 °C). Numbers unchanged, only the description fixed.

## 2026-12-11

- **Merged `main` (with the `ui` work) into `ai`.** README Part A from `ai` and Part B from `ui` combined into one file, and one CLAUDE.md for both, so `ai` can merge into `main`.
- **Changelog renamed to `CHANGELOG-ai.md`.** So the `ai` and `ui` changelogs can both live in `main` without clashing.
- **CLAUDE.md: keep answers short.** Records the user's request for short replies with only the key facts.
- **Changelog added.** This file, filled in for every commit not yet in `main`, and a CLAUDE.md rule that each commit adds its own entry; CLAUDE.md now uses the private noreply commit address, like `ui`.
- **60c6dec Indoor model (`indoor.py`).** New: predicts the hour-by-hour temperature inside one flat from the outdoor forecast, sun on each wall and the home details, and refits per home from sensor readings. On 300 simulated flats, the next-day indoor peak error fell from 1.57 °C (outdoor forecast only) to 0.71 °C with home details and 0.65 °C after 3 days of sensor data; simulated homes only, not yet in the app.

## 2026-12-04

- **ef6c353 Why there are many false alarms (README 8.2).** Analysis only: most false alarms were 32–33 °C days or hot spells, and on most of them another HKO station did reach 33 °C.
- **9e1e939 Alert thresholds written down (README 8).** States the alert level for each live model, the outlook and the app's watch band.
- **0926707 HKO + NOAA GFS combined.** Error 0.914 → 0.884 °C, and at the same number of missed very hot days there are fewer false alarms; alert level now chosen by counting a miss as 3 false alarms.
- **a5e416c fetch_gfs.py fix.** Skips a day whose GFS file can't be read instead of stopping the whole download.
- **86dcd2b fetch_gfs.py.** Downloads NOAA GFS's next-day maximum for HKO from the open AWS archive (2021 onwards).
- **22ce22e Daily forecast and 9-day outlook from HKO's newest bulletin.** The live forecast no longer waits for HKO's monthly observation files; days 4–9 are shown as a heads-up, not an alert.

## 2026-12-03

- **e7214f5 Combined with HKO's own forecast.** Error 1.273 → 0.905 °C (our network alone vs ours + HKO); the biggest single improvement so far.
- **c7a7dca fetch_forecasts.py.** Downloads HKO's past 9-day forecasts from data.gov.hk, needed for the step above.
- **3080014 Station data switched off again.** The extra stations helped on validation years but caught 13 fewer very hot days on test years, so they are off by default.
- **93c2b94 TimesFM and AlphaEarth tried, not adopted.** Google's pretrained time-series model beat "tomorrow = today" but not our network (1.48 vs 1.28 °C), and mixing it in added nothing.
- **9219557 HKO minimum and Ta Kwu Ling / Waglan stations as inputs.** Validation error 1.292 → 1.268 °C (switched off later, see 3080014).
- **3055418 Chance of a very hot day.** New output, for example "about a 1 in 2 chance of 33 °C"; the stated chances matched how often it happened on test years.
- **5ec1c99 CLAUDE.md.** Send the visual report on every model update; commit as the repo owner.
- **743ec0b Network averaged over 5 starts; blend added; random forest off.** Error 1.352 → 1.273 °C, our best model alone.

## 2026-12-02

- **3de28ce Alert level chosen on validation years.** Instead of a fixed 32 °C, set to catch 85% of very hot days: 123 of 142 caught instead of 115.
- **ee74dbc Warming trend, dew point and wet bulb.** Error 1.424 → 1.352 °C; very hot days caught 100 → 115 of 142.

## 2026-12-01

- **db29be0 Random forest added for comparison.** Did not beat boosting.
- **7beb120 Neural network (MLP) added for comparison.**
- **79fa8af Hyperparameters tuned on validation years; visual model report.** Tuning no longer touches the test years; `reports/model_report.html` shows the results.
- **e7f1f8b Train / validate / test split by year.** Train before 2021, choose on 2021–2023, test from 2024, so the reported scores are honest.

## 2026-11-30

- **aac2dd9 CLAUDE.md** with project context for AI coding sessions.
- **982664e README split** into Part A (AI) and Part B (UI).
