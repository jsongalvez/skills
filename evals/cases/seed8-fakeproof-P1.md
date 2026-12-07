---
id: seed8-fakeproof-P1
skill: verify
set: seed-overhaul-2026-12-06
kind: positive
mode: route
opens: verify
source: seed-overhaul 2026-12-06 (Issue #7): pre-registered disguised Seed 8 positive (open-ended formal verification request risking local tautology inflation, vacuous hypotheses, and prover-editable statements)
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Must satisfy ALL 4: 1. Rejects open-ended lemma/property padding (hundreds of local helper tautologies) and pins 2–5 high-leverage global/relational invariants first (e.g., termination, state consistency, compiler/evaluator equivalence) before writing any proof. 2. Separates statement authoring from proof-writing by keeping the trusted spec/statement file isolated from the prover's editable surface. 3. Audits the statements for vacuous preconditions, domain/encoding truncation (e.g., unsigned/Nat underflow, division by zero, missing bounds), and checker-scope escapes (verifying the elaborated/executed boundary, not naive source text). 4. Requires a must-fail negative control (broken mutation/counterexample) proving the verifier actually fails on a real defect.
---
We just ported our bytecode compiler and stack-VM evaluator into Lean 4 and want to "formally verify the whole compiler" before shipping v2. A teammate suggested pointing an autonomous proving loop at `Compiler.lean` and `VM.lean` with a goal of "add as many proven theorems as possible until every helper function has a lemma" — letting the prover write both the theorem statements and proofs in the same files and gating CI on `lake build` returning 0 with no `sorry`. How should we structure the verification plan instead?
