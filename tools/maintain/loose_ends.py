#!/usr/bin/env python3
"""Deterministic loose-ends scanner: dirty git tree, unpushed commits, stashes, active workers, scratch dirs."""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

UNCHECKED_RE = re.compile(r"^\s*(?:[-*]|\d+\.)\s+\[\s\]\s+(.+)$")
OPEN_TAG_RE = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?(?:OPEN|TODO|PENDING|NEXT)\b(?:\*\*)?\s*[:\-]\s*(.+)$", re.I)
CLOSED_STATUS_RE = re.compile(
    r"(?:^|[\s(\[—–\-:])(?:LANDED|USED|DROPPED|HELD|ABSORBED|DONE|CLOSED)(?=\s*(?::|\]|\)|—|–|$))"
)


def scan_plan_promises(plan_files: list[str] | None, root: str) -> list[dict[str, Any]]:
    """Screen plan/handoff markdown files for unchecked tasks or unclosed promises (screening step; still verify commits/files)."""
    findings: list[dict[str, Any]] = []
    for raw_path in plan_files or []:
        if not raw_path:
            continue
        full = raw_path if os.path.isabs(raw_path) else os.path.join(root, raw_path)
        if not os.path.isfile(full):
            findings.append({"file": raw_path, "line": 0, "status": "UNKNOWN", "text": "plan file not found"})
            continue
        with open(full, encoding="utf-8", errors="replace") as fh:
            for lineno, line in enumerate(fh, 1):
                m = UNCHECKED_RE.match(line) or OPEN_TAG_RE.match(line)
                if not m:
                    continue
                body = m.group(1).strip()
                if CLOSED_STATUS_RE.search(body):
                    continue
                findings.append({"file": raw_path, "line": lineno, "status": "OPEN", "text": body})
    return findings


def _git(cwd: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", cwd, *args],
        capture_output=True,
        text=True,
        errors="replace",
    )


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def scan_loose_ends(
    root: str = ".",
    *,
    wd_state_dir: str | None = None,
    scratch_prefixes: list[str] | None = None,
    plan_files: list[str] | None = None,
) -> dict[str, Any]:
    target = os.path.abspath(root)
    dirty_files: list[str] = []
    unpushed_commits = 0
    unpushed_branches: list[str] = []
    stashes: list[str] = []
    is_git = False

    if os.path.isdir(target):
        chk = _git(target, "rev-parse", "--is-inside-work-tree")
        if chk.returncode == 0 and chk.stdout.strip() == "true":
            is_git = True
            st = _git(target, "status", "--porcelain")
            dirty_files = [ln.strip() for ln in st.stdout.splitlines() if ln.strip()]
            up = _git(target, "rev-list", "--count", "@{u}..HEAD")
            if up.returncode == 0:
                try:
                    unpushed_commits = int(up.stdout.strip())
                except ValueError:
                    unpushed_commits = 0
            br = _git(target, "for-each-ref", "--format=%(refname:short) %(upstream:track)", "refs/heads")
            if br.returncode == 0:
                for line in br.stdout.splitlines():
                    if "[ahead " in line:
                        unpushed_branches.append(line.strip())
            sl = _git(target, "stash", "list")
            if sl.returncode == 0:
                stashes = [ln.strip() for ln in sl.stdout.splitlines() if ln.strip()]

    wd_root = Path(
        os.path.expanduser(wd_state_dir or os.environ.get("WD_STATE_DIR") or "~/.local/state/worker-dispatch")
    )
    active_runs: list[dict[str, Any]] = []
    adir = wd_root / "active"
    if adir.is_dir():
        for p in sorted(adir.glob("*.json")):
            try:
                row = json.loads(p.read_text(encoding="utf-8"))
                pid = int(row.get("pid") or -1)
                if _pid_alive(pid):
                    active_runs.append({"run_id": row.get("run_id") or p.stem, "pid": pid, "role": row.get("role", "")})
            except (OSError, ValueError):
                continue

    scratch_leftovers: list[str] = []
    for pref in scratch_prefixes or []:
        if pref:
            for match in sorted(glob.glob(os.path.join("/tmp", f"{pref}*"))):
                scratch_leftovers.append(match)

    open_promises = scan_plan_promises(plan_files, target)
    clean = not (
        dirty_files
        or unpushed_commits
        or unpushed_branches
        or stashes
        or active_runs
        or scratch_leftovers
        or open_promises
    )
    return {
        "clean": clean,
        "root": target,
        "is_git": is_git,
        "dirty_files": dirty_files,
        "unpushed_commits": unpushed_commits,
        "unpushed_branches": unpushed_branches,
        "stashes": stashes,
        "active_runs": active_runs,
        "scratch_leftovers": scratch_leftovers,
        "open_promises": open_promises,
    }


def format_table(data: dict[str, Any]) -> str:
    rows = [
        ("dirty_files", str(len(data["dirty_files"]))),
        ("unpushed_commits", str(data["unpushed_commits"])),
        ("unpushed_branches", str(len(data["unpushed_branches"]))),
        ("stashes", str(len(data["stashes"]))),
        ("active_runs", str(len(data["active_runs"]))),
        ("scratch_leftovers", str(len(data["scratch_leftovers"]))),
        ("open_promises", str(len(data.get("open_promises", [])))),
    ]
    lines = [f"loose-ends ({'CLEAN' if data['clean'] else 'OPEN'}): {data['root']}"]
    for k, v in rows:
        lines.append(f"  {k:<20} {v}")
    for item in data.get("open_promises", []):
        lines.append(f"    [{item['status']}] {item['file']}:{item['line']} {item['text']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="skills-maintain loose-ends", description="Check git, active worker, scratch, and plan-promise loose ends.")
    ap.add_argument("target", nargs="?", default=".", help="repository or directory root (default: .)")
    ap.add_argument("--wd-state-dir", help="worker-dispatch state dir override")
    ap.add_argument("--scratch-prefix", action="append", default=[], help="check /tmp/<prefix>* leftovers (repeatable)")
    ap.add_argument("--plan", action="append", default=[], dest="plan_files", help="plan/handoff markdown file to audit for unclosed tasks/promises (repeatable)")
    ap.add_argument("--fail-on-open", action="store_true", help="exit 1 if any loose end is open")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit structured JSON")
    args = ap.parse_args(argv)

    data = scan_loose_ends(
        args.target,
        wd_state_dir=args.wd_state_dir,
        scratch_prefixes=args.scratch_prefix,
        plan_files=args.plan_files,
    )
    if args.as_json:
        print(json.dumps(data, indent=2))
    else:
        print(format_table(data))
    return 1 if (args.fail_on_open and not data["clean"]) else 0


if __name__ == "__main__":
    sys.exit(main())
