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
from decimal import Decimal
import json
import sys
from typing import Any

import re

VERDICTS = frozenset({"stop_spend", "change_default", "rule_out"})
EXPLORATORY = "exploratory"
STOP_SUB_REASONS = frozenset({"invalid-confounded", "vehicle-ceiling", "unresolved", "clean-sentinel"})
ISOLATES = frozenset({"single", "package"})
EXPOSURE_ITEM_KEYS = ("items", "exposed_items", "item_ids", "units")
EXPOSURE_LEDGER_KEYS = ("ledger_ref", "item_ledger")
ITEM_ID_KEYS = (
    "item_id", "id", "unit_id", "unit", "doc_id", "document_id",
    "case_id", "case", "sample_id", "task_id", "path", "name",
)
SPEND_KEYS = frozenset({"usd", "spend", "cost", "calls", "tokens", "time_s", "amount", "currency", "price", "budget"})
ATTESTATION_KEYS = frozenset({
    "passed", "ok", "valid", "clean", "status", "result", "verdict",
    "note", "notes", "comment", "comments", "message", "summary", "reason", "description",
})
BARE_ATTESTATIONS = frozenset({
    "true", "yes", "ok", "pass", "passed", "clean", "valid", "done", "good",
    "verified", "confirmed", "lgtm", "all good", "no issues", "passed all checks",
    "all checks passed", "all gates passed", "gates passed", "looks good",
})
BARE_ATTESTATION_PHRASE_RE = re.compile(
    r"^(?:all\s+)?(?:checks?|gates?|tests?|verifications?|audits?|delivery)\s+(?:passed|ok|clean|valid|good|verified)$"
    r"|^(?:passed|verified|confirmed|cleared)\s+(?:all\s+)?(?:checks?|gates?|tests?|audits?)$",
    re.I,
)
PLACEHOLDERS = frozenset({"", "-", "?", "n/a", "na", "none", "tbd", "todo", "unknown"})
FAILED_MARKS = frozenset({"false", "fail", "failed", "confounded", "invalid", "no"})
MONETARY_STR_RE = re.compile(
    r"^(?:[$€£¥₱]\s*\d+(?:\.\d+)?|\d+(?:\.\d+)?\s*(?:usd|eur|gbp|php|cents?|tokens?|calls?|ms|s|sec))$",
    re.I,
)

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
        text = value.strip().lower()
        return text not in PLACEHOLDERS and text not in BARE_ATTESTATIONS and not MONETARY_STR_RE.match(text)
    return isinstance(value, (int, float))


def _is_identifiable_str(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip().lower()
    if text in PLACEHOLDERS or text in FAILED_MARKS or text in BARE_ATTESTATIONS:
        return False
    if BARE_ATTESTATION_PHRASE_RE.match(text):
        return False
    if MONETARY_STR_RE.match(text):
        return False
    return True


def _is_ref(value: Any) -> bool:
    """An identifiable evidence reference: never a bare boolean, bare number, placeholder, or status-only dict."""
    if isinstance(value, (bool, int, float)) or value is None:
        return False
    if isinstance(value, str):
        return _is_identifiable_str(value)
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
        # Require at least one substantive non-attestation identifying field (never bare {"passed": true}).
        return any(
            k.strip().lower() not in ATTESTATION_KEYS and _is_ref(v)
            for k, v in value.items()
            if isinstance(k, str)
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
        if not _is_ref(value):
            got = "missing" if value is None else f"got {value!r}"
            errors.append(
                f"verdict '{verdict}' needs an identifiable '{key}' reference ({got}). "
                f"Fix: set evidence.{key} to an identifiable {what} (not a bare boolean or status-only object); "
                "if it failed or is absent, close as 'stop_spend'."
            )
    return errors


def _is_spend_only(obj: Any) -> bool:
    return isinstance(obj, dict) and bool(obj) and set(obj) <= SPEND_KEYS


def _is_exposed_item(item: Any) -> bool:
    """True only when item carries an explicit non-monetary item identity (allowlist, not a spend denylist)."""
    if isinstance(item, str):
        return _is_identifiable_str(item)
    if isinstance(item, dict):
        return any(_is_identifiable_str(item.get(k)) for k in ITEM_ID_KEYS)
    return False


def _valid_exposure_list(items: list[Any]) -> tuple[bool, bool]:
    """-> (valid, spend_only). Every entry must carry an explicit item identity."""
    if not items:
        return False, False
    if all(_is_spend_only(x) or (isinstance(x, str) and MONETARY_STR_RE.match(x.strip())) for x in items):
        return False, True
    return all(_is_exposed_item(x) for x in items), False


def _exposure_errors(exposure: Any) -> list[str]:
    fix = (
        "Fix: record item-level exposure as a non-empty list of explicit item IDs (strings or objects with "
        "id/item_id/unit_id/doc_id/case_id/path), an object with a non-empty "
        f"{'/'.join(EXPOSURE_ITEM_KEYS)} list, or a non-empty {'/'.join(EXPOSURE_LEDGER_KEYS)} reference; "
        "keep monetary/spend metadata beside it or under 'cost'."
    )
    if isinstance(exposure, list):
        ok, spend_only = _valid_exposure_list(exposure)
        if ok:
            return []
        if spend_only:
            return ["'exposure' holds only spend/monetary metadata, not explicit exposed item IDs. " + fix]
        return ["'exposure' entries lack explicit item identities. " + fix]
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
            return ["'exposure' holds only spend/monetary metadata, which is not item-level exposure. " + fix]
        return ["'exposure' has no explicit exposed items or item-ledger reference. " + fix]
    return ["missing 'exposure' item ledger. " + fix]


def licenses(data: Any) -> str:
    """What a valid record licenses: 'promotion', 'exclusion', or 'none'."""
    if not isinstance(data, dict):
        return "none"
    verdict = data.get("verdict")
    if not isinstance(verdict, str):
        return "none"
    return {"change_default": "promotion", "rule_out": "exclusion"}.get(verdict, "none")


def ml_errors(data: dict) -> list[str]:
    """Only records declaring type/kind=ml opt into the ML evidence contract."""
    if not any(isinstance(data.get(k), str) and data[k].strip().lower() == "ml" for k in ("type", "kind")):
        return []
    errors = []
    for key in ("dataset_hash", "split_hash"):
        value = data.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", value):
            errors.append(f"Fix: provide a SHA-256 {key}.")
    for key in ("matched_regime", "build_noise_check"):
        if not _is_ref(data.get(key)):
            errors.append(f"Fix: identify the {key} evidence.")
    ledger = data.get("epistasis_ledger")
    if not isinstance(ledger, list) or not all(_is_ref(entry) for entry in ledger):
        errors.append("Fix: list interaction evidence in epistasis_ledger ([] if none).")
    families = [data.get(k) for k in ("actor_family", "judge_family")]
    if not all(map(_is_identifiable_str, families)) or len({s.strip().casefold() for s in families}) != 2:
        errors.append("Fix: identify distinct actor_family and judge_family.")
    n, units, reps = data.get("n"), data.get("units"), data.get("reps")
    if (type(n) is not int or n < 1 or not isinstance(units, list) or len(units) != n
            or not all(_is_valid_unit(u) for u in units) or len({str(u).strip() for u in units}) != n):
        errors.append("Fix: n must count distinct independent units, not repetitions.")
    if type(reps) is not int or reps < 1:
        errors.append("Fix: record positive integer reps separately.")
    cost = data.get("cost")
    fields = ("generation", "retry", "judge", "total")
    if (not isinstance(cost, dict) or set(cost) != set(fields)
            or any(type(v) not in (int, float) or not 0 <= v < float("inf") for v in cost.values())
            or sum(Decimal(str(cost[k])) for k in fields[:-1]) != Decimal(str(cost["total"]))):
        errors.append("Fix: cost.total must equal finite nonnegative generation + retry + judge in one unit.")
    return errors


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
    errors += ml_errors(data)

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
        print(json.dumps({"ok": not errors, "rule_id": "experiment-schema", "evidence_tier": "static",
                          "file": args.file, "licenses": licenses(data) if not errors else "none",
                          "errors": errors}, indent=2))
    elif errors:
        print(f"experiment-check FAIL ({args.file}): experiment-schema (static)", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
    else:
        verdict = data.get("verdict") or EXPLORATORY
        print(f"experiment-check OK ({args.file}): verdict={verdict} isolates={data['isolates']} "
              f"licenses={licenses(data)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
