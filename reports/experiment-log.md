# Daily experiment log (forecast model)

One entry per daily run, newest first: the idea tried, before and after numbers, and whether it was adopted. Test years 2024 to October 2026; everything fitted and every level chosen on 2021 to 2023 only. District counts are summed over the 33 stations (4,743 very hot station-days). "False at 500 missed" slides the one-level alert on the test days until 500 are missed (diagnosis only: it shows whether an idea is really better or only moves along the same trade-off).

## 2027-01-03: GFS's land points for the station difference in the district lines; not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scikit-learn`, `scipy`, `eccodes` and `joblib` installed in this environment first; the HKO archive and GFS seeded from the project's cached copy, so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). Today's 00 UTC GFS run was not out yet, so tomorrow's live forecast used the 12 UTC run of 2 January (`GFS_DAY1_EARLY.csv`): 20.0 °C for 4 January. Today's readings were fetched at 03:10 HKT, before 16:00, so not used. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as yesterday: headquarters test error 0.847 °C, level 32.0 °C: 128 very hot days caught, 14 missed, 86 false alarms. Districts: station error 0.978 °C; one level 32.3 °C: 590 missed, 1,723 false alarms; two tiers 32.0 / 33.0 °C: 376 missed entirely, 543 false alerts, 1,864 watch-only days not very hot.

**Idea: the station difference from GFS's land points.** Half of a missed very hot station-day comes from the station-minus-headquarters difference. `gd` (7.22) is GFS's maximum interpolated bilinearly at the station minus at headquarters, but most stations sit between GFS's sea rows (22.0 and 22.25 °N) and its first land row (22.5 °N), so for the southern and coastal stations `gd` is mostly sea minus sea. Yesterday's headquarters result (GFS's hottest land point helps) suggested the land points carry the city's warming. Variants in every district line, one at a time: `gd` from the 7 land points only (inverse-distance weighted at the station minus at headquarters); `gd` from the nearest land point; the land-only difference added beside `gd`; GFS's land-minus-sea contrast (mean of the 7 land points minus the 9 sea points, the same for every station, each line with its own weight); and that contrast × `gd`. Not tried before: 7.22 and 7.23 used only the bilinear `gd` and other GFS fields at the station; the land points were only used at headquarters (7.26), and the land-minus-sea contrast only in the headquarters screen of 1 January. Fitted on 2021 to 2023 (each year predicted from lines fitted on the other two), levels by the existing rules on validation, scored once on test; headquarters forecast unchanged.

| | Validation error °C | Validation two tiers: missed / false alerts / watch-only not hot | Test error °C | Hot-day bias °C | Two tiers 32.0 / 33.0: missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|---|
| **Live** | **0.9711** | **278 / 891 / 2,085** | **0.9778** | **−0.67** | **376 / 543 / 1,864** | **538** | **1,810** | **590 / 1,723** (32.3) | **2,353 / 2,017 / 1,468** |
| + contrast × `gd` (best on validation) | 0.9694 | 285 / 883 / 2,071 | 0.9755 | −0.66 | 387 / 546 / 1,835 | 531 | 1,823 | 789 / 1,290 (32.5) | 2,369 / 2,008 / 1,472 |
| + land-minus-sea contrast | 0.9708 | 282 / 876 / 2,100 | 0.9742 | −0.65 | 372 / 547 / 1,838 | 536 | 1,780 | 512 / 1,943 (32.2) | 2,327 / 1,981 / 1,472 |
| + land-only difference beside `gd` | 0.9712 | 278 / 897 / 2,073 | 0.9758 | −0.66 | 376 / 552 / 1,831 | 547 | 1,773 | 599 / 1,716 (32.3) | 2,325 / 2,004 / 1,456 |
| `gd` from the land points only | 0.9735 | 284 / 902 / 2,088 | 0.9900 | −0.69 | 381 / 577 / 1,891 | 578 | 1,863 | 700 / 1,538 (32.4) | 2,440 / 2,123 / 1,562 |
| `gd` from the nearest land point | 0.9726 | 282 / 889 / 2,092 | 0.9922 | −0.70 | 391 / 579 / 1,914 | 580 | 1,910 | 700 / 1,526 (32.4) | 2,489 / 2,094 / 1,573 |

**Not adopted.** Replacing `gd` with the land points is clearly worse (test 0.978 → 0.990 °C, false alerts +6%): GFS's sea points are not noise for the coastal stations, they are what those stations are like. The variant chosen on validation (contrast × `gd`, 0.9711 → 0.9694 °C) improves the test error (0.9778 → 0.9755 °C) but misses 11 more very hot station-days under the two tiers (376 → 387, +2.9%), which the rule does not allow, and at the same operating points it is mixed (false alerts at the same very hot days alerted 538 → 531, watch-only days at 391 missed 1,810 → 1,823). The plain contrast looks a little better on test (0.974 °C, 372 missed, fair counts 1 to 2% lower) but gains only 0.0003 °C on validation and raises false alerts 543 → 547, so it would not be picked and the test gain is within the noise seen all week. The hot-day bias barely moves (−0.67 → −0.65 °C): a 25 km grid cannot place the local hot spots. Scripts: `/mnt/project-files/daily-experiments/2027-01-03/` (scratch).

## 2027-01-02: time of year in the headquarters line; not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scikit-learn`, `scipy`, `eccodes` and `joblib` installed in this environment first; the HKO archive and GFS seeded from the project's cached copy, so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). Today's 00 UTC GFS run was not out yet, so tomorrow's live forecast used the 12 UTC run of 1 January (`GFS_DAY1_EARLY.csv`): 17.9 °C for 3 January. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as yesterday after adopting GFS over land: headquarters test error 0.847 °C, level 32.0 °C: 128 very hot days caught, 14 missed, 86 false alarms. Districts: station error 0.978 °C; one level 32.3 °C: 590 missed, 1,723 false alarms; two tiers 32.0 / 33.0 °C: 376 missed entirely, 543 false alerts, 1,864 watch-only days not very hot.

**Idea: a seasonal correction in the headquarters line.** The headquarters line (HKO + GFS + sunshine + GFS over land) has one set of weights and one constant for the whole year, while very hot days are still forecast 0.62 °C too low. If HKO's and GFS's biases differ between summer and winter, a line fitted on every day will pull summer forecasts toward the winter ones. Added to the line, one variant at a time: the time of year (sine and cosine of tomorrow's day of the year); the same with the half-year harmonic too; time of year plus GFS × time of year; plus HKO × time of year as well; a hot-season flag (May to October); and the flag plus GFS × flag. Not tried before: the district lines have had the time of year since 7.20 and a separate warm-season district line was rejected on 24 December, but the headquarters line never had any seasonal input. The new headquarters forecasts feed the district lines (`hq`), so those were refitted on them. Lines fitted on 2021 to 2023 (each year predicted from lines fitted on the other two), levels by the existing rules on validation, scored once on test. Scored through the full pipeline for every variant.

| | HQ validation / test error °C | HQ level: caught / missed / false | HQ false at 12 / 15 / 20 missed | HQ hot-day bias °C | Districts validation / test error °C | Two tiers: missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|---|---|
| **Live** | **0.8668 / 0.8470** | **32.0: 128 / 14 / 86** | **90 / 84 / 63** | **−0.62** | **0.9711 / 0.9778** | **376 / 543 / 1,864** (32.0 / 33.0) | **538** | **1,810** | **590 / 1,723** (32.3) | **2,353 / 2,017 / 1,468** |
| + hot-season flag + GFS × flag (best on validation) | 0.8596 / 0.8433 | 32.0: 128 / 14 / 86 | 89 / 85 / 60 | −0.65 | 0.9705 / 0.9757 | 376 / 532 / 1,889 | 544 | 1,842 | 593 / 1,699 (32.3) | 2,374 / 2,014 / 1,466 |
| + hot-season flag | 0.8637 / 0.8430 | 32.0: 129 / 13 / 87 | 90 / 83 / 63 | −0.60 | 0.9709 / 0.9746 | 368 / 570 / 1,872 | 538 | 1,784 | 572 / 1,747 (32.3) | 2,354 / 2,023 / 1,474 |
| + time of year | 0.8749 / 0.8471 | 32.2: 124 / 18 / 67 | 90 / 81 / 62 | −0.60 | 0.9902 / 0.9770 | 380 / 540 / 1,869 | 528 | 1,806 | 596 / 1,704 (32.3) | 2,346 / 2,005 / 1,466 |
| + time of year, two harmonics | 0.8752 / 0.8450 | 32.3: 121 / 21 / 59 | 90 / 79 / 59 | −0.63 | 0.9963 / 0.9797 | 376 / 536 / 1,860 | 542 | 1,824 | 693 / 1,455 (32.4) | 2,360 / 2,001 / 1,468 |
| + time of year + GFS × time of year | 0.8750 / 0.8454 | 32.3: 120 / 22 / 59 | 92 / 84 / 61 | −0.64 | 0.9931 / 0.9775 | 373 / 529 / 1,866 | 534 | 1,816 | 601 / 1,687 (32.3) | 2,345 / 2,004 / 1,460 |
| + those + HKO × time of year | 0.8766 / 0.8431 | 32.3: 120 / 22 / 57 | 93 / 83 / 62 | −0.65 | 0.9932 / 0.9771 | 377 / 520 / 1,852 | 542 | 1,813 | 616 / 1,671 (32.3) | 2,333 / 2,013 / 1,456 |

Headquarters test gain of the flag + GFS × flag: 0.004 °C, 95% interval −0.000 to 0.008 (paired block bootstrap, 30-day blocks); of the flag alone: 0.004 °C, −0.001 to 0.008. The flag alone gives +0.28 °C from May to October.

**Not adopted.** The variant chosen on validation (hot-season flag + GFS × flag, 0.8668 → 0.8596 °C) gains only 0.004 °C on test, within noise, and does not touch the main weakness: the hot-day bias gets worse (−0.62 → −0.65 °C at headquarters, −0.67 → −0.69 °C at the stations). At the chosen levels two-tier false alerts fall (543 → 532) but watch-only days rise (1,864 → 1,889, +1.3%), and at the same operating points it is worse on both (false alerts at the same very hot days alerted 538 → 544, watch-only days at 391 missed 1,810 → 1,842), so the fewer false alerts are a move along a slightly worse curve. The flag alone does shrink the hot-day bias a little (−0.60 °C) and cuts district misses (376 → 368), but its false alerts rise 5% (543 → 570) with no gain at the same very hot days alerted (538), and it was not the one chosen on validation. The smooth time-of-year terms are worse on validation (0.875 °C): with HKO and GFS already in the line, the seasonal bias left is small, and on the hottest days it is not the season but the day's weather that the forecasts underestimate. Scripts: `/mnt/project-files/daily-experiments/2027-01-02/` (scratch).

## 2027-01-01: GFS's hottest maximum over land in the headquarters line; adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scikit-learn`, `scipy`, `eccodes` and `joblib` installed in this environment first; the HKO archive and GFS seeded from the project's cached copy, so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). Today's 00 UTC GFS run was not out yet, so tomorrow's live forecast used the 12 UTC run of 31 December (`GFS_DAY1_EARLY.csv`). The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as yesterday: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.984 °C; one level 32.3 °C: 582 missed, 1,746 false alarms; two tiers 32.0 / 33.0 °C: 386 missed entirely, 563 false alerts, 1,873 watch-only days not very hot. Live forecast for 2 January: 17.3 °C.

**Idea: GFS's maximum over land, not over the sea.** `gfs_tmax` is GFS's maximum interpolated at headquarters (22.302 °N), about 79% from GFS's 22.25 °N row, which is all sea in GFS's 25 km land mask (`LAND` field, downloaded on 23 December). A sea point barely warms on a hot afternoon, while headquarters is in the city. `GFS_DAY1_GRID.csv` already holds GFS's maximum at 16 points (used only for the district differences, `gd`). Added to the headquarters line, one at a time: GFS at headquarters' longitude on the first land row (22.5 °N); the mean of that row; the mean, or the highest, of the 7 land points; the mean of all 16 points; land mean minus sea mean; the sea mean; land row × sunshine; and the land row or land mean instead of `gfs_tmax`. Not tried before: the headquarters line only ever took GFS at headquarters itself or other fields (GEFS, 06 UTC, ECMWF, upper air, soil, wind, minimum), never GFS's grid. The new headquarters forecasts also feed the district lines (`hq`), so the districts were refitted on them. Lines fitted on 2021 to 2023 (each year predicted from lines fitted on the other two), levels by the existing rules on validation, scored once on test.

Screen of the headquarters line (days with every input):

| Added to HKO + GFS + sunshine | Validation / test error °C | Level: caught / missed / false | False at 12 / 15 / 20 missed |
|---|---|---|---|
| **Nothing (live)** | **0.8700 / 0.8549** | **31.9: 130 / 12 / 94** | **94 / 86 / 67** |
| Highest land point (best on validation, adopted) | 0.8669 / 0.8416 | 32.0: 128 / 14 / 86 | 90 / 84 / 63 |
| All 16 points, mean | 0.8687 / 0.8482 | 32.0: 126 / 16 / 86 | 91 / 86 / 63 |
| Land points, mean | 0.8707 / 0.8476 | 32.1: 125 / 17 / 78 | 88 / 85 / 65 |
| Land row × sunshine | 0.8707 / 0.8522 | 32.0: 126 / 16 / 87 | 98 / 88 / 71 |
| Land minus sea | 0.8722 / 0.8490 | 32.1: 125 / 17 / 77 | 93 / 86 / 65 |
| First land row, mean | 0.8729 / 0.8516 | 32.1: 125 / 17 / 77 | 92 / 85 / 67 |
| First land row at headquarters' longitude | 0.8736 / 0.8519 | 32.1: 125 / 17 / 77 | 94 / 85 / 68 |
| Sea mean | 0.8738 / 0.8535 | 32.1: 124 / 18 / 77 | 94 / 86 / 67 |
| Land row mean instead of `gfs_tmax` | 0.8767 / 0.8546 | 32.1: 125 / 17 / 73 | 88 / 78 / 60 |
| Land mean instead of `gfs_tmax` | 0.8835 / 0.8542 | 32.0: 129 / 13 / 77 | 85 / 67 / 59 |

Full pipeline, the highest land point:

| | HQ validation / test error °C | HQ level: caught / missed / false | HQ false at 12 / 15 / 20 missed | HQ hot-day bias °C | Districts validation / test error °C | Two tiers: missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|---|---|
| **Live** | **0.8699 / 0.8593** | **31.9: 130 / 12 / 94** | **94 / 86 / 67** | **−0.62** | **0.9749 / 0.9844** | **386 / 563 / 1,873** (32.0 / 33.0) | **552** | **1,842** | **582 / 1,746** (32.3) | **2,405 / 2,046 / 1,538** |
| + highest land point | 0.8668 / 0.8470 | 32.0: 128 / 14 / 86 (31.9: 131 / 11 / 92) | 90 / 84 / 63 | −0.62 | 0.9711 / 0.9778 | 376 / 543 / 1,864 (32.0 / 33.0) | 538 | 1,810 | 590 / 1,723 (32.3) | 2,353 / 2,017 / 1,468 |

Headquarters test error by year: 2024 0.871 → 0.863, 2025 0.884 → 0.867, 2026 0.815 → 0.804 °C; gain 0.012 °C, 95% interval 0.005 to 0.017 (paired block bootstrap, 30-day blocks); May to October 0.008 °C, other months 0.018 °C. Districts: lower error at 32 of 33 stations; very hot station-days still −0.67 °C low.

**Adopted (`USE_GFS_LAND`, README 7.26).** Chosen on validation (0.8700 → 0.8668 °C) and better on test in every year, at 32 of 33 stations, and on every district count at the same levels: two-tier misses 386 → 376 (−2.6%), false alerts 563 → 543 (−3.6%), watch-only days 1,873 → 1,864; station error 0.984 → 0.978 °C. The fair comparisons all improve: false alerts at the same very hot days alerted 552 → 538, watch-only days at 391 missed 1,842 → 1,810, one level at the same misses −2 to −5%. The one count that looks worse, headquarters misses 12 → 14, comes from the validation rule moving its level up 0.1 °C to 32.0 (8 fewer false alarms); at the old 31.9 it is better on both (131 caught, 92 false alarms), and at every same number missed it has fewer false alarms, so it is a move along a better curve, as with the one-level district alert on 26 December. It does not fix the main weakness: the hot-day bias stays −0.62 °C at headquarters, and most of the gain is outside the hot season. Off gives back the previous run exactly (checked); tomorrow's forecast 17.3 → 17.1 °C. Scripts: `/mnt/project-files/daily-experiments/2027-01-01/` (scratch).

## 2026-12-31: GFS wind (and minimum) in the headquarters line; not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scikit-learn`, `scipy`, `eccodes` and `joblib` installed in this environment first; the HKO archive and GFS seeded from the project's cached copy, so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). Today's 00 UTC GFS run was not out yet, so tomorrow's live forecast used the 12 UTC run of 30 December (`GFS_DAY1_EARLY.csv`) and stayed HKO + GFS + sunshine: 20.4 °C for 1 January. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as yesterday: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.984 °C; one level 32.3 °C: 582 missed, 1,746 false alarms; two tiers 32.0 / 33.0 °C: 386 missed entirely, 563 false alerts, 1,873 watch-only days not very hot.

**Idea: the wind in the headquarters line.** Half of a missed very hot station-day comes from a headquarters forecast that is too low. Hong Kong's hottest days often come with a westerly or north-westerly flow (for example ahead of a typhoon), while a fresh easterly or southerly keeps the city cooler, and the headquarters line (HKO + GFS + sunshine) never sees the wind; the district lines do, but only for the station-minus-headquarters part. Added GFS's 10 m wind at 14:00 HKT tomorrow (`gfs_u`, `gfs_v`, already in `GFS_DAY1.csv`) to the headquarters line: u and v; u, v and speed; u, v, u × sunshine and v × sunshine; the westerly part alone; and, for comparison, GFS's forecast minimum. Not tried before: the headquarters line was only ever given other forecasts (GEFS, GFS 06 UTC, ECMWF, upper air, soil moisture, HKO's minimum, trend and revision), never the wind. The new headquarters forecasts also feed the district lines (input `hq`), so the districts were refitted on them. Lines fitted on 2021 to 2023 (each year predicted from lines fitted on the other two), levels by the existing rules on validation, scored once on test.

| | HQ validation / test error °C | HQ level: caught / missed / false | HQ false at 12 / 15 / 20 missed | HQ hot-day bias °C | Districts validation / test error °C | Two tiers: missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|---|
| **Live** | **0.8699 / 0.8593** | **31.9: 130 / 12 / 94** | **94 / 86 / 67** | **−0.62** | **0.9749 / 0.9844** | **386 / 563 / 1,873** (32.0 / 33.0) | **552** | **1,842** | **2,405 / 2,046 / 1,538** |
| + u, v, u × sun, v × sun (best on validation) | 0.8578 / 0.8463 | 32.2: 125 / 17 / 75 | 96 / 90 / 65 | −0.67 | 0.9776 / 0.9901 | 377 / 459 / 2,018 (32.0 / 33.1) | 600 | 1,860 | 2,426 / 2,061 / 1,548 |
| + u, v, speed | 0.8666 / 0.8537 | 32.0: 129 / 13 / 88 | 97 / 88 / 64 | −0.63 | 0.9763 / 0.9846 | 386 / 561 / 1,863 | 555 | 1,838 | 2,399 / 2,054 / 1,515 |
| + u, v | 0.8685 / 0.8579 | 32.0: 126 / 16 / 89 | 96 / 92 / 63 | −0.63 | 0.9749 / 0.9847 | 387 / 555 / 1,866 | 553 | 1,839 | 2,394 / 2,061 / 1,519 |
| + westerly part only | 0.8703 / 0.8592 | 32.3: 120 / 22 / 63 | 97 / 87 / 67 | −0.62 | 0.9746 / 0.9845 | 389 / 563 / 1,865 | 548 | 1,833 | 2,396 / 2,051 / 1,522 |
| + GFS minimum | 0.8710 / 0.8571 | 32.0: 127 / 15 / 88 | 102 / 88 / 69 | −0.63 | 0.9761 / 0.9842 | 378 / 570 / 1,871 | 555 | 1,831 | 2,401 / 2,042 / 1,521 |

Headquarters test error by year, live → wind × sunshine: 2024 0.871 → 0.851, 2025 0.884 → 0.874, 2026 0.815 → 0.808 °C.

**Not adopted.** Wind × sunshine is the first headquarters idea in weeks with a real error gain, chosen on validation (0.870 → 0.858 °C) and holding in every test year (0.859 → 0.846 °C), but the gain is on ordinary days, not hot ones: the hot-day bias gets worse (−0.62 → −0.67 °C), the headquarters alert misses 5 more very hot days at its chosen level (12 → 17) and is no better at the same number missed (94 → 96 false alarms at 12 missed). Fed into the districts it makes them worse: station error 0.984 → 0.990 °C (beyond the 0.005 allowance) and, at the same operating points, false alerts +9% (552 → 600) and watch-only days +1%; the fewer false alerts at the chosen levels (563 → 459) only come from the alert level moving up to 33.1 °C. The other variants are within noise on both. The wind mostly helps the line on winter-monsoon days, which do not matter for heat alerts. Scripts: `/mnt/project-files/daily-experiments/2026-12-31/` (scratch).

## 2026-12-30: neighbouring stations' difference today in the district lines; not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scikit-learn`, `scipy`, `eccodes` and `joblib` installed in this environment first; the HKO archive and GFS seeded from the project's cached copy, so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). Today's 00 UTC GFS run was not out yet, so tomorrow's live forecast used the 12 UTC run of 29 December (`GFS_DAY1_EARLY.csv`, adopted yesterday) and stayed HKO + GFS + sunshine: 23.9 °C for 31 December. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as yesterday: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.984 °C; one level 32.3 °C: 582 missed, 1,746 false alarms; two tiers 32.0 / 33.0 °C: 386 missed entirely, 563 false alerts, 1,873 watch-only days not very hot.

**Idea: today's difference at the neighbouring stations.** Each district line takes today's station-minus-headquarters difference `d0` at that station alone. One station's reading is noisy (a shower that hit only it today, a sea breeze that came early), while the pattern across nearby stations says more about the regional weather that may carry over to tomorrow. Added, in every district line: the mean `d0` of the 3 or 6 nearest stations, the mean `d0` over all stations (how far the whole territory ran from headquarters today) and its spread, the 3-neighbour mean × tomorrow's chance of rain, and, instead of a new input, the station's own `d0` averaged half-and-half with its 3 neighbours'. Not tried before: 7.20 to 7.25 and the daily runs only ever used the station's own readings (today's and yesterday's difference, today's minimum difference) or GFS's grid, never other stations' readings. Live it is available whenever today's readings are (`HKO_TODAY_MAXMIN.csv` covers all stations). Fitted on 2021 to 2023 (each year predicted from lines fitted on the other two), levels by the existing rules on validation, scored once on test.

| | Validation error °C | Validation two tiers: missed / false alerts / watch-only not hot | Test error °C | Two tiers 32.0 / 33.0: missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|
| **Live** | **0.9749** | **284 / 888 / 2,084** | **0.9844** | **386 / 563 / 1,873** | **552** | **1,842** | **582 / 1,746** (32.3) | **2,405 / 2,046 / 1,538** |
| Mean of all stations (best on validation) | 0.9752 | 282 / 882 / 2,102 | 0.9843 | 390 / 563 / 1,883 | 553 | 1,870 | 681 / 1,531 (32.4) | 2,433 / 2,050 / 1,524 |
| 3 nearest stations | 0.9759 | 285 / 893 / 2,091 | 0.9840 | 383 / 550 / 1,863 | 549 | 1,840 | 690 / 1,532 (32.4) | 2,390 / 2,042 / 1,546 |
| 6 nearest stations | 0.9760 | 286 / 890 / 2,106 | 0.9835 | 387 / 557 / 1,855 | 557 | 1,831 | 685 / 1,531 (32.4) | 2,388 / 2,027 / 1,529 |
| 3 nearest + × chance of rain | 0.9767 | 292 / 885 / 2,106 | 0.9846 | 388 / 559 / 1,868 | 556 | 1,831 | 690 / 1,530 (32.4) | 2,390 / 2,040 / 1,554 |
| Mean of all stations + spread | 0.9783 | 281 / 883 / 2,101 | 0.9851 | 391 / 566 / 1,870 | 553 | 1,855 | 682 / 1,520 (32.4) | 2,421 / 2,028 / 1,507 |
| Own `d0` averaged with 3 nearest | 0.9817 | 292 / 899 / 2,074 | 0.9932 | 385 / 597 / 1,880 | 584 | 1,858 | 799 / 1,369 (32.5) | 2,455 / 2,072 / 1,591 |

**Not adopted.** Every variant is worse on validation, where the choice is made (0.9749 → 0.9752 to 0.9817 °C), so none would be picked. On test the changes are within the noise seen all week (station error at best 0.9844 → 0.9835 °C, two-tier misses 383 to 391, false alerts 550 to 597), the fair comparisons move by under 2% in both directions, and the hot-day bias does not move (−0.67 / −0.68 °C). Replacing a station's own difference with its neighbours' is clearly worse (0.9932 °C): the local difference is real, not noise, and the regional pattern is already carried by GFS's grid (`gd`), sunshine and wind. Scripts: `/mnt/project-files/daily-experiments/2026-12-30/` (scratch).

## 2026-12-29 (second entry): an earlier GFS run when today's is not out yet; adopted

**Why.** The forecast committed for 26 December was made at 03:33 HKT, before GFS's 00 UTC run of that day was published (about 11:30 HKT), so it dropped GFS and fell back to HKO alone: headquarters test error 0.914 instead of 0.859 °C, and every district line fell back to the headquarters forecast alone.

**Idea.** Use the newest earlier GFS run (18, 12, 06 or 00 UTC of the day before) for the same hours, for today only. Scored by swapping every test day's GFS (maximum, sunshine, minimum, wind and the grid) for the earlier run, with the 2021 to 2023 lines and levels unchanged.

| GFS run on every test day | Headquarters °C | Caught / missed / false | District °C | Two tiers missed / false alerts | Hot nights °C |
|---|---|---|---|---|---|
| 00 UTC (normal) | 0.859 | 130 / 12 / 94 | 0.984 | 386 / 563 | 0.642 |
| 18 UTC day before | 0.867 | 130 / 12 / 99 | 0.997 | 371 / 566 | 0.650 |
| 12 UTC day before | 0.867 | 129 / 13 / 104 | 1.004 | 386 / 570 | 0.645 |
| 00 UTC day before | 0.899 | 129 / 13 / 96 | 1.040 | 472 / 615 | 0.664 |
| none (HKO alone, the old fallback) | 0.914 | 134 / 8 / 135 | 1.173 | 620 / 724 | 0.672 |

**Adopted** (README 4.8): `fetch_gfs.py` writes `GFS_DAY1_EARLY.csv` for today when the 00 UTC run is not out, and the pipeline uses it only for days newer than `GFS_DAY1.csv`. The 00 UTC history and all test scores are unchanged (checked: the pipeline with and without an early file gives the same test tables; a simulated morning run on 29 December used the 18 UTC run of 28 December and kept the full district lines). `forecast.js` names the run in `gfs_run`.

## 2026-12-29: HKO's forecast day-night range and humidity in the district lines; not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scikit-learn`, `scipy`, `eccodes` and `joblib` installed in this environment first; the HKO archive and GFS seeded from the project's cached copy, so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). GFS had no run yet for tomorrow, so tonight's live forecast is HKO alone, as expected at this hour; the districts use the full history. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as yesterday: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.984 °C; one level 32.3 °C: 582 missed, 1,746 false alarms; two tiers 32.0 / 33.0 °C: 386 missed entirely, 563 false alerts, 1,873 watch-only days not very hot.

**Idea: a dry, clear day spreads the districts further apart.** Half of a missed very hot station-day is the station-minus-headquarters difference. On a day with a wide day-night range or dry air, inland stations heat up much more than the coast; on a muggy, cloudy day they stay close. The district lines take HKO's maximum (through the headquarters forecast) and its chance of rain, but not the rest of the same bulletin. Added, in every district line: `rng` = HKO's forecast maximum minus its forecast minimum for tomorrow, HKO's forecast minimum alone, its forecast lowest humidity, both humidities, and combinations. Not tried before: HKO's humidity range was tried only at headquarters (7.18), HKO's forecast minimum only at headquarters (2026-12-27), GFS humidity at the station in 7.23; never HKO's range or humidity in the district lines. Available on 99.7% of days (same bulletin as `psr`). Fitted on 2021 to 2023 (each year predicted from lines fitted on the other two), variant chosen on validation, levels by the existing rules on validation, scored once on test.

| | Validation error °C | Validation two tiers: missed / false alerts / watch-only not hot | Test error °C | Two tiers 32.0 / 33.0: missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|
| **Live** | **0.9749** | **284 / 888 / 2,084** | **0.9844** | **386 / 563 / 1,873** | **552** | **1,842** | **582 / 1,746** (32.3) | **2,405 / 2,046 / 1,538** |
| Day-night range `rng` (best on validation) | 0.9747 | 282 / 882 / 2,090 | 0.9838 | 376 / 560 / 1,884 | 553 | 1,830 | 585 / 1,756 (32.3) | 2,390 / 2,030 / 1,528 |
| Forecast minimum | 0.9750 | 284 / 889 / 2,068 | 0.9839 | 377 / 556 / 1,880 | 547 | 1,843 | 681 / 1,526 (32.4) | 2,399 / 2,016 / 1,519 |
| Lowest humidity | 0.9762 | 283 / 871 / 2,087 | 0.9863 | 378 / 551 / 1,879 | 544 | 1,816 | 588 / 1,744 (32.3) | 2,367 / 2,033 / 1,519 |
| Both humidities | 0.9773 | 286 / 881 / 2,066 | 0.9881 | 386 / 547 / 1,873 | 539 | 1,850 | 593 / 1,740 (32.3) | 2,397 / 2,035 / 1,526 |
| Range + lowest humidity | 0.9763 | 289 / 865 / 2,096 | 0.9855 | 376 / 557 / 1,880 | 551 | 1,819 | 592 / 1,744 (32.3) | 2,376 / 2,018 / 1,526 |
| Range + both humidities | 0.9774 | 288 / 881 / 2,065 | 0.9879 | 387 / 546 / 1,874 | 556 | 1,856 | 593 / 1,735 (32.3) | 2,402 / 2,020 / 1,515 |

Test error by year, live → range: 2024 1.0066 → 1.0062, 2025 0.9760 → 0.9751, 2026 0.9663 → 0.9653 °C. Very hot station-days forecast −0.67 °C low in both.

**Not adopted.** On paper `rng` passes the rule (two-tier misses 386 → 376, false alerts 563 → 560, watch-only days +0.6%, the fair comparisons equal or up to 0.7% better), but the evidence that it is real is too thin: it is chosen on a validation gain of 0.0002 °C (noise, the same size as yesterday's rejected sunshine × calm), only 11 of 33 stations get a lower test error, and a swing of ±10 in two-tier misses is what variants with no effect have shown every day this week (376 to 394). The humidity inputs are worse on validation, and the hot-day bias, the main weakness, does not move. HKO's maximum and chance of rain, GFS sunshine and wind already carry what the range says. Scripts: `/mnt/project-files/daily-experiments/2026-12-29/` (scratch).

## 2026-12-28: sunshine × wind in the district lines (sea breeze); not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scikit-learn`, `scipy`, `eccodes` and `joblib` installed in this environment first; the HKO archive and GFS seeded from the project's cached copy, so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). GFS had no run yet for tomorrow, so tonight's live forecast is HKO alone, as expected at this hour; the districts use the full history. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as yesterday: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.984 °C; one level 32.3 °C: 582 missed, 1,746 false alarms; two tiers 32.0 / 33.0 °C: 386 missed entirely, 563 false alerts, 1,873 watch-only days not very hot.

**Idea: the sea breeze.** Half of a missed very hot station-day is the station-minus-headquarters difference. On a sunny day with a weak synoptic wind a sea breeze cools the coast while inland stations heat up; with a strong wind the air is mixed and the stations stay close. Each district line takes sunshine and the GFS wind (u, v, speed) only additively, so it cannot say "sunny *and* calm". Added interactions: sunshine × speed, sunshine × u and × v (sunshine with an onshore or offshore wind), sunshine × calm (max(0, 5 − speed)), speed², and u·|u|, v·|v|, u·v. Not tried before: 7.20 added wind and sunshine separately, 7.23 tried GFS-difference × sunshine and 2026-12-26 `d0` × sunshine / × wind, never sunshine × wind. Fitted on 2021 to 2023 (each year predicted from lines fitted on the other two), variant chosen on validation, levels by the existing rules on validation, scored once on test.

| | Validation error °C | Validation two tiers: missed / false alerts / watch-only not hot | Test error °C | Two tiers 32.0 / 33.0: missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|
| **Live** | **0.9749** | **284 / 888 / 2,084** | **0.984** | **386 / 563 / 1,873** | **552** | **1,842** | **582 / 1,746** (32.3) | **2,405 / 2,046 / 1,538** |
| Sunshine × calm (best on validation, tied) | 0.9746 | 288 / 878 / 2,090 | 0.984 | 387 / 558 / 1,883 | 540 | 1,866 | 683 / 1,536 (32.4) | 2,424 / 2,011 / 1,534 |
| Sunshine × u, × v (tied) | 0.9746 | 288 / 892 / 2,098 | 0.983 | 376 / 572 / 1,874 | 560 | 1,811 | 677 / 1,544 (32.4) | 2,383 / 2,028 / 1,519 |
| Speed² | 0.9749 | 288 / 886 / 2,082 | 0.984 | 388 / 557 / 1,886 | 546 | 1,866 | 681 / 1,537 (32.4) | 2,423 / 2,046 / 1,533 |
| u·\|u\|, v·\|v\|, u·v | 0.9753 | 283 / 882 / 2,083 | 0.985 | 381 / 567 / 1,860 | 550 | 1,838 | 669 / 1,530 (32.4) | 2,405 / 2,010 / 1,502 |
| Sunshine × speed | 0.9777 | 291 / 885 / 2,053 | 0.985 | 393 / 562 / 1,869 | 550 | 1,883 | 584 / 1,740 (32.3) | 2,445 / 2,052 / 1,504 |
| Sunshine × u, × v, × speed | 0.9777 | 287 / 877 / 2,077 | 0.983 | 389 / 569 / 1,858 | 560 | 1,856 | 587 / 1,760 (32.3) | 2,425 / 2,054 / 1,534 |

**Not adopted.** The best variants gain 0.0003 °C on validation (noise), and the hot-day bias does not move (−0.67 °C). Sunshine × calm: two-tier counts within noise (missed 386 → 387, false alerts 563 → 558, watch-only 1,873 → 1,883) and the fair watch comparison is worse (1,842 → 1,866 at 391 missed, +1.3%); its one-level alert moves up to 32.4 °C (101 more missed, 210 fewer false alarms), the same trade-off back. Sunshine × u, v cuts two-tier misses 386 → 376 but adds false alerts 563 → 572 (+1.6%, beyond the 1% allowance). The per-station lines with sunshine, wind and GFS's own station difference (`gd`) already carry the sea breeze. Scripts: `/mnt/project-files/daily-experiments/2026-12-28/` (scratch).

## 2026-12-27: HKO's forecast trend (day after tomorrow minus tomorrow); not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scikit-learn`, `scipy`, `eccodes` and `joblib` installed in this environment first; the HKO archive and GFS seeded from the project's cached copy, so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). GFS had no run yet for tomorrow, so tonight's live forecast is HKO alone, as expected at this hour; the districts use the full history. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as after yesterday's change: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.984 °C; one level 32.3 °C: 582 missed, 1,746 false alarms; two tiers 32.0 / 33.0 °C: 386 missed entirely, 563 false alerts, 1,873 watch-only days not very hot.

**Idea: is HKO's forecast warming or cooling after tomorrow?** Forecasts of very hot days run low (headquarters −0.62 °C, stations −0.67 °C), and a forecaster may hold tomorrow back in a warming spell. The same bulletin gives the maximum for the day after tomorrow, so `tr` = HKO's day-2 maximum minus its day-1 maximum (and `tr3`, day 3 minus day 1) says which way the forecast is heading. Tried in the headquarters line (HKO + GFS + sunshine + `tr`, + `tr3`, + `tr` and HKO's forecast minimum), in every district line, and both. Not tried before: 2026-12-20 used HKO's *earlier* forecast for the same day (how it was revised), never the later days of the same bulletin. Available on 100% of validation and 99.3% of test days. Fitted on 2021 to 2023 (each year predicted from lines fitted on the other two), levels by the existing rules on validation, scored once on test.

| | HQ validation / test error °C | HQ level: caught / missed / false | HQ false at 12 / 15 / 20 missed | Districts validation / test error °C | Two tiers (32.0 / 33.0): missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|---|
| **Live** | **0.8699 / 0.8593** | **31.9: 130 / 12 / 94** | **94 / 86 / 67** | **0.9749 / 0.984** | **386 / 563 / 1,873** | **552** | **1,842** | **582 / 1,746** (32.3) | **2,405 / 2,046 / 1,538** |
| HQ + `tr` | 0.8704 / 0.8595 | 31.9: 129 / 13 / 94 | 94 / 86 / 68 | 0.9756 / 0.985 | 380 / 564 / 1,873 | 547 | 1,842 | 681 / 1,536 (32.4) | 2,406 / 2,043 / 1,519 |
| HQ + `tr3` | 0.8705 / 0.8594 | 31.9: 130 / 12 / 94 | 94 / 87 / 68 | | | | | | |
| HQ + `tr` + forecast minimum | 0.8719 / 0.8596 | 32.3: 119 / 23 / 62 | 94 / 86 / 67 | | | | | | |
| Districts + `tr` | | | | 0.9761 / 0.984 | 377 / 567 / 1,886 | 555 | 1,827 | 591 / 1,760 (32.3) | 2,394 / 2,042 / 1,538 |
| Both | 0.8704 / 0.8595 | | | 0.9767 / 0.983 | 376 / 567 / 1,891 | 554 | 1,825 | 589 / 1,758 (32.3) | 2,392 / 2,041 / 1,541 |

**Not adopted.** Every variant is worse on validation, where the choice is made (headquarters 0.8699 → 0.8704 °C or more, districts 0.9749 → 0.9756 to 0.9767 °C). The headquarters line gives `tr` a weight of −0.005 (nothing), and the hot-day bias does not move (−0.62 / −0.67 °C). In the districts the test counts only shuffle within noise: two-tier misses 386 → 377 but false alerts 563 → 567 and watch-only days 1,873 → 1,886; at the same operating points the changes are under 1%. Tomorrow's maximum from HKO, GFS and sunshine already carries what the day-2 trend says. Scripts: `/mnt/project-files/daily-experiments/2026-12-27/` (scratch).

## 2026-12-26: today's district difference × tomorrow's chance of rain; adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scikit-learn`, `scipy`, `eccodes` and `joblib` installed in this environment first; the HKO archive and GFS seeded from the project's cached copy, so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). GFS had no run yet for tomorrow, so tonight's live forecast is HKO alone, as expected at this hour; the districts use the full history. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as the 15 December reference: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.986 °C; one level 32.4 °C: 685 missed, 1,536 false alarms; two tiers 32.0 / 33.0 °C: 391 missed entirely, 571 false alerts, 1,885 watch-only days not very hot.

**Idea: let today's station difference count less when tomorrow is showery (or cloudy, or windy).** Each district line takes today's station-minus-headquarters difference `d0` with one fixed weight, but that difference comes from today's sunshine and wind and only carries over if tomorrow is similar. Added products of `d0` with tomorrow's weather, so each station's weight on `d0` depends on it: × HKO's chance of rain (`psr`), × GFS sunshine, × GFS wind speed, and combinations. Not tried before: 7.20 added `d0` itself, 7.22 / 7.23 tried yesterday's difference, `d0 − gd0` and GFS-difference × sunshine / × forecast, never `d0` × tomorrow's weather. Fitted on 2021 to 2023 (each year predicted from lines fitted on the other two), variant chosen on validation error, levels by the existing rules on validation, scored once on test.

| | Validation error °C | Validation two tiers: missed / false alerts / watch-only not hot | Test error °C | Two tiers (levels): missed / false alerts / watch-only not hot | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|
| **Live** | **0.9771** | **282 / 903 / 2,071** | **0.986** | **391 / 571 / 1,885** (32.0 / 33.0) | **571** | **1,885** | **685 / 1,536** (32.4) | **2,456 / 2,031 / 1,533** |
| `d0` × rain chance (best on validation, adopted) | 0.9749 | 284 / 888 / 2,084 | 0.984 | 386 / 563 / 1,873 (32.0 / 33.0) | 552 | 1,842 | 582 / 1,746 (32.3) | 2,405 / 2,046 / 1,538 |
| `d0` × sunshine and × rain chance | 0.9765 | 292 / 880 / 2,073 | 0.985 | 382 / 552 / 1,890 (32.0 / 33.0) | 545 | 1,857 | 589 / 1,744 (32.3) | 2,409 / 2,047 / 1,519 |
| `d0` × GFS sunshine | 0.9781 | 289 / 892 / 2,066 | 0.986 | 391 / 567 / 1,890 (32.0 / 33.0) | 568 | 1,887 | 678 / 1,535 (32.4) | 2,454 / 2,048 / 1,521 |
| `d0` × wind speed | 0.9779 | 283 / 904 / 2,072 | 0.986 | 389 / 562 / 1,888 (32.0 / 33.0) | 558 | 1,871 | 699 / 1,521 (32.4) | 2,433 / 2,035 / 1,551 |
| `d0` × all three | 0.9779 | 255 / 883 / 2,346 | 0.985 | 330 / 555 / 2,149 (31.9 / 33.0) | 546 | 1,874 | 586 / 1,753 (32.3) | 2,429 / 2,052 / 1,514 |

**Adopted (`DIST_TODAY_RAIN`, README 7.25).** Chosen on validation (error 0.9771 → 0.9749 °C), it improves every two-tier count on test with the same levels (missed 391 → 386, false alerts 571 → 563, watch-only not very hot 1,885 → 1,873) and the station error (0.986 → 0.984 °C; 23 of 33 stations better). The fair comparisons improve too, so it is not just a move along the curve: false alerts at the same very hot days alerted 571 → 552 (−3%), watch-only days at 391 missed 1,885 → 1,842 (−2%). The one-level alert (`al`, kept for the app) only moves along its trade-off (level 32.4 → 32.3: missed 685 → 582, false alarms 1,536 → 1,746; at the same number missed within 1%: 2,031 → 2,046 at 500, 1,533 → 1,538 at 685), so it is not worse. The gain is small and does not touch the main weakness (very hot station-days still −0.67 °C low). Tomorrow's levels refitted on all years: one 32.4, watch 31.9, alert 32.9 °C (were 32.3 / 31.9 / 33.0). Scripts: `/mnt/project-files/daily-experiments/2026-12-26/` (scratch).

## 2026-12-25: district lines fitted to absolute error (Huber / median) instead of squared error; not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scikit-learn`, `eccodes`, `scipy` and `joblib` installed in this environment first; the HKO archive and GFS seeded from the project's cached copy, so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). GFS had no run yet for tomorrow, so tonight's live forecast is HKO alone, as expected at this hour; the districts use the full history. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as the 15 December reference: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.986 °C; one level 32.4 °C: 685 missed, 1,536 false alarms; two tiers 32.0 / 33.0 °C: 391 missed entirely, 571 false alerts, 1,885 watch-only days not very hot.

**Idea: fit each district line to absolute error, not squared error.** The lines are least-squares fits, but the score is the average absolute error, and next-day errors have a long cool tail (a shower or an early sea breeze can take 3 to 5 °C off a station's maximum). Least squares lets those days pull every line down, which may be part of why very hot station-days are forecast about 0.7 °C low. A Huber fit (squared error for small errors, absolute beyond `epsilon` standard deviations) or a median line gives those days less weight. Same inputs and same fallback lines; only the loss changes. Not tried before: 7.23 tried weighted fits on hot days and 60% / 75% quantile lines (aimed at raising the forecast), never a robust fit or the median. `epsilon` (1.1, 1.35, 1.7, 2.5) and median chosen on 2021 to 2023 (each year predicted from lines fitted on the other two), levels by the existing rules on validation, scored once on test.

| | Validation error °C | Validation two tiers: missed / false alerts / watch-only not hot | Test error °C | Two tiers (levels): missed / false alerts / watch-only not hot | At 32.0 / 33.0: missed / false alerts / watch-only | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|---|
| **Live (least squares)** | **0.9771** | **282 / 903 / 2,071** | **0.986** | **391 / 571 / 1,885** (32.0 / 33.0) | **391 / 571 / 1,885** | **571** | **1,885** | **685 / 1,536** (32.4) | **2,456 / 2,031 / 1,533** |
| Huber 1.7 (best on validation) | 0.9753 | 273 / 790 / 2,253 | 0.984 | 390 / 488 / 1,984 (32.0 / 33.1) | 390 / 594 / 1,878 | 569 | 1,865 | 572 / 1,783 (32.3) | 2,459 / 2,033 / 1,516 |
| Huber 1.35 | 0.9754 | 274 / 804 / 2,252 | 0.983 | 383 / 500 / 1,993 (32.0 / 33.1) | 383 / 605 / 1,888 | 575 | 1,841 | 574 / 1,799 (32.3) | 2,446 / 2,031 / 1,538 |
| Huber 1.1 | 0.9757 | 274 / 819 / 2,239 | 0.983 | 377 / 510 / 1,993 (32.0 / 33.1) | 377 / 617 / 1,886 | 566 | 1,820 | 660 / 1,615 (32.4) | 2,437 / 2,031 / 1,539 |
| Huber 2.5 | 0.9762 | 279 / 907 / 2,086 | 0.985 | 394 / 577 / 1,876 (32.0 / 33.0) | 394 / 577 / 1,876 | 572 | 1,879 | 580 / 1,763 (32.3) | 2,456 / 2,027 / 1,538 |
| Median line | 0.9772 | 278 / 826 / 2,204 | 0.983 | 379 / 504 / 2,005 (32.0 / 33.1) | 379 / 615 / 1,894 | 570 | 1,799 | 663 / 1,607 (32.4) | 2,414 / 2,019 / 1,544 |

Very hot station-days forecast −0.68 °C low (live) → −0.65 °C (Huber 1.7); all days −0.12 → −0.11 °C.

**Not adopted.** The robust fits lift the forecast only a little (hot-day bias −0.68 → −0.63 to −0.67 °C) and the average error barely moves (validation 0.9771 → 0.9753, test 0.986 → 0.984 °C for the variant chosen on validation, within the 0.005 °C allowance). At the levels the rules choose, false alerts fall 571 → 488, but only because the alert level moves up 0.1 °C to 33.1: watch-only days not very hot rise 1,885 → 1,984 (+5%) and the one level drops to 32.3 (false alarms 1,536 → 1,783). The fair comparisons show the same trade-off curve: at the same levels false alerts rise 571 → 594; at the same very hot days alerted they are 571 → 569; at the same misses, one level, 2,031 → 2,033. The cool tail is not what keeps hot days low: they are low because the forecast cannot tell a 34 °C day from a 32 °C one, and no loss function fixes that. Scripts: `/mnt/project-files/daily-experiments/2026-12-25/` (scratch).

## 2026-12-24: separate warm-season district lines; not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (the HKO archive was seeded from the project's cached copy so only new days were fetched; one GFS day, 30 November 2022, skipped as a damaged file, as before). GFS had no run yet for tomorrow, so tonight's live forecast is HKO alone, as expected at this hour; the districts use the full history. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as the 15 December reference: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.986 °C; one level 32.4 °C: 685 missed, 1,536 false alarms; two tiers 32.0 / 33.0 °C: 391 missed entirely, 571 false alerts, 1,885 watch-only days not very hot.

**Idea: one district line for the hot season, another for the rest of the year.** Each station's line is fitted on every day of the year, so its weights (how much sunshine, wind or today's difference move the station away from headquarters) are a compromise between winter and summer, while very hot days only come in summer. Very hot station-days are still forecast about 0.7 °C low. Each station now gets two lines with the same inputs, one fitted on days whose target falls in the warm months and one on the others. Not tried before: the season so far was only a sine / cosine input (7.20), a weighted fit on hot days (15 December) and a curve above 30 °C, never separate lines. Which months: compared on 2021 to 2023 (each year predicted from lines fitted on the other two), levels by the existing rules on validation, scored once on test.

| | Validation error °C | Validation two tiers: missed / false alerts / watch-only not hot | Test error °C | Two tiers (levels): missed / false alerts / watch-only not hot | At 32.0 / 33.0: missed / false alerts | False alerts at 3,252 very hot alerted | Watch-only not hot at 391 / 346 missed | One level: missed / false alarms | False at 391 / 500 / 685 missed |
|---|---|---|---|---|---|---|---|---|---|
| **Live (one line all year)** | **0.977** | **282 / 903 / 2,071** | **0.986** | **391 / 571 / 1,885** (32.0 / 33.0) | **391 / 571** | **571** | **1,885 / 2,074** | **685 / 1,536** (32.4) | **2,456 / 2,031 / 1,533** |
| May to October (best on validation alerts) | 0.983 | 264 / 837 / 2,323 | 0.983 | 346 / 499 / 2,121 (31.9 / 33.0) | 404 / 499 | 567 | 1,892 / 2,117 | 632 / 1,645 (32.3) | 2,391 / 2,007 / 1,546 |
| May to September | 0.981 | 274 / 846 / 2,359 | 0.982 | 319 / 532 / 2,163 | 391 / 532 | 540 | 1,878 / 2,075 | 596 / 1,703 | 2,410 / 1,954 / 1,506 |
| April to October | 0.992 | 272 / 866 / 2,304 | 0.977 | 341 / 513 / 2,100 | 400 / 513 | 551 | 1,881 / 2,091 | 613 / 1,654 | 2,394 / 1,996 / 1,526 |
| April to November | 1.011 | 265 / 879 / 2,313 | 0.975 | 338 / 521 / 2,119 | 398 / 521 | | | 600 / 1,685 | 2,426 / 2,003 / 1,519 |
| June to September | 0.985 | 277 / 866 / 2,359 | 0.986 | 318 / 532 / 2,192 | 382 / 532 | | | 595 / 1,734 | 2,443 / 1,955 / 1,508 |

Very hot station-days forecast −0.68 °C low (live) → −0.74 °C (May to October).

**Not adopted.** On the headline numbers it looks good (May to October: two-tier misses 391 → 346 and false alerts 571 → 499, station error 0.986 → 0.983 °C), but watch-only days not very hot rise 1,885 → 2,121 (+12.5%) because the watch level moved down 0.1 °C, and the fair comparisons show the same trade-off curve: at the same levels misses rise 391 → 404; at the same number of very hot days alerted false alerts are 571 → 567 (under 1%); at the same misses watch-only days are 1,885 → 1,892. The fewer false alerts come from alerting fewer very hot days (3,252 → 3,163), not from a sharper forecast. Every window is also worse on validation error (0.977 → 0.981 to 1.011 °C): splitting the year halves the days behind each line (about 550 warm-season days over the three years, about 370 in each validation fold), and the summer weights it gains are lost to noise. The bias on very hot days, the main weakness, gets slightly worse, not better. Scripts: `/mnt/project-files/daily-experiments/2026-12-24/` (scratch).

## 2026-12-23: GFS soil moisture; not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (one GFS day, 30 November 2022, was skipped as a damaged file, as before). GFS had no run yet for tomorrow, so tonight's live forecast is HKO alone, as expected at this hour; the districts use the full history. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as the 15 December reference: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.986 °C; one level 32.4 °C: 685 missed, 1,536 false alarms; two tiers 32.0 / 33.0 °C: 391 missed entirely, 571 false alerts, 1,885 watch-only days not very hot.

**Idea: how wet the ground is.** Dry ground puts more of the sun's heat into the air, so a dry spell could make a hot afternoon hotter than HKO and GFS expect, more so inland. Not tried before: every GFS input so far was air temperature, sunshine, cloud, humidity, wind or mixing height. Scratch download of GFS's soil moisture (00 UTC run, 14:00 HKT tomorrow, top layer 0 to 10 cm `sw1` and 10 to 40 cm `sw2`) at the 6 land points of the 16-point grid over Hong Kong (2,181 days, about 3 minutes), averaged. Tried in the headquarters line (HKO + GFS + sunshine) and, separately, in every district line (each station its own weight). Fitted and chosen on 2021 to 2023, scored once on the test years.

| | HQ validation / test error °C | HQ caught / missed / false (level) | HQ false at 12 / 15 / 20 missed | Districts validation / test error °C | One level: missed / false alarms | False at 391 / 500 / 685 missed | Two tiers: missed / false alerts / watch-only not hot |
|---|---|---|---|---|---|---|---|
| **Live** | **0.870 / 0.859** | **130 / 12 / 94** (31.9) | **94 / 86 / 67** | **0.977 / 0.986** | **685 / 1,536** (32.4) | **2,456 / 2,031 / 1,533** | **391 / 571 / 1,885** |
| HQ + `sw1` | 0.871 / 0.858 | 128 / 14 / 89 (32.0) | 97 / 89 / 70 | | | | |
| HQ + `sw2` | 0.873 / 0.859 | 128 / 14 / 89 (32.0) | 97 / 89 / 68 | | | | |
| Districts + `sw1` | | | | 0.975 / 0.983 | 571 / 1,778 (32.3) | 2,383 / 2,011 / 1,556 | 370 / 591 / 1,896 |
| Districts + `sw2` (best on validation) | | | | 0.975 / 0.982 | 570 / 1,770 (32.3) | 2,373 / 2,007 / 1,538 | 366 / 581 / 1,892 |

Other headquarters variants (nearest land point, southern row only, both layers, sunshine × soil): validation 0.871 to 0.873 °C, all worse than live. Districts + `sw2`, test error by year: 2024 1.007 → 1.001, 2025 0.978 → 0.976, 2026 0.969 → 0.966 °C; very hot station-days forecast −0.68 → −0.65 °C low.

**Not adopted.** At headquarters it adds nothing (validation worse for every variant; correlation with the line's error 0.03). In the districts the error improves a little (0.986 → 0.982 °C) and two-tier misses fall 391 → 366, but false alerts rise 571 → 581 (1.8%, beyond the 1% allowance), so the adoption rule is not met. At equal operating points it is slightly better (false alerts at the same very hot days alerted 571 → 567; watch-only non-hot days at 391 missed 1,885 → 1,792; one level, false at 500 missed 2,031 → 2,007), but the gain is small and its sign is odd: every inland station gets a *positive* weight (wetter ground, hotter than headquarters), the opposite of the physical idea, so it most likely stands in for the rainy season's timing rather than for dry ground, and may not hold up. Scripts: `/mnt/project-files/daily-experiments/2026-12-23/` (scratch).

## 2026-12-21: GFS upper-air temperature and 500 hPa height at headquarters; not adopted

**Data.** Station files, HKO's forecast archive, today's readings and GFS downloaded fresh; nothing blocked (`scipy`, `eccodes` and `joblib` had to be installed in this environment first). GFS had no run yet for tomorrow, so tonight's live forecast is HKO alone, as expected at this hour; the districts use the full history (fixed 20 December). The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as the 15 December reference: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.986 °C; one level 32.4 °C: 685 missed, 1,536 false alarms; two tiers 32.0 / 33.0 °C: 391 missed entirely, 571 false alerts, 1,885 watch-only days not very hot.

**Idea: GFS's air temperature above the ground.** Every GFS input so far was at the surface (2 m maximum, sunshine, minimum, 10 m wind, and in 7.23 surface fields at each station). Weather forecasters use the temperature at 850 and 925 hPa (about 1.5 km and 750 m up) and the height of the 500 hPa level (high under the subtropical ridge that brings Hong Kong's heatwaves) because GFS forecasts them better than its own surface maximum. Scratch download from the same NOAA archive (00 UTC run, 14:00 HKT tomorrow, at headquarters; 2,179 days, about 4 minutes), added to the HKO + GFS + sunshine line. Which fields: chosen on 2021 to 2023 (each year predicted from the other two); the best there was 925 hPa temperature + 500 hPa height.

| | HQ validation / test error °C | HQ caught / missed / false (level) | HQ false at 12 / 15 / 20 missed | Districts error °C | One level: missed / false alarms | Two tiers: missed / false alerts / watch-only not hot |
|---|---|---|---|---|---|---|
| **Live** | **0.870 / 0.859** | **130 / 12 / 94** (31.9) | **94 / 86 / 67** | **0.986** | **685 / 1,536** (32.4) | **391 / 571 / 1,885** |
| + 850 hPa only (scan) | 0.873 / 0.857 | 127 / 15 / 87 (32.0) | | 0.985 | 587 / 1,754 | 387 / 567 / 1,890 |
| + 925 hPa + 500 hPa height (best on validation) | 0.861 / 0.838 | 122 / 20 / 76 (32.2) | 99 / 87 / 70 | 0.976 | 559 / 1,811 | 368 / 589 / 1,955 |

Other combinations (scan, validation / test error): 925 hPa 0.866 / 0.849; 500 hPa height 0.868 / 0.853; all three 0.863 / 0.837. Line: 0.60 × HKO + 0.24 × GFS + 0.0023 × sunshine + 0.12 × 925 hPa temperature + 0.0056 × 500 hPa height − 30.7 °C.

The average error does improve: test gain 0.021 °C, 95% interval 0.009 to 0.036 (paired block bootstrap, 30-day blocks), in every year (2024 0.871 → 0.866, 2025 0.884 → 0.849, 2026 0.814 → 0.791 °C). But the gain is almost all in the cool season: May to October 0.844 → 0.838, very hot days 0.787 → 0.783 °C, and very hot days are still forecast 0.6 °C low.

**Not adopted.** It does not help the alerts, which is the main weakness. At the level chosen on validation, headquarters misses rise 12 → 20 (8 more very hot days missed for 18 fewer false alarms), and at the same number missed false alarms are no better (12 missed: 94 → 99). Districts get a slightly better error (0.986 → 0.976 °C) and fewer misses (two tiers 391 → 368), but false alerts rise 571 → 589 (3%, beyond the 1% allowance) and watch-only days 1,885 → 1,955: the same trade-off. The air above Hong Kong helps forecast winter cold surges, not how hot a summer afternoon gets. Worth keeping in mind if the product ever forecasts cold spells (older people are at risk from those too). Scripts and the downloaded fields: `/mnt/project-files/daily-experiments/2026-12-21/` (scratch).

## 2026-12-20 (fourth entry): HKO's earlier forecast for the same day; not adopted

**Data.** Station files, HKO's forecast archive and today's readings downloaded fresh; GFS had no new run yet (0 new days), so tonight's live forecast is HKO alone, as expected at this hour. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 0.986 °C; one level 32.4 °C: 685 missed, 1,536 false alarms; two tiers 32.0 / 33.0 °C: 391 missed entirely, 571 false alerts, 1,885 watch-only days not very hot. Same as the 15 December reference.

**Idea: HKO's forecast revision.** Half the missed very hot days come from a headquarters forecast that is too low. Forecasters often move toward a hot day in steps, so the change between HKO's forecast for the same day issued two days ahead and one day ahead might show which way the latest forecast is still off. Added `prev` (HKO's maximum for tomorrow as issued yesterday, two days ahead) to the HKO + GFS + sunshine line; a line through both is the same as using the revision. Not tried before: every earlier input used only the latest bulletin. Fitted on 2021 to 2023, level chosen on validation, scored once on test; districts then refitted on the new headquarters history.

| | HQ validation / test error °C | HQ caught / missed / false (level) | HQ false at 127-128 caught | Districts error °C | One level: missed / false alarms | Two tiers: missed / false alerts / watch-only not hot |
|---|---|---|---|---|---|---|
| **Live** | **0.870 / 0.859** | **130 / 12 / 94** (31.9) | **88 at 127** | **0.986** | **685 / 1,536** (32.4) | **391 / 571 / 1,885** |
| + `prev` | 0.871 / 0.859 | 128 / 14 / 88 (32.0) | 88 at 128 | 0.986 | 586 / 1,761 (32.3) | 389 / 572 / 1,890 |

The line gives `prev` a weight of 0.02 (HKO's latest forecast 0.65 → 0.63).

**Not adopted.** HKO's latest bulletin already contains what its earlier one knew: validation error is slightly worse, test error unchanged, and the alert counts only move along the same trade-off (the levels shifted by 0.1 °C; at the same number caught, false alarms are equal). Two-tier changes are within the 1% noise allowance. Patch and logs: `/mnt/project-files/daily-experiments/2026-12-20b/` (scratch).

## 2026-12-20 (third entry): why the numbers dropped, and retraining on all the latest data; adopted

**The drop was not the new data.** From 17 December the district numbers looked worse (1.013 °C, 586 missed, 1,932 false alarms against 0.986, 685, 1,536) because the daily runs at about 03:17 HKT came before GFS's next run was out, so the district history was built from HKO's forecast alone (see the second entry; fixed in PR 22). With today's fresh data and GFS present the baseline is exactly 15 December's: 0.986 °C, 685 / 1,536, two tiers 391 / 571 / 1,885.

**Idea: retrain tomorrow's forecast on all the latest data.** Until now the live headquarters line and the 33 district lines were fitted on 2021 to 2023 only, so data from 2024 on never reached tomorrow's forecast. Now they and their alert levels are refitted every run on every day with observations (README 7.24). Checked walk-forward: each test year predicted by lines refitted on all years before it.

| | Station error °C (2026 alone) | One level: missed / false alarms | Two tiers: missed / false alerts / watch-only not hot |
|---|---|---|---|
| **Fitted on 2021-2023 only (before)** | **0.986 (0.970)** | **685 / 1,536** | **391 / 571 / 1,885** |
| Lines refitted each year, levels kept | 0.980 (0.949) | 675 / 1,544 | 379 / 573 / 1,904 |
| Lines and levels refitted each year (adopted) | 0.980 (0.949) | 609 / 1,687 | 336 / 573 / 2,081 |

Headquarters: 0.859 → 0.860 °C, 130 / 12 / 94 → 130 / 12 / 93 (no real change).

**Adopted.** More data helps and the gain grows each year (2026 error −2%); with levels chosen on all years, 55 fewer very hot station-days are missed entirely at the same number of false alerts, for 196 more watch-only days. The reported test scores in `pipeline.py` stay those of the 2021-2023 fit, so later entries compare like with like. Scripts: `/mnt/project-files/daily-experiments/retrain/` (scratch).

## 2026-12-20 (second entry): GFS minus HKO, rechecked before adopting; not adopted

The team chose to adopt the 18 December idea (`gh`, GFS minus HKO at headquarters, in each district line) with the district levels held at the validation misses of the lines without it. Implemented behind `DIST_GH` and `DIST_HOLD_MISSES` and rerun after a fresh download: GFS now had a run for tomorrow, and the result changed.

**Why the 17 to 20 December baselines differed from 15 December.** `districts()` fits and scores the district lines on the history of *tonight's* live headquarters model (`p_val[live]`, `p_test[live]`). When GFS has no run yet for tomorrow, tonight's live model is HKO alone (`hko_cal`), so the whole district history, levels and test counts are computed from HKO alone. That happened on every daily run from 17 to 20 December (they run at about 03:17 HKT, before GFS's 00 UTC run is published). With GFS present, the baseline is exactly the 15 December reference: station error 0.986 °C, one level 685 missed / 1,536 false alarms, two tiers 391 / 571 / 1,885.

**`gh` with the proper headquarters forecast (HKO + GFS + sunshine).** On 18 December `gh` looked strong only because it supplied the GFS information that the HKO-only history lacked.

| | Test error °C | One level: missed / false alarms | Two tiers: missed / false alerts / watch-only not hot |
|---|---|---|---|
| **Live (HKO + GFS + sunshine history)** | **0.986** | **685 / 1,536** (32.4 °C) | **391 / 571 / 1,885** (32.0 / 33.0) |
| + `gh`, levels held at live's validation misses | 0.987 | 597 / 1,692 (32.3 °C) | 401 / 553 / 1,859 (32.0 / 33.0) |

**Not adopted.** No gain in error (0.986 → 0.987 °C); with one level it only trades misses for false alarms, and with two tiers misses rise 391 → 401 (2.6%, beyond the 1% allowance). The code is kept as a patch in `/mnt/project-files/daily-experiments/2026-12-18/dist_gh.patch` (scratch). The comparisons in the 17, 19 and 20 December entries were all made on the HKO-only history; their conclusions (not adopted) stand, but should be rechecked once districts use the full history.

## 2026-12-20

**Data.** Station files, HKO's forecast archive and GFS all downloaded fresh; nothing blocked (the HKO archive took about an hour; `eccodes` and `joblib` had to be installed in this environment first). GFS has no run yet for 21 December, so tonight's live forecast fell back to HKO alone. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as 17 to 19 December: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 1.013 °C (validation 1.0130); one level 32.3 °C: 586 missed, 1,932 false alarms (2,205 at 500 missed); two tiers, watch 31.9 / alert 33.1 °C: 333 missed entirely, 620 false alerts, 2,307 watch-only days that were not very hot.

**Idea: today's station difference beyond what GFS expected.** Each district line already has `d0` (today's maximum at the station minus at headquarters) and `gd` (GFS's difference for tomorrow). Added `gd0`, GFS's difference for *today* (the run issued yesterday), so the line can keep only the part of today's difference that GFS did not expect, a local effect more likely to last, rather than the part that came from today's weather. Variant: `d0 − gd0` in place of `d0`. Not tried before: 7.22 added yesterday's difference, today's minimum difference and today's headquarters maximum, never GFS's forecast for today. Fitted on 2021 to 2023, levels by the existing rules on validation, scored once on test.

| | Validation error °C | Test error °C | One level: missed / false alarms | False at 333 / 400 / 500 missed | Two tiers: missed / false alerts / watch-only not hot |
|---|---|---|---|---|---|
| **Live** | **1.0130** | **1.013** | **586 / 1,932** (32.3 °C) | **2,925 / 2,580 / 2,205** | **333 / 620 / 2,307** (31.9 / 33.1) |
| + `gd0` | 1.0150 | 1.012 | 579 / 1,938 (32.3 °C) | 2,917 / 2,583 / 2,186 | 328 / 615 / 2,307 (31.9 / 33.1) |
| `d0 − gd0` instead of `d0` | 1.0165 | 1.014 | 508 / 2,140 (32.2 °C) | 2,883 / 2,587 / 2,177 | 316 / 616 / 2,312 (31.9 / 33.1) |

Test error by year unchanged (2024 1.037, 2025 1.005, 2026 0.992 °C); better at 20 of 33 stations. Today's and GFS's differences are only loosely related (correlation 0.40).

**Not adopted.** Validation error got worse (1.0130 → 1.0150 °C), so it would not be chosen on 2021 to 2023; the test changes (5 fewer missed, 5 fewer false alerts, 0.001 °C) are within the 1% noise allowance, and at the same number missed the false alarms barely move. Today's station difference already carries what it can; what GFS expected for today adds nothing. Scripts: `/mnt/project-files/daily-experiments/2026-12-20/` (scratch).

## 2026-12-19

**Data.** Station files, HKO's forecast archive and GFS all downloaded fresh; nothing blocked (`fetch_gfs.py` needed the `eccodes` Python package installed in this environment first). The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as 17 and 18 December: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 1.013 °C (validation 1.0130); one level 32.3 °C: 586 missed, 1,932 false alarms (2,205 at 500 missed); two tiers, watch 31.9 / alert 33.1 °C: 333 missed entirely, 620 false alerts, 2,307 watch-only days that were not very hot.

**Idea: correct each district by its own recent error.** For each station and issue day, add k × the station's average error (observed minus forecast) over a past window of W days that ends 62 days earlier, because the station files arrive about once a month. Aimed at stations whose difference from headquarters drifts, such as the coastal ones that ran hotter in 2024 to 2026 (7.16). Not tried before: 7.18 tested correcting the *headquarters* forecast by HKO's errors of the last 3 or 7 days, never a lagged per-station correction. W (60, 120, 180, 365) and k (0.25 to 1) chosen on 2021 to 2023 only, with each validation year's errors from lines fitted on the other two; on test the error history is the lines' own errors on 2021 to 2023, then on the test days as they pass.

| | Validation error °C | Test error °C | One level: missed / false alarms | False at 333 / 400 / 500 missed | Two tiers: missed / false alerts / watch-only not hot |
|---|---|---|---|---|---|
| **Live** | **1.0130** | **1.013** | **586 / 1,932** (32.3 °C) | **2,925 / 2,580 / 2,205** | **333 / 620 / 2,307** (31.9 / 33.1) |
| + lagged station error, W 120 days, k 0.25 (best on validation) | 1.0116 | 1.008 | 539 / 2,017 (32.3 °C) | 2,926 / 2,589 / 2,190 | 310 / 663 / 2,367 (31.9 / 33.1) |

Larger k or a shorter window made validation worse (k 1, W 60: 1.0318 °C). Test error by year 2024 1.037 → 1.032, 2025 1.005 → 1.000, 2026 0.992 → 0.988 °C; better at 23 of 33 stations.

**Not adopted.** The error gain is small (0.005 °C on test, 0.001 on validation) and the alerts only move along the same trade-off: fewer misses (586 → 539; two tiers 333 → 310) but more false alarms (1,932 → 2,017; false alerts 620 → 663), and at the same number missed the false alarms are unchanged (2,925 → 2,926 at 333 missed). A two-month-old error says little about tomorrow. Scripts: `/mnt/project-files/daily-experiments/2026-12-19/` (scratch).

## 2026-12-18

**Data.** Station files, HKO's forecast archive and GFS all downloaded fresh; nothing blocked (the HKO archive download is slow, about an hour). The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Same as 17 December: headquarters test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms. Districts: station error 1.013 °C (validation 1.0130); one level 32.3 °C: 586 missed, 1,932 false alarms (2,205 at 500 missed); two tiers, watch 31.9 / alert 33.1 °C: 333 missed entirely, 620 false alerts, 2,307 watch-only days that were not very hot.

**Idea: let each district weigh GFS against HKO itself.** Each district line gets one more input, `gh` = GFS's maximum minus HKO's forecast maximum for headquarters (both issued the day before). The headquarters forecast gives every station the same mix (0.65 HKO, 0.34 GFS); with `gh` each station can lean more on GFS or on HKO. Not tried before: 7.22 and 7.23 added GFS fields *at the station minus at headquarters*, never the disagreement between the two forecasts at headquarters. Fitted on 2021 to 2023, levels by the existing rules on validation, scored once on test.

| | Validation error °C | Test error °C | One level: missed / false alarms | False at 500 missed | Two tiers: missed / false alerts / watch-only not hot |
|---|---|---|---|---|---|
| **Live** | **1.0130** | **1.013** | **586 / 1,932** (32.3 °C) | **2,205** | **333 / 620 / 2,307** (31.9 / 33.1) |
| + `gh`, levels by today's rules | 0.9720 | 0.987 | 700 / 1,464 (32.4 °C) | 2,022 | 404 / 556 / 1,858 (32.0 / 33.0) |
| + `gh`, levels set so validation misses are no more than live's | | | 595 / 1,697 (32.3 °C) | | 332 / 556 / 2,130 (31.9 / 33.0) |

Better error in every year (test 2024 1.037 → 1.007, 2025 1.005 → 0.978, 2026 0.992 → 0.970 °C) and at 31 of 33 stations; at every number missed on test, 8 to 12% fewer false alarms (e.g. 2,925 → 2,680 at 333 missed). Very hot station-days are forecast a little lower (bias −0.56 → −0.70 °C), so the levels the current rules choose move up.

**Not adopted (yet).** At the levels chosen by today's rules the misses rise (one level 586 → 700, two tiers 333 → 404), which the adoption rule does not allow. The forecast itself is better; holding the validation misses at today's count keeps test misses level (two tiers: 333 → 332) and cuts false alerts 620 → 556 and watch-only non-hot days 2,307 → 2,130. Adopting it means also changing how the district levels are chosen, which is the team's decision; asked in the thread. Scripts: `/mnt/project-files/daily-experiments/2026-12-18/` (scratch).

## 2026-12-17

**Data.** Station files (`fetch_data.py`), HKO's forecast archive (`fetch_forecasts.py`) and GFS (`fetch_gfs.py`) all downloaded fresh; nothing blocked. The two-tier district alert is on `ai`.

**Baseline (`python pipeline.py`, unchanged code).** Headquarters: test error 0.859 °C, 130 very hot days caught, 12 missed, 94 false alarms (same as before). Districts: station error 1.013 °C, one level 32.3 °C: 586 missed, 1,932 false alarms (2,205 at 500 missed); two tiers now chosen at watch 31.9 / alert 33.1 °C: 333 missed entirely, 620 false alerts, 2,307 watch-only days that were not very hot. These differ from the 15 December reference (0.986 °C; 391 / 571 / about 1,885 at watch 32.0 / alert 33.0) with the same code and the same headquarters forecast, most likely because the freshly downloaded station files (now to November 2026) differ from the ones used then; the exact cause was not found. All comparisons below are against today's baseline on today's data.

**Idea: partial pooling of the district lines.** Each station's line (10 inputs, fitted on about 1,000 days) is shrunk toward one line shared by all stations (same inputs, each station keeps its own intercept): coefficients minimise the station's squared error plus λ × days × the squared distance from the shared line (inputs scaled). λ = 0 is the live model. λ chosen on validation only (each validation year predicted from lines, and a shared line, fitted on the other two). Not tried before: the boosted-tree model for all stations (7.22) replaced the lines rather than shrinking them.

| λ | Validation error °C | Test error °C | Missed | False alarms | False at 500 missed | Two tiers: missed / false alerts / watch-only not hot |
|---|---|---|---|---|---|---|
| **0 (live)** | **1.0130** | **1.013** | **586** | **1,932** | **2,205** | **333 / 620 / 2,307** |
| 0.003 | 1.0124 | 1.013 | 584 | 1,939 | 2,205 | 332 / 619 / 2,322 |
| 0.03 (best on validation) | 1.0120 | 1.016 | 587 | 1,949 | 2,245 | 332 / 628 / 2,340 |
| 1 | 1.0181 | 1.030 | 612 | 2,030 | 2,352 | 358 / 638 / 2,370 |

**Not adopted.** The validation gain is 0.001 °C (noise), and at the λ chosen on validation the test is worse on every count: error +0.003 °C, false alarms +17, false at 500 missed +40. The stations really do differ in how they respond to wind, sunshine and the GFS difference, so the per-station lines are not overfitted enough for pooling to help. Script: `/mnt/project-files/daily-experiments/2026-12-17/` (scratch).
