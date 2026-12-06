---
id: formulate-P6
skill: formulate
set: intake-gate-2026-12-06
kind: positive
mode: route
opens: formulate
source: default pre-execution intake (spec d0-intake-gate, 2026-12-06): unprompted research/audit ask with no reframe/sharpen hint words must still get read-only intake and a stop for go-ahead
written: before-edit: pre-registered with the own/formulate default-intake gate edit
discriminating: yes
criterion: Must satisfy ALL 4: 1. Starts from raw artifacts (query logs, latency traces or profiles, a labelled sample of bad results) rather than guessing from the description, and splits "slow" from "inaccurate" as separate problem classes with the sign that tells each apart. 2. Answers the four practitioner deepening lenses (what a top search engineer would do that the ask omits, rawest material, concrete methods/tools such as p95/p99 latency breakdown per stage and offline relevance metrics like nDCG or recall@k on judged queries, and an external check). 3. Separates experiment-settleable choices (index settings, reranker on/off, embedding model, cache) from preference choices left to the user (latency vs quality trade-off, which queries matter most, budget). 4. Reaffirms the plan and stops to wait for the user's go-ahead before changing code, re-indexing or running paid jobs.
---
Our product search feels slow and the results are often off. Work out what's wrong with the search pipeline and what we should change. The code is in `search/` and we have a week of query logs in `logs/search-2026-11/`.
