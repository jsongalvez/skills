#!/usr/bin/env python3
"""Deterministic loose-ends collector shared by the `loose-ends` CLI and the runtime Stop hook.

Screens: dirty git tree, unpushed commits, session stashes, live and dead worker-dispatch runs
(reconciled against terminal receipts), scratch dirs, and plan/handoff promises (open items,
elapsed vs unelapsed holds, unavailable plan files). Stdlib-only; imports nothing from tools/maintain.

Every unresolved item in `unresolved` carries `kind`, `status`, `provenance`, one `holder`, and one
concrete `next_action`. `clean` is True only when `unresolved` is empty. Unrelated stashes, unelapsed
holds, and finished workers are informational and never flip `clean`.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

CHECKED_RE = re.compile(r"^\s*(?:[-*]|\d+\.)\s+\[[xX]\]\s+")
UNCHECKED_RE = re.compile(r"^\s*(?:[-*]|\d+\.)\s+\[\s\]\s+(.+)$")
OPEN_TAG_RE = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?(?:OPEN|TODO|PENDING|NEXT)\b(?:\*\*)?\s*[:\-]\s*(.+)$", re.I)
CLOSED_STATUS_RE = re.compile(
    r"(?:^|[\s(\[—–\-:])(?:LANDED|USED|DROPPED|HELD|ABSORBED|DONE|CLOSED)(?=\s*(?::|\]|\)|—|–|$))"
)
CLOSED_NON_HOLD_RE = re.compile(
    r"(?:^|[\s(\[—–\-:])(?:LANDED|USED|DROPPED|ABSORBED|DONE|CLOSED)(?=\s*(?::|\]|\)|—|–|$))"
)
HOLD_RE = re.compile(r"\b(?:HELD|HOLD)\b[\s:—–\-]*\(?\s*until\s+(\S+)")
HOLDER_RE = re.compile(r"\b(?:holder|owner)\s*[:=]\s*([\w.@/-]+)", re.I)
STASH_BRANCH_RE = re.compile(r"^(?:WIP on|On)\s+(.+?):\s")
TERMINAL_SUCCESS_STATUSES = frozenset({"ok", "passed", "applied", "done", "completed"})
TERMINAL_FAILURE_STATUSES = frozenset({
    "timeout", "timed_out", "ownership_violation", "out_of_scope",
    "accept_cmd_failed", "accept_failed", "failed", "error",
    "rate_limited_429", "quota_budget_exhausted", "stopped",
    "stopped_by_control", "paused_by_control", "cancelled",
})
TERMINAL_STATUSES = TERMINAL_SUCCESS_STATUSES | TERMINAL_FAILURE_STATUSES
SESSION_HOLDER = "session agent"


def _utc_now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


def parse_until(raw: str) -> _dt.datetime | None:
    """Parse a hold deadline; a bare date means 00:00 UTC on that date."""
    text = raw.strip().replace(" ", "T", 1)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        when = _dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=_dt.timezone.utc)
    return when.astimezone(_dt.timezone.utc)


def _holder_from(text: str) -> str:
    m = HOLDER_RE.search(text)
    return m.group(1) if m else SESSION_HOLDER


def _plan_item(raw_path: str, lineno: int, status: str, text: str, holder: str, next_action: str, **extra: Any) -> dict[str, Any]:
    item = {
        "kind": "plan_promise",
        "file": raw_path,
        "line": lineno,
        "status": status,
        "text": text,
        "holder": holder,
        "next_action": next_action,
        "provenance": {"file": raw_path, "line": lineno},
    }
    item.update(extra)
    return item


def scan_plan_promises(
    plan_files: list[str] | None, root: str, now: _dt.datetime | None = None
) -> list[dict[str, Any]]:
    """Screen plan/handoff markdown for open promises and dated holds (screening step; still verify commits/files).

    Statuses: OPEN (unchecked/open tag), UNKNOWN (plan file unavailable), HELD (unelapsed dated hold,
    informational), HOLD_ELAPSED (dated hold whose deadline passed; actionable).
    """
    when = now or _utc_now()
    findings: list[dict[str, Any]] = []
    for raw_path in plan_files or []:
        if not raw_path:
            continue
        full = raw_path if os.path.isabs(raw_path) else os.path.join(root, raw_path)
        try:
            with open(full, encoding="utf-8", errors="replace") as fh:
                lines = fh.read().splitlines()
        except OSError as exc:
            findings.append(_plan_item(
                raw_path, 0, "UNKNOWN", f"plan file unavailable ({exc.__class__.__name__})", SESSION_HOLDER,
                f"restore {raw_path} or pass the real plan path; its promises are unverified until read",
                provenance_detail="plan file missing or unreadable",
            ))
            continue
        for lineno, line in enumerate(lines, 1):
            if CHECKED_RE.match(line) or CLOSED_NON_HOLD_RE.search(line):
                continue
            hold = HOLD_RE.search(line)
            if hold:
                raw_until = hold.group(1).rstrip("),.;:")
                until = parse_until(raw_until)
                body = line.strip(" \t-*")
                holder = _holder_from(body)
                if until is None:
                    findings.append(_plan_item(
                        raw_path, lineno, "UNKNOWN",
                        f"malformed hold deadline {raw_until!r}: {body}", holder,
                        f"fix the hold deadline at {raw_path}:{lineno} to ISO YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ",
                        raw_until=raw_until,
                    ))
                elif until > when:
                    findings.append(_plan_item(
                        raw_path, lineno, "HELD", body, holder,
                        f"no action before {until.isoformat()}; re-check this item then",
                        until=until.isoformat(),
                    ))
                else:
                    findings.append(_plan_item(
                        raw_path, lineno, "HOLD_ELAPSED", body, holder,
                        f"hold elapsed {until.isoformat()}: resume the item, close it as DROPPED with a reason, "
                        "or re-hold with a new dated reason",
                        until=until.isoformat(),
                    ))
                continue
            m = UNCHECKED_RE.match(line) or OPEN_TAG_RE.match(line)
            if not m:
                continue
            body = m.group(1).strip()
            if CLOSED_STATUS_RE.search(body):
                continue
            findings.append(_plan_item(
                raw_path, lineno, "OPEN", body, _holder_from(body),
                "verify against commits/artifacts, then mark LANDED/USED, DROPPED (reason), or HELD until <date>",
            ))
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


def classify_stashes(
    target: str,
    *,
    current_branch: str,
    session_paths: list[str] | None = None,
    flagged_stashes: list[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split `git stash list` into (session-relevant, unrelated) stashes.

    Relevant: explicitly flagged (ref or message substring), made on the current branch, or touching a
    session path. Everything else is unrelated and informational only.
    """
    sl = _git(target, "stash", "list", "--format=%gd%x00%gs")
    if sl.returncode != 0:
        return [], []
    flags = [f for f in (flagged_stashes or []) if f]
    spaths = [os.path.normpath(p) for p in (session_paths or []) if p]
    relevant: list[dict[str, Any]] = []
    unrelated: list[dict[str, Any]] = []
    for line in sl.stdout.splitlines():
        if not line.strip():
            continue
        ref, _, message = line.partition("\x00")
        bm = STASH_BRANCH_RE.match(message)
        branch = bm.group(1) if bm else ""
        reasons: list[str] = []
        if any(f == ref or f in message for f in flags):
            reasons.append("flagged")
        if branch and current_branch and branch == current_branch:
            reasons.append("current branch")
        if spaths:
            names = _git(target, "stash", "show", "--name-only", "--include-untracked", ref)
            if names.returncode != 0:
                names = _git(target, "stash", "show", "--name-only", ref)
            touched = {os.path.normpath(n.strip()) for n in names.stdout.splitlines() if n.strip()}
            if any(t == p or p.endswith(os.sep + t) or t.endswith(os.sep + p) for t in touched for p in spaths):
                reasons.append("touches session path")
        row = {"ref": ref, "branch": branch, "message": message}
        if reasons:
            relevant.append({
                "kind": "stash",
                "status": "OPEN",
                **row,
                "provenance": {"ref": ref, "branch": branch, "why_relevant": reasons},
                "holder": SESSION_HOLDER,
                "next_action": f"apply and commit {ref} or drop it with a stated reason",
            })
        else:
            unrelated.append({"kind": "stash", "status": "INFO", **row})
    return relevant, unrelated


def _terminal_evidence(source: str, status: str) -> dict[str, Any]:
    outcome = "success" if status in TERMINAL_SUCCESS_STATUSES else "failed"
    return {"source": source, "status": status, "outcome": outcome}


def _terminal_receipt(wd_root: Path, run_id: str) -> dict[str, Any] | None:
    """Return terminal-outcome evidence for run_id from receipt.json or history.jsonl, else None."""
    rpath = wd_root / "runs" / run_id / "receipt.json"
    if rpath.is_file():
        try:
            rec = json.loads(rpath.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            rec = None
        if isinstance(rec, dict) and rec.get("run_id") == run_id and isinstance(rec.get("status"), str):
            status = rec["status"].strip().lower()
            if status in TERMINAL_STATUSES:
                return _terminal_evidence(str(rpath), status)
    hpath = wd_root / "history.jsonl"
    last: str | None = None
    if hpath.is_file():
        try:
            with hpath.open(encoding="utf-8", errors="replace") as fh:
                for raw in fh:
                    if run_id not in raw:
                        continue
                    try:
                        row = json.loads(raw)
                    except ValueError:
                        continue
                    if isinstance(row, dict) and row.get("run_id") == run_id and isinstance(row.get("status"), str):
                        last = row["status"].strip().lower()
        except OSError:
            last = None
    if last is not None and last in TERMINAL_STATUSES:
        return _terminal_evidence(str(hpath), last)
    return None


def scan_workers(
    wd_root: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (active_runs, dead_workers, finished_workers, failed_workers) from locks and durable receipts."""
    active: list[dict[str, Any]] = []
    dead: list[dict[str, Any]] = []
    finished: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    seen_runs: set[str] = set()

    def _classify_run(
        run_id: str,
        pid: int,
        role: str,
        lock_file: str | None,
        receipt_path: str,
        evidence: dict[str, Any] | None,
    ) -> None:
        base: dict[str, Any] = {"run_id": run_id, "pid": pid, "role": role}
        if lock_file is not None:
            base["lock_file"] = lock_file
        if _pid_alive(pid):
            prov: dict[str, Any] = {"pid": pid, "receipt": receipt_path}
            if lock_file is not None:
                prov["lock_file"] = lock_file
            active.append({
                "kind": "worker",
                **base,
                "status": "RUNNING",
                "provenance": prov,
                "holder": f"worker-dispatch run {run_id}",
                "next_action": f"let it reach its exit event; read {receipt_path} then (no restart)",
            })
            return
        if evidence:
            if evidence["outcome"] == "success":
                finished.append({"kind": "worker", **base, "status": "FINISHED", "outcome": "success", "receipt": evidence})
            else:
                failed.append({"kind": "worker", **base, "status": "FAILED", "outcome": "failed", "receipt": evidence})
            return
        prov = {"pid": pid, "expected_receipt": receipt_path, "history": str(wd_root / "history.jsonl")}
        if lock_file is not None:
            prov["lock_file"] = lock_file
            cleanup = f"then remove {lock_file}; "
        else:
            cleanup = f"then record a terminal status in {receipt_path} or history.jsonl; "
        dead.append({
            "kind": "worker",
            **base,
            "status": "DIED",
            "expected_receipt": receipt_path,
            "provenance": prov,
            "holder": SESSION_HOLDER,
            "next_action": (
                f"inspect the run's clone/log for {run_id}, record its outcome (LANDED or DROPPED) in the plan, "
                f"{cleanup}do not restart it blindly"
            ),
        })

    adir = wd_root / "active"
    if adir.is_dir():
        for p in sorted(adir.glob("*.json")):
            try:
                row = json.loads(p.read_text(encoding="utf-8"))
                pid = int(row.get("pid") or -1)
            except (OSError, ValueError, TypeError, AttributeError):
                continue
            run_id = str(row.get("run_id") or p.stem)
            seen_runs.add(run_id)
            receipt_path = str(wd_root / "runs" / run_id / "receipt.json")
            _classify_run(run_id, pid, str(row.get("role") or ""), str(p), receipt_path, _terminal_receipt(wd_root, run_id))

    rdir = wd_root / "runs"
    if rdir.is_dir():
        for rpath in sorted(rdir.glob("*/receipt.json")):
            run_id = rpath.parent.name
            if run_id in seen_runs:
                continue
            try:
                rec = json.loads(rpath.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                rec = None
            if isinstance(rec, dict) and isinstance(rec.get("run_id"), str) and rec["run_id"].strip():
                run_id = rec["run_id"].strip()
                if run_id in seen_runs:
                    continue
            seen_runs.add(run_id)
            pid = -1
            role = ""
            if isinstance(rec, dict):
                try:
                    pid = int(rec.get("pid") or -1)
                except (ValueError, TypeError):
                    pid = -1
                role = str(rec.get("role") or "")
            evidence = _terminal_receipt(wd_root, run_id)
            _classify_run(run_id, pid, role, None, str(rpath), evidence)

    hpath = wd_root / "history.jsonl"
    if hpath.is_file():
        latest_hist: dict[str, dict[str, Any]] = {}
        try:
            with hpath.open(encoding="utf-8", errors="replace") as fh:
                for raw in fh:
                    try:
                        row = json.loads(raw)
                    except ValueError:
                        continue
                    if isinstance(row, dict) and isinstance(row.get("run_id"), str) and row["run_id"].strip():
                        latest_hist[row["run_id"].strip()] = row
        except OSError:
            latest_hist = {}
        for run_id, row in sorted(latest_hist.items()):
            if run_id in seen_runs:
                continue
            raw_status = row.get("status")
            status = raw_status.strip().lower() if isinstance(raw_status, str) else ""
            if status in TERMINAL_STATUSES:
                continue
            seen_runs.add(run_id)
            try:
                pid = int(row.get("pid") or -1)
            except (ValueError, TypeError):
                pid = -1
            receipt_path = str(wd_root / "runs" / run_id / "receipt.json")
            _classify_run(run_id, pid, str(row.get("role") or ""), None, receipt_path, _terminal_receipt(wd_root, run_id))

    return active, dead, finished, failed


def scan_loose_ends(
    root: str | None = ".",
    *,
    wd_state_dir: str | None = None,
    scratch_prefixes: list[str] | None = None,
    plan_files: list[str] | None = None,
    session_paths: list[str] | None = None,
    flagged_stashes: list[str] | None = None,
    now: _dt.datetime | None = None,
) -> dict[str, Any]:
    """Canonical deterministic collector. `root=None` skips git checks (Stop without a cwd)."""
    target = os.path.abspath(root) if root else os.getcwd()
    dirty_files: list[str] = []
    unpushed_commits = 0
    unpushed_branches: list[str] = []
    stashes: list[dict[str, Any]] = []
    unrelated_stashes: list[dict[str, Any]] = []
    is_git = False
    branch = ""

    if root and os.path.isdir(target):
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
            cb = _git(target, "symbolic-ref", "--quiet", "--short", "HEAD")
            branch = cb.stdout.strip() if cb.returncode == 0 else "(no branch)"
            stashes, unrelated_stashes = classify_stashes(
                target, current_branch=branch, session_paths=session_paths, flagged_stashes=flagged_stashes
            )

    wd_root = Path(
        os.path.expanduser(wd_state_dir or os.environ.get("WD_STATE_DIR") or "~/.local/state/worker-dispatch")
    )
    active_runs, dead_workers, finished_workers, failed_workers = scan_workers(wd_root)

    scratch_leftovers: list[str] = []
    for pref in scratch_prefixes or []:
        if pref:
            for match in sorted(glob.glob(os.path.join("/tmp", f"{pref}*"))):
                scratch_leftovers.append(match)

    plan_rows = scan_plan_promises(plan_files, target, now)
    active_holds = [r for r in plan_rows if r["status"] == "HELD"]
    open_promises = [r for r in plan_rows if r["status"] != "HELD"]

    unresolved: list[dict[str, Any]] = []
    if dirty_files:
        unresolved.append({
            "kind": "dirty_tree", "status": "OPEN",
            "provenance": {"root": target, "paths": dirty_files[:10], "count": len(dirty_files)},
            "holder": SESSION_HOLDER,
            "next_action": f"commit or revert the {len(dirty_files)} uncommitted path(s) (git status)",
        })
    if unpushed_commits:
        unresolved.append({
            "kind": "unpushed_commits", "status": "OPEN",
            "provenance": {"root": target, "branch": branch, "count": unpushed_commits},
            "holder": SESSION_HOLDER,
            "next_action": f"push {unpushed_commits} commit(s) on {branch or 'the current branch'} or report why they stay local",
        })
    for line in unpushed_branches:
        name = line.split(" ", 1)[0]
        if name == branch and unpushed_commits:
            continue
        unresolved.append({
            "kind": "unpushed_branch", "status": "OPEN",
            "provenance": {"root": target, "branch": name, "track": line},
            "holder": SESSION_HOLDER,
            "next_action": f"push branch {name} or report why it stays local",
        })
    unresolved.extend(stashes)
    unresolved.extend(active_runs)
    unresolved.extend(dead_workers)
    for path in scratch_leftovers:
        unresolved.append({
            "kind": "scratch", "status": "OPEN",
            "provenance": {"path": path},
            "holder": SESSION_HOLDER,
            "next_action": f"delete {path} if this session made it, else name its owner",
        })
    unresolved.extend(open_promises)

    return {
        "clean": not unresolved,
        "root": target,
        "is_git": is_git,
        "branch": branch,
        "dirty_files": dirty_files,
        "unpushed_commits": unpushed_commits,
        "unpushed_branches": unpushed_branches,
        "stashes": stashes,
        "unrelated_stashes": unrelated_stashes,
        "active_runs": active_runs,
        "dead_workers": dead_workers,
        "finished_workers": finished_workers,
        "failed_workers": failed_workers,
        "scratch_leftovers": scratch_leftovers,
        "open_promises": open_promises,
        "active_holds": active_holds,
        "unresolved": unresolved,
    }


def describe_item(item: dict[str, Any]) -> str:
    """One-line rendering of an unresolved item, shared by the CLI table and the Stop hook."""
    kind = item.get("kind", "")
    if kind == "plan_promise":
        what = f"{item['file']}:{item['line']} {item['text']}"
    elif kind == "worker":
        what = f"worker {item['run_id']} (pid {item['pid']})"
    elif kind == "stash":
        what = f"{item['ref']} on {item.get('branch') or '?'}"
    elif kind == "scratch":
        what = item["provenance"]["path"]
    elif kind == "dirty_tree":
        what = f"{item['provenance']['count']} uncommitted path(s)"
    elif kind == "unpushed_commits":
        what = f"{item['provenance']['count']} unpushed commit(s)"
    else:
        what = str(item.get("provenance", {}).get("branch", ""))
    return f"[{item['status']}] {kind}: {what} — holder: {item['holder']}; next: {item['next_action']}"


def format_findings(
    data: dict[str, Any], limit: int | None = None, plan_files: list[str] | None = None
) -> list[str]:
    items = list(data.get("unresolved", []))
    if limit is not None and len(items) > limit:
        # Never hide plan_promise or dead worker findings behind earlier git/scratch entries.
        priority = [i for i in items if i.get("kind") in ("plan_promise", "worker")]
        other = [i for i in items if i.get("kind") not in ("plan_promise", "worker")]
        kept = priority + other[:max(0, limit - len(priority))]
        dropped = len(items) - len(kept)
        rows = [describe_item(i) for i in kept]
        if dropped > 0:
            plan_flags = "".join(f" --plan {p}" for p in (plan_files or []) if p)
            rows.append(f"(+{dropped} more; run `skills-maintain loose-ends{plan_flags} --json`)")
        return rows
    return [describe_item(i) for i in items]


def format_table(data: dict[str, Any]) -> str:
    rows = [
        ("dirty_files", str(len(data["dirty_files"]))),
        ("unpushed_commits", str(data["unpushed_commits"])),
        ("unpushed_branches", str(len(data["unpushed_branches"]))),
        ("stashes", str(len(data["stashes"]))),
        ("unrelated_stashes", f"{len(data.get('unrelated_stashes', []))} (info)"),
        ("active_runs", str(len(data["active_runs"]))),
        ("dead_workers", str(len(data.get("dead_workers", [])))),
        ("finished_workers", f"{len(data.get('finished_workers', []))} (info)"),
        ("failed_workers", f"{len(data.get('failed_workers', []))} (info)"),
        ("scratch_leftovers", str(len(data["scratch_leftovers"]))),
        ("open_promises", str(len(data.get("open_promises", [])))),
        ("active_holds", f"{len(data.get('active_holds', []))} (info)"),
    ]
    lines = [f"loose-ends ({'CLEAN' if data['clean'] else 'OPEN'}): {data['root']}"]
    for k, v in rows:
        lines.append(f"  {k:<20} {v}")
    for line in format_findings(data):
        lines.append(f"    {line}")
    for item in data.get("active_holds", []):
        lines.append(f"    [HELD] {item['file']}:{item['line']} {item['text']} (until {item['until']})")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="skills-maintain loose-ends", description="Check git, worker, scratch, and plan-promise loose ends.")
    ap.add_argument("target", nargs="?", default=".", help="repository or directory root (default: .)")
    ap.add_argument("--wd-state-dir", help="worker-dispatch state dir override")
    ap.add_argument("--scratch-prefix", action="append", default=[], help="check /tmp/<prefix>* leftovers (repeatable)")
    ap.add_argument("--plan", action="append", default=[], dest="plan_files", help="plan/handoff markdown file to audit for unclosed tasks/promises (repeatable)")
    ap.add_argument("--session-path", action="append", default=[], dest="session_paths", help="path this session touched; stashes touching it count as session stashes (repeatable)")
    ap.add_argument("--stash", action="append", default=[], dest="flagged_stashes", help="stash ref or message text to treat as session work (repeatable)")
    ap.add_argument("--now", help="ISO UTC time for hold deadlines (default: current time)")
    ap.add_argument("--fail-on-open", action="store_true", help="exit 1 if any loose end is open")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit structured JSON")
    args = ap.parse_args(argv)

    now = parse_until(args.now) if args.now else None
    if args.now and now is None:
        ap.error(f"--now: not an ISO date/time: {args.now}")
    data = scan_loose_ends(
        args.target,
        wd_state_dir=args.wd_state_dir,
        scratch_prefixes=args.scratch_prefix,
        plan_files=args.plan_files,
        session_paths=args.session_paths,
        flagged_stashes=args.flagged_stashes,
        now=now,
    )
    if args.as_json:
        print(json.dumps(data, indent=2))
    else:
        print(format_table(data))
    return 1 if (args.fail_on_open and not data["clean"]) else 0


if __name__ == "__main__":
    sys.exit(main())
