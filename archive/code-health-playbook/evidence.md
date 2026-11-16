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

Note, Nov 8: the Garden2 and Garden3 runs above (Sonnet) were reverted on the user's order (bd2e6ace). Read them as what not to do: SQL text for facts, budget ceilings raised with no reason, Accountant dropped from tests to make them pass, a slice pushed on a red browser run.

## company_app roles table, redone, Nov 8 2026 — Garden4 (Opus), checked
- Pin before moving: `AccessMatrixTest` (625c0a88) renders `Access.allows` for 17 acts x 18 real people x 6 places, each person's grant list, and `/api/roles` into `access-matrix.txt`. Written on unchanged master. Only real people: no Accountant with a home branch.
- Move the rules, keep the rows (972cf6f0): `Policy.kt` is a `Role` enum (everywhere, atBranch, worksUnassignedAt, works) plus three carry rules for grant rows. It replaced six legs of a 187-line SQL view. Relief and helper grant rows stay as facts, so no test fixture changed. The matrix file was unchanged.
- Same statement count: one typed Exposed statement with left joins reads all of a person's facts, as the view did, so no budget moved. The read set is derived from the join (`FACTS.columns`), so the test that compared a hand-kept table list against `pg_depend` was deleted.
- Guard proved: planting PAST_DAY on Owner's branch row made `AccessMatrixTest` fail; removing it made it pass. 289 access, relief, alert, role, budget and architecture tests passed.
- New check: `tools/quality/check-raw-sql.sh` fails on `exec(`, `prepareStatement(` and friends in server code, apart from three listed files. A planted `TransactionManager.exec` failed it; with the plant removed, OK.
- Traps: (1) Exposed left-joined columns are typed non-null, so read them with `row.getOrNull`. (2) A self-test that writes repo-looking paths trips `check-references.sh`, so build them from variables. (3) `user_capability.valid_range` refuses an ended grant at insert, so write it, then move both ends back.
- Lesson: when tests write the old storage shape, move the rules first and leave the storage. The Revisions 5 approach of changing rules, storage and fixtures in one unit failed twice.
- V13 (5afc5cc0): drop the view and `role_capability` once nothing reads them; prod dump first; applied on prod in 66 ms, both gone, /health UP (checked).

## company_app relief is a fact, Nov 8 2026 — Garden5 (Opus), checked
- Root fixed: a fact with no single owner. Relief lived as a `user_capability` row with context `BRANCH_DAY`, and `Policy` inferred member rights from the context type. V14 (2d69dff3) adds `relief_day(user, branch_day, source, valid_to)`; the writers, the relief-holder read and the one facts statement use it; `Policy` gives a relief day a member's rights with the old source and priority, so the grant list the web reads is byte-identical.
- Make the old shape impossible, not just unused: V14 copies the day rows over, deletes them, and adds `CHECK (context_type <> 'BRANCH_DAY')` on `user_capability`. `GrantWriterArchitectureTest` now names `relief_day` too.
- Day-one test, failing then passing: `ReliefDayFactPostgresTest` failed on 182fce2d for the right two reasons (no relief day written; a day grant row accepted), passed after. `access-matrix.txt` unchanged; backend 2008 tests, 0 failed; roles browser tests 7 passed.
- Fixtures moved in the same wave with a throwaway codemod (25 `grantCapability(..., BRANCH_DAY, ...)` calls in 12 files to `IdentityFixtures.reliefDay`). The CHECK is the lasting guard, so the codemod was not kept.
- Lesson: with the rules already in one table (Garden4), moving one fact at a time is cheap: storage, reader, fixtures and a constraint in one commit, the matrix unchanged.
- Traps: (1) `verify.sh up` refuses when another checkout's copy is up, and that stale copy fails your browser tests (6 of 7 here); take it down first. (2) ktlint wraps long expression bodies; run `ktlintFormat` before `tools/push.sh`. (3) `prod-snapshot.sh` mismatched on `trace_span` once; rerun was OK.

## company_app helper seats are a fact, Nov 8 2026 — Garden6 (Opus), checked
- Root fixed: a fact with no single owner, again. A helper seat was the `medical_mission_delegate` row plus grant rows written beside it, and `Policy.carriedBy` branched on the grant's source to give a member's rights. V15 (d70cbd5a) makes the open seat row the fact: the one facts statement left-joins it, `Policy.HELPER` maps each helper role to its rights (same source and priority, so the grant list the web reads is unchanged), and alerts for a helper Coordinator read the seat.
- Subtraction was most of the diff: the delegate grant writers in `GrantStore` and `AuthorizationGrants`, the service's two calls, and the source special case in `carriedBy` all went. `GrantStore` no longer writes `user_capability` at all.
- Make the old shape impossible: V15 deletes delegate grant rows and adds `CHECK (source_type <> 'MEDICAL_MISSION_DELEGATE')`. Prod had 0 seats and 0 such rows (read-only check before the migration), so nothing needed copying.
- Day-one test, failing then passing: `MissionSeatFactPostgresTest` failed 3 of 5 on the old code (a seat gave no rights; no alerts from a seat) and passed 5 of 5. `access-matrix.txt` unchanged; backend 2013 tests, 0 failed; dead-code gate 0 findings.
- Lesson: test through what callers see. The delegate service tests asserted grant rows; rewritten to assert the seat's grants as `/api/me/capabilities` lists them, they survive the storage change. Their target was a Manager, who holds mission rights by role, so the assertion filters on the helper source. "Has edit there" would have passed with the seat gone.
- Traps: (1) detekt `ForbiddenClassName` bans "Helper" in class names, even when it is the domain word; name the test after the seat. (2) `git stash push -- backend/src/main` keeps untracked migrations, so a "red on old code" run still has the new CHECK. (3) `deadCodeCheck` is a root task (`./gradlew deadCodeCheck`), not `:backend:`.

## company_app fixtures are facts, grant rows gone, Nov 8 2026 — Garden7 (Opus), checked
- Root fixed: an unexecuted rule plus "only adding is cheap". Rights could come from facts or from a `user_capability` row a test or seed wrote by hand, so tests described people who can't exist (stock without view, pay-only at a branch, branch rights without membership). V16 (62e71d77) drops `user_capability`, `capability` and their enum types; `Facts.rows`, `Policy.carriedBy` and the alerts-by-grant leg go.
- Let a run sort the calls: switch the fixture grant writer off with an env flag and run the suite. 336 of 2013 tests failed; the 122 calls whose tests still passed were dead and were deleted. The 139 live ones were mapped by a codemod (`tools/codemod/grants-to-facts.py`): the least role that gives the right, plus membership for branch rights. 31 calls it couldn't map were settled by hand.
- Unreachable personas get deleted, not faked: 21 tests asserted refusals for people no fact can make. Each deletion is listed with its reason in the commit (`tools/codemod/drop-kotlin-test.py` fails if a name is missing). Counts that moved because a role carries more rights (a Practitioner also manages the catalog) were updated, and the matrix stayed byte-identical.
- Prod first, read-only: the 3 rows left on prod were the latency probe's (view, edit, void at its assigned hidden branch). V16 makes such holders Practitioners and refuses to run when any other row exists. `tools/database/migration-dryrun.sh` applied V16 to a scratch copy of the prod dump: the probe became a Practitioner and the tables were gone; with a planted global row, V16 refused.
- Day-one test, failing then passing: `NoGrantRowsArchitectureTest` failed on d70cbd5a (67 files named the grant tables) and passed after. Backend 1993 tests, 0 failed; touched browser files 25 passed locally.
- Traps: (1) A test server that maps only Forbidden/NotFound shows a `ValidationException` as 500; Garden3's "TESTER 500" was "Insufficient stock" (the app answers 400). (2) `member()` beside a test's own assignment insert fails the one-open-assignment index; use `hold()` there. (3) The codemod matched a test-local helper with a fixture's name; check `fun <name>(` before rewriting by name. (4) Deleted calls leave unused `sourceId` vals that detekt flags; delete exactly the reported lines.
- Dead end: Garden1's `AccessFixtures.allow(act, place)`, which picked a role from the table, hid which person a test meant and broke when the table changed.

## company_app a request knows the tables it changed, Nov 9 2026 — Garden11 (Opus), checked
- Root being fixed: hand-kept invalidation. `web/src/lib/writes.ts` holds 30 rows of what each save makes stale, and a forgotten row is a stale screen. The plan replaces it with answers that name the tables they read and changed. This slice (acc31fad) is the server's first step: `RequestQueryTally.changed()` reads the written table from each statement's text, which the JDBC timing wrapper already sees. It costs no statement, and a write it can't name counts as every table (`*`).
- Day-one check before the wire: `RouteAccessTest` calls every GET as 10 people, bare and with a filled query, twice. A GET may change only tables a first read makes rows in, and the second call must change nothing (the loop the cache would hit). The filled query mattered. The bare calls stop at a 400 before any SQL, and only `?q=` reached client search.
- Failing then passing: client search runs `SET LOCAL pg_trgm.similarity_threshold`, which the classifier counted as every table. That came out as "changed [*]", and again when read again, for 9 people; `RequestQueryTallyTest` failed too. With SET and SHOW counted as no change, both pass. Backend 2000 tests, 0 failed; route statement counts unchanged.
- Decide each GET write by who can see it: the only one was `branch_day`, made the first time a day is read because the web needs its id before the first write. The new row shows in the ledger and remittance day lists, so it is allowed and reported, not hidden as bookkeeping. The plan's guessed bookkeeping list (tokens, spans, audit) was empty. Spans go on the span processor's thread, sign-in only reads, and audit rows are real changes.
- Traps: (1) a per-thread tally misses work on other threads; grep `CompletableFuture|Executors|async` to confirm a request stays on one thread (here only the scheduler leaves). (2) Statement text misses FK cascades (2, into `feedback_triage`) and triggers; list them before trusting a change set. (3) `JdbcTiming` leaves `prepareCall` and `prepareStatement(sql, int[])` untimed, so a write through them would go unseen.

## company_app answers name the tables they changed, Nov 9 2026 — Garden12 (Opus), checked
- Slice (38e8d25e): every signed-in answer carries `X-Changed`, the sorted tables its request wrote, empty for none. One function (`RequestLog.sendChanged`) sends it from `RequestLog.complete`, the exit the after-hook and every exception handler already share, so a refused write still names what it reached.
- Send the header even when empty: then a missing header means "the server didn't say" (an old server, a proxy that strips it), and the client can fail closed by marking every read stale. An absent-when-empty header can't tell "nothing changed" from "unknown".
- Test the real wiring, not a copy: `ChangedHeaderTest` builds the app's own `configureHttpSurface` and `registerExceptionHandlers` around three test routes. Red 3/4 before (`expected:<app_user> but was:<null>`), green 4/4 after. `RouteAccessTest` dropped its private `X-Test-Changed` and reads the real header, treating a missing one as `*`.
- Trap: usage ran from 28% to 43% of the 5h window on this one slice (reading plus three Gradle runs), so budget a unit at about 15% at Opus xhigh.
