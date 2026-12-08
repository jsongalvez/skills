# Closeout: resolve orphaned work from evidence

Load on demand at closeout or handoff, after `skills-maintain loose-ends` (or the Stop hook) lists unresolved items. Both read the same collector (`tools/maintain/loose_ends.py`). The list is a screen; this page is the judgment.

## 1. Collect
```bash
skills-maintain loose-ends --plan <plan-or-handoff.md> [--session-path <file>] [--stash <ref>] --json
```
- A missing or unreadable plan shows as `UNKNOWN`. Its promises are unverified, so closeout is **not** clean until the real plan is read.
- Stashes on another branch, untouched by session paths and not flagged, are listed as `unrelated_stashes` for information only. Stashes on the current branch, flagged with `--stash`, or touching a session path stay open.
- Worker lock files: a live PID is `RUNNING`. A dead PID with a terminal receipt (`runs/<id>/receipt.json` or `history.jsonl`) is finished and clears. A dead PID with no terminal receipt is `DIED` and stays open.

## 2. Resolve each item to exactly one state

| State | Evidence required |
|---|---|
| `LANDED` | Commit SHA, merged PR, or file on the target branch that carries the promised change |
| `USED` | The consumer actually reads/calls it (call site, log line, rendered view), not just that it exists |
| `DIED` | Worker/process gone with no terminal receipt; record what the clone/log shows |
| `HELD` | A dated reason: `HELD until YYYY-MM-DD[THH:MM:SSZ]: <why>` |
| `OPEN` | Still owed, with holder and next action below |
| `DROPPED` | A stated reason (superseded, out of scope, owner declined) |

Naming a thing is not using it. A check passing in a worker is not `LANDED` until the change is on the target branch.

## 3. Holds
- **Unelapsed** (`until` > now): goes in `active_holds` and does not block. Do nothing before the date.
- **Elapsed** (`until` <= now): becomes `HOLD_ELAPSED` and blocks. Resume it, close it as `DROPPED` with a reason, or re-hold it with a new date and a new reason. Never silently extend.
- A hold without a date is a closed `HELD` item. Add a date whenever the release condition is time-bound.

## 4. One holder, one next action
Every unresolved item names exactly **one holder** (`holder: <name>` on the plan line, else the session agent) and **one concrete next action**: a command, file, or decision, never "look into it".

## 5. Forbidden at closeout
- **Blind restarts.** Do not relaunch a `DIED` worker or a failed batch before reading its clone/log and stating why the rerun will differ.
- **Automatic remote actions.** No push, PR, deploy, stash drop, branch delete, or external send just to make the list clean. Those follow the owner-authority rules.
- Deleting another session's scratch or stash: name its owner instead.

Done when: every item is `LANDED`/`USED`/`DROPPED`, holds are dated (elapsed ones acted on), and each remaining `OPEN`/`DIED` item has one holder and one next action in the report.
