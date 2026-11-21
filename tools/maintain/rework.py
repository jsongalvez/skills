#!/usr/bin/env python3
"""Attribute cross-episode rework (reverts, restores, fix-of-fix) and Bypass/Cuts commits.

High-precision git analysis for any repository (stdlib only, read-only, <1s):
  - Rework commits: subjects matching revert/restore/fix-stale/wrongly/regression
    signals, blamed back via `git blame` on deleted hunks (plus cited SHAs) to the
    originating commit SHA and age in days.
  - Bypass / Cuts commits: commits carrying explicit `Bypass:` or `Cuts:` trailers
    so every safeguard relaxation is surfaced for retrospective review.

Usage:
  rework.py [--repo DIR]... [--since ISO] [--until ISO] [--last N]
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

REWORK_PAT = re.compile(
    r"\b(?:revert|restore|fix(?:ed)? (?:two |a )?stale|wrongly|dropped it|"
    r"re-?fix|rollback|hotfix|crash|keyerror|regression)\b",
    re.I,
)
BYPASS_LINE = re.compile(r"^\s*(Bypass|Cuts):\s*(.+?)\s*$", re.I | re.M)
SHA_PAT = re.compile(r"(?<![0-9a-f])[0-9a-f]{7,12}(?![0-9a-f])")
HUNK_DEL = re.compile(r"^@@ -(\d+)(?:,(\d+))? ")


def git(root: str, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", root, *args],
        capture_output=True,
        text=True,
        check=True,
        errors="replace",
    ).stdout


def list_commits(root: str, since: str | None, until: str | None, last: int) -> list[tuple[str, int, str]]:
    cmd = ["log", "--no-merges", "--format=%H\t%ct\t%s"]
    if since:
        cmd.append(f"--since={since}")
    if until:
        cmd.append(f"--until={until}")
    if not since and not until:
        cmd += ["-n", str(last)]
    out = git(root, *cmd).splitlines()
    rows = []
    for line in out:
        parts = line.split("\t", 2)
        if len(parts) == 3:
            rows.append((parts[0], int(parts[1]), parts[2]))
    return rows


def blame_origins(root: str, sha: str, ts: int) -> tuple[list[tuple[str, float]], list[str]]:
    """Return ([(origin_sha7, age_days), ...], [files...]) for lines deleted by sha."""
    parents = git(root, "rev-list", "--parents", "-n", "1", sha).split()
    if len(parents) < 2:
        return [], []
    parent = parents[1]
    diff = git(root, "diff", "--no-color", "-U0", parent, sha)
    cur_file: str | None = None
    ranges: list[tuple[str, int, int]] = []
    files: list[str] = []
    for ln in diff.splitlines():
        if ln.startswith("--- a/"):
            cur_file = ln[6:]
            if cur_file not in files:
                files.append(cur_file)
        elif ln.startswith("--- /dev/null"):
            cur_file = None
        elif ln.startswith("@@ ") and cur_file:
            m = HUNK_DEL.match(ln)
            if m:
                start, count = int(m.group(1)), int(m.group(2) or 1)
                if count > 0:
                    ranges.append((cur_file, start, start + count - 1))

    origins: dict[str, float] = {}
    for f, start, end in ranges[:12]:
        res = subprocess.run(
            ["git", "-C", root, "blame", "-L", f"{start},{end}", "--porcelain", parent, "--", f],
            capture_output=True,
            text=True,
            errors="replace",
        )
        if res.returncode != 0:
            continue
        cur_orig: str | None = None
        for bl in res.stdout.splitlines():
            if re.match(r"^[0-9a-f]{40} ", bl):
                cur_orig = bl.split()[0][:7]
            elif bl.startswith("author-time ") and cur_orig:
                age_d = max(0.0, (ts - int(bl.split()[1])) / 86400.0)
                if cur_orig not in origins or age_d < origins[cur_orig]:
                    origins[cur_orig] = age_d
    ranked = sorted(origins.items(), key=lambda kv: kv[1])[:4]
    return ranked, files[:4]


def scan_repo(root: str, since: str | None = None, until: str | None = None, last: int = 80) -> dict:
    real = os.path.realpath(os.path.expanduser(root))
    name = os.path.basename(real)
    commits = list_commits(real, since, until, last)
    rework_rows = []
    bypass_rows = []

    for sha, ts, subj in commits:
        body = git(real, "log", "-1", "--format=%B", sha)
        if REWORK_PAT.search(subj):
            origins, files = blame_origins(real, sha, ts)
            cited = [
                h for h in SHA_PAT.findall(body)
                if h != sha[: len(h)] and re.search(r"\d", h) and re.search(r"[a-f]", h)
            ][:3]
            rework_rows.append(
                {
                    "sha": sha[:7],
                    "subject": subj,
                    "origins": origins,
                    "cited": cited,
                    "files": files,
                }
            )
        bypasses = BYPASS_LINE.findall(body)
        if bypasses:
            bypass_rows.append(
                {
                    "sha": sha[:7],
                    "subject": subj,
                    "trailers": [f"{k}: {v}" for k, v in bypasses],
                }
            )

    return {
        "repo": name,
        "path": real,
        "commits": len(commits),
        "rework": rework_rows,
        "bypasses": bypass_rows,
    }


def render_section(
    repos: list[str],
    since: str | None = None,
    until: str | None = None,
    last: int = 80,
    scrub_fn=None,
) -> list[str]:
    clean = scrub_fn or (lambda s, n=120: s[:n] + ("…" if len(s) > n else ""))
    out = ["## Rework & bypasses (git debt interest)", ""]
    any_found = False
    for r in repos:
        if not os.path.isdir(os.path.join(os.path.expanduser(r), ".git")):
            out.append(f"- `{r}`: not a git repo (skipped)")
            continue
        data = scan_repo(r, since=since, until=until, last=last)
        out.append(
            f"**{data['repo']}** ({data['commits']} commits): "
            f"{len(data['rework'])} rework, {len(data['bypasses'])} bypass/cuts"
        )
        for row in data["rework"]:
            any_found = True
            orig = ", ".join(f"`{h}` ({d:.1f}d)" for h, d in row["origins"]) or "origin unknown"
            if row["cited"]:
                orig += f"; cited {', '.join(f'`{c}`' for c in row['cited'])}"
            files = ", ".join(row["files"])
            out.append(
                f"- rework `{row['sha']}` ← {orig}"
                + (f" [{files}]" if files else "")
                + f": {clean(row['subject'], 100)}"
            )
        for row in data["bypasses"]:
            any_found = True
            tr = "; ".join(clean(t, 120) for t in row["trailers"])
            out.append(f"- trailer `{row['sha']}` ({clean(row['subject'], 70)}): {tr}")
    if not any_found and len(out) == 2:
        out.append("None.")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Attribute git rework and Bypass/Cuts commits.")
    ap.add_argument("--repo", action="append", default=[], help="git repo path (repeatable; default: cwd)")
    ap.add_argument("--since", help="git --since ISO timestamp")
    ap.add_argument("--until", help="git --until ISO timestamp")
    ap.add_argument("--last", type=int, default=80, help="commits per repo when --since/--until omitted")
    args = ap.parse_args(argv)
    repos = args.repo or [os.getcwd()]
    print("\n".join(render_section(repos, since=args.since, until=args.until, last=args.last)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
