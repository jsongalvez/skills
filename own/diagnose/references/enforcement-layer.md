# Enforcement Layer Selection (`strongest-layer` / Proof Ladder)

Open when adding a guarantee, choosing where a rule lives, or discovering that a consequential failure is invisible to existing hooks/CI. Callable directly from `design`, `diagnose`, or `distill`.

A guarantee is only as strong as the machine's ability to **sense** and **own** the invariant at the execution boundary. Instructions to an actor ("remember to...") are text however strongly worded, and prose decays.

## 1. Name the Error & Locate the True Owner Boundary
- State the concrete error the guarantee prevents as something observable in a command, diff, file, state transition, or structured record.
- **Enforce at the true owner, not hook theater:** distinguish the real owner of the invariant (DB schema/transaction, dispatch permit ledger, client constructor, compiler/type system) from outer wrappers or pre-tool hooks. Put hard invariants in the owner itself; use hooks only where they are the genuine choke point or as Layer 0 sensors.
- **Reuse before adding:** inspect existing owners, hooks, CI checks, schemas, and records first. If an adequate machine-readable signal already catches the failure class without false blocks, **reuse it** — do not add a duplicate sensor or wrapper hook.

## 2. Create the Smallest Reliable Signal When Invisible
- When a consequential failure is currently invisible to machinery (free-form logs, unwritten flags, scattered state), **do not settle for a prose reminder**.
- First change the workflow to emit the **smallest reliable machine-readable signal** (a required structured field, receipt file, exit status, or schema marker).
- When the error hides across scattered flags, nulls, or implicit lifecycles, open [explicit-states](../../explicit-states/SKILL.md) first so a machine can sense illegal states and transitions.

## 3. Pick the Highest Rung on the Proof Ladder
Take the highest rung whose owner/sensor genuinely sees the error:
1. **Derive** — make impossible states unrepresentable by construction so the manual step disappears (generated views, single-source loaders, closed types, isolated scratch DB constructors).
2. **Block at owner boundary** — fail-closed schema constraint, transaction/permit guard, offline no-client tripwire, pre-commit hook, or CI check (use `skills-maintain install-hooks` to ratchet legacy repos without blocking existing debt).
3. **Warn on heuristics** — machine-sensed status flag or heuristic pre-tool sensor (e.g., mock-detection patterns); treat heuristic warnings strictly as signals, **never** as proof.
4. **Text** — short judgment prose only when no machine signal can distinguish right from wrong.

## 4. Prove Detection & Non-Interference
- **Seeded bad event:** prove the chosen owner/sensor catches or blocks a concrete bad event (e.g., missing permit, polluted DB handle, missing required receipt/field).
- **Adjacent clean control:** prove a legitimate valid event carrying the required verified signal passes unblocked (no exaggerated false-block rate, and never invent an unrequested bypass/skip flag to make a test pass).
- State the enforcement cost (runtime, CI minutes, quota, false-block risk) and scope the check strictly to exposed paths.

## Related Diagnostic Handoffs
- Repeated fixes targeting a workflow, pipeline, or plan -> [workflow-audit.md](../../distill/references/workflow-audit.md).
- Calibrated probes showing a diffuse/coupled failure with no isolable cause -> [design](../../design/SKILL.md) or [route-choice.md](../../experiment/references/route-choice.md).
- Opaque artefact with absent or untrusted source -> [reconstruct](../../reconstruct/SKILL.md).

Done when: the error, true owner boundary, existing-vs-new machine signal, Proof Ladder rung, cost, and both bad-event detection and clean-event pass checks are stated.
