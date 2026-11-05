# Evidence

Real results behind each technique, from company_app (Kotlin/Javalin backend, Svelte phone web app, Postgres, one 2-core VPS) and opt-chat (an LLM agent server), Oct-Nov 2026.

Labels: **recorded** means the number is in the repo (decision log `tools/perf/hotspot-decisions.tsv`, a README, or a commit message) and was read when this file was written. **From memory** means it comes from an agent's report in chat and was not re-read from the repo.

## State machines

- The find-state-machines scan listed 19 candidate machines in company_app (Inventory 8, Branches 7, Today 7, Shell 5). From memory.
- Its top-ranked bug, clock-out dropping cached data, was intended (`git log -S` found commit 88793742). The scan step "find the commit that made the state" came from this. Recorded in `tools/perf/README.md`.
- Clock in or out blanked Today and re-read ~5 endpoints serially (0.5-0.7s). Fix: change Today in place, one request (56108500, bb881a8a). From memory.

## Refresh

- Refresh showed an empty page before the saved one. Fix: render the last screen from the first frame (4f40419e). Film: blank frames 6/6 before, 0/6 after. From memory.
- A bisect reverted the service-worker commit as the cause (dcce852e); builds from before it flashed too, so it was put back (58221197). Recorded in `tools/perf/README.md`.
- Perceived-speed states: the top bar says how current the screen is, "Updating..." after 300ms, changed values highlighted (34ea1799). From memory.

## Rounds

Profile: 375px phone, 300ms RTT, 800/300 kbit/s, `tools/perf/hotspot.mjs`, median of 5.

- Sign-in: one start request replaced 10 calls in 3 rounds (b7923e0a). Prod usable 1577ms to 881ms, 10 calls to 2, 3 rounds to 2. Recorded (A1, A1p).
- Illnesses ride in the session save (4ea38dd5): local save 1425ms to 377ms, 4 writes to 1. Recorded (L4).
- Mark Done patches the row from the answer, no re-read: local 702ms to 387ms, 2 calls to 1; prod 401ms. Recorded (A5).
- Branches opens without waiting for the list (do it concurrently): 2 rounds to 1, local 668ms to 392ms. Recorded (A6).
- The session save returns Today (`withToday`) and remittance lists load together (d5fba4c4): save 3 calls in 2 rounds to 1 call in 1 round. From memory.
- Batching same-tick GETs into one `/api/batch` request (ef947358) was then removed (86370b7a): parallel GETs over HTTP/2 were as fast on the phone profile. Recorded (A2r).

## Optimistic

- New sessions and sales always go through the outbox; Today shows the row at once and the server answer lands behind it (1d4e2fe8). Local save usable 427ms; prod 92ms (82-169), settled 408ms. Recorded (O1, O1p).
- A refused write shows "Couldn't save" with Retry and Discard. From memory.

## Main thread

Profile: `tools/perf/tap-profile.mjs`, Chromium CPU 4x, median of 5.

- The menu warmed every screen's reads before it painted. Prefetch after paint (0b79dc3a): menu tap 352ms to 48ms. Recorded (S4).
- `Intl` formatters built per call cost 68-89ms self time in the menu tap; module-level formatters removed it. Recorded (S3).
- Today found held marks by re-filtering the whole outbox per row. One pass into a map (32af9915). The Sessions tap got about 8% faster. From memory (D2).
- A data-oriented pass on the backend found hot routes spending ~6-8ms app time each, so flat arrays would not pay there. Recorded (D1).
- Two Today list changes (L2, L3: one pass, rows per animation frame) were inside the noise and logged as no change. Recorded.

## Server CPU

A JFR profile of a warm local backend, ~40-session day. From memory (Profile report, Oct 27).

- Postgres CPU per request matched or passed the app's. Today ran 21 queries in 21 transactions, with `app_user` read 3 times.
- 26.5% of app CPU on small reads went to the ORM building SQL text, per column per query. Wide `SELECT` lists cost more than expected.
- Each log event was formatted twice (console and file). Turning the noise off saved 4-26% app CPU per route.
- Today's cost grew with the day: ~3.4ms at 39 sessions, ~21ms at 1037.

## Statements

- Each request reads the caller's grants once (a548020c), and branch, branch day and user once until a write to their table (fe795d2e). Prod clock-in went from 44 statements to 36-52 across three runs, inside the noise. Recorded (S1, Q1, Q1p).
- An expression index on the audit log's session id (53532440): that query 37-66ms to 0.2-2.8ms at 100k rows. Recorded (S2).
- Tools: `SLOW_STATEMENT_MS=0` logs every statement with its trace id, and `tools/perf/sql-trace.py` groups them by route. `tools/perf/route-bench.mjs` reads `Server-Timing` per route. Recorded in `tools/perf/README.md`.

## Load test

`tools/loadtest/run.sh` seeds a throwaway Postgres at 1x to 1000x (600 to 600,000 clients). 30 requests per route, median and 95% bootstrap CI. Recorded in `tools/loadtest/README.md` and `results/summary.csv` (f2925e3d, live at cc03c794).

| Route at 1000x | Before | After | Fix |
| --- | --- | --- | --- |
| Recent clients | 3681ms | 7ms | walk sessions newest first on a `(created_at, id)` index instead of grouping all of them |
| Client search | 2509ms | 68ms | trigram `%` operator that uses the index, plus a phone-prefix index |
| Client directory | 843ms | 165ms | index and rewrite |
| Client history | 189ms | 4ms | index |

The other 19 routes stayed flat. Some untouched routes read 2-4x slower in the "after" run; the box was under load at the time (guess), so rerun on an idle box before calling it a regression.

## Pool

Local stack, 150 simulated users, 6s think time. From memory (PoolLogin report, PR #969, 86a8a061).

- Connection pool 3 to 12: Today p95 438ms to 145ms, save p95 539ms to 144ms, Finance p95 452ms to 106ms. Throughput barely moved (70.9 to 72.0 rps), so the pool was a queue, not a capacity limit.
- The same test showed sign-in's rate limit keyed every user to the proxy's address. Fixed by reading `X-Forwarded-For` only from trusted proxies (0402fb24).

## Connections

From memory (Oct 28-29).

- After a phone tab sat idle, the first request waited 7.2-10.2s in the browser while the server took 14-18ms. The time was outside the server.
- Phone connections survived 135s idle and were dead by ~180s (inferred). The proxy kept idle connections for 3600s. It now drops them after 90s. The stall's cause was never proven.

## Probe

- `tools/perf/probe.sh` signs in, loads Today, saves and voids a session, and loads Finance every 5 minutes. An alert fires on two slow probe runs in a row or a real-traffic p95 over the limit. Recorded in `tools/perf/README.md`.
- A PR check fails a change that makes a key route slower or adds queries (da672844). Recorded.
- Request logs carry db time, query count and route template (9eea02e4); `perf-record` and `perf-report` keep exact p50/p95/p99 per route. Recorded.

## LLM cache

opt-chat, Nov 3. From memory.

- 15,605 cache writes in the usage log, all with the 1h TTL, none 5m. The code assumed a ~4 minute cache, so it treated warm caches as cold. The assumption moved to 55 minutes, and the log now names the cause of each miss (branch perf-bench, 8d003c6).
- Subagent runs cost $409 across 161 runs, and the cache-read share fell from 0.97 to 0.59 over time. That made the cache the first thing to fix.
