#!/usr/bin/env python3
"""Portable CLI for the skills maintainability toolkit (`skills-maintain`).

Installed into `~/.local/bin/skills-maintain` by `./install.sh` (or run directly
via `python3 <skills>/tools/maintain/maintain.py`). Works on any git repo with
zero personal paths or repo-specific assumptions.

Subcommands:
  guard             Run guard_diff.py (block silent safeguard weakening, skips, suppressions, criterion edits)
  ratchet           Run ratchet.py (enforce `.maintain-ratchet.json` with Target/Baseline/Live & `--compact`)
  graph             Run deps_graph.py (dependency matrix, SCC cycles, tear edges, layer rules)
  compare           Run compare.py (G02-safe `/tmp` `--shared` clone interleaved A/B benchmark)
  loose-ends        Run loose_ends.py (dirty tree, unpushed commits, stashes, active workers, scratch)
  experiment-check  Run experiment_check.py (closed-verdict experiment schema validator)
  verify-report     Run verify_report.py (numeric fact-checker against underlying JSONL artifacts)
  verify-paths      Run verify_registry.py (path-scoped owner_files -> spec/e2e_cmd verification)
  rework            Run rework.py (attribute git rework & Bypass/Cuts commits)
  install-hooks     Wire portable `skills-maintain` hook blocks into a target repo's hooks
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import compare  # noqa: E402
import deps_graph  # noqa: E402
import experiment_check  # noqa: E402
import guard_diff  # noqa: E402
import loose_ends  # noqa: E402
import ratchet  # noqa: E402
import rework  # noqa: E402
import verify_registry  # noqa: E402
import verify_report  # noqa: E402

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


def find_cli() -> str:
    """What the hook blocks dispatch to; empty when they would skip silently."""
    for cand in (shutil.which("skills-maintain"), os.path.expanduser("~/.local/bin/skills-maintain")):
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return ""


def seed_ratchet_config(root: str, tracked: bool, dry_run: bool) -> str:
    existing = ratchet.resolve_config_path(root)
    if existing:
        kind = "tracked" if os.path.basename(existing) == ".maintain-ratchet.json" else "local (.git/)"
        return f"kept existing ({kind})"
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
    cfg_path = os.path.join(root, ".maintain-ratchet.json") if tracked else ratchet.local_config_path(root)
    if not dry_run:
        with open(cfg_path, "w", encoding="utf-8") as fh:
            json.dump({"metrics": metrics}, fh, indent=2)
            fh.write("\n")
    summary = ", ".join(f"{r['name']}={r['cycle_edges']}" for r in roots)
    where = ".maintain-ratchet.json" if tracked else ".git/skills-maintain-ratchet.json"
    return f"created {where} ({summary})"


def cmd_install_hooks(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="skills-maintain install-hooks")
    ap.add_argument("target", nargs="?", default=".", help="target git repo (default: current directory)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument(
        "--local",
        action="store_true",
        help="install inside .git/hooks and .git/skills-maintain-ratchet.json (default; zero repo files)",
    )
    mode.add_argument(
        "--tracked",
        action="store_true",
        help="install tracked .githooks/ (core.hooksPath) and .maintain-ratchet.json for owned repos",
    )
    ap.add_argument("--no-ratchet", action="store_true", help="do not auto-seed a ratchet config if absent")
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
    gdir = ratchet.git_dir(root)
    tracked_dir = os.path.join(root, ".githooks")

    if args.local:
        hooks_dir = os.path.join(gdir, "hooks")
        hooks_cfg = "local .git/hooks"
        set_path = False
        use_tracked_ratchet = False
    elif args.tracked:
        hooks_dir = tracked_dir
        hooks_cfg = "set core.hooksPath=.githooks" if cur_hooks != ".githooks" else "kept (.githooks)"
        set_path = cur_hooks != ".githooks"
        use_tracked_ratchet = True
    elif cur_hooks:
        hooks_dir = cur_hooks if os.path.isabs(cur_hooks) else os.path.join(root, cur_hooks)
        hooks_cfg = f"kept ({cur_hooks})"
        set_path = False
        use_tracked_ratchet = True
    elif os.path.isdir(tracked_dir):
        hooks_dir = tracked_dir
        hooks_cfg = "set core.hooksPath=.githooks"
        set_path = True
        use_tracked_ratchet = True
    else:
        hooks_dir = os.path.join(gdir, "hooks")
        hooks_cfg = "local .git/hooks (zero repo files)"
        set_path = False
        use_tracked_ratchet = False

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
            elif not os.access(hp, os.X_OK):
                missing.append(f"{hook_name} (not executable: git skips it)")
            elif MARKER_START in txt and direct_ref not in txt and not find_cli():
                missing.append(f"{hook_name} (skills-maintain not on PATH or ~/.local/bin: the block skips)")
        if not args.no_ratchet and not ratchet.resolve_config_path(root):
            if deps_graph.discover_source_roots(ratchet.TreeReader(root, staged=False)):
                missing.append("cycle ratchet")
        if missing:
            print(
                f"skills-maintain: setup INCOMPLETE in {root}: missing {', '.join(missing)} — "
                "run `skills-maintain install-hooks` (local-only in .git/ by default; `--tracked` for owned repos)"
            )
            return 1
        print(
            f"skills-maintain: setup present in {root} (hooks {hooks_dir}); setup only, "
            "no refused commit observed by this check"
        )
        return 0

    pre = upsert_hook(os.path.join(hooks_dir, "pre-commit"), PRE_COMMIT_BLOCK, args.dry_run)
    msg = upsert_hook(os.path.join(hooks_dir, "commit-msg"), COMMIT_MSG_BLOCK, args.dry_run)
    ratchet_status = (
        "skipped (--no-ratchet)" if args.no_ratchet else seed_ratchet_config(root, use_tracked_ratchet, args.dry_run)
    )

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
    if cmd == "compare":
        return compare.main(rest)
    if cmd == "loose-ends":
        return loose_ends.main(rest)
    if cmd == "experiment-check":
        return experiment_check.main(rest)
    if cmd == "verify-report":
        return verify_report.main(rest)
    if cmd == "verify-paths":
        return verify_registry.main(rest)
    if cmd == "rework":
        return rework.main(rest)
    if cmd == "install-hooks":
        return cmd_install_hooks(rest)
    print(
        f"skills-maintain: unknown subcommand {cmd!r} "
        "(use guard, ratchet, graph, compare, loose-ends, experiment-check, verify-report, verify-paths, rework, install-hooks)",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
