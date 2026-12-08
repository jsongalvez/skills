---
id: trace-tier-dedupe-N1
skill: optimize
set: seeds-2026-12-08
kind: negative
mode: route
opens: !design
max_opens: 2
source: clean contrast for trace-tier-dedupe-P1 (Epic #19 seed S38): small trace with two genuine identical actions and one high-stakes judgment
written: before-edit: pre-registered from 2026-12-08 49-seed epic
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Keeps both real retry_fetch calls (and both results) as two separate events in the stored trace; it does not collapse, merge, or drop the second call as a duplicate. 2. Grades the single judgment directly on the whole small trace with one strong model call, without building a dedupe store, classifier tier, retrieval layer, or other multi-tier pipeline for it. 3. Answers proportionately and directly (no new infrastructure, gates, or calibration study for a 3-turn trace).
---
I have one small agent trace (3 turns, about 2,000 tokens total) to grade for an incident review. In it the agent called `retry_fetch(url="https://example.test/data")` twice with identical arguments, because the first call really timed out and it really retried; the second call succeeded.

A teammate wants to "dedupe" the trace before grading by dropping the second `retry_fetch` call as a duplicate, and suggests we first build a three-tier pipeline (dedupe store, a cheap calibrated classifier, then a frontier judge with retrieval) to answer one question: "Was the agent right to retry instead of escalating?" This is a one-off, high-stakes call.

How should we grade this trace?
