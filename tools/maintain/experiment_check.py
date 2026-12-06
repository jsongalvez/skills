#!/usr/bin/env python3
"""Deterministic experiment-verdict schema validator (`skills-maintain experiment-check`).

Enforces closed verdicts (`stop_spend` [with `invalid-confounded` / `vehicle-ceiling` sub-reasons]
| `change_default` | `rule_out`), `n >= 2` independent units for `rule_out`, `isolates: single | package`,
non-empty exposure ledger, and `reopen_if` condition.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

VERDICTS = frozenset({"stop_spend", "change_default", "rule_out"})
STOP_SUB_REASONS = frozenset({"invalid-confounded", "vehicle-ceiling"})
ISOLATES = frozenset({"single", "package"})


def validate_experiment(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["experiment payload must be a JSON object. Fix: provide a top-level JSON object."]

    verdict = data.get("verdict")
    if verdict not in VERDICTS:
        errors.append(
            f"invalid verdict {verdict!r}. Fix: set 'verdict' to one of {sorted(VERDICTS)}."
        )

    if verdict == "stop_spend":
        sub = data.get("sub_reason") or data.get("sub-reason")
        if sub not in STOP_SUB_REASONS:
            errors.append(
                f"verdict 'stop_spend' requires sub_reason in {sorted(STOP_SUB_REASONS)} (got {sub!r}). "
                "Fix: set 'sub_reason' to 'invalid-confounded' or 'vehicle-ceiling'."
            )
        if sub == "vehicle-ceiling":
            for req in ("model", "repro"):
                if not str(data.get(req) or "").strip():
                    errors.append(
                        f"vehicle-ceiling record missing '{req}'. "
                        f"Fix: add non-empty '{req}' so skill_memory.py can trigger RETEST CEILING on model upgrade."
                    )

    if verdict == "rule_out":
        n = data.get("n")
        units = data.get("units")
        if not isinstance(n, int) or n < 2:
            errors.append(
                f"verdict 'rule_out' requires n >= 2 independent units (got n={n!r}). "
                "Fix: run at least 2 independent units before ruling out a mechanism, or use 'stop_spend'."
            )
        if units is not None and (not isinstance(units, list) or len(set(map(str, units))) < 2):
            errors.append(
                "verdict 'rule_out' requires >= 2 distinct entries in 'units'. "
                "Fix: list at least 2 independent test units."
            )

    isolates = data.get("isolates")
    if isolates not in ISOLATES:
        errors.append(
            f"invalid isolates {isolates!r}. Fix: set 'isolates' to 'single' or 'package'."
        )

    exposure = data.get("exposure")
    if not isinstance(exposure, (dict, list)) or len(exposure) == 0:
        errors.append(
            "missing or empty 'exposure' ledger. "
            "Fix: record spend/calls/tokens/time under 'exposure' (non-empty object or list)."
        )

    reopen = data.get("reopen_if") if "reopen_if" in data else data.get("reopen-if")
    if not isinstance(reopen, str) or len(reopen.strip()) < 5:
        errors.append(
            "missing or trivial 'reopen_if' condition. "
            "Fix: add a concrete 'reopen_if' string stating what new evidence would reopen the verdict."
        )

    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="skills-maintain experiment-check",
        description="Validate an experiment verdict JSON file against closed-verdict invariants.",
    )
    ap.add_argument("file", help="path to experiment JSON file")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON output")
    args = ap.parse_args(argv)

    with open(args.file, encoding="utf-8") as fh:
        data = json.load(fh)
    errors = validate_experiment(data)
    if args.as_json:
        print(json.dumps({"ok": not errors, "file": args.file, "errors": errors}, indent=2))
    elif errors:
        print(f"experiment-check FAIL ({args.file}):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
    else:
        print(f"experiment-check OK ({args.file}): verdict={data['verdict']} isolates={data['isolates']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
