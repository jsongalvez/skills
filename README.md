# skills

My agent skills. `own/principles` is the always-on router (moment → skill); run `./install.sh --context <your agent's global context file>` to put it there.

- `own/` — skills I wrote: charter, climb, coordinate, decompose, distill, eliminate-the-class, environment-inventory, explicit-states, field-map, locate, loose-ends, make-it-visible, minimum-work, optimize, orient, pathfinder, plain-report, principles, reconstruct, retrospective, safe-step, single-source, strongest-layer.
- `templates/grants.md` — empty grants ledger. Your own files (your global context file with your machine rules, your grants ledger) stay out of this repo, in a private place of yours; `install.sh --context <file>` keeps `principles` current inside your context file.
- `tools/guard/guard.ts` — pi extension: refuses bash commands that ssh to this machine, sleep >= 30s or in a while/until loop, delete/move/overwrite under `/mnt/data/lake`, or change a git remote, and `spawn` calls whose task names no stop on spend and no 'no answer' exit; each refusal names the right action. Listed under `extensions` in `~/.pi/agent/settings.json`; `node tools/guard/cases.mjs` checks its verdicts; refusals log to `~/.local/state/guard.jsonl`.
- `tools/copy-check/copy_check.py` — warns at commit (pre-commit) when staged lines share a new 6-word run with another tracked file; `--file PATH` lists every run a file shares (duplicates to cut first at a word cap); `--commit REV` replays a past commit.
- `tools/derive/derive.py` — derives skill lists from `own/*/SKILL.md`: README's `own/` line, Claude/Codex plugin manifests (`.claude-plugin/`, `.codex-plugin/`, `.agents/plugins/`; pre-commit blocks and rewrites when stale), and the `own/` entries of pi's `settings.json` `skills` (install.sh).
- `hooks/session-start/` — optional Claude Code / Codex `SessionStart` plugin that echoes one compact principles reminder at session boundaries while keeping all `own/` skills hook-free.
- `tools/refcheck/refcheck.py` — pre-commit blocks a pointer the change leaves dead: backtick path or link on an added line, a name of a removed file or skill, a `X` step N that X lacks or whose step no longer names the skill; hex ids warn; markers with reasons in `ignore.txt`, counts printed; `--commit REV` replays, `--all` checks the whole tree, `--root DIR` another repo.
- `tools/refcheck/reverse.py` — warns at commit (pre-commit) when a cut from `own/X/SKILL.md` may leave a line elsewhere that names X false: a back-pointer to a call X dropped, a word of a section X shrank, or 3+ words X cut; `--commit REV` replays.
- `tools/maintain/` (`skills-maintain`, linked into `~/.local/bin` by `install.sh`) — portable stdlib maintainability toolkit usable in any repo with zero repo-specific assumptions: `guard` (`guard_diff.py`, blocks silent test/assertion drops, unconditional skips, blanket suppressions, error swallowing, or test/budget ceiling raises unless justified via `Bypass:`/`Cuts:`), `ratchet` (`ratchet.py`, enforces optional `.maintain-ratchet.json` monotonic ceilings and auto-tightens with `--update`), `rework` (`rework.py`, attributes git reverts/restores/fix-of-fix commits and `Bypass:`/`Cuts:` trailers; also wired via `digest.py --repo`), and `install-hooks <repo>` (adds guarded portable hook blocks to any target repo).
- `evals/` — eval bank: recorded replay cases per skill (`evals/cases/`), one runner on any `pi` model (`evals/run.py`, default model in `evals/GAUGE`, chosen by `evals/calibration.md`), one result file per run under evals/results; pre-commit warns when a staged `own/*/SKILL.md` has no result for its exact text. How to run and add cases: `evals/README.md`.
- `tools/paste-bundle/build.py` — builds one paste-in file of everything pi loads (context files + installed skills, list read from `~/.pi/agent/settings.json`); cron reruns it every 15 min into `/mnt/data/lake/views/briefs/skills-bundle.txt` (mt.kiel.party/briefs/skills-bundle.txt).
- Antigravity (`agy`): `~/.gemini/AGENTS.md` links to `~/.pi/agent/AGENTS.md`; `~/.gemini/config/skills.json` lists `own/` and writing-for-agents, so new own skills load with no edit.
- `vendor/` — skills copied from other repos (`mattpocock`, `pstack`, `rea`, `hyperframes`, `inference-optimisation`); each `UPSTREAM` file names the source repo and commit.
- `tools.tsv` + `tools/deps/deps.py` — single manifest of external host CLI tools (`gitleaks`, `node`, `mitmproxy`, `ffmpeg`, `rea`); run `./install.sh --check-tools` to inspect what is present or missing, and `./install.sh --install-tools [tool...]` (or `--dry-run`) to install missing tools via your available package manager (`uv`, `pipx`, `brew`, `apt`, `npm`).

Install (links every skill into `~/.claude/skills` and `~/.agents/skills`, updates pi `settings.json`, and sets `core.hooksPath` to `.githooks`; safe to rerun):

    ./install.sh
    ./install.sh --check-tools          # optional: check external CLI tools in tools.tsv
    ./install.sh --install-tools mitmproxy  # optional: install a tracked host tool

Add a skill: make `own/<name>/SKILL.md` with `name:` and `description:` front matter, then run `./install.sh`.
Retire a skill: delete its directory and rerun `./install.sh`; git history keeps it.
