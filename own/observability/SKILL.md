---
name: observability
description: Use when designing runtime visibility for a pipeline/process whose behavior cannot be replayed, whose status/cost/expiry is guessed, or whose outputs live only in logs/CLI without a user-openable view. Builds intent-before-call append-only event logs, derived views, and cold fault-injection proofs.
metadata:
  discovery: index-only
---

# Observability

**Skip when:** one lookup answers now (run and cite it), or for a one-off debug hunt.

Close blind spots: **record raw events at the source**, then **derive every view** from that log.

## 1. Inventory Blind Spots & Records
- Per blind spot: *what* (behavior, progress, cost, decision), *audience* (user, replay, maintainer), *current home*, and *question answered*.
- Check logs, git, sessions, and usage exports first; mark **recorded (path)** (view only) or **not recorded**.

Done when: each blind spot maps to audience, question, and record status.

## 2. Append-Only Event Logs
- Write one run header (purpose, inputs + hashes, settings, version) and immutable numbered events with zero extra paid calls.
- **Intent-before-call:** emit an *intent* event before each external call and a *result* event after it, plus a terminal event — interrupted calls show as intent without result.
- Record stage, actor, tokens, duration, and cost using `"unknown"` when absent — never silent zero (`verify` closed states). Store large payloads once by hash; exclude secrets.

Done when: a fresh run answers every inventoried question from append-only records alone.

## 3. Derive Every View (Never Hand-Edit)
- **Replay:** offline command walking the log, verifying payload hashes, ending in `whole | record gap | no terminal event`.
- **User view:** exposed where the user already looks (web page, tab, status line — never CLI/file-only), rebuilt on open and auto-indexed from routes/files so pages never drop off.
- **Written record:** concise ADR/pointer where future readers start.

Done when: every view derives from raw records, one click from its front door.

## 4. Cold Fault-Injection Proof
Open each view cold without context, then inject scratch faults: interrupt mid-call, delete a payload, omit a cost.

Done when: every fault renders visibly abnormal (Andon), never blank or fine.
