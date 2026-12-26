---
name: observability
description: Use when delivering user-openable reports/views, tracking status/expiry/usage/credits, or building replayable runtime visibility. Inventories blind spots, writes append-only immutable event logs with intent-before-call and omission counters, derives decision-first user views without hand-editing, verifies offline replay, and proves cold faults render visibly abnormal.
---

# Observability

Close blind spots: **record raw immutable events at source**, keep noisy raw outputs separate from derived state, and **derive every view strictly from immutable records**.

**Skip when:** one lookup answers the question now (run it and cite the result), or a one-off debug hunt.

## 1. Inventory Blind Spots & Existing Records

- Per blind spot, record *what* (behavior, status, cost, decision), *audience* (user, replay, maintainer), *current home*, and *question*.
- Check logs, git history, sessions, and usage exports first; mark each **recorded (path)** or **not recorded**.

## 2. Append-Only Event Logs & Raw-vs-Derived Separation

- **Run header + numbered immutable events:** emit one run header (purpose, commit SHA, inputs + hashes, config/settings, artifact paths, schema version, originating run/chat ID) followed by immutable numbered events with zero extra paid calls.
- **Intent-before-call & refusal logging:** emit *intent* before each external call, *result* after, **refusals/blocks** whenever guards deny an action, and a terminal event—so interrupted calls show intent without result instead of silence.
- **Separate raw outputs from sanitized/derived state:** store noisy raw capture/scout payloads in immutable raw artifacts and attach explicit **source-cut provenance** (source commit/hash, window/filter boundary, schema version) to every sanitized or derived record.
- **Explicit unmatched/omission counters:** surface explicit counts of unmatched, filtered, truncated, or omitted items in every aggregation and view—**never** silently drop records.
- **Complete fields & hygiene:** record stage, actor, tokens, duration, and cost (`"unknown"` when absent—never silent zero; [explicit-states](../explicit-states/SKILL.md)). **Hash large payloads once**; exclude secrets.
- **Eliminate lossy relays:** if downstream consumers parse human-oriented Markdown tables, HTML, or chat text, switch the producer to append canonical structured events (e.g., JSONL) and derive views/alerts from that stream.

## 3. Derive Every View Strictly From Immutable Records (Never Hand-Edit)

- **Decision-first user view (now, not later):** hand off every deliverable/manuscript, expiry/credit tracker, multi-job status, or visual PR change as a **clickable/openable view where the user already looks** (served URL, dashboard route, web page, status line, or self-contained HTML/PDF—never CLI-only commands, raw paths, or `.jsonl` logs). Present status in decision-first order derived strictly from source events:
  1. What needs the user now;
  2. Outcome/plan vs. actual (including unmatched/omitted counts);
  3. Now and next (live queued/running/failed/ready counts);
  4. Budget, deadline, and spend per stage;
  5. What changed since the last visit.
  Auto-index routes so pages never drop off.
- **Observable PR changes:** Follow the [PR evidence contract](references/pr-evidence.md) for before/after proof.
- **Offline replay verifier:** provide an offline command checking payload hashes and ending in one closed state: `whole | record gap | no terminal event`.
- **Written record:** concise ADR/pointer where future readers start.

## 4. Cold Fault-Injection Proof

Open each view cold, then inject scratch faults: interrupt mid-call, delete a payload, omit a cost, and drop/mismatch a record. Every fault and omission must render visibly abnormal (never blank and never silently green).

## Done when
- Every blind spot maps to audience, question, and record status, and a fresh run answers every question from immutable records alone (with intent-before-call, raw-vs-derived provenance, hash-once payloads, and explicit omission counters).
- Every view derives strictly from immutable records, sits one click from where the user already looks, includes an offline replay verifier (`whole | record gap | no terminal event`), and shows every injected cold fault visibly abnormal.
