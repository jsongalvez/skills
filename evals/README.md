# Eval bank

**No live route.** The actor and judge transport has been removed. Old examples
such as `python3 evals/run.py design`, including provider and skip flags, refuse
before case one. `GAUGE`, `JUDGE`, historical result rows, and
`python3 evals/check.py --status` describe history, not authorization or admission.

## Offline admission

From a trusted checkout, with an independently approved native export:

    python3 evals/run.py --import-native "$FILE" --trusted-sha256 "$PIN" --base "$BASE_SHA"
    python3 evals/check.py --admit "$FILE" --trusted-sha256 "$PIN" --base "$BASE_SHA"
    python3 evals/compare_ablation.py --admit "$CLAUSE_FILE" --trusted-sha256 "$CLAUSE_PIN" --clause

All three use the same validator; `--base` (full control commit ID) and `--clause`
(exact candidate-minus-block control) are mutually exclusive. Exit 0 = pass,
1 = fail/unresolved, 2 = invalid. Output is JSON. Keep the pinned export as
the immutable receipt including all retries. No result files are written.
Two positional JSONL files with no `--admit` still give a **diagnostic only**
zero-skill comparison; its intersection, duplicates and exit status do not admit.

**Trust boundary.** The pin is the lowercase SHA-256 of the exact export bytes
from a separate trusted funding/replay witness. Never source it from the candidate,
a hash next to the file, or by hashing a submission yourself. That witness must
check both non-subscription routes, complete assignments and attempts, actual read
results, matched settings and cap compliance against native records before pinning.
Importer verifies the pinned artifact, not a provider signature or billing API.
No independent pin → no admission. The synthetic test pins prove parser behavior,
not funding, provider execution, or improved skills.

**Scope.** Preflight uses a scratch index even on clean HEAD: all of `own`,
including references, ratchet, refcheck and owners. Replay refcheck validates
repository pointers, the skill graph, and the staged diff, without requiring
host-only paths in unrelated docs to exist. The active bank is
read from committed HEAD, so register new cases **before** editing skills.
For a staged skill or reference edit set `EVAL_RECEIPT` and
`EVAL_TRUSTED_SHA256`; pre-commit checks the exact index vs HEAD, not disk.
Run separate comparisons for other frozen bases and each added clause; a single
passing comparison does not certify the entire wave. Criterion locks and paired
negative guards still apply. Legacy rows never authorize an edit.

### Native JSON v1 (executable synthetic example: [test_native.py](test_native.py))

* One object: `schema: "native-criterion-v1"`, `actor`, `judge`, positive integer
  `replicates`, `clause`, `trees`, `records`. Each role has `funding` (`dots` or
  `duet-free`), external `witness` ID, bare `model` (known, different families),
  `effort`, positive integer `context_cap` and `token_cap` per attempt. The two
  arms share one regime. Spend is in total tokens, including unsuccessful retries.
* `trees` maps `control`, `candidate` to SHA-256 of UTF-8 Python
  `json.dumps(path_to_sha256, sort_keys=True)` over all repo-relative `own` paths
  and raw Git blob SHA-256s. `clause` is null for a baseline or
  `{path,text,target}` for deletion of one unique exact UTF-8 block from a
  skill or reference, naming its target case ID. The block must be whole, blank-separated prose or
  a list block in the body, not a fragment, header, metadata or a fenced example.
  No worktree rewrite.
* Exactly one record per active `case` ID × `arm` × `replicate` (1..N), plus
  `case_sha256` of raw committed case bytes and nonempty `executions`.
  Each execution has consecutive `execution_attempt` starting at 1, observed
  `tree_sha256`, `tokens`, `status` (ok/error), `trace`, and `grades`.
* Trace entries are joined request/result events with unique `id`, `kind`
  (inject/read), repo-relative `path`, `result` (ok/blocked/error/unknown),
  and `sha256` of delivered file bytes (null unless ok). Include router injection
  and any inline skill injection. A denied read is attempted, not delivered.
  Wrong content, missing evidence, and undelivered treatment earn no win.
* Grades are empty on execution error. Otherwise include consecutive
  `grading_attempt` starting at 1, `tokens` for the pair, `primary` and
  `reversed_prompt` (PASS/FAIL/ERROR). These are two orders of **one answer**
  against its criterion. A disagreement is unresolved, never a tie.
  No competitor swaps are inferred or accepted under this protocol.
* Score execution 1 / grade 1, report every assignment before interpretation.
  Any unresolved pair blocks acceptance. Require strictly more wins than losses,
  no regressions in outcome/routing and no newly over-opened pair.
  An observed new forbidden open or over-open is a loss even if both rubrics fail.
  Every changed skill or Markdown reference needs successful delivery evidence
  in at least one matching case/replicate pair, on both sides where it exists;
  unexposed changes leave admission unresolved. At least one win must come from
  a pair that witnessed changed content; exposure only on tied pairs is not lift.
  Clause ablation additionally requires observed exposure on both sides
  and a rubric win on the target. Repeats are not independent cases.

## Case files (`cases/<id>.md`)

Front matter, one `key: value` per line, then the prompt exactly as the model gets it:

- `skill`: the skill the case tests. `set`, `source`: where it was recorded (catch id, session lines, commit, run id).
- `written`: `before-edit` (recorded from the real moment before any edit it could judge: counts as evidence) or `with-edit` (written in the session that drafted the edit it judged: weak evidence for that edit, fair for later edits).
- `kind`: positive (the skill's moment) or negative (a clean guard: the skill must not change the right action).
- `mode`: `route` (router only; the model must open skills itself) or `inline` (the skill text is given).
- `opens`: skills, comma-separated, of which at least one `SKILL.md` must be read; `!x` forbids reading `x`; `none` forbids reading any skill; empty = not checked.
- `discriminating`: `yes` (some recorded run of the skill failed it), `no` (the current skill passed every recorded run: it cannot show a gain, only guard against a loss), `unknown`, or `retired` (the right answer changed; skipped by `run.py <skill>` unless named by id or `--include-retired`, and excluded from active totals in `check.py` / `README.md`).
- `criterion`: the pass rule, copied from the set's rubric written before its runs. Never edit a criterion after seeing results; a changed rule is a new case.

Add a case when a real miss is recorded (a catch, a retro finding), before anyone drafts the fix. Never seed errors into a case to prove a detector works.

## What came in (2026-11-22)

Moved from `~/Work/tries` by `~/Work/tries/eval-bank/build_cases.py` (its notes say which source each prompt and criterion came from): skill-miss-retro owner catches (8, session windows cut right after the event the miss answered), intent-rights charter worlds (11), skill-forcing-action (6), elusive-target (5), state-machine (5), maintainability (4), ssr-user-sim (3), comment-principle (6), pathfinder-additions (9), decompose-own replay-p3 (4), pathfinder-config placement (10). Long CJK runs and tailscale addresses are redacted; credscan and gitleaks found no secrets.

Not moved, and why:
- pathfinder-hook (21 catches): only anchors into session logs; no prompt was built.
- pathfinder-config placement2, comment-principle `hard/`: they need rebuilt file worlds and more tools than `read`.
- catch-miss windows without a clear label (35 of 43): `labels.tsv` says the moment is not visible in the window.
- skill-forcing Overturn pilot (agy): an earlier run of the same design, with its arm leaking into context.
