---
name: distill
description: Use when turning a concrete seed (a tweet, post, aphorism, toolset, external skill, domain practice, or recurring prompt/pain) into domain-general first principle(s) and landing them in whatever operational form fits best (do nothing, derive, script/hook, amend an existing skill, reference note, external tool, or new skill). Strips surface specifics across unrelated fields, audits overlap and evidence, evaluates forms across the full enforcement spectrum, and gates shipping on baseline-vs-candidate proof.
metadata:
  discovery: index-only
---

# Distill

**Gate — skip when:**
- The request is ordinary implementation, debugging, optimization, or a one-off task rather than extracting a reusable principle or capability into a library or repo.
- You already know a single concrete failure to fix (`eliminate-the-class`) or only need to break down an existing document (`decompose`).

Treat any concrete practice, tool, maxim, post, or repeated prompt as **raw evidence, never a blueprint** (the way legal Restatements separate binding principle from case facts, and defense DOTMLPF-P analysis forbids defaulting to one asset form). Delegate each underlying discipline to its owning skill by reference instead of restating its rules here.

## Steps

1. **Unpack the seed and orient.**
   - Run `orient` to separate the target end from any named artefact ("make a skill", "add a linter") and check what existing system or library this change serves.
   - For every concrete example, tool, maxim, or repeated prompt in the seed, list the **outcome** each piece buys and strip away domain/vendor nouns (never copy a surface recipe or bundle tool-specific playbooks verbatim).
   Done when: the target end, every named mechanism's underlying outcome, and the domain-free seed statement are written down.

2. **Extract the first principle(s) across unrelated fields.**
   - Run `pathfinder` Steps 0–5 (rival domain-free shapes, blind independent shape check, `field-map` across unrelated practitioner families with primary sources, `holds here?`, and one or more first principles passing the watcher, falsifier, and goal tests).
   - Keep "no distinct new principle exists" as a valid result: if the seed merely renames a principle already owned elsewhere, stop and report that.
   Done when: each derived first principle has primary cross-field mechanisms and passes `pathfinder` Step 5's three tests (or is cleanly closed as already covered).

3. **Audit existing ownership and local evidence.**
   - Run `environment-inventory` and `single-source` across the target library, repos, hooks, tools, vendored material, and ownership tables (e.g., `owners.tsv`) to map what is **already owned**, **partially covered**, or **genuinely missing**.
   - Check local records (retrospectives, git history, incident logs, or repeated prompts) to separate **recorded recurring misses** from **prospective capabilities**, stating any blind spots explicitly via `orient`. If the overlap audit exposes crowded hosts, shattered multi-host fragments, or a `compaction due` watermark, open `compact` to reorganize the corpus cleanly.
   Done when: existing coverage, exact overlap boundaries, and verified local evidence (or honest absence of local misses) are recorded.

4. **Select the strongest operational form (never default to prose).**
   - In `pathfinder` Step 6, write the acceptance bar and kill signs first (marking any proposed bar as yours per `orient`), include `status quo`, and evaluate rival options spanning the full operational spectrum ordered by `strongest-layer` and `minimum-work`:
     1. **Do nothing / park** — already covered, or expected value fails to beat carrying cost.
     2. **Derive or make automatic** — generate or enforce by construction so the manual step disappears.
     3. **Deterministic script, hook, check, or ratchet** — machine-sensed boundary guard (preferred whenever a machine can sense the error, even when the seed asked for a skill).
     4. **Amend an existing skill or rule** — close a narrow micro-clause or gap inside that host's existing job without adding a new surface (run `decompose`'s placement test first; never stuff a distinct multi-step primitive as a truncated appendix into an unrelated host or split it across two hosts).
     5. **Reference or catalogue entry** — disclosed lookup material (`shapes.md`, `references/`) with zero always-on load.
     6. **External / vendored tool adapter or manifest** — wire a domain-specific tool beside a general principle rather than bloating prose.
     7. **New on-demand skill** — standalone callable primitive with zero always-on router bloat, wired by 1-line context pointers from every caller (choose this over #4 whenever `decompose` shows embedding would compress the discipline, split it across hosts, or couple unrelated callers; write via `writing-for-agents`, referencing rather than duplicating existing skills).
     8. **Always-on routed skill** — only when local evidence meets the library's routing bar (or the owner explicitly approves) and the router stays inside its carrying-cost budget.
   - Apply `minimum-work`'s deletion test to every proposed component before building.
   Done when: rival options span multiple enforcement forms (not parameter tweaks of one skill), each option is scored against the pre-set bar with `status quo` included, and any open standard/trade-off choice is ready per `principles` ("Asking him anything").

5. **Prove empirically against status quo, then land and wire.**
   - Before shipping, run `pathfinder` Step 8's overturn check (`Price it first`) and `gauge` against `status quo` on realistic **positive cases** (including real/recorded failure shapes) and **negative guards** (clean ordinary tasks that must not over-trigger or suffer collateral harm).
   - **Kill or switch form on evidence:** for scripts/hooks, verify true positives and false-block rate on real repo history; for skills/prose, require a blind baseline-vs-candidate replay beating `status quo` — if prose merely ties baseline or degrades negatives, kill the prose and take the stronger deterministic form or no-op.
   - When landing the winner, wire all supporting enablers (single-source ownership entry, derived manifests/lists, install/relink, pre-commit/eval gates, and provenance notes), close with `pathfinder` Step 9's blind review and `loose-ends`, and report via `plain-report`.
   Done when: baseline-vs-candidate proof clears the bar on positives and negatives, all supporting enablers and hooks pass cleanly, and the closeout reports the form chosen, evidence, and dead ends.

## Examples

- **Viral post ("ban TODO comments with a linter + `/kill-todos` skill"):** Unpack the outcome (unchecked stale/excuse text misleading agents), extract the general principle via `pathfinder` + `field-map`, audit actual repos (showing code TODOs are rare while stale docs/excuse notes hurt), test a deterministic ratchet/check and existing-owner amendment ahead of a new skill, and drop the `/kill-todos` copy.
- **Recurring agent shortcut ("make a skill telling agents never to weaken tests"):** Treat "make a skill" as a solution word, audit existing coverage, pit a new prose skill against a deterministic commit-diff guard (`strongest-layer`), run baseline-vs-candidate replay — if baseline already knows the rule in prose, kill the skill and ship the verified diff guard + hooks.
