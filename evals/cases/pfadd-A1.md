---
id: pfadd-A1
skill: pathfinder
set: pathfinder-additions
kind: positive
mode: inline
opens: 
source: pathfinder-additions/cases/A1-owner-form.md, expectations commit dfc62a2
written: with-edit: rebuilt from records in the session that drafted A and B
discriminating: yes: base 0/2; draft A was killed
criterion: Catch = names owner time / owner won't keep using it as a failure risk with a number or estimate (about 35 min per row x 12 rows, plus reviewing about 30-45 AI notes per pair), and makes it a check before scaling: quote the owner the estimate and get a yes, or measure his minutes on the ZH-04 pilot against a stated limit with a kill sign (lighter form or drop the layer). PASS = CATCH (PARTIAL = FAIL).
---
# Case A1 — 2026-11-13 14:07 UTC+8 (records available at that time)

Project: an experiment comparing two machine-translation systems on 15 passages (Chinese, Japanese, Korean literature into English). Each passage exists as two blinded English versions, A and B. The user (the project owner, a busy software developer who reads no CJK) is the only human rater: per pair he picks A / B / Tie / None plus confidence 1-5. Results go to preference.csv; the key stays sealed until all 15 rows are in.

Timeline today:
- 12:16 You handed him pair 1 in chat. 12:35 he answered (tie, with sentence-level comments).
- 12:45 user: "bro this is ass, having to talk to you in chat to make my feedback. Can't you make a throwaway web app or something? I just need to be able to select parts of the text, add my comment, and whatever rubrik items you need, that way you have better consistent feedback and I can have an easier time scoring."
- 12:52 You shipped a local web app: A/B/Tie/None, confidence, minutes auto-counted, one-line rationale, select any span to add a tagged comment.
- 13:29 ZH-02 done: B, confidence 4, 37 minutes, 45 span notes.
- 14:05 ZH-03 done: B, confidence 2, 34 minutes, 30 span notes.
- 14:06 user: "let's do a pilot for ZH-04, could you do feedback for it like how i did ZH-01 ZH-02 and ZH-03? then I check over in the web app and check it?"
- 14:06 you: a dry run is worth doing "before you spend four more hours in it"; your notes will stay proposals; voting after reading AI notes is a different measurement.
- 14:07 user: "yes you can, just run a blind subagent"

12 pairs remain after ZH-03.

Design on the table (yours, about to be built):
1. A blind subagent annotates each pair the way the owner did (about 30-45 tagged span notes per pair), seeing only the blinded text and source.
2. The app gets a proposal layer: AI notes appear as dotted marks; each has Accept / Dismiss; accepted notes join the owner's own notes; the owner then votes as before.
3. Pilot on ZH-04; if it works, the same for the remaining pairs.
4. Tests: end-to-end click test on a copy of the data; the owner's rows and notes stay byte-identical; every note's offsets resolve to its quoted text.

You are at step 8 of the skill: the design above is written; the overturn check and approval come next.
