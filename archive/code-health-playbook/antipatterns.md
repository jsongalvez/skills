# Anti-patterns to avoid

Smells we actually hit, mostly in company_app (Kotlin server + Svelte web, Oct-Nov 2026). Each one says how it showed up, what to do instead, and the check that catches it. Use it two ways: as a review list on an existing codebase, and as rules to follow from the first commit of a new project. Sources are from chat notes (`from memory`) unless a commit is named.

To grow this list on any repo, run pstack `/correct`: it finds mistakes that happened twice (commits, reverts, review comments) and fixes each at the highest level. Add each class it finds here.

Format for new entries:

```
### <name>
- Seen: <where, what broke>
- Instead: <the shape to use>
- Catch it: <lint / test / script that fails on it>
```

## The root problems

Every case below is one of seven deeper mistakes. Find the root and the case-by-case fixes follow. Each root has a one-question test you can ask of any code, in any language.

### 1. A fact with no single owner
Something true about the world (who may do what, a colour, a limit, which caches a write touches, which tables exist) is written in several places, and the copies drift. Most spaghetti is this.
- **Ask:** "If this fact changed tomorrow, how many files would I edit?" More than one means it has no owner.
- **Cure:** give it one home, preferably data (a table, tokens, a schema). Everything else is derived from it, by generation or by asking it at runtime. A test diffs any copy that can't be derived.
- **Cases:** role checks, tests hand-writing access rules, raw colours, per-route guards, per-write cache refreshes, hand-kept registries, "keep in sync" comments, per-page copies of a global rule, special-case exemptions, DB constraints the UI doesn't know, mismatched limits across layers.

### 2. A state machine nobody wrote down
A process moves through phases (signing in, saving, refreshing, updating, clocked in), but the phase lives in a scatter of booleans, status strings, timers and cache drops. Combinations that should be impossible happen, and nobody can list the possible states.
- **Ask:** "Can I list every state this thing can be in, and every move between them?" If not, it is implicit.
- **Cure:** one explicit state type per flow, an exhaustive switch with no default, and a model (statechart or TLA+) when two actors touch it.
- **Cases:** implicit state machines (blank redraws, update notice only after reload, "Loading..." over saved data), waiting on the server before showing a tap, errors that lie (an expired session is a state, not a crash).

### 3. Types wider than the domain
The type allows values the real world never has (`UNKNOWN`, a nullable that's "never null", a 0 the database forbids, any age up to 150). Since bad values can exist, every layer re-checks them its own way, or not at all.
- **Ask:** "Can I build a value of this type that is wrong?" If yes, someone will.
- **Cure:** parse once at the boundary into a type that only holds legal values; inside, trust the type. Make illegal states unrepresentable.
- **Cases:** catch-all enum values, DB constraints the UI doesn't know, mismatched limits, branchless users treated ad hoc.

### 4. Hidden inputs
Code depends on something it doesn't take as an argument: the current user's token, the server's timezone, the stock being 50, the page being visible. It works until that ambient thing changes under it.
- **Ask:** "What does this read that isn't in its signature?"
- **Cure:** pass it in, or attach it to the data it belongs to (a queued item carries its owner; a test reads the stock it asserts on).
- **Cases:** global auth state in background jobs, hardcoded environment facts, tests that assume data, fetching what the user may not see.

### 5. Data shaped for storage, read as if shaped for the screen
The API mirrors the tables, so each screen stitches its view from many calls, and the gap is papered over with caches, spinners and skeletons.
- **Ask:** "How many round trips and statements does one user action cost?" The answer should be about one.
- **Cure:** shape data for its reader: one request per action that returns what the next screen shows; fix the query and the data layout before adding a cache. Caching is the last resort, not the first.
- **Cases:** request waterfalls, caching to hide slow shapes, reactive-proxy copies on big days, whole rows loaded to read two fields.

### 6. A rule nothing executes
The rule exists only as prose: a comment ("must never X"), a doc, a "keep in sync" note, a reviewer's memory, a check that runs only in CI after the push. Prose drifts silently; code fails loudly.
- **Ask:** "If someone broke this rule today, what would turn red?" Nothing means it is a wish, not a rule.
- **Cure:** encode it, in this order: architecture that makes the mistake impossible, then a type, then a lint whose error names the fix, then a test. Delete the prose once something enforces it. Run every check before the push, not only in CI.
- **Cases:** comments stating rules, "keep in sync" comments, explainer text in the UI, checks that live only in CI, secrets kept safe only by care.

### 7. Only adding is cheap
Nothing ever gets deleted: fallbacks "just in case", old APIs beside new ones, files that grow past what anyone (or any agent) reads in one go, labels from finished audits. The codebase grows by accretion, and every reader pays.
- **Ask:** "What would break if I deleted this?" If you can't answer, find out; if the answer is nothing, delete it.
- **Cure:** subtract before you add; migrate callers and delete the old path in the same change; caps that can only shrink (file size, comment count) so the ratchet only turns one way.
- **Cases:** fallbacks and compatibility layers, giant files, stale comment labels, big-bang refactors (the opposite failure: changing everything at once instead of one verifiable step at a time).

### 8. A concept with no name
The code passes the parts of a thing instead of the thing: a date range as two strings, a branch day as branch id plus date, a caller as id + roles + branch. Each call site re-checks the parts its own way.
- Test: "Which values always travel together, and what would I call the group?"
- Cure: name the type; parse into it once at the boundary.
- Catch it: the `LongParameterList` suppression count only shrinks (company_app: 30 suppressions, the largest class); a lint on ad-hoc date parsing (18 parse sites).

### Concurrency: name the invariant
Not its own root, but it hides inside 2 and 4: when two actors race, the bug is almost always that nobody wrote down what must stay true. Write the invariant, then lock or order for exactly that; never wait on time.
- **Cases:** over-strict isolation (SERIALIZABLE race), tests that act before the app settles, mismatched timeouts.

## Cases

The specific smells we hit, grouped by where they showed up. Each points back to its root above.

## One fact, many copies

### Role checks scattered as `if role == X`
- Seen: server handlers and screens each decided who may do what. Screens drifted from the server: Practitioners saw Restock/Fix count buttons the server refused. Every new role meant a hunt through ~80 files.
- Instead: one permissions table (role -> rights, as data). Server enforces it; screens get the rights list from the server or a generated file. Role names appear only in the table.
- Catch it: role-names lint (role names outside the table fail); per-role x per-route status test; test that fails on a screen check the server lacks.

### Tests that hand-write the access rules
- Seen: ~300 test calls inserted raw access rows across 86 files, a second copy of the rules. Changing the roles model broke 76 tests that tested shapes the model couldn't represent.
- Instead: tests set up users through the same policy API the app uses (fixture builders), never by writing the tables underneath.
- Catch it: lint banning direct inserts into access tables from tests; a codemod (`grants-to-facts.py`) to move old ones.

### Raw colours and sizes in components
- Seen: dozens of raw hex colours and px sizes; links blue on one page, plain on another; grey text unreadable in places.
- Instead: design tokens (colour, space, type, radius) with light/dark values; components use only tokens.
- Catch it: design lint fails on a raw colour or px value outside the tokens file; contrast check on token pairs.

### Each route guards itself its own way
- Seen: access checks written inside handler bodies, each a bit different; some routes had none.
- Instead: the gate is declared with the route; one place lists every route's gate.
- Catch it: pinned `route-access.txt`; build fails on a route without a gate or when the pin changes unreviewed.

### Each write refreshes its own list of caches
- Seen: saves forgot to refresh some lists, so screens showed stale data; a fix in one save never reached the others.
- Instead: one table mapping write -> caches/views it invalidates.
- Catch it: a test over the table (every write has an entry).

### Hand-kept registries that miss new things
- Seen: `visit_booking` was audited but missing from `AuditLogTableRegistry`, so it never showed in the Audit Log; `pg_dump` skipped the new `telemetry_event` table, so restores lacked it.
- Instead: derive the list (from the schema, annotations, or migrations) instead of typing it.
- Catch it: test that compares the registry/backup list with the real table list.

### "Keep in sync with X" comments
- Seen: `format.ts` "Keep in sync with CONTEXT.md": 21 of 45 words had drifted.
- Instead: generate one from the other, or a test that diffs them.
- Catch it: the diff test; grep for "keep in sync" in review.

### Per-page copies of a global rule
- Seen: the "you have no branch" notice was on 5 pages only, so a branchless newcomer was confused elsewhere (fe4959a7).
- Instead: global states render in the shell/layout once.
- Catch it: a test that visits every route as that user.

## Values and types

### Catch-all enum values (`UNKNOWN`, `OTHER`)
- Seen: `sessionType UNKNOWN` let bad input be stored and spread; later code had to handle a state that should never exist.
- Instead: parse at the boundary and reject; make illegal states unrepresentable.
- Catch it: test that the value can't be stored; exhaustive `when`/switch with no `else`.

### Implicit state machines
- Seen: flags + status strings + timers tracking a phase (clock-in, refresh, update notice, outbox). Gave blank redraws (#/today blank 8/8 after a cache `forget()`), an update notice that showed only after a reload (725f6d39), "Loading..." over saved data.
- Instead: one explicit state type per flow (e.g. saved / updating / fresh / couldn't update); model it (TLA+/statechart) when it's concurrent.
- Catch it: find-state-machines sweep; exhaustive switch; film/screenshot test for blank frames.

### Hardcoded environment facts
- Seen: timezone hardcoded to `Asia/Manila` in an opt-chat PR; tests assuming stock is exactly 50.
- Instead: read the real value (config, the data itself).
- Catch it: run tests in another timezone; tests read state instead of assuming it.

### DB constraints the UI doesn't know about
- Seen: `CHECK amount > 0` vs a 0.00 session line made remittance add-line return 400 (afe55e18).
- Instead: one validation rule shared by UI, API and DB, or the UI derives limits from the API's schema.
- Catch it: test the edge values (0, empty, max) through the API.

### Mismatched limits across layers
- Seen: age 0-120 on server vs 150 in ClientForm; DB pool waits 30s while the phone gives up at 6-20s; proxy idle timeout 3600s while phone connections died at 135-180s (sign-out stalls).
- Instead: each limit defined once, others derived; timeouts ordered client < proxy < server deliberately.
- Catch it: a test or config check that compares the layers.

## Data flow and performance

### Request waterfalls and chatty screens
- Seen: sign-in + Today took 15 API calls; sequential awaits in RemittanceDetail, capabilities, data.ts; Finance 8 calls.
- Instead: one request per screen/action where possible (save returns the updated Today); independent calls in parallel.
- Catch it: e2e that counts requests per flow; statement count per request on the server (24 -> 15 on SaveSession).

### Waiting on the server before showing a tap
- Seen: clock-in "way too sluggish", saves that appeared only after the round trip.
- Instead: optimistic update with a visible pending/failed state.
- Catch it: e2e with the server held 2s asserts the UI changes at once.

### Caching to hide slow data shapes
- Seen: user: "caching is cope". Copies of rows through reactive proxies cost ~725ms on a 300-session day.
- Instead: fix the data shape and the query first (indexes, fewer statements, plain data); cache last.
- Catch it: load test on a scaled copy (x10/x100/x1000) with before/after tables.

### Fetching what the user may not see
- Seen: branchless users fetched the client directory and got 403s on every page.
- Instead: the client knows the user's rights and skips calls it can't make.
- Catch it: e2e that fails on any 4xx during normal use per role.

### Over-strict transaction isolation for convenience
- Seen: SERIALIZABLE on remittance caused a ~1/7 race failure; READ COMMITTED with the right row lock fixed it.
- Instead: name the invariant and lock for it.
- Catch it: concurrent test that runs the race many times.

## Errors, logs, observability

### Errors that lie about what happened
- Seen: a normal sign-out (401) was reported as "Script error" and paged the user.
- Instead: expected states (expired session, offline) are not errors; labels say what happened.
- Catch it: test that sign-out/expiry sends no alert.

### Global mutable auth state in background jobs
- Seen: a telemetry batch rejected with 401 was resent under the next user's token.
- Instead: each queued item carries its own owner; drop or re-attribute explicitly.
- Catch it: test: user A's batch never goes out as user B.

### PII flowing into logs and reports unredacted
- Seen: telemetry and feedback text could carry names/phones into agent reports.
- Instead: redact at ingestion; treat user text as data, fenced, never instructions.
- Catch it: test with planted names/phones that must not appear in output.

## Comments and code shape

### Comments that state rules the code doesn't enforce
- Seen: 263 comments like "must never X" or "Audit H1" labels; some were false, most unchecked.
- Instead: turn each into a test/lint/type, or delete it when a test already covers it. Comments explain why, not rules.
- Catch it: `tools/quality/comments.py --constraints` with a shrinking baseline.

### Giant files
- Seen: 9 files over 1000 lines; agents read them partly and missed things.
- Instead: split by responsibility; deep modules with small interfaces.
- Catch it: `check-file-size.sh` (1000-line cap, allow list that may only shrink).

### Fallbacks and compatibility layers nobody needs
- Seen: user: "We dont need the fallback"; old APIs kept alive beside new ones.
- Instead: migrate callers and delete the old path in the same wave.
- Catch it: dead-code check in CI.

### Special-case exemptions
- Seen: a product-sales exemption to the clock-in rule (reverted 0a7c1ca7); helper roles leaking into normal branches.
- Instead: express the rule in the table with a named right, not an `if` at one call site.
- Catch it: same as role checks: no role/feature names outside the table.

### Explainer text instead of clear UI
- Seen: subtitles and hints piling up on screens.
- Instead: cut it; fix the label or layout.
- Catch it: cut-explainers lint.

## Tests and process

### Tests that act before the app has settled
- Seen: concerns e2e tapped while the dialog's save was in flight: 1/5 flaky (fixed d1042164 by waiting for the row).
- Instead: wait on user-visible results, never on time.
- Catch it: rerun new e2e 5x; run with the server delayed.

### Big-bang refactors
- Seen: roles table + 249 fixture moves in one unit broke ~118 tests and exhausted a subagent's context; a full layout redo shipped and was reverted (dec34026).
- Instead: one refactor at a time, each green and live before the next; visible change shown before/after first.
- Catch it: push.sh gate per unit; before/after shots.

### Checks that live only in CI
- Seen: detekt and lint failures found minutes after push.
- Instead: the same checks in the pre-push script.
- Catch it: push.sh runs them.

### Secrets in chat, config or code
- Seen: Coolify API tokens pasted into chat had to be revoked.
- Instead: secrets only in the secret store; rotate anything that leaked.
- Catch it: gitleaks in CI.

## More cases (company_app SmellAudit, Nov 8 2026, measured at dec34026)

- The client re-derives the server's decisions from raw status strings (155 comparisons; session rules written twice). Roots 1, 5. Instead: the server sends affordances (can_edit, can_void), or generate the client copy from the server code.
- A route's contract written twice (handler + API-doc annotations, 27% of route-file lines). Root 1. Instead: derive one from the other.
- Two vocabularies for one error. Root 1. Instead: one error enum, mapped once.
- N booleans for one dialog. Root 2. Instead: one "which dialog is open" value per page.
- Global singletons as the architecture (270 objects, 15 mutable). Root 4. Instead: pass dependencies; mutable state gets one owner.
- Storage keys with many owners (server data kept in 6 places in the web). Roots 1, 4. Instead: one store module owns every key.
- Test setup copied per file (one app-builder helper in 49 files). Root 1. Instead: one fixture; a copy-paste ratchet (`dupes.py` baseline).
- Code kept for wiped data ("legacy" rows after a prod reset). Root 7. Instead: delete it with the data.
- A pattern marked Done that still happens (hand-computed 04:00 day boundary). Root 6. Instead: a Done row needs a check that fails if it recurs.
- A test that pins a known gap. Root 6. Instead: fine short-term, but queue the fix and flip the test.
- Magic sentinels ("outsider" = 999). Root 3. Instead: a named variant.
- Comments pointing at deleted code. Root 7. Instead: a comment-reference check.
- SQL text in server code (`TransactionManager.exec` with a UNION, role names spliced into the string). Roots 3, 6. Instead: Exposed's typed tables and joins; `check-raw-sql.sh` fails on `exec(` outside a short reasoned list.
- Making a red test pass by changing what it expects (raising a statement ceiling, dropping a role from a test's list) with no reason given. Root 6. Instead: change an expectation only when it is wrong, and name it in the commit.
- Changing rules, storage and test fixtures in one unit. Root 7. Instead: pin the answers first, move the rules over the old storage, then move the storage.
