#!/usr/bin/env python3
"""Check and optionally install external host CLI tools declared in tools.tsv.

Single source of truth for host tool dependencies (used by ./install.sh
--check-tools and --install-tools). Python 3.8+ stdlib only.
"""
from __future__ import annotations

import argparse
import os
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MANIFEST = os.path.join(ROOT, "tools.tsv")
MANAGER_BIN = {
    "uv": "uv",
    "pipx": "pipx",
    "brew": "brew",
    "apt": "apt-get",
    "npm": "npm",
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
    print(f"summary: {len(tools) - missing_req - missing_opt}/{len(tools)} installed"
          f" ({missing_req} required missing, {missing_opt} optional missing)")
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
            print(f"FAILED   {t.name:<12} command succeeded but `{t.check}` not found on PATH or ~/.local/bin",
                  file=sys.stderr)
            failures += 1
            continue
        print(f"OK       {t.name:<12} verified at {verified}")
    return 1 if failures else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Check or install external host CLI tools from tools.tsv.")
    sub = ap.add_subparsers(dest="action", required=True)
    p_chk = sub.add_parser("check", help="check which tools in tools.tsv are installed")
    p_chk.add_argument("--strict", action="store_true", help="exit 1 if any optional tool is missing too")
    p_chk.add_argument("tools", nargs="*", help="optional subset of tool names")
    p_ins = sub.add_parser("install", help="install missing tools via the first available package manager")
    p_ins.add_argument("--dry-run", action="store_true", help="print commands without executing")
    p_ins.add_argument("tools", nargs="*", help="optional subset of tool names (default: all missing)")
    args = ap.parse_args(argv)
    all_tools = load()
    picked = select(all_tools, args.tools)
    if args.action == "check":
        return cmd_check(picked, args.strict)
    return cmd_install(picked, args.dry_run)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
