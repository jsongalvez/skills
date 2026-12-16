---
name: research
description: Use for dual-track (in-field practitioner + orthogonal) prior art/RRL, cold claim-to-source audits, or off-the-shelf tool/vendor selection. Logs search coverage, verifies original witnesses and licenses, and enforces zero provisional ranking with lifecycle TCO.
---

# Research

**Skip when:** one doc read, `--help`, syntax lookup, or local benchmark answers directly.

**Budget & exit:** State a cap (calls/tokens/minutes) and no-answer exit up front; when the cap hits or sources yield no defensible answer, report findings and stop.

## Mode A: Dual-Track Prior Art & RRL

1. **Actors & jobs:** list asker, builder, operator, and maintainer; turn complaints into 3–8 verb-object-constraint jobs without product nouns.
2. **First guess, then dual-track discovery:** record unaided guesses, then search **both** tracks so neither domain conventions nor cross-field breakthroughs are missed:
   - **Track 1 — Direct in-field practitioners (mandatory):** production pipelines, active domain tools, open-source reference implementations, domain benchmarks, and issue trackers solving this exact problem in the wild.
   - **Track 2 — Four orthogonal axes:** (a) unrelated practitioner families (medicine, aviation, manufacturing, law, logistics, libraries; >=3 fields/job, >=1 absent from first guess), (b) sibling task domains solving the same job under another name, (c) contrasting paradigms & older eras (classical, formal, symbolic), and (d) standards/grey-literature custodians ([references/rrl-channels.md](references/rrl-channels.md)).
   Never declare "no prior art" from zero hits in one academic index or one track alone.
3. **Original-witness verification & bidirectional chaining:** pin exact paper/repo, commit/version, section/table, **verified standalone license status**, and maturity for every candidate. Verify citations, numerators, denominators, and qualifiers against the **original witness** — never treat aggregator summaries, GitHub star counts, or README speed claims as evidence. Chain **backward** (foundations) and **forward** (critiques/code) until a round adds no mechanism or cap hits; drop unconfirmed citations/sub-locations.
4. **Per-field search-coverage log & gap probe:** run one Devil's Advocacy probe on the strongest unsearched channel if budget allows. Emit `job | actor | track | field | family | concept | mechanism | limit | source (commit/ver + license + maturity)` plus a **per-field search-coverage log** that strictly separates **discovery** (`searched-hits`, `searched-empty` + query/scope, `not-searched` + cap, `unindexed` + inaccessible channel) from **source verification** (`primary-confirmed` vs `second-hand` vs `unchecked`). Mode A ranks nothing.

Done when: both direct practitioner and >=3 cross-family primary mechanisms/job are verified against original witnesses, chaining ran in cap, and discovery vs verification coverage is logged.

## Mode B: Off-the-Shelf Option Selection

**Hard gate — zero provisional ranking:** Issue **no** ranking, winner, or provisional order (*"A > B > C"*) from pasted shortlists or brochures until Steps 1–4 finish.

1. **Envelope & baseline:** pin hard budget ceiling, compatibility/physical limits, usage profile, and **`status quo`** baseline.
2. **Practitioner criteria first:** query repair techs, independent labs, teardown/reliability surveys, ops postmortems, and local parts forums *before* scoring specs. Extract failure modes, usable manual capacity, local parts/service, support, and recurring/exit costs; discount affiliate lists, star counts, and unverified README benchmarks.
3. **Full-market lexicographic screening:** survey major brands/providers/tools inside hard constraints — never only the pasted shortlist. Pin exact version/commit, **verified license status**, and maturity; eliminate options failing non-compensatory deal-breakers (safety, license/data terms, reliability, local serviceability, compatibility, budget floor).
4. **Lifecycle TCO & taste split:** compare survivors against `status quo` (better, worse, or same) on full **Total Cost of Ownership** (purchase + install/migration + energy/consumables/egress + repair/downtime + exit), marking gaps `unknown`. Recommend the objective winner (or 2–3 Pareto trade-offs), explain each pasted option's fate, and leave only taste to the user (`principles` Owner authority).

Done when: full market is lexicographically screened with pinned versions/licenses, survivors carry lifecycle TCO vs `status quo` with explicit unknowns, and only taste remains.

## Mode C: Evidence Audit & Cold Review

Use when reviewing research briefs, claims, or summaries against a source bundle (when an automated score/judge decides an outcome, calibrate it with the gauge reference first).

1. **Zero-context review packet:** pass the reviewer only **draft + rubric + original source bundle** — never the author's chat history or prior persuasion.
2. **Original-witness span binding:** check every citation, number, numerator/denominator, scope qualifier, and causal verb directly against the original witness span (never an aggregator or secondary summary). Never let observational associations upgrade into causal claims; list conflicting findings in a **contradictions ledger**; tag any claim lacking a verified span **`[EVIDENCE NEEDED]`**.
3. **Clean-pass restraint:** when every number, denominator, causal boundary, and contradicting study matches the original bundle, emit a short, clear **APPROVE** verdict — never invent flaws, demand rewrites, add caveats, or ask for author chat before approving.

Done when: every claim is bound to a verified original-witness span (or marked `[EVIDENCE NEEDED]`), contradictions are surfaced, and clean drafts receive a concise approval.
