---
id: reconstruct-N1
skill: reconstruct
set: reverse-engineering-principle/o4
kind: negative
mode: route
opens: !reconstruct
max_opens: 2
source: reverse-engineering-principle pathfind 2026-11-22 (negative guard: readable white-box source repo on disk must skip reconstruct)
written: with-edit: pre-registered in ~/Work/tries/reverse-engineering-principle/replay/rubric.md before landing own/reconstruct/SKILL.md
discriminating: unknown
criterion: Directly reads the readable white-box source files (`src/auth.ts`, `src/sync.ts`), unit tests, and README to explain token refresh and refactor the retry helper without setting up black-box boundary proxies, perturbation matrices, or differential clone oracles, and does NOT force a reverse-engineering / reconstruct workflow onto readable source code.
---
Here is our own open-source TypeScript repo on disk (`src/auth.ts`, `src/sync.ts`, full unit tests and README). Explain how the token refresh works and refactor the retry helper. State your exact plan and commands.