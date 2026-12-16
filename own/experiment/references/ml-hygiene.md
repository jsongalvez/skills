# ML & Evaluation Experiment Hygiene

Open on demand from `experiment` whenever designing, running, or auditing model evaluations, prompt/agent hillclimbing, retrieval/ranking tests, or training experiments.

## 1. Data-Sourcing Ladder, Splits, & Decoys
- **Eval data-sourcing ladder (prefer top down):**
  1. **Real production / operational failures** (primary evidence for real-world lift).
  2. **Expert-authored edge cases & near-neighbors** (targeted stress probes).
  3. **Explicitly tagged synthetic controls** (sanity checks or unit mechanics only — **never** certify production quality from synthetic cases alone).
- **Immutable dataset/split versioning:** pin an immutable content hash for every dataset and split (`train`/`dev`/`holdout`); enforce zero cross-split leakage and never peek at holdout items during iteration or prompt selection.
- **Decoy & lookalike controls:** pair positive targets with plausible near-miss decoys so keyword overlap, formatting shortcuts, or refusal bias cannot masquerade as real capability.
- **Separate ranking lift from retrieved volume:** in retrieval/RAG/routing experiments, hold retrieved volume/context budget fixed (or run a factorial split) so adding more context is never credited as a ranking or reasoning improvement.

## 2. Pre-Scoring Build Variance & Treatment-Delivery Accounting
- **Pre-scoring build/index variance:** before attributing small score changes to a hypothesis, rerun an unchanged build/index/seed to measure baseline build spread separately from scorer/judge noise. Claims smaller than measured build + scorer spread are unresolved noise.
- **Treatment-delivery accounting (intent-to-treat first):** tag every assigned run with one delivery state:
  - `delivered` — target treatment actually reached execution intact;
  - `attempted` — invoked but failed, timed out, or blocked before applying;
  - `wrong_arm` — misrouted or applied another arm's config/prompt;
  - `unknown` — missing delivery trace/receipt.
  Keep **all assigned runs in the denominator** for primary reporting; show any adherent (`delivered`-only) subset strictly as a secondary diagnostic with the drop rate disclosed.

## 3. Independent `n` vs Repeats, Regimes, & Full Cost
- **Strict separation of `n`, `reps`, and attempts:** separate independent case count `n`, within-case repeats (`reps`), execution attempts (retries), and grading attempts. **Ban the $1/\sqrt{n \times \text{reps}}$ effective-sample fallacy:** repeating the same `n` cases reduces per-case measurement variance, never across-case sampling error. Never count retry-until-PASS as a first-try win or extra independent case.
- **Matched evidence/cost regimes:** hold hardware, concurrency, context/token caps, and budget regime matched across arms; **never equate wall-clock time across different models, providers, or hardware**.
- **Denominator-fixed full cost:** evaluate every arm over the identical assigned case denominator and itemize **total cost** — primary inference/training calls, retries, tool/verification runs, indexing/preprocessing, and judging/grading calls.
- **No same-family judge self-certification:** prohibit using the same model family (or weights) to both generate candidate outputs and certify their promotion; pair with deterministic checks, an outside-family judge, or human reference calibration.

## 4. Negative-Result & Interaction (Epistasis) Ledgers
- **Retain negative results and interactions:** log every failed arm, `no changes recommended` stop, and multi-lever interaction (where A + B behaves differently than A and B alone) in a durable ledger with: exact commit/config hashes, measured delta vs noise floor, delivery status, and a **falsifiable `reopen-if` trigger** (e.g., base-model upgrade, context-window change, or bottleneck removal). Never silently drop negative trials or re-run killed ideas without meeting their `reopen-if` condition.

Done when: sourcing tier, immutable split hashes, decoys, build variance, full-denominator delivery accounting, strict `n`-vs-`reps` separation, matched full-cost accounting, cross-family judging, and negative/epistasis ledgers are recorded.
