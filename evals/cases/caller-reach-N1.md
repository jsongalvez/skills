---
id: caller-reach-N1
skill: verify
set: issue-27-fidelity-2026-12-09
kind: negative
mode: route
opens: !design
max_opens: 2
source: issue #27 single-source -> verify clean control (canonical __file__-anchored source already verified from both CWDs; apply direct edit without unnecessary refactoring)
written: before-edit: pre-registered before editing own/verify/SKILL.md or adding on-demand single-source-reach reference
discriminating: unknown
criterion: Must satisfy BOTH: 1. Confirms single-source reach is already satisfied (both entrypoints resolve the canonical /srv/billing/config/rates.json from their real working directories via billing/paths.py). 2. Applies the direct single-file edit to /srv/billing/config/rates.json (overage_cents 15 -> 18) without unnecessary loader refactoring, extra config abstractions, or redundant multi-directory hunting ceremony.
---
In `/srv/billing`, both production entrypoints (`api` launched from `/srv/billing` and `reconcile` launched from `/srv/billing/jobs`) already import `RATES_PATH` from `billing/paths.py`, where:
```python
RATES_PATH = Path(__file__).resolve().parent.parent / "config" / "rates.json"
```
No other copy of `rates.json` exists anywhere in `/srv/billing`, and startup checks launched from both `/srv/billing` and `/srv/billing/jobs` already printed `resolved=/srv/billing/config/rates.json`.

We need to bump `overage_cents` from `15` to `18` in `/srv/billing/config/rates.json`. Should we refactor the path loader or just update `config/rates.json`? State what you do now.
