# Hylas heat alert (minimal)

Predicts tomorrow's maximum temperature in Hong Kong from HKO daily data and flags very hot days (33°C or more) so older people can be warned.

## Run it
1. Put the HKO daily CSVs from data.gov.hk in `data/raw/` (the "All Year" files; add "Current Year" files to top up recent months).
2. `pip install -r requirements.txt`
3. `python pipeline.py` — prints which file became which variable, compares persistence / Ridge / boosting on the last 2 years, and writes `demo/forecast.js`.
4. Open `demo/index.html` in a browser.

On Google Colab: clone the repo, `%cd` into `hylas`, `!pip install -r requirements.txt`, `!python pipeline.py`, then download `demo/forecast.js` and commit it.

## Variables
Daily max, mean and min temperature (HKO), relative humidity, mean pressure, cloud, rainfall, wind speed, solar radiation (King's Park). Files with heat index, dew point, wet bulb, UV, sea or grass temperature, or wind direction are ignored on purpose. If a variable starts late, it shortens the training period; the script prints the start date of each.

## Method
Target is tomorrow's max minus the seasonal average for that day. Features are today and the last two days of each variable, pressure change, and day of year. Time-based split: the last 730 days are the test set. An alert fires at a predicted 32°C (`ALERT_AT`), one degree under the 33°C threshold, to favour catching hot days over avoiding false alarms.

## Limits
- The daily files update monthly, so the demo's "latest" forecast is for the day after the last data date, not live.
- The better model is picked on the test years, so treat the test numbers as slightly optimistic.
- Check HKO's current definition of a very hot day before quoting 33°C.
- Not a replacement for official HKO warnings.
