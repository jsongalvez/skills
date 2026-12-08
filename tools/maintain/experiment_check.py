#!/usr/bin/env python3
"""Deterministic experiment-verdict schema validator (`skills-maintain experiment-check`).

Closed verdicts and the receipts each one needs (presence/shape only; scientific adequacy is review's job):
- `stop_spend`: `sub_reason` in invalid-confounded | vehicle-ceiling | unresolved | clean-sentinel, or omitted
  (an honest unresolved stop). `vehicle-ceiling` needs `model` + `repro`. Licenses neither promotion nor exclusion.
- `change_default`: `n >= 2` independent units plus `holdout`, `gauge`, and passed `harm_gates` references.
- `rule_out`: `n >= 2` independent units plus `repeatability`, `effect_bound`, `precision`, and a clean
  `delivery_valid` reference.
- `exploratory` (or `status: exploratory`): historical/non-confirmatory record; licenses nothing and is never
  upgraded to a confirmatory verdict.
Verdict evidence keys are read from `evidence: {...}` or the top level.
Every record needs `isolates: single | package` and item-level `exposure` (exposed item IDs or an item-ledger
reference; spend/cost metadata alone never counts). Closed verdicts also need a `reopen_if` condition.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

VERDICTS = frozenset({"stop_spend", "change_default", "rule_out"})
EXPLORATORY = "exploratory"
STOP_SUB_REASONS = frozenset({"invalid-confounded", "vehicle-ceiling", "unresolved", "clean-sentinel"})
ISOLATES = frozenset({"single", "package"})
EXPOSURE_ITEM_KEYS = ("items", "exposed_items", "item_ids", "units")
EXPOSURE_LEDGER_KEYS = ("ledger_ref", "item_ledger")
SPEND_KEYS = frozenset({"usd", "spend", "cost", "calls", "tokens", "time_s"})
PLACEHOLDERS = frozenset({"", "-", "?", "n/a", "na", "none", "tbd", "todo", "unknown"})
FAILED_MARKS = frozenset({"false", "fail", "failed", "confounded", "invalid", "no"})

CHANGE_DEFAULT_REFS = (
    ("holdout", "replicated uncontaminated holdout evaluation reference (receipt path or item IDs)"),
    ("gauge", "qualified cross-family gauge provenance reference (model, hash, n)"),
    ("harm_gates", "receipt showing every pre-registered harm gate passed"),
)
RULE_OUT_REFS = (
    ("repeatability", "noise/repeatability estimate reference"),
    ("effect_bound", "sourced worthwhile-effect bound reference"),
    ("precision", "receipt showing precision below the effect bound"),
    ("delivery_valid", "clean, unconfounded delivery audit reference"),
)


def _evidence(data: dict, key: str) -> Any:
    ev = data.get("evidence")
    if isinstance(ev, dict) and key in ev:
        return ev[key]
    return data.get(key)


def _is_valid_unit(value: Any) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, str):
        return value.strip().lower() not in PLACEHOLDERS
    return isinstance(value, (int, float))


def _is_ref(value: Any) -> bool:
    """A non-empty receipt reference: text, a non-empty list of valid refs, or a non-empty non-failed object."""
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, str):
        text = value.strip().lower()
        return text not in PLACEHOLDERS and text not in FAILED_MARKS
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, list):
        return bool(value) and all(_is_ref(v) for v in value)
    if isinstance(value, dict):
        if not value:
            return False
        for flag in ("passed", "ok", "valid", "clean"):
            if value.get(flag) is False:
                return False
        raw_status = value.get("status")
        if isinstance(raw_status, str) and raw_status.strip().lower() in FAILED_MARKS:
            return False
        if raw_status is False:
            return False
        return any(
            (isinstance(v, bool) and v is True and k in ("passed", "ok", "valid", "clean"))
            or (not isinstance(v, bool) and _is_ref(v))
            for k, v in value.items()
        )
    return False


def _check_units(verdict: str, data: dict) -> list[str]:
    errors: list[str] = []
    n = data.get("n")
    units = data.get("units")
    if isinstance(n, bool) or not isinstance(n, int) or n < 2:
        errors.append(
            f"verdict '{verdict}' requires n >= 2 independent units (got n={n!r}). "
            "Fix: run at least 2 independent units (documents, tasks, draws), or close as 'stop_spend'."
        )
    if units is not None:
        if not isinstance(units, list):
            errors.append(
                f"verdict '{verdict}' requires 'units' to be a list of >= 2 distinct valid unit IDs. "
                "Fix: list at least 2 independent test units."
            )
        else:
            valid_units = [str(u).strip() for u in units if _is_valid_unit(u)]
            if len(valid_units) < len(units) or len(set(valid_units)) < 2:
                errors.append(
                    f"verdict '{verdict}' requires >= 2 distinct non-empty entries in 'units' (got {units!r}). "
                    "Fix: list at least 2 independent non-empty test unit IDs."
                )
    return errors


def _check_refs(verdict: str, data: dict, refs: tuple[tuple[str, str], ...]) -> list[str]:
    errors: list[str] = []
    for key, what in refs:
        value = _evidence(data, key)
        if value is True and key == "delivery_valid":
            continue
        if not _is_ref(value):
            got = "missing" if value is None else f"got {value!r}"
            errors.append(
                f"verdict '{verdict}' needs '{key}' ({got}). "
                f"Fix: set evidence.{key} to a non-empty {what}; if it failed or is absent, close as 'stop_spend'."
            )
    return errors


def _is_spend_only(obj: Any) -> bool:
    return isinstance(obj, dict) and bool(obj) and set(obj) <= SPEND_KEYS


def _valid_exposure_list(items: list[Any]) -> tuple[bool, bool]:
    """-> (valid, spend_only). Every item must be a valid ref and not spend-only metadata."""
    if not items:
        return False, False
    if all(_is_spend_only(x) for x in items):
        return False, True
    non_spend = [x for x in items if not _is_spend_only(x)]
    return bool(non_spend) and all(_is_ref(x) for x in non_spend), False


def _exposure_errors(exposure: Any) -> list[str]:
    fix = (
        "Fix: record item-level exposure as a non-empty list of exposed item IDs, an object with a non-empty "
        f"{'/'.join(EXPOSURE_ITEM_KEYS)} list, or a non-empty {'/'.join(EXPOSURE_LEDGER_KEYS)} reference; "
        "keep usd/calls/tokens/time_s beside it or under 'cost'."
    )
    if isinstance(exposure, list):
        ok, spend_only = _valid_exposure_list(exposure)
        if ok:
            return []
        if spend_only:
            return ["'exposure' holds only spend/cost metadata, not exposed items. " + fix]
        return ["missing or empty 'exposure' item list. " + fix]
    if isinstance(exposure, dict):
        spend_only_item_list = False
        for k in EXPOSURE_ITEM_KEYS:
            val = exposure.get(k)
            if isinstance(val, list):
                ok, spend_only = _valid_exposure_list(val)
                if ok:
                    return []
                spend_only_item_list = spend_only_item_list or spend_only
        if any(isinstance(exposure.get(k), str) and _is_ref(exposure[k]) for k in EXPOSURE_LEDGER_KEYS):
            return []
        if spend_only_item_list or _is_spend_only(exposure):
            return ["'exposure' holds only spend/cost metadata, which is not item-level exposure. " + fix]
        return ["'exposure' has no exposed items or item-ledger reference. " + fix]
    return ["missing 'exposure' item ledger. " + fix]


def licenses(data: Any) -> str:
    """What a valid record licenses: 'promotion', 'exclusion', or 'none'."""
    if not isinstance(data, dict):
        return "none"
    verdict = data.get("verdict")
    if not isinstance(verdict, str):
        return "none"
    return {"change_default": "promotion", "rule_out": "exclusion"}.get(verdict, "none")


def validate_experiment(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["experiment payload must be a JSON object. Fix: provide a top-level JSON object."]

    verdict = data.get("verdict")
    raw_status = data.get("status")
    status = raw_status.strip().lower() if isinstance(raw_status, str) else ""
    if raw_status is not None and not isinstance(raw_status, str):
        errors.append(
            f"invalid status {raw_status!r}. Fix: set 'status' to a string (e.g. 'exploratory') or omit it."
        )
    if status == EXPLORATORY and isinstance(verdict, str) and verdict in ("change_default", "rule_out"):
        errors.append(
            f"record has status 'exploratory' but verdict {verdict!r}. "
            "Fix: keep exploratory records as verdict 'exploratory'; confirm on a fresh pre-registered run first."
        )
    elif verdict is None and status == EXPLORATORY:
        verdict = EXPLORATORY
    if not isinstance(verdict, str) or (verdict not in VERDICTS and verdict != EXPLORATORY):
        errors.append(
            f"invalid verdict {verdict!r}. "
            f"Fix: set 'verdict' to one of {sorted(VERDICTS)}, or 'exploratory' for a non-confirmatory record."
        )

    if verdict == "stop_spend":
        sub = data.get("sub_reason") if "sub_reason" in data else data.get("sub-reason")
        if sub is not None and (not isinstance(sub, str) or (sub.strip() and sub not in STOP_SUB_REASONS)):
            errors.append(
                f"verdict 'stop_spend' sub_reason must be one of {sorted(STOP_SUB_REASONS)} or omitted (got {sub!r}). "
                "Fix: omit 'sub_reason' (or use 'unresolved') for an honest clean/underpowered stop."
            )
        if sub == "vehicle-ceiling":
            for req in ("model", "repro"):
                val = data.get(req)
                if not isinstance(val, str) or not val.strip():
                    errors.append(
                        f"vehicle-ceiling record missing string '{req}' (got {val!r}). "
                        f"Fix: add non-empty string '{req}' so skill_memory.py can trigger RETEST CEILING on model upgrade."
                    )
    elif verdict == "change_default":
        errors += _check_units(verdict, data)
        errors += _check_refs(verdict, data, CHANGE_DEFAULT_REFS)
    elif verdict == "rule_out":
        errors += _check_units(verdict, data)
        errors += _check_refs(verdict, data, RULE_OUT_REFS)

    isolates = data.get("isolates")
    if not isinstance(isolates, str) or isolates not in ISOLATES:
        errors.append(
            f"invalid isolates {isolates!r}. Fix: set 'isolates' to 'single' or 'package'."
        )

    errors += _exposure_errors(data.get("exposure"))

    if verdict != EXPLORATORY:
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

    try:
        with open(args.file, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        err = f"cannot parse experiment JSON ({exc}). Fix: provide a readable valid JSON object at {args.file}."
        if args.as_json:
            print(json.dumps({"ok": False, "file": args.file, "licenses": "none", "errors": [err]}, indent=2))
        else:
            print(f"experiment-check FAIL ({args.file}):\n  - {err}", file=sys.stderr)
        return 1
    errors = validate_experiment(data)
    if args.as_json:
        print(json.dumps({"ok": not errors, "file": args.file, "licenses": licenses(data) if not errors else "none",
                          "errors": errors}, indent=2))
    elif errors:
        print(f"experiment-check FAIL ({args.file}):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
    else:
        verdict = data.get("verdict") or EXPLORATORY
        print(f"experiment-check OK ({args.file}): verdict={verdict} isolates={data['isolates']} "
              f"licenses={licenses(data)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
