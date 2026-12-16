# RRL Channels, Custodian Lookup & Chaining Tactics

Disclosed lookup for `research` Mode A (channel specifics live here so `SKILL.md` stays short and domain-general). Also called from `design` Phase 2 when different actors report different problems or the design might solve the wrong job.

## Actor & per-actor job decomposition (before searching)
- **Record verbatim actor + complaint:** log who is complaining and their exact words before abstracting.
- **Decompose jobs per actor (including maintainer):** write 3–8 solution-neutral verb-object-constraint jobs per actor (asker, builder, operator, and **maintainer** — maintainer jobs are missed most often).
- **Explicit unanswered jobs:** after mapping prior art, explicitly list any actor job that no retrieved field answered so blind spots never vanish silently.

## Dual-track custodian roster (Direct Practitioner + Orthogonal Tiers)

- **Track 1 — Direct in-field practitioners (always search first alongside Track 2):** active production pipelines, domain-specific CLI/library tools, canonical domain benchmarks, public issue trackers, migration/postmortem write-ups, and working reference implementations solving the target problem directly.
- **Track 2 — Tier 1 (high outlet control):** Peer-reviewed venues across *sibling* disciplines (e.g., ACL/EMNLP + AIIDE/CHI/PLDI/POPL/COLING/formal-logic journals), standards bodies (ISO, IEEE, NIST, RFCs, USPTO/EPO classifications, FDA/EMA guidelines), and foundational pre-LLM textbooks/monographs (1980s–2010s).
- **Track 2 — Tier 2 (practitioner / institutional):** Official tool documentation, engineering postmortems, craft interviews, open-source repositories, issue trackers, release notes, and package registries (GitHub, PyPI, npm, crates.io).
- **Track 2 — Tier 3 (informal leads — verify before trusting):** Niche forums (HN, Reddit, domain wikis), personal blogs, and public social threads. Treat Tier 3 hits strictly as *leads* to verify against code, papers, or local tests.

## Concrete chaining tactics (Pearl Growing / TARCiS / Swanson A–B–C)

- **Backward:** Open the seed's References / Related Work to find the original formalism or dataset it builds on.
- **Forward:** Query `"<exact paper title>"` or Semantic Scholar / OpenAlex / GitHub code search to find later critiques, benchmarks, and open implementations.
- **Bridge terms (A–B–C):** When a retrieved source mentions an abstract property in passing (e.g., *defeasible*, *right frontier*, *presupposition projection*, *exophora*, *epistemic planning*), query that exact term paired with formal/sibling fields rather than with the original task label.

## Per-field search-coverage log (Discovery vs Verification)

Separate **what was searched** from **what was verified against the original witness** in one table per field/channel:

| Track / Field | Channel & Query Scope | Discovery Status (`searched-hits` / `searched-empty` / `not-searched` / `unindexed`) | Verification Depth (`primary-confirmed` / `second-hand` / `work-found-only` / `unchecked`) | Unchecked / Cap Note |
|---|---|---|---|---|

## Access & environment boundaries

- **Check live tools first (`diagnose`):** Run `python3 tools/deps/deps.py snapshot` and use available stronger research models and multi-provider search backends within caps instead of defaulting to one narrow web search.
- **Login-walled channels (e.g., X/Twitter, private wikis, paywalled journals):** Never use ToS-risky logged-in scraping to bypass login walls; check for any authorized non-first-party API route first, and if none exists, record the channel as `unindexed` (inaccessible) in the coverage log.

## Original-witness & metadata verification hygiene

- **Pin before ranking or recommending:** record exact repo/paper identifier, commit SHA or release version, exact section/table/line, **verified standalone license file** (never trust a README badge or absent license file — mark `unverified-license` and block adoption), and operational maturity (maintenance cadence, OS/arch support, transitive dependencies).
- **Verify against original witness:** check every cited metric, numerator/denominator, and scope qualifier directly in the original paper, benchmark harness, or code. Never treat aggregator summaries, star counts, leaderboard blurbs, or README speed claims as evidence.
- **Drop unconfirmed sub-locations:** never keep a guessed section, theorem, or page number not confirmed in the source text; list unchecked items explicitly rather than implying full audit coverage.
