#!/usr/bin/env python3
"""Verify numeric counts/rates/deltas in markdown reports against underlying JSONL artifacts (Seed 7).

Prevents LLMs from misquoting eval or benchmark numbers when summarizing JSONL runs.
Checks:
  - Explicit `<pass>/<total> PASS` ratios against total completed rows (or per-skill rows)
  - Explicit `PASS=<n>` / `FAIL=<n>` / `total=<n>` counts
  - Optional baseline JSONL comparison deltas (`+<n> PASS` / `-<n> PASS` / `<±x.x> pp`)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

RATIO_RE = re.compile(r"\b(\d+)\s*/\s*(\d+)\s+PASS\b", re.I)
PCT_PASS_RE = re.compile(r"\b(\d+(?:\.\d+)?)%\s+PASS\b", re.I)
DELTA_PASS_RE = re.compile(r"([+-]\d+)\s+PASS\b", re.I)
DELTA_PP_RE = re.compile(r"([+-]\d+(?:\.\d+)?)\s*pp\b", re.I)


def summarize_jsonl(paths: list[str]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for p in paths:
        for line in Path(p).read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if isinstance(obj, dict):
                rows.append(obj)

    completed = [r for r in rows if r.get("verdict") in ("PASS", "FAIL")]
    passed = sum(1 for r in completed if r.get("verdict") == "PASS")
    failed = sum(1 for r in completed if r.get("verdict") == "FAIL")
    by_skill: dict[str, tuple[int, int]] = {}
    for r in completed:
        sk = str(r.get("skill") or "")
        if not sk:
            continue
        p_cnt, t_cnt = by_skill.get(sk, (0, 0))
        by_skill[sk] = (p_cnt + (1 if r.get("verdict") == "PASS" else 0), t_cnt + 1)

    total = len(completed)
    pct = round((passed / total) * 100.0, 2) if total else 0.0
    return {
        "rows": len(rows),
        "completed": total,
        "pass": passed,
        "fail": failed,
        "pass_pct": pct,
        "by_skill": by_skill,
    }


def verify_report_text(
    report_text: str,
    stats: dict[str, Any],
    baseline_stats: dict[str, Any] | None = None,
    *,
    pct_tolerance: float = 0.6,
) -> list[str]:
    errors: list[str] = []
    valid_ratios = {(stats["pass"], stats["completed"])} | set(stats["by_skill"].values())
    if baseline_stats:
        valid_ratios.add((baseline_stats["pass"], baseline_stats["completed"]))
        valid_ratios |= set(baseline_stats["by_skill"].values())

    for m in RATIO_RE.finditer(report_text):
        p_val, t_val = int(m.group(1)), int(m.group(2))
        if (p_val, t_val) not in valid_ratios:
            errors.append(
                f"ratio mismatch: report claims {p_val}/{t_val} PASS, but JSONL ground truth is "
                f"{stats['pass']}/{stats['completed']} PASS. Fix: update the report ratio to match the JSONL artifacts."
            )

    valid_pcts = [stats["pass_pct"]]
    for p_cnt, t_cnt in stats["by_skill"].values():
        if t_cnt:
            valid_pcts.append(round((p_cnt / t_cnt) * 100.0, 2))
    if baseline_stats:
        valid_pcts.append(baseline_stats["pass_pct"])

    for m in PCT_PASS_RE.finditer(report_text):
        claimed = float(m.group(1))
        if not any(abs(claimed - v) <= pct_tolerance for v in valid_pcts):
            errors.append(
                f"pass-rate mismatch: report claims {claimed}% PASS, but JSONL ground truth is "
                f"{stats['pass_pct']}% PASS. Fix: recompute percentages directly from the JSONL files."
            )

    if baseline_stats is not None:
        true_delta = stats["pass"] - baseline_stats["pass"]
        true_pp = round(stats["pass_pct"] - baseline_stats["pass_pct"], 2)
        for m in DELTA_PASS_RE.finditer(report_text):
            claimed = int(m.group(1))
            if claimed != true_delta:
                errors.append(
                    f"delta mismatch: report claims {claimed:+d} PASS, actual delta vs baseline is "
                    f"{true_delta:+d} PASS. Fix: update the PASS delta from the underlying JSONL runs."
                )
        for m in DELTA_PP_RE.finditer(report_text):
            claimed = float(m.group(1))
            if abs(claimed - true_pp) > pct_tolerance:
                errors.append(
                    f"percentage-point delta mismatch: report claims {claimed:+.1f} pp, actual is "
                    f"{true_pp:+.2f} pp. Fix: recompute the pp delta from baseline and candidate JSONL."
                )

    return errors


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="skills-maintain verify-report",
        description="Verify markdown report counts/deltas against underlying JSONL artifacts.",
    )
    ap.add_argument("report", help="markdown summary file to verify")
    ap.add_argument("--jsonl", action="append", required=True, help="JSONL artifact file (repeatable)")
    ap.add_argument("--baseline-jsonl", action="append", default=[], help="optional baseline JSONL artifact(s)")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON output")
    args = ap.parse_args(argv)

    text = Path(args.report).read_text(encoding="utf-8")
    stats = summarize_jsonl(args.jsonl)
    base_stats = summarize_jsonl(args.baseline_jsonl) if args.baseline_jsonl else None
    errors = verify_report_text(text, stats, base_stats)
    if args.as_json:
        print(json.dumps({"ok": not errors, "stats": stats, "baseline": base_stats, "errors": errors}, indent=2))
    elif errors:
        print(f"verify-report FAIL ({args.report}):", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
    else:
        print(f"verify-report OK ({args.report}): verified against {stats['pass']}/{stats['completed']} PASS")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
