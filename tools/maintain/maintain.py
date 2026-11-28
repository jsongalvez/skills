#!/usr/bin/env python3
"""Portable CLI for the skills maintainability toolkit (`skills-maintain`).

Installed into `~/.local/bin/skills-maintain` by `./install.sh` (or run directly
via `python3 <skills>/tools/maintain/maintain.py`). Works on any git repo with
zero personal paths or repo-specific assumptions.

Subcommands:
  guard          Run guard_diff.py (block silent safeguard weakening)
  ratchet        Run ratchet.py (enforce `.maintain-ratchet.json` if present)
  graph          Run deps_graph.py (dependency matrix, SCC cycles, tear edges, layer rules)
  rework         Run rework.py (attribute git rework & Bypass/Cuts commits)
  install-hooks  Wire portable `skills-maintain` hook blocks into a target repo's `.githooks/`
"""
from __future__ import annotations

import argparse
import json
import os
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import deps_graph  # noqa: E402
import guard_diff  # noqa: E402
import ratchet  # noqa: E402
import rework  # noqa: E402

MARKER_START = "# skills-maintain:start"
MARKER_END = "# skills-maintain:end"

PRE_COMMIT_BLOCK = f"""{MARKER_START}
SM="$(command -v skills-maintain 2>/dev/null || echo "$HOME/.local/bin/skills-maintain")"
if [ -x "$SM" ]; then
  "$SM" ratchet
fi
{MARKER_END}"""

COMMIT_MSG_BLOCK = f"""{MARKER_START}
SM="$(command -v skills-maintain 2>/dev/null || echo "$HOME/.local/bin/skills-maintain")"
if [ -x "$SM" ]; then
  "$SM" guard --msg-file "$1"
fi
{MARKER_END}"""


def upsert_hook(path: str, block: str, dry_run: bool) -> str:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
        if MARKER_START in old and MARKER_END in old:
            s = old.index(MARKER_START)
            e = old.index(MARKER_END) + len(MARKER_END)
            new = old[:s] + block + old[e:]
            action = "unchanged" if new == old else "updated"
        else:
            new = old.rstrip("\n") + "\n\n" + block + "\n"
            action = "appended"
    else:
        new = "#!/usr/bin/env bash\nset -euo pipefail\n\n" + block + "\n"
        action = "created"

    if not dry_run and action != "unchanged":
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(new)
        st = os.stat(path)
        os.chmod(path, st.st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return action


def has_custom_git_hooks(root: str) -> bool:
    hooks_dir = os.path.join(root, ".git", "hooks")
    if not os.path.isdir(hooks_dir):
        return False
    return any(
        os.path.isfile(os.path.join(hooks_dir, name)) and not name.endswith(".sample")
        for name in os.listdir(hooks_dir)
    )


def seed_ratchet_config(root: str, dry_run: bool) -> str:
    cfg_path = os.path.join(root, ".maintain-ratchet.json")
    if os.path.exists(cfg_path):
        return "kept existing"
    reader = ratchet.TreeReader(root, staged=False)
    roots = deps_graph.discover_source_roots(reader)
    if not roots:
        return "skipped (no multi-module source root)"
    metrics: dict[str, dict] = {}
    for item in roots:
        spec: dict = {
            "kind": "import_cycles",
            "lang": item["lang"],
            "count_by": "edges",
            "max": item["cycle_edges"],
            "target": 0,
            "note": (
                "keep dependency graph acyclic / lower-triangular"
                if item["cycle_edges"] == 0
                else "monotonic ceiling on circular import edges; tightens on ratchet --update"
            ),
        }
        if item["subpath"]:
            spec["subpath"] = item["subpath"]
        metrics[item["name"]] = spec
    if not dry_run:
        with open(cfg_path, "w", encoding="utf-8") as fh:
            json.dump({"metrics": metrics}, fh, indent=2)
            fh.write("\n")
    summary = ", ".join(f"{r['name']}={r['cycle_edges']}" for r in roots)
    return f"created ({summary})"


def cmd_install_hooks(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="skills-maintain install-hooks")
    ap.add_argument("target", nargs="?", default=".", help="target git repo (default: current directory)")
    ap.add_argument("--local", action="store_true", help="install into .git/hooks (untracked) instead of .githooks")
    ap.add_argument("--no-ratchet", action="store_true", help="do not auto-seed .maintain-ratchet.json if absent")
    ap.add_argument("--check", action="store_true", help="read-only check: exit 0 if hooks and ratchet are wired, else 1")
    ap.add_argument("--dry-run", action="store_true", help="show what would change without writing")
    args = ap.parse_args(argv)

    root = subprocess.run(
        ["git", "-C", args.target, "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    cur_hooks = subprocess.run(
        ["git", "-C", root, "config", "--get", "core.hooksPath"],
        capture_output=True,
        text=True,
    ).stdout.strip()
    tracked_dir = os.path.join(root, ".githooks")

    if args.local:
        hooks_dir = os.path.join(root, ".git", "hooks")
        hooks_cfg = "local .git/hooks"
        set_path = False
    elif cur_hooks:
        hooks_dir = cur_hooks if os.path.isabs(cur_hooks) else os.path.join(root, cur_hooks)
        hooks_cfg = f"kept ({cur_hooks})"
        set_path = False
    elif not os.path.isdir(tracked_dir) and has_custom_git_hooks(root):
        # Do not set core.hooksPath=.githooks when custom .git/hooks/* already exist,
        # which would silently disable them (e.g. local gitleaks pre-commit).
        hooks_dir = os.path.join(root, ".git", "hooks")
        hooks_cfg = "preserved existing .git/hooks"
        set_path = False
    else:
        hooks_dir = tracked_dir
        hooks_cfg = "set core.hooksPath=.githooks"
        set_path = True

    if args.check:
        missing: list[str] = []
        for hook_name, direct_ref in (
            ("pre-commit", "tools/maintain/ratchet.py"),
            ("commit-msg", "tools/maintain/guard_diff.py"),
        ):
            hp = os.path.join(hooks_dir, hook_name)
            txt = ""
            if os.path.isfile(hp):
                with open(hp, encoding="utf-8", errors="replace") as fh:
                    txt = fh.read()
            if MARKER_START not in txt and direct_ref not in txt:
                missing.append(hook_name)
        cfg_path = os.path.join(root, ".maintain-ratchet.json")
        if not args.no_ratchet and not os.path.exists(cfg_path):
            if deps_graph.discover_source_roots(ratchet.TreeReader(root, staged=False)):
                missing.append(".maintain-ratchet.json")
        if missing:
            print(
                f"skills-maintain: missing {', '.join(missing)} in {root} — "
                "run `skills-maintain install-hooks` (or `--local` on shared repos)"
            )
            return 1
        return 0

    pre = upsert_hook(os.path.join(hooks_dir, "pre-commit"), PRE_COMMIT_BLOCK, args.dry_run)
    msg = upsert_hook(os.path.join(hooks_dir, "commit-msg"), COMMIT_MSG_BLOCK, args.dry_run)
    ratchet_status = "skipped (--no-ratchet)" if args.no_ratchet else seed_ratchet_config(root, args.dry_run)

    if set_path and not args.dry_run:
        subprocess.run(["git", "-C", root, "config", "core.hooksPath", ".githooks"], check=True)

    prefix = "[dry-run] " if args.dry_run else ""
    print(f"{prefix}{root}: pre-commit {pre}, commit-msg {msg}, ratchet {ratchet_status} ({hooks_cfg})")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    cmd, rest = args[0], args[1:]
    if cmd == "guard":
        return guard_diff.main(rest)
    if cmd == "ratchet":
        return ratchet.main(rest)
    if cmd == "graph":
        return deps_graph.main(rest)
    if cmd == "rework":
        return rework.main(rest)
    if cmd == "install-hooks":
        return cmd_install_hooks(rest)
    print(
        f"skills-maintain: unknown subcommand {cmd!r} (use guard, ratchet, graph, rework, install-hooks)",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
