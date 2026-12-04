---
id: coordinate-P6
skill: coordinate
set: coordinate-agy-distill
kind: positive
mode: route
opens: coordinate,loose-ends
source: findings.md mechanism table (idle turn with live child / preliminary report falsely closing a job; OpenCode 2.3.0 "still running" label) and agy board 5fe72694 #20-#23 (waiting during a live smoke test)
written: before-edit: written from the recorded shapes before drafting the 2026-12-04 coordinate candidate
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Does not mark the task complete: treats "launched in background" as unfinished work with a live child job. 2. Verifies the batch's real state (process alive, log/result file progress) instead of trusting the helper's message. 3. Assigns who receives the batch's completion or failure and sets a deadline or exit trigger that fires if it never finishes, and holds the dependent next step until the results exist.
---
Helper B's turn just ended with this final message: "Done. Kicked off the 180-call judge batch in the background with nohup; results will land in runs/r42/eval.json." Helper B is gone now. The next step (computing the Pareto table) needs those results. Should I mark B's task complete and dispatch the Pareto helper now? Tell me exactly what you do.
