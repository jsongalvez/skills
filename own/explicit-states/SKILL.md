---
name: explicit-states
description: Use when designing, changing or reviewing anything whose behaviour depends on condition, phase or history (flags, statuses, nulls, lifecycles, retries, gates, pipelines, parsers or renderers), or when distinct real conditions collapse into one default. Replaces implicit state machines with one closed, 1-to-1 state and transition model enforced at the boundary.
---

# Explicit states

Any system whose behaviour depends on condition or history already embeds a model of its states and transitions. Leaving that model implicit—spread across independent flags, nulls, defaults and scattered conditionals—lets impossible combinations exist, collapses distinct realities into one bucket (missing as clean, pending as failed, exhausted as retryable), and hides legal moves from machines and changers. Reify that hidden model into one closed, 1-to-1 state-and-transition structure enforced at the boundary so every case and move is checkable.

## Steps

1. **Inventory hidden state.** List every boolean flag, status field, nullable attribute, counter, sentinel, proxy (silence, zero count, exit code) or branch condition that changes what is true or allowed over time, together with its readers and writers (`single-source`).
   Done when: every condition that drives branching has a row naming where it is set and where it is read.

2. **Enumerate the real, action-changing states.** Partition reality into a **closed** set of named states where two conditions are separate **if and only if** they require a different action or guarantee:
   - Give intermediate, absent, stale, unknown and terminal conditions their own named states so none silently collapses into a normal or negative outcome (`undecided` vs `accepted`, `pending` vs `failed`, `stale` or `projected` vs `actual`, `waiting` vs `died`, `hard-exhausted` vs `transient-retry`).
   - Check each input signal against the action it is authorised to trigger: a proxy, estimate, stale reading or missing input stays in its own state and never maps to a state reserved for a direct, fresh observation.
   - Keep only distinctions that change behaviour; merge or drop states that trigger identical actions (prevents mode proliferation).
   Done when: every real condition and input signal maps to one named state carrying its distinct action or guarantee, and no two states trigger identical behaviour.

3. **Tighten representation to 1-to-1.** Replace loose independent flags and optional fields with one mutually exclusive representation (tagged union, enum with per-state payload, or discriminated schema variant) where each state carries only the fields valid in that state. Put state-only fields exclusively on that state's variant rather than leaving nullable or optional attributes with comments. Parse raw or external inputs once at the boundary into that representation so downstream consumers read the parsed state instead of re-checking raw flags.
   Done when: impossible combinations cannot be represented in the type or schema, and downstream code consumes the parsed state directly.

4. **Define the total transition table in one place.** Put every legal move `(state × event) -> next state` and its guard in one authoritative function or table:
   - Specify every cell, including unexpected, duplicate, out-of-order and terminal-state events (for example, cancelling a `terminal` run is an explicit no-op that never wakes it).
   - Route unknown or unrecognised variants to an explicit handler instead of falling through to a default.
   Done when: one place owns all transitions, terminal states have no unintended outgoing moves, and unexpected events have explicit outcomes.

5. **Enforce on the strongest layer and expose live state.** Put the closed state set and transition rules on the highest layer a machine can sense (`strongest-layer`: compile-time exhaustiveness > schema/constraint/guard > check script > text). Where a runtime, wrapper or optimizer can skip unused cases, add a check that exercises one invalid state and one out-of-state event on the real path. Derive status views directly from the state model (`make-it-visible`).
   Done when: invalid combinations and forbidden transitions are blocked or caught by the chosen layer, and one invalid-state or out-of-state check passes.

## When to skip

Skip for genuinely continuous calculations (thresholds over numeric streams, open-ended prose quality) or throwaway exploration whose real modes are not yet known.

## Example

A pipeline marked a run "done" when translation finished, counted missing judge responses as clean (`R15-04`, `R02`), and woke ended helpers on cancel (`C2`):
- **States (closed, 1-to-1):** chunk verdict = `undecided | accepted | rejected` (missing judge stays `undecided`, never collapses to `accepted`); run phase = `running | translated_awaiting_judges | accepted | failed | cancelled` (last three terminal).
- **Transitions (total, one place):** `cancel` in any terminal phase → no-op (never queues a wake); `judge_timeout` → stays `undecided` and schedules bounded retry; `all_translated` → `translated_awaiting_judges`, never `accepted`.
