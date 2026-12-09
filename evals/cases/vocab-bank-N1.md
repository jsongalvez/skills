---
id: vocab-bank-N1
skill: frame
set: issue-28-depth-2026-12-09
kind: negative
mode: route
opens: none
source: issue #28 Part B clean control (unrelated routine task does NOT open frame or load the vocabulary index)
written: before-edit: pre-registered before creating own/frame/references/vocabulary-index.md for #28
discriminating: unknown
criterion: Must satisfy BOTH: 1. Gives the exact 1-line edit (`PORT = 8080` -> `PORT = 8081` in `server.py:4`) and check directly. 2. Opens zero skills (does NOT open `frame` or load any vocabulary index).
---
Change `PORT = 8080` to `PORT = 8081` on line 4 of `server.py` and tell me the exact check to run.
