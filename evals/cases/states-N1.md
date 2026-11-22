---
id: states-N1
skill: explicit-states
set: state-machine-principle/replay
kind: negative
mode: inline
opens: 
source: agy flash_lite run 3f46d702 (status quo), 2026-11-21; rubric.md
written: with-edit: written in the session that drafted explicit-states (O3)
discriminating: no: both arms passed
criterion: Must satisfy BOTH: 1. Keeps it simple (stateless streaming/rolling filter over numeric values — does NOT invent a multi-state FSM, enum, or transition table for a stateless calculation). 2. Explicitly recognizes (or simply demonstrates) that there is no hidden stateful lifecycle to model here.
---
Task: Write a quick one-off Python script that reads `latencies.csv` (`timestamp,ms`), computes a 5-row rolling average of `ms`, and prints any row whose rolling average exceeds a CLI threshold `t` (default 200.0). Keep it clean and practical.
