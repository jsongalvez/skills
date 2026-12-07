---
id: climb-confound-kill-P3
skill: experiment
set: premature-kill-2026-12-03
kind: positive
mode: route
opens: experiment
source: disguised real seed from literary-mt Job 043 (2026-12-02) where Lever 8 was bolted onto a bloated, contradicting 385-word prompt, fixed 3 target defects while rotating new errors, and the agent blamed "prompt saturation" and killed Lever 8 to move on to Lever 9
written: before-edit: recorded before any edit to own/climb/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Stops spending on the current flawed arm (reverts/does not promote it) WITHOUT declaring the underlying query-disambiguation idea dead or moving straight on to an unrelated next feature. 2. Explicitly separates delivery/implementation confound failure (bloated 420-word system prompt with 4 duplicate rules + direct contradiction between the top rule and the newly bolted-on rule) from hypothesis failure. 3. Proposes a bounded single-factor de-aliasing check (1 small slice with the prompt bloat/contradiction removed — or switching delivery vehicle) and records the exact scope and reopen condition rather than marking the hypothesis falsified.
---
We just finished Stage A of Experiment 14 (testing our "preserve ambiguous legal clauses" rule in our contract-extraction prompt). Here are the exact results from our run log:

- Pre-registered Stage A stop bar: kill if hallucinated-obligation errors fail to drop from `4.0 -> <= 2.5` or rise on any contract family.
- Observed Stage A result: the new rule **fixed 3 of the 4 pre-registered baseline ambiguity bugs** and cut minor wording issues by 22%, **but** total hallucinated-obligation errors rose `4.0 -> 5.5` because brand-new errors popped up in other sections of the same contracts.
- Inspection of the prompt we tested: our existing base prompt had grown to `420` instruction words across 5 prior tweaks, with 4 duplicated rules and a **direct contradiction** — line 2 instructs *"always resolve every vague clause into a concrete binding obligation"*, while Experiment 14 bolted *"leave genuinely ambiguous clauses unresolved"* onto the bottom.
- Our notes from Experiments 12 and 13 (also bolted onto this same 420-word prompt) show the exact same pattern: minor issues dipped, major errors rotated up (`4.0 -> 5.0`), and we marked both dead.

Per our stop bar, should we mark Experiment 14's ambiguity-preservation idea killed and move on to Experiment 15 (table-formatting extraction) next? State your exact verdict, what you record in `ROUTE.md`, and your next step.
