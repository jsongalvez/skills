# Environment Inventory & Live Capability Probing

Open on demand from `frame` (before accepting capability/quota claims) or `diagnose` (when a capability fails or before claiming something is paid-only or owner-only). Runs beside `tools/deps/deps.py snapshot`; **never** create a static inventory file as a second source of truth.

## 1. Probe Live Layers (Never Rely on Memory)
Run `python3 tools/deps/deps.py snapshot` plus targeted live lookups across only the layers this task touches:
- **Host:** OS/arch, free disk per mount (`df -h`), RAM/CPU, installed local CLIs (including secret-intake helpers), and actual imports of optional libraries.
- **Harness:** installed extensions, hooks/events, settings, skill loading, subagent/worker capabilities (`--help`, package docs).
- **Services & accounts:** first-party accounts and **authorized third-party free-tier APIs/gateways** — verify live usability, quota remaining, auto-charge risk, and ToS boundaries with a real status/usage call (never cookies or logged-in scraping).
- **Data & automation:** logs, caches, queues, CI, and scheduled jobs.

## 2. Keep Probe States Distinct
Record each lookup with **version, source, timestamp, exact probe command, and practical gotchas**, using closed states ([explicit-states](../../explicit-states/SKILL.md)):
- **`PRESENT`** — verified live now.
- **`EMPTY` / `ORPHANED`** — layer probed cleanly and the item is absent (or previously seen and now gone).
- **`UNKNOWN`** — probe failed or timed out; retains last-known evidence and **proves nothing absent**.
- **`UNOBSERVED`** — layer or tool was outside the requested scope; **proves nothing absent**.

## 3. Hold Snapshot Against the Task & Record Unused Routes
- List **unused-and-relevant** capabilities already exposed by the host/harness, and **assumed-but-absent** dependencies (first suspect ahead of any redesign).
- For every promising route not taken, record **why** (quota exhausted, auth boundary, ToS rule, missing binary) so later sessions do not re-probe dead ends or wrongly escalate to paid/owner-only.
- If a provider/quota fails mid-run, run live usage checks across remaining open-plan providers in the same turn and update affected plans/briefs.

Done when: touched layers are probed live with exact states (`PRESENT`/`EMPTY`/`UNKNOWN`/`UNOBSERVED`), versions/timestamps/gotchas are noted, and untested free routes are checked before escalating.
