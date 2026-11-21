#!/usr/bin/env python3
"""Derive hand-kept skill lists from own/*/SKILL.md, so no copy can drift.

Recorded miss: b1f5412 added own/strongest-layer but README's own/ list still lacked it
until c8388e0 (~/Work/tries/skills-staleness/pathfinder.md, miss 2). The list is now
derived from the skills git tracks; the hand copy is gone as a thing anyone keeps.

  derive.py readme              pre-commit: README's own/ line must match the staged
                                own/*/SKILL.md; if not, rewrite README.md, exit 1 (stage it)
  derive.py readme --rev REV    replay: does README at REV match own/ at REV? (exit 1 if not)
  derive.py manifests           pre-commit: Claude/Codex plugin manifests must match staged
                                own/*/SKILL.md; if not, rewrite them, exit 1 (stage them)
  derive.py manifests --write   write derived plugin manifests from working/staged own/
  derive.py pi-settings FILE    install.sh: the own/ entries of FILE's "skills" list become
                                exactly the tracked own skills (others kept, order kept)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                      check=True, cwd=os.path.dirname(os.path.abspath(__file__))).stdout.strip()
LINE = re.compile(r"^- `own/` — skills I wrote: .*$", re.M)


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, check=True).stdout


def own_skills(rev: str | None) -> list[str]:
    """Names of own skills (directory names) in the index, or at REV."""
    files = git("ls-tree", "-r", "--name-only", rev, "own/") if rev else git("ls-files", "own/")
    return sorted({p.split("/")[1] for p in files.split() if re.fullmatch(r"own/[^/]+/SKILL\.md", p)})


def readme_line(names: list[str]) -> str:
    return "- `own/` — skills I wrote: " + ", ".join(names) + "."


def manifest_blobs(names: list[str]) -> dict[str, str]:
    """Derived Claude Code and Codex plugin/marketplace manifests from own/*/SKILL.md."""
    desc = f"Portable personal agent skills ({len(names)} skills: {', '.join(names)})."
    hook_desc = "Optional SessionStart boundary reminder for the skills principles router."
    files = {
        ".claude-plugin/plugin.json": {
            "name": "skills",
            "version": "0.1.0",
            "description": desc,
            "author": {"name": "jsongalvez"},
            "skills": "./own",
        },
        ".claude-plugin/marketplace.json": {
            "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
            "name": "jsongalvez-skills",
            "description": "Personal agent skills and optional session-boundary hook.",
            "owner": {"name": "jsongalvez"},
            "plugins": [
                {
                    "name": "skills",
                    "description": desc,
                    "source": "./",
                    "category": "productivity",
                },
                {
                    "name": "skills-session-hook",
                    "description": hook_desc,
                    "source": "./hooks/session-start",
                    "category": "productivity",
                },
            ],
        },
        ".codex-plugin/plugin.json": {
            "name": "skills",
            "version": "0.1.0",
            "description": desc,
            "author": {"name": "jsongalvez"},
            "skills": "./own/",
        },
        ".agents/plugins/marketplace.json": {
            "name": "jsongalvez-skills",
            "interface": {"displayName": "Skills"},
            "plugins": [
                {
                    "name": "skills",
                    "source": {"source": "local", "path": "./"},
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    "category": "Productivity",
                },
                {
                    "name": "skills-session-hook",
                    "source": {"source": "local", "path": "./hooks/session-start"},
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    "category": "Productivity",
                },
            ],
        },
    }
    return {k: json.dumps(v, indent=2) + "\n" for k, v in files.items()}


def manifests(rev: str | None, write_only: bool = False) -> int:
    want = manifest_blobs(own_skills(rev))
    if write_only:
        for rel, body in want.items():
            full = os.path.join(ROOT, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(body)
        print("derive: wrote " + ", ".join(sorted(want)))
        return 0
    stale = []
    for rel, body in want.items():
        r = subprocess.run(["git", "-C", ROOT, "show", f"{rev or ''}:{rel}"], capture_output=True, text=True)
        have = r.stdout if r.returncode == 0 else None
        if have != body:
            stale.append(rel)
    if not stale:
        return 0
    print(f"derive: plugin manifests stale{' at ' + rev if rev else ''}: {', '.join(stale)}", file=sys.stderr)
    if rev is None:
        for rel in stale:
            full = os.path.join(ROOT, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(want[rel])
        print("derive: rewrote " + ", ".join(stale) + "; stage them and commit again", file=sys.stderr)
    return 1


def readme(rev: str | None) -> int:
    text = git("show", f"{rev or ''}:README.md")
    want = readme_line(own_skills(rev))
    m = LINE.search(text)
    if not m:
        print("derive: README.md has no '- `own/` — skills I wrote:' line to keep current", file=sys.stderr)
        return 1
    if m.group(0) == want:
        return 0
    print(f"derive: README own/ list is stale{' at ' + rev if rev else ''}.\n  has:  {m.group(0)}\n  want: {want}",
          file=sys.stderr)
    if rev is None:
        path = os.path.join(ROOT, "README.md")
        work = open(path).read()
        if work != text:
            print("derive: README.md has unstaged edits; fix the line by hand, then stage it", file=sys.stderr)
            return 1
        open(path, "w").write(LINE.sub(lambda _: want, work, count=1))
        print("derive: rewrote README.md; run `git add README.md` and commit again", file=sys.stderr)
    return 1


def pi_settings(path: str) -> int:
    path = os.path.expanduser(path)
    if not os.path.exists(path):
        return 0
    data = json.load(open(path))
    home = os.path.expanduser("~")
    prefix = os.path.join(ROOT, "own") + "/"
    short = ("~" + prefix[len(home):]) if prefix.startswith(home + "/") else prefix
    names = own_skills("HEAD")
    old = data.get("skills", [])
    is_own = lambda e: os.path.expanduser(e).startswith(prefix)
    kept = [e for e in old if not is_own(e) or os.path.basename(e.rstrip("/")) in names]
    have = {os.path.basename(e.rstrip("/")) for e in kept if is_own(e)}
    new = kept + [short + n for n in names if n not in have]
    if new == old:
        return 0
    data["skills"] = new
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    added, gone = set(new) - set(old), set(old) - set(new)
    print(f"pi settings skills -> {path}: +{sorted(added)} -{sorted(gone)} (run /reload in pi)")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["readme"]:
        sys.exit(readme(a[2] if a[1:2] == ["--rev"] else None))
    if a[:1] == ["manifests"]:
        if a[1:2] == ["--write"]:
            sys.exit(manifests(None, write_only=True))
        sys.exit(manifests(a[2] if a[1:2] == ["--rev"] else None))
    if a[:1] == ["pi-settings"] and len(a) == 2:
        sys.exit(pi_settings(a[1]))
    print(__doc__, file=sys.stderr)
    sys.exit(2)
