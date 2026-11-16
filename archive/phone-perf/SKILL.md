---
name: phone-perf
description: "Speed up a web app for phones, or prove a web speedup on production before anyone claims it. Frozen phone profile, rounds per flow, server time per route, statements per request, main thread per tap, blank-frame film, a checked decision log. Use for 'the app feels slow', 'make X faster', 'cut requests', 'perf sweep', or 'prove it is faster'."
---

# Phone perf

The loop is the **Perf issue** playbook (`../poteto-mode/playbooks/perf-issue.md`), or **Hillclimb** for a run of attempts. Vet every number with `../benchmark-checklist/SKILL.md`. This skill adds the instruments a web app needs and the gates that past runs got wrong.

## 1. Freeze the profile

Pick one phone profile and write it at the top of the harness: viewport 375px, 300ms RTT, 800 kbit/s down, 300 kbit/s up, CPU slowed 4x for main-thread work. Print the median of 5 runs and the min-max as the noise band. A gap inside the band is no difference. Changing the profile or a flow makes old numbers incomparable, so say so wherever the numbers go.

Time **usable** (the screen shows what the person came for) apart from **settled** (the last answer arrived). A tap that shows its result before the server answers is usable early and settled late; that is the goal, not an error.

## 2. Prove the harness sees what the person sees

Before the first baseline, check one flow's harness time against a mark the page writes itself (`performance.now()` at the moment the dialog closes or the row appears). They should agree within one poll interval. Past failures this catches:

- A wait helper that backs off its polling (Playwright `locator.waitFor` reaches 500ms polls) added ~400ms to every save. Poll at 50ms with `waitForFunction`.
- A debug switch left on (statement logging, a profiler, a tracer) slowed every request. Time on a stack started the way production runs.

## 3. Measure with these instruments

Use the ones the complaint needs. Each answers one question.

| Question | Instrument |
| --- | --- |
| How long until usable, how many rounds? | the frozen harness driving a real browser |
| How many requests, and which depend on which? | count calls and **rounds** per flow. Only dependent rounds cost a full RTT. Merging parallel reads into one request saves calls, not time |
| Is the server slow? | read the app's `Server-Timing` (db ms, app ms) per route, n≥40. For A/B, run the old commit on a second port and alternate |
| Does one request repeat a query? | log each SQL statement with its trace id, group per request, list repeats (`5x` per row) |
| Is the main thread busy on a tap? | Event Timing duration plus a CPU profile at 4x slowdown, self time mapped through sourcemaps |
| Does the screen flash or blank? | film every painted frame (CDP screencast) and count blank frames per reload or tap |
| Do flags and cache drops make it flash or wait? | `../find-state-machines/SKILL.md` |

## 4. Find the cause before you change code

- A suspect commit is the cause only when the symptom tracks it: bisect builds with the instrument that shows the symptom (blank-frame counts across builds), and revert only what the bisect points at. Reverting a likely-looking commit first cost a deploy and found nothing.
- Read why a state exists (`git log -S '<the call>'`) before you call it a bug. Some cache drops and waits are there on purpose.
- An inferred cost (a gap in a timeline, a guessed hot function) stays labelled inferred until a profile names it.

## 5. One change, one row

Keep a decision log, one row per attempt, tab-separated with the header `id hypothesis change before after delta tests verdict note`. Run the checker after each row:

```
python3 -I <skill dir>/scripts/check-log.py <log.tsv> --due
```

It exits 1 on a row with no measured before or after, on a kept change whose `tests` names no guard that **fails before** the change (or an explicit `no guard: <reason>`), and on a plain `kept` with no prod number. `--due` lists `kept (pending prod)` rows that still lack their `<id>p` prod row. A repo that keeps a log should copy the script next to it and run it in CI.

For each kept change, add a guard that fails on the old code and passes on the new, from the outside: a request count per flow, a timing bound, a blank-frame count. Show it failing before you show it passing. Then keep the request-count budget: every flow's calls and rounds stay at or under the log's last numbers unless a row says why.

## 6. Prove it on production

After the deploy is live (the running build matches the commit), rerun the harness against production with a test account, add the `<id>p` row with the numbers, and only then report the change as faster. A local win can vanish on production: a change that cut a screen 43% locally was inside the noise on the phone profile against production, and was reverted.

## Report

Lead with the person-facing change on production (usable ms before and after, calls and rounds), then the run count, noise band and limiter. Tag every number measured, inferred or guessed. Name the log path and the rows `--due` still lists.
