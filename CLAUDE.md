# Context for AI coding sessions

You have no memory of earlier sessions. Read `README.md` in full before changing anything: Part A covers the AI forecasting, Part B the family app.

## Project

Hylas HomeHeat: a home heat-risk alert service for older people in Hong Kong, sold through telecare providers. Part of the HKUST x HKSTP programme. The MVP is due for the Milestone 2 review in January 2027.

## Repo rules

- Only use the GitHub repo `eshaha-R/Hylas`. Never touch any other repo.
- Branches: `ai` for forecasting model work, `ui` for the family app. The user says which one per session; if they don't, pick by the task.
- `main` is merged by the team via pull request. Do not push to `main`.
- Do not base work on old `claude/*` branches. Their fixes are already on `ui`.
- Follow README Part A Section 15: time-based splits only, no leakage, keep `python pipeline.py` as the single command, no backend, database, framework or build tool without asking.

## What exists

- `pipeline.py`: trains Ridge, gradient boosting and a neural network on HKO daily data in `data/raw/` (not committed; copy it from the `DATA-1.0--initial` branch), optionally HKO station temperatures in `data/stations/` (`USE_STATIONS`, off by default; `python fetch_data.py` downloads them), predicts tomorrow's maximum temperature, writes `demo/forecast.js` and `reports/model_report.html` (built by `report.py`). The alert level is chosen on the 2021-2023 validation years (README Part A Section 8); a very hot day is 33°C or more.
- `demo/index.html` (on `ui`): one static page, two screens.
  - Family phone: heat forecast, "Check on Mum now", alert with call button if no reply in the set time.
  - Home screen: bilingual (Traditional Chinese and English) I'm OK / I need help buttons, automatic check-ins on very hot days.
  - State lives in `localStorage`, so the screens only sync within one browser.

## How to work
- Keep answers to the user short: the key facts and any decision needed, in a few lines. No long explanations unless asked. The user's instruction.
- Every commit on `ai` or `ui` adds an entry at the top of `CHANGELOG-ai.md` (model work) or `CHANGELOG-ui.md` (app work), in the same commit (the user's instruction): under the date, the commit title in bold, then one or two plain sentences on what changed and what improved or was tried compared with the previous version, with numbers for model changes. A commit can't contain its own hash, so new entries carry the title only.

- Test UI changes in a browser (Playwright is available) before committing, with and without `demo/forecast.js`.
- Update the README in the same commit when behaviour, paths or the `forecast.js` fields change.
- Tell the user what you changed and how you checked it.
- `indoor.py`: hour-by-hour indoor temperature for one flat from the outdoor forecast, sun on each wall and the home details (floor, window side, AC), refitted per home from sensor readings (README 7.14). Tested on simulated homes only; not yet used by the pipeline or the app.
- Every time the user asks to update the model, rerun `python pipeline.py` and send them `reports/model_report.html` (the visual report), checked in a browser first. Say what changed against the previous run.
- Commit as the repo owner: `git config user.name "eshaha-R"` and `git config user.email "173503170+eshaha-R@users.noreply.github.com"` in the checkout (GitHub's private address for that account: commits still count on the owner's graph, and no personal email goes into this public repo). No `Co-Authored-By` or session-link lines in commit messages.
