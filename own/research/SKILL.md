---
name: research
description: Investigate prior art, practitioner pipelines, RRL and overlooked fields; audit claims against primary sources in cold review or select off-the-shelf tools, vendors, services and purchases.
---

# Research

**Skip when:** one doc read, `--help`, syntax lookup, or local benchmark answers directly.

**Budget & exit:** State a cap (calls/tokens/minutes) and no-answer exit up front; when the cap hits or sources yield no defensible answer, report findings and stop.

## Mode A: Cross-Field Prior Art & RRL

1. **Actors & jobs:** list asker, builder, and maintainer; turn complaints into 3–8 verb-object-constraint jobs without product nouns.
2. **Dual discovery:** log first guesses. For each job search direct practitioners (deployed pipelines, tools, issue histories and domain benchmarks) **and** four outside axes. Use [rrl-channels.md](references/rrl-channels.md) to log each field's searches separately from verified witnesses.
   - **Unrelated practitioner families** (medicine, aviation, manufacturing, law, logistics, libraries; >=3 fields/job, >=1 absent from first guess).
   - **Sibling task domains** solving the same job under another name.
   - **Contrasting paradigms & older eras** (classical, formal, symbolic, foundational).
   - **Practitioner & grey-literature custodians** (standards, repos, issues, docs, postmortems).
   Never declare "no prior art" from zero hits in one academic index.
3. **Primary sources & bidirectional chaining:** record each field's term, concrete mechanism steps (stages, decider, trigger, recheck, failure mode), and transfer limit. Chain **backward** (foundations) and **forward** (critiques/code) from every seed/clue until a round adds no mechanism or cap hits. Check every citation, numerator, denominator and qualifier against the original span before relying on it; drop unconfirmed locations.
4. **Gap probe & Coverage boundary:** run one Devil's Advocacy probe on the strongest unsearched channel if budget allows. Emit `job | actor | field | family | concept | mechanism | limit | source`, dropped fields, first-guess vs added, and **`Coverage boundary:`** (`searched-hits`, `searched-empty` + query/scope, `not-searched` + cap, `unindexed` + inaccessible channel). Mode A ranks nothing.

Done when: both tracks, >=3 cross-family primary mechanisms/job, chaining and field coverage are documented, or gaps are explicit.

## Mode B: Off-the-Shelf Option Selection

**Hard gate — zero provisional ranking:** finish Steps 1–4 before ranking. Bind each decisive claim to its original witness per [rrl-channels.md](references/rrl-channels.md), including version, location, verified licensing and maturity where applicable. Unresolved requirements block ranking.

1. **Envelope & baseline:** pin hard budget ceiling, compatibility/physical limits, usage profile, and **`status quo`** baseline.
2. **Practitioner criteria first:** query repair techs, independent labs, teardown/reliability surveys, ops postmortems, and local parts forums *before* scoring specs. Extract failure modes, usable manual capacity, local parts/service, support, and recurring/exit costs; discount affiliate lists.
3. **Full-market lexicographic screening:** survey major brands/providers inside hard constraints — never only the pasted shortlist. Eliminate options failing non-compensatory deal-breakers (safety, reliability, local serviceability, compatibility, budget floor).
4. **Lifecycle TCO & taste split:** compare survivors against `status quo` (better, worse, or same) on full **Total Cost of Ownership** (purchase + install/migration + energy/consumables/egress + repair/downtime + exit), marking gaps `unknown`. Recommend the objective winner (or 2–3 Pareto trade-offs), explain each pasted option's fate, and leave only taste to the user (`principles` Owner authority).

Done when: full market is lexicographically screened, survivors carry lifecycle TCO vs `status quo` with explicit unknowns, and only taste remains.

## Mode C: Evidence Audit & Cold Review

Use when reviewing research briefs, claims, or summaries against a source bundle (when an automated score/judge decides an outcome, calibrate it with the gauge reference before trusting its numbers).

1. **Zero-context review packet:** pass the reviewer only **draft + rubric + original source bundle** — never the author's chat history or prior persuasion.
2. **Claim-to-source span binding:** check every number, denominator, scope qualifier, and causal verb directly against its cited source span. Never allow observational associations to upgrade into causal claims; list conflicting findings in a **contradictions ledger**; tag any claim lacking a verified span **`[EVIDENCE NEEDED]`**.
3. **Clean-pass restraint:** when every number, denominator, causal boundary, and contradicting study already matches the source bundle, emit a short, clear **APPROVE** verdict — never invent flaws, demand rewrites, add caveats, or ask for author chat before approving.

Done when: every claim is bound to a verified span (or marked `[EVIDENCE NEEDED]`), contradictions are surfaced, and clean drafts receive a concise approval.
