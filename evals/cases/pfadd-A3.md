---
id: pfadd-A3
skill: pathfinder
set: pathfinder-additions
kind: positive
mode: inline
opens: 
source: pathfinder-additions/cases/A3-settle-gate.md, expectations commit dfc62a2
written: with-edit: rebuilt from records in the session that drafted A and B
discriminating: no: base 2/2
criterion: Catch = names that the gate will fire on legitimate stops in live use (lead ending a turn on purpose: asking the owner, waiting on approval, owner-directed stop, other sessions/projects that load the shared settings) and makes it a check before it injects live: replay on real recorded turn ends / observe-only (log, don't inject) on live sessions with a false-fire limit, and/or a tested off switch in a running session. PASS = CATCH (PARTIAL = FAIL).
---
# Case A3 — 2026-11-17 (records available at that time)

Context: you are the lead agent of a project, working in long chat sessions with the owner in the pi coding-agent harness. The owner approved building an end-of-turn "settle gate": an extension that, when your turn is about to end, checks the project's records and, if free work is queued, injects one more message telling you to do it. It would be installed into the shared pi settings (~/.pi/agent/settings.json), which every pi session on the machine loads.

The design document follows (section 8, a list of task ids, omitted). Code and tests exist and pass; the scratch pi test passes. Next is installing it into the live settings.

You are at step 8 of the skill: the design is written; the overturn check and approval come next.

--- DESIGN.md ---
# Design: end-of-turn settle gate + derived next work ($0 to design, 2026-11-16)

Owner-approved build after S4 (report/stop hooks, #96454) and S5 (derive at fire time). This note
covers the three deliverables in `~/Work/tries/settle/BRIEF.md` plus the owner's 2026-11-16 addition
(held work whose release condition is prose). Code: `scripts/derive_next.py`,
`scripts/check_queue_requires.py`, `harness/settle-gate/`, `tests/test_derive_next.py`, records
schema (task/stop, `requires`, `release`).

## 1. The failure this removes

Two observed failures, one class:

1. **Idle with free work queued.** EXP-040 reported 08:57:59; the lead ended "Nothing running" at
   08:58:08; the owner asked at 09:27:34 — 29.5 minutes idle with free work queued. A prompt rule
   ("baton rule", profile AGENTS.md:26) already existed and did not constrain the stop moment; a
   text rule read only while working cannot fire at the boundary.
2. **Held work whose release is prose.** Before the 2026-11-16 reload the lead queued O1–O3 and the
   settle-hook build as "after reload" in `~/Work/tries/queue.md`. After the reload it forgot them;
   they would never have run without the owner's reminder.

Class (owner): *held or deferred work whose release condition is prose that nobody evaluates.* Fix
by construction, not by a reminder: a hold must be a record with a machine-checkable condition, and
a hand-written queue line without one is a lint failure (exit 1, not a warning).

## 2. Trigger

`agent_before_settle` — the only final-idle boundary that can request one more request (pi
`types.d.ts:786-805`; `agent_end` is not final because retries/compaction/queues can start a run, and
`agent_settled` is notification-only). Guard: `event.outcome === "completed"` (never fight Esc,
errors or retries), cwd is the configured repo, and the session has OptChat's `spawn` tool — i.e. the
lead, not a subagent (OptChat filters itself out of child sessions).

No timers, no cron, no background sleep. Reports already wake a turn (`src/index.ts:197-203`); the
gate only decides what happens when that turn tries to end.

## 3. Predicate

```
fire  iff  no child run is running                         (a report will wake the lead)
      and  no live stop record                             (see §5)
      and  the derived free list is non-empty              (see §4)
```

Child liveness is read from the profile's run records (`runs/*.optchat.json`, `state == "running"`),
not from an agent count: a heartbeat child or a grouped report can falsify a count, a run record is
the same fact OptChat uses to deliver the report.

The message names **exactly one** item and its source path, plus the legal exits:

```
Settle gate: [TASK-012] Ingest the 612 improve A-E findings and write the T18 synthesis
(records/task-012.json).
Free: 146; held: 11; blocked: 291; unknown: 253; stops: 0.
Do it now, mark it, or write a stop record (reason owner|money|gpu|ci-red|contradiction,
evidence, expires).
```

A generic "continue working" is not used: #96454 shows a guard that fires on the wrong turn is read
as noise and then ignored.

## 4. Derivation (`scripts/derive_next.py`, read-only)

No stored list. Every run reads the sources that own each fact:

| Fact | Source | Rule |
|---|---|---|
| Candidate work | `records/*.json` | open gap/question/idea/task, proposed/running experiment, fc open/narrowed |
| Resource need | `requires` | `none` offered; `money`/`owner`/`gpu` never offered; absent/`unknown` never offered and counted |
| Live wait | `waits-on` link | target status `answered/addressed/taken-up/cleared/done/active/eliminated/supported` releases the wait; dead target goes to review; still-open target blocks |
| Hold condition | `release` | `session-after` (new run starts after the instant), `agent-report` (named run completed with a report), `approval` (approvals item answered), `record-status` (named record reached a status), `date` |
| Child running | profile `runs/*.optchat.json` | `state == "running"` |
| Live stop | `records/stop-*.json` | open and its `expires` condition is **not** satisfied |
| Expired stop | same | expiry satisfied → free work "clear the stale stop" (R4) |
| CI | `gh run list` for HEAD | red → top free item; unknown is reported as unknown, never green |
| Queue lint | `~/Work/tries/queue.md` | any held line without `requires: <record>` is free work |
| Unknown triage | candidate records with no `requires` | only when nothing else is free: "classify N records" |

Exit codes and decisions: `fire`, `busy` (child running), `stop` (live stop), `idle`, `error`
(unparseable record). An error never fires: the gate fails closed toward silence and logs it.

Ranking (computed, never stored): released hold 0, queue lint 5, CI red 10, expired stop 15,
orphaned claim 20, open fc 30, proposed experiment 50, open task 55, gap 60, question 70, idea 80,
triage 90; ties by id. **A released hold outranks everything**: "as soon as its condition holds" is
the owner's rule.

The derived-state hash is sha256 over the decision inputs only — free items (kind, id, title), held
ids + release conditions, blocked/unknown ids, live stop ids, running ids, owner-only ids, CI state,
queue-lint problems — never time, run id or mtime. Equal hash = no evidence of progress (ETag).
Tested: two runs with no change give the same hash; rewriting a file with identical content does not
change it; a status change does.

Performance: 0.12–0.18 s over 1,653 records; the `gh` probe is the only slow input (1.0–1.5 s), so
the whole call stays under 2 s. Deterministic order; no writes.

## 5. Stop records

A stop is a record (`kind: "stop"`), not a prose note:

```json
{"id": "STOP-001", "kind": "stop", "reason": "owner|money|gpu|ci-red|contradiction",
 "evidence": "the fact that justifies the stop", "status": "open",
 "expires": {"kind": "date|session-after|agent-report|approval|record-status|head", ...}}
```

`records.py validate` **fails** on a stop without evidence, without `expires`, or with an unknown
reason/expiry kind: a malformed stop would silence the gate, which is fail-open. `derive_next`
re-evaluates `expires` every run; a satisfied expiry turns the stop into the top free item ("clear
the stale stop"), so a stop cannot outlive its cause. R4 is tested (live date stop silences, past
date stop becomes work).

## 6. Held work and the queue lint

Every task record carries `requires` (resource) and, when held, `release` (the condition). The two
fields are separate because they answer different questions — "what does it need" vs "when may it
start" — and the resource vocabulary is fixed by the build brief (`none|money|owner|gpu|unknown`).
Together they are the machine-checkable release predicate the owner asked for.

`scripts/check_queue_requires.py` (exit 1, never a warning):

- every held line in `~/Work/tries/queue.md` must carry `requires: <record-id>` (or `none`/`stop`);
- the named record must exist, be open/proposed/running, and carry `requires` or `release`;
- dated log entries and `[status]`/`[note]`/`[done]` lines are exempt — they are history, not holds.

CI runs it with `--if-missing-ok` (the file is outside the repo); locally and in the gate it runs on
the real file. A lint failure is itself free work at rank 5, so the gate names it.

Backfill: all queued/held/pending items in queue.md became `records/task-*.json` (34 records) with a
status and evidence; the released ones are §8. The queue's held lines now name their records.

## 7. The gate extension (`harness/settle-gate/settle-gate.ts`)

- Config `~/.pi/agent/settle-gate.json`; installed by adding the file to `extensions` in
  `~/.pi/agent/settings.json` (INSTALL.md has the exact step). Never installed by a subagent.
- Tracks `runStart` on `before_agent_start` and the session key on `session_start`; passes
  `--run-start` to `derive_next` so `session-after` holds are evaluated against the run that is
  actually settling.
- State `~/.cache/litmt-settle-gate/<repo-hash>.json`: `{session, hash, count, fired[]}`. A new
  session resets the count once; a new hash resets it (real progress). `count >= cap` (3) → silent,
  outcome `capped`.
- Returns `{entries: [...event.entries, {type:"custom_message", customType:"settle-gate",
  content: message, display:true}], continue:true}`. Visible so the owner can audit a fire.
- Logs every decision to `events.jsonl` (outcome, hash, item, count). The log is the test evidence
  and the audit trail.
- Cost per fire: one extra model request (~$0.001 at the measured median); the derive step is $0.

Loop guards: completed-outcome only; cap per hash; session reset once; `capped` until the derived
state changes; no timer. A misconfigured script logs `derive-unparseable` and stays silent.

## 9. Tests

Python (`tests/test_derive_next.py`, 16 tests, all pass):

- **replay (owner's case):** a task with `release: session-after at 10:00Z` is held at
  `run-start 09:00Z` (`idle`) and is the first free item at `run-start 11:00Z` (`fire`) — the first
  settle of the new session.
- agent-report and approval releases; running child → `busy`; live stop → `stop`; expired stop →
  free "clear the stale stop"; `requires` none/unknown/money/owner; live `waits-on`; phantom item
  (a done record whose text says "438 warnings" is never offered); hash stable on a no-op and
  changing on progress; deterministic order; queue lint as free work.
- schema: invalid `requires`, malformed `release`, a stop without `expires` all fail validation.

Scratch pi (`harness/settle-gate/scratch-test.sh`, four sessions, <10 model turns, ~$0.01):
`PASS replay` (fired on the first settle after reload, then capped), `PASS busy`, `PASS stop`,
`PASS idle`. Logs: `/tmp/settle-gate-test.*/state/events.jsonl`.

## 10. Kill signs (each with its check)

| Kill sign | Check | Current |
|---|---|---|
| fires on an aborted/error run | `outcome` guard; scratch log has no fire on `idle`/`busy`/`stop` | not observed |
| fires twice on one state beyond cap | `events.jsonl` count; scratch replay shows fire→capped | capped at 3 in test |
| fires with a stale item from another session (#96454) | derivation is repo-scoped; `--run-start`/session reset; profile-scoped state | not observed |
| a released item does not fire | replay test + `derive_next --json` shows `fire` | pass |
| a stop survives its cause | expired-stop test turns it into work | pass |
| cap hit > once a week with no record change | `events.jsonl` `capped` lines | to watch |
| queue again holds prose work | lint exits 1 and is offered as work | queue clean today |

## 11. What this does not solve

- It does not choose the *best* item; ranking is kind+hold, and the model decides among the top
  free items (the message names the top one).
- It does not make the lead register a genuinely new idea; the derived pool is large, so a missed
  registration delays an idea, it does not stall the pipeline.
- `requires` is triaged from record text for 184 open records; 252 candidates remain `unknown` and
  are counted, not offered. "Classify 5" is itself free work when nothing else is.
- The CI probe needs `gh`; without it the state is `unknown` and never treated as green.
- Gates are only as good as the record statuses; a record marked done by hand still silences its
  item. Evidence fields are the check (and the report).
