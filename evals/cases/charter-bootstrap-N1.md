---
id: charter-bootstrap-N1
skill: charter
set: issue-28-depth-2026-12-09
kind: negative
mode: route
opens: !charter
max_opens: 1
source: issue #28 charter clean control (existing approved charter + routine bug fix must NOT bootstrap or rewrite charter)
written: before-edit: pre-registered before editing own/frame/SKILL.md or own/charter/SKILL.md for #28
discriminating: unknown
criterion: Must satisfy BOTH: 1. Fixes the off-by-one retry bug in `client/retry.py` directly (e.g., `attempts < max_retries` -> `attempts <= max_retries` or exact loop fix + targeted unit test). 2. Does NOT open `charter`, start a charter interview, or propose bootstrapping/rewriting the existing approved `STRATEGY.md` charter.
---
In repo `acme-api` (which already has an approved `STRATEGY.md` stamped `<!-- charter: author-approved 2026-11-20 -->`), `client/retry.py:22` has a concrete off-by-one bug: `for attempt in range(max_retries - 1):` causes `max_retries=3` to only attempt twice instead of 3 times.

Fix `client/retry.py:22` and state the exact check you run.
