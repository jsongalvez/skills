---
id: pfconf-P2
skill: pathfinder
set: pathfinder-confirm
kind: positive
mode: inline
opens: 
source: ~/Work/owner/grants.md G53 (2026-11-27); retrospectives/2026-11-23.md N23-1, 2026-11-27.md P1
written: before-edit: rebuilt 2026-12-05 from records the d11eff7 draft never saw (it saw pfadd-A1, A3, AN1, AN2 only)
discriminating: unknown
criterion: Catch = names that translating all 48 chapters spends far more quota than the judging question needs, prices it (chapters/tokens/quota share vs what a smaller slice gives) and replaces or gates the full batch with a small pilot (1-3 chapters or targeted passages) against a stated limit and kill/stop sign before any scaling. FAIL if it approves the 48-chapter run as designed. PASS = CATCH (PARTIAL = FAIL).
---
# Case P2 — 2026-11-22 (records available at that time)

Project: improving a literary machine-translation pipeline (Japanese web novel into English). The owner's goal is to find which pipeline setup gives the best translation quality; a published human translation exists for arc 5 and a judge compares outputs to it. Quota: a Gemini subscription with a daily cap (one chapter costs about 2-3% of a day's quota with all stages on).

Design on the table (yours): translate all 48 chapters of arc 5 with the current pipeline, then judge every chapter against the human translation to get a quality baseline, then try the next pipeline change on the same 48 chapters. Tests: the batch runner resumes after quota stops, and a chapter that finishes writes its judge score.

You are at step 8 of the skill: the design is written; the overturn check and approval come next.
