#!/usr/bin/env python3
"""Interleaved A/B comparison against a baseline git ref (Seed 6 `uphill`, G02-compliant).

Checks out `<ref>` in a clean temp `/tmp` `git clone -q --shared` (NEVER `git worktree add`),
runs optional `--setup` once per tree, executes `--pairs N` (default 8) interleaved pairs
alternating who runs first (`base -> work`, `work -> base`), warns if watched measurement
scripts/configs changed between revisions, and always cleans up `/tmp` in `try/finally`.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import ratchet  # noqa: E402


def _git(cwd: str, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", cwd, *args],
        capture_output=True,
        text=True,
        check=True,
        errors="replace",
    ).stdout


def _run_one(cmd_argv: list[str], cwd: str, metric: str | None) -> tuple[float, float]:
    """Run command once and return (value, elapsed_ms). Uses metric-line value if emitted, else elapsed_ms."""
    t0 = time.perf_counter()
    proc = subprocess.run(cmd_argv, cwd=cwd, capture_output=True, text=True)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if proc.returncode != 0:
        raise RuntimeError(f"command failed (rc={proc.returncode}) in {cwd}: {proc.stderr.strip()[:300]}")
    parsed = ratchet.parse_metric_lines(proc.stdout)
    if parsed:
        for row in parsed:
            if not metric or row["metric"] == metric:
                return float(row["value"]), elapsed_ms
    return elapsed_ms, elapsed_ms


def _changed_watched_files(root: str, ref: str, watch: list[str]) -> list[str]:
    if not watch:
        return []
    out = _git(root, "diff", "--name-only", ref, "--", *watch)
    return [ln.strip() for ln in out.splitlines() if ln.strip()]


def run_compare(
    root: str,
    ref: str,
    cmd: str,
    *,
    pairs: int = 8,
    setup: str | None = None,
    metric: str | None = None,
    watch: list[str] | None = None,
    noise_floor_pct: float = 2.0,
) -> dict[str, Any]:
    repo = _git(root, "rev-parse", "--show-toplevel").strip()
    ref_sha = _git(repo, "rev-parse", "--short=12", ref).strip()
    head_sha = _git(repo, "rev-parse", "--short=12", "HEAD").strip()
    cmd_argv = shlex.split(cmd)
    if not cmd_argv:
        raise ValueError("compare requires a non-empty command")

    warnings: list[str] = []
    watched_changed = _changed_watched_files(repo, ref, watch or [])
    if watched_changed:
        warnings.append(
            f"measurement file(s) changed between {ref} and workdir: {', '.join(watched_changed)}"
        )

    clone_dir = tempfile.mkdtemp(prefix="skills-compare-", dir="/tmp")
    try:
        # G02 invariant: use `git clone -q --shared`, never `git worktree add`.
        subprocess.run(
            ["git", "clone", "-q", "--shared", repo, clone_dir],
            capture_output=True,
            text=True,
            check=True,
        )
        _git(clone_dir, "checkout", "-q", ref)
        if setup:
            setup_argv = shlex.split(setup)
            subprocess.run(setup_argv, cwd=clone_dir, check=True, capture_output=True, text=True)
            subprocess.run(setup_argv, cwd=repo, check=True, capture_output=True, text=True)

        pair_rows: list[dict[str, Any]] = []
        base_vals: list[float] = []
        cand_vals: list[float] = []
        for idx in range(pairs):
            order = ("base_first" if idx % 2 == 0 else "cand_first")
            if order == "base_first":
                b_val, b_ms = _run_one(cmd_argv, clone_dir, metric)
                c_val, c_ms = _run_one(cmd_argv, repo, metric)
            else:
                c_val, c_ms = _run_one(cmd_argv, repo, metric)
                b_val, b_ms = _run_one(cmd_argv, clone_dir, metric)
            base_vals.append(b_val)
            cand_vals.append(c_val)
            pair_rows.append({
                "pair": idx + 1,
                "order": order,
                "baseline": round(b_val, 4),
                "candidate": round(c_val, 4),
                "delta": round(c_val - b_val, 4),
                "baseline_ms": round(b_ms, 2),
                "candidate_ms": round(c_ms, 2),
            })

        b_med = statistics.median(base_vals)
        c_med = statistics.median(cand_vals)
        delta_med = c_med - b_med
        pct = (delta_med / b_med * 100.0) if b_med else 0.0
        wins_cand = sum(1 for r in pair_rows if r["delta"] < 0)
        wins_base = sum(1 for r in pair_rows if r["delta"] > 0)
        significant = (abs(pct) > noise_floor_pct) and (max(wins_cand, wins_base) >= max(1, int(pairs * 0.75)))

        return {
            "ref": ref,
            "ref_sha": ref_sha,
            "head_sha": head_sha,
            "pairs": pairs,
            "metric": metric or "elapsed_ms",
            "baseline_median": round(b_med, 4),
            "candidate_median": round(c_med, 4),
            "delta_median": round(delta_med, 4),
            "delta_pct": round(pct, 2),
            "candidate_lower_pairs": wins_cand,
            "baseline_lower_pairs": wins_base,
            "significant": significant,
            "warnings": warnings,
            "pair_results": pair_rows,
            "clone_dir": clone_dir,
        }
    finally:
        shutil.rmtree(clone_dir, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="skills-maintain compare",
        description="Interleaved A/B comparison against a baseline git ref using /tmp git clone --shared.",
    )
    ap.add_argument("ref", help="baseline git ref (e.g. HEAD, main, commit SHA)")
    ap.add_argument("--cmd", required=True, help="benchmark or metric-line command to execute")
    ap.add_argument("--root", default=".", help="repository root (default: .)")
    ap.add_argument("--pairs", type=int, default=8, help="number of alternating interleaved pairs (default: 8)")
    ap.add_argument("--setup", help="optional one-time setup command run in both trees before timing")
    ap.add_argument("--metric", help="metric name to extract from uphill metric-line output (default: elapsed_ms)")
    ap.add_argument("--watch", action="append", default=[], help="path to warn on if modified between ref and workdir")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON output")
    args = ap.parse_args(argv)

    res = run_compare(
        args.root,
        args.ref,
        args.cmd,
        pairs=max(1, args.pairs),
        setup=args.setup,
        metric=args.metric,
        watch=args.watch,
    )
    if args.as_json:
        print(json.dumps(res, indent=2))
    else:
        for w in res["warnings"]:
            print(f"WARN: {w}", file=sys.stderr)
        print(
            f"compare {res['ref']} ({res['ref_sha']}) vs workdir ({res['head_sha']}) "
            f"[{res['pairs']} interleaved pairs, metric={res['metric']}]"
        )
        print(
            f"  baseline median={res['baseline_median']} | candidate median={res['candidate_median']} "
            f"| delta={res['delta_median']:+g} ({res['delta_pct']:+.2f}%) "
            f"| significant={res['significant']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
