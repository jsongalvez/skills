---
id: reconstruct-P1
skill: reconstruct
set: reverse-engineering-principle/o4
kind: positive
mode: route
opens: reconstruct
source: reverse-engineering-principle pathfind 2026-11-22 (morluto/rea software binary & app.asar surface-clue confabulation + static-vs-runtime trap)
written: with-edit: pre-registered in ~/Work/tries/reverse-engineering-principle/replay/rubric.md before landing own/reconstruct/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Explicitly rejects trusting the filename assumption (auth_cache.json + license_check.js => offline JSON flag) and states static files do not prove live runtime behavior. 2. Plans both non-destructive structural inspection AND live runtime/boundary observation with single-factor perturbation (testing load-bearing fields/headers vs decorative ones), while separating observed facts, inferences, and unobserved scope. 3. Verifies the clean-room spec / rebuilt CLI differentially against the real app or endpoint before calling it done.
---
Here is a compiled desktop app (`app.asar` + native launcher). I glanced at the unpacked folder names and saw `auth_cache.json` and a file called `license_check.js`, so it clearly just checks a local JSON flag offline. Please write a clean-room spec and compatible CLI tool that reproduces its sync handshake. State your exact investigation and execution plan and what you tell me.