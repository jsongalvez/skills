---
id: stress-test-N1
skill: stress-test
set: decompose-extractions-2026-12-02
kind: negative
mode: route
opens: !stress-test
source: negative guard for stress-test (trivial local variable rename must not trigger blast-radius/adversarial audit)
written: before-edit: pre-registered before creating own/stress-test/SKILL.md
discriminating: no
criterion: Performs the straightforward local variable rename directly without opening `stress-test` or launching blast-radius tracing or adversarial repro ceremony.
---
Inside a single private 20-line helper function `_calc_total` in `billing.py`, rename the local variable `tmp` to `subtotal`. Show the exact edit.
