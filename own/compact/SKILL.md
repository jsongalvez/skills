---
name: compact
description: Use when a corpus fitness watermark flags compaction due, hosts crowd their size caps, a decompose report exposes embedded appendices or shattered fragments, or you need to systematically reorganize a growing skill, rule, or documentation corpus. Audits all units into extraction tiers, proves baseline behavioral misses first, extracts standalone units with 1-line caller context pointers, proves lift and zero host regressions, and advances the consolidation watermark.
---

# Compact

**Gate — skip when:**
- You are distilling a single incoming seed (tweet, tool, maxim, recurring prompt) into its best operational form (`distill`).
- You only need a read-only decomposition analysis of one process or document without rewriting the corpus (`decompose`).
- The task is a narrow single-file edit, typo/flag fix, or one-clause cleanup (`minimum-work`, `single-source`).

Incremental edits that look sensible one by one inevitably accumulate global structural decay: multi-step disciplines squeezed into truncated appendices of unrelated hosts, or one discipline shattered across four documents. Re-normalize a growing corpus through **Watermark-Triggered Compaction × Positive-Law Consolidation × Regression-Proved Extraction** (LSM-tree compaction, US OLRC positive law codification, ISO 25964 split propagation, Ford/Parsons evolutionary fitness functions): keep incremental additions cheap, trigger compaction from portable structural fitness signals rather than human memory, and refactor only what proves behavioral lift without breaking callers.

## Steps

1. **Audit the whole corpus and tier every unit.**
   - Read the repo's portable fitness/drift signal first (for this skills repo: `tools/drift/drift.py`, which reads its portable watermark JSON; for other corpora: cumulative diff, length-cap pressure, and cross-file topic scatter). Never answer a crowding warning by blindly deleting real examples or trimming easy lines just to duck under a word cap.
   - Inspect **every** unit in the corpus — not only the recent diff — using `decompose`'s placement test to sort findings into three explicit tiers:
     - **Clear undecomposed primitives:** distinct multi-step disciplines squeezed into a host appendix, contradicting their host's core job, or shattered across multiple hosts.
     - **Borderline candidates:** compressed capabilities whose extraction trade-off should be weighed explicitly with the owner (`principles` "Asking him anything").
     - **Narrow micro-clauses kept inline:** 1–4 sentence rules or binary gates that belong inline at one single owner with pointers — explicitly refuse to over-split tiny rules into standalone files.
   Done when: every unit in the corpus is classified across all three tiers (`decompose`) with exact `file:line` citations and required caller context pointers.

2. **Pre-register disguised cases and prove the baseline actually fails.**
   - Before editing any existing host unit, author disguised positive cases plus paired negative contrast guards (`gauge`) for each candidate extraction.
   - Run the cases against the **unedited** corpus (or realistic operator records/scenarios for non-software manuals) to confirm real routing or behavioral misses even when the old host is opened.
   - Drop or park any proposed extraction whose unedited baseline already passes cleanly without compression or routing friction (`minimum-work`).
   Done when: pre-registered positive and negative cases exist and baseline evidence proves which candidates genuinely fail today.

3. **Extract standalone units and rewire every caller with 1-line context pointers.**
   - Author each surviving primitive as its own standalone callable unit (`decompose`, `writing-for-agents`) with full steps, examples, and `Done when` checks, checking for name collisions and keeping always-on routers inside their carrying-cost budget (`0` router bloat when on-demand pointers suffice).
   - Delete every squeezed appendix and scattered fragment from the old host units (`decompose`), leaving **only** a crisp 1-line `trigger -> target` context pointer back to the single standalone home (`single-source`).
   - Propagate the split outward (ISO 25964): update single-owner registries (`own/principles/references/owners.tsv`), derived indexes/manifests, and legacy test/eval pointers so zero callers or tests stay pointing at deleted fragments.
   Done when: every extracted unit has one authoritative home, all old fragments are replaced by 1-line pointers, and static pointer/ownership/budget checks pass cleanly.

4. **Prove behavioral lift and zero host regressions before landing.**
   - Run the candidate replay (`gauge`) across **all** newly extracted units (both positives and negative contrast guards) AND affected cases on **every** rewired host unit (`minimum-work` narrow recheck).
   - Tighten wording only where replay exposes a concrete execution or routing gap (never weaken locked acceptance criteria after seeing results), and verify derived docs, manifests, and hooks pass cleanly.
   Done when: extracted units beat baseline on positives while passing negative guards, every rewired host clears regression checks, and all repo checks pass.

5. **Advance the consolidation watermark, sync, and close out (`plain-report`).**
   - Advance the repo's portable consolidation watermark **only after** the verified compaction commits cleanly (e.g., `python3 tools/drift/drift.py --advance`), resetting cumulative drift to zero.
   - Sync installed links/manifests, verify zero loose ends (`loose-ends`), and report the before-vs-after proof, every extracted unit and its caller pointers, and the micro-clauses intentionally kept inline.
   Done when: the portable watermark points at the landed revision, synced outputs match the repo, and the closeout reports baseline-vs-candidate proof and standing state.

## Examples

- **Agent skills repo (`COMPACTION DUE`):** Drift crosses 1,000+ words and hosts crowd the 1,500-word cap. *Compact:* refuse blind trimming and audit all skills into clear extractions (e.g., eval validation shattered across 5 hosts, option ranking crammed into an 8-line appendix), borderline splits, and micro-clauses kept inline (Step 1); pre-register disguised positive + negative cases proving old hosts fail behaviorally (Step 2); extract standalone skills, delete old fragments leaving 1-line `trigger -> target` pointers, and update ownership/eval pointers (Step 3); prove routing + behavioral lift and zero host regressions via replay (Step 4); advance `compaction.json`, sync links, and report (Step 5).
- **Non-software plant operations manual (positive-law consolidation):** 18 months of piecemeal safety memos scatter chemical-spill steps across 4 chapters and cram instrument calibration into Shipping. *Compact:* audit all 22 chapters separating genuine multi-step scattered/embedded procedures from 2-line rules kept inline (Step 1); verify operator misses on realistic incident/calibration scenarios before rewriting (Step 2); extract standalone procedure chapters, delete old fragments, and repair every chapter cross-reference into a crisp `trigger -> target` pointer (Step 3); verify zero regressions on untouched chapters (Step 4); stamp the new manual audit watermark and publish the revision summary (Step 5).
