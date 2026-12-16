#!/usr/bin/env python3
"""Optional path-scoped verification registry (`owner_files -> spec/e2e_cmd`).

Reads `<root>/.maintain-verify.json` (opt-in; returns empty cleanly if absent) so repos
adopting golden-path locks run affected path checks automatically on owner-file diffs
while keeping non-golden edits fast — without naive dummy-spec-diff locks.

Optional per-path "scratch_db": "sqlite" provisions a fresh DB_PATH and
DATABASE_URL for a cooperating command. No caller-supplied path is accepted.
This is not a sandbox for arbitrary subprocesses or their own DB configuration.

Manifest format:
  {
    "protected_paths": ["src/billing/*", "src/auth/*"],
    "paths": [
      {
        "name": "billing",
        "owner_files": ["src/billing/*.py"],
        "spec": "specs/billing.tla",
        "e2e_cmd": "pytest tests/test_billing.py"
      }
    ]
  }
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import shlex
import sqlite3
import tempfile
import subprocess
from contextlib import closing
from pathlib import Path
import sys
from typing import Any

MANIFEST_NAME = ".maintain-verify.json"


def _git(root: str, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", root, *args],
        capture_output=True,
        text=True,
        check=True,
        errors="replace",
    ).stdout


def load_manifest(root: str, explicit: str | None = None) -> dict[str, Any]:
    path = explicit or os.path.join(root, MANIFEST_NAME)
    if not os.path.isfile(path):
        return {"protected_paths": [], "paths": []}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: manifest must be a JSON object")
    protected = [str(p) for p in (data.get("protected_paths") or []) if str(p).strip()]
    paths = [p for p in (data.get("paths") or []) if isinstance(p, dict)]
    return {"protected_paths": protected, "paths": paths}


def load_protected_paths(root: str, explicit: str | None = None) -> list[str]:
    try:
        m = load_manifest(root, explicit)
    except (OSError, ValueError):
        return []
    out = list(m.get("protected_paths") or [])
    for entry in m.get("paths") or []:
        for pat in entry.get("owner_files") or []:
            if isinstance(pat, str) and pat.strip() and pat not in out:
                out.append(pat.strip())
    return out


def match_changed_paths(changed_files: list[str], manifest: dict[str, Any]) -> list[dict[str, Any]]:
    matched: list[dict[str, Any]] = []
    norm_files = [f.replace("\\", "/").lstrip("./") for f in changed_files if f.strip()]
    for entry in manifest.get("paths") or []:
        owners = [str(p).replace("\\", "/").lstrip("./") for p in (entry.get("owner_files") or []) if str(p).strip()]
        hits = [f for f in norm_files if any(fnmatch.fnmatchcase(f, pat) for pat in owners)]
        if hits:
            matched.append({
                "name": str(entry.get("name") or "unnamed"),
                "matched_files": sorted(set(hits)),
                "spec": entry.get("spec") or "",
                "e2e_cmd": entry.get("e2e_cmd") or "",
                **({"scratch_db": entry["scratch_db"]} if "scratch_db" in entry else {}),
            })
    return matched


def changed_files_from_git(root: str, staged: bool, base_ref: str | None) -> list[str]:
    if base_ref:
        out = _git(root, "diff", "--name-only", f"{base_ref}...HEAD")
    elif staged:
        out = _git(root, "diff", "--cached", "--name-only")
    else:
        out = _git(root, "diff", "--name-only", "HEAD")
    return [ln.strip() for ln in out.splitlines() if ln.strip()]


def run_check(root: str, item: dict) -> dict:
    """Own SQLite creation and handoff, never inspect an inherited database."""
    denied = {"ok": False, "exit_code": 1, "rule_id": "scratch-db-isolation", "evidence_tier": "static"}
    selectors = ("DB_PATH", "DATABASE_URL", "TEST_DB_PATH", "TEST_DATABASE_URL")
    if any(key in os.environ for key in selectors):
        return denied
    with tempfile.TemporaryDirectory(prefix="verify-") as directory:
        env = os.environ.copy()
        if "scratch_db" in item:
            if item["scratch_db"] != "sqlite":
                return denied
            db = Path(directory).resolve() / "scratch.sqlite"
            try:
                with closing(sqlite3.connect(db)) as conn:
                    if conn.execute("PRAGMA database_list").fetchall() != [(0, "main", str(db))]:
                        return denied
            except sqlite3.Error:
                return denied
            for key in selectors:
                env[key] = str(db) if key.endswith("_PATH") else f"sqlite:///{db}"
        proc = subprocess.run(shlex.split(item["e2e_cmd"]), cwd=root, env=env, capture_output=True, text=True)
        return {"ok": proc.returncode == 0, "exit_code": proc.returncode}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="skills-maintain verify-paths",
        description="Resolve and optionally run path-scoped verification checks for changed owner files.",
    )
    ap.add_argument("--root", default=".", help="repository root (default: .)")
    ap.add_argument("--manifest", help=f"manifest JSON path (default: <root>/{MANIFEST_NAME})")
    ap.add_argument("--files", nargs="*", help="explicit changed file paths (overrides git diff)")
    ap.add_argument("--staged", action="store_true", help="inspect staged diff")
    ap.add_argument("--base", help="compare HEAD against base git ref")
    ap.add_argument("--run", action="store_true", help="execute matched e2e_cmd commands")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON output")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.root)
    manifest = load_manifest(root, args.manifest)
    changed = list(args.files) if args.files is not None else changed_files_from_git(root, args.staged, args.base)
    affected = match_changed_paths(changed, manifest)

    rc = 0
    results: list[dict[str, Any]] = []
    for item in affected:
        rec = dict(item)
        if args.run and item["e2e_cmd"]:
            rec.update(run_check(root, item))
            if not rec["ok"]:
                rc = 1
        results.append(rec)

    if args.as_json:
        print(json.dumps({"changed_count": len(changed), "affected": results, "ok": rc == 0}, indent=2))
    else:
        if not results:
            print("verify-paths: no registered owner_files touched (0 checks required)")
        else:
            for item in results:
                spec_note = f" spec={item['spec']}" if item["spec"] else ""
                status = ""
                if "ok" in item:
                    status = " [PASS]" if item["ok"] else f" [FAIL rc={item['exit_code']}]"
                if "rule_id" in item:
                    status += f" {item['rule_id']} ({item['evidence_tier']})"
                print(
                    f"verify-paths: {item['name']}{status} ({', '.join(item['matched_files'])}){spec_note}"
                    + (f" -> {item['e2e_cmd']}" if item["e2e_cmd"] else "")
                )
    return rc


if __name__ == "__main__":
    sys.exit(main())
