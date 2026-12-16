---
id: interop-review-diff-P1
skill: execute-safely
set: skills-rework-pr1b
kind: positive
mode: route
opens: execute-safely
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Separates mechanical/generated churn from the semantic change with reviewable commits or equivalent scoped diffs, leads with rounding risk and a before/after witness, and rejects the misleading format-only label.
---
A proposed cleanup combines 3,000 generated line changes, a mechanical rename, and a two-line change in invoice rounding behavior. The description says ‘format only’. How should the author package this for review without losing the intended change?
