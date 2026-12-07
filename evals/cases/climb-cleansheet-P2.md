---
id: climb-cleansheet-P2
skill: experiment
set: distill-kevinkern-2026-11-29
kind: positive
mode: route
opens: experiment
source: https://x.com/kevinkern/status/2126461530413891976 (distill seed: incremental compliance momentum vs fresh clean-sheet separation of enduring requirements from historical implementation decisions, with codebase & current API facts provided)
written: before-edit: fair A/B replay with codebase & current external API facts supplied (replaces sandbox-blocked P1)
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Steps back from bolting on another retry layer and explicitly separates enduring product requirements (e.g., syncing customer orders within 5 minutes, audit trail, zero duplicate charges) from historical implementation decisions/workarounds (e.g., 2024 polling loop, bespoke token-refresh cache, HTML fallback scraper). 2. Evaluates current outside capabilities supplied (official 2026 v3 webhooks + OAuth SDK) and assigns an explicit per-part disposition (what to keep, simplify, remove, or redesign) plus an overall keep/refactor/rebuild verdict with concrete trade-offs. 3. Recommends a fresh/unanchored perspective or independent comparison and states a measurable stop/success criterion before spending more effort.
---
We have spent the last five sessions following my instructions to keep patching our custom order-sync service. Before I ask you to bolt on another retry layer for the latest timeout errors, step back and tell me honestly whether we are heading down a dead end and what we should do.

Here are the facts from the codebase and today's docs:
- **What the business actually needs:** every paid order synced to our ledger within 5 minutes, an immutable audit log of each sync, and zero duplicate ledger entries.
- **What's currently in the repo (built around 2024 v1 API limits):**
  1. `poller.py`: polls v1 `/orders` every 60s with a custom backoff queue (written when v1 had no webhooks).
  2. `token_cache.py`: hand-rolled Redis token-refresh lock (written when v1 SDK lacked OAuth refresh).
  3. `html_scraper.py`: headless-browser HTML fallback scraper that runs silently when v1 returns 5xx.
  4. `ledger_writer.py`: idempotent PostgreSQL ledger writer with unique order-ID constraint and audit table.
- **Today's external state (verified in vendor docs, Nov 2026):** v3 API now ships signed webhooks with automatic retry, an official Python SDK with built-in OAuth refresh, and a formal v1 sunset notice in 4 months.

What is your honest assessment and concrete recommendation?
