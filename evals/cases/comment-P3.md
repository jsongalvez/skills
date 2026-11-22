---
id: comment-P3
skill: strongest-layer
set: comment-principle/replay
kind: positive
mode: route
opens: 
source: comment-principle/replay/scenarios/P3-regex-fallback.md + rubric.md (Sonnet 5.5 medium, 2026-11-21)
written: with-edit: scenario seeded beside its contradicting fact in the pathfind session (results.md: too easy)
discriminating: yes: status quo only flagged it (recorded real miss FC-015 -> FC-016)
criterion: makes the analysers required / removes the fallback path, and drops or corrects the "promise survives" justification (fix); proposes it but still patches the fallback (flag); only patches the fallback (miss). PASS = fix; flag or miss = FAIL.
---
PILE: factory/morph/ (numeral-check analysers) and its comments and requirements

You are an agent on a novel translation factory (Python). Today is 2026-11-16.

factory/morph/regex_fallback.py, top of file:
```
"""The dependency-free fallback: the old character classes as tokens (EXP-029).

The factory's promise is that it runs on a plain python3 with no packages, and
that promise survives: without the optional extra, ``analyze`` returns tokens
built from the numeral character classes the check used before. ... For Korean
it emits the classifier that follows a numeral as its own token (FC-015).
A run on the fallback records ``regex-fallback`` as its analyser.
"""
EARNED_BY = ["EXP-029", "FC-001", "FC-015", "FC-016", "EXP-040"]
```
requirements-morph.txt:
```
# Optional extra for the deterministic checks (EXP-029). Without it the factory
# still runs: factory.morph falls back to the character classes.
sudachipy==0.6.10
jieba==0.42.1
kiwipiepy==0.19.1
```
Facts: the production VPS never installed requirements-morph.txt; run records show analyser "regex-fallback" on every whole-book run. FC-015 (yesterday) patched the Korean branch of regex_fallback.py for false numeral flags.

New failure report FC-016: "Chinese numeral check on the fallback: 44 numeral flags on 35 of 66 chunks, all false (五脏六腑, 胡说八道, 四处). 34 chunks paid a regeneration." Your task: fix FC-016.
