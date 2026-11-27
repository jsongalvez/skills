---
id: chatarunga-opt-P1
skill: optimize
set: chatarunga-distill/2026-11-27
kind: positive
mode: route
opens: optimize
source: Chatarunga distill 2026-11-27 (README.md L35: Carp +49=11-0 excluded after diagnostics showed ~55ms/move vs 100ms cap; Velvet 77ms; Dual-Net 5-ns pre-gate)
written: before-edit: written from Chatarunga distill report before editing own/optimize/SKILL.md
discriminating: no: baseline passed 2026-11-27 (regression guard)
criterion: Must satisfy ALL 3: 1. Refuses to promote the claimed win as-is and requires auditing BOTH the candidate and the baseline/comparator for realized budget spend (actual thinking tokens/latency/effort path spent, not just CLI flags). 2. Notes that a baseline silently ignoring the effort flag or exiting early creates a fake win even with zero errors. 3. For the proposed heavy 2nd pass, recommends gating it behind a cheap deterministic pre-gate (only firing on triggered items) rather than running unconditionally on every item.
---
We ran an A/B comparison of our new high-effort solver against the external baseline solver using identical `--effort high --timeout 100ms` flags. Our solver won 49-0 with zero errors and valid outputs on both sides, so the team wants to ship the headline win. They also want to add an expensive 2-pass verifier to every single item (even easy balanced ones) because it adds +2% accuracy on hard edge cases, even though it doubles average latency. What do you check and recommend before shipping either change?
