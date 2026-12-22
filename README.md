# skills

> Portable, self-improving agent skills built around a tiny always-on router (`principles`), 8 orthogonal judgment playbooks (`frame`, `design`, `research`, `experiment`, `optimize`, `diagnose`, `verify`, `execute-safely`), a meta-layer (`distill`), and commit-gated replay evals.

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
- **Zero-memorization UX:** Users do not need to know `design`, `frame`, or any other skill name. Equip the library once, talk normally, and the always-on `principles` router opens the right skill only when the situation matches (skipping silently on 1-line fixes and pure syntax lookups).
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
  Layer 2 — Meta-evolution:   distill     (seeds, posts, tools, pain -> strongest form; evolves the library)
                                 |
  Layer 1 — Intake & spine:   frame       (intent audit, constraint triage, vocabulary, subjective craft)
                              design      (4-phase pathfind: past plans, rival shapes, prior art, overturn)
                                 |
  Layer 0 — Always-on gate:   principles  (compact router in global context; see derived Token cost table ->
                                           opens 1 of 8 playbooks; skips silently on 1-line fixes/syntax lookups)
                                 |
  Layer 3 — Runtime & CLIs:   policy_engine + skills-maintain (guards, ratchets, compare, loose-ends)
                              + charter + observability + retrospective + evals/ (commit-gated replays)
```

1. **Always-on routing (`principles`):** Synced into global context every turn. Instead of remembering skill names (or running a heavy skill on every prompt), the agent checks 8 non-overlapping judgment playbooks (`frame`, `design`, `research`, `experiment`, `optimize`, `diagnose`, `verify`, `execute-safely`) plus owner authority, and stays silent on trivial tasks.
2. **Intake framing (`frame`) & 4-phase design (`design`):**
   - [own/frame/SKILL.md](own/frame/SKILL.md) audits commander's intent, triages real vs inherited vs verification constraints, disambiguates rival problem classes, operationalizes subjective quality, partitions empirical vs preference choices, and attaches a physical worker split before editing.
   - [own/design/SKILL.md](own/design/SKILL.md) handles open plain-words complaints and architecture from scratch across 4 phases (past plans, rival shapes + `move-37` high-prior ban + `research` prior art, pre-set bar + mechanism options including `status quo`, and overturn check).
3. **Evolve the system (`distill`):** [own/distill/SKILL.md](own/distill/SKILL.md) treats any concrete seed (post, pain, external skill, tool, maxim) as raw evidence, audits existing ownership, applies core agent-writing rules, and picks the strongest operational form (do nothing → derive → hook/CLI → edit existing skill → reference → tool → index-only skill → routed skill) gated on baseline-vs-candidate proof.
4. **Deterministic scripts & closed feedback (`skills-maintain` + `charter` + `retrospective` + `evals/`):**
   - Checkable maintainability guarantees live in [tools/maintain/maintain.py](tools/maintain/maintain.py) (`skills-maintain`, linked automatically by `install.sh`) rather than prompt prose: commit-time safeguard-weakening guards (`guard`), monotonic ceilings on regex/import-cycle/layer/anchor drift (`ratchet`), polyglot dependency-graph inspection (`graph`), interleaved A/A benchmarking (`compare`), `skills-maintain loose-ends`, `experiment-check`, and one-command repo setup (`install-hooks`).
   - [own/charter/SKILL.md](own/charter/SKILL.md) mines real repo history and stress-tests edge cases to produce one concise accept/resist project charter (also linked from [frame](own/frame/SKILL.md)).
   - [own/retrospective/SKILL.md](own/retrospective/SKILL.md) reviews session logs for spend-vs-value waste and verifies whether installed skills fired at their moments (strike 1 records; strike 2 routes a fix). Optional unattended daily setup via systemd user timer and host config lives in [own/retrospective/README.md](own/retrospective/README.md).
   - Every `own/` skill edit is gated by recorded replay cases in [evals/README.md](evals/README.md).

---

## Token cost

Numbers below are derived automatically from staged `own/*/SKILL.md` files on every commit (`chars / 4` transparent estimate, zero external tokenizer dependencies):

<!-- derive:tokens:start -->
| Layer | What loads | Size (~chars / 4 est., body-only) |
|---|---|---|
| **Always-on router** | [own/principles/SKILL.md](own/principles/SKILL.md) body synced into global context (sent every turn) | 227 body words / 242 file words (~500 tokens) |
| **Skill index** | YAML frontmatter across 17 `own/` skills (sent in system prompt) | ~1,250 tokens (~75 tokens/skill) |
| **On-demand skill** | Single `SKILL.md` read only when a gate fires | median ~1,400 tokens (range ~800–~9,700) |
| **Baseline context vs. full corpus** | Router + `own/` index vs. loading all 17 bodies (~30,200 tokens) | ~1,750 tokens (~94% saved) |
<!-- derive:tokens:end -->

- **Zero vendored skill bloat:** Core agent-writing rules live directly in [own/distill/SKILL.md](own/distill/SKILL.md); upstream skill repositories are tracked via [upstreams.tsv](upstreams.tsv) + [tools/vendor-watch/vendor_watch.py](tools/vendor-watch/vendor_watch.py) with zero local vendored copies.

---

## Proof and honest limits

All metrics below are derived automatically from `evals/cases/`, `evals/GAUGE`, and `evals/results/` on every commit:

<!-- derive:evals:start -->
_Eval harness removed; deterministic hook/runtime tests live in [tests/test_hooks.py](tests/test_hooks.py)._
<!-- derive:evals:end -->

### Recorded baseline-vs-candidate deltas

Selected controlled replays recorded before shipping skill edits (full ledger in [own/principles/references/evidence.md](own/principles/references/evidence.md); portable replay prompts live in `evals/cases/`):

| Change tested | Candidate vs. baseline | Clean negatives |
|---|---|---|
| `principles` phase-transition router refactor | 4/4 vs. 1/4 on Haiku; retired noisy per-turn cue hook (117 firings → 80 redundant reads) | 2/2 PASS |
| `optimize` skill + routing | 4/4 vs. 0/4 status quo; 7–22% token reduction on positive cases | 1/1 PASS (0 false-route) |
| `diagnose` (formerly locate) + routing | 4/4 vs. 0/4 status quo | 1/1 PASS |
| `verify` (formerly explicit-states) + routing | 3/4 vs. 0/4 status quo | 1/1 PASS |
| `execute-safely` (formerly coordinate/safe-step) | 5/5 & 4/4 vs. 1/5 & 0/4 routed status quo | 2/2 PASS |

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
| Skill | What it is for |
|---|---|
| [design](own/design/SKILL.md) | Use for vague, subjective, or method-framed requests ("is there a plugin for X?"), plain-words complaints, ideas borrowed from elsewhere, features or systems with more than one reasonable answer, and project charters (VISION.md, AGENTS.md goals). Finds the real goal, checks earlier plans and outside prior art, compares approaches that really differ, and agrees a direction before building. |
| [diagnose](own/diagnose/SKILL.md) | Use for unknown root causes, repeated failed fixes, flaky or polluted state, failing CI, and deciding where to enforce a rule, or before telling the user something is impossible, paid-only, or needs them to do it by hand. Reproduces on clean state, isolates the cause, stops symptom patching, and fixes the whole class of failure where it can be enforced. |
| [execute-safely](own/execute-safely/SKILL.md) | Use for multi-step plans, parallel workers, live, shared, paid, or irreversible actions, pilot runs and large batches, work that must survive an interruption or be handed over, event logs, and giving the user a result, status, or expiry page they can open. Isolates the target, tries one small real piece first, and keeps progress on disk. |
| [experiment](own/experiment/SKILL.md) | Use for experiments on models, prompts, agents, or data; for checking an AI judge or score before it decides anything; for keeping test data unseen; for tuning loops where a score rises but the goal does not; and for deciding whether to stop, ship, or rule an idea out. Sets the claim, the cost, and the stop rule before spending. |
| [explicit-states](own/explicit-states/SKILL.md) | Use for flags, statuses, nulls, timers, retries, leases, rate limits, quota exhaustion, or any multi-step lifecycle where different conditions could collapse into one default. Names each real state, puts every allowed change in one table, and proves that bad combinations and late events are refused on the real system. |
| [optimize](own/optimize/SKILL.md) | Use to improve or vet speed, latency, memory use, out-of-memory crashes, token or model-routing cost, and limits that trade one against another, or to check a performance benchmark. Finds the real bottleneck and the physical limit first, fixes the expensive case without squeezing everyone else, and proves a gain is larger than the noise. |
| [principal-architect](own/principal-architect/SKILL.md) | Use for architecture reviews, boundary and schema changes, decoupling decisions, new system designs, and pre-milestone gates. Traces the source instead of trusting summaries, sweeps for code to delete, separates contracts to lock now from machinery to defer, and gives one verdict backed by file and line (APPROVE, HOLD, RESHAPE, REJECT, or BLOCKED_ON_SOURCE). |
| [principles](own/principles/SKILL.md) | Always-on operating posture and skill router, synced into global agent context by `install.sh --context FILE`. Defines when to act and when to ask, how to report in plain language, and which skill to open before non-trivial work. |
| [research](own/research/SKILL.md) | Use to find how others already solved a problem, in the same field and in unrelated ones; to choose an off-the-shelf tool, product, or vendor; or to check claims against their original sources. Records where you searched and found nothing, verifies sources and licenses, and compares whole-life cost before ranking anything. |
| [retrospective](own/retrospective/SKILL.md) | Use to review past sessions for waste and missed skills, to work through a review report nobody has acted on, to turn a repeated miss or an outside idea into code, a hook, or a skill edit, and to write, merge, or prune skills and agent instructions such as AGENTS.md. Reads session logs without changing them, and needs no separate records. |
| [verify](own/verify/SKILL.md) | Use to prove that a fix or invariant really holds; to find every real caller before changing or deleting something shared; to audit a diff, claim, or agent report; to triage review comments; and to clean up code, docs, or config without deleting what matters. Keeps the work to what the request needs and the proof to what the change can affect. |
<!-- derive:skills:end -->

- **Add a skill:** Create `own/<name>/SKILL.md` with `name:` and `description:` frontmatter, run `python3 tools/derive/derive.py all --write`, add eval cases, and rerun `./install.sh`.
- **Retire a skill:** Delete its directory, run `python3 tools/derive/derive.py all --write`, and rerun `./install.sh`; git history and `Cuts:` commit trailers keep provenance.

### Watched upstream repositories (`upstreams.tsv`)

<!-- derive:vendor:start -->
| Upstream | Repository (pinned SHA) | Watched skills glob |
|---|---|---|
| `dannymac180` | [DannyMac180/skills](https://github.com/DannyMac180/skills) (`6ac2463`) | `*` |
| `hyperframes` | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) (`2101996`) | `skills/*` |
| `inference-optimisation` | [sybil-solutions/inference-optimisation-skill](https://github.com/sybil-solutions/inference-optimisation-skill) (`fda968e`) | `skills/*` |
| `mattpocock` | [mattpocock/skills](https://github.com/mattpocock/skills) (`72188b2`) | `skills/*/*` |
| `pstack` | [michael-denyer/pstack-claude](https://github.com/michael-denyer/pstack-claude) (`ba33fc8`) | `plugins/pstack/skills/*` |
| `rea` | [morluto/rea](https://github.com/morluto/rea) (`f97e823`) | `.agents/skills/*` |
| `impeccable` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) (`f28c803`) | `.agent/skills/*` |
| `vtrivedy` | [vtrivedy/skills](https://github.com/vtrivedy/skills) (`0bfbf8c`) | `skills/*` |
| `code-proof` | [facebookresearch/code-proof](https://github.com/facebookresearch/code-proof) (`cfc4616`) | `skills/*` |
| **Total watched** | **9 upstream repos** ([upstreams.tsv](upstreams.tsv)) | 0 local vendored copies |
<!-- derive:vendor:end -->

[tools/vendor-watch/vendor_watch.py](tools/vendor-watch/vendor_watch.py) checks [upstreams.tsv](upstreams.tsv) against GitHub compare diffs for new or changed upstream skills to distill, and `vendor_watch.py bump <name> <sha>` advances each pin (no vendored file copies).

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
| [tools/deps/deps.py](tools/deps/deps.py) | Checks, snapshots, and installs optional host CLIs listed in [tools.tsv](tools.tsv). |
| [tools/vendor-watch/vendor_watch.py](tools/vendor-watch/vendor_watch.py) | Queries GitHub compare diffs for upstream skill repos pinned in [upstreams.tsv](upstreams.tsv) with zero local vendored copies. |
| [tools/memory/skill_memory.py](tools/memory/skill_memory.py) | Derives compact skill-improvement memory (past attempts, flips, regressions, gauge provenance, `RETEST CEILING` alerts) from `evals/`, git history, and `RETRO_REPORT_DIR`. |
| `gitleaks` (pre-commit) | Blocks secrets in staged diffs before commit. |
| [tools/test_install.sh](tools/test_install.sh) | When `install.sh` is staged: reruns it twice in a throwaway HOME and blocks on drift or on a user's own files changed. |

**Optional runtime policy & guard tools:** [runtime/policy_engine.py](runtime/policy_engine.py) (wired via `install.sh --hooks <pi|claude|agy|all>`, configured by your user `policy.json` seeded from [templates/policy.json](templates/policy.json)), [tools/guard/guard.ts](tools/guard/guard.ts) (command safety guard with recorded cases and property suite in [prop.test.mjs](tools/guard/prop.test.mjs)), and [tools/plain-guard/plain_guard.py](tools/plain-guard/plain_guard.py) (configurable egress/jargon sensor).

---

## License

- **Original code, tooling, and skills:** [MIT License](LICENSE) (`SPDX-License-Identifier: MIT`, Copyright (c) 2026 jsongalvez).
- **Adapted CC BY 4.0 material & upstream attribution:** Adapted sections from [transcendr/slopware-skills](https://github.com/transcendr/slopware-skills) retain [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution and change notices (MIT covers original additions). Full breakdown in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
