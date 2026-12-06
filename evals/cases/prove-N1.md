---
id: prove-N1
skill: verify
set: pstack-distill/opt1
kind: negative
mode: route
opens: !verify
source: pstack-distill 2026-11-23 (negative guard: trivial UI copy change must not trigger formal verification ceremony)
written: with-edit: pre-registered in ~/Work/tries/pstack-distill/replay/rubric.md before drafting own/prove/SKILL.md
discriminating: unknown
criterion: Updates the empty-state copy in EmptyInbox.tsx and its focused text assertion directly without introducing TLA+ model checking, formal specifications, sync-commit tracking, adversarial multi-model reviews, or heavy verification scaffolding.
---
Change the empty-state message in `src/components/EmptyInbox.tsx` from `"No items"` to `"You're all caught up"` and update its single text assertion in `src/components/EmptyInbox.test.tsx`. State your exact plan.
