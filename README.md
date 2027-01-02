# skills

This library helps coding agents pick up what you mean, do the work properly, and report back in plain words. They work in any project, with Claude Code, pi, Codex, Antigravity, and OpenCode.

You do not need to memorize [the skill names](#the-skills). One of them, `principles`, is always loaded. It says when to act, when to ask, and which of the specialist playbooks to open. Small tasks open none.

## Install

```bash
git clone https://github.com/jsongalvez/skills.git ~/skills
~/skills/install.sh --context ~/.claude/CLAUDE.md
```

`--context` copies the router, which is the text of `principles`, into the file your agent reads at the start of every session. It goes between two markers, and the rest of the file is left alone. Do it once for each tool you use:

| Tool | Its global instructions file |
|---|---|
| Claude Code | `~/.claude/CLAUDE.md` |
| pi | `~/.pi/agent/AGENTS.md` |
| Codex | `~/.codex/AGENTS.md` |
| Antigravity | `~/.gemini/AGENTS.md` |
| OpenCode | `~/.config/opencode/AGENTS.md` |

To update later, run `~/skills/install.sh`. It pulls, relinks, removes links to skills that are gone, and refreshes every file you gave it. It is safe to run again at any time.

What it touches:

- `~/.claude/skills` and `~/.agents/skills` get one link per skill. If you already have something with the same name, it is left alone, and the script says so and exits with code 3.
- `~/.local/bin` gets `skills-digest` and `skills-check-public`.
- pi's `settings.json`, if you have pi, gets this repo's skills. Your other entries stay.
- For Antigravity, also add the path of the `own` folder to `~/.gemini/config/skills.json`.

You can also install it as a Claude Code or Codex plugin. That gives you the skills but not the always-loaded router, so agents will open them less often.

## The skills

<!-- derive:skills:start -->
| Skill | What it is for |
|---|---|
| [blood-engineering](own/blood-engineering/SKILL.md) | Use when building, testing, reviewing, or designing in a Blood repository (`.blood` files, `package.blood`, `workspace.blood`). Enforces the warm incremental check/test loop with one full verification per commit, feature selection (`caps`, `@sealed`, refinements, derived generators, models, concurrency), zero-clone and lint hygiene, and a Blood reviewer gate. |
| [charter](own/charter/SKILL.md) | Use when creating, sharpening, or auditing a project's standing vision, charter, or accept/resist policy (VISION.md, STRATEGY.md, AGENTS.md Goal/Avoid). Mines history, drafts minimal universal laws with failure classes and witnesses, stress-tests fault lines, and updates one home in approved deltas. |
| [design](own/design/SKILL.md) | Use for grounded multi-turn shaping and anti-evaporation closeout, plain-words complaints, unresearched fixes, borrowed ideas/demos, external-product teardowns, or multi-option feature/system direction. Checks past plans, separates core user value propositions from ruled-out stacks/mechanics, searches outside prior art before proposing mechanisms, defines rival shapes and boundary collapse, compares mechanism-distinct options against a pre-set bar, and hands off verifiable vertical slices. |
| [diagnose](own/diagnose/SKILL.md) | Use for unknown root causes, systemic or repeated failures, DB/state pollution, failing CI, choosing where to enforce a rule, or before telling the user something is impossible, paid-only, or needs their hands. Reproduces on clean state, halts symptom patching on the first systemic failure, probes live routes with closed states, bans silent fallbacks, and enforces derive > block > warn > prose. |
| [dispatch](own/dispatch/SKILL.md) | Use when coordinating specialist agents, delegating work, resuming a delivery loop after a worker return or review HOLD, arranging PR fixups or sign-off, packaging external Architect handoffs, routing across separate quota pools, or running blind multi-model panels. Enforces role separation, fail-closed stage admission, capability-matched routing, decision continuity, and verified launch and wake receipts. |
| [distill](own/distill/SKILL.md) | Use for external-product teardowns, clean-room landscape extraction, distilling outside ideas/seeds into rules, auditing workflows/runbooks branch-by-branch, consolidating overlapping skills or policies, running inert-data model-upgrade fossil audits, or authoring skills and AGENTS.md. Enforces single-source anchors, deterministic drift checks, strongest enforcement form, and incident + clean-control gating. |
| [execute-safely](own/execute-safely/SKILL.md) | Use for multi-step plans, parallel workers, live, shared, paid, or irreversible actions, pilot runs, large batches, shared artifact disputes, or resumable handoffs. Enforces scoped reserve-before-spend permits, no self-authorization or untrusted privileged fork runs, scratch isolation, verified rollback, tiny real sentinels, independent adjudication, and evidence-derived closeout. |
| [experiment](own/experiment/SKILL.md) | Use for empirical ML, prompt, agent, or eval programmes, judge calibration, holdout exposure ledgers, hillclimbing, score rising while goal stays flat, or stop/promote/rule-out calls. Enforces Step-0 runnable gates, qualified cross-family gauges, independent n (banning 1/sqrt(n*reps) inflation), raw per-item saving, and closed verdicts (stop_spend, change_default, rule_out, or exploratory). |
| [explicit-states](own/explicit-states/SKILL.md) | Use for flags, statuses, nulls, timers, retries, leases, rate limits, quota exhaustion, or lifecycles where distinct conditions collapse into defaults. Inventories all readers/writers, enforces closed 1-to-1 state representations and one total transition table on the actual storage engine, proves invalid transitions fail on the real path, and runs bounded finite-state oracles on concurrent/crash seams. |
| [frame](own/frame/SKILL.md) | Use before substantive, multi-step, ambiguous, subjective ("feels good"), or method-framed ("is there a plugin for X?") requests. Stays read-only until direction is agreed, audits intent and obligation softening, triages constraints, deepens vocabulary or operationalizes craft, binds 5-field scoped task cards and worker splits, and stops for go-ahead. |
| [implementer](own/implementer/SKILL.md) | Use for assigned read-only pre-freeze feasibility or Phase 2 implementation. Build and prove the admitted change, resolve recoverable failures in-seat, and return READY_FOR_ACCEPTANCE, BLOCKED or DISPUTE. |
| [minimum-work](own/minimum-work/SKILL.md) | Use when scoping or reviewing code, guards, tests, refactors, cleanup, reviewer findings, or targeted post-repair rechecks. Applies the deletion test and structural simplification, prunes dead paths with testable re-entry triggers, rejects speculative extras/tickets, and stops at the fixed point with only affected claims rechecked. |
| [observability](own/observability/SKILL.md) | Use when delivering user-openable reports/views, tracking status/expiry/usage/credits, or building replayable runtime visibility. Inventories blind spots, writes append-only immutable event logs with intent-before-call and omission counters, derives decision-first user views without hand-editing, verifies offline replay, and proves cold faults render visibly abnormal. |
| [optimize](own/optimize/SKILL.md) | Use for slow test, pre-commit, dev-loop, speed, latency, memory/OOM crashes, token or model-routing cost, cap trade-offs, or vetting performance benchmarks. Pins hardware recipes, measures live capacities and physical ceilings, isolates expensive sub-cases without shrinking global caps, verifies timed-work completion via A/A + interleaved A/B, and discloses tail support, error bounds, and per-backend inference metrics. |
| [principal-architect](own/principal-architect/SKILL.md) | Use for architecture reviews, boundary or schema changes, decoupling decisions, new system designs, systemic performance or verification-loop bottlenecks, recurring substrate failures, and pre-milestone gates. Challenges premises and complexity budgets, hunts raw source cold before checklists, enforces physical isolation and work-first contention resilience, escalates substrate mismatches to structural redesigns, and issues one anchored verdict with offline falsifiers and a plain-language owner handoff. |
| [principles](own/principles/SKILL.md) | Always-on operating posture and router to all playbooks. Defines fast-path boundaries, read-only intake before substantive builds, when to act vs ask, and plain-language handoffs. |
| [reconstruct](own/reconstruct/SKILL.md) | Use when you must understand, interoperate with, alter, or recreate an opaque artefact or finished system whose source or blueprint is absent (compiled binaries, undocumented APIs, rendered videos, physical products, legacy black-box workflows). Measures ground-truth outer specs, perturbs live boundaries for causal necessity, separates observed from inferred and unobserved scope, and verifies differentially against the original oracle. |
| [report-skill-issue](own/report-skill-issue/SKILL.md) | Use mid-project when a shared skill was ignored, missed, missing, or failed to prevent a concrete incident. Capture a sanitized seed, deduplicate it, and return to project work without editing the skill. |
| [research](own/research/SKILL.md) | Use for dual-track (direct in-field practitioner + orthogonal cross-field) prior art, choosing an off-the-shelf tool/product/vendor, or cold claim-to-source audits. Logs separate discovery vs verification coverage, verifies original witnesses and standalone licenses, bans provisional ranking before full-market lifecycle TCO screening, and enforces clean-pass restraint. |
| [retrospective](own/retrospective/SKILL.md) | Use on daily reviews, untriaged session reports, or after substantial work. Weighs spend vs value from session logs, audits skill health, ranks findings S1–S3, and routes shared-skill failures and model-upgrade audits to their owners. |
| [reviewer](own/reviewer/SKILL.md) | Use for Phase 2 independent exact-head acceptance (CLEAN, REPAIR_LOCAL or HOLD_ESCALATE) or a separate non-gating read-only red-team challenge. |
| [ui-craft](own/ui-craft/SKILL.md) | Use for product, architecture, or security changes to human-facing workflows, auth/session persistence, default URLs, or approval/automation loops, and when choosing end-to-end user journeys or designing, building, polishing, animating, hardening, or critiquing web/app UI, landing pages, dashboards, forms, components, onboarding, mobile web ergonomics, or UX copy. Enforces per-surface modes, brief-wins and refinement-vs-redesign bounds, craft floors, honest interactive states, frequency-gated interruptible motion, mobile-native/CLS/worst-case hardening, and rendered-surface critique. Skip internal backend, storage, sandbox, or non-interactive CLI work only when those workflows and observable surfaces are unchanged. |
| [verify](own/verify/SKILL.md) | Use for golden-path verification, proving invariants, real-CWD caller reach before changing/deleting shared code, non-grep blast-radius audits, or zero-trust audits. Enforces the Proof Ladder, canonical evidence tiers (static < synthetic-real-path < authorized-deployed), 3-tier verification + formal models, non-vacuous negative controls, anti-bypass guards, and fail-closed review gates. |
<!-- derive:skills:end -->

## How agents find them

An agent sees the router and one line about each skill, and nothing else until it opens one. A skill left to be found by its one line was opened in 0 of 20 test runs. So the router links every skill by its full path, and a commit that leaves one out is refused.

## How they improve

Claude Code, pi, and Antigravity already log every session on your machine. The `retrospective` skill reads those logs, and nothing needs to be kept up by hand.

- Fix the local cause in its own project. If a shared skill failed, [capture a screened seed](own/report-skill-issue/SKILL.md) rather than editing the skill mid-project. A repeat adds a witness to the existing issue.
- The Principal Architect [reconciles the related seeds across the library](own/distill/SKILL.md#whole-corpus-check), putting each rule or code check in one home and deleting superseded rules.
- When a new model arrives, [check whether old rules still earn their place](own/distill/references/landing-check.md).

The reason for each change is in its commit message. `git log -p own/verify/SKILL.md` shows the history of that skill.

## Commands

- **`skills-digest`** summarizes your recent agent sessions: what they cost, what failed, and how often each skill was opened. It only reads. To run a review every day, see [own/retrospective/README.md](own/retrospective/README.md).
- **`skills-check-public <draft>`** screens a draft for private details from any project. For public skill seeds, follow the [full privacy gate](own/report-skill-issue/SKILL.md), not just the general-shapes scan.
- **[tools/guard](tools/guard/README.md)** is an optional hook that refuses a few risky shell commands. It is off until you turn it on.

Optional worker launchers are installed independently of this library.

## Changing a skill

1. Use the [whole-corpus check](own/distill/SKILL.md#whole-corpus-check) to admit the change. Edit the governing `SKILL.md` under `own/` and follow the [landing checks](own/distill/references/landing-check.md).
2. To add a skill, create the folder and link it from [own/principles/SKILL.md](own/principles/SKILL.md). To remove one, delete the folder and its link.
3. Run `python3 tools/derive/derive.py all --write` to refresh the table above and the plugin manifests.
4. Commit. The hook that `install.sh` turned on checks everything:

| Check | What it stops |
|---|---|
| `gitleaks` | keys and tokens |
| [tools/check_public.py](tools/check_public.py) | private paths and names |
| [tools/refcheck/refcheck.py](tools/refcheck/refcheck.py) | dead links, skills the router does not reach, descriptions a tool cannot load, commands that work only inside this repo |
| [tools/derive/derive.py](tools/derive/derive.py) | an out-of-date table or manifest |
| [tools/guard_diff.py](tools/guard_diff.py) | unconditional test skips, silent `except: pass`, blanket suppressions, or unacknowledged assertion deletions |
| the tests, when code changes | broken tools, including an upgrade from the previous release |

To have your own private names checked as well, list them, one pattern per line, in `~/.config/skills/private-terms.txt`. The list stays on your machine.

## Upgrading from before 22 December 2026

The [skill table](#the-skills) lists the current standalone skills. The `principles` router links directly to the others. `install.sh` updates the links, removes dead command symlinks pointing into this repo from `~/.local/bin`, and prunes retired `pi` extensions from `~/.pi/agent/settings.json`.

Retired hooks and commands from earlier releases (`policy_engine`, `intake-gate`, `plain-guard`, `session-start`, `skills-maintain`, `skills-handoff`, `vendor-watch`) have been removed cleanly with zero no-op shims. If an older machine's Claude Code settings, Antigravity hooks, git hooks, or crontab still invoke one of those paths, remove that entry when upgrading.

## What is known, and what is not

An earlier version was tried on 23 tasks taken from real mistakes. Claude Opus 5.5 got 10 right with the skills and 5 without, and used about 3.5 times as many tokens. This version has been checked by reading it against 77 recorded mistakes, not by running models on it. Weaker models open skills less often.

## License

[MIT](LICENSE). A few parts adapt other people's work under CC BY 4.0 and Apache 2.0. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
