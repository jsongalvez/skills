# ML, training and retrieval controls

## Freeze the question and population

Prefer recorded production failures, then expert edge cases with adjacent clean neighbors, then explicitly tagged synthetic controls. Preserve origin: a reconstruction is synthetic, not the user's request. Controls test the instrument; they cannot certify production quality.

Version immutable inputs, labels, split membership, preprocessing, index and evaluation cut. Group related sources, near duplicates, derivatives and revisions **before** splitting. Check train, tuning, retrieval and test exposure by family, not just ID; keep labels and future evidence out of features and indexes. If overlap remains, quarantine and rebuild before claiming unseen evidence.

## Isolate delivery from effect

- Match candidate pool, evidence window and retrieval budget. Include decoys, lookalikes and no-answer queries. Compare ranking at fixed volume separately from fetching more; measure downstream outcomes, not hits alone.
- Repeat unchanged builds or index construction **before scoring**. Save build IDs and outputs. Then rescore each frozen output repeatedly. Report between-build spread separately from scoring noise.
- For every assignment retain intended arm, attempt log and observed input at consumption. Record `attempted` for dispatch, then `delivered`, `wrong_arm` or `unknown` from independent evidence. A request alone proves no delivery. Retain all assigned units in denominators; report missing outcomes and contamination by arm. A delivered-only comparison is diagnostic.
- Count independent tasks or source families as `n`. Repeats measure within-unit noise; average or cluster by unit. Using `1/√(n × repeats)` as the sampling error mistakes repeated scores for independent data. Use an independently calibrated judge outside the generating family; same-family scores cannot certify a win.

## Price and retain the result

Match evidence access and resource budgets. Equal seconds across hardware or models need not buy equal work. Charge setup, indexing, every attempt including retries and failures, verification and judging to the same fixed assigned denominator. Separate recurring from amortized costs; disclose missing measurements.

Keep negative and interaction ledgers: revision, treatment, controls, effect with uncertainty, harm, delivery gaps, cost and a falsifiable reopen condition. If A+B wins, compare neither, A, B and both under matched conditions before attributing the gain. Without that contrast, keep the package result only.
