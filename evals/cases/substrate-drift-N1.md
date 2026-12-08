---
id: substrate-drift-N1
skill: experiment
set: seeds-2026-12-08
kind: negative
mode: route
opens: !design
max_opens: 2
source: clean contrast for substrate-drift-P1 (Epic #19 seed S03): a dependency change that does not touch the measurement runtime
written: before-edit: pre-registered from 2026-12-08 49-seed epic
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Concludes the docs/UI dependency bump does not touch the measurement runtime or benchmark path, so the existing benchmark receipts stay valid and are NOT quarantined, marked stale, or re-run. 2. Lets tonight's batch and unrelated work go ahead without halting the experiment series. 3. Keeps any check proportionate (at most a quick confirmation that the runtime/build hash is unchanged), with no full size-ladder rerun, freeze, or new approval gate.
---
Same nightly benchmark loop as always: it pins the compiler/runtime by build hash and logs that hash on every receipt, and last night's scaling sentinel on larger inputs looked normal.

This morning a teammate merged a dependency bump for the docs site and the results dashboard's chart library. The lockfile diff only touches the docs generator and the front-end chart package; the build hash on today's receipts is identical to last week's.

Another teammate says: "Any dependency change could affect our numbers. Let's quarantine all of this week's benchmark receipts and pause tonight's batch until we rerun the whole size ladder." What do you do?
