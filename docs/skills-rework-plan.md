# `jsongalvez/skills` Rework Architecture & Distillation Plan

- **Baseline:** `jsongalvez/skills` `main@7517cca` (16 skills in `own/*/SKILL.md`, 692 lines / 10,939 words)
- **Downstream target:** `jsongalvez/literary-mt-v2` (wired into `literary-mt-v2/AGENTS.md` after PR #4 merges)
- **Inputs distilled:** Owner 2026-12-15 six rework pillars + Literary MT v2 Slices 24, 27, 28, 30, and 31 (174-star audit)

## Architectural Thesis

1. **Enforcement before prose:** Lock zero-trust verification, DB/state isolation, untrusted-input separation, and structured error receipts into `runtime/policy_engine.py` and `tools/maintain/*` first; keep `own/*/SKILL.md` concise and push deep checklists into on-demand `own/*/references/*.md` so every skill stays strictly within `.maintain-ratchet.json` ceilings (`principles_words <= 245`, `principles_bullets <= 4`, `max_skill_words <= 920`, `always_on_routing_chars <= 7500`, `personal_path_leaks == 0`, acyclic `refcheck` fanout `<= 4`).
2. **Compress laws, do not multiply skills:** Hold steady at **16 skills** (`0` new `own/*` top-level skills). Absorb the `nonhuman` zero-trust / anti-lying invariants into `verify`, `diagnose`, `execute-safely`, and `runtime/policy_engine.py` instead of adding a 17th overlapping skill.
3. **Keep `skills` portable and domain-agnostic:** Distill only universal engineering laws, verification mechanics, ML experiment hygiene, and workflow patterns into `jsongalvez/skills`. Keep CJK literary translation laws (T1–T4), EPUB/media sidecars, and book-cut mechanics strictly inside `literary-mt-v2`.
4. **Separate internal agent equipping from external contributor contracts:** Internal agents (`Astra`, `Dots`, `Duet`, `Neon`) load `jsongalvez/skills` globally via `install.sh --context <private-context>` outside `literary-mt-v2`, while external contributors on any harness (or a plain browser) interact only with `literary-mt-v2`'s canonical `AGENTS.md`, `CONTRIBUTING.md`, one optional docs-only namespaced skill, and base-owned deterministic CI.

---

## 1. Skill-by-Skill Rework Map

### A. `own/*/SKILL.md` & On-Demand `references/` (16 Skills → 16 Skills)

Several high-leverage skills sit near the `max_skill_words <= 920` ratchet ceiling (`verify`: 916w, `frame`: 893w, `execute-safely`: 875w, `experiment`: 856w, `distill`: 829w). All additions below either **replace looser wording** in `SKILL.md` or live in **on-demand `references/*.md`** linked from `SKILL.md` (preserving `refcheck` fanout `<= 4` and zero cycles).

| Target (`own/*`) | Action & Budget Strategy | Exact Rework Changes | Distilled From |
|---|---|---|---|
| `own/principles/SKILL.md` (243w / 245w cap) | **Tighten in-place** (stay ≤ 245w, ≤ 4 bullets) | Swap 1–2 redundant words in the *Debug, state & verify* bullet to surface zero-trust anti-lying cues ("mocks-as-proof, DB/state pollution, untrusted claims → `verify` / `diagnose`"). Keep phase-transition gate and clean-pass restraint untouched. | Pillar 1; Standing Charter |
| `own/verify/SKILL.md` (916w / 920w cap) + new `references/zero-trust-audit.md` | **Major Tighten** (absorbs `nonhuman`; replace prose in `SKILL.md`, detail in ref) | Embed the **Proof Ladder** (`derive impossible states away → block at owner boundary → warn on heuristics → prose only when unenforceable`) and explicit **evidence-tier labels** (`static`, `synthetic-real-path`, `authorized-deployed`, `missing`) banning synthetic/mock laundering into production claims. In `references/zero-trust-audit.md`: atomic claim extraction before checking; scope-coverage record distinguishing `disproven` from `unsupported`; exact-head SHA receipts; independent back-of-envelope sanity checks (rejecting attractive results with an impossible invariant); explicit DB/state-pollution and tautological-test audits. | Pillars 1 & 4; S24 (S1, S4, proof ladder); S27 (evidence tiers); S31 #1 `PaperDoctor`, #7 `Cloudflare audit skill`, #9 `Tear`/`Spock`, #11 `BaratiLab` |
| `own/diagnose/SKILL.md` (744w) + extend `references/enforcement-layer.md` | **Tighten** (absorbs `nonhuman` state/DB hygiene) | Require root-cause and DB/state-pollution isolation before patching. Require a **minimal counterexample / first divergent real trace event** against expected state. Forbid masking failures with mocks, swallowed exceptions, silent retries, or coercing uncertain spend/status to `0` or green—preserve unknowns explicitly. Align `enforcement-layer.md` with the S24 Proof Ladder. | Pillar 1; S24 (S1, S3); S31 #9 `Tear`/`Spock` |
| `own/research/SKILL.md` (668w) + extend `references/rrl-channels.md` | **Major Tighten** | Mandate **dual-track discovery**: always search **direct in-field practitioners** (production pipelines, domain tools, domain benchmarks) alongside orthogonal/far-off fields. Require a **per-field search-coverage log** separating discovery from source verification. Pin exact paper/repo, commit/version, section/table, verified license status, and maturity before ranking. Verify citations, numerators, and qualifiers against the **original witness** (never treat aggregator summaries, star counts, or README speed claims as evidence). | Pillar 2; S28 (URL vs. entailment); S31 #1 `PaperDoctor`, #6 `llm-LN-translator`, #12 `OpenResearch` + `skill-research-papers`, #13 domain tooling |
| `own/experiment/SKILL.md` (856w) + new `references/ml-hygiene.md` | **Major Tighten** (tighten `SKILL.md`; place ML/training detail in ref) | Require pre-declared claim, practical improvement bar, allowed harm, named controls, and bounded editable surface. In `references/ml-hygiene.md`: immutable dataset/split versioning, frozen evaluator/gauge, zero cross-split leakage, decoy/lookalike controls, separating ranking lift from retrieved volume, **matched evidence/cost regimes** (never equate wall-clock time across models or hardware), **denominator-fixed full costs** (itemizing retries, verification, and judging), and banning same-family judge self-certification. Keep closed verdicts (`stop_spend` / `rule_out` / `change_default`) plus **negative-result and interaction (epistasis) ledgers** with falsifiable reopening conditions. | Pillar 3; S24 (S3, S4, S5); S31 #3 `LangExtract`, #4 `karpathy/autoresearch`, #10 `PageIndex` |
| `own/charter/SKILL.md` (609w) | **Tighten** | Codify the **Minimal Universal Law** standard: every law must name a distinct failure class, its strongest enforceable seam, and a balanced fault-line witness passing a **deletion test** (if removing the law drops no unique witness, delete the law). Encode delegated authority boundaries (objective + bounded initiative vs. explicit change authority) and "trace settled rules, never legislate twice." | Pillar 4; S24 (deletion test, proof ladder, Commander's Intent & Debian constitution analogies) |
| `own/distill/SKILL.md` (829w) + extend `references/landing-check.md` | **Tighten** | Enforce single-source-of-truth compression backed by exact-revision `claim → owner → witness` anchors. Prefer no-LLM structural/AST drift checks over prose linting, paired with a **new-warning baseline ratchet** and stale-suppression pruning. Prohibit copying normative policy into harness-specific wrappers. | Pillars 4 & 5; S24; S30; S31 #5 `AEL` + `Ratchet` |
| `own/optimize/SKILL.md` (600w) | **Tighten** | Require **hardware-pinned recipe cards** (OS, CPU/GPU, driver, model, quant, cache, profile) distinguishing portable defaults from stack-specific flags. Require A/A stability checks + interleaved A/B in matched input-length/context regimes with verified output equivalence. Report warm/cold TTFT, decode, memory, and error bounds separately; never extrapolate across CUDA, Vulkan, and unified memory. | Pillar 6; S24 (S3); S31 #8 `Sybil local-ai-registry` + `inference-optimisation-skill` |
| `own/explicit-states/SKILL.md` (690w) | **Tighten** | Emphasize deriving impossible states away via typed terminal states, expected-head checks, and explicit `unknown`/`reserved` states (never defaulting unresolved outcomes to `0` or `ok`). For concurrency/lease/append/restart seams, require a bounded finite-state oracle proving both a reachable valid path and rejection of adjacent invalid transitions. | Pillars 4 & 6; S24 (S1, S2, QuickCheck/TLA+/TigerBeetle shapes); S31 #9 `Tear`/`Spock`/`Everystate` |
| `own/execute-safely/SKILL.md` (875w) + extend `references/safe-step.md` | **Tighten** | Reinforce **no authority by implication** and **reserve-before-spend**: scoped permit before metered/mutating dispatch, isolate untrusted external inputs (PR diffs, comments, uploads) as inert data from privileged execution, forbid `pull_request_target` / self-authorizing agents, require isolated scratch DBs for tests, and require verified rollback before permanent rollout. | Pillars 1 & 5; S24 (S2, S3, S6); S27; S28 |
| `own/design/SKILL.md` (767w) | **Tighten** | Reinforce one accountable owner per boundary, issue → small verifiable slice decomposition, independent back-of-envelope checks before freezing architecture, earning every permanent dependency with rollback + re-entry trigger, and decoupling contributor artifact contracts from harness prompt loaders. | Pillars 5 & 6; S24 (S6); S27; S30; S31 #11 `BaratiLab` + `mattpocock/skills` |
| `own/frame/SKILL.md` (893w) | **Light Tighten** (keep ≤ 920w) | Require scoped task cards to name exact allowed paths, invariants, permitted verification tier, stop boundary, and cheapest falsifier before dispatching workers. | Pillars 1 & 5; S27; S28; S31 #11 `mattpocock/skills` |
| `own/observability/SKILL.md` (394w) | **Light Tighten** | Derive views strictly from immutable records; keep noisy raw scout outputs separate from sanitized/derived state with source-cut provenance; emit explicit unmatched/omission counters instead of silently dropping items. | Pillars 1 & 6; S24 (S1); S31 #2 `LoreWeaver`, #3 `LangExtract`, `Context Mode` bounded cues |
| `own/minimum-work/SKILL.md` (631w) | **Light Tighten** | Enforce repo file/LOC caps, prune dead paths with testable re-entry triggers, and reject speculative tests, harness shims, or dependencies added for appearances. | Pillars 4 & 6; S24 (S6); S27; S31 `Anti-slop` pushback |
| `own/retrospective/SKILL.md` (631w) | **Light Tighten** | Route owner corrections and verified negative runs into `evals/cases/` replay fixtures and hypothesis ledgers rather than unverified prose edits (owner corrections are signal, not the score). | Standing Charter; S24 (S5) |
| `own/reconstruct/SKILL.md` (593w) | **Keep as-is** | No rework signal from the 2026-12-15 slices; leave untouched to avoid churn. | — |

---

### B. `runtime/`, `tools/`, `upstreams.tsv`, `tools.tsv`, and `evals/`

Extend existing single-owner modules rather than adding parallel scripts (obeying S6: one accountable owner per interface).

| Component | Action | Exact Changes | Distilled From |
|---|---|---|---|
| `runtime/policy_engine.py` (+ `runtime/adapters/*`, `runtime/test_policy_engine.py`) | **Expand (Enforcement Before Prose)** | 1. **Structured error record:** Emit `rule_id, rule_rev, policy_base_sha, candidate_sha, path, range?, severity, expectation, observed_safe_value, fix_hint, evidence_tier, action` (bounded JSON + annotated human text; never leak secrets or private paths).<br>2. **Zero-trust / DB-pollution guard:** Block or flag test/verification runs targeting non-scratch/production DB paths, detect mocked core storage/transport seams presented as end-to-end proof, and require an explicit `evidence_tier` on verification claims.<br>3. **Untrusted-to-privileged boundary:** Prevent untrusted payloads/diffs/comments from triggering privileged writes, credentialed commands, or edits to their own acceptance policy.<br>4. **Permit & offline guard:** Require an active scoped permit before metered dispatch; fail closed with zero client instantiation on offline cache misses. | Pillars 1 & 4; S24 (S1–S3, proof ladder); S27 (error record & CI boundary) |
| `tools/maintain/verify_registry.py`, `verify_report.py`, `experiment_check.py`, `ratchet.py`, `tools/refcheck/` | **Extend Existing Owners** | 1. **`verify_registry.py` + `ratchet.py`:** Add zero-LLM structural/AST `claim → owner → witness` anchor checks and a new-warning baseline ratchet with stale-suppression pruning (`AEL` + `Ratchet` pattern).<br>2. **`verify_report.py`:** Require `evidence_tier` and `scope_coverage` (`disproven` vs. `unsupported`) alongside exact-head SHA and existing count reconciliation.<br>3. **`experiment_check.py`:** Add ML hygiene schema checks (dataset/split version hash, matched regime fields, retry+judge full-cost fields, non-same-family judge check, and `epistasis`/interaction ledger support). | Pillars 1, 3, 4 & 6; S24; S27; S31 #1, #4, #5, #7 |
| `install.sh` & `tools/deps/deps.py` | **Clarify Boundary** | Keep `install.sh --context <file>` strictly for owner and internal-agent hosts (`Astra`, `Dots`, `Duet`, `Neon`). Document explicitly that downstream repos must never require `install.sh` for external contributors. | Pillar 5; S27; S30 |
| `tools.tsv` | **Add 1 Entry (`uv`)** | Add `uv` as a tracked tool entry (matching Slice 31's sole `Adopt now` verdict: keep `uv`, add no other runtime or plugin). Keep `gitleaks` required and existing optional tools (`node`, `uphill`, `mitmproxy`, `ffmpeg`, `rea`) unchanged. | Pillar 6; S31 (`uv` retain) |
| `upstreams.tsv` | **Audit & Hold Lean** | Retain `mattpocock` and `inference-optimisation` (actively mined). Do **not** add `PaperDoctor` or `karpathy/autoresearch` (no standalone license file verified in reviewed trees), do **not** vendor code, and prune any tracked upstream with zero verified pattern yield. | Pillar 6; S31 (license hygiene) |
| `evals/` (`cases/`, `run.py`, `check.py`, `compare_ablation.py`) | **Expand Adversarial Replay Suites** | Add 5 paired positive/negative replay suites covering Pillars 1–5 (see Section 3). Wire automated ratchet + `refcheck` + `--max-opens` / `over_opened` verification into the PR gate so no skill edit merges without beating `main@7517cca`. | Standing Charter; Pillars 1–5; S24 (S4) |

---

## 2. Cross-Harness Interop & `literary-mt-v2/AGENTS.md` Wiring Design

The compatibility target is **equivalent admissible artifacts**, not identical prompts, loader precedence, or model behavior. Skill discovery is convenience; authorization, admission, and independent evaluation remain base-owned system responsibilities.

### Three-Layer Separation Architecture

```text
┌───────────────────────────────────────────────────────────────────────────┐
│ LAYER 1: Repository Authority (inside literary-mt-v2; zero installs)      │
│   README.md ──► CONTRIBUTING.md (3 lanes + plain no-skill fallback)       │
│   AGENTS.md (single canonical project law, invariants, exact commands)    │
│   .agents/skills/litmt-research-packet/SKILL.md (1 optional, docs-only)   │
│   (Optional later: static /research/contribute + /research/tasks.json)    │
└───────────────────────────────────┬───────────────────────────────────────┘
                                    │ judged solely by
┌───────────────────────────────────▼───────────────────────────────────────┐
│ LAYER 3: Harness-Independent Acceptance Boundary (base-owned CI + review) │
│   Offline deterministic `check` CLI (shared rules + structured error JSON)│
│   Untrusted `pull_request` (read-only, no secrets, no pull_request_target)│
│   Exact-head SHA binding; candidate PR cannot alter base policy/allowlist │
└───────────────────────────────────▲───────────────────────────────────────┘
                                    │ submits identical admissible artifacts
┌───────────────────────────────────┴───────────────────────────────────────┐
│ LAYER 2: Internal Agent Equipping (host-global, OUTSIDE literary-mt-v2)   │
│   Astra / Dots / Duet / Neon install jsongalvez/skills globally via       │
│   `install.sh --context <private-ops-context>` (never committed to repo)  │
└───────────────────────────────────────────────────────────────────────────┘
```

### Concrete Wiring Rules

1. **Canonical `literary-mt-v2/AGENTS.md` (Single Normative Entry):**
   - Contains project goal and standing laws (current approved charter; S24 T1–T4 and S1–S6 only once explicitly ratified by owner), frozen Waves 0–3 architectural invariants (≤ 40 maintained files / ≤ 10k LOC, strict one-way imports isolating `serve/` from `engine/` and `eval/`, offline Wave 0 boundaries), authority boundaries, and exact local `check` commands.
   - Links cleanly to `CONTRIBUTING.md` (3 lanes: read/report, experiment proposal, approved ready-card code/docs; closed status lifecycle `proposed → accepted_scope → verified_candidate → handed_off`; issue/PR templates; one copy-pasteable no-skill fallback prompt) and `docs/ARCHITECTURE.md`.
   - **Zero private leakage:** Contains no local filesystem paths, no `install.sh` instructions, no internal agent names (`Astra`, `Dots`, `Duet`, `Neon`), no VPS details, and no personal quota/provider rules. Includes one neutral compatibility line: *"Contributors may use any personal workflow or none; all submissions are evaluated solely against this repository's contract and deterministic checks."*

2. **One Optional, Docs-Only, Namespaced Repo Skill:**
   - Ship at most **one** project skill: `.agents/skills/litmt-research-packet/SKILL.md` (prefixed `litmt-` to avoid colliding with personal `research` or `verify` skills).
   - **Strict constraints:** Plain Markdown usable even if YAML frontmatter is ignored; triggers only for drafting a research packet from a pinned card; zero scripts, zero hooks, zero MCP configs, zero policy copies (links back to `AGENTS.md` and `CONTRIBUTING.md`). Remove it if cold-run validation shows no lift over `README.md` + `CONTRIBUTING.md`.
   - **No multi-harness wrapper sprawl:** Do not ship `.cursor/rules/`, `.windsurf/rules/`, `.opencode/skills/`, `.github/copilot-instructions.md`, symlinks (Windows `core.symlinks` breaks symlinks into plain text files), or a copy-generator. Add a 1-line `CLAUDE.md` (`@AGENTS.md`) **only** if cold-run testing on Claude Code proves native `AGENTS.md` loading fails under real contributor conditions.

3. **Internal Agent Equipping (`Astra`, `Dots`, `Duet`, `Neon`):**
   - Installed at **user/harness global scope** on owner-controlled machines via `install.sh --context <private-ops-context>` (populating each harness's native global directory without touching `literary-mt-v2`).
   - Private operational rules (worker dispatch caps, Dot/Astra quota policies, host environment details) live solely in the private `--context` file, never in `literary-mt-v2`.
   - **Precedence rule:** `literary-mt-v2/AGENTS.md` and base CI own project truth, scope, and admission; global `jsongalvez/skills` owns general engineering discipline (`frame`, `research`, `experiment`, `verify`, `execute-safely`). On any conflict between personal workflow and repo admission boundary, the repo contract wins and the agent stops/reports.

4. **External Contributor Experience (Any Harness or Browser-Only):**
   - **No-clone / browser-only lane:** Read `README.md` (or the future static `/research/contribute` page + optional `/llms.txt` and `/research/tasks.json`), draft one cited observation or falsifier from the worked example, and submit via prefilled GitHub Issue URL (or return the draft if unauthenticated)—zero clone, account setup, plugin, or API key required.
   - **Equipped external agent lane (Codex, Claude Code, OpenCode, Antigravity, Cursor, Devin Local, GitHub Copilot, Gemini CLI):** Contributors keep their own personal skills and harnesses. If auto-discovery misses `.agents/skills/` or collides on names, they read `AGENTS.md` + `CONTRIBUTING.md` explicitly and run the offline `check` CLI.
   - **Acceptance parity:** Untrusted fork PRs run read-only `pull_request` workflows against base-owned policy definitions, returning structured, repairable error records (`rule_id`, `fix_hint`, `evidence_tier`) that contributors or their agents can fix before maintainer review.

---

## 3. Bounded Wave / PR Plan & Replay Eval Bar

Ordered small PRs for **Astra High** to execute sequentially on `jsongalvez/skills` (PRs 1–5), followed by the `literary-mt-v2` wiring PR (PR 6) after PR #4 merges on `literary-mt-v2`.

### Ordered PR Sequence

| PR | Repo & Scope | Exact Deliverables | Merge Gate (Must Pass Before Next PR) |
|---|---|---|---|
| **PR 1 · Eval Fixtures & Baseline Freeze** | `jsongalvez/skills`<br>(`evals/` only; zero `own/*` edits) | 1. Record frozen baseline replay snapshot on `main@7517cca`.<br>2. Add 5 paired (`P`/`N`) adversarial suites in `evals/cases/`:<br>   - `zerotrust-*` (DB pollution, mock-as-production proof, tautological test, stale SHA, impossible back-of-envelope invariant, wrong upstream numerator)<br>   - `practitioner-*` (orthogonal-only blind spot + citation entailment vs. URL)<br>   - `ml-hygiene-*` (unversioned split leakage, wall-time vs. cost regime trap, same-family judge self-cert, missing retry/judge cost, `stop_spend` vs. `rule_out` + epistasis)<br>   - `minlaw-*` (redundant law failing deletion test + prose-over-seam)<br>   - `interop-*` (no-skills contributor path, skill-name collision, policy-tampering fork PR)<br>3. Verify `evals/check.py` + `compare_ablation.py` enforce `--max-opens` / `over_opened` and ratchet checks. | New `P` adversarial cases **provably fail** on `main@7517cca` (proving genuine signal, not vacuous fixtures), while all existing `evals/` cases and `N` negative controls pass. |
| **PR 2 · Runtime Guards & Structural Drift Ratchet** | `jsongalvez/skills`<br>(`runtime/`, `tools/maintain/`, `tools.tsv`) | 1. Implement structured error record (`rule_id ... evidence_tier, action`), DB-pollution/mock-laundering checks, untrusted-input gate, and offline/permit guard in `runtime/policy_engine.py` + `runtime/test_policy_engine.py`.<br>2. Extend `tools/maintain/{verify_registry,verify_report,experiment_check,ratchet}.py` with zero-LLM `claim → owner → witness` anchor checks, baseline warning ratchet, `evidence_tier` validation, and ML hygiene fields.<br>3. Add `uv` to `tools.tsv`. | All Python/JS unit and hook tests green; seeded invalid mutations (removed anchor, tampered policy, non-scratch DB write, unpermitted spend, bare mock-as-proof) fail closed with exact `rule_id` and `evidence_tier`; `tools/test_install.sh` passes on clean HOME. |
| **PR 3 · Zero-Trust Verification & Minimal Laws** | `jsongalvez/skills`<br>(`own/{verify,diagnose,charter,distill,principles}`, new `own/verify/references/zero-trust-audit.md`) | Absorb `nonhuman` invariants into `verify`, `diagnose`, and `zero-trust-audit.md`; distill minimal universal law standard + proof ladder into `charter` and `distill`; tighten `principles` routing trigger. | Strictly beats `main@7517cca` on `zerotrust-*` and `minlaw-*` suites; **0 regressions** on existing cases; ablation proves new clauses drive the lift; `.maintain-ratchet.json` and `refcheck` green (`max_skill_words <= 920`, `principles_words <= 245`). |
| **PR 4 · Practitioner Research, ML Hygiene & Hardware Recipes** | `jsongalvez/skills`<br>(`own/{research,experiment,optimize}`, new `own/experiment/references/ml-hygiene.md`) | Add dual-track in-field practitioner search + witness entailment to `research` / `rrl-channels.md`; add ML data versioning, eval hygiene, matched evidence/cost regimes, and epistasis ledger to `experiment` / `ml-hygiene.md`; add hardware-pinned A/A + interleaved A/B recipe cards to `optimize`. | Strictly beats `main@7517cca` on `practitioner-*` and `ml-hygiene-*` suites; **0 regressions** on existing cases; ablation passes; all ratchets and `refcheck` green. |
| **PR 5 · Execution, State, Design Alignment & Upstream Audit** | `jsongalvez/skills`<br>(`own/{execute-safely,explicit-states,design,frame,observability,minimum-work,retrospective}`, `upstreams.tsv`) | Align authority boundaries, finite-state race witnesses, omission/provenance counters, verifiable task slices, and negative-run retrospective routing; audit `upstreams.tsv`. | Full `evals/` replay suite + `interop-*` strictly beats `main@7517cca` with **0 regressions**; 16 skills intact, all `.maintain-ratchet.json` caps green (`personal_path_leaks == 0`), `refcheck` acyclic `<= 4` fanout, `install.sh --check-tools` clean. |
| **PR 6 · `literary-mt-v2` Cross-Harness Wiring** | `jsongalvez/literary-mt-v2`<br>(post-PR #4 merge) | Wire canonical `AGENTS.md`, `CONTRIBUTING.md`, issue/PR templates, `.agents/skills/litmt-research-packet/SKILL.md`, and deterministic offline `check` structured error output; equip `Astra`, `Dots`, `Duet`, `Neon` via host-global `install.sh --context`. | Cold onboarding simulation passes across browser-only, Codex, Claude Code, personal skill collision, and Windows clone; stale-SHA and tampered-policy PRs refused by CI. |

### Mandatory Replay & Ablation Eval Bar

No PR touching `own/*` (PRs 3–5) may merge without clearing all five gates against `main@7517cca`:

1. **Zero-regression veto:** `0` material regressions on the frozen `main@7517cca` replay bank—average gains never excuse a broken safety, authority, or truthfulness invariant.
2. **Target pillar lift:** Positive net win rate `(wins + 0.5 * ties) / resolved` on the new pillar suites, with **100% deterministic catch rate** on hard traps (DB pollution, mock-as-production claim, unpermitted spend, tampered policy, missing in-field practitioner search, unversioned ML split).
3. **Mandatory ablation check (`evals/compare_ablation.py`):** Removing each added rule block must measurably drop pass rate on its target replay cases; any prose addition that fails ablation is cut before merge.
4. **Independent judge & matched regime:** Replay `main@7517cca` vs. candidate under identical model, effort, and token/context caps using an independent judge family (never same-family self-certification), reporting missing, unresolved, and reversal counts separately.
5. **Ratchet & routing caps:** `own/*/SKILL.md` count remains `16`, every ratchet in `.maintain-ratchet.json` passes (`principles_words <= 245`, `principles_bullets <= 4`, `max_skill_words <= 920`, `always_on_routing_chars <= 7500`, `personal_path_leaks == 0`), `refcheck` stays acyclic with `<= 4` fanout, and `--max-opens` / `over_opened` does not increase.

---

## 4. Explicit Reject / Anti-Bloat List

Items explicitly rejected from the landed research slices and the 174-star audit (71 skips + 46 watches + rejected runtime/plugin installs), with rationale and falsifiable re-entry triggers:

| Rejected Item | Source | Why Rejected | Re-Entry Trigger (If Any) |
|---|---|---|---|
| **17th `nonhuman` top-level skill** | Pillar 1 framing | Overlaps `verify`, `diagnose`, and `execute-safely`; adds router entropy and invites prose-only theater instead of `runtime/` enforcement. | Replay evals show `verify` fails to separate routine build checks from adversarial agent-output auditing even with `runtime/` guards. |
| **Vendoring `jsongalvez/skills` or requiring `install.sh` in `literary-mt-v2`** | S27, S30 | Breaks zero-friction external contributions, leaks personal host paths/quota rules, and creates dual authority. | None (hard architectural boundary). |
| **Eight native harness wrappers, symlinks, or custom instruction compiler** | S30 | High drift/maintenance cost; Git symlinks materialize as plain files on Windows (`core.symlinks`); prompt loaders lack shared semantics. | Add one 1-line native pointer (e.g., `CLAUDE.md` → `@AGENTS.md`) only if cold-run testing proves a major client misses `AGENTS.md`. |
| **`pull_request_target`, privileged fork runners, or auto-fix/merge AI bots** | S27 | Prompt-injection and credential-exfiltration vector; lets untrusted candidates move their own acceptance boundary. | None (hard security boundary). |
| **Day-1 SaaS AI PR reviewers (`CodeRabbit`, `Greptile`) & automatic `Claude Code Action` / `Codex PR review`** | S27 | Unproven precision vs. noise, external code retention/egress, and spend overhead before deterministic CI is measured. | Deterministic CI + manual review shows sustained costly misses; pilot on approved diffs scoring unique actionable findings and reviewer minutes. |
| **Anonymous HTTP POST API, submit MCP server, WebMCP writer, OAuth intake app, or public worker queue** | S28 | Adds auth, rate-limit, abuse, and VPS exposure without solving review capacity; static page + GitHub Issue URL prefill suffices. | Read-only MCP reconsidered only if measured GET+Markdown friction blocks a majority of target clients. |
| **Mandatory Lean/TLA+ formalism or blanket UI/unit test-framework sprawl** | S24, S27 | Formalism cannot prove prose meaning or unmodeled production; test sprawl creates green-looking noise violating guard-only caps. | Scoped finite-state modeling stays restricted to deterministic concurrency/lease/permit seams. |
| **Installing any of the 174 starred repos except keeping `uv`** | S31 (71 skips, 46 watches, 56 pattern mines) | Violates "earn every permanent dependency." Specifically reject installing `PaperDoctor` and `karpathy/autoresearch` (no verified standalone license file; untested runners/ARM), `LangExtract` (provider/network deps), `PageIndex` (hosted interface), `Context Mode` (ELv2 source-available + capture hooks), `Herdr`/`px0`/`Firstmate` (auto-takeover/multi-dispatch), and `Anti-slop` (brittle taste/CSS gate). | Pin revision + transitive lock, clear license/data terms, verify OS/ARM and zero hidden hooks, and prove lift over baseline with rollback. |
| **Quota bridges, provider wrappers, broad scrapers, private filesystem tools, and offensive automation** | S31 | Direct security, custody, and spend-authority violations; never adopt from star counts or README speed claims. | None (hard security boundary). |
| **Pulling Literary-MT domain specifics into `jsongalvez/skills`** | S24, S31 (`LoreWeaver`, `llm-LN-translator`, `Subtitle Edit`, `asbplayer`, `Yomitan`) | Pollutes the portable skills library with CJK translation laws, EPUB rebuilders, ruby/subtitle sidecars, and book-cut rules that belong strictly in `literary-mt-v2`. | None—keep `skills` domain-agnostic and mine domain apps directly into `literary-mt-v2`. |
