# Where pathfinder's ideas came from, and where they went

A ledger of every idea pathfinder borrowed or was taught: its origin, the commit that brought it in, and its fate today. Read it before trimming SKILL.md (a cut rule needs a row here: the commit-msg hook refuses a SKILL.md cut without this file staged), and when asking "did we ever consider X?" or "what did we drop?".

Columns: **idea** | **origin** (field or author with URL, an owner ruling, or a run file under `~/Work/tries/`) | **entered** (commit or date) | **status** (`step N`, `catalogue (<file>)`, `not adopted: why`, `cut <commit> -> <new home or dropped>`) | **guards** (the failure or recorded case it answers). "my inference" marks an origin nobody researched. Built 2026-11-19 from SKILL.md and references, `git log -p -- own/pathfinder` (35 commits), and the run files named below.

## In the skill

| idea | origin | entered | status | guards |
|---|---|---|---|---|
| premature travel: buy a map before spending on a direction | my inference (owner's "lost traveller" framing) | a8cf560 2026-11-15 | step intro | spending research, code or helpers before knowing the direction leads to the real problem |
| gate: pathfind only if not a lookup/run question and two rival readings imply different actions | company-app history + scout (commit msg) | 5aea826 | step 0 | running the whole skill on a lookup |
| scale rigour to the cost of being wrong; doubt words ("idk", "maybe") force steps 2–3 | my inference; owner doubt words | 5aea826, c0e451a | step 0 | a scout briefed on an unconfirmed reading anchors every later step |
| route smaller problems to the owning skill | pstack `/poteto-mode` router (`vendor/pstack`); owner 2026-11-18 "just use pathfinder for everything. like poteto-mode" | 7840b8f | step 0 | own/ skills nobody reaches |
| no fix before prior art | owner 2026-11-16 "should have researched online, jumped the gun" | 98cdf45 | step 0 | an early "likely fix" anchors owner, scouts and lead |
| goal audit: fresh, complete, an end, checkable; failing goal is provisional | owner's north-star framing (2026-11-15) | e4bc95a, 5aea826 | step 1 | a stale or means-as-goal target steering the run |
| stop rule: owner decides money, irreversible acts, their standard, what only they know; ends-or-means test | owner "stop asking permission…doesn't cost me anything" (D-16) and the ask-only list | e4bc95a, 3d2ed77 | step 1 | asking the owner what is the lead's, or deciding what is theirs |
| ask as "if you answer X, I do Y" with one recommendation | owner.md Questions (questions the owner could not parse) | 5aea826, c1c482d | step 1 | menus and unanswerable questions |
| resources (owner's inventory) and standing rules with re-checked facts | my inference | 5aea826 | step 1 | a direction needing something the owner never offered; a rule outliving its fact |
| measured right needs a recorded case: the instrument is shown catching a named real case (an id) of the targeted failure and passing a real clean one; aggregate agreement is not evidence | 2e8efefe blind check 2026-11-19 (`~/Work/tries/pathfinder-restore/report.md`, loophole 1); criterion validity, MSA/Gage R&R | this commit (after 28b13e6) | step 1 | "targeted failure" widened to a category so any aggregate counts (EXP-039's .975 passed without showing B2 caught the failure) |
| a declared blind spot goes into the result's claim ("says nothing about X") and is never the motivating failure; if it is, validate first | 2e8efefe blind check 2026-11-19 (`report.md`, loophole 2) | this commit (after 28b13e6) | step 1 | "name the blind spot out of scope" used to skip validation (009 could have dropped 323:11 and still scored the job) |
| routed one-run measurements still pass measured right | 2e8efefe blind check 2026-11-19 (`report.md`, routing gap: step 0 routes a job-009 kind question before step 1) | this commit (after 28b13e6) | step 0 (a few words); the gate itself lives at `litmt job open` in `~/Work/literary-mt` | a concrete A/B question routed away with no instrument check |
| idea climb before first spend: goal number, size, real cases, cheaper route | `own/climb`; owner 2026-11-19 "climb step needs to happen earlier. before any spend" | d6f863d | step 1 | crystallize ran field-map before any climb (`~/Work/tries/crystallize/pathfinder.md` §Idea climb) |
| complaint verbatim; read back requirement-like sentences | owner.md Readbacks | a8cf560, 5aea826 | step 2 | acting on a misread requirement |
| sort solution words: taste is spec, a mechanism is a clue to an outcome | my inference | 5aea826 | step 2 | building the owner's named means instead of its outcome |
| re-derive facts and numbers (vouching) | my inference; "vouching skipped 3×" (2026-11-16) | 5aea826 | step 2 | repeating an unchecked number |
| check each earlier fix runs (installed, enabled, on the real path) | my inference | 7bb833c | step 2 | a fix that exists but never runs |
| capability prior art via `environment-inventory` | own skill | 641a07f, d09727a | step 2 | designing what the environment already has |
| concrete failure -> `eliminate-the-class`; guessed fact -> `make-it-visible` | own skills | 7840b8f | step 2 | patching one case; guessing behaviour |
| shape = problem minus domain nouns; 2–3 rival readings, not fixes | first version my inference; sharpened by owner catch 2026-11-18 ("our analogy is missing a fundamental idea…key ideas from abstract thinking", after medallion and triage were "never brought up during pathfinding") | a8cf560, c0e451a, 6ae7145 (K-13) | step 3 | first reading of a feeling taken as the problem; medallion/triage miss 2026-11-18 |
| split the chosen shape into sub-problems, each through steps 4–6 | owner catch 2026-11-18 (K-13, R1–R5) | 6ae7145 | step 3 | the most visible sub-problem hiding the rest (medallion = sourcing, triage = deciding) |
| shape with one concrete instance (a scene) | owner.md Scenes ("recognises a scene faster than a definition") | 1c2ca25 | step 3 | owner asked to judge abstractions |
| independent blind check of the shapes | my inference | 5aea826 | step 3 | the lead grading its own reading |
| fields table: research, not recall; source URL or `my inference`; ≥5 rows from ≥3 families; keep dead rows | overview pathfind 2026-11-16 | a8cf560, 1c2ca25 | step 4 (`check_pathfind.py --step 4`) | analogies from memory with invented citations |
| keep the field's named concept; adopt its steps, not its label | owner catch 2026-11-18 (K-14/K-15) | 6ae7145 | step 4 `concept` column, step 5 | copying a label (a screen, a word) without the mechanism |
| `holds here?` per mechanism; dead when its condition fails | my inference | a8cf560 | step 5 | a mechanism whose condition is absent here |
| first principle by asking "why does that matter?"; tests watcher, falsifier, goal | my inference; watcher test from the "essentially blind" complaints | a8cf560 | step 5 | a better window that still needs a human watching |
| directions differ in mechanism, not parameters | pathfinder-spaces field map (morphology, C-K, Keeney): `~/Work/tries/pathfinder-spaces/fields.md` | d22fd9f | step 6 | washer (only owner-named brands searched); 009 (one new design tested); a narrow pool hides the winner |
| bar written before scoring: criteria, pass marks, mandatory ones, kill signs | NASA https://www.nasa.gov/reference/6-8-decision-analysis/ ; Keeney value-focused thinking https://scholars.duke.edu/publication/780188 (unaided deciders omit ~half their objectives: https://scheller.gatech.edu/directory/research/marketing/bond/pdf/bond_carlson_keeney-man-sci-2008.pdf); Pugh PuCC https://dspace.mit.edu/server/api/core/bitstreams/c8c677c6-6346-4b90-8a58-65bf1c3840f8/content | a8cf560 (kill signs), d22fd9f (bar) | step 6 (`--step 6` checks bar above first option) | a bar written after scores bends to the favourite |
| shared kill sign: the problem no longer happens today | my inference | 5aea826 | step 6 | solving a problem already gone |
| `status quo` option | OM-096 review 991c4ca6 | 55778d2 | step 6 (checker) | a new build that beats nothing |
| prior art is outside sources by URL; a nonexistence claim states query and scope | owner 2026-11-16 (research online first) | 7bb833c, 5aea826 | step 6 | "nothing exists" from memory or local code |
| all directions dead -> back to step 3; the dead-end map is a result | my inference | e4bc95a | step 6 | forcing a direction that failed its scout |
| research brief asks for every finding, not a "top 5" | my inference | a8cf560 | step 7 | the design-changing finding dropped by a cap |
| research budget cap and no-answer exit (in `field-map`) | retrospective 2026-11-18 C3 (research with no stop rule) | a845c0c | step 7 -> field-map | unstopped research burning quota |
| design.md sections (problem, field, principle, components, dead ends, decisions, cost, constraints, stages, sources, visibility) | my inference | a8cf560, 22de06e | step 8 -> references/design.md | a design missing a section the reviewer needs |
| accepted constraints carry their removal test, linked to its result | OM-096; review 8dc933ff | 55778d2, 9fc14ed | references/design.md §8 | a constraint only read about, treated as tested |
| overturn check on real positive and negative cases; one adjudicated real miss vetoes | FDA diagnostic-test guidance (independent reference standard, intended-use population) https://www.fda.gov/regulatory-information/search-fda-guidance-documents/statistical-guidance-reporting-results-studies-evaluating-diagnostic-tests-guidance-industry-and-fda ; spectrum bias https://pubmed.ncbi.nlm.nih.gov/10493205/ | d22fd9f | step 8 (`## Overturn`, checker) | 012/013: GLM caught 12/12 seeded flips yet inverted the real 323:11 |
| loop back to the step whose assumption broke; keep the original bar and result | Dorst & Cross co-evolution https://chunk.cc.gatech.edu/AY2018/cs8803cc_spring/research_papers/Dorst_Cross2001.pdf ; Hatchuel & Weil C-K https://designsociety.org/download-publication/24204/a | d22fd9f | Loop back | 012->013 retried a model instead of reopening the "whose head" assumption |
| approve inside the stop rule with a note; else send open decisions and keep working | owner D-16 | e4bc95a | step 8 | waiting on the owner for the lead's decisions |
| run file on disk, a section per step; a missing section is a failed step | skill-family review fa6f0a99 (K-21) | 1c2ca25, 9a91953 | Run file, step 9 | steps lost on compaction or claimed without evidence |
| independent checks run blind; other helper briefs name the run file and the step's skill | my inference; later support: outside check beats self-check https://arxiv.org/html/2611.01386v1 | 5aea826, 90598cc | Helpers | a helper redoing framing; the lead grading itself |
| review the run with `retrospective` (meant vs done, owner corrections) | own skill | 5aea826, 6cb58ad | step 9 | the same miss repeating across runs |
| checker enforces structure (Options bar + status quo, Overturn, `Loose ends:` at every exit) | pathfinder-cap run `~/Work/tries/pathfinder-cap/pathfinder.md` (option D) | e98968b | scripts/check_pathfind.py | rules lost when prose is trimmed |
| SKILL.md capped at 1,500 words; detail disclosed to references one level deep | Anthropic skill best practices (body short, references one level deep) https://docs.claude.com/en/docs/agents-and-tools/agent-skills/best-practices ; owner 2026-11-18 approved the <1,500w proposal ("on 2, keep private, sure, sure but state rationale, yes"); kept 2026-11-19 (pathfinder-cap: 2,000w buys ~4 edits, then the same cuts) | 22de06e | SKILL.md size | a skill too long to be followed |
| every SKILL.md cut names its home in a `Cuts:` line | pathfinder-cap (option E) | e98968b | .githooks/commit-msg | d22fd9f's silent drops |
| this ledger, required with any pathfinder SKILL.md cut | requirements traceability matrix https://en.wikipedia.org/wiki/Traceability_matrix ; run `~/Work/tries/pathfinder-sources/pathfinder.md` (O2) | 2026-11-19 (this file's commit) | references/sources.md + .githooks/commit-msg | a cut rule with no recorded home; ideas whose origin lives only in chat |
| deepen, not enlarge: four questions (top professional, rawest material, methods, outside check) | owner's /better text (2026-11-16) | 50a846b | gate route -> references/deepen.md | shallow work answered with more of the same |
| worked example: write-audit-publish, jidoka, flight recorder | lakeFS https://lakefs.io/blog/data-engineering-patterns-write-audit-publish/ | ce11147 | references/example.md | a step read in the abstract and misapplied |

## Cut

| idea | origin | entered | status | guards |
|---|---|---|---|---|
| every exit (routed or early) runs `loose-ends` and records it | `own/loose-ends` | 7840b8f | cut d22fd9f -> restored e98968b (Run file paragraph; checker requires `Loose ends:`) | helpers, files and promises left open after an early exit |
| inputs that act on the system add injection, cost and data-loss risk | my inference | 5aea826 (step 6 kill signs) | cut d22fd9f -> restored e98968b in references/design.md §4 Components | an agent-read input with no bound |
| a long build stage first runs the full `climb` | `own/climb` | 7840b8f, d6f863d | cut d22fd9f -> restored e98968b (step 8; also design.md §9) | tuning series that improve their own metric, not the goal |
| `decompose-skill` when the problem lives in skills | own skill | 7840b8f | cut d22fd9f -> gate route list (step 0) | a skill missing the same step again |
| design's Visibility section from `make-it-visible` in step 8 | own skill | 7840b8f | cut d22fd9f -> references/design.md §11 | a build nobody can inspect |
| "analogies, mechanisms and sources are your job, not the user's" | my inference | a8cf560 | cut d22fd9f -> dropped (field-map owns the job) | owner supplying the analogies |
| case "unstopped research wasted ~$6.5" | retrospective 2026-11-18 | a845c0c | cut d22fd9f -> dropped (the rule stays in step 7/field-map) | — |
| owner catch is the strongest signal; log it, compare with past catches, dig unprompted | owner (CATCH log, 2026-11-16) | bf5ede6 | cut ce11147 -> description trigger "the user points out something your last output missed"; the log/compare step dropped | the owner as the only detector |
| lead correction of subagent output is a signal; second same-cause correction opens a pathfind | deepseek-arch review RV, F-059 | c74f6d6 | cut ce11147 -> dropped; covered by gate route "same kind of failure needs its second fix" -> eliminate-the-class | the same brief defect corrected by hand repeatedly |
| gate signal list; a signal that fires falsely twice is sharpened or retired | company-app history | 5aea826, 5ca1b4c, 1c2ca25 | cut ce11147 -> description triggers; false-fire retirement dropped | triggers that fire wrongly forever |
| never relay a risk as "to watch": gate-check it first | my inference | 5ca1b4c | cut ce11147 -> description trigger "a report you pass on names a risk with no plan" | risks relayed with no design |
| correction given twice goes into a mechanism, not notes | owner corrections | 5aea826 | cut ce11147 -> description trigger "same kind of failure needs its second fix" (eliminate-the-class) | notes that never change behaviour |
| owner.md: turnover (answer every owner message first), reports (no attribution without a message id; fix every sibling artefact) | owner corrections about the lead's messages | 5aea826, c1c482d | cut ce11147 -> dropped (questions/readbacks/scenes folded into steps 1–3) | owner questions waiting behind the lead's thread |
| goal audit "measured right?" (who produces the data, outside number, known cases) | my inference; restored by run `~/Work/tries/pathfinder-restore/pathfinder.md` (MSA/Gage R&R, criterion validity) | c1c482d | cut ce11147 -> restored d6b58d0 step 1; loopholes (category-wide "targeted failure", blind spot as a skip) closed by the recorded-case and blind-spot rows above | a measure nobody tested; job 009 spent 680 calls scored by judges that flagged the real 323:11 error 0/8 |
| while the reading is open, only a mapping probe may scout | my inference | c0e451a | cut ce11147 -> dropped (doubt -> steps 2–3 stays in step 0) | travel on an unconfirmed reading |
| an analogy is the shape's reference, not a fix | my inference | 1c2ca25 | cut ce11147 -> dropped | an analogy read as the direction to build |
| step 4 (who has this shape) and step 6 (was this direction tried) are different questions; one scout cannot answer both | overview pathfind 2026-11-16 | 1c2ca25 | cut ce11147 -> dropped; covered by steps 4 and 6 being separate steps with separate done-when | one scout doing both and answering neither |
| options carry `from`, `writes`, `removes`, plus an underived row | OM-096, review 991c4ca6 | 55778d2 | cut ce11147 -> status quo row only | options that are copies of one path |
| reviewer prints the file each option would not create; pastes each kept constraint's removal test | review 991c4ca6 | 55778d2 | cut ce11147 -> dropped (design.md §8 links test results, 9fc14ed) | options and constraints nobody can distinguish |
| each component passes the watcher test; a per-case fix is labelled a stopgap | my inference | 5aea826 | cut ce11147 -> dropped; covered by eliminate-the-class (names class fixes) | a patch passed off as the fix |
| step 9 review ships its skill diff in the same commit; a class seen twice must change a sentence | my inference | 5aea826 | cut ce11147 -> step 9 "a finding on this skill is a proposed edit" | lessons recorded and never applied |
| a capped search supports only "not in the first N" | my inference | 5aea826 | cut ce11147 -> step 6 "states the query and scope"; covered by step 6 query+scope | "nothing exists" from a capped search |
| research briefs: files are the deliverable, report gives paths and counts; ask for dead ends, contradictions, open questions | my inference | c1c482d | cut ce11147 -> dropped (step 7 keeps "every finding") | findings lost in a chat summary |
| field families list; search with each field's own term (triage, write-audit-publish, andon) | a8cf560; owner catch 2026-11-18 | a8cf560, ce11147 | cut 7840b8f -> field-map | near-field-only analogies |
| /better owner text verbatim | owner 2026-11-16 | 50a846b | cut ce11147 -> references/deepen.md (rewritten; owner retired /better 2026-11-18 "fuck better, i dont use it", 99df43c) | — |
| rules register (kit/rules.json one author) and per-rule cases K-01..K-27 | design-v2 (f049251), SL-2/3 (8741a9b) | f049251, 8741a9b | cut f58aca8 -> dropped (owner 2026-11-18: gates false-fired 3/3, "just keep the skills") | rule text drifting between copies |
| loop-back citations "(Dorst & Cross; C-K)" and case "(012→013 reopened the claim)" in SKILL.md | d22fd9f | d22fd9f | cut d6b58d0 -> this file, Loop back row (origin and guards columns) | — |
| direction-pool cases "(washer: only owner-named brands; 009: one new design tested)" in step 6 | d22fd9f | d22fd9f | cut d6b58d0 -> this file, "directions differ in mechanism" row (guards) | — |
| bar citations "(NASA, Keeney, Pugh)" in step 6 | d22fd9f | d22fd9f | cut d6b58d0 -> this file, "bar written before scoring" row (origin) | — |
| overturn case "(012/013: GLM 12/12 seeded, inverted the real 323:11)" in step 8 | d22fd9f | d22fd9f | cut d6b58d0 -> this file, overturn row (guards) | — |
| intro "Input: a feeling ("I'm blind to what this does"); output: an approved design, not its build" | a8cf560 | a8cf560 | cut d6b58d0 -> description ("a feeling, complaint or wish ... into an approved design before any build") | — |
| "if those die too" (step 6) | e4bc95a | e4bc95a | reworded d6b58d0 -> "if those die" (same rule) | — |
| "so it survives compaction" (Run file) | 1c2ca25 | 1c2ca25 | cut after 28b13e6 (loopholes commit) -> this file, "run file on disk" row (guards: steps lost on compaction) | — |
| step 2 done-when "and proposes no solution of yours" | 5aea826 | 5aea826 | cut after 28b13e6 (loopholes commit) -> step 0 "No fix before prior art" (same rule, until step 6) | — |
| "a narrow pool hides the winner" (step 6) | d22fd9f | d22fd9f | cut after 28b13e6 (loopholes commit) -> this file, "directions differ in mechanism" row (guards) | — |
| "written after scores, it bends to the favourite" (step 6) | d22fd9f | d22fd9f | reworded after 28b13e6 (loopholes commit) -> "before any score"; the reason lives in the "bar written before scoring" row (guards) | — |
| step 8 done-when "every finding is accounted for" | 5aea826 | 5aea826 | cut after 28b13e6 (loopholes commit) -> references/design.md §10 Sources ("cite every finding ... or list it under Read, not used"), required by "every section" | — |
| step 9 "(a step with no run-file section failed)" | 9a91953 | 9a91953 | cut after 28b13e6 (loopholes commit) -> scripts/check_pathfind.py (default --step 9 requires every section; step 9's done-when runs it) | — |
| step 1 "name the blind spot out of scope" | d6b58d0 | d6b58d0 | replaced after 28b13e6 (loopholes commit) -> step 1 "a declared blind spot goes into the result's claim ... never the motivating failure" | skipping validation by relabelling |

## Catalogue

Entries live in [shapes.md](shapes.md) (step 4 starter; verify against a primary source before a design depends on one) or in `field-map`, not in a step.

| idea | origin | entered | status | guards |
|---|---|---|---|---|
| can't see what happened: game replay/desync, flight recorders, write-ahead log/event sourcing, tracing, patient chart | my inference | a8cf560 | catalogue (shapes.md) | — |
| can't tell if a change helped: A/B tests (Kohavi), clinical trials, regression suites, Shewhart control limits | my inference | a8cf560 | catalogue (shapes.md) | — |
| unchecked judgement calls: jidoka/andon, poka-yoke, audit sampling, inter-rater agreement | my inference; jidoka https://www.toyota-global.com/company/history_of_toyota/75years/text/entering_the_automotive_business/chapter1/section4/item4.html | a8cf560 | catalogue (shapes.md) | — |
| too slow or costly: value-stream mapping, Goldratt bottleneck, profilers, triage | my inference | a8cf560 | catalogue (shapes.md) | — |
| failures return: 5 Whys/Ishikawa, orthogonal defect classification, ASRS/checklists, type systems | my inference | a8cf560 | catalogue (shapes.md) | — |
| drift from goal: Goodhart (held-out checks), commander's intent, ADRs | my inference | a8cf560 | catalogue (shapes.md) | — |
| too much information: cataloguing, PRISMA, analysis of competing hypotheses, story bibles | my inference | a8cf560 | catalogue (shapes.md) | — |
| one non-expert sees a whole operation: hospital command centre, mission control, EEMUA 191 alarms, dark cockpit, expediter screen, daily production report, ED board, status page, watermelon warning | overview pathfind 2026-11-16 | 1c2ca25 | catalogue (shapes.md) | — |
| lost: reconnaissance, bandits, differential diagnosis, iterative deepening | my inference | a8cf560 | catalogue (shapes.md) | — |
| medallion layers (raw -> checked -> published) | Databricks https://docs.databricks.com/aws/en/lakehouse/medallion ; owner catch 2026-11-18 | 2026-11-18 | catalogue (field-map); its lesson became K-13 (step 3) | sourcing sub-problem hidden by the visible one |
| triage (urgency levels, re-triage while waiting) | Manchester Triage https://en.wikipedia.org/wiki/Manchester_Triage_System ; owner catch 2026-11-18 | 2026-11-18 | catalogue (field-map); lesson in K-13 | deciding sub-problem hidden |

## Not adopted

| idea | origin | entered | status | guards |
|---|---|---|---|---|
| Double Diamond (diverge/converge twice) | Design Council https://designcouncil.org.uk/our-resources/framework-for-innovation | 2026-11-19 pathfinder-spaces | not adopted: repeats opening and closing but fixes no criteria before choosing and no outside check (fields.md §Boundary); its "revise the problem" move is covered by Loop back | — |
| general morphological analysis (Zwicky lineage, Ritchey) | https://swemorph.com/pdf/gma-overview.pdf | 2026-11-19 pathfinder-spaces | not adopted: widens generation, which "differ in mechanism" covers in one line; a full field matrix is too heavy for a 1,500w skill | — |
| TRIZ contradiction matrix / ARIZ | https://triz.org/triz ; LLM study, no consistent gain https://www.cambridge.org/core/journals/proceedings-of-the-design-society/article/evaluating-triz-with-and-without-llm-support-an-experimental-study-on-engineering-problemsolving/09B3955101E1013E73E8EB6C528DAE56 | 2026-11-19 pathfinder-spaces | not adopted: inventive-engineering tool for parameter conflicts; no recorded case needed it | — |
| Simon: satisficing, aspiration levels | https://arl.human.cornell.edu/linked%20docs/Simon_Sciences_of_the_Artificial.pdf | 2026-11-19 pathfinder-spaces | not adopted: see Open | — |
| Toyota set-based concurrent engineering | https://gapimprove.org/_files/ugd/cd8b34_2d04bd540ca04019986c3ba54ae8631e.pdf?index=true | 2026-11-19 pathfinder-spaces | not adopted: see Open (009) | — |
| Cochrane: peer-reviewed search, duplicate independent screening | https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04 | 2026-11-19 pathfinder-spaces | not adopted: the outside-check role is covered by blind helpers (steps 3, 9); duplicate screening costs a second agent per search | — |
| NIST/SEMATECH design of experiments; fresh confirmation runs | https://www.itl.nist.gov/div898/handbook/pri/section4/pri46.htm | 2026-11-19 pathfinder-spaces | not adopted: confirmation overlaps the overturn check; experiment design belongs to the project, not the decision skill | — |
| KCS capture-in-workflow; CAPA "prove before release" (MDSAP); CBR retire by lost coverage (footprint deletion) | KCS https://library.serviceinnovation.org/KCS/KCS_v6/KCS_v6_Practices_Guide/030/030/040/030 ; MDSAP https://www.fda.gov/medical-devices/medical-device-single-audit-program-mdsap/mdsap-qms-p0009-nonconformity-and-corrective-action-procedure ; https://ijcai.org/Proceedings/95-1/Papers/050.pdf ; run `~/Work/tries/crystallize/` | 2026-11-19 crystallize | not adopted: parked with the whole self-improvement system; cheaper route = apply each lesson in the skill where it acts; reopen if a lesson is re-applied by hand twice | lessons lost between runs |
| agent memory loops (Reflexion, ExpeL, Voyager, Agent Workflow Memory) | https://arxiv.org/html/2303.11366 ; https://arxiv.org/html/2308.10144 ; https://voyager.minedojo.org/ ; https://arxiv.org/html/2409.07429 | 2026-11-19 crystallize | not adopted: parked with crystallize | — |
| pstack's 24 principle skills | `vendor/pstack`; owner 2026-11-17 "only if proven better" | 2026-11-17 skill-family stage 2 | not adopted: 7,055 vs our 716 tokens per turn; stage-2 replay INCONCLUSIVE (+1.26/1k, p≈.077); the gap found was firing, not content | per-turn load with no proven gain |
| Karpathy autoresearch `results.tsv` / nanochat `dev/LOG.md` | https://github.com/karpathy/autoresearch ; https://raw.githubusercontent.com/karpathy/nanochat/master/dev/LOG.md ; `~/Work/tries/methodology/options.md` (scout 4c204a70) | 2026-11-18 methodology | not adopted: closest prior art for literary-mt's research log, a project design, not a pathfinder step | — |
| widen the cap to 2,000 words; plain file pointers | `~/Work/tries/pathfinder-cap/pathfinder.md` options A, B | 2026-11-19 | not adopted: 2,000w buys ~4 edits then the same cuts; a plain pointer was skipped (climb in design.md missed) | silent rule loss on trim |
| ledger generated from git log; per-skill ledgers for all own/ skills | `~/Work/tries/pathfinder-sources/pathfinder.md` O3, O4 | 2026-11-19 | not adopted: git cannot see ideas that came from chat or research and never landed; per-skill ledgers wait until another skill loses a rule in a trim | — |

## Open

Ideas the history points at that no step carries yet. Each needs a real recorded failure before it earns a SKILL.md line (a rule names the failure it prevents).

- **Set-based design (Toyota SBCE)**: carry several designs to evidence before committing to one. Backed by a recorded failure: job 009 tested one new design (arm C); its tie killed the only candidate and the search with it. Step 6's "differ in mechanism" widens directions, but step 8 still converges on one design. 2026-11-19 (`~/Work/tries/pathfinder-restore/pathfinder.md`): 009's tie traced to the blind instrument (the judges, now step 1 "measured right"), not to testing one design: more arms scored by the same judges tie the same way. So 009 does not back this; it stays open with no recorded failure.
- **Satisficing / good-enough bar (Simon)**: write the level at which search stops, not only pass marks. No recorded failure backs it; the run-cost side is covered by the research cap (a845c0c).
- **Cheapest separating test (differential diagnosis; analysis of competing hypotheses)**: before scouting, pick the test that splits the rival readings fastest. Both sit in shapes.md only. No recorded failure backs it.
- **Pre-mortem (Klein, https://hbr.org/2007/09/performing-a-project-premortem)**: before approval, assume the design failed and list why. No recorded failure backs it; kill signs and the overturn check cover part of it.
