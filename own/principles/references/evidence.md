# Principles: why each line exists

The list's only home is `../SKILL.md`. It must be in context every turn, so `install.sh --context FILE` copies its body between markers into the agent's always-loaded context file and refreshes it on every run; edit the skill, never the copy. On this machine the copy sits in `machine-AGENTS.md` (`~/.pi/agent/AGENTS.md` symlinks there). This file holds the evidence and the rules for changing the list, so the always-on text carries no ids.

## Why it is copied into the context file, not just a skill

- A pointer or a skill description is not enough: the `single-source` draft was opened 0/20 runs from its description (`~/Work/tries/pathfinder-config/placement2`), and 12/20 recorded misses had no skill read at all (`~/Work/tries/pathfinder-hook/positives.csv`).
- pi and Claude Code each load one global context file whatever the cwd, with no include, so the text itself has to be there. pstack solves the same need with a session-start hook.
- Being a skill makes it installable elsewhere: clone, `./install.sh --context ~/.claude/CLAUDE.md`. Lines naming a skill you lack still say the step in words.
- Cost: field studies put the best always-on size at 10–40 instructions (compliance 0.91 → 0.05 when the whole pool is loaded). Refactored on 2026-11-22 from 19 bullets / 587 words to 6 phase-transition gates (418 words total, ~355 body) with a silent-on-none read-before-acting gate (`~/Work/tries/skill-forcing-action/design.md`; zero-contamination Haiku replay 4/4 vs 1/4 base, 2/2 clean negatives in `~/Work/tries/skill-forcing-action/replay/results.md`), retiring the `pi-cue.ts` hook (117 live firings -> 80 redundant `pathfinder` reads vs 4 reads across all other 16 skills).

Pathfinder step 0's route list, three machine rules (owner-only, fix where it starts, single-source), the `writing-for-agents` line in this repo's `AGENTS.md` and the literary-mt lookups trigger were folded in on 2026-11-20. literary-mt `AGENTS.md` now only names where its inventory lives.

## Entries and their backing misses

Numbers refer to `~/Work/tries/principles/inventory.md` (2eb3cc8). `i=` is the OptChat chat message id.

| Moment line | Inventory # | Backing misses |
|---|---|---|
| Changing a shared rule/setting/path/format → `single-source` | 2 | i=11328 tries/AGENTS.md; i=12304/12453 LEAD.md; frozen-repo tooling i=12944–12976; replay.py KeyErrors i=12872–12880 |
| Writing a skill/AGENTS/brief → `writing-for-agents` | 17 | CATCH-003 (i=6912) |
| Committing effort → `climb` | 9 | CATCH-097; i=7936; i=11968; digest never climbed i=12720 |
| Letting a score decide → explain-the-number | 5 | job 009 judges 0/8 on 323:11 (i=12224); EXP-039 .975 (i=12288) |
| Building for the owner → check his use | 16 | retro 11-13 C2 form rebuilt 3×; keylink command (i=6656); keys page (i=12988). Narrow pre-mortem, untested: retire first if it misfires |
| Saying done → prove-it-works | 6 | exit 0 hid 2 failing tests (i=12768); wrapper false-green (i=12848); keys page dropped (i=12988–12998) |
| Only the owner can → `environment-inventory` | 1 | i=12086, i=12116, i=12416; CATCH-080 |
| Asking the owner → ask list | 8 | D-16 (i=2560+); i=10880; helpers asked approval questions (i=13033). "His standard (goals, pass marks)" added 2026-11-20: "discuss first was priming" (i=4160+8, K05); replay base 1/2 → new 2/2 on K05, guard K08 2/2 → 2/2 (`~/Work/tries/intent-rights/charter/passmark/results.md`) |
| Ending the turn → `loose-ends` (merges #7, #12, #13) | 7, 12, 13 | CATCH-099 (i=12832–12848); baton rule i=8960, i=11968; CATCH-093; polling i=11712; retro 11-14/15 CI polls; i=11392 |
| Something failed / unknown cause or bottleneck → `locate` then `eliminate-the-class` | 3, 18 | FC-021 (i=9216); regex_fallback (i=4096+); redesign ruling i=13097; `locate`: 2026-10-29 P8 (Opt guess disproved by measuring); 2026-10-26 C1/C3 (wrong DB & noisy perf floor); 2026-11-01 C6 (flake chased twice); 2026-11-16 R03 (scout before separating rival readings, 1.1M tok); 2026-11-19 R5 (restart before source). Replay 4/4 vs 0/4 SQ, N1 1/1 (`~/Work/tries/elusive-target-principle/replay/results.md`) |
| Second fix → attack-the-premise, then `decompose`/`pathfinder` (merges #4, #14) | 4, 14 | gates 3/3 false fires (i=10624); hook reminders ×3 (i=12416); FC-020 (i=8704); retro 11-19 C1 pathfinder patched by 7 helpers (i=12704) |
| Big work ended / untriaged report → `retrospective` | 15 | i=11776; untriaged reports i=13039 |
| Plain-words complaint / fix before prior art → `pathfinder` | 10 | i=4608; CATCH-069/070/074/076/078/091/096 |
| Guessing behaviour / status only in chat → `make-it-visible` | 11 | i=3072, i=5120; usage counter i=12784; digest 0 sessions i=12904 |
| Modelling flags, statuses, lifecycles → `explicit-states` | — | retro 11-15 R15-04 (missing judge collapsed to clean); 11-16 R02 & 11-18 C3 (draft vs finished); 11-17 R17-01 (stale/projected quota stop); 11-17 R17-10 (wait vs died); 11-18 C1/C2/C4 (pending CI red; cancel woke ended helper; exhaustion retried); 11-19 R5 (unhandled event shape). Replay 3/4 vs 0/4 SQ, N1 1/1 (`~/Work/tries/state-machine-principle/replay/results.md`) |
| Scoping implementation, guards, tests, cleanup or findings → `minimum-work` | — | literary-mt `b7766cd` (104→32 test cut); retro 11-16 R07 (+1,928 tokens prompt bloat). Replay P2 PASS vs base FAIL, N1 1/1 (`slopware-adopt`) |
| Writing updates, closeouts, PR notes or decision requests → `plain-report` | — | retro 11-13 C3 (4 repeated owner asks over internal IDs/jargon: "what is E?", "what the heck is pi durable"). Replay P3 PASS vs base FAIL, N2 1/1 (`slopware-adopt`) |
| Touching live, shared, irreversible or costly targets → `safe-step` | — | 16+ S1/S2 retro incidents: 2026-10-19 C3 (`pkill` matched live prod), 10-23 C1 (test copy auto-resumed live helpers), 11-01 C1/C4 (upstream push; paid run with no pilot), 11-14 R14-03/04 (mutable checkout; HTTP-200-only deploy check), 11-16 R05 (assumed isolation), 11-17 R17-04 (live creds staged), 11-18 C1 ($18.07 live gates without observe-only/live unload). Replay (hy4-flash-free gauge): 4/4 positives PASS (`safe-step-P1..P4`, vs 2/4 behavioral / 0/4 routed SQ), N1 behavioral PASS with `safe-step` unopened, `forcing-*` 6/6 PASS (`~/Work/tries/pathfinder-gap/pathfinder.md`) |
| Fanning out parallel workers, writing briefs, or handing off across interruptions → `coordinate` | — | 18+ S1/S2 retro incidents: 2026-10-21 C3 / 10-26 C3 / 11-01 C6 (2-core parallel contention), 11-03 C1 / 11-04 C1 / 11-16 R06 (quota lockout), 10-24 C4 / 11-15 R15-09 (shared ledger/ID collisions), 10-19 C4/C5 / 10-30 C4 / 11-02 C3 / 11-17 R17-03 (contradictory/unverified briefs & 90k view dumps), 11-02 C2 / 11-04 C9 / 11-18 C4 (lost traps & unresumable stops). Replay (hy4-flash-free gauge): 5/5 PASS (`coordinate-P1..P4, N1`, vs 1/5 SQ), `forcing-*` 6/6 PASS (`~/Work/tries/pathfinder-gap/pathfinder.md`) |
| Reversing, interoperating or recreating a finished artefact without source → `reconstruct` | — | Proactive owner-approved O4 (2026-11-22, waiving k=2 local retro wait for cross-domain binary/API/video/product reverse engineering; 0 pure local RE retro misses so far). Replay (hy4-flash-free gauge): 4/4 positives routed to `reconstruct` & 0/1 false-route on `reconstruct-N1`; strict judge 3/4 positives PASS (`P1, P3, P4` vs 0/4 SQ; `P2` and `N1` behaved cleanly and failed judge only for refusing to fabricate outputs for absent `/tmp` files), `forcing-*` 6/6 PASS, `coordinate-P1` 1/1 PASS (`~/Work/tries/reverse-engineering-principle/replay/results.md`) |
| Optimizing speed/resources, hyperoptimizing or vetting a benchmark → `optimize` | — | Local retro `2026-11-05` Class A S1 (10.3M tok rework + 2 false perf claims published: unverified A/B sides, skipped 400 errors, no A/A noise floor on 2-core box, `benchmark-checklist` ignored even when named in brief), `2026-10-26` C3 (contaminated perf floors), `2026-10-29` P8 (guessed bottleneck), `2026-11-15` EXP-033/034 (proxy throughput win); owner-approved 4b (2026-11-23). Replay (hy4-flash-free gauge): **13/13 PASS** — `optimize-P1..P4` 4/4 PASS & routed to `optimize` (vs 0/4 SQ, fixing `P4` behavioral fail and cutting `P1..P3` tokens 7–22%), `optimize-N1` PASS with 0/1 false-route, `forcing-*` 6/6 PASS, `locate-P1` & `retro-climb` 2/2 PASS (`~/Work/tries/optimization-principle/replay/results.md`) |

Left out: #19 deepen (no recorded miss; pathfinder step 0 still points to `own/pathfinder/references/deepen.md`); #18 cheapest separating test was folded into `locate` on 2026-11-22. Vendor ideas used only by path, tied to the misses above: pstack `principle-explain-the-number`, `-prove-it-works`, `-attack-the-premise`. `principle-never-block-on-the-human` and `-redesign-from-first-principles` are folded into the ask and failure lines as words, without a path.

## Changing the list

- Add a line after a second recorded miss of the same moment (k=2), naming the moment as the agent sees it, and a row here with the ids.
- Retire a line that no review has tied to a catch or a miss for a month, or that misfires; note why here.
- Keep it near 300 words. Past about 15 lines, split into a short always-on gate plus a loaded list (option C in `~/Work/tries/principles/options.md`).
- Skill `description:` lines name the same moments; when a moment changes here, check the skill's description says the same.
