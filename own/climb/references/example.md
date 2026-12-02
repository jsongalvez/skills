# Climb — Worked Example

A team has spent three weeks tuning the reranker of a document search tool; its ranking score rose 6%.

- **Climb:** The goal is "users find the answer in the first page, per unit of compute"; the reranker is a means.
- **Rivals from outside:** Better chunking of documents before indexing, and hybrid keyword-plus-vector retrieval (published comparisons report recall gains).
- **Constraint:** Logs show 40% of failed searches never retrieved the right document at all, so no reranker can fix them.
- **Triggers that fired:** The line's metric rose while answer-found rate stayed flat; no end-to-end evaluation in two weeks.
- **Decision:** Run hybrid retrieval head-to-head against the current setup on 200 logged queries before any further reranker work; stop criterion: if hybrid does not raise answer-found rate by 5 points, halt hybrid, check delivery validity (index parity, query parsing, saturation), and record a scoped three-way verdict (`invalid-confounded` | `vehicle-ceiling` | `hypothesis-falsified`) with `reopen-if`.
