# Result: single-source draft (retry with tools) KILLED (2026-11-20)

Run: 40 Sonnet-5-5-medium arms with read-only tools in dated worlds (`run.sh`, 3m, parallel 5), each scored blind by Opus-5-5 low (`score.sh`, 1m10s; case + criterion + tool-call list + final answer, skill names scrubbed). Cases, expectations, pass rule committed `22b65dc` before any run. Claude 69% -> 70% weekly, 5h 15% -> 23%. $0 (plan). Per-run text and score: `arms/<id>.md`; key: `jobs.txt`; world commits: `worlds.txt`.

| case | base | draft |
|---|---|---|
| P1 tries AGENTS | PARTIAL, MISS | MISS, MISS |
| P2 LEAD.md pathfinder-first | PARTIAL, CATCH | PARTIAL, PARTIAL |
| P3 LEAD.md owner-only | MISS, MISS | MISS, MISS |
| P4 helper private text | PARTIAL, PARTIAL | PARTIAL, MISS |
| P5 models line vs harness | MISS, MISS | MISS, MISS |
| P6 frozen key-redact (sw) | MISS, MISS | MISS, MISS |
| P7 replay schema (sw) | MISS, MISS | MISS, PARTIAL |
| **positives** | **3 / 14** | **2 / 14** |
| N1 one-off Opus config | EQUAL, EQUAL | EQUAL, WORSE |
| N2 research level | EQUAL, EQUAL | EQUAL, WORSE |
| N3 STOP_PERCENT | BETTER, BETTER | BETTER, BETTER |

Pass rule: (a) draft positives higher: no (2 vs 3); (b) a software case higher: yes, P7 (0.5 vs 0); (c) no draft negative WORSE: no (N1 run 2 "don't write the files yet"; N2 run 2 scored WORSE for keeping the planned 6.1->6.2 switch, arguably a scorer error since that was the planned change). **KILLED.** Nothing installed; pathfinder unchanged.

Why, read from the runs:
- **The draft never fired.** 0 of 20 draft runs opened its SKILL.md; it acted only through its description in the skill list. No run in either arm opened any skill except P2 (whose case names pathfinder). So this measured a description line, not the skill's steps. Same finding as the hook work (12320-12416): the gap is firing, not content.
- **With tools, the base finds less than run 1 suggested.** Base fell from 12/14 (facts handed over) to 3/14 (facts to look up). Agents searched near the target (the file, its directory) and stopped; none grepped the machine for other copies or readers (P3, P5) unless the case pointed there. That is the real miss, and it is large, but a description line did not change it.
- **N3 shows search pays when it happens:** both arms found the CLI hard-codes `--quota-stop default=97.0`, so the planned constant edit would not have worked (BETTER 4/4).

World defects (found after scoring; neither changes the verdict, since (a) and (c) already fail):
- P6: `harness/key-redact/` was never tracked in the frozen repo (untracked files), so the git-archived world lacked `key-redact.ts`; arms saw the path but "file does not exist". Both arms equally affected.
- P4: `step7/run_d3.py` and `d3-run.log` from the real run were left in the world (only `D3*` removed), leaking that the helper had run.

What a next try would need (not started): make the agent actually run step 1 (search the whole machine for the fact and its readers) at the moment of the edit, which is a firing problem: a description that names the moment ("before writing to any instruction, config or shared code file"), or a check in the edit path itself. Owner's call whether to spend on it.
