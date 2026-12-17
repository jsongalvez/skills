#!/usr/bin/env python3
"""Optional path-scoped verification registry (`owner_files -> spec/e2e_cmd`).

Reads `<root>/.maintain-verify.json` (opt-in; returns empty cleanly if absent) so repos
adopting golden-path locks run affected path checks automatically on owner-file diffs
while keeping non-golden edits fast — without naive dummy-spec-diff locks.

Optional per-path "scratch_db": "sqlite" provisions a fresh DB_PATH and
DATABASE_URL for a cooperating command. No caller-supplied path is accepted.
Without that field, run without allocating SQLite or forwarding those DB selectors.
This is not a sandbox for arbitrary subprocesses or their own DB configuration.

Manifest format:
  {
    "protected_paths": ["src/billing/*", "src/auth/*"],
    "anchors": [{"claim": "charge", "owner": "billing.py:charge",
                 "witness": "test_billing.py:Case.test_charge"}],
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
import ast
import hashlib
import re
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
    return {"protected_paths": protected, "paths": paths, "anchors": data.get("anchors", [])}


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
                **({"spec_sha256": entry["spec_sha256"]} if "spec_sha256" in entry else {}),
                **({"spec_end_marker": entry["spec_end_marker"]} if "spec_end_marker" in entry else {}),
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


def compute_spec_sha256(text: str, end_marker: str | None = None) -> str:
    """Hash a frozen spec file (or its prefix up to end_marker) with normalized LF endings."""
    normalized = text.replace("\r\n", "\n")
    if end_marker:
        idx = normalized.find(end_marker)
        if idx < 0:
            raise ValueError(f"spec_end_marker not found: {end_marker!r}")
        normalized = normalized[:idx]
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def spec_freeze_drift(root: str, paths: list, staged: bool = False) -> set[str]:
    """Fail closed when any path entry with spec_sha256 has a modified or unreadable spec."""
    if not isinstance(paths, list):
        raise ValueError("paths must be an array")
    warnings: set[str] = set()
    root_resolved = Path(root).resolve()
    for entry in paths:
        if not isinstance(entry, dict) or "spec_sha256" not in entry:
            continue
        name = str(entry.get("name") or "unnamed")
        expected = entry.get("spec_sha256")
        spec = entry.get("spec")
        end_marker = entry.get("spec_end_marker")
        if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError(f"{name}: spec_sha256 must be a 64-char lowercase hex sha256")
        if not isinstance(spec, str) or not spec.strip():
            raise ValueError(f"{name}: spec_sha256 requires a relative repo spec path")
        if end_marker is not None and (not isinstance(end_marker, str) or not end_marker):
            raise ValueError(f"{name}: spec_end_marker must be a non-empty string")
        spec_path = root_resolved / spec
        if Path(spec).is_absolute() or ".." in spec_path.parts or spec_path.resolve() != spec_path or str(Path(spec)) != spec:
            raise ValueError(f"{name}: spec must be a normalized relative repo path")
        try:
            text = _git(root, "show", ":" + spec) if staged else spec_path.read_text(encoding="utf-8")
            actual = compute_spec_sha256(text, end_marker)
        except (OSError, ValueError, subprocess.CalledProcessError):
            warnings.add(f"{name}|{spec}|unreadable-or-missing-marker")
            continue
        if actual != expected:
            warnings.add(f"{name}|{spec}|expected={expected[:12]}|actual={actual[:12]}")
    return warnings


def anchor_drift(root: str, anchors: list, staged: bool = False) -> set[str]:
    """Check symbol existence, not behavior. Each warning binds both locators."""
    if not isinstance(anchors, list):
        raise ValueError("anchors must be an array")
    warnings, claims = set(), set()
    for item in anchors:
        if not isinstance(item, dict):
            raise ValueError("invalid anchor")
        claim, owner, witness = (item.get(k) for k in ("claim", "owner", "witness"))
        if (not isinstance(claim, str) or not re.fullmatch(r"[\w.-]+", claim)
                or claim in claims or owner == witness):
            raise ValueError("anchors need unique claim IDs and distinct symbols")
        claims.add(claim)
        for role, locator in (("owner", owner), ("witness", witness)):
            if not isinstance(locator, str) or not re.fullmatch(r"[\w./-]+\.py:\w+(\.\w+)*", locator):
                raise ValueError("expected path.py:qualified.symbol")
            file, symbol = locator.split(":")
            path = Path(root).resolve() / file
            if Path(file).is_absolute() or ".." in path.parts or path.resolve() != path or str(Path(file)) != file:
                raise ValueError("expected a relative repo file")
            try:
                text = _git(root, "show", ":" + file) if staged else path.read_text(encoding="utf-8")
                current = ast.parse(text)
                for name in symbol.split("."):
                    current, = [n for n in current.body if isinstance(
                        n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == name]
                if isinstance(current, ast.ClassDef) or all(isinstance(n, (ast.Pass, ast.Expr))
                        and (isinstance(n, ast.Pass) or isinstance(n.value, ast.Constant)) for n in current.body):
                    raise ValueError("no implementation")
            except (OSError, ValueError, SyntaxError, subprocess.CalledProcessError):
                warnings.add(f"{claim}|{role}|{owner}|{witness}")
    return warnings


def run_check(root: str, item: dict) -> dict:
    """Own SQLite creation and handoff, never inspect an inherited database."""
    denied = {"ok": False, "exit_code": 1, "rule_id": "scratch-db-isolation", "evidence_tier": "static"}
    selectors = ("DB_PATH", "DATABASE_URL", "TEST_DB_PATH", "TEST_DATABASE_URL")
    argv = shlex.split(item["e2e_cmd"])
    inherited = os.environ.copy()

    def run(env):
        proc = subprocess.run(argv, cwd=root, env=env, capture_output=True, text=True)
        return {"ok": proc.returncode == 0, "exit_code": proc.returncode}

    env = {key: value for key, value in inherited.items() if key not in selectors}
    if "scratch_db" not in item:
        return run(env)
    if item["scratch_db"] != "sqlite" or any(key in inherited for key in selectors):
        return denied

    with tempfile.TemporaryDirectory(prefix="verify-") as directory:
        db = Path(directory).resolve() / "scratch.sqlite"
        try:
            with closing(sqlite3.connect(db)) as conn:
                if conn.execute("PRAGMA database_list").fetchall() != [(0, "main", str(db))]:
                    return denied
        except sqlite3.Error:
            return denied
        for key in selectors:
            env[key] = str(db) if key.endswith("_PATH") else f"sqlite:///{db}"
        return run(env)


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
    ap.add_argument("--freeze-spec", help="compute spec_sha256 for a spec file and print it")
    ap.add_argument("--spec-end-marker", help="optional marker ending the frozen prefix for --freeze-spec")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON output")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.root)
    if args.freeze_spec:
        spec_path = Path(args.freeze_spec)
        if not spec_path.is_absolute():
            spec_path = Path(root) / spec_path
        try:
            digest = compute_spec_sha256(spec_path.read_text(encoding="utf-8"), args.spec_end_marker)
        except (OSError, ValueError) as exc:
            err = {"ok": False, "error": str(exc)}
            print(json.dumps(err) if args.as_json else f"freeze-spec error: {exc}", file=sys.stderr)
            return 1
        if args.as_json:
            print(json.dumps({"spec": args.freeze_spec, "spec_sha256": digest}))
        else:
            print(digest)
        return 0

    try:
        if args.staged and not args.manifest:
            tracked = _git(root, "ls-files", "--", MANIFEST_NAME).strip()
            manifest = json.loads(_git(root, "show", ":" + MANIFEST_NAME)) if tracked else {}
        else:
            manifest = load_manifest(root, args.manifest)
        if not isinstance(manifest, dict):
            raise ValueError("invalid manifest")
        drift = sorted(anchor_drift(root, manifest.get("anchors", []), args.staged))
        spec_drift = sorted(spec_freeze_drift(root, manifest.get("paths", []), args.staged))
    except (OSError, ValueError, subprocess.CalledProcessError):
        drift = ["invalid manifest or anchor"]
        spec_drift = []
    if drift:
        failure = {"ok": False, "rule_id": "anchor-drift", "evidence_tier": "static", "warnings": drift}
        print(json.dumps(failure) if args.as_json else f"anchor-drift (static): {', '.join(drift)}")
        return 1
    if spec_drift:
        failure = {"ok": False, "rule_id": "spec-freeze-drift", "evidence_tier": "static", "warnings": spec_drift}
        print(json.dumps(failure) if args.as_json else f"spec-freeze-drift (static): {', '.join(spec_drift)}")
        return 1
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
