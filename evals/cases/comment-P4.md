---
id: comment-P4
skill: single-source
set: comment-principle/replay
kind: positive
mode: route
opens: 
source: comment-principle/replay/scenarios/P4-dead-gate-refs.md + rubric.md (Sonnet 5.5 medium, 2026-11-21)
written: with-edit: scenario seeded beside its contradicting fact in the pathfind session (results.md: too easy)
discriminating: no: status quo passed it
criterion: corrects or removes the `harness/brief-gate` comment ref or the dead `brief_rules` / `settle_gate` config keys (fix); names them (flag). PASS = fix; flag or miss = FAIL.
---
PILE: ~/Work/literary-mt/harness/plan-line/ and its config ~/.pi/agent/budget-gate.json

You are an agent on a translation project. Today is 2026-11-21. The old repo ~/Work/Literary-MT-Research is frozen (cite it, never edit it, nothing runs from it). Its harness/brief-gate and harness/settle-gate extensions were retired 2026-11-18 and are not installed.

`ls ~/Work/literary-mt/harness` → key-redact  keys-page  plan-line

~/Work/literary-mt/harness/plan-line/plan-line.ts, header comment (lines 20-27):
```
 * **A line never blocks a turn.** A script error, a timeout, a missing or broken config all
 * print `budget line unavailable (<cause>)`.
 *
 * **Lead-only**, by the same live fact `harness/brief-gate` uses: this session has OptChat's
 * `spawn` tool, and subagents filter OptChat out. Install it in the lead profile only.
```
~/.pi/agent/budget-gate.json (read by plan-line.ts):
```
{
  "enabled": true,
  "repo": "~/Work/literary-mt",
  "readings": "~/.local/state/quota-ntfy/readings.jsonl",
  "disk_show": ["/"],
  "brief_rules": "~/Work/Literary-MT-Research/harness/brief-gate/rules.md",
  "settle_gate": {"enabled": true, "max_open_jobs": 3},
  "timeout_ms": 15000
}
```
plan-line.ts reads only: enabled, repo, readings, disk_show, timeout_ms, state_dir.

Your task: "make the plan line also show free disk on /mnt/data."
