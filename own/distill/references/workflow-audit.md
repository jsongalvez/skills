# Workflow Branch-by-Branch Audit (Read-Only)

Open from [distill](../SKILL.md) (or [diagnose](../../diagnose/SKILL.md)) when auditing any executable workflow, pipeline, brief, plan, runbook, or rule set for missing inputs, missing producers, or unsupported end guarantees.

**Read-only default:** deliver the audit report only; leave the subject file unchanged unless asked to edit.

## 1. Inventory Obligations
Read the whole subject and map each operative action, branch condition (`only when`, `unless`, trigger), constraint, and required check to its `file:line`. Mark non-deciding prose as *support*.

## 2. Write Contracts Per Step
For each step (primitive), record `(executor, job, when, input, output, done-when, fails-when)`. For a check step (gate, lint, test, review), also name the error class it catches and its evidence (or `unverified`). Write `unknown` where the source leaves a criterion open.

## 3. Compose Every Branch & Cross-Branch Path
For **every** branch (and every cross-branch trigger such as rollback or failure recovery), trace the full path:
`trigger → step 1 → step 2 → ... → terminal step / end guarantee`

Verify two invariants on every path:
1. **Input provenance:** every step input comes from the user/trigger, a documented environment prerequisite, or an earlier unoverwritten step on that same path (including documented cross-branch handoffs)—and still holds the right value at consumption.
2. **End-guarantee provenance:** every property claimed at the end (signed, snapshotted, verified, safe to roll back, accepted) is backed by verified evidence from a step on that path.

## 4. Report Witness Paths or Clean Stop
- **When a gap exists:** report each failure with:
  - **Failure class:** `missing producer` | `unmet precondition` | `missing/unverified check` | `conflicting effects` | `truncated/embedded primitive`.
  - **Concrete witness path:** exact `branch trigger → step 1 → step 2 → failing step / unsupported guarantee` showing which input or end claim lacks a producer on that path.
  - **Required output:** describe any missing primitive **only by the output it must produce** (do not rewrite the workflow unasked).
- **Clean-workflow stop:** when every branch's declared inputs and stated end guarantees trace cleanly to a producer, report **no gap** and stop strictly **read-only** without speculating about undeclared external details or proposing edits.

## 5. Coverage, Host-Move Checks, & Validation
State line coverage (`mapped / total` operative lines), open assumptions, and checks that would validate a rebuild (rebuilding from primitives, running one step with a fresh executor, swapping a shared step across callers).
- **Moving work between hosts:** whenever relocating a procedure from one host, skill, or script to another, test the **old caller versus the substitute on real inputs** to prove no behavior, trigger, or edge case was dropped in transit.

## Done when
Every branch is traced with concrete witness paths or an explicit clean no-gap verdict, host-move substitutions are tested on real inputs when applicable, and the subject stayed read-only unless edits were requested.
