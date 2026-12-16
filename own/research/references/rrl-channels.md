# RRL Channels, Custodian Lookup & Chaining Tactics

Disclosed lookup for `research` Mode A (channel specifics live here so `SKILL.md` stays short and domain-general). Also called from `design` Phase 2 when different actors report different problems or the design might solve the wrong job.

## Actor & per-actor job decomposition (before searching)
- **Record verbatim actor + complaint:** log who is complaining and their exact words before abstracting.
- **Decompose jobs per actor (including maintainer):** write 3–8 solution-neutral verb-object-constraint jobs per actor (asker, builder, operator, and **maintainer** — maintainer jobs are missed most often).
- **Explicit unanswered jobs:** after mapping prior art, explicitly list any actor job that no retrieved field answered so blind spots never vanish silently.

## Two logs per field, joined by source ID

- **Discovery:** job, direct or orthogonal track, field, channel, exact query and scope, coverage status, lead IDs. Search practitioner terms for the actual job first: operator workflow, implementation, domain benchmark, failure report. A repository or paper found is not a verified result.
- **Verification:** for each lead record exact original paper/edition or repository/commit, section/table or code lines, claim supported, limits and depth. Recompute numerator and denominator against the original population. Check qualifiers, exclusions, baseline and units. Aggregators, stars and README speed claims identify leads, not measured outcomes.
- Before ranking, check applicable license terms at the pinned version for code, models and data separately; cite the witness or mark unknown. Record maturity from evidence such as maintained releases, reproducible tests or deployment reports. A demo alone proves no production use.

## Custodian roster by tier (Adams 3-tier / CADTH Grey Matters)

- **Tier 1 (high outlet control):** Peer-reviewed venues across *sibling* disciplines (e.g., ACL/EMNLP + AIIDE/CHI/PLDI/POPL/COLING/formal-logic journals), standards bodies (ISO, IEEE, NIST, RFCs, USPTO/EPO classifications, FDA/EMA guidelines), and foundational pre-LLM textbooks/monographs (1980s–2010s).
- **Tier 2 (practitioner / institutional):** Official tool documentation, engineering postmortems, craft interviews, open-source repositories, issue trackers, release notes, and package registries (GitHub, PyPI, npm, crates.io).
- **Tier 3 (informal leads — verify before trusting):** Niche forums (HN, Reddit, domain wikis), personal blogs, and public social threads. Treat Tier 3 hits as *leads* to verify against code, papers, or local tests.

## Concrete chaining tactics (Pearl Growing / TARCiS / Swanson A–B–C)

- **Backward:** Open the seed's References / Related Work to find the original formalism or dataset it builds on.
- **Forward:** Query `"<exact paper title>"` or Semantic Scholar / OpenAlex / GitHub code search to find later critiques, benchmarks, and open implementations.
- **Bridge terms (A–B–C):** When a retrieved source mentions an abstract property in passing (e.g., *defeasible*, *right frontier*, *presupposition projection*, *exophora*, *epistemic planning*), query that exact term paired with formal/sibling fields rather than with the original task label.

## Access & environment boundaries

- **Check live tools first (`diagnose`):** Run `python3 tools/deps/deps.py snapshot` and use available stronger research models and multi-provider search backends within caps instead of defaulting to one narrow web search.
- **Login-walled channels (e.g., X/Twitter, private wikis, paywalled journals):** Never use ToS-risky logged-in scraping to bypass login walls; check for any authorized non-first-party API route first, and if none exists, record the channel as `unindexed` (inaccessible) in `Coverage boundary:`.

## Citation verification hygiene

- **Drop unconfirmed sub-locations:** Never keep a guessed section, theorem, or page number that was not verified in the source text—drop the unconfirmed place instead of preserving false precision.
- **Grade verification depth and name unchecked scope:** Distinguish `primary-confirmed` (source text read directly) from `second-hand` (search summary, table of contents, or secondary citation), `work-found-only` (existence verified, no place confirmed), and `unchecked`, and list any unchecked items explicitly instead of implying full audit coverage.
