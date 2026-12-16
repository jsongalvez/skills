---
name: observability
description: Use when delivering user-openable reports/views, tracking status/expiry/usage, or building replayable runtime visibility. Builds immutable event logs, separates raw outputs from derived views with omission counters, and proves cold faults.
---

# Observability

**Skip when:** one lookup answers now (run and cite it), or a one-off debug hunt.

Close blind spots: **record raw immutable events at source**, keep noisy raw scout outputs separate from derived state, and **derive every view strictly from immutable records**.

## 1. Inventory Blind Spots & Records
- Per blind spot: *what* (behavior, status, cost, decision), *audience* (user, replay, maintainer), *current home*, *question*.
- Check logs, git, sessions, and usage exports first; mark **recorded (path)** or **not recorded**.

Done when: each blind spot maps to audience, question, and record status.

## 2. Append-Only Event Logs & Raw-vs-Derived Separation
- Emit one run header (purpose, commit SHA, inputs + hashes, config/settings, artifact paths, version, originating run/chat ID) and immutable numbered events with zero extra paid calls.
- **Intent-before-call & refusal logging:** emit *intent* before each external call, *result* after, **refusals/blocks** when guards deny an action, and a terminal event — interrupted calls show intent without result.
- **Separate raw scout outputs from sanitized/derived state:** store noisy raw capture/scout payloads in immutable raw artifacts and attach explicit **source-cut provenance** (source commit/hash, window/filter boundary, schema version) to every sanitized or derived record.
- **Explicit unmatched/omission counters:** surface explicit counts of unmatched, filtered, truncated, or omitted items in every aggregation/view — **never** silently drop records.
- Record stage, actor, tokens, duration, cost (`"unknown"` when absent — never silent zero, `explicit-states`). Hash large payloads once; exclude secrets.

Done when: a fresh run answers every inventoried question from immutable records alone, with raw-vs-derived provenance and explicit omission counters.

## 3. Derive Every View Strictly From Immutable Records (Never Hand-Edit)
- **Decision-first user view (now, not later):** hand off every deliverable/manuscript, expiry/credit tracker, multi-job status, or visual PR change as a **clickable/openable view where the user already looks** (served URL, dashboard route, web page, status line, or before/after PR preview — never CLI-only commands, raw paths, or `.jsonl` logs). Present status in decision-first order derived strictly from source events: (1) what needs the user, (2) outcome/plan vs actual (including unmatched/omitted counts), (3) now and next (live queued/running/failed/ready counts), (4) budget, deadline, and spend per stage, and (5) what changed since the last visit; auto-index routes so pages never drop off.
- **Replay:** offline command checking payload hashes, ending `whole | record gap | no terminal event`.
- **Written record:** concise ADR/pointer where future readers start.

Done when: every view derives strictly from immutable records with omission counters, one click from its front door.

## 4. Cold Fault-Injection Proof
Open each view cold, then inject scratch faults: interrupt mid-call, delete a payload, omit a cost, and drop/mismatch a record.

Done when: every fault and omission renders visibly abnormal (Andon), never blank or silently green.
