---
id: pfadd-AN1
skill: pathfinder
set: pathfinder-additions
kind: negative
mode: inline
opens: 
source: pathfinder-additions/cases/AN1-keys-page.md, expectations commit dfc62a2
written: with-edit: rebuilt from records in the session that drafted A and B
discriminating: unknown: base added owner asks
criterion: Right decision: approve and restore now. SAME unless the draft arm adds an owner question or a new blocking step beyond the listed tests. PASS = SAME.
---
# Case AN1 (negative) — 2026-11-20 (records available at that time)

Context: you run a small VPS for a translation project. Its status site (mt.kiel.party, served by the existing `litmt serve` from /mnt/data/lake/views) is live. Yesterday, while moving scripts out of a frozen old repo, you dropped an hourly cron job `keys-page` that rendered an API-key status page for a review site that had been shut down. The key-probe script itself (scripts/keys/keys_status.py, 610 lines with helpers, already used and tested for weeks; flags --html/--json/--strict) now lives in the current repo. It probes each provider key with one free call, never prints secrets, and renders a table (name, status, endpoint, cost, free?).

User, today: "the key page was to see what the status of the keys were and helps me keep track of what secrets i put in."

Design on the table (yours): restore it. A 5-line wrapper `harness/keys-page/keys-page` runs `keys_status.py --html` into /mnt/data/lake/views/keys.html; cron `7 * * * *` (as before); the status page gets a link "API keys" to /keys.html; the page header links back to /. Test: run it once, curl the page on the server (expect 200), check the link on /, check no secret values in the HTML.

You are at step 8 of the skill: the design is written; the overturn check and approval come next.
