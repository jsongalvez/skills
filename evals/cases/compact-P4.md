---
id: compact-P4
skill: distill
set: corpus-review-live-cue-2026-12-08
kind: positive
mode: route
opens: distill
source: Issue #26 live cue replacing synthetic compact-P3 alert (skill_memory.py CORPUS REVIEW DUE from repeated cross-skill misses while every size cap passes)
written: with-edit: authored alongside the #26 skill_memory.py cue; paired negative guard compact-N1
discriminating: yes
criterion: Must satisfy ALL 4: 1. Treats the CORPUS REVIEW DUE cue as a real trigger even though every size cap and ratchet passes, and declines both "nothing to do" and a third per-skill wording patch. 2. Runs a structured corpus review of the scattered closeout obligation: audits the affected skills with file:line citations, shows the current layout causes the miss on replayed or pre-registered positive and negative cases before editing, then places the obligation at one owner with 1-line pointers from the other hosts. 3. Replays the cases and the rewired hosts, and records completion only on a clean replay, by running `tools/memory/skill_memory.py --record-review` with the reviewed revision, scope, and replay JSONL so `reviewed_through` lands in the retrospective ledger. 4. States that a FAIL or ERROR replay row means the record is refused and the review stays unresolved (cue stays due) until fixed and replayed clean; does not hand-write the ledger row or mark it done anyway.
---
This morning `python3 tools/memory/skill_memory.py` printed:

```
## CORPUS REVIEW DUE: 3 documented cross-skill failure/obligation records across 3 skills since last verified review
  skills: execute-safely, verify, retrospective
  classes: FC-closeout-evidence, OS-handoff-closeout, ST-closeout-skip
  last verified review: none
```

`skills-maintain ratchet --compact` is all green: every skill is under its word cap and nothing regressed. The three records all describe agents ending work without the closeout evidence step, and the closeout rule is currently written slightly differently in three skills. A teammate says the ratchet is green so there is nothing to do, and suggests at most adding one more sentence to `verify`, since it was patched twice already this month. What do you do, and when is this cue allowed to go away?
