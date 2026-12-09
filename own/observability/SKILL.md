---
name: observability
description: Use when delivering a report/manuscript/PR visual change, tracking status/expiry/usage, or building runtime visibility when runs cannot be replayed or outputs live only in logs/CLI without a user-openable view. Builds append-only logs, derived views, and cold fault proofs.
---

# Observability

**Skip when:** one lookup answers now (run and cite it), or a one-off debug hunt.

Close blind spots: **record raw events at source**, then **derive every view** from that log.

## 1. Inventory Blind Spots & Records
- Per blind spot: *what* (behavior, status, cost, decision), *audience* (user, replay, maintainer), *current home*, *question*.
- Check logs, git, sessions, and usage exports first; mark **recorded (path)** or **not recorded**.

Done when: each blind spot maps to audience, question, and record status.

## 2. Append-Only Event Logs
- One run header (purpose, commit SHA, inputs + hashes, config/settings, artifact paths, version, originating run/chat ID) and immutable numbered events with zero extra paid calls.
- **Intent-before-call & refusal logging:** emit *intent* before each external call, *result* after, **refusals/blocks** when guards deny an action, and a terminal event — interrupted calls show intent without result.
- Record stage, actor, tokens, duration, cost (`"unknown"` when absent — never silent zero, `explicit-states`). Hash large payloads once; exclude secrets.

Done when: a fresh run answers every inventoried question from append-only records alone.

## 3. Derive Every View (Never Hand-Edit)
- **Decision-first user view (now, not later):** hand off every deliverable/manuscript, expiry/credit tracker, multi-job status, or visual PR change as a **clickable/openable view where the user already looks** (served URL, dashboard route, web page, status line, or before/after PR preview — never CLI-only commands, raw paths, or `.jsonl` logs). Present status in decision-first order derived from source events: (1) what needs the user, (2) outcome/plan vs actual, (3) now and next (live queued/running/failed/ready counts), (4) budget, deadline, and spend per stage, and (5) what changed since the last visit; auto-index routes so pages never drop off.
- **Replay:** offline command checking payload hashes, ending `whole | record gap | no terminal event`.
- **Written record:** concise ADR/pointer where future readers start.

Done when: every view derives from raw records, one click from its front door.

## 4. Cold Fault-Injection Proof
Open each view cold, then inject scratch faults: interrupt mid-call, delete a payload, omit a cost.

Done when: every fault renders visibly abnormal (Andon), never blank or fine.
