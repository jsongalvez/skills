---
name: research
description: Use for dual-track (direct in-field practitioner + orthogonal cross-field) prior art, choosing an off-the-shelf tool/product/vendor, or cold claim-to-source audits. Logs separate discovery vs verification coverage, verifies original witnesses and standalone licenses, bans provisional ranking before full-market lifecycle TCO screening, and enforces clean-pass restraint.
---

# Research

Find what is already known from primary witnesses you checked yourself, and report honestly where you did not look.

**Skip when:** one doc read, `--help`, syntax lookup, or quick local benchmark answers directly.

**Budget & exit:** State a cap (searches, tokens, or minutes) and no-answer exit up front; when the cap hits or sources yield no defensible answer, report findings and stop.

## Mode A: Dual-Track Prior Art

Always search **both** tracks so neither practitioner reality nor cross-field breakthroughs are missed:

1. **Actors & solution-neutral jobs:** decompose the complaint by [actor and job](references/channels.md#1-actor--per-actor-job-decomposition-before-searching), including the maintainer.
2. **Record first guesses, then search both tracks:**
   - **Track 1 — Direct in-field practitioners (mandatory):** search the [in-field custodians](references/channels.md#2-dual-track-custodian-roster) solving this job in practice.
   - **Track 2 — Four orthogonal axes (mandatory):** (a) >=3 unrelated practitioner professions (medicine, aviation, manufacturing, law, logistics, libraries), with >=1 absent from your first guess; (b) sibling domains solving the same job under another name; (c) contrasting/older paradigms (classical, formal, symbolic); and (d) standards/grey-literature custodians ([references/channels.md](references/channels.md)).
   Never declare "no prior art" from one venue, one recent time window, or one track alone.
3. **Original witnesses & bidirectional chaining:** apply [chaining](references/channels.md#3-chaining-tactics) and [witness hygiene](references/channels.md#5-original-witness--metadata-hygiene), including the exact source revision, primary measurement and standalone license. Stop when a round adds no mechanism or the cap hits.
4. **Devil's advocacy probe & split coverage log:** for each mechanism or claim you rely on, explicitly search for a result that would show it fails. Record counter-evidence and its scope or the exact query and scope that returned nothing. `searched-empty` proves neither novelty nor the absence of counter-evidence. Probe the strongest unsearched channel if budget allows. Report each mechanism with source, conditions, and break points, plus a per-field coverage table strictly separating **Discovery** (`searched-hits`, `searched-empty` + query/scope, `not-searched` + cap, `unindexed` + login/access wall) from **Verification Depth** (`primary-confirmed`, `second-hand`, `work-found-only`, `unchecked`), and list any unanswered actor job explicitly. Mode A ranks nothing; selection happens in [design](../design/SKILL.md). When synthesizing what an outside product or product landscape offers users, apply [distill’s clean-room lens](../distill/SKILL.md#1-unpack--extract-the-domain-free-principle).

## Mode B: Off-the-Shelf Tool, Product, or Vendor Selection

**Hard gate — zero provisional ranking:** emit **no** ranking, winner, or provisional order ("A > B > C") from pasted shortlists or spec sheets until Steps 1–4 finish.

1. **Envelope & baseline:** pin hard budget ceiling, compatibility/physical limits, usage profile, and **`status quo`** (keeping what you have).
2. **Practitioner criteria first:** query repair techs, independent labs, teardown/reliability surveys, long-term owners, and ops postmortems *before* scoring specs. Extract failure modes, usable capacity, local parts/service, support, and exit costs; discount affiliate lists, star counts, and README claims.
3. **Full-market lexicographic screening:** define and survey the full market inside hard limits (never only the pasted shortlist), listing what you could not reach. Pin exact version/commit, **verified standalone license file**, and maturity (OS/arch, transitive dependencies); eliminate any option failing a non-compensatory deal-breaker (safety, license/data terms, reliability, serviceability, compatibility, budget floor).
4. **Lifecycle TCO & taste split:** compare survivors against `status quo` on whole-life **Total Cost of Ownership** (purchase + setup/migration + energy/consumables/egress + repair/downtime + exit), marking gaps `unknown`. Recommend the objective winner (or 2–3 Pareto trade-offs), explain the fate of every pasted option, and leave only taste to the user ([principles](../principles/SKILL.md)).

## Mode C: Cold Claim-to-Source Audit

Use when auditing research briefs, claims, or summaries against a source bundle (if an automated score/judge decides the outcome, qualify it first via [judges](../experiment/references/judges.md)).

1. **Zero-context review packet:** pass the reviewer only **draft + rubric + original source bundle**—never the author's chat history or persuasion.
2. **Original-witness span binding:** verify every citation, number, numerator/denominator, scope qualifier, and causal verb directly against the original passage ("associated with" never upgrades to "causes"). In the **contradictions ledger**, distinguish **direct same-object falsification** (a measurement of the same target under the claimed conditions finds the opposite), **inferred tension** (an analogy from a different target) and **unproven gap** (evidence missing). Only the first directly refutes the claim. Tag any claim lacking a verified span **`[EVIDENCE NEEDED]`**.
3. **Clean-pass restraint:** when every number, denominator, causal boundary, and contradicting study matches the original bundle, emit a short, clear **APPROVE** verdict—never invent flaws, demand rewrites, add caveats, or ask for author chat before approving.

## Done when
- **Mode A:** both Track 1 (direct practitioners) and Track 2 (>=3 cross-family primary mechanisms/job) are verified against original witnesses with standalone licenses and OS/arch/dependency maturity, chaining ran in cap, unanswered jobs are named, and discovery vs. verification depth are logged separately.
- **Mode B:** full market was lexicographically screened before any ranking, versions/licenses/maturity are pinned, survivors carry lifecycle TCO vs. `status quo` with explicit unknowns, and every pasted option is accounted for.
- **Mode C:** every claim binds to an original-witness span (or `[EVIDENCE NEEDED]`), contradictions are surfaced, and clean drafts receive concise approval with zero invented caveats.
