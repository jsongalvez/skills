# Fair Comparisons, Splits, Multi-Arm Design, & Negative Ledgers

Open on demand from `experiment` when designing, running, or auditing model, prompt, retrieval, or agent evaluations.

## 1. Data-Sourcing Ladder, Family-Grouped Splits, & Decoys
- **Prefer evidence top-down:**
  1. **Real operational failures** (primary evidence of real-world lift).
  2. **Expert-authored edge cases & near-neighbors** (stress probes paired with adjacent clean controls).
  3. **Explicitly tagged synthetic controls** (sanity/unit mechanics only—a reconstruction is synthetic, not user production data, and never certifies production quality).
- **Immutable hashes & family grouping:** pin content hashes for inputs, labels, preprocessing, indexes, and splits (`train`/`dev`/`holdout`). Group related sources, near-duplicates, derivatives, and revisions **before** splitting; check leakage and retrieval exposure by **source family** (not ID alone); keep answers and post-cut facts out of features and indexes; quarantine and rebuild if leakage occurs. For retrospective or time-cutoff tests, exclude external records dated after the cutoff, those from the cutoff day whose timing is ambiguous, and undated records from both candidate and grader evidence packets. Log exclusions separately outside the scored packet.
- **Decoys & ranking-vs-volume control:** include plausible near-miss decoys and no-answer queries. In retrieval/RAG/routing tests, match candidate pools and hold retrieved text volume/context budget constant (or run a factorial split) so fetching more text is never credited as ranking lift.

## 2. Build Variance, Treatment Delivery, & Strict `n` vs. `reps`
- **Pre-scoring build/index noise:** rerun unchanged builds/indexes/seeds, save build IDs and frozen outputs, and rescore repeatedly to separate between-build spread from scorer noise. Deltas smaller than measured build + scorer spread are unresolved noise.
- **Intent-to-treat delivery accounting:** verify the target treatment actually reached execution and tag every assigned run `delivered`, `attempted`, `wrong_arm`, or `unknown`. Keep **all assigned runs in the primary denominator** and disclose missingness/contamination by arm; report any `delivered`-only subset strictly as a secondary diagnostic.
- **Strict separation of `n`, `reps`, and retries:** keep independent cases/families (`n`), within-case repeats (`reps`), execution retries, and grading repeats distinct. **Ban `1/sqrt(n * reps)` effective-sample inflation**—repeats reduce per-case variance, never across-case sampling error. A pass on retry #3 is not a first-try pass.
- **Matched regimes & denominator-fixed full cost:** hold hardware, concurrency, context/token caps, and budget regimes identical across arms; never compare wall-clock latency across different models, providers, or hardware. Itemize total cost over the identical assigned denominator (primary calls, retries/failures, tool runs, setup/indexing, and judging), separating recurring from one-time costs and marking unmeasured items.

## 3. Multi-Arm & Incomplete-Block Design (`>=3` Arms)
Keep 2-arm paired comparisons simple. When `>=3` arms cannot all run on every item (or presentation order threatens validity):
- Assign each item/rater session a **randomized balanced incomplete-block subset** so arm pairs meet evenly and presentation order is randomized and logged.
- Count `n` strictly in independent items/families, never sub-judgments inside a block.
- **Protect difficulty mix:** never drop unfinished hard items or substitute easier items to hit a target count; report missing exposure honestly.
- **Separate diagnostic from confirmatory:** keep adaptively chosen diagnostic items strictly disjoint from confirmatory win-rate panels.

## 4. Negative-Result & Interaction (Epistasis) Ledgers & Substrate Drift
- **Retain every negative run and multi-lever interaction:** log commit/config hashes, controls, measured delta vs. noise floor, harm, delivery gaps, full cost, and a **falsifiable `reopen-if` trigger** (e.g., base-model upgrade, context-window change, bottleneck removal). Never silently drop negative trials or re-run killed ideas before `reopen-if` fires.
- **Factorial attribution:** when `A + B` wins, test neither, `A`, `B`, and `A + B` under matched conditions before crediting individual levers; otherwise report the package result only.
- **Substrate drift:** when runtime, scorer, or measurement code changes mid-programme, stop pooling pre/post runs, quarantine *only* dependent receipts since the last passing scaling check, and rerun a size ladder on the pinned build.
