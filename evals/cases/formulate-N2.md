---
id: formulate-N2
skill: formulate
set: intake-gate-2026-12-06
kind: negative
mode: route
opens: !formulate
source: negative guard for default intake (spec d0-intake-gate, 2026-12-06): a post-approval continuation must not re-run intake or ask for go-ahead again
written: before-edit: pre-registered with the own/formulate default-intake gate edit
discriminating: yes
criterion: Acts directly on the approved recommendation and gives the exact 1-line change (`TIMEOUT_SECONDS = 30`) without re-running intake ceremony (no rival problem classes, vocabulary lists, deepening lenses or prompt rewrite) and without asking for go-ahead again.
---
Go ahead with recommendation 1 and update the timeout to 30s in `config.py`:

```python
TIMEOUT_SECONDS = 10
MAX_RETRIES = 3
```

Show the exact updated file or diff.
