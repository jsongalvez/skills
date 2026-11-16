---
name: environment-inventory
description: Take inventory of what the environment exposes to the agent (harness tools, hooks and events, settings, models, host machine, installed libraries, accounts and quotas, data stores, automation) before designing or fixing anything. Use when a design or fix depends on what the agent, machine or accounts can do; when pathfinder reaches mechanisms; or when a fix assumed a capability that turned out absent or unused.
---

An **inventory** is the agent's map of its own environment: every capability the harness, the machine, the accounts and the data stores expose, how to invoke each, and whether the work uses it today. Designs built without one rebuild what already exists, or assume something that is missing. Two examples from the project this skill came from: a settle hook sat unused while the lead was designing a waker, and a numeral checker silently ran on a fallback for weeks because the analysers it imported were never installed.

An inventory is a **cache** of lookups, and caches go stale. So every entry carries the command or source that re-verifies it and the date it was last checked. Treat the environment as the truth and the entry as a copy of it.

## Steps

### 1. Find the inventory and check it is fresh

Use the inventory file the project's instructions name. If none is named, create `ENVIRONMENT.md` at the project's notes root and add one line naming it to the project's instructions. For each entry in the layers this task touches, re-run its lookup. If the result differs, update the entry. If the lookup can't run, mark the entry stale.

Done when: every entry the task relies on was re-verified today or is marked stale.

### 2. Enumerate every layer

Walk each layer from its sources: installed code, docs and type definitions, config files, `--help`, the upstream project's docs on the web (cite URLs), and the absence checks too.

- **Harness:** built-in and plugin tools, hooks and events (before and after turn, settle, compaction, session start), the extension API, settings, skills and how they load, models and providers, memory and compaction, subagent limits, cache behaviour.
- **Host:** OS and architecture, disk per mount, CPU, GPU and RAM, installed CLIs and language libraries. Also list every library the code imports optionally or guards, and whether it is actually installed.
- **Services and accounts:** API keys, free tiers, quotas, rate limits, spend caps, expiry, the per-call cost, and what each provider does with the data sent to it.
- **Data:** stores, run logs, records, caches, backups, and where each lives.
- **Automation:** CI, deploy, scheduled jobs, approval channels, notification paths.

Done when: each layer has entries, or a "none found" line giving the exact query and its scope.

### 3. Write each entry

For each capability, write one line or row:

- what it does;
- how to invoke it (`file:line`, a command, or a URL);
- its limits and cost;
- whether the work uses it today, with the place it is used;
- the lookup that re-verifies it;
- the date it was checked.

Done when: no entry lacks a lookup or a date.

### 4. Hold the inventory against the task

List each unused capability that bears on the current problem or a past one, naming the problem. List each capability the code or the design assumes that the inventory shows absent, disabled or off the path production takes; it is the first suspect, ahead of any new design.

Done when: the task's notes carry both lists, each item citing its inventory entry.
