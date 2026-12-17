# Daily experiment log (forecast model)

One entry per daily run, newest first: the idea tried, before and after numbers, and whether it was adopted. Test years 2024 to October 2026; everything fitted and every level chosen on 2021 to 2023 only. District counts are summed over the 33 stations (4,743 very hot station-days). "False at 500 missed" slides the one-level alert on the test days until 500 are missed (diagnosis only: it shows whether an idea is really better or only moves along the same trade-off).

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
