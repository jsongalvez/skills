#!/usr/bin/env python3
"""Verify numeric counts/rates/deltas in markdown reports against underlying JSONL artifacts (Seed 7).

Prevents LLMs from misquoting eval or benchmark numbers when summarizing JSONL runs.
Checks:
  - Explicit `<pass>/<total> PASS` ratios against total completed rows (or per-skill rows)
  - Explicit `PASS=<n>` / `FAIL=<n>` / `ERROR=<n>` / `SKIPPED=<n>` / `PENDING=<n>` / `total=<n>` counts
    matched coherently against a single scope (no cross-run/cross-skill splicing)
  - Internal count consistency (`--self-check` or alongside `--jsonl`)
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
KV_RAW_RE = re.compile(
    r"(?<![A-Za-z0-9_])(PASS|FAIL|ERROR|SKIPPED|PENDING|REMAINING|total)\s*=\s*([^\s;)\]]+)",
    re.I,
)
WHOLE_INT_RE = re.compile(r"^(?:\d+|\d{1,3}(?:,\d{3})+)$")
SEGMENT_SPLIT_RE = re.compile(r";|\bvs\.?\s+baseline\b", re.I)
BASELINE_TAG_RE = re.compile(r"\bbaseline\b", re.I)


def _empty_counts() -> dict[str, int]:
    return {
        "pass": 0,
        "fail": 0,
        "error": 0,
        "skipped": 0,
        "pending": 0,
        "other": 0,
        "completed": 0,
        "rows": 0,
    }


def _bump_counts(bucket: dict[str, int], verdict: str) -> None:
    bucket["rows"] += 1
    if verdict == "PASS":
        bucket["pass"] += 1
        bucket["completed"] += 1
    elif verdict == "FAIL":
        bucket["fail"] += 1
        bucket["completed"] += 1
    elif verdict == "ERROR":
        bucket["error"] += 1
    elif verdict == "SKIPPED":
        bucket["skipped"] += 1
    elif verdict == "PENDING":
        bucket["pending"] += 1
    else:
        bucket["other"] += 1


def check_receipts(rows: list[dict], expected: str | None) -> dict | None:
    """V1 binds each verdict to its head and evidence; never infer deployment from counts."""
    fields = {"receipt_version", "candidate_sha", "evidence_tier", "scope_coverage"}
    if expected is None and not any(fields.intersection(row) for row in rows):
        return None  # Legacy numeric reconciliation, not exact-head evidence.
    if not rows or not expected or not re.fullmatch(r"[a-f0-9]{40}", expected):
        raise ValueError("versioned receipts require rows and an independent full expected SHA")
    coverage = {"supported": 0, "disproven": 0, "unsupported": 0}
    tiers = {"static": 0, "synthetic-real-path": 0, "authorized-deployed": 0, "missing": 0}
    for i, row in enumerate(rows, 1):
        version = row.get("receipt_version")
        if type(version) is not int or version != 1 or row.get("candidate_sha") != expected:
            raise ValueError(f"row {i}: wrong receipt version or head")
        verdict = str(row.get("verdict")).strip().upper()
        tier = row.get("evidence_tier")
        scope = row.get("scope_coverage")
        if not isinstance(tier, str) or tier not in tiers:
            raise ValueError(f"row {i}: unknown evidence tier")
        if verdict not in ("PASS", "FAIL", "ERROR", "SKIPPED", "PENDING"):
            raise ValueError(f"row {i}: unknown verdict")
        if (scope != {"PASS": "supported", "FAIL": "disproven"}.get(verdict, "unsupported")
                or (tier == "missing" and scope != "unsupported")):
            raise ValueError(f"row {i}: verdict, evidence and coverage disagree")
        coverage[scope] += 1
        tiers[tier] += 1
    return {"receipt_version": 1, "candidate_sha": expected, "scope_coverage": coverage, "evidence_tier": tiers}


def summarize_jsonl(paths: list[str], expected: str | None = None) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for p in paths:
        for line in Path(p).read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except ValueError as exc:
                raise ValueError("invalid JSONL row") from exc
            if not isinstance(obj, dict):
                raise ValueError("expected a JSONL object")
            rows.append(obj)
    receipt = check_receipts(rows, expected)

    overall = _empty_counts()
    by_skill_counts: dict[str, dict[str, int]] = {}
    for r in rows:
        verdict = str(r.get("verdict") or "").strip().upper()
        _bump_counts(overall, verdict)
        sk = str(r.get("skill") or "").strip()
        if sk:
            sk_bucket = by_skill_counts.setdefault(sk, _empty_counts())
            _bump_counts(sk_bucket, verdict)

    by_skill = {sk: (b["pass"], b["completed"]) for sk, b in by_skill_counts.items() if b["completed"] > 0}
    total = overall["completed"]
    pct = round((overall["pass"] / total) * 100.0, 2) if total else 0.0
    return {
        "receipt": receipt,
        "rows": overall["rows"],
        "completed": total,
        "pass": overall["pass"],
        "fail": overall["fail"],
        "error": overall["error"],
        "skipped": overall["skipped"],
        "pending": overall["pending"],
        "other": overall["other"],
        "pass_pct": pct,
        "by_skill": by_skill,
        "by_skill_counts": by_skill_counts,
    }


def _split_segments(line: str) -> list[tuple[str, bool]]:
    """Split a line into scoped segments, tagging whether each segment is explicitly baseline-scoped."""
    segments: list[tuple[str, bool]] = []
    pos = 0
    is_baseline = False
    for m in SEGMENT_SPLIT_RE.finditer(line):
        seg = line[pos:m.start()]
        if seg.strip():
            segments.append((seg, is_baseline or bool(BASELINE_TAG_RE.search(seg))))
        is_baseline = bool(BASELINE_TAG_RE.search(m.group(0)))
        pos = m.end()
    tail = line[pos:]
    if tail.strip():
        segments.append((tail, is_baseline or bool(BASELINE_TAG_RE.search(tail))))
    return segments


def _parse_kv_segment(seg: str, lineno: int) -> tuple[dict[str, int], list[str]]:
    fields: dict[str, int] = {}
    errors: list[str] = []
    for m in KV_RAW_RE.finditer(seg):
        key = m.group(1).upper()
        raw_val = m.group(2).rstrip(".,:")
        if not WHOLE_INT_RE.match(raw_val):
            errors.append(
                f"line {lineno}: invalid count syntax {m.group(1)}={raw_val!r}. "
                "Fix: use a non-negative whole integer."
            )
            continue
        val = int(raw_val.replace(",", ""))
        if key in fields and fields[key] != val:
            errors.append(
                f"line {lineno}: conflicting duplicate field {key}={fields[key]} vs {key}={val} in one scope. "
                "Fix: separate scopes or reconcile the duplicate count."
            )
            continue
        fields[key] = val
    return fields, errors


def check_self_consistency(report_text: str) -> list[str]:
    """Check explicit structured counts inside a single report for internal arithmetic contradictions."""
    errors: list[str] = []
    for lineno, line in enumerate(report_text.splitlines(), 1):
        for seg, _ in _split_segments(line):
            fields, parse_errs = _parse_kv_segment(seg, lineno)
            errors.extend(parse_errs)

            ratios = [(int(m.group(1)), int(m.group(2))) for m in RATIO_RE.finditer(seg)]
            for rp, rt in ratios:
                if rp > rt:
                    errors.append(
                        f"line {lineno}: invalid ratio {rp}/{rt} PASS (numerator exceeds denominator). "
                        "Fix: verify the pass count and denominator."
                    )
            if len(ratios) > 1 and len(set(ratios)) > 1:
                errors.append(
                    f"line {lineno}: conflicting ratios in one scope ({ratios[0][0]}/{ratios[0][1]} vs "
                    f"{ratios[1][0]}/{ratios[1][1]} PASS). Fix: separate scopes or reconcile the ratios."
                )

            p_val = fields.get("PASS")
            f_val = fields.get("FAIL")
            t_val = fields.get("TOTAL")
            err_val = fields.get("ERROR")
            skip_val = fields.get("SKIPPED")
            pend_val = fields.get("PENDING")
            rem_val = fields.get("REMAINING")

            if pend_val is not None and rem_val is not None and pend_val != rem_val:
                errors.append(
                    f"line {lineno}: ambiguous PENDING={pend_val} alongside REMAINING={rem_val} in one scope. "
                    "Fix: use one unambiguous remaining/pending count so parts partition total cleanly."
                )

            extras = (err_val or 0) + (skip_val or 0) + (pend_val if pend_val is not None else (rem_val or 0))
            has_extras = any(v is not None for v in (err_val, skip_val, pend_val, rem_val))

            if p_val is not None and f_val is not None and t_val is not None:
                parts = p_val + f_val + extras
                if parts != t_val:
                    errors.append(
                        f"line {lineno}: internal count mismatch: PASS={p_val} + FAIL={f_val}"
                        + (f" + other={extras}" if extras else "")
                        + f" = {parts}, but total={t_val}. Fix: reconcile all parts so counts add up to total."
                    )

            if len(ratios) == 1:
                rp, rt = ratios[0]
                if p_val is not None and p_val != rp:
                    errors.append(
                        f"line {lineno}: internal count mismatch: ratio claims {rp}/{rt} PASS, but PASS={p_val}. "
                        "Fix: align PASS count with the stated ratio."
                    )
                if f_val is not None and rp + f_val != rt:
                    errors.append(
                        f"line {lineno}: internal count mismatch: ratio claims {rp}/{rt} PASS, but PASS+FAIL={rp + f_val}. "
                        "Fix: align FAIL count with the completed ratio denominator."
                    )
                if t_val is not None:
                    expected_total = (rt + extras) if has_extras else rt
                    if t_val != expected_total:
                        errors.append(
                            f"line {lineno}: internal count mismatch: ratio claims {rp}/{rt} PASS"
                            + (f" with extra={extras}" if has_extras else "")
                            + f", but total={t_val}. Fix: align total with the ratio and non-completed counts."
                        )
    return errors


def _scope_buckets(stats: dict[str, Any]) -> list[dict[str, int]]:
    overall = {
        "pass": stats["pass"],
        "fail": stats["fail"],
        "error": stats.get("error", 0),
        "skipped": stats.get("skipped", 0),
        "pending": stats.get("pending", 0),
        "other": stats.get("other", 0),
        "completed": stats["completed"],
        "rows": stats["rows"],
    }
    buckets = [overall]
    by_skill_counts = stats.get("by_skill_counts")
    if isinstance(by_skill_counts, dict):
        buckets.extend(by_skill_counts.values())
    else:
        for p_cnt, t_cnt in (stats.get("by_skill") or {}).values():
            buckets.append({
                "pass": p_cnt,
                "fail": t_cnt - p_cnt,
                "error": 0,
                "skipped": 0,
                "pending": 0,
                "other": 0,
                "completed": t_cnt,
                "rows": t_cnt,
            })
    return buckets


def _segment_matches_scope(
    fields: dict[str, int],
    ratio: tuple[int, int] | None,
    scope: dict[str, int],
) -> bool:
    if ratio is not None and (scope["pass"], scope["completed"]) != ratio:
        return False
    if "PASS" in fields and fields["PASS"] != scope["pass"]:
        return False
    if "FAIL" in fields and fields["FAIL"] != scope["fail"]:
        return False
    if "ERROR" in fields and fields["ERROR"] != scope["error"]:
        return False
    if "SKIPPED" in fields and fields["SKIPPED"] != scope["skipped"]:
        return False
    if "PENDING" in fields and fields["PENDING"] != scope["pending"]:
        return False
    if "REMAINING" in fields and fields["REMAINING"] != scope["pending"]:
        return False
    if "TOTAL" in fields:
        has_non_completed = any(k in fields for k in ("ERROR", "SKIPPED", "PENDING", "REMAINING"))
        if has_non_completed:
            if fields["TOTAL"] != scope["rows"]:
                return False
        elif fields["TOTAL"] not in (scope["completed"], scope["rows"]):
            return False
    return True


def verify_report_text(
    report_text: str,
    stats: dict[str, Any] | None,
    baseline_stats: dict[str, Any] | None = None,
    *,
    pct_tolerance: float = 0.6,
) -> list[str]:
    errors: list[str] = check_self_consistency(report_text)
    if stats is None:
        return errors

    cand_scopes = _scope_buckets(stats)
    base_scopes = _scope_buckets(baseline_stats) if baseline_stats else []
    all_scopes = cand_scopes + base_scopes

    for lineno, line in enumerate(report_text.splitlines(), 1):
        for seg, is_baseline in _split_segments(line):
            scopes = base_scopes if (is_baseline and base_scopes) else all_scopes
            fields, parse_errs = _parse_kv_segment(seg, lineno)
            ratios = [(int(m.group(1)), int(m.group(2))) for m in RATIO_RE.finditer(seg)]

            for rp, rt in ratios:
                if not any((s["pass"], s["completed"]) == (rp, rt) for s in scopes):
                    ref = baseline_stats if (is_baseline and baseline_stats) else stats
                    errors.append(
                        f"ratio mismatch: report claims {rp}/{rt} PASS, but JSONL ground truth is "
                        f"{ref['pass']}/{ref['completed']} PASS. Fix: update the report ratio to match the JSONL artifacts."
                    )

            if fields and not parse_errs:
                seg_ratio = ratios[0] if len(ratios) == 1 else None
                if not any(_segment_matches_scope(fields, seg_ratio, s) for s in scopes):
                    ref = baseline_stats if (is_baseline and baseline_stats) else stats
                    claimed = ", ".join(f"{k}={v}" for k, v in fields.items())
                    errors.append(
                        f"line {lineno}: scope count mismatch: report claims ({claimed}), which matches no "
                        f"single JSONL scope (ground truth: PASS={ref['pass']}, FAIL={ref['fail']}, "
                        f"ERROR={ref.get('error', 0)}, completed={ref['completed']}, rows={ref['rows']}). "
                        "Fix: report counts from one coherent artifact/skill scope without splicing."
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
    ap.add_argument("--expected-head", help="require v1 candidate receipts at this full SHA")
    ap.add_argument("--expected-base", help="require v1 baseline receipts at this full SHA")
    ap.add_argument("report", help="markdown summary file to verify")
    ap.add_argument("--jsonl", action="append", default=[], help="JSONL artifact file (repeatable)")
    ap.add_argument("--baseline-jsonl", action="append", default=[], help="optional baseline JSONL artifact(s)")
    ap.add_argument("--self-check", action="store_true", help="check internal PASS=/FAIL=/total= count consistency without JSONL")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON output")
    args = ap.parse_args(argv)

    if args.self_check and (args.jsonl or args.baseline_jsonl):
        ap.error("--self-check cannot be combined with --jsonl or --baseline-jsonl")
    if args.baseline_jsonl and not args.jsonl:
        ap.error("--baseline-jsonl requires --jsonl")
    if not args.jsonl and not args.self_check:
        ap.error("provide --jsonl <file> or --self-check")

    text = Path(args.report).read_text(encoding="utf-8")
    stats = base_stats = None
    try:
        if (args.expected_head is not None and not args.jsonl) or (args.expected_base is not None and not args.baseline_jsonl):
            raise ValueError("each SHA requires corresponding JSONL evidence")
        if args.baseline_jsonl and (args.expected_head is None) != (args.expected_base is None):
            raise ValueError("bound comparisons require both candidate and baseline SHAs")
        stats = summarize_jsonl(args.jsonl, args.expected_head) if args.jsonl else None
        base_stats = summarize_jsonl(args.baseline_jsonl, args.expected_base) if args.baseline_jsonl else None
        errors = verify_report_text(text, stats, base_stats)
    except ValueError as exc:
        errors = [str(exc)]
    if args.as_json:
        print(json.dumps({"ok": not errors, "rule_id": "report-receipt", "evidence_tier": "static", "stats": stats, "baseline": base_stats, "errors": errors}, indent=2))
    elif errors:
        print(f"verify-report FAIL ({args.report}): report-receipt (static)", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
    elif stats is not None:
        print(f"verify-report OK ({args.report}): verified against {stats['pass']}/{stats['completed']} PASS")
    else:
        print(f"verify-report OK ({args.report}): internal count reconciliation clean")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
