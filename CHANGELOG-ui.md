# Changelog: `ui` branch (family app, home screen, bot, landing page)

One entry per commit, newest first: what changed and what improved on the previous version, in one or two sentences. Each commit adds its own entry. Live app: https://eshaha-r.github.io/Hylas/demo/

## 2026-12-20

- **Fix: "I'm on it" button was blank.** In the help alert its white text sat on a white button; it now shows in red.
- **Calmer, minimal look for the family app.** Before: heavy bold type, shadowed boxes, a black slab button and solid colour icon blocks; now one light typeface (Inter), flat cards with hairline edges, thin heat numerals, tinted icons and a refined "Check on Mum now" pill with a bell. Also removed the stray black dash on an empty Week. Mum's screen unchanged.

## 2026-12-15

- **Forecast file back in the app.** `demo/forecast.js` had been deleted on `ui` by mistake on 13 December, so the live app showed "No forecast"; it is restored from the latest model run (tomorrow, 16 December: 20.7 °C, no alert). No app code changed.

## 2026-12-14

- **Simpler Mum's screen and Family tab.** Mum's screen now shows only the temperature (bigger) and the two buttons, both on one phone screen (before, "I need help" was below the fold), with a message only when something needs doing. The Family tab drops from 7 rows to 4 in the normal app; check-in settings use defaults and privacy opens from a link at the bottom.
- **Sensor reading counts in the risk.** Before, the reading was display only; now a reading from the last 30 minutes raises the day's risk and today's forecast if the flat is warmer than estimated, and 32 °C or more starts a check-in at once. A cooler reading never lowers the warning, since AC or open windows can change.

## 2026-12-13

- **Live sensor reading on Today.** New: the heat card shows the home sensor's latest reading ("29.7° inside now · just now"), greyed after 30 minutes. No sensor exists yet, so dev mode has a "Simulate sensor reading" button; the reading does not change alerts yet.
- **Home details as picture tiles.** Setup step 4 and the Family "About the home" row used four drop-down lists of long sentences; now each question is a row of tappable pictures (floor, window side, cooling, who lives there) with one- or two-word labels in both languages.
- **Mum's screen: fewer words, bigger pictures.** Each message is now one Chinese line and one short English line (before: up to three lines plus a long English sentence); hot-day advice is two picture tiles (water, cooling), the date is shorter and the voice button is an icon.
- **Indoor estimate on Today.** Before, the heat card showed only the outdoor forecast unless a sensor existed; now the app estimates Mum's flat hour by hour from the home details (same model as `indoor.py`, labelled "estimate"), and the warning uses it. Also fixed the hottest-hours chip for heat that lasts past midnight.
- **"I need help" escalation, test mode.** Before, a help press alerted the family once; now the alarm repeats every minute, everyone plus the backup contact is alerted again at 3 minutes, and an emergency step is shown at 8 minutes (test only: no call is ever made). "I'm on it" stops it and tells Mum's screen.

## 2026-12-11

- **Changelog renamed to `CHANGELOG-ui.md`.** So the `ai` and `ui` changelogs can both live in `main` without clashing.
- **CLAUDE.md: keep answers short.** Records the user's request for short replies with only the key facts.
- **Changelog added.** This file, filled in for every commit not yet in `main`, and a CLAUDE.md rule that each commit adds its own entry.
- **88ec093 Optional profile photos.** Family members and the person looked after can add a photo; it shows in the family picture, member list and Today status, and is shrunk to a few KB so syncing stays fast. Without a photo, each person keeps a coloured initial.
- **0471ce4 Week tab as a weather-style 7-day card.** The previous version's grey number boxes looked like a form, so the week now uses the same coloured sky card as Today, with one row per day (weather icon, temperature bar, Mum's check-in mark).
- **ce2e541 One link opens the clean user app.** https://eshaha-r.github.io/Hylas/demo/ now opens the version without demo tools; dev mode is reached from the bottom of the Family tab or `?mode=dev`, instead of needing three different links.
- **712c6de Pictures first, fewer words.** The Family tab went from about four phone screens of forms to one screen: a family picture, then short rows with icons that open on tap. Heat advice on Today became icon chips and the log got icons.

## 2026-12-03

- **71b1b6c In-app links to switch mode.** An installed iPhone app keeps its own storage, so links in Safari couldn't change its mode; dev mode now has buttons that do.
- **13fea05 Dev and user modes.** A clean user version without prototype tools, and a dev version with everything, chosen by link and remembered per device.
- **4609e9d Demo tools folded away; Today starts with the check-in.** The check-in button comes first and the forecast right after it, so the page is less busy than before.
- **88758e6 Accuracy replay fix.** The hot-day replay now uses each day's own alert flag, so its hits and false alarms match the model's published counts.
- **b3b8963 Home screen readable on tall phones.** The drawn sky no longer grows behind the text, and the text has a darker backing in light and dark mode.
- **ccf04ca Phones linked through Supabase.** Phones that share a 12-character family code now see the same check-ins within about 3 seconds; before, every phone was on its own.
- **160f5d6, 77d2179, edb923c CLAUDE.md working rules.** Share GitHub Pages links, sign commits as eshaha-R, and commit every working day.
- **c4efcc1 Light mode by default.** A Light / Dark / Auto theme button; before, the app always followed the phone's setting.
- **2a214a4 Installable on a phone.** Added the app manifest, icons and an offline-capable service worker, so it can be added to the home screen.
- **30911c7 Message bot preview (the user's bot).** WhatsApp-style chats for the older person and the family group, sharing the app's state, with the risk score, STOP and a daily message cap.

## 2026-12-01

- **0757a08 CLAUDE.md: landing page and preview links.**
- **8b05209 Landing page for GitHub Pages.** A product page with the live app embedded, plus a new home screen and shorter Today and setup screens.
- **15b997c Family account, setup with consent, week view, reminders, Cantonese voice.** The app went from a single check-in screen to a family account with members and roles, a consent step, a 7-day view and hot-day reminders.
- **d85561c Redesign with a weather-style heat card.** The heat forecast became a coloured card with a drawn scene that changes with the temperature.
- **f5e43b9 Traditional Chinese and larger text.** Every family app string in both languages, plus an A+ mode.

## 2026-11-30

- **faeaf04 Forecast accuracy in the app.** Hit rate, false alarms and a replay of the hottest test days, folded under "About this forecast".
- **28d158e Forecast age.** The app shows how old the forecast is and stops treating an old one as today's.
- **e51f4ac First family check-in app.** Heat alert, "Check on Mum now", and an alert with a call button if there is no reply in time.
- **346e929 README split** into Part A (AI) and Part B (UI).
