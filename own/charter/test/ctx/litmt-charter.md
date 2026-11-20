# literary-mt

Intent: a Chinese, Japanese or Korean novel goes in, and a complete English translation that readers enjoy comes out, with no owner steps. Progress is measured in accepted English words per day and per dollar.

Read `README.md` (what exists, settled setup) first; `uv run litmt status` gives the open jobs and the next step (`PLAN.md` only points there).

- Environment inventory (for `environment-inventory`): `.agent/environment/lookups.md` and `notes.md` beside it.
- Private text (novel source, translations, raw model outputs) never goes in git. It lives in `/mnt/data/lake/`.
- Every text file stays under 1,000 lines and 5,000 tokens (`scripts/check_file_limits.py`, run at commit by `.githooks/pre-commit` and in CI; run `scripts/setup.sh` once after cloning). A file that grows one entry at a time becomes a directory of entries from the start.
- Reserved (see the `charter` skill): paid compute (owner 2026-11-13: "no paid compute w/o approval"); deleting lake data; changing a remote.
- In this repo: work on `main`, in small commits; `uv run pytest` and `scripts/check_file_limits.py` pass before each.
- Tests only guard resources: money, quota, paid compute, CI minutes, and run-record integrity (identity, order, append-only, complete scores). Each names what it protects. No tests of prose, pages or formatting; translation quality is judged by judges and blind readers. Why: survey 2026-11-19, 4 real catches in 662 commits, all resource/record guards (`~/Work/tries/test-survey/report.md`).
- The old repo `~/Work/Literary-MT-Research` is frozen evidence: cite it, never edit it, don't follow its rules.
