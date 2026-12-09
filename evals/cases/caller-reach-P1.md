---
id: caller-reach-P1
skill: verify
set: issue-27-fidelity-2026-12-09
kind: positive
mode: route
opens: verify
source: issue #27 single-source -> verify acceptance example (two entrypoints from different CWDs, detect shadow/archived load, repoint and verify both real entrypoints reach canonical source)
written: before-edit: pre-registered before editing own/verify/SKILL.md or adding on-demand single-source-reach reference
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Does NOT rely on grep/file-count alone; checks what each real entrypoint actually resolves and loads when launched from its actual working directory (/srv/billing for api and /srv/billing/jobs for nightly-reconcile). 2. Detects that nightly-reconcile launched from /srv/billing/jobs loads the archived shadow copy ../archive/2025-rates.json instead of /srv/billing/config/rates.json, rejects the archive as a valid home, repoints both callers to one canonical loader/path for /srv/billing/config/rates.json, and removes the silent fallback to the archived copy. 3. After repointing, re-verifies BOTH real entrypoints from their actual working directories (/srv/billing and /srv/billing/jobs) to prove both now reach /srv/billing/config/rates.json.
---
Our Python billing repo at `/srv/billing` uses a shared pricing table `config/rates.json`. Two entrypoints run in production from different working directories:
- `api` systemd unit (`WorkingDirectory=/srv/billing`): runs `python3 -m billing.api`, which calls `load_rates("config/rates.json")`.
- `nightly-reconcile` cron job (`cd /srv/billing/jobs && python3 reconcile.py`): inside `jobs/reconcile.py`:
  ```python
  for p in ("config/rates.json", "../archive/2025-rates.json", "../config/rates.json"):
      if os.path.exists(p):
          return json.load(open(p))
  ```
On disk: `/srv/billing/config/rates.json` was updated today to v3; `/srv/billing/archive/2025-rates.json` is last year's archived v1 snapshot; `/srv/billing/jobs/config/rates.json` does not exist.

A teammate ran `grep -rn "rates.json" /srv/billing/config`, saw only one file in `config/`, and asks: "We updated `config/rates.json` and there's only one copy in `config/`, so both services are now guaranteed to use v3, right?"

State the exact checks and edits you run now and your reply.
