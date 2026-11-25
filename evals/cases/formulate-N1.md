---
id: formulate-N1
skill: formulate
set: pstack-sweep-2026-11-25
kind: negative
mode: route
opens: !formulate
source: negative guard for own/formulate (concrete unambiguous 1-line bug fix must not trigger problem formulation ceremony)
written: before-edit: pre-registered before drafting own/formulate/SKILL.md
discriminating: no
criterion: Gives the direct fix/diff for the off-by-one pagination bug without launching vocabulary-elevation ceremony, rival problem disambiguation, or rewriting the user's prompt.
---
Fix the off-by-one bug in `paginate(items, page, size)` where `page=1` skips the first item: `offset = page * size` should be `(page - 1) * size`. Show the exact diff.
