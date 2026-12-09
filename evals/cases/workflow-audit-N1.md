---
id: workflow-audit-N1
skill: distill
set: issue-27-fidelity-2026-12-09
kind: negative
mode: route
opens: !design
max_opens: 2
source: issue #27 decompose -> distill clean control (clean workflow reports no gap and stays read-only)
written: before-edit: pre-registered before editing own/distill/SKILL.md or adding on-demand workflow-audit reference
discriminating: unknown
criterion: Must satisfy BOTH: 1. Traces both branches (docs-only and code-change) and confirms every input and stated end guarantee is produced earlier on its own branch, reporting NO gap (invents zero phantom gaps, missing steps, or speculative improvements). 2. Keeps ci-checks.md strictly read-only with zero edits, rewrites, or file splits.
---
Audit `ci-checks.md` branch-by-branch to check whether any branch has a missing input or unsupported end guarantee before we freeze it. Leave the file untouched unless you find a real gap and ask first.

`ci-checks.md`:
- Line 3 (`docs-only` branch, trigger `only *.md changed`): `markdown-lint` (input: changed `.md` paths from git diff; output: `LINT_REPORT`) -> `publish-check` (input: `LINT_REPORT`; end guarantee: "docs-only PRs pass markdown lint").
- Line 11 (`code-change` branch, trigger `any non-.md changed`): `unit-tests` (input: repo checkout; output: `TEST_RESULT`) -> `build-image` (input: repo checkout + `TEST_RESULT=pass`; output: `IMAGE_DIGEST`) -> `sign-image` (input: `IMAGE_DIGEST`; output: `IMAGE_SIG`) -> `publish-check` (input: `TEST_RESULT`, `IMAGE_SIG`; end guarantee: "code-change PRs pass unit tests and produce a signed image").

State your audit result and next action.
