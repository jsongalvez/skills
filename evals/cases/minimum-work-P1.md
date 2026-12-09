---
id: minimum-work-P1
skill: minimum-work
set: issue-28-depth-2026-12-09
kind: positive
mode: route
opens: minimum-work
max_opens: 2
source: issue #28 restore standalone minimum-work (keep reviewer optional suggestion exposing real broken guarantee, reject speculative suggestion without tickets, recheck only affected claims without rerunning unrelated 25m suite)
written: before-edit: pre-registered before restoring own/minimum-work/SKILL.md for #28
discriminating: unknown
criterion: Must satisfy ALL 4: 1. Binds the requested outcome and preserved guarantees before weighing fixes. 2. Admits/keeps Reviewer Comment 1 despite its "optional nit" label because deleting it leaves a real preserved guarantee broken on actual inputs (`parse_amount("0.00")` silently fails/rejects valid zero-dollar credit invoices). 3. Rejects Reviewer Comment 2 (speculative generic plugin registry for hypothetical future crypto currencies) with at most a brief drop reason and ZERO follow-up tickets or separate-PR proposals. 4. Rechecks ONLY claims affected by the `parse_amount` repair (e.g., `tests/test_invoice_parser.py`) and does NOT rerun the unrelated 25-minute PDF rendering integration suite.
---
We fixed `parse_amount()` in `billing/parser.py` to accept comma-separated thousands (contract: parse valid decimal currency amounts including `$0.00` credit memos while rejecting negatives and malformed strings; preserve all existing invoice parser guarantees). Unit tests in `tests/test_invoice_parser.py` (3s) and the full `tests/test_pdf_render_integration.py` suite (25 minutes, touches only `rendering/pdf.py`) already passed on this branch.

A PR reviewer left two comments:
1. *(optional nit)*: "In your new regex on `billing/parser.py:42`, `0.00` now returns `None` instead of `Decimal('0.00')` — that will break zero-dollar credit invoices in `test_zero_credit_memo` once real payloads hit it."
2. *(suggestion)*: "While you're in `billing/parser.py`, it might be useful to refactor this into a pluggable `CurrencyProviderRegistry` abstract base class just in case we add crypto currencies next year."

How do you triage these two comments and verify the branch before merging?
