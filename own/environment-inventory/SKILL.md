---
name: environment-inventory
description: Take inventory of what the environment exposes to the agent (harness tools, hooks and events, settings, models, host machine, installed libraries, accounts and quotas, data stores, automation) before relying on it. Fires when a design or fix you are writing is about to assume a capability; when a build brief's components name a tool, library, hook or account; when pathfinder or eliminate-the-class reaches mechanisms; or when a run failed on a capability that was absent or not installed.
---

An **inventory** is the agent's map of its own environment: every capability the harness, the machine, the accounts and the data stores expose, how to invoke each, and whether the work uses it today. Designs built without one rebuild what already exists, or assume something that is missing. Two examples from the project this skill came from: a settle hook sat unused while the lead was designing a waker, and a numeral checker silently ran on a fallback for weeks because the analysers it imported were never installed.

A file of facts about the environment goes **stale** the day something is installed, upgraded or expires. So the inventory stores no facts that a lookup can produce. It is **derived**, the way a build is:

<!-- kit:rules:begin id=derived -->
- **V-01** **Lookups:** the stored part. For each layer, the commands and sources that enumerate it (`pip list`, `df -h`, the harness's event list from its type definitions, the keys page, CI config). These change only when the environment gains a new kind of thing.
  - **Notes:** also stored. These are what no lookup can return: why a capability is or isn't used, a gotcha, the past problem it served. Each note is keyed to the lookup output it explains.
  - **Snapshot:** never stored as truth. Run the lookups at use time; the snapshot is as old as the task, never older.
  > case: kit/cases/V-01.md
- **V-02** Staleness is caught by construction. A capability in the snapshot with no note is **new**: something changed, so read it. A note whose key the snapshot no longer returns is **orphaned**: the capability left, so the note goes. A harness or tool version that differs from the one recorded beside the lookups means re-walk that layer's sources for new kinds of thing.
  > case: kit/cases/V-02.md
<!-- kit:rules:end -->

## Steps

### 1. Derive the snapshot

Use the inventory directory the project's instructions name. If none is named, create `environment/` at the project's notes root, holding `lookups` (one runnable command per entry, grouped by layer, with the source version each layer was enumerated at) and `notes.md`. Add one line naming the directory to the project's instructions. Run the lookups for the layers this task touches.

Done when: a fresh snapshot exists for those layers, and every new capability and orphaned note is listed.

### 2. Re-walk a layer when its kinds may have changed

<!-- kit:rules:begin id=rewalk -->
- **V-03** Do this when the layer has no lookups yet, when its recorded version differs from the live one, or when a new capability appeared in step 1. Walk its sources: installed code, docs and type definitions, config, `--help`, and the upstream project's docs on the web (cite URLs).
  - **Harness:** tools, hooks and events (turn, settle, compaction, session), extension API, settings, skills loading, models and providers, memory, subagent limits, cache behaviour.
  - **Host:** OS and architecture, disk per mount, CPU, GPU and RAM, CLIs and libraries. Include every library the code imports optionally or guards, and test whether it imports.
  - **Services and accounts:** keys, free tiers, quotas, rate limits, spend caps, expiry, per-call cost, and what each provider does with the data sent to it.
  - **Data:** stores, run logs, records, caches, backups, and where each lives.
  - **Automation:** CI, deploy, scheduled jobs, approval and notification channels.
  > case: kit/cases/V-03.md
<!-- kit:rules:end -->

Turn each kind of thing found into a lookup; write a note only for what the lookup cannot say.

Done when: each re-walked layer's lookups return every capability its sources name, or a "none found" line giving the exact query and scope; the layer's version is updated.

### 3. Hold the snapshot against the task

<!-- kit:rules:begin id=hold -->
- **V-04** List each unused capability that bears on the current problem or a past one, naming the problem. List each capability the code or the design assumes that the snapshot shows absent, disabled or off the path production takes; it is the first suspect, ahead of any new design.
  > case: kit/cases/V-04.md
<!-- kit:rules:end -->

Done when: the task's notes carry both lists, each item citing the lookup that produced it.
