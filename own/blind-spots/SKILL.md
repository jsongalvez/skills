---
name: blind-spots
description: Loose ends and blind spots - every agent run, report, promise, hold and stalled investigation reaches a closed disposition, derived from manifests, git, files and CI, never from your memory. Fires when your turn is about to end while a finished run's report has no later brief, commit or record citing its output; when a promise, hold or run wave exists that no artifact settles; or when your draft has to say where something landed, what is running, or what was forgotten.
---
# blind-spots: close every loose end from artefacts

Use this when work has a state nobody knows: runs since some time, a promise made in a
report, a hold, a "did anything come out of it?", or a turn ending with reports nobody
read. A single lookup ("what is that id?") is not this skill.

The census is read-only and costs $0. It never edits a project, never calls a model, and
never takes the lead's or a report's word for a status: every line carries the artefact
that produced it. One script, one file; the page, the settle gate and you are readers.

0. **Gate.** Is there work whose state nobody knows? A run wave, a promise, a hold, a
   stalled investigation, a "where did that land". If the answer is one lookup, answer it;
   don't census.

1. **Scope.** Read the project's config (the `lookup:blind-spots-config` key: run the
   command `kit/lookups.json` gives for it; or pass `--config`): manifests dir, repos,
   queue, records, workdirs, pages, item lists, checks.
   Name the window in the report (`--at`/`--since` to replay). Derive state; never count
   events or spawns.

2. **Derive.** Run the census:

   ```
   # from the kit root, where this skill lives at own/blind-spots/
   python3 own/blind-spots/census.py --project <name>          # census.md
   python3 own/blind-spots/census.py --project <name> --json   # one line per item
   python3 own/blind-spots/census.py --manifests <dir>         # bare run history
   python3 own/blind-spots/census.py --project <name> --out X --reuse X   # serve X if it holds
   ```

   A page or a settle run passes `--reuse <stored result>`: the census prints that result
   instead of deriving it again only when every input key is equal (a file's size and
   mtime_ns, a directory's mtime, each repo's HEAD and branch, the sha256 of the census and
   of every check program) **and** the clock is before its `valid_until` -- the earliest
   instant a time rule (silence budget, window edge, release date, p99 flag) could change a
   line. `--json` carries both in its first `census-meta` line; `--out` writes them beside
   the result as `<out>.meta.json`. There is no timer and no TTL: a stored result is served
   only while the facts it was derived from are the same facts, so it can be old but never
   stale.

   Every line has a disposition from the closed set in `dispositions.md`, a basis
   (`derived` / `decided` / `read`), the evidence that produced it, and the file's `as_of`.
   A stored status that disagrees with the artefact is printed as a disagreement.

   <!-- kit:rules:begin id=at-time -->
   - **B-07** With `--at T` every input is read as it was at T, not as it is now. A path inside a configured repo counts only if the repo's history at T carries it (committed at or before T; an untracked copy only if its mtime <= T); plan docs, workdir artefacts, checks, route files and pages are read at that same instant, a tracked file's content from the commit at or before T; and a file written after T outside any repo history is reported as unknown at T and never read as present. Outside repos the mtime rule applies; without `--at` nothing is replayed.
     > case: kit/cases/B-07.md
   <!-- kit:rules:end -->

3. **Close.** For every `OPEN-FOLLOWUP` and `RELEASED-NOT-STARTED`: either do it now if it
   is free and yours, or write the closure that makes it a decision - `ABSORBED` into a
   named live line, `DROPPED` with a one-line why, or an `AWAITING-OWNER` record for the
   one class only the owner can answer. A `basis: read` line is read *in this turn* and
   then closed or left open with its age; never ask the owner to read it.

4. **Report.**

   <!-- kit:rules:begin id=report -->
   - **B-06** One screen, oldest first, "showing N of M". Each line: what, age, disposition, the next action if any. No id without a gloss. The lead reads the same file the page reads at turn start; when the page and the census disagree, the census wins and the page is broken (print its reason).
     > case: kit/cases/B-06.md
   <!-- kit:rules:end -->

Done when: zero lines have `UNKNOWN` without a printed reason, every line carries a
disposition from the closed set, and every opened item has exactly one owner (you, a run
id, or an owner-wait record) - never two, never none.

## Three rules the output shape enforces

<!-- kit:rules:begin id=rules -->
- **B-04** **Level-triggered, not event-driven.** Derive the state now from the artefact; do not replay a log of what people said happened. This is the only mechanism that repairs a forgotten item without anyone remembering it.
  > case: kit/cases/B-04.md
- **B-02** **Naming is not use.** A file that lists run ids (queue, census, log, index) never closes one: `CONSUMED` needs an act of use - a later brief, a commit, a record, or a consumer document that cites the output *by a path that resolves to it* (or by a bare name that is the only file of that name; a brief naming the file its own run writes is not use). A file existing is not use either; an uncited output is printed as open, never as done. See `dispositions.md` ("the role rule") for how a file's role is derived.
  > case: kit/cases/B-02.md
- **B-03** **Unity of command.** One owner and one next action per item. An item with two owners is nobody's; an item with none is what this skill exists to find.
  > case: kit/cases/B-03.md
<!-- kit:rules:end -->

## What it reads (and never writes)

Run manifests and session tails (`~/.optchat/profiles/<profile>/runs`), the project's git
history (the only authority for "landed"), files named in reports and designs, the work
queue's holds, the record store's tasks/owner-waits/closures, generated pages (staleness),
item lists with no status, and optional configured checks. Config example:
`config.example.json`. It writes only `<out>.jsonl` and `<out>.md` (atomic tmp+rename).

<!-- kit:rules:begin id=no-timers -->
- **B-05** No timers, no cron, no waker: it runs when a lead runs it, at settle, or when a page asks. No model call. No network. Stdlib Python only.
  > case: kit/cases/B-05.md
<!-- kit:rules:end -->

## Kill signs

- `OPEN-FOLLOWUP` grows and nobody closes it: the skill is being run but not obeyed.
- The census file is older than the newest record and the page shows it as fresh: one
  source rule broken.
- A line's disposition disagrees with the artefact and nobody notices: the evidence field
  is not being read.
- This skill's description fires on ordinary "what is X" lookups: narrow the description,
  not the census.
