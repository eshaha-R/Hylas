# Model update, 13 December 2026: summary for the team

Short version of what changed in the forecasting model and what we learned. Details: README Part A, sections 7.15 to 7.19. Charts: [`model_report.html`](model_report.html) (open in a browser).

Fitted on 2021 to 2023 and tested once on 2024 to October 2026 (1,034 days, 142 very hot days). The previous model is kept as the fallback.

## The live forecast, before → now

| | Before | Now |
|---|---|---|
| Average error | 0.884 °C | **0.859 °C** |
| False alarms (3 summers) | 102 | **94** |
| Very hot days caught (of 142) | 131 | 130 |

## What worked (now in `pipeline.py`)

- **Sunshine forecast from NOAA GFS.** Sunny days heat up more than HKO's whole-degree forecast shows. Better in all 6 years tested; this is the new live model. `USE_GFS_SUN = False` gives exactly the old model.
- **District forecasts for 33 areas** (`districts` in `forecast.js`). Error where people live: 1.33 → 1.12 °C. False alarms −40%. Misses +15%: hot inland areas now miss far fewer (Sheung Shui 92 → 23), cooler coastal areas miss more (Wong Chuk Hang 9 → 49).
- **Hot-night forecast**, minimum of 28 °C or more (`hot_night` in `forecast.js`). Error 0.64 °C; 105 of 144 hot nights caught, 55 false alarms.
- **Location (height, distance to the sea).** For places with no weather station: 1.35 → 1.19 °C. Research only, not in the pipeline.

## What didn't help (tested, not adopted)

- Cloud cover and humidity forecasts (GFS and HKO): nothing beyond what sunshine adds.
- Words in HKO's forecast ("sunny", "showers"...): small, and sunshine does it better.
- Correcting by HKO's errors over the last few days; adding our own network back in.
- Refitting on more recent years; other ways of computing the chance; a yes/no classifier.
- A separate alert level per district: too few hot days per area, so it missed more.
- Partly: today's reading at the district station gave the best district result (1.07 °C), but needs HKO's live feed read every day after 4 pm. Possible later.

## Where we are

- **The outdoor forecast at HKO headquarters is close to its limit** with open data: each idea above moved the error by about 0.01 °C or less. The next real step would be the European model (ECMWF), whose archive is not reachable from our environment yet.
- **The bigger gains are in forecasting the right thing:** the district, the night and the inside of the home.

## First indoor test on real homes

Open data from 43 homes of people aged 65+ in Bath, UK (University of Bath, CC BY 4.0). Tomorrow's indoor maximum:

| | Error | Indoor hot days caught (of 301) |
|---|---|---|
| Outdoor forecast only | 1.94 °C | 79 |
| Plus today's indoor sensor reading | **0.77 °C** | 239 |

The sensor reading matters most, even in homes the model has never seen. Homes differ up to 3× in how much they heat up. UK homes have no AC: treat this as a lesson, not a Hong Kong number. Our own `indoor.py` (README 7.14) is tested on simulated homes only.

## Data to collect in the pilot, besides indoor temperature

1. **District or nearest street** of each home: picks the right district forecast. Most important.
2. **Indoor humidity**: most sensors already record it; needed for heat stress.
3. **Home details**: floor (top floor?), window direction, AC (has it, uses it when). The app already asks.
4. **Sensor setup**: a reading every 10 minutes, bedroom preferred, out of direct sun.
5. **AC on/off**, if a smart plug or the sensor can log it (optional).
6. **Alert log**: alerts sent, replies, any health events. Evidence that the service works.

All weather data used is open and free.

## For the app team (`ui`)

- New fields in `demo/forecast.js`, not shown in the app yet: `districts` (forecast and alert per area), `hot_night` (tonight's minimum and alert), `gfs_sun`. Existing fields are unchanged. Format: README Part A, section 9.
- `demo/forecast.js` was deleted on `ui` in the commit "I need help" escalation in test mode (f2b375d), probably by accident. It is back on `main`; `ui` still needs it restored, or the live app shows "No forecast".

## How to update the data

```
python fetch_forecasts.py   # HKO bulletins, a few minutes
python fetch_gfs.py         # NOAA GFS: maximum, sunshine, minimum (first run about 30 minutes)
python fetch_data.py        # HKO station files for districts and hot nights, about 2 minutes, monthly
python pipeline.py
```
