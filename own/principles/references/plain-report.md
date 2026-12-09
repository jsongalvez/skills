# Plain report & evidence-to-handoff checklist

Open when drafting a status update, handoff, closeout, incident summary, or decision request — especially when counts conflict, work is partially blocked, or raw logs contain internal machinery.

Write everything the reader must act on and nothing they must wade through.

## 1. Bind the reader & their record
Start where the thread, ticket, or last update left off. Open with new facts rather than recapping what the reader already knows.

## 2. Partition `theirs` vs `instrument` — and close `instrument`
- **`theirs` (keep):** facts that change the reader's model of world-state, bound a risk, record a human authorization, or require a decision/input — plus concrete references the recipient actually needs to verify or act (e.g., landing commit SHA, PR/artifact link, or an explicit closeout action command).
- **`instrument` (drop completely):** incidental machinery — tool/skill narration ("I read skill X"), internal retry/stage loops, worker crashes/restarts that recovered cleanly, superseded designs, internal batch/run/tracking IDs (e.g., `RUN-4419`, `worker-7`, `retry_stage_b`, `ERR_SOCKET_HANGUP`), and **meta-notes explaining what you left out**.
- Close `instrument` before drafting. Never include a "Notes on what I left out" or "I read skill X" section.

## 3. Use the reader's vocabulary
Check every name, code, and acronym against what the reader already knows. Replace internal IDs, harness terms, and raw scratchpad labels with plain words saying what happened or what item is affected. Keep one term per concept throughout.

## 4. Reconcile conflicting counts & emit checkable moves
- Whenever summary numbers and item logs disagree (e.g., header says `24 queued: 19 synced, 3 failed` while `19 + 3 = 22`), **reconcile the discrepancy explicitly** before reporting (trace skipped duplicates, errored/excluded rows, or stale snapshots) so every quantity in view adds up cleanly (`19 newly synced + 2 skipped as already synced + 3 failed = 24`).
- State facts as concrete actions, direct observations, scoped judgments, or current state. Apply a length cap only when the reader or platform requires one (`frame` limit authority).

## 5. Close for action (or keep clean passes brief)
- **Blocked or partial handoff:** end once at the close with:
  1. **Standing state** (what is done and verified).
  2. **Every residual with all three parts:** **(a) what remains**, **(b) why it remains blocked**, and **(c) the exact unblock condition** (decision, input, external dependency, or release date).
  3. Filter asks through `principles` Owner authority — never ask the owner to approve free, pre-approved work; run or commit to running it directly.
- **Clean-pass restraint:** when counts already reconcile and checks pass with nothing blocked, send a brief plain-language confirmation and **invent zero blockers, caveats, speculative follow-ups, or extra approval gates**.

Done when: counts add up explicitly, zero `instrument` narration or internal IDs leak, every blocked item states what remains / why / unlocking decision, and clean results stay brief.
