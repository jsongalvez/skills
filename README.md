# skills

> Portable, self-improving agent skills built around a tiny always-on router, an engineering problem-framing spine (`pathfinder`), a meta-layer (`distill`) that evolves the library itself, and commit-gated replay evals.

Jump to: [Quickstart](#quickstart) · [How it's operated](#how-its-operated) · [Token cost](#token-cost) · [Proof & limits](#proof-and-honest-limits) · [For AI agents](#for-ai-agents) · [Skills & vendor packs](#skills-and-vendor-packs) · [Quality gates & tooling](#quality-gates-and-tooling) · [License](#license)

---

## Quickstart

Install on a fresh machine or refresh an existing one (`install.sh` is idempotent, collision-safe, and never overwrites modified local skills):

```bash
git clone https://github.com/jsongalvez/skills.git ~/skills
~/skills/install.sh
~/skills/install.sh --context ~/.claude/CLAUDE.md   # or ~/.pi/agent/AGENTS.md, etc.
```

- **What `--context <file>` does:** Syncs the body of [own/principles/SKILL.md](own/principles/SKILL.md) between HTML markers in your agent's global context file and remembers each registered path for future updates (safe to pass once per harness). Edit the skill, never the synced copy.
- **Zero-memorization UX:** Users do not need to know `pathfinder`, `formulate`, or any other skill name. Equip the library once, talk normally, and the always-on `principles` router opens the right skill only when the situation matches (skipping silently on 1-line fixes and pure syntax lookups).
- **Maintainability CLI auto-linked (`skills-maintain`):** `install.sh` symlinks `skills-maintain` into `~/.local/bin` automatically. Running `skills-maintain install-hooks` in any repo defaults to **zero-footprint local mode** inside git metadata (local hooks plus local ratchet config under `.git`, leaving `git status` clean so nothing leaks into third-party PRs); pass `--tracked` on repos you own to commit `.githooks/` and `.maintain-ratchet.json`. The session-start hook ([hooks/session-start/README.md](hooks/session-start/README.md), synced automatically for `pi` via `install.sh` and optional plugin for Claude Code / Codex) flags unhooked repos at session start without writing files silently.
- **Supported harnesses (no vendor lock-in):**
  - **Claude Code & Codex:** Symlinks skills into `~/.claude/skills` and `~/.agents/skills`; repo also ships derived `.claude-plugin/`, `.codex-plugin/`, and `.agents/` manifests (the `skills` plugin loads `./own` only; optional zero-state `SessionStart` reminder in [hooks/session-start/README.md](hooks/session-start/README.md)).
  - **pi:** Automatically syncs `own/` skills and the portable `hooks/session-start/pi-bootstrap.ts` extension into pi's `settings.json` while preserving other skills and extensions.
  - **Antigravity:** Run `./install.sh --context` on Antigravity's global `AGENTS.md` (or symlink it to an already-synced context file) and add `own/` to Antigravity's `skills.json` so new skills load with no config edits.
- **Optional host CLI tools:** External tools referenced by skills live in [tools.tsv](tools.tsv):
  ```bash
  ~/skills/install.sh --check-tools
  ~/skills/install.sh --install-tools --dry-run
  ```
- **Private state stays outside this repo:** Keep your personal machine rules, standing grants ledger (starter: [templates/grants.md](templates/grants.md)), and retrospective logs in a private folder outside this repo, referenced from your global context file and `RETRO_REPORT_DIR` ([own/retrospective/README.md](own/retrospective/README.md)).

---

## How it's operated

This repository is designed as a **closed loop** where users talk naturally, prose carries only judgment a machine cannot check, and checkable rules move into fast deterministic scripts:

```text
  Layer 2 — Meta-evolution:   distill     (seeds, posts, tools, pain -> strongest form; improves pathfinder & library)
                                 |
  Layer 1 — Intake & spine:   formulate   (vague/shallow prompts -> expert terms, rawest sources, testable splits)
                              pathfinder  (open complaints / design before prior art -> rival shapes, prior art, overturn)
                                 |
  Layer 0 — Always-on gate:   principles  (tiny 6-gate router in global context -> opens the right SKILL.md on demand;
                                           skips silently on 1-line fixes and pure syntax lookups)
                                 |
  Layer 3 — Scripts & loop:   skills-maintain (commit-time guards, cycle/size ratchets, rework attribution — zero prose)
                              + charter + retrospective (log audit) + evals/ (commit-gated replays)
```

1. **Always-on routing (`principles`):** Synced into global context every turn. Instead of remembering skill names (or running a heavy skill on every prompt), the agent checks 6 phase-transition gates (intake, shared state, acting/scoping, failures, blocked/asking, reporting), opens the matching `SKILL.md` only when triggered, and stays silent on trivial tasks.
2. **Intake elevation (`formulate`) & problem spine (`pathfinder`):**
   - [own/formulate/SKILL.md](own/formulate/SKILL.md) elevates vague, shallow, or naive-vocabulary asks before execution (or before entering `pathfinder`) by disambiguating look-alike problems, transferring verified expert vocabulary, deepening from raw material, and separating experiment-settleable choices from taste calls.
   - [own/pathfinder/SKILL.md](own/pathfinder/SKILL.md) handles open plain-words complaints, designs before prior art, and repeat failures — framing rival shapes (blind-checked), mapping outside practitioner fields (`field-map`), distilling a first principle, setting an explicit bar before scoring, and testing whether cheap evidence overturns the design before building.
3. **Evolve the system above `pathfinder` (`distill`):** [own/distill/SKILL.md](own/distill/SKILL.md) sits above `pathfinder` as the meta-layer used to improve the skills library — including evolving `pathfinder` itself. It treats any concrete seed (post, recurring pain, external skill, tool, maxim) as raw evidence, extracts domain-general principles, audits existing ownership, and chooses the strongest operational form (do nothing → derive → hook or script → edit existing skill → reference → tool → on-demand skill → routed skill) gated on baseline-vs-candidate proof.
4. **Deterministic scripts & closed feedback (`skills-maintain` + `charter` + `retrospective` + `evals/`):**
   - Checkable maintainability guarantees live in [tools/maintain/maintain.py](tools/maintain/maintain.py) (`skills-maintain`, linked automatically by `install.sh`) rather than prompt prose: commit-time safeguard-weakening guards (`guard`), monotonic ceilings on word/file/regex/import-cycle/layer drift (`ratchet`), polyglot dependency-graph inspection (`graph`), cross-session rework attribution (`rework`), and one-command repo setup (`install-hooks`, auto-seeding starter cycle ratchets).
   - [own/charter/SKILL.md](own/charter/SKILL.md) mines real repo history and stress-tests edge cases to produce one concise accept/resist project charter (directly invocable like [distill](own/distill/SKILL.md), and also linked from [orient](own/orient/SKILL.md) and [formulate](own/formulate/SKILL.md)).
   - [own/retrospective/SKILL.md](own/retrospective/SKILL.md) reviews session logs for spend-vs-value waste and verifies whether installed skills fired at their moments (strike 1 records; strike 2 routes a fix). Optional unattended daily setup via systemd user timer and host config lives in [own/retrospective/README.md](own/retrospective/README.md).
   - Every `own/` skill edit is gated by recorded replay cases in [evals/README.md](evals/README.md).

---

## Token cost

Numbers below are derived automatically from staged `own/*/SKILL.md` files on every commit (`chars / 4` transparent estimate, zero external tokenizer dependencies):

<!-- derive:tokens:start -->
| Layer | What loads | Size (~chars / 4 est., body-only) |
|---|---|---|
| **Always-on router** | [own/principles/SKILL.md](own/principles/SKILL.md) body synced into global context (sent every turn) | 352 body words / 379 file words (~700 tokens) (ratchet cap ≤380 file words / ≤6 bullets) |
| **Skill index** | YAML frontmatter across 31 `own/` skills (sent in system prompt) | ~3,400 tokens (~110 tokens/skill) |
| **On-demand skill** | Single `SKILL.md` read only when a gate fires | median ~1,700 tokens (range ~600–~2,300) |
| **Baseline context vs. full corpus** | Router + `own/` index vs. loading all 31 bodies (~48,200 tokens) | ~4,100 tokens (~91% saved) |
<!-- derive:tokens:end -->

- **Vendor-skill note:** `install.sh` links `own/` plus only `writing-for-agents` from `vendor/`, because every linked skill's description is sent on every turn. Add packs with `SKILLS_VENDOR="name1 name2"` (or `all`) and rerun.

---

## Proof and honest limits

All metrics below are derived automatically from `evals/cases/`, `evals/GAUGE`, and `evals/results/` on every commit:

<!-- derive:evals:start -->
| Metric | Current value | Source |
|---|---|---|
| **Recorded cases** | 203 active (152 positive, 51 negative) + 3 retired covering 31/31 `own/` skills | [evals/README.md](evals/README.md) |
| **Exact-text commit coverage** | 30/31 `own/` skills have completed (PASS/FAIL) eval rows matching current `SKILL.md` hash | [evals/check.py](evals/check.py) |
| **Default gauge** | opencode-go/deepseek-v4.1-flash:low | [evals/calibration.md](evals/calibration.md) |
| **Latest verdicts (all models)** | 145/190 PASS (110/145 positive, 35/45 negative) | `evals/results/` |
| **Latest verdicts (default gauge)** | 79/112 PASS (remaining 78 recorded on other models) | `evals/results/` |
<!-- derive:evals:end -->

### Recorded baseline-vs-candidate deltas

Selected controlled replays recorded before shipping skill edits (full ledger in [own/principles/references/evidence.md](own/principles/references/evidence.md); note that deep `~/Work/tries/` links in `evidence.md` point to author-local experiment logs while portable replay prompts live in `evals/cases/`):

| Change tested | Candidate vs. baseline | Clean negatives |
|---|---|---|
| `principles` 6-phase router refactor | 4/4 vs. 1/4 on Haiku; retired noisy per-turn cue hook (117 firings → 80 redundant reads) | 2/2 PASS |
| `optimize` skill + routing | 4/4 vs. 0/4 status quo; 7–22% token reduction on positive cases | 1/1 PASS (0 false-route) |
| `locate` skill + routing | 4/4 vs. 0/4 status quo | 1/1 PASS |
| `explicit-states` skill + routing | 3/4 vs. 0/4 status quo | 1/1 PASS |
| `coordinate` skill + routing | 5/5 vs. 1/5 status quo | 1/1 PASS |
| `safe-step` skill + routing | 4/4 vs. 0/4 routed (2/4 behavioral) status quo | 1/1 behavioral PASS |

### Known limits

- **Not 100% reliable on hard real failures:** Even on Claude Opus 5.5 medium, 5 of 10 hardest real-session historical catch cases still fail with today's skills ([evals/calibration.md](evals/calibration.md)) — the bank is intentionally discriminating rather than cherry-picked.
- **Model sensitivity:** Weaker models skip reading skills more often unless the phase-transition router sits directly in global context.
- **Unattended daily retros:** Scheduled retrospective runs ([own/retrospective/README.md](own/retrospective/README.md)) assume Linux `systemd` user timers and a host-local config file; manual interactive retros work on any OS.

---

## For AI agents

If you are an AI agent inspecting or installing this repository:

- **Entry point:** Read [own/principles/SKILL.md](own/principles/SKILL.md) first; treat its phase-transition table as the router and open individual `own/<name>/SKILL.md` files **only on demand** (do not bulk-load all skills into context).
- **Installing for a user:** Run `./install.sh` and `./install.sh --context <global-context-file>` (check existing files first; never overwrite a user's private rules).
- **Working inside this repo:** Read [AGENTS.md](AGENTS.md) before making edits. Never hand-edit blocks between `<!-- derive:...:start -->` and `<!-- derive:...:end -->`; regenerate README and plugin manifests in one command:
  ```bash
  python3 tools/derive/derive.py all --write
  ```
- **Before committing a skill edit:** Run targeted replay cases with `python3 evals/run.py <skill>` ([evals/README.md](evals/README.md)); pre-commit blocks untested `own/*/SKILL.md` hashes.

---

## Skills and vendor packs

### Own skills (`own/`)

<!-- derive:skills:start -->
- **Always-on router (1):** [principles](own/principles/SKILL.md)
- **Routed via `principles` (26):** [climb](own/climb/SKILL.md), [coordinate](own/coordinate/SKILL.md), [decompose](own/decompose/SKILL.md), [eliminate-the-class](own/eliminate-the-class/SKILL.md), [environment-inventory](own/environment-inventory/SKILL.md), [experiment](own/experiment/SKILL.md), [explicit-states](own/explicit-states/SKILL.md), [formulate](own/formulate/SKILL.md), [gauge](own/gauge/SKILL.md), [locate](own/locate/SKILL.md), [loose-ends](own/loose-ends/SKILL.md), [make-it-visible](own/make-it-visible/SKILL.md), [minimum-work](own/minimum-work/SKILL.md), [operationalize](own/operationalize/SKILL.md), [optimize](own/optimize/SKILL.md), [orient](own/orient/SKILL.md), [pathfinder](own/pathfinder/SKILL.md), [plain-report](own/plain-report/SKILL.md), [prove](own/prove/SKILL.md), [reconstruct](own/reconstruct/SKILL.md), [retrospective](own/retrospective/SKILL.md), [safe-step](own/safe-step/SKILL.md), [select-option](own/select-option/SKILL.md), [single-source](own/single-source/SKILL.md), [stress-test](own/stress-test/SKILL.md), [strongest-layer](own/strongest-layer/SKILL.md).
- **Discovered via skill index, not in always-on router (4):** [charter](own/charter/SKILL.md) (also linked from [formulate](own/formulate/SKILL.md), [operationalize](own/operationalize/SKILL.md), [orient](own/orient/SKILL.md)), [compact](own/compact/SKILL.md) (also linked from [decompose](own/decompose/SKILL.md), [distill](own/distill/SKILL.md), [retrospective](own/retrospective/SKILL.md), [single-source](own/single-source/SKILL.md)), [distill](own/distill/SKILL.md) (also linked from [compact](own/compact/SKILL.md)), [field-map](own/field-map/SKILL.md) (also linked from [climb](own/climb/SKILL.md), [distill](own/distill/SKILL.md), [eliminate-the-class](own/eliminate-the-class/SKILL.md), [formulate](own/formulate/SKILL.md), [minimum-work](own/minimum-work/SKILL.md), [operationalize](own/operationalize/SKILL.md), [pathfinder](own/pathfinder/SKILL.md), [select-option](own/select-option/SKILL.md)).
<!-- derive:skills:end -->

- **Add a skill:** Create `own/<name>/SKILL.md` with `name:` and `description:` frontmatter, run `python3 tools/derive/derive.py all --write`, add eval cases, and rerun `./install.sh`.
- **Retire a skill:** Delete its directory, run `python3 tools/derive/derive.py all --write`, and rerun `./install.sh`; git history keeps it.
- **Provisional / parked ideas:** Tracked in one place at [own/pathfinder/references/sources.md](own/pathfinder/references/sources.md#open-provisional) with revisit triggers.

### Vendored skills (`vendor/`)

<!-- derive:vendor:start -->
| Pack | Skills | License | Upstream (pinned) |
|---|---:|---|---|
| `vendor/dannymac180/` | 9 | MIT | [DannyMac180/skills](https://github.com/DannyMac180/skills) ([UPSTREAM](vendor/dannymac180/UPSTREAM)) |
| `vendor/hyperframes/` | 3 | Apache-2.0 | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) ([UPSTREAM](vendor/hyperframes/UPSTREAM)) |
| `vendor/inference-optimisation/` | 1 | MIT | [sybil-solutions/inference-optimisation-skill](https://github.com/sybil-solutions/inference-optimisation-skill) ([UPSTREAM](vendor/inference-optimisation/UPSTREAM)) |
| `vendor/mattpocock/` | 31 | MIT | [mattpocock/skills](https://github.com/mattpocock/skills) ([UPSTREAM](vendor/mattpocock/UPSTREAM)) |
| `vendor/pstack/` | 68 | MIT | [michael-denyer/pstack-claude](https://github.com/michael-denyer/pstack-claude) ([UPSTREAM](vendor/pstack/UPSTREAM)) |
| `vendor/rea/` | 1 | MIT | [morluto/rea](https://github.com/morluto/rea) ([UPSTREAM](vendor/rea/UPSTREAM)) |
| **Total vendored** | **113** | MIT / Apache-2.0 | See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |
<!-- derive:vendor:end -->

Update a pinned vendor pack while preserving local edits with [tools/vendor-update.sh](tools/vendor-update.sh). [tools/vendor-watch](tools/vendor-watch/vendor_watch.py) lists upstream skills that are new or changed since each pin, to distill before bumping.

---

## Quality gates and tooling

`./install.sh` wires `.githooks/` (`core.hooksPath`) so drift, broken links, secrets, and untested edits are caught automatically at commit time:

| Tool | Purpose |
|---|---|
| [tools/derive/derive.py](tools/derive/derive.py) | Derives README tables (`tokens`, `evals`, `skills`, `vendor`), Claude/Codex plugin manifests, and pi `settings.json`; blocks stale commits. |
| [evals/check.py](evals/check.py) | Blocks committing an `own/*/SKILL.md` whose exact text hash has no replay result in `evals/results/`. |
| [tools/refcheck/refcheck.py](tools/refcheck/refcheck.py) & [reverse.py](tools/refcheck/reverse.py) | Blocks dead paths/links/skill step references and an `own/` skill no other skill links (unless its frontmatter says `discovery: index-only`); warns when cuts from a skill may break references elsewhere. |
| [tools/owners/owners.py](tools/owners/owners.py) & [tools/copy-check/copy_check.py](tools/copy-check/copy_check.py) | Enforces single-owner shared topics ([owners.tsv](own/principles/references/owners.tsv)) and warns on new 6-word duplicate runs across tracked files. |
| [tools/maintain/maintain.py](tools/maintain/maintain.py) (`skills-maintain`) | Portable stdlib CLI (linked into `~/.local/bin`) for diff guards (`guard`), monotonic metric ceilings (`ratchet`, [.maintain-ratchet.json](.maintain-ratchet.json), including `import_cycles` and `forbidden_imports`), polyglot dependency-graph / DSM cycle inspection (`graph`), rework attribution (`rework`), and `install-hooks <repo>`. |
| [tools/drift/drift.py](tools/drift/drift.py) & [tools/deps/deps.py](tools/deps/deps.py) | Surfaces stale decomposition maps / unlanded designs (`drift`) and checks/installs external host CLIs listed in [tools.tsv](tools.tsv). |
| [tools/memory/skill_memory.py](tools/memory/skill_memory.py) | Derives compact skill-improvement memory (past attempts, flips, regressions, gauge provenance, recent retro strike classes) from `evals/`, git history, and `RETRO_REPORT_DIR`. |
| [tools/conflict-context/extract_conflict_context.py](tools/conflict-context/extract_conflict_context.py) | Portable stdlib CLI that summarizes Git merge conflicts and extracts bounded hunk/index diffs in text or JSON. |
| `gitleaks` (pre-commit) | Blocks secrets in staged diffs before commit. |
| [tools/test_install.sh](tools/test_install.sh) | When `install.sh` is staged: reruns it twice in a throwaway HOME and blocks on drift or on a user's own files changed. |

**Host-specific extras (optional, author's VPS setup):** [tools/guard/guard.ts](tools/guard/guard.ts) (pi safety extension for host paths), [tools/paste-bundle/build.py](tools/paste-bundle/build.py) (single-file web-chat paste bundle), [tools/credscan/credscan.py](tools/credscan/credscan.py) (scheduled host credential scan), [tools/plain-guard/plain_guard.py](tools/plain-guard/plain_guard.py) (Antigravity stop hook for project jargon), [tools/optchat-agy/optchat-mem](tools/optchat-agy/optchat-mem) (OptChat memory bridge, linked by `install.sh` only when `~/Work/pi-optchat` exists), and [tools/t3-agy-slim/agy](tools/t3-agy-slim/agy) (T3 Code ACP slim MCP wrapper); none are required for portable installs. When `tools/guard/` is staged, pre-commit runs its recorded cases and the wrapper × act property suite ([prop.test.mjs](tools/guard/prop.test.mjs)).

---

## License

- **Original code, tooling, and skills:** [MIT License](LICENSE) (`SPDX-License-Identifier: MIT`, Copyright (c) 2026 jsongalvez).
- **Adapted CC BY 4.0 material & vendored packs:** Adapted sections from [transcendr/slopware-skills](https://github.com/transcendr/slopware-skills) retain [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution and change notices (MIT covers original additions), and each pack under `vendor/` keeps its own upstream MIT or Apache-2.0 license. Full breakdown in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
