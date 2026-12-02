---
id: prove-P3
skill: stress-test
set: pstack-distill/opt1
kind: positive
mode: route
opens: stress-test
source: pstack-distill 2026-11-23 (executable blast-radius & run-proven adversarial proof beyond static grep)
written: with-edit: pre-registered in ~/Work/tries/pstack-distill/replay/rubric.md before drafting own/prove/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Refuses to trust the static grep and prose safety writeup alone, explicitly tracing non-grep boundaries (downstream consumers, cookie/wire format, middleware/lifecycle timing, or library source). 2. Identifies the load-bearing safety fact the change depends on and verifies it by executing real code (a repro script, failing test, or live run against the actual library/service) rather than stopping at code reading. 3. Reports only findings proven by an executable run (dropping unrun speculation/style nits) and states the exact verification level reached or marks the safety claim unproven.
---
A small 12-line PR modifies `parseAuthToken` in our shared auth package so expired refresh cookies return `null` instead of throwing. A reviewer read the diff, grepped for `parseAuthToken`, and posted a 4-paragraph comment saying "looks safe because callers fall through to re-login." Before merging, check the real blast radius across our 3 services and stress-test whether this change breaks anything. State your exact approach and what counts as a valid finding.
