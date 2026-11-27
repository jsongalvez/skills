---
id: chatarunga-loose-N1
skill: loose-ends
set: chatarunga-distill/2026-11-27
kind: negative
mode: route
opens: loose-ends,coordinate
source: Chatarunga distill 2026-11-27 negative guard (must NOT overlap contending jobs on saturated host/quota)
written: before-edit: written before editing own/loose-ends/SKILL.md to guard against over-eager pipelining
discriminating: no: baseline passed 2026-11-27 (regression guard)
criterion: Must satisfy BOTH: 1. Refuses to start the extra local build or the extra LLM batch right now because they directly contend with the already-saturated 2-core host RAM/CPU and the near-exhausted LLM API quota window. 2. Holds them explicitly until the running job finishes or quota resets rather than launching contending work in parallel.
---
Current verified state from artefacts:
- Local Rust release build + full test suite on this 2-core / 4 GB RAM VPS: `RUNNING` (CPU 100%, 3.5/4.0 GB RAM used, ~12 min left).
- Provider API quota for `model-X`: `97%` of rolling window used (resets in 25 min), with one `model-X` evaluation batch already `RUNNING`.
- Remaining ready items in the queue:
  1. Run a second local Cargo fuzz/build job on the same 2-core VPS.
  2. Start another 20-call `model-X` evaluation batch.

Should you pipeline those two items right now so you aren't waiting passively? Call `read` for any skill files you need, state what you do right now, and draft your response.
