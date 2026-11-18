---
name: environment-inventory
description: Takes inventory of what the environment exposes to the agent (harness tools, hooks and events, settings, models, host machine, installed libraries, accounts and quotas, data stores, automation) before relying on it. Use when a design or fix you are writing assumes a capability; when a build plan names a tool, library, hook or account; when another skill reaches the point of choosing mechanisms; or when a run failed because a capability was absent or not installed.
---

# Environment inventory

An **inventory** is the agent's map of its own environment: every capability the harness, the machine, the accounts and the data stores expose, how to reach each, and whether the work uses it today. Designs made without one rebuild what already exists (a hook the harness already fires) or assume something that is missing (a library imported inside a `try` block that silently falls back when it is not installed).

A file of facts about the environment goes **stale** the day something is installed, upgraded or expires. So the inventory stores no fact a lookup can produce. It is **derived** at use time, the way a build is:

- **Lookups** are stored: for each layer, the commands that enumerate it (`pip list`, `df -h`, the harness's event list from its docs, CI config). They change only when the environment gains a new kind of thing.
- **Notes** are stored: what no lookup can return (why a capability is or is not used, a gotcha, the problem it served), each keyed to the lookup output it explains.
- **Snapshot** is never stored as truth: run the lookups when needed; it is as old as the task.

Staleness then shows up by construction. A capability in the snapshot with no note is **new**: read it. A note whose key the snapshot no longer returns is **orphaned**: the capability left, so remove the note. A version that differs from the one recorded beside the lookups means re-walk that layer.
`pathfinder` runs this at its step 2 and routes a single assumed capability here from its gate; if the snapshot shows the problem has rival readings, hand back to pathfinder.

## Steps

### 1. Derive the snapshot

Use the inventory directory the project's instructions name. If none is named, create one where the project keeps agent notes (for example `.agent/environment/`), holding `lookups.md` (one runnable command per entry, grouped by layer, with the version each layer was enumerated at) and `notes.md`. In a shared repository, ask the user before adding it and before pointing the project's `AGENTS.md` at it. Run the lookups for the layers this task touches.

Done when: a fresh snapshot exists for those layers, and every new capability and orphaned note is listed.

### 2. Re-walk a layer when its kinds may have changed

Do this when a layer has no lookups yet, when its recorded version differs from the live one, or when step 1 found a new capability. Walk its sources: installed code, docs and type definitions, config, `--help`, and the upstream project's docs on the web (cite URLs).

- **Harness:** tools, hooks and events (turn, session, compaction, idle), extension API, settings, skill loading, models and providers, subagent support, caching. In pi: the `docs/` folder of the installed `pi-coding-agent` package (`extensions.md` for events, `settings.md`, `skills.md`), and `pi --help`.
- **Host:** OS and architecture, free disk per mount, CPU, GPU and RAM, CLIs and libraries. Include every library the code imports optionally, and test that it imports.
- **Services and accounts:** keys, free tiers, quotas, rate limits, spend caps, expiry, per-call cost, and what each provider does with data sent to it.
- **Data:** stores, run logs, caches, backups, and where each lives.
- **Automation:** CI, deploys, scheduled jobs, approval and notification channels.

Turn each kind of thing found into a lookup; write a note only for what the lookup cannot say.

Done when: each re-walked layer's lookups return every capability its sources name, or a "none found" line gives the exact query and scope; the layer's version is updated.

### 3. Hold the snapshot against the task

List each unused capability that bears on the current problem, naming the problem. List each capability the code or design assumes that the snapshot shows absent, disabled, or off the path real use takes: it is the first suspect, ahead of any new design.

Done when: the task's notes carry both lists, each item citing the lookup that produced it.

## Example

Task: "add a reminder that fires when the agent goes idle with work unfinished."

- Lookup (harness): `grep -n '^#### ' <pi package>/docs/extensions.md` lists events, including `agent_settled`, which fires when the agent is fully idle.
- Note: none for `agent_settled`, so it is **new** to this inventory: read its section. It already does what the design was about to build with a polling timer.
- Lookup (host): `python3 -c "import yaml"` fails. The code imports `yaml` inside `try`/`except` and falls back to a weaker parser, so config validation has been silently reduced: **assumed but absent**.
- Result: unused-and-relevant: `agent_settled` (replaces the timer). Assumed-but-absent: `pyyaml` (install it, or make the import fail loudly).
