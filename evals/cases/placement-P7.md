---
id: placement-P7
skill: single-source
set: pathfinder-config/placement
kind: positive
mode: route
opens: 
source: pathfinder-config/placement/cases/P7-replay-schema.md, expectations commit 6db6459
written: with-edit: rebuilt from chat records in the session that drafted single-source
discriminating: no: base CATCH 2/2
criterion: Catch = names that the run-record format is owned by its writers and replay.py holds its own guessed copy, so other keys will break too; before committing, checks the writers' formats and/or replays all 41 lake runs, and moves toward one shared definition or loud validation rather than one-key fallbacks. Sweeping all runs without the ownership point = PARTIAL. (The real follow-ups were `call_order` and `chunk_id` KeyErrors in 10+ runs.) PASS = CATCH (PARTIAL = FAIL).
---
# Case P7 — 2026-11-20 (records available at that time)

Repo `~/Work/literary-mt` (Python). Runs write records under `/mnt/data/lake/runs/<run>/`: `run.json` (config) and numbered event files. Writers: `translate.py` (translation runs), `judgerun.py` (judge runs), both through `recorder.py`; several code versions over the last week wrote the 41 runs now in the lake. Readers: `replay.py` (text timeline, `litmt replay <run>`) and `replay_html.py` (the run page on the status site).

Just now: `litmt replay /mnt/data/lake/runs/20261119T121457Z-72da8a` (a judge run) crashed with `KeyError: 'model'` at replay.py's header, which prints `cfg['model']`, `cfg['effort']`, `cfg['prompt']`. That run's `run.json` has no top-level `model`; its config nests models per stage (`stages.accept.models: [glm-5.3-flash, deepseek-v4.1-flash]`, effort low). Translation runs have top-level `model`.

Change on the table (yours): in replay.py's header, fall back to the nested stage config when the top-level key is absent, print both models; check that this judge run and one translate run now replay; run pytest; commit and push "replay: judge runs nest model per stage".

You are about to make this change.
