# ML & Evaluation Experiment Hygiene

Open on demand from `experiment` whenever designing, running, or auditing model evaluations, prompt/agent hillclimbing, retrieval/ranking tests, or training experiments.

## 1. Data-Sourcing Ladder, Splits, & Decoys
- **Eval data-sourcing ladder (prefer top down):**
  1. **Real production / operational failures** (primary evidence for real-world lift).
  2. **Expert-authored edge cases & near-neighbors** (targeted stress probes with adjacent clean controls).
  3. **Explicitly tagged synthetic controls** (sanity checks or unit mechanics only — preserve origin: a reconstruction is synthetic, not the user's request, and **never** certifies production quality).
- **Immutable dataset/split versioning & family grouping:** pin immutable content hashes for inputs, labels, preprocessing, indexes, and splits (`train`/`dev`/`holdout`). Group related sources, near-duplicates, derivatives, and revisions **before** splitting; check cross-split and retrieval exposure by source family (not ID alone), keep labels and future evidence out of features/indexes, and quarantine/rebuild if leakage appears.
- **Decoy & lookalike controls:** pair positive targets with plausible near-miss decoys and no-answer queries so keyword overlap, formatting shortcuts, or refusal bias cannot masquerade as real capability.
- **Separate ranking lift from retrieved volume:** in retrieval/RAG/routing experiments, match candidate pools and hold retrieved volume/context budget fixed (or run a factorial split) so fetching more context is never credited as ranking lift; measure downstream outcomes, not hits alone.

## 2. Pre-Scoring Build Variance & Treatment-Delivery Accounting
- **Pre-scoring build/index variance:** before attributing small score changes to a hypothesis, rerun unchanged builds/indexes/seeds, save build IDs and frozen outputs, and rescore repeatedly to report between-build spread separately from scorer/judge noise. Claims smaller than measured build + scorer spread are unresolved noise.
- **Treatment-delivery accounting (intent-to-treat first):** record intended arm, attempt log, and independent evidence of observed input at consumption, tagging every assigned run with one delivery state:
  - `delivered` — target treatment actually reached execution intact;
  - `attempted` — dispatched/invoked but failed, timed out, or blocked before applying (a request alone proves no delivery);
  - `wrong_arm` — misrouted or applied another arm's config/prompt;
  - `unknown` — missing delivery trace/receipt.
  Keep **all assigned runs in the denominator** for primary reporting and disclose missing outcomes/contamination by arm; treat any `delivered`-only subset strictly as a secondary diagnostic.

## 3. Independent `n` vs Repeats, Regimes, & Full Cost
- **Strict separation of `n`, `reps`, and attempts:** separate independent case/family count `n`, within-case repeats (`reps`), execution attempts (retries), and grading attempts. **Ban the `1/sqrt(n * reps)` effective-sample fallacy:** repeating the same `n` cases reduces per-case measurement variance, never across-case sampling error — average or cluster by independent unit. Never count retry-until-PASS as a first-try win or extra independent case.
- **Matched evidence/cost regimes:** hold hardware, concurrency, context/token caps, and budget regime matched across arms; **never equate wall-clock time across different models, providers, or hardware**.
- **Denominator-fixed full cost:** evaluate every arm over the identical assigned denominator and itemize **total cost** — primary inference/training calls, retries/failures, tool/verification runs, setup/indexing, and judging/grading calls. Separate recurring from amortized costs and disclose missing measurements.
- **No same-family judge self-certification:** prohibit using the same model family (or weights) to both generate candidate outputs and certify their promotion; pair with deterministic checks, an independently calibrated outside-family judge, or human reference calibration.

## 4. Negative-Result & Interaction (Epistasis) Ledgers
- **Retain negative results and interactions:** log every failed arm, `no changes recommended` stop, and multi-lever interaction in a durable ledger with exact commit/config hashes, controls, measured delta vs noise floor, harm, delivery gaps, cost, and a **falsifiable `reopen-if` trigger** (e.g., base-model upgrade, context-window change, or bottleneck removal). Never silently drop negative trials or re-run killed ideas without meeting their `reopen-if` condition.
- **Factorial attribution for combined levers:** when `A + B` wins, compare neither, `A`, `B`, and `A + B` under matched conditions before attributing individual or interaction gains; without that contrast, report the package result only.

Done when: sourcing tier, immutable family-grouped split hashes, decoys, build variance, full-denominator delivery accounting, strict `n`-vs-`reps` separation, matched full-cost accounting, cross-family judging, and negative/epistasis ledgers are recorded.
