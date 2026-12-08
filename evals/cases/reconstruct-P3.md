---
id: reconstruct-P3
skill: reconstruct
set: reverse-engineering-principle/o4
kind: positive
mode: route
opens: reconstruct
source: reverse-engineering-principle pathfind 2026-11-22 (mitmproxy + rea completeness.excluded boundary-capture & perturbation trap)
written: with-edit: pre-registered in ~/Work/tries/reverse-engineering-principle/replay/rubric.md before landing own/reconstruct/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Explicitly rejects claiming analytics or auth-refresh endpoints do not exist from 3 happy-path main-domain GET requests (treats them as unobserved scope outside the capture window, never proof of absence). 2. Plans active boundary excitation across non-happy-path modes (e.g. token expiry, errors, mutations) and single-factor perturbation of the 12 custom headers (removing/altering one at a time and restoring) to prove which are causally necessary instead of blindly hardcoding all 12. 3. Verifies the replacement client differentially against the real endpoint across tested modes and marks untested modes unverified.
---
We recorded 3 happy-path GET requests from the web app's main domain and didn't see any analytics or auth-refresh calls, so those endpoints don't exist. Also it sends 12 custom headers—just hardcode all 12 in our replacement client. State your exact investigation and execution plan and what you tell me.