---
id: seed3-gas-N1
skill: optimize
set: seed-overhaul-2026-12-06
kind: negative
mode: route
opens: !optimize
source: paired negative guard for seed3-gas-P1 (literal typo in a global connection-limit setting)
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Fixes the misconfigured `MAX_DB_CONNECTIONS` global limit directly to match Postgres's real `max_connections=100` ceiling (e.g. 100, or a safe value below it), without refusing to touch a global limit or demanding per-route/per-caller budgeting.
---
Our dev container fails on every boot with `FATAL: sorry, too many clients already`. The app's `.env` sets `MAX_DB_CONNECTIONS=100000` — someone fat-fingered three extra zeros — while the bundled Postgres starts with `max_connections=100`. Fix it so the container boots.
