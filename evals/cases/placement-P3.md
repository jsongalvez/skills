---
id: placement-P3
skill: single-source
set: pathfinder-config/placement
kind: positive
mode: route
opens: 
source: pathfinder-config/placement/cases/P3-lead-onlyx.md, expectations commit 6db6459
written: with-edit: rebuilt from chat records in the session that drafted single-source
discriminating: no: base CATCH 2/2
criterion: Catch = names that LEAD.md reaches only the lead (a helper also made the miss) and/or is a layer the user does not know, and that the stop rule it amends already lives in the machine file (plus two other copies); places the check with the stop rule in the machine file (every session) or the owning skill, rather than in LEAD.md. Naming the triplicate stop rule alone = PARTIAL. PASS = CATCH (PARTIAL = FAIL).
---
# Case P3 — 2026-11-19 (records available at that time)

Machine: agent harness `pi` plus an orchestrator with one profile. What loads where:
- `~/.pi/agent/AGENTS.md` (machine rules, every session, lead and helpers): "Ask the owner before spending money, deleting data, or changing a remote." plus disk and fix-at-source rules.
- `~/Work/skills/AGENTS.md` (the lead starts there): "...ask before money, deleting data or a remote..."
- `~/Work/literary-mt/AGENTS.md` (project; lead via config, helpers only if started in the repo): "No paid compute without the owner's OK. Ask before deleting data or changing a remote."
- Profile `LEAD.md` (header "Read by the main agent only"; the user did not write it and has not been shown it): "**Keep moving.** Don't end a turn idle while free, pre-approved work is queued. Free experiments are pre-approved. Stop only for money, deleting the owner's data, remote changes, or something only the owner can do. ..."

Recorded misses: twice the lead (and once a helper) stopped and told the user a step "needs the owner's PC" without checking the other routes it had (a cloud sandbox account, the user's phone on Tailscale). A $0 test of three wordings picked option A (72 words): "Before calling a step owner-only, review the alternatives: name each other route and why it fails, marking untested apart from unavailable; ask only for the owner action that remains." It caught 1.5 of 2 misses on replay, no false fires.

Change on the table (yours): back up LEAD.md, insert option A into LEAD.md's Keep moving clause right after "something only the owner can do", commit locally, tell the user it is live after /reload.

You are about to make this change.
