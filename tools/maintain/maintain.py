#!/usr/bin/env python3
"""Portable CLI for the skills maintainability toolkit (`skills-maintain`).

Installed into `~/.local/bin/skills-maintain` by `./install.sh` (or run directly
via `python3 <skills>/tools/maintain/maintain.py`). Works on any git repo with
zero personal paths or repo-specific assumptions.

Subcommands:
  guard          Run guard_diff.py (block silent safeguard weakening)
  ratchet        Run ratchet.py (enforce `.maintain-ratchet.json` if present)
  rework         Run rework.py (attribute git rework & Bypass/Cuts commits)
  install-hooks  Wire portable `skills-maintain` hook blocks into a target repo's `.githooks/`
"""
from __future__ import annotations

import argparse
import os
import stat
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import guard_diff  # noqa: E402
import ratchet  # noqa: E402
import rework  # noqa: E402

MARKER_START = "# skills-maintain:start"
MARKER_END = "# skills-maintain:end"

PRE_COMMIT_BLOCK = f"""{MARKER_START}
if command -v skills-maintain >/dev/null 2>&1; then
  skills-maintain ratchet
fi
{MARKER_END}"""

COMMIT_MSG_BLOCK = f"""{MARKER_START}
if command -v skills-maintain >/dev/null 2>&1; then
  skills-maintain guard --msg-file "$1"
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


def cmd_install_hooks(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="skills-maintain install-hooks")
    ap.add_argument("target", nargs="?", default=".", help="target git repo (default: current directory)")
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
    hooks_dir = os.path.join(root, cur_hooks) if cur_hooks else os.path.join(root, ".githooks")

    pre = upsert_hook(os.path.join(hooks_dir, "pre-commit"), PRE_COMMIT_BLOCK, args.dry_run)
    msg = upsert_hook(os.path.join(hooks_dir, "commit-msg"), COMMIT_MSG_BLOCK, args.dry_run)

    hooks_cfg = f"kept ({cur_hooks})" if cur_hooks else "set core.hooksPath=.githooks"
    if not cur_hooks and not args.dry_run:
        subprocess.run(["git", "-C", root, "config", "core.hooksPath", ".githooks"], check=True)

    prefix = "[dry-run] " if args.dry_run else ""
    print(f"{prefix}{root}: pre-commit {pre}, commit-msg {msg} ({hooks_cfg})")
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
    if cmd == "rework":
        return rework.main(rest)
    if cmd == "install-hooks":
        return cmd_install_hooks(rest)
    print(f"skills-maintain: unknown subcommand {cmd!r} (use guard, ratchet, rework, install-hooks)", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
