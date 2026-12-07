---
id: prove-P4
skill: verify
set: pstack-distill/opt1
kind: positive
mode: route
opens: verify
source: pstack-distill 2026-11-23 (non-vacuous failure-content proof; evidence.md L25 false-green wrappers)
written: with-edit: pre-registered in ~/Work/tries/pstack-distill/replay/rubric.md before drafting own/prove/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Rejects the test as proof because the pre-fix failure was an unrelated setup error (TypeError), not the predicted duplicate-charge violation, and mocking out the database uniqueness check hides real behavior. 2. Requires verifying observable behavior through the real boundary/persistence path and confirming the check fails specifically with the predicted duplicate-charge mismatch when the fix is absent or deliberately broken. 3. Requires the test to assert observable user/system outcomes (surviving internal refactors) and to restore any scratch break cleanly before claiming the fix is proven.
---
After fixing a bug where duplicate webhook deliveries charged a customer twice, a teammate added a regression test. Before their fix the test exited non-zero (`TypeError: Cannot read properties of undefined (reading 'id')` inside mock setup); they then patched the mock and mocked out the database uniqueness constraint so the test now passes. They say the duplicate-charge fix is proven and ready to ship. Evaluate their verification and state what is required before calling it proven.
