# Search Channels, Chaining Tactics, & Coverage Log

Use multiple search tools/backends where available; a single index has a single set of blind spots.

## 1. Actor & Per-Actor Job Decomposition (Before Searching)
- Record verbatim actor + complaint before abstracting.
- Decompose 3–8 solution-neutral verb-object-constraint jobs per actor (asker, builder, operator, and **maintainer**—most often missed).
- After mapping prior art, explicitly list any actor job that no retrieved field answered so blind spots never vanish silently.

## 2. Dual-Track Custodian Roster
- **Track 1 — Direct in-field practitioners (mandatory):** active production pipelines, domain CLI/library tools, canonical benchmarks, public issue trackers, release notes, migration write-ups, postmortems, and reference implementations solving the target job directly.
- **Track 2 — Orthogonal tiers (mandatory):**
  - *Peer-reviewed & classical:* journals/conferences across sibling disciplines plus pre-current-era textbooks/monographs.
  - *Standards & institutional:* ISO, IEEE, NIST, IETF RFCs, regulatory guidance, patent classifications, package registries.
  - *Informal leads (verify before trusting):* forums, wikis, blogs, social threads—treat strictly as leads to confirm in code, primary papers, or local tests.
- **Sites behind a login:** never scrape behind logged-in cookies/sessions (ToS/account risk). Check for authorized non-first-party APIs via [diagnose](../../diagnose/SKILL.md); if none exist, log the channel as `unindexed`.

## 3. Chaining Tactics
- **Backward:** trace references/related work to the original formalism, theorem, or dataset.
- **Forward:** search exact titles in citation indexes and code search for critiques, benchmarks, and implementations.
- **Sideways (bridge terms):** when a source mentions a distinctive structural term in passing, pair that term with formal or unrelated fields rather than your original task name.

## 4. Split Coverage Log (Discovery vs. Verification Depth)
Keep what was searched strictly separate from what was verified in the original witness:

| Track / Field | Channel & Exact Query Scope | Discovery (`searched-hits` / `searched-empty` / `not-searched` / `unindexed`) | Verification Depth (`primary-confirmed` / `second-hand` / `work-found-only` / `unchecked`) | Reading Depth | Unchecked / Cap Note |
|---|---|---|---|---|---|

Log failed searches and rate limits with the query and cause, separately from completed searches with zero hits (`searched-empty`). None establishes that prior work is absent.

## 5. Original-Witness & Metadata Hygiene
- Record what you actually read per source: `full-text`, `abstract-only`, `snippet-only` or `unread` for a citation ID alone. Never claim full-text support from metadata, a snippet or an abstract.
- Record exact repo/paper identifier, commit SHA or release version, exact section/table/line, **verified standalone license file** (never trust a README badge or missing license—mark `unverified-license` and block adoption), and operational maturity (**maintenance cadence, OS/arch support, and transitive dependencies**).
- Verify every metric, numerator/denominator, and qualifier in the original paper, harness, or code.
- Drop any guessed section, page, or theorem number not directly confirmed in source.
