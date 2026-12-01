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

- `pipeline.py`: trains Ridge and gradient boosting on HKO daily data in `data/raw/` (not committed), predicts tomorrow's maximum temperature, writes `demo/forecast.js`. The alert fires at a predicted 32°C; a very hot day is 33°C or more.
- `index.html` (on `ui`): landing page for GitHub Pages, embeds the live demo.
- `demo/index.html` (on `ui`): one static page, two screens.
  - Family phone: heat forecast, "Check on Mum now", alert with call button if no reply in the set time. Traditional Chinese or English and an A+ larger-text mode, saved per device. All family app text is in the `T` table in the script; add new strings in both languages.
  - Family app tabs: Today (status, heat card with drawn scene, log), Week (7-day summary), Family (account members and roles, person looked after, home profile, check-in and reminder settings, privacy and delete). First-run setup with consent.
  - Home screen: bilingual (Traditional Chinese and English) I'm OK / I need help buttons, automatic check-ins and water/cooling reminders on very hot days, optional Cantonese voice.
  - State lives in `localStorage`, so the screens only sync within one browser.

## How to work

- Test UI changes in a browser (Playwright is available) before committing, with and without `demo/forecast.js`.
- Update the README in the same commit when behaviour, paths or the `forecast.js` fields change.
- Tell the user what you changed and how you checked it.
- After each UI change: commit and push to `ui`, then republish `demo/index.html` to the existing private preview artifact (https://claude.ai/artifact/HGRPuoCYwqk6BSU5a42udC, slug `83b968b8-88ca-4114-b4f5-73fefc0a9bfb`) and give the user the link. The landing page (`index.html` plus `demo/index.html`) has its own preview artifact (slug `09701c69-2d5b-4403-b5f3-b7960eedd850`). The repo is public; once GitHub Pages is on for `ui`, the site is https://eshaha-r.github.io/Hylas/ and updates on every push.
