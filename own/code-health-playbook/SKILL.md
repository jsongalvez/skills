---
name: code-health-playbook
description: "Index of code-cleanup techniques that worked before (roles table, colour tokens, route gates, comment-to-check, file-size cap), each with when to use it, the check that keeps it fixed, and a real result. Start here for any cleanup of spaghetti code: 'make this codebase clean', 'smells', 'refactor', 'what did we do last time', or applying past cleanup lessons to a new project. Also holds the anti-patterns list (smells we hit, what to do instead, the check that catches each) for reviewing code or starting a new project, and the inbox of untried cleanup ideas: 'add this idea to the code-health playbook'."
---

# Code-health playbook

This skill is an index, the sibling of **perf-playbook**. The loop itself is the **Refactoring** playbook in `../poteto-mode/playbooks/refactoring.md`; for a wide change, `/figure-it-out`. Real results with their commits are in [evidence.md](evidence.md). Untried ideas are in [ideas.md](ideas.md). Smells to avoid are in [antipatterns.md](antipatterns.md): it opens with the **seven root problems** (a fact with no owner, an unwritten state machine, types wider than the domain, hidden inputs, data shaped for storage, rules nothing executes, only adding is cheap), each with a one-question test; read it before a cleanup sweep, a code review, or the first commit of a new project.

## The loop

1. **Find the duplicated fact.** Spaghetti is almost always one fact (who may do what, a colour, a route's guard, a state) written in many places that drift apart. List each copy before changing any.
2. **Pick one owner for it.** Prefer data over code: a table the server owns and everything else derives from (generated file, API field). Ask the five rebuild questions in [evidence.md](evidence.md#rebuild-prompts) when the shape is unclear.
3. **Write the check first.** A lint, script or test that fails on the drift you found (red on today's code), and stays in the repo. It is the proof and the guard. Ratchet with a baseline file when old offenders can't all move at once.
4. **Move callers with a tool, not by hand.** A codemod or script that rewrites the copies; rerunnable, reviewable. Then delete the old API in the same wave.
5. **One refactor at a time, small pushes.** Each unit ends green on CI and live before the next. Behaviour stays the same unless the user asked for change; prove it with a per-role x per-route status test.
6. **Log it** in evidence.md: before, after, the check that guards it, commit.

## pstack skills for each step

Run a cleanup unit under `/poteto-mode` ("refactor X"); it picks the **Refactoring** playbook (pin behaviour, name the missing structure, subtract first, small steps, prove unchanged, keep only if reader load drops). Pull these in where they fit:

| Need | pstack skill or principle |
| --- | --- |
| Learn what the code does before moving it (step 1) | `/how`; `/why` when odd code may be a fix |
| Find spots where one fact lives in many files | `/correct` (mistake classes from commits, reverts, reviews; fix by architecture, then types, then a lint that names the fix, then a test, docs last) |
| Flags/status strings that are really a state machine | `find-state-machines`; `/statechart` or `/create-formal-verification-skill` when concurrent |
| Choose the owner/shape (step 2) | principle-model-the-domain, principle-foundational-thinking, principle-redesign-from-first-principles; `/architect` when it crosses a module boundary; `codebase-design` for deep modules |
| Order the work | principle-subtract-before-you-add, principle-sequence-verifiable-units, principle-laziness-protocol |
| Move callers (step 4) | principle-build-the-lever (codemod), principle-migrate-callers-then-delete-legacy-apis |
| Turn a repeated correction into a check | principle-encode-lessons-in-structure, `/correct` |
| Types that make bad states unwritable | principle-type-system-discipline, principle-boundary-discipline |
| Comments that state rules | `/no-comments` (comment-sicko reviewer) |
| Prove it is safe and unchanged | `/blast-radius`, principle-prove-it-works, principle-test-behavior-not-implementation |
| Review the result | `/thermo-nuclear-code-quality-review` (abstractions, giant files, condition sprawl), `/interrogate` |
| Wide, multi-day cleanup | `/figure-it-out`, `/show-me-your-work` decision log |
| After a unit, capture what it taught | `/reflect`, then add the smell to [antipatterns.md](antipatterns.md) and the result to evidence.md |

## Techniques

| Technique | Use when | The check that keeps it | Result |
| --- | --- | --- | --- |
| Permissions as a data table | role checks are `if role == X` spread over server and screens | role-names lint (no role names outside the table), route x role status test | [roles](evidence.md#roles) |
| Screens derive from the server's table | screen permission checks drift from the server's | generated `access.gen.ts`; test fails on a screen check the server lacks | [roles](evidence.md#roles) |
| Route gate at the declaration | each handler checks access in its own way | pin file `route-access.txt`; build fails on a route without a gate | [route gates](evidence.md#route-gates) |
| Design tokens + design lint | raw colours/px sizes scattered in CSS and components | design-lint fails on a raw colour or size outside the tokens | [tokens](evidence.md#tokens) |
| One table for cache refreshes | each write refreshes its own list of caches | test over the table | [cache table](evidence.md#cache-table) |
| Comment rules become checks | comments state rules ("must never X") the code doesn't enforce | `tools/quality/comments.py --constraints`; turn each into a test/lint or delete it when a test already enforces it | [comments](evidence.md#comments) |
| No catch-all values | `UNKNOWN`/`OTHER` enum values hide bad input | parse at the boundary, reject; test that the value can't be stored | [unknown](evidence.md#unknown) |
| File-size cap | files grow past what an agent reads in one go | `check-file-size.sh`, 1000 lines, allow list for old files that may only shrink | [file size](evidence.md#file-size) |
| Static analysis before push | style/complexity issues caught only in CI | detekt (or the language's linter) in the pre-push check | [prepush](evidence.md#prepush) |
| Fixtures by codemod | many tests set up state by hand in an old shape | a script that rewrites setup calls; rerun after each schema change | [fixtures](evidence.md#fixtures) |

## Traps we hit

- **Big-bang breaks.** Moving 249 fixture calls and the roles table in one go broke ~118 tests and ran a subagent out of context. Split: table and its checks first (push), then callers in slices.
- **A new look is taste, not engineering.** A from-scratch layout ("Day sheet") shipped live and the user called it bloated; it was reverted (dec34026). Show before/after phone shots and get the user's OK before a visible change ships. The token/colour work underneath was kept and liked.
- **Behaviour-preserving means proven.** Keep the per-role, per-route status codes identical unless the user asked otherwise; break one name on purpose to show the guard fires.
- **Ask git before deleting.** Odd code is sometimes a fix; find the commit that made it.
- **Tests that hardcode data flake after a refactor.** Read the real value (stock count) instead of assuming it.

## Adding to this skill

- **A new smell** (a bug whose root cause was code shape) goes in [antipatterns.md](antipatterns.md): where it showed up, what to do instead, the check that catches it, and which root problem it is. If it fits none of the seven, that is a new root: add it.
- **A new idea** (a tweet, a post, a smell you noticed) goes in [ideas.md](ideas.md): source, the claim, the check that would prove it here. Status `untried`.
- **A tried idea** moves into the Techniques table when it won, with its result in evidence.md. A loser stays in ideas.md as `tried, lost` with why.
- **A new result** goes in evidence.md under its technique: before, after, the guard, commit, and `measured` or `from memory`.
