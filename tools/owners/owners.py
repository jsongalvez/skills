#!/usr/bin/env python3
"""Block a commit that restates a shared topic's rule outside its owner skill.

Recorded miss (~/Work/tries/decompose-own/report.md G3): ce11147 added to environment-inventory
"ask the user before adding it" and ae60e57 added to eliminate-the-class "ask first when it costs
money or touches shared state"; both contradicted the one ask list in principles and grants G07
until 60d427e pointed them to it.

Topics, owners and trigger regexes live in own/principles/references/owners.tsv (one home).
An added line in own/*/SKILL.md or own/*/references/* outside own/<owner>/ that matches a trigger
is refused unless the same line names the owner skill. Frontmatter lines (name:, description:)
are exempt: they say when a skill fires. Ratchet: only lines a commit adds.

  owners.py               staged changes (pre-commit; exit 1 blocks)
  owners.py --commit REV  replay REV against REV^
  owners.py --all [REV]   every line of the tree at REV (default: index), as if all were new
  owners.py --history     replay every commit on HEAD; one row per blocked line

Every mode first checks each row's pointer: own/<owner>/SKILL.md exists (at the index, or REV)
and every "quoted" phrase of the row's owner-line column occurs in it verbatim. A stale pointer
blocks, since a refused agent is sent to that phrase (recorded miss: decompose map 61f7597, G-F1).
"""
from __future__ import annotations

import fnmatch
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "refcheck"))
from refcheck import Repo, added_lines  # noqa: E402

TOPICS = "own/principles/references/owners.tsv"
SCOPE = re.compile(r"own/([^/]+)/(SKILL\.md|references/[^/]+)$")
FRONT = re.compile(r"^(name|description):")


def load(path: str) -> tuple[list[tuple[str, str, str, re.Pattern]], list[str]]:
    rows, exempt = [], []
    for line in open(path, encoding="utf-8"):
        if line.strip() and not line.startswith("#"):
            cols = line.rstrip("\n").split("\t")
            if cols[0] == "exempt":
                exempt.append(cols[1])
            else:
                topic, owner, where, trig = cols
                rows.append((topic, owner, where, re.compile(trig, re.I)))
    return rows, exempt


QUOTED = re.compile(r'"([^"]+)"')


def stale_pointers(spec, read) -> list[str]:
    """Rows whose owner skill is missing or whose quoted owner line no longer occurs in it."""
    out = []
    for topic, owner, where, _ in spec[0]:
        path = f"own/{owner}/SKILL.md"
        text = read(path)
        quotes = QUOTED.findall(where)
        if not text:
            out.append(f"  {TOPICS}: topic '{topic}': owner file {path} is missing")
        elif not quotes:
            out.append(f"  {TOPICS}: topic '{topic}': owner line {where!r} quotes no phrase to find in {path}")
        else:
            out += [f"  {TOPICS}: topic '{topic}': \"{q}\" not found in {path}" for q in quotes if q not in text]
    return out


def check(lines: dict[str, list[tuple[int, str]]], spec) -> list[str]:
    topics, exempt = spec
    out = []
    for f, rows in sorted(lines.items()):
        m = SCOPE.match(f)
        if not m or any(fnmatch.fnmatch(f, g) for g in exempt):
            continue
        home = m.group(1)
        for n, line in rows:
            if FRONT.match(line):
                continue
            for topic, owner, where, trig in topics:
                hit = trig.search(line)
                if hit and home != owner and not re.search(rf"(?<![\w/-]){re.escape(owner)}(?![\w/-])", line):
                    out.append(f"  {f}:{n}: topic '{topic}' (\"{hit.group(0)}\") without its owner `{owner}` ({where})")
    return out


def main(argv: list[str]) -> int:
    root = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
    topics = load(os.path.join(root, TOPICS))
    if "--history" not in argv:
        at = (argv[argv.index("--all") + 1:] or [None])[0] if "--all" in argv else (
            argv[argv.index("--commit") + 1] if "--commit" in argv else None)
        stale = stale_pointers(topics, Repo(root, at).show)
        if stale:
            print("owners: stale owner pointers:\n" + "\n".join(stale), file=sys.stderr)
            print(f"owners: update the quoted owner line in {TOPICS} to text its owner SKILL.md has now", file=sys.stderr)
            return 1
    if "--history" in argv:
        revs = subprocess.run(["git", "-C", root, "rev-list", "--reverse", "--no-merges", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.split()
        total = 0
        for rev in revs:
            hits = check(added_lines(Repo(root, rev), rev), topics)
            total += len(hits)
            for h in hits:
                print(f"{rev[:7]} {h.strip()}")
        print(f"owners: {total} blocked line(s) over {len(revs)} commits", file=sys.stderr)
        return 0
    if "--all" in argv:
        rest = argv[argv.index("--all") + 1:]
        repo = Repo(root, rest[0] if rest else None)
        lines = {f: list(enumerate(repo.show(f).splitlines(), 1)) for f in repo.files() if SCOPE.match(f)}
    else:
        rev = argv[argv.index("--commit") + 1] if "--commit" in argv else None
        lines = added_lines(Repo(root, rev), rev)
    hits = check(lines, topics)
    if hits:
        print("owners: lines restate a shared topic outside its owner skill:\n" + "\n".join(hits), file=sys.stderr)
        print(f"owners: point to the owner's line instead of restating it, and name the owner on the line"
              f" (topics and owners: {TOPICS})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
