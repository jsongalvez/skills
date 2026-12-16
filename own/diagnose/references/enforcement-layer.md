# Enforcement Layer Selection (`strongest-layer`)

Open when adding a guarantee, choosing where a rule lives, or discovering that a consequential failure is invisible to existing hooks/CI. Callable directly from `design`, `diagnose`, or `distill`.

A guarantee is only as strong as the machine's ability to **sense** the error in what it inspects (a command, staged diff, file, or structured record). Instructions to an actor ("remember to...") are text however strongly worded, and prose decays.

## 1. Name the Error & Check Existing Signals
- State the concrete error the guarantee prevents as something observable in a command, diff, file, or record.
- **Reuse before adding:** inspect existing hooks, CI checks, schemas, and records first. If an adequate machine-readable signal already exists and catches the failure class without false blocks, **reuse it** — do not add a duplicate sensor or wrapper hook.

## 2. Create the Smallest Reliable Signal When Invisible
- When a consequential failure is currently invisible to machinery (free-form logs, unwritten flags, scattered state), **do not settle for a prose reminder**.
- First change the workflow to emit the **smallest reliable machine-readable signal** (a required structured field, receipt file, exit status, or schema marker).
- When the error hides across scattered flags, nulls, or implicit lifecycles, open [explicit-states](../../explicit-states/SKILL.md) first so a machine can sense illegal states and transitions.

## 3. Pick the Highest Observable Layer
Take the highest rung whose sensor actually sees the error:
1. **Derive** — compute or enforce by construction so the manual step disappears (generated views, single-source loaders, closed types).
2. **Block** at the owner of the effect, before commit. Check the actual database target at connection time or require an atomic reservation at dispatch. A hook can reject its own input, not guarantee what another caller writes. Use `skills-maintain install-hooks` for staged ratchets on legacy repos.
3. **Warn** on partial signals. A mock-shaped string warrants inspection, not a failing verdict. State which paths the sensor cannot observe.
4. **Text** — short judgment prose only when no machine signal can distinguish right from wrong.

## 4. Prove Detection & Non-Interference
- **Seeded bad event:** prove the chosen sensor catches/blocks a concrete bad event (e.g., missing required receipt/field).
- **Adjacent clean control:** prove a legitimate valid event carrying the required verified signal passes unblocked (no exaggerated false-block rate, and never invent an unrequested bypass/skip flag to make a test pass).
- State the enforcement cost (runtime, CI minutes, quota, false-block risk) and scope the check strictly to exposed paths.

## Related Diagnostic Handoffs
- Repeated fixes targeting a workflow, pipeline, or plan -> [workflow-audit.md](../../distill/references/workflow-audit.md).
- Calibrated probes showing a diffuse/coupled failure with no isolable cause -> [design](../../design/SKILL.md) or [route-choice.md](../../experiment/references/route-choice.md).
- Opaque artefact with absent or untrusted source -> [reconstruct](../../reconstruct/SKILL.md).

Done when: the error, existing-vs-new machine signal, enforcement layer, cost, and both bad-event detection and clean-event pass checks are stated.
