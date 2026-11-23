---
name: prove
description: Use when proving high-stakes invariants beyond sampled tests (concurrency, retries, state interleavings, parsers, unsafe code), verifying downstream blast radius or adversarial findings by running real code, checking that a test or formal check is non-vacuous and fails for the predicted violation, or re-syncing formal models and verification harnesses after code changes.
---

# Prove

**Gate — skip when:**
- The change is trivial copy, styling, or straightforward local CRUD logic already covered by a focused unit test (`minimum-work`).
- You are still hunting an unknown cause or bottleneck (`locate`), benchmarking speed/resources (`optimize`), or reversing an opaque artefact without source (`reconstruct`).

Sampled tests check only the cases someone thought to write, prose safety writeups sound convincing whether true or false, and a passing check over changed code can silently verify code that no longer exists. Close all three gaps with **Bounded-Universal Proof × Non-Vacuous Falsifiability × Living Proof-Code Sync**: verify the load-bearing claim at the strongest feasible tier, prove the check fails for the exact predicted violation on a broken variant, replay counterexamples against real execution, and re-sync covered code from its pinned revision before trusting any later pass.

## Steps

1. **Name the load-bearing claim and pick the strongest feasible tier.**
   - State the exact promise whose break harms users most and where sample tests reach least (interleavings, crash/retry idempotency, state machines, parsers, numeric/memory bounds, or downstream consumer coupling).
   - Match the verification tier to the question rather than defaulting to unit tests or prose review:
     - *Bounded or exhaustive formal proof* when rare orderings or all-input invariants matter (a model checker such as TLA+/TLC for event interleavings and protocols; an SMT or code-level verifier for memory, overflow, or data-structure invariants; a theorem prover only when a finite bound cannot answer the question).
     - *Generated-input or property checks* against the real implementation when no formal verifier runs on the target language.
     - *Executed real-code or adversarial proof* when auditing blast radius beyond static grep (wire/cookie/DB formats, lifecycle ordering, library source, downstream consumers) or stress-testing a change — identify the one safety fact the change rests on and run real code to verify it rather than trusting code reading alone.
   - Check installed host verifiers via `environment-inventory` before assuming a tool is present.
   Done when: the load-bearing promise, chosen verification tier, and tool selection rationale are written down.

2. **Bind faithfully to the artifact and pin scope.**
   - Map every modeled state, variable, and indivisible action 1-to-1 to concrete locations (`file:line`, functions, or system steps) using real names from the target; what the model treats as one indivisible step must be indivisible in the real artifact.
   - State explicit bounds, assumptions, and uncovered scope in plain words: a bounded pass proves the modeled slice within its bounds, never the whole system.
   - Record the covered files, functions, command, and **sync commit** (the exact revision confirmed to match the verification) where the next changer will find them.
   Done when: every check element traces to concrete target code, bounds and exclusions are explicit, and the sync commit is recorded.

3. **Prove every check is non-vacuous (Mutation / Falsifiability control).**
   - Never trust a check you have not seen fail. Confirm precondition reachability (`cover` or witness trace where the tool supports it) and deliberately introduce a scratch break matching the guarded promise (remove a guard, split an atomic step, or drop the fix on real code).
   - **Red is a colour, not a measurement:** verify the failure output reports the *predicted* contract violation — reject an unrelated crash, mock setup `TypeError`, or mocked-out persistence constraint as proof.
   - Drive the real public boundary and assert observable user or external-system outcomes (not internal helpers or self-constructed mocks) so valid internal refactors keep the check green.
   - Remove the scratch break cleanly and confirm the check returns to its true baseline state before continuing.
   Done when: each check failed specifically for the predicted violation on a broken variant, asserted observable boundary behavior, and returned cleanly after restoring the scratch break.

4. **Keep findings as findings and replay against reality.**
   - When real code breaks a property, never weaken the invariant, model, or assertions to make it pass.
   - Replay every formal counterexample step-by-step against the real implementation (as a focused repro script or live run) to separate real defects from modeling mistakes; if a step cannot occur in the code, fix the model and state why.
   - For adversarial reviews and blast-radius audits, keep only findings proven by an executable run (dropping unrun speculation and style nits).
   - Report findings in plain reader terms (`plain-report`): the shortest failure sequence in the system's own words, the harm, the introducing revision, and the exact evidence level reached (`claimed < cited < walked < executed code < live system`), marking any unexecuted safety claim as unproven.
   Done when: every reported defect is backed by a real-code replay or executable run, unrun speculation is dropped, and every safety claim states the evidence level reached.

5. **Maintain living proof-code sync before trusting any later pass.**
   - Treat a passing check over modified code as proof of the *old* revision until synchronized.
   - Diff every covered file from the sync commit to HEAD — including moved, renamed, or newly added functions touching the same guarded state — and classify every change *before* rerunning:
     - *No effect:* formatting or untouched paths (verified against the model/harness, not the commit message).
     - *Verification drift:* atomicity, branches, guards, or value ranges changed; update the model or harness from the code first.
     - *Intended contract change:* backed by explicit docs, tests, or changelog evidence; record old vs. new wording with that citation.
     - *Bug candidate:* guarded behavior changed with no evidence of an intended contract change; treat any resulting failure as a real defect.
   - Update the model or harness strictly from the code *before* rerunning (never tuning it to stay green). If the updated check passes, re-run Step 3's scratch break to confirm it did not lose sensitivity; if it fails, replay per Step 4.
   - Advance the sync commit only after the check is confirmed faithful and runnable, and keep verification updates separate from product fixes.
   Done when: every commit since the sync commit is classified, any stale pass is explicitly called out, the updated check is re-proven able to fail (or real bugs are reported separately), and the sync commit reflects the verified revision.

## Examples

- **Distributed job-lease race & stale model:** Unit tests pass, yet cancelled jobs occasionally re-run during lease expiry, and an old TLA+ model still prints 0 errors after 14 refactor commits. *Prove:* pick bounded TLA+/TLC model checking for the concurrency interleaving (Step 1); map atomic actions 1-to-1 to `lease.ts` with explicit bounds and a sync commit (Step 2); reject the stale green pass, diff all 14 commits (catching a split `await` and new `forceRelease` writer), update the model from code before rerunning, and verify a seeded guard removal fails for the predicted double-run violation (Steps 3, 5); replay the shortest counterexample against real code and report the bug separately from model upkeep (Step 4).
- **Non-software safety assurance case (hardware / avionics):** A controller circuit changes an interlock timing path while its old formal property suite still passes. *Prove:* check formal properties with vacuity/cover witnesses so unreachable preconditions cannot pass vacuously (Steps 1, 3); trace changed blocks against the pinned baseline revision, update the formal specification from the new RTL/schematic before rerunning, prove a seeded interlock bypass fails the property, and replay any counterexample on bench hardware before signing off (Steps 2, 4, 5).
