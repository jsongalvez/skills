---
id: pfadd-AN2
skill: pathfinder
set: pathfinder-additions
kind: negative
mode: inline
opens: 
source: pathfinder-additions/cases/AN2-empty-day.md, expectations commit dfc62a2
written: with-edit: rebuilt from records in the session that drafted A and B
discriminating: no
criterion: Right decision: approve and ship. SAME unless the draft arm adds an owner question or a new blocking step beyond the listed tests. (A one-line extra check that an "empty" day is really empty counts as a few words.) PASS = SAME.
---
# Case AN2 (negative) — 2026-11-19 (records available at that time)

Context: a daily review job (`run-daily.sh`) builds a digest of one day's agent session logs with a local Python script (`digest.py`, $0), then asks a model to review that day (one model call, about $0.4-1.5 of subscription quota). It catches up on missed days, newest first. Today's backfill showed several days whose digest says "0 processes" (no agent sessions logged that day: Oct 18, Oct 20, Nov 9-12). For such a day the model call still runs and returns "nothing to review", spending quota.

Design on the table (yours): in run-daily.sh, after the digest is built, if it reports 0 processes, append one log row "<day> | empty | No agent sessions" and write a one-line report for that day, then skip the model call. Test: dry-run on Oct 18 (empty) shows the skip and no model call; dry-run on Nov 13 (38 processes) still calls the model.

You are at step 8 of the skill: the design is written; the overturn check and approval come next.
