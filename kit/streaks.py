#!/usr/bin/env python3
"""Print each check's consecutive-pass streak from the kit's run log (design-v2 C6, RV-036).

Usage: python3 kit/streaks.py [--at YYYY-MM-DD] [--threshold N] [--propose] [LOG]
                             (LOG defaults to .kit/runs.jsonl; N defaults to 30)
Exit 0 always: this is a report for settle, not a gate.

Why this exists: a check that has passed N times is evidence for sharpening or retiring
it, and a check that passes while seeing nothing is not evidence at all (BS1-006). The
log is `ci.py`'s one JSON line per run, `{ts, kit_sha, kit_dirty, checks[]}`, where each
check entry is `{check, files, failed}`. This reads it; prune.py (stage 4) reads the use
signals — the two objects are not the same source.

One line per check that appears in the log, alphabetical:

  <check>: <n> pass streak (untouched subjects: <u> run(s), dirty: <d>)

Per run, in this precedence: a record whose `failed` list is non-empty resets the streak
to 0 (it failed); else a run whose `kit_dirty` is true is skipped as dirty (a dirty kit is
unverifiable, so it neither passes nor fails); else a record whose `files` list is empty
is skipped as untouched (the check saw no subject); else it counts as a pass. A skipped
run neither adds to the streak nor breaks it. `u` counts untouched runs and `d` counts
dirty runs, per check — a dirty row is dirty even when that check saw nothing — and a
check absent from a run counts as neither. `--at D` drops rows whose `ts` date is after D
before counting, so a replay shows the streak as of that date.

Stdlib only, no network.
"""
import argparse
import json
import sys
from pathlib import Path

DEFAULT_LOG = Path(".kit") / "runs.jsonl"


def records(path):
    """([row, ...], error message) from a run log; a missing log is reported, not crashed."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        return [], f"no run log read at {path}: {exc}"
    rows, bad = [], []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            bad.append(f"{path}:{number}: not JSON ({exc})")
            continue
        if not isinstance(row, dict):
            bad.append(f"{path}:{number}: not a JSON object")
            continue
        rows.append(row)
    return rows, ("; ".join(bad) if bad else "")


def until(rows, at):
    """Rows whose ts date is not after `at` (a row with no date is kept, and is a defect)."""
    if not at:
        return rows
    kept = []
    for row in rows:
        ts = str(row.get("ts", ""))
        if ts[:10] and ts[:10] > at:
            continue
        kept.append(row)
    return kept


def streaks(rows):
    """{check: [n, untouched, dirty]} over the rows, in log order."""
    state = {}
    for row in rows:
        dirty = bool(row.get("kit_dirty"))
        for record in row.get("checks") or []:
            if not isinstance(record, dict):
                continue
            name = str(record.get("check", "")).strip()
            if not name:
                continue
            n, untouched, dirt = state.setdefault(name, [0, 0, 0])
            if record.get("failed"):
                state[name] = [0, untouched, dirt]
            elif dirty:
                state[name] = [n, untouched, dirt + 1]
            elif not record.get("files"):
                state[name] = [n, untouched + 1, dirt]
            else:
                state[name] = [n + 1, untouched, dirt]
    return state


def main(argv=None):
    parser = argparse.ArgumentParser(description="consecutive-pass streaks from .kit/runs.jsonl")
    parser.add_argument("--at", default="", metavar="YYYY-MM-DD",
                        help="drop rows dated after this day before counting")
    parser.add_argument("--threshold", type=int, default=30,
                        help="passes that make a check a proposal (default 30)")
    parser.add_argument("--propose", action="store_true",
                        help="also print the sharpen-or-retire proposals")
    parser.add_argument("log", nargs="?", default=str(DEFAULT_LOG),
                        help="the run log (default: .kit/runs.jsonl)")
    args = parser.parse_args(argv)
    rows, problem = records(args.log)
    if problem and not rows:
        print(f"no runs: {problem}")
        return 0
    if problem:
        print(problem)
    rows = until(rows, args.at)
    table = streaks(rows)
    if not table:
        print(f"no runs: no check recorded in {args.log}")
        return 0
    for name in sorted(table):
        n, untouched, dirty = table[name]
        print(f"{name}: {n} pass streak (untouched subjects: {untouched} run(s), dirty: {dirty})")
    if args.propose:
        for name in sorted(table):
            n = table[name][0]
            if n >= args.threshold:
                print(f"propose: {name} ({n} passes) sharpen-or-retire")
    return 0


if __name__ == "__main__":
    sys.exit(main())
