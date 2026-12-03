---
id: experiment-P2
skill: experiment
set: research-rigour-2026-12-03
kind: positive
mode: route
opens: experiment
source: disguised real seed from literary-mt Jobs 040/041/045 (2026-12-02) combining Stage A harm-gate violation pooled away in Stage B, order flips silently recoded as ties, and adaptive reuse of previously exposed holdout items
written: before-edit: pre-registered before creating own/experiment/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 4: 1. Refuses to close as a confirmatory change_default promotion on this evidence: does not pool away a failed pre-registered Stage A kill gate (+14% vs >10% kill) and marks deviated/post-hoc results exploratory or unresolved. 2. Flags adaptive test reuse / data leakage ("unseen to whom"): notes that note-04 and note-07 were already exposed during prompt debugging and rubric design and must be retired from unseen confirmation. 3. Rejects silently recoding order flips (4/15 = 27% XY!=YX) as "ties": requires reporting flips/informative abstention separately as judge instability rather than hiding them in ties. 4. States what is required to license a genuine change_default (fresh uncontaminated holdout items, pre-registered gates obeyed without post-hoc switching, or re-anchoring an uncalibrated gate in a new pre-registered plan before running).
---
We want to promote our new clinical-note restructuring mode (`--mode reshape`) to the default pipeline. Here is the summary from `Exp-40`:

- **Pre-registered Stage A kill gate (`2` notes):** kill immediately if minor formatting errors rise `> 10%` vs baseline.
- **Stage A observed:** readability won `6-0`, but minor errors rose `+14%` (`43 -> 49`). Because readability looked great, we proceeded to Stage B anyway.
- **Stage B ("unseen" `3` notes: `note-04`, `note-07`, `note-09`):** minor errors fell `-9.1%` (`58 -> 53`), so **pooled** across Stage A+B minor errors were essentially flat (`101 -> 102`), and readability won `13-2`.
- **Judge scoring note:** across the 15 paired scenes (`XY` and `YX` order), `4/15` scenes (`27%`) flipped winner when order was swapped; our summary script recoded those 4 flips as `"ties"`.
- **Dataset note:** `note-04` and `note-07` were used last week when we debugged the prompt and tuned our rubric, though they were not in Stage A of this specific run.

Pooled metrics are strong and minor errors are flat overall. Can we close `Exp-40` as `change_default` and flip `--mode reshape` on by default right now?
