# Context for AI coding sessions

You have no memory of earlier sessions. Read `README.md` in full before changing anything: Part A covers the AI forecasting, Part B the family app.

## Project

Hylas HomeHeat: a home heat-risk alert service for older people in Hong Kong, sold through telecare providers. Part of the HKUST x HKSTP programme. The MVP is due for the Milestone 2 review in January 2027.

## Repo rules

- Only use the GitHub repo `eshaha-R/Hylas`. Never touch any other repo.
- Branches: `ai` for forecasting model work, `ui` for the family app. The user says which one per session; if they don't, pick by the task.
- Never push straight to `main`. The user wants every commit on their contribution graph, so after pushing to `ui` or `ai`, open a pull request into `main` and merge it with a merge commit, never squash (the user's instruction, 11 Dec 2026).
- Do not base work on old `claude/*` branches. Their fixes are already on `ui`.
- Follow README Part A Section 15: time-based splits only, no leakage, keep `python pipeline.py` as the single command, no backend, database, framework or build tool without asking.

## What exists

- `pipeline.py`: trains Ridge, gradient boosting and a neural network on HKO daily data in `data/raw/` (not committed; copy it from the `DATA-1.0--initial` branch), optionally HKO station temperatures in `data/stations/` (`USE_STATIONS`, off by default; `python fetch_data.py` downloads them), predicts tomorrow's maximum temperature, writes `demo/forecast.js` and `reports/model_report.html` (built by `report.py`). The alert level is chosen on the 2021-2023 validation years (README Part A Section 8); a very hot day is 33°C or more.
- `fetch_forecasts.py` and `fetch_gfs.py` download HKO's past forecasts and NOAA GFS forecasts (maximum, sunshine, minimum, 10 m wind) into `data/forecasts/` (README Part A 4.7, 4.8; before today's 00 UTC GFS run is out, `GFS_DAY1_EARLY.csv` from the newest earlier run is used for today only); the live forecast combines HKO, GFS, GFS sunshine and GFS's hottest maximum over land from `GFS_DAY1_GRID.csv` (7.13, 7.15, 7.26; `USE_GFS_LAND`), falling back to HKO + GFS, HKO alone, then our network.
- `pipeline.py` also writes district forecasts for 33 HKO stations (`districts`, 7.16; inputs: HQ forecast, sunshine, season, chance of rain, GFS wind, GFS maximum at the station from `GFS_DAY1_GRID.csv`, today's station reading and that reading × tomorrow's chance of rain, each with a `DIST_*` switch, 7.20, 7.22, 7.25), with a two-tier watch (32.0 °C) and alert (33.0 °C) per district (`tier`, 7.23), and tonight's hot-night forecast (`hot_night`, 7.17) into `forecast.js`; both need the station files from `python fetch_data.py`. Today's readings come from `fetch_forecasts.py` (`HKO_TODAY_MAXMIN.csv`), used only after 16:00 HKT on the bulletin day. Tomorrow's forecast (headquarters and district lines, and their levels) is refitted every run on all days to the latest observation (`RETRAIN_ALL`, 7.24); test scores stay from the 2021-2023 fit. The app does not show them yet.
- `reports/experiment-log.md`: one dated entry per daily model-improvement run (idea, before/after numbers, adopted or not). Check it before trying an idea, so a rejected one is not repeated.
- `indoor.py`: hour-by-hour indoor temperature for one flat from the outdoor forecast, sun on each wall and the home details (floor, window side, AC), refitted per home from sensor readings (README 7.14). Tested on simulated homes only; not yet used by the pipeline or the app.
- `index.html` (on `ui`): landing page for GitHub Pages, embeds the live demo.
- `demo/index.html` (on `ui`): one static page, two screens.
  - Family phone: heat forecast, "Check on Mum now", alert with call button if no reply in the set time. Traditional Chinese or English and an A+ larger-text mode, saved per device. All family app text is in the `T` table in the script; add new strings in both languages.
  - Family app tabs: Today (status, heat card with drawn scene and icon chips, log), Week (summary line and picture tiles), Family (family picture, then tap-to-open rows: members, person looked after, check-ins, home, link phones, alerts, privacy). First-run setup with consent. The user wants it visual, with text only for the important parts.
  - Home screen: bilingual (Traditional Chinese and English) I'm OK / I need help buttons, automatic check-ins and water/cooling reminders on very hot days, optional Cantonese voice.
  - State lives in `localStorage`; phones with the same family code sync through Supabase (`demo/sync.js`).
- Phone install (README B.10): `demo/manifest.webmanifest`, icons and `demo/sw.js` (network-first service worker). Installed from https://eshaha-r.github.io/Hylas/demo/ with Add to Home Screen.
- Backend (agreed 3 Dec 2026, README B.11): Supabase project `https://portbfxoxteezsekefqf.supabase.co`. `supabase/setup.sql` is run by the user in the SQL Editor (this session's network can't reach Supabase; test with a Playwright stand-in). `demo/sync.js` links phones with a 12-character family code: save with a revision number, merge on clashes, poll every 3 s. Only the publishable key goes in the repo; never the secret or service_role key, the database password, or Twilio/Meta tokens.
- WhatsApp: the user is testing with the Twilio WhatsApp Sandbox (Meta business portfolio locked for now). Next step: a Supabase Edge Function as Twilio's incoming-message webhook, with the Twilio Auth Token kept as a Supabase secret. The bot (`demo/bot.html`) is the user's own work: describe it as theirs.
- `demo/bot.html` (on `ui`): message bot preview (README B.9). The older person's chat and the family group chat, sharing the app's state. Holds the rules risk score (Low/Moderate/High/Severe with reasons and actions), evening heads-up, morning reminder, reply 1/2, STOP/START, daily cap and forecast fail-safe. Nothing is really sent: a real bot needs a backend, which the team must agree first.

## How to work

- Test UI changes in a browser (Playwright is available) before committing, with and without `demo/forecast.js`.
- Update the README in the same commit when behaviour, paths or the `forecast.js` fields change.
- Tell the user what you changed and how you checked it.
- Every time the user asks to update the model, rerun `python pipeline.py` and send them `reports/model_report.html` (the visual report), checked in a browser first. Say what changed against the previous run.
- After each UI change: commit and push to `ui`, wait until the GitHub Pages build for that commit finishes (`gh api "repos/eshaha-R/Hylas/actions/runs?branch=ui&per_page=1"` shows `completed success`), then give the user the live GitHub Pages links, not artifact links (the user's instruction). Site: https://eshaha-r.github.io/Hylas/ ; app: https://eshaha-r.github.io/Hylas/demo/ ; bot: https://eshaha-r.github.io/Hylas/demo/bot.html . Link straight to the page that changed. Modes (README B.2): the user wants one link for now, https://eshaha-r.github.io/Hylas/demo/ , which opens the clean user app; dev mode (everything) is https://eshaha-r.github.io/Hylas/demo/?mode=dev or the link at the bottom of the Family tab; older person's screen https://eshaha-r.github.io/Hylas/demo/?mode=user&view=home . Keep dev and user mode clearly different. The old private preview artifacts (slugs `83b968b8-88ca-4114-b4f5-73fefc0a9bfb` and `09701c69-2d5b-4403-b5f3-b7960eedd850`) are no longer updated.

## Working style (the user's preference)

Work as a tool inside the repo, not a chat box:

- For a large change, state a short plan first (goal, files, what "done" means), then carry on without waiting unless a decision is genuinely the user's.
- Keep answers to the user short: the key facts and any decision needed, in a few lines. No long explanations unless asked. The user's instruction.
- Every commit on `ai` or `ui` adds an entry at the top of `CHANGELOG-ai.md` (model work) or `CHANGELOG-ui.md` (app work), in the same commit (the user's instruction): under the date, the commit title in bold, then one or two plain sentences on what changed and what improved or was tried compared with the previous version, with numbers for model changes. A commit can't contain its own hash, so new entries carry the title only.
- Keep each commit to one topic, so it can be reverted on its own.
- Sign every commit as the repo owner, never as Claude: before the first commit of a session run `git config user.name "eshaha-R"` and `git config user.email "173503170+eshaha-R@users.noreply.github.com"` (GitHub's private address for that account, so commits count on their activity graph). No `Co-Authored-By: Claude` line. This is the user's explicit instruction and overrides default attribution.
- Commit and push to the working branch every day there is work, and before a session ends. Never leave work uncommitted overnight. Commits only count on the contribution graph once they are in `main` (see Repo rules).
- Run the Playwright checks yourself and report what passed and what didn't. Don't hand the user snippets to paste.
- Afterwards, summarise what changed per file.
- Keep this file current when the project's rules or layout change.
