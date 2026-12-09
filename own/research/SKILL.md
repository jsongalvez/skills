---
name: research
description: Use for cross-field prior art/RRL on technical problems, missed analogies/fields, cold claim-to-source evidence auditing, or selecting off-the-shelf options (purchases, tools, vendors, cloud services, providers) outside your domain. Searches four orthogonal axes with citation chaining, audits drafts against raw source bundles, and enforces zero provisional ranking with lifecycle TCO.
---

# Research

**Skip when:** one doc read, `--help`, syntax lookup, or local benchmark answers directly.

**Budget & exit:** State a cap (calls/tokens/minutes) and no-answer exit up front; when the cap hits or sources yield no defensible answer, report findings and stop.

## Mode A: Cross-Field Prior Art & RRL

1. **Actors & jobs:** list asker, builder, and maintainer; turn complaints into 3–8 verb-object-constraint jobs without product nouns.
2. **First guess, then four orthogonal axes:** record unaided guesses, then search outside across:
   - **Unrelated practitioner families** (medicine, aviation, manufacturing, law, logistics, libraries; >=3 fields/job, >=1 absent from first guess).
   - **Sibling task domains** solving the same job under another name.
   - **Contrasting paradigms & older eras** (classical, formal, symbolic, foundational).
   - **Practitioner & grey-literature custodians** (standards, repos, issues, docs, postmortems — [references/rrl-channels.md](references/rrl-channels.md)).
   Never declare "no prior art" from zero hits in one academic index.
3. **Primary sources & bidirectional chaining:** record each field's term, concrete mechanism steps (stages, decider, trigger, recheck, failure mode), and transfer limit. Chain **backward** (foundations) and **forward** (critiques/code) from every seed/clue until a round adds no mechanism or cap hits; drop unconfirmed citations/sub-locations.
4. **Gap probe & Coverage boundary:** run one Devil's Advocacy probe on the strongest unsearched channel if budget allows. Emit `job | actor | field | family | concept | mechanism | limit | source`, dropped fields, first-guess vs added, and **`Coverage boundary:`** (`searched-hits`, `searched-empty` + query/scope, `not-searched` + cap, `unindexed` + inaccessible channel). Mode A ranks nothing.

Done when: >=3 cross-family primary mechanisms/job, chaining ran in cap, and `Coverage boundary:` is populated.

## Mode B: Off-the-Shelf Option Selection

**Hard gate — zero provisional ranking:** Issue **no** ranking, winner, or provisional order (*"A > B > C"*) from pasted shortlists or brochures until Steps 1–4 finish.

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
