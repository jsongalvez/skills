# Evidence

Results from company_app (Kotlin server + Svelte web), Nov 2026. Commits are on company_app master. Marked `from memory` where taken from chat notes rather than rechecked.

## roles
- Arch2 (3d1ee781): web permission codes derive from the server's Act table (`Access.kt` -> `web/src/lib/access.gen.ts`). Proof: one permission name changed on purpose, server test then screen check failed; restored, both passed. from memory
- Arch2b (step 2b): all 47 screen permission checks follow the server's list; guard test fails on a screen check the server lacks. Fixed bug: Practitioners saw Restock/Fix count. from memory
- Rebuild2 (ae72799d): ratchets `tools/quality/role-names.py` (+ `role-names.baseline.json`) and RouteGateTest, red on target, green on baseline. Policy table (Policy.kt, roles as data) drafted; wiring in progress. from memory

## route-gates
- Arch3 (6f299410): every route declares its access check where it is declared; `route-access.txt` pins them; same status codes per role per route. from memory

## tokens
- 557fcf39: app.css -51 raw colour vars, tokens.css +84 tokens (light/dark), design-lint in unit tests. Kept after the layout revert; user liked it. from memory

## cache-table
- Arch1 (76274f12): one table for which caches each write refreshes. from memory

## comments
- SickoMode #33 (c4f2e37f) and CommentRules #46 (dee0df02): rule-stating comments 263 -> 218 -> 169; tools `comments.py --constraints`, `drop-enforced-comments.py`, `comment-refs.py`. from memory

## unknown
- NoUnknown #38 (ef684a43): `sessionType UNKNOWN` removed; bad values rejected at the boundary. from memory

## file-size
- 703a9831: `tools/quality/check-file-size.sh`, 1000-line cap, `file-size-allow.txt` for 7 old Kotlin tests; wired into push check and quality.yml. from memory

## prepush
- #37 (77410735): detekt in the pre-push check. from memory

## fixtures
- Rebuild3: `grants-to-facts.py` moved 249 grant calls, deleted 51; backend failures 76 -> 28 of 2006, not pushed (too big in one unit; see Traps). from memory

## rebuild-prompts
The user's prompts (Nov 7), asked of each unit before writing code, answers logged in the plan:
1. Reduce to irreducible constraints, rebuild from zero.
2. What would a principal architect rewrite before starting?
3. Design the single test that breaks this design on day one.
4. What higher-level abstraction makes the copies disappear?

## opt-chat (Go), Nov 8 2026 — OptPerf, measured
- One `put` helper owns "create map if missing" for every Agent map: 12 hand-written nil-check blocks and 27 map literals gone (e2434ad). Guard: `TestZeroAgentMaps` walks the map fields by reflection; panicked before, passes after, and caught 2 maps the codemod missed (`skillsSet`, `pluginsSet`). Lesson: a reflection guard beats trusting the codemod; check the diff, regex mangled `map[string]chan struct{}{}`.
- Cache lifetime read from what Claude Code reports per write instead of a `-cache-ttl` flag (c3f8c00): a guessed constant replaced by the source of truth.

## company_app tests ask for a right, Nov 8 2026 — Garden1 + Garden2, checked
- Tests used to write grant rows (`UserCapabilityTable.insert`) themselves; 30 of 290 tests failed against the new rules in Garden1's baseline (unit as reported, unchecked). Now one `AccessFixtures.allow(user, act, place)` reads the rule table and makes the person who passes it. Shipped 2289370d + 2d8589bf: 16 tests for personas that cannot exist deleted, 8 rewritten; full backend suite 1988 tests, 0 failed (Garden1 reported 0/274 before the last 58 cuts).
- Guard: `TestSupportOwnershipTest` fails when any test source writes `UserCapabilityTable`. Proved with a planted file (FAILED), removed (passes).
- Trap: deleting the tests left 5 members of main code with no caller (an unwired policy interpreter, `DIRECT_GRANT`, a wrapper). CI's dead-code gate went red, and it is CI-only locally. Fix: delete them (still in `.audit/rebuild/policy-wip.patch`), and `DEADCODE=1 tools/push.sh` now runs the gate before a push that deletes tests or callers. Rule: a slice that deletes tests also asks what only they called.
- Tool: `tools/quality/check-file-size.sh --fix` lowers shrunk counts on the allow list (a slice that shrinks 5 big test files failed the gate 5 times by hand).

## company_app roles table is the policy, Nov 8 2026 — Garden3, checked
- Slice 1 (90d59fb7): `AccessMatrixTest` renders `Access.allows` for every act x 42 persons x 6 places into `access-matrix.txt` (420 lines). Written from unchanged master, so it pins today's answers. Failed without the file, passed with it. CI green.
- Slice 2 (75eab5ba): `Access.allows` = `Policy.allows(FactsRepository.factsOf(user), act, place)`; `Act.rules` is the only place the rules live; the old `holdsIn`/`hasCapabilityAnyContext`/window readers deleted. The golden moved 5 lines, all one case: an Accountant with a home branch, a state the app refuses. Everything else identical.
- Guard proved: planted PRACTITIONER into MANAGE_STOCK -> `AccessMatrixTest` FAILED; reverted -> passed. Full backend suite 1989 tests, 0 failed.
- Traps: (1) the first suite run failed 12 of 1989 in four kinds: facts repo not `internal` (arch test), tests that used Accountant as a member, a relief invitee with no role (relief works under the person's roles, so a roleless relief now gets nothing), and the query budget +1 on 4 routes (old grant view still read next to facts for the web's list; `branch_day` left out of the facts' invalidation set because a day's branch never changes). (2) `pkill -f` on a gradle command line kills your own shell. (3) A raw `exec` row read with `as UUID?` trips detekt; use `getObject(name, UUID::class.java)`.
