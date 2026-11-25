---
name: environment-inventory
description: Use when you are about to say only the owner, one machine or one account can do a step; when a design, plan or fix assumes a tool, library, hook, model, account or quota; or when a run failed because a capability was missing. Runs the project's stored lookups so you rely on what the environment really exposes, not on memory.
---

# Environment inventory

An **inventory** is the agent's map of its own environment: every capability the harness, the machine, the accounts and the data stores expose, how to reach each, and whether the work uses it today. Designs made without one rebuild what already exists (a hook the harness already fires) or assume something that is missing (a library imported inside a `try` block that silently falls back when it is not installed).

A file of facts about the environment goes **stale** the day something is installed, upgraded or expires. So the inventory stores no fact a lookup can produce. It is **derived** at use time, the way a build is:

- **Lookups** are stored: for each layer, the commands that enumerate it (`pip list`, `df -h`, the harness's event list from its docs, CI config). They change only when the environment gains a new kind of thing.
- **Notes** are stored: what no lookup can return (why a capability is or is not used, a gotcha, the problem it served), each keyed to the lookup output it explains.
- **Snapshot** is never stored as truth: run the lookups when needed; it is as old as the task.

Staleness then shows up by construction. A capability in the snapshot with no note is **new**: read it. A note whose key the snapshot no longer returns is **orphaned**: the capability left, so remove the note. A version that differs from the one recorded beside the lookups means re-walk that layer.
If the snapshot shows the problem has rival readings, hand back to pathfinder.

## Steps

### 1. Derive the snapshot

Use the inventory directory the project's instructions name. If none is named, create one where the project keeps agent notes (for example `.agent/environment/`), holding `lookups.md` (one runnable command per entry, grouped by layer, with the version each layer was enumerated at) and `notes.md`. Whether to ask first is the `principles` line "Asking him anything", not this skill. Run the lookups for the layers this task touches.

Done when: a fresh snapshot exists for those layers, and every new capability and orphaned note is listed.

### 2. Re-walk a layer when its kinds may have changed

Do this when a layer has no lookups yet, when its recorded version differs from the live one, or when step 1 found a new capability. Walk its sources: installed code, docs and type definitions, config, `--help`, and the upstream project's docs on the web (cite URLs).

- **Harness:** tools, hooks and events (turn, session, compaction, idle), extension API, settings, skill loading, models and providers, subagent support, caching. In pi: the `docs/` folder of the installed `pi-coding-agent` package (`extensions.md` for events, `settings.md`, `skills.md`), and `pi --help`.
- **Host:** OS and architecture, free disk per mount, CPU, GPU and RAM, user-installed local CLIs (such as secret-intake or bridge tools), and libraries. Include every library the code imports optionally, and test that it imports.
- **Services and accounts:** first-party accounts and authorized third-party free-tier APIs or data gateways — keys, free allowances, quotas, rate limits, spend caps, auto-charge risk, expiry, per-call cost, and what each provider does with data sent to it. Verify live usability with a real usage or quota call, not only a login or model-list check.
- **Data:** stores, run logs, caches, backups, and where each lives.
- **Automation:** CI, deploys, scheduled jobs, approval and notification channels.

Turn each kind of thing found into a lookup; write a note only for what the lookup cannot say.

Done when: each re-walked layer's lookups return every capability its sources name, or a "none found" line gives the exact query and scope; the layer's version is updated.

### 3. Hold the snapshot against the task

- **Unused and assumed:** list each unused capability that bears on the problem, and each capability the code or design assumes that the snapshot shows absent, disabled or off the real path (first suspect, ahead of any new design).
- **Depleted provider, key or quota:** run real usage calls this turn across every other provider and quota that open plans or helper briefs rely on, and update every plan or brief that assumed the failed one.
- **Before saying only the user, paid spend, or one machine can do it:** if every free route is already recorded unavailable today and only a money, account or user-standard decision remains, ask the owner directly with one recommendation per `principles` ("Asking him anything") without re-probing already-ruled-out routes (even if `notes.md` is empty); otherwise list each untested free route from the snapshot (including local helper CLIs such as secret-intake tools so secrets never pass through chat) and try or rule it out first. When a first-party vendor lacks a free tier or blocks access, search for authorized third-party free-tier APIs or commercial data gateways (checking free monthly or daily allowance, no-auto-charge risk, and ToS rules against logged-in scraping) before declaring the capability paid-only or inaccessible.

Done when: the task's notes carry these lists citing their lookups, real usage calls across open-plan providers ran this turn when a provider failed, and affected plans or briefs are updated.

## Example

Task: "add a reminder that fires when the agent goes idle with work unfinished."

- Lookup (harness): `grep -n '^#### ' <pi package>/docs/extensions.md` lists events, including `agent_settled`, which fires when the agent is fully idle.
- Note: none for `agent_settled`, so it is **new** to this inventory: read its section. It already does what the design was about to build with a polling timer.
- Lookup (host): `python3 -c "import yaml"` fails. The code imports `yaml` inside `try`/`except` and falls back to a weaker parser, so config validation has been silently reduced: **assumed but absent**.
- Result: unused-and-relevant: `agent_settled` (replaces the timer). Assumed-but-absent: `pyyaml` (install it, or make the import fail loudly).
