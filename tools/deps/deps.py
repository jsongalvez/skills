#!/usr/bin/env python3
"""Check, snapshot/diff, and optionally install external host CLI tools declared in tools.tsv.

Single source of truth for host tool dependencies (used by ./install.sh
--check-tools / --install-tools and `deps.py snapshot`). Python 3.8+ stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MANIFEST = os.path.join(ROOT, "tools.tsv")
DEFAULT_SNAPSHOT_PATH = os.path.expanduser("~/.local/state/skills-env/snapshot.json")
MANAGER_BIN = {
    "uv": "uv",
    "pipx": "pipx",
    "brew": "brew",
    "apt": "apt-get",
    "npm": "npm",
    "cargo": "cargo",
}


@dataclass
class Tool:
    name: str
    level: str
    check: str
    used_by: str
    recipes: list[tuple[str, str]]
    notes: str


def load(path: str = MANIFEST) -> list[Tool]:
    tools: list[Tool] = []
    with open(path, encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            cols = raw.rstrip("\n").split("\t")
            if len(cols) != 6:
                raise ValueError(f"{path}:{lineno}: expected 6 tab-separated columns, got {len(cols)}")
            recipes = []
            for entry in cols[4].split(";"):
                entry = entry.strip()
                if not entry:
                    continue
                mgr, cmd = entry.split(":", 1)
                recipes.append((mgr.strip(), cmd.strip()))
            tools.append(Tool(cols[0], cols[1], cols[2], cols[3], recipes, cols[5]))
    return tools


def find_bin(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    local_bin = os.path.expanduser(f"~/.local/bin/{name}")
    if os.path.isfile(local_bin) and os.access(local_bin, os.X_OK):
        return local_bin
    return None


def pick_recipe(tool: Tool) -> tuple[str, str] | None:
    for mgr, cmd in tool.recipes:
        if mgr == "url":
            continue
        bin_name = MANAGER_BIN.get(mgr, mgr)
        if shutil.which(bin_name):
            return mgr, cmd
    for mgr, cmd in tool.recipes:
        if mgr == "url":
            return mgr, cmd
    return tool.recipes[0] if tool.recipes else None


def select(tools: list[Tool], names: list[str]) -> list[Tool]:
    if not names:
        return tools
    by_name = {t.name: t for t in tools}
    unknown = [n for n in names if n not in by_name]
    if unknown:
        known = ", ".join(by_name)
        print(f"deps: unknown tool(s): {', '.join(unknown)} (known: {known})", file=sys.stderr)
        sys.exit(2)
    return [by_name[n] for n in names]


def probe_capabilities(
    tools: list[Tool],
    extra_layers: dict[str, list[str]] | None = None,
    finder=None,
) -> dict[str, Any]:
    """Capture live capability map across declared tools.tsv entries and optional extra layer probes."""
    resolve_fn = finder or find_bin
    caps: dict[str, dict[str, Any]] = {}
    for t in tools:
        path = resolve_fn(t.check)
        if path:
            caps[f"tool:{t.name}"] = {
                "layer": "tools.tsv",
                "name": t.name,
                "level": t.level,
                "path": path,
            }
    for layer_name, cmd in (extra_layers or {}).items():
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if proc.returncode == 0:
                for line in proc.stdout.splitlines():
                    item = line.strip()
                    if item:
                        caps[f"{layer_name}:{item}"] = {
                            "layer": layer_name,
                            "name": item,
                        }
        except (OSError, subprocess.SubprocessError):
            continue
    return {
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "capabilities": caps,
    }


def diff_snapshots(prev: dict[str, Any] | None, curr: dict[str, Any]) -> dict[str, Any]:
    prev_caps = (prev or {}).get("capabilities") or {}
    curr_caps = curr.get("capabilities") or {}
    prev_keys = set(prev_caps)
    curr_keys = set(curr_caps)
    added = sorted(curr_keys - prev_keys)
    orphaned = sorted(prev_keys - curr_keys)
    unchanged = sorted(curr_keys & prev_keys)
    return {
        "captured_at": curr.get("captured_at"),
        "previous_at": (prev or {}).get("captured_at"),
        "total": len(curr_keys),
        "new": added,
        "orphaned": orphaned,
        "unchanged_count": len(unchanged),
    }


def cmd_snapshot(
    tools: list[Tool],
    snapshot_file: str,
    write: bool,
    as_json: bool,
    layer_specs: list[str] | None = None,
) -> int:
    extra_layers: dict[str, list[str]] = {}
    for spec in layer_specs or []:
        if "=" not in spec:
            print(f"deps snapshot: --layer expects NAME=CMD, got {spec!r}", file=sys.stderr)
            return 2
        lname, lcmd = spec.split("=", 1)
        extra_layers[lname.strip()] = shlex.split(lcmd.strip())

    snap_path = Path(os.path.expanduser(snapshot_file))
    prev: dict[str, Any] | None = None
    if snap_path.is_file():
        try:
            prev = json.loads(snap_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            prev = None

    curr = probe_capabilities(tools, extra_layers=extra_layers)
    delta = diff_snapshots(prev, curr)

    if write:
        snap_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = snap_path.with_name(f"{snap_path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(curr, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, snap_path)

    if as_json:
        print(json.dumps({"snapshot_path": str(snap_path), "written": write, "diff": delta, "snapshot": curr}, indent=2))
    else:
        print(
            f"snapshot ({snap_path}): total={delta['total']} new={len(delta['new'])} "
            f"orphaned={len(delta['orphaned'])} unchanged={delta['unchanged_count']}"
        )
        for item in delta["new"]:
            print(f"  + NEW      {item}")
        for item in delta["orphaned"]:
            print(f"  - ORPHANED {item}")
    return 0


def cmd_check(tools: list[Tool], strict: bool) -> int:
    missing_req = 0
    missing_opt = 0
    for t in tools:
        path = find_bin(t.check)
        if path:
            print(f"OK       {t.name:<12} {t.level:<9} {t.used_by:<32} {path}")
            continue
        if t.level == "required":
            missing_req += 1
        else:
            missing_opt += 1
        rec = pick_recipe(t)
        hint = f"manual: {rec[1]}" if rec and rec[0] == "url" else (rec[1] if rec else "no recipe")
        print(f"MISSING  {t.name:<12} {t.level:<9} {t.used_by:<32} {hint}")
    print(
        f"summary: {len(tools) - missing_req - missing_opt}/{len(tools)} installed"
        f" ({missing_req} required missing, {missing_opt} optional missing)"
    )
    if missing_req or (strict and missing_opt):
        return 1
    return 0


def cmd_install(tools: list[Tool], dry_run: bool) -> int:
    failures = 0
    for t in tools:
        existing = find_bin(t.check)
        if existing:
            print(f"OK       {t.name:<12} already installed at {existing}")
            continue
        rec = pick_recipe(t)
        if not rec or rec[0] == "url":
            url = rec[1] if rec else "no recipe"
            print(f"MANUAL   {t.name:<12} no supported package manager found; install from {url}", file=sys.stderr)
            failures += 1
            continue
        mgr, cmd = rec
        if dry_run:
            print(f"DRY-RUN  {t.name:<12} [{mgr}] {cmd}")
            continue
        print(f"INSTALL  {t.name:<12} [{mgr}] {cmd}")
        rc = subprocess.run(shlex.split(cmd)).returncode
        if rc != 0:
            print(f"FAILED   {t.name:<12} command exited {rc}", file=sys.stderr)
            failures += 1
            continue
        verified = find_bin(t.check)
        if not verified:
            print(
                f"FAILED   {t.name:<12} command succeeded but `{t.check}` not found on PATH or ~/.local/bin",
                file=sys.stderr,
            )
            failures += 1
            continue
        print(f"OK       {t.name:<12} verified at {verified}")
    return 1 if failures else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Check, snapshot, or install external host CLI tools from tools.tsv.")
    ap.add_argument("--manifest", default=MANIFEST, help="path to tools.tsv manifest")
    sub = ap.add_subparsers(dest="action", required=True)

    p_chk = sub.add_parser("check", help="check which tools in tools.tsv are installed")
    p_chk.add_argument("--strict", action="store_true", help="exit 1 if any optional tool is missing too")
    p_chk.add_argument("tools", nargs="*", help="optional subset of tool names")

    p_ins = sub.add_parser("install", help="install missing tools via the first available package manager")
    p_ins.add_argument("--dry-run", action="store_true", help="print commands without executing")
    p_ins.add_argument("tools", nargs="*", help="optional subset of tool names (default: all missing)")

    p_snap = sub.add_parser("snapshot", help="capture live capabilities and diff new vs orphaned against prior snapshot")
    p_snap.add_argument("--file", default=DEFAULT_SNAPSHOT_PATH, help="snapshot JSON path")
    p_snap.add_argument("--write", action="store_true", help="persist updated snapshot to --file")
    p_snap.add_argument("--layer", action="append", default=[], help="extra layer probe NAME=CMD (repeatable)")
    p_snap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON output")
    p_snap.add_argument("tools", nargs="*", help="optional subset of tool names")

    args = ap.parse_args(argv)
    all_tools = load(args.manifest)
    picked = select(all_tools, args.tools)
    if args.action == "check":
        return cmd_check(picked, args.strict)
    if args.action == "install":
        return cmd_install(picked, args.dry_run)
    return cmd_snapshot(picked, args.file, args.write, args.as_json, args.layer)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
