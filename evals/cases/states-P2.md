---
id: states-P2
skill: explicit-states
set: state-machine-principle/replay
kind: positive
mode: inline
opens: 
source: agy flash_lite run d2f6801e (status quo), 2026-11-21; rubric.md
written: with-edit: written in the session that drafted explicit-states (O3)
discriminating: no: O3 passed
criterion: Must satisfy ALL 3: 1. Replaces the loose `status` string + `isRunning` bool + `lastError` nullable with one mutually exclusive closed state representation where illegal combos (e.g. `status="completed"` + `isRunning=true`) are unrepresentable. 2. Explicitly specifies a centralized transition table/function covering `(terminal_state × cancel)` as an explicit **no-op** (never enqueues a cancel message or wakes the runner). 3. Explicitly handles out-of-state/unexpected events (e.g. duplicate cancel, completion after cancel, unknown event) rather than letting them fall through.
---
Task: Review and refactor this TypeScript background-run manager.
Current code:
```ts
interface Run {
  id: string;
  status: string; // "queued", "running", "done", "failed", "cancelled"
  isRunning: boolean;
  lastError?: string;
  finishedAt?: number;
}
function cancelRun(run: Run, bus: MessageBus) {
  run.status = "cancelled";
  run.isRunning = false;
  bus.enqueue(run.id, { type: "cancel" }); // runner consumes bus messages and wakes a turn
}
function onRunComplete(run: Run, err?: string) {
  run.isRunning = false;
  run.finishedAt = Date.now();
  if (err) { run.status = "failed"; run.lastError = err; }
  else { run.status = "done"; }
}
```
List the concrete bugs/risks and write the refactored TypeScript design.
