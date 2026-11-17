# The closed disposition set

<!-- kit:rules:begin id=dispositions -->
- **B-01** Every census line gets exactly one of these twelve values. The set is closed so that a line can never sit in "not sure": a value that cannot be derived is `UNKNOWN` and prints why. The lead's words, a report's own "done" and the queue's prose are never evidence.
  > case: kit/cases/B-01.md
<!-- kit:rules:end -->

| disposition | derived from (an artefact, read now) | closed by |
|---|---|---|
| `RUNNING` | the run has not ended and its session event is inside the project's max observed silence (printed; a quiet flag when above p99) | the run ending |
| `DIED` | the run has not ended, has no report, and its session is silent past the max observed silence | a stop record, or a queue line naming it |
| `FAILED` | the manifest says `state=failed` | — |
| `LANDED` | a commit named anywhere in the report resolves in a configured repo inside the run window **and** is attributable: it touches a path the report names, or its subject names an id the report names. A SHA quoted only as a position ("repo read-only at 7aea52c", "settle gate 0ac15d9") belongs to another run | — |
| `CONSUMED` | a positive act of use after the run ended: a later run's brief cites it by id, or cites one of its *outputs by a path that resolves to that file* (stage 1c); a commit subject names it or one of its output names; a decision/catch/task record names it; or a later *consumer* document cites the output by a resolving path, by a bare name that is unique in the corpus, or sits in the output's own directory. A bare name that resolves to a different file (its own run's `out.md`), or to nothing, is not use; a brief naming the file its own run writes is not use. A register that lists many run ids is an index and never consumes; a file existing is not use | — |
| `OPEN-FOLLOWUP` | a promise sentence ("not done", "remains", "needs", "next:", "pending", "waiting on", "not installed", "belongs", "open:", "TODO", "rerun", "not in", "unmeasured") names a path, command, record or document that is absent, unchanged since the run, or missing the named content; **or** the run wrote files and no later artefact names them ("use it or drop it"); **or** a queue line whose subject is this run still names work owed and no later run or commit carries it; **or** an open line's subject is this run or its output | the lead does it, or writes a closure record |
| `HELD` | a queue line with a hold word, or `requires:` naming a run/record/date that is not satisfied; or a hold whose subject is already terminal (moot, needs a closure) | the release condition becomes true |
| `AWAITING-OWNER` | an open `owner-wait` record | the owner's answer (a valid state with an age, never an absence) |
| `RELEASED-NOT-STARTED` | a hold whose release is satisfied and no run or commit since carries its action | the lead starts it, or re-holds it with a new release |
| `ABSORBED` | a closure record: `status: absorbed`, a `closes` link, and `into` resolving to a live line | the target line finishing |
| `DROPPED` | a closure record: `status: dropped` and a one-line `why` | — |
| `UNKNOWN` | an unreadable manifest/session, a running run with no session event, an unreadable item list, or a line with no derivable fact | printed with its reason; never silent |

## Naming is not use (the role rule)

A run is not consumed because a file mentions it. Registers, logs and censuses list run
ids by the hundred; reading one as use closes everything it lists, which is how open work
disappears. So every corpus file gets a **derived role**, never a filename exception list:

- `index` — it names at least `INDEX_MIN = 3` runs **and** at least `INDEX_RATIO = 20%` of
  the runs that existed when it was written. It lists runs; it never consumes one.
- `consumer` — everything else. Only consumers can consume.

Stage 1c adds the other half: a *citation* is use only when it names the file's real path.
`out.md` in a brief means that brief's own directory's `out.md` -- resolving it against the
document's directory (the run's cwd for a brief or report), an absolute path, or `~` must
land on the output, or the name must be the only file of that name in the index. Two runs
writing `findings.jsonl` make the bare name ambiguous, and a brief naming the file its own
run writes names the *new* output, not an older run's.

The 20% cut is measured, not chosen: over today's 1,200-file corpus the consumers name at
most 12% of the run population while the two registers (`queue.md` 117 ids / 55%,
`loose-ends/census.md` 59 / 29%) sit far above it. Both numbers are constants in
`census.py` and printed by `selftest.py --index-role`, which proves that a register
listing every id changes no disposition.

## basis

Every line carries the strength of its evidence:

- `derived` — a script read an artefact (manifest, session tail, git history, file, queue,
  record). Reproducible now.
- `decided` — a closure record says so (ABSORBED, DROPPED).
- `read` — a sentence was found and quoted, but whether it still matters is a reading. The
  line prints the quote and stays open with its age until a lead reads it. The settle gate
  offers `read` lines as one batch; an owner is never asked to read them.

A line that says `needs_closure: true` needs one of these records (the only way to close a
decision that no artefact can settle):

```json
{"id": "CLOSURE-001", "kind": "closure", "title": "methodology folded into the overview",
 "status": "absorbed", "into": "overview",
 "links": [{"type": "closes", "to": "methodology"}],
 "why": "the research plan is written inside the overview design (U-a)"}
```

`links[].to` names a line's id: a workdir name (`methodology`), a task id (`TASK-009`), or
a queue line (`queue:315`). `into` must itself be live, or the closure is printed as
broken. `status: dropped` uses `why` instead of `into`; nothing else is accepted.

## What a script cannot judge, and where it goes

1. **Whether a quoted next step still matters.** The pattern finds the sentence; the line
   prints it verbatim with its checked predicate and `basis: read`. It stays open.
2. **Whether a promise was met by a differently named artefact.** Only paths, commands,
   ids and document content are matched. A near-miss prints `needs_read`; nothing is
   fuzzy-closed, so the mismatch stays visible.
3. **Whether a death was intended.** No stop record and no queue line means `DIED` with
   "no stop record" in the line.
4. **Whether "consumed" means acted on.** A citation proves a later artefact names it, not
   that it was used. The text says exactly that. Id-only mentions are never enough: only a
   brief, a commit, a record or a consumer document that names an output counts.
5. **Whether a queue line's owed work belongs to the run it names.** The line must make the
   run its subject (the id in the opening, no later id between it and the marker) and no
   run or commit since may carry the action; otherwise the line is left to its own `hold`
   line, which the queue reader sees in full.
6. **Goal grouping.** Runs carry no goal id today; the census does not invent one.

## Reading the output

Oldest first. One line per run, line of inquiry, hold, task, promise, absent-path group,
page, item list, check and decision gap. `census.md` is rendered by the same script
(`generated <t>; do not edit`); `census.jsonl` is the contract every other reader uses.
The file's `as_of` is written by the script and every reader prints it.
