#!/usr/bin/env python3
"""Warn when the decompose map of own/ is stale, and list GO designs that never landed.

Why (~/Work/tries/decompose-own/report.md): that report maps shared primitives and gaps across
own/*/SKILL.md by file:line; once the skills move on, its map and line numbers lie. It also found
GO designs nobody built (H2 O3, H3, H8), seen only because someone read every run file.

  stale  words changed (git word diff, added + removed) in own/*/SKILL.md between the report's
         `Covered: skills <sha>` header and HEAD exceed THRESHOLD, or an own/ skill was added or
         removed since. THRESHOLD 1000: the strongest-layer + orient extractions that made the lead
         ask for a decompose (b1f5412^..703d9b0) changed 1,358 words; the report's own seven fixes
         (703d9b0..8f9f06c) changed 291 and must not trip it.
  go     each option line in ~/Work/tries/*/pathfinder.md marked GO ("- X ...: GO", "### X ...: GO",
         or an indented verdict under "- **X ..."), unless a line of the same file naming X (or X's
         own line) holds, within 4 words of X, a commit sha found in a ~/Work repo or a closing word,
         or names X under a heading that records a build ("Edit applied (..., e98968b)"). Closing word (landed, parked, dropped, deferred, killed, not built). 8-hex ids are
         OptChat sessions, not commits.

Read-only, no network, stdlib; well under 1s.

  drift.py        full report
  drift.py line   one status token, empty when nothing is due (plan_line.py `checks_show`)
"""
from __future__ import annotations

import glob
import os
import re
import subprocess
import sys

SKILLS = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
WORK = os.path.expanduser("~/Work")
REPORT = os.path.join(WORK, "tries", "decompose-own", "report.md")
THRESHOLD = 1000
COVERED = re.compile(r"^Covered: skills ([0-9a-f]{7,40})\b", re.M)
HEX = re.compile(r"(?<![\w/.-])([0-9a-f]{7,40})(?![\w/-])")
CLOSED = re.compile(r"\b(landed|parked|dropped|deferred|killed|not built|held|absorbed)\b", re.I)
ITEM = re.compile(r"^\s*-\s+\**([A-Z][a-z]?\d*)\b(?![-'’])")
HEAD = re.compile(r"^#{2,4}\s+([A-Z][a-z]?\d*)\b")
GO = re.compile(r"\bGO\b")
BUILT = re.compile(r"\b(applied|build|built|landed|commits?|shipped)\b", re.I)  # a heading that records the build


def git(*a: str, data: str | None = None) -> str:
    return subprocess.run(["git", "-C", SKILLS, *a], input=data, capture_output=True, text=True, timeout=5).stdout


def stale() -> tuple[str | None, int, list[str]]:
    """(covered sha, words changed, skills added/removed) or (None, 0, []) with no header."""
    try:
        m = COVERED.search(open(REPORT, encoding="utf-8").read())
    except OSError:
        return None, 0, []
    if not m:
        return None, 0, []
    sha = m.group(1)
    diff = git("diff", "--word-diff=porcelain", sha, "HEAD", "--", "own/*/SKILL.md")
    n = sum(len(l[1:].split()) for l in diff.splitlines()
            if l[:1] in "+-" and not l.startswith(("+++ ", "--- ")))
    then = {p.split("/")[1] for p in git("ls-tree", "-r", "--name-only", sha, "own").split() if p.endswith("/SKILL.md")}
    now = {p.split("/")[1] for p in git("ls-tree", "-r", "--name-only", "HEAD", "own").split() if p.endswith("/SKILL.md")}
    return sha, n, [f"+{s}" for s in sorted(now - then)] + [f"-{s}" for s in sorted(then - now)]


def commits(shas: set[str]) -> set[str]:
    """The shas that are commits in some ~/Work repo."""
    repos = [d for d in glob.glob(os.path.join(WORK, "*")) if os.path.isdir(os.path.join(d, ".git"))]
    found: set[str] = set()
    for r in repos:
        left = sorted(shas - found)
        if not left:
            break
        out = subprocess.run(["git", "-C", r, "cat-file", "--batch-check"], input="".join(f"{s}^{{commit}}\n" for s in left),
                             capture_output=True, text=True, timeout=5).stdout.splitlines()
        found |= {s for s, o in zip(left, out) if not o.endswith("missing") and " commit " in o + " "}
    return found


def unlanded() -> list[str]:
    files = sorted(glob.glob(os.path.join(WORK, "tries", "*", "pathfinder.md")))
    texts = {f: open(f, encoding="utf-8", errors="replace").read().splitlines() for f in files}
    shas = {h for t in texts.values() for l in t for h in HEX.findall(l) if re.search(r"\d", h) and re.search(r"[a-f]", h) and len(h) != 8}  # 8 hex: an OptChat session id
    real = commits(shas)
    out = []
    for f, lines in texts.items():
        heading, item, rows = "", None, []  # rows: (line no, line, section heading)
        for n, l in enumerate(lines, 1):
            if l.startswith("#"):
                heading = l
            m = ITEM.match(l) if not l.startswith((" ", "\t")) else None
            if m or HEAD.match(l):
                item = (m or HEAD.match(l)).group(1)
            rows.append((n, l, heading, item))
        for n, l, _, item in rows:
            if not GO.search(l) or not item or CLOSED.search(l):
                continue
            if re.match(r"^\s+-", l) is None and ITEM.match(l) is None and HEAD.match(l) is None:
                continue
            esc = re.escape(item)
            near = lambda pat: re.compile(rf"(?<![\w-]){esc}(?![\w-])\W+(?:[\w&.-]+\W+){{0,3}}?{pat}|{pat}\W+(?:[\w&.-]+\W+){{0,3}}?{esc}(?![\w-])", re.I)
            closed, sha = near(CLOSED.pattern), near(HEX.pattern)
            done = False
            for _, l2, h2, _ in rows:
                if closed.search(l2) or any(m.group(0) and set(HEX.findall(m.group(0))) & real for m in sha.finditer(l2)) \
                        or (re.search(rf"(?<![\w-]){esc}(?![\w-])", l2) and BUILT.search(h2) and set(HEX.findall(h2)) & real):
                    done = True
                    break
            if not done:
                out.append(f"{os.path.relpath(f, WORK)}:{n} {item}: {l.strip()[:110]}")
    return out


def main(argv: list[str]) -> int:
    try:
        sha, n, moved = stale()
        go = unlanded()
    except Exception as e:  # a status token must not break the line it sits in
        print(f"drift unread ({type(e).__name__})")
        return 0
    if argv[:1] == ["line"]:
        toks = []
        if sha is None:
            toks.append("decompose unread (no 'Covered: skills <sha>' in report)")
        elif n > THRESHOLD or moved:
            toks.append(f"decompose stale: {n} words changed since {sha[:7]}" + (f", skills {' '.join(moved)}" if moved else ""))
        if go:
            toks.append(f"{len(go)} GO designs unlanded")
        if toks:
            print("; ".join(toks) + " (python3 ~/Work/skills/tools/drift/drift.py)")
        return 0
    print(f"decompose: covered skills {sha or '(no header)'}; {n} words changed in own/*/SKILL.md since"
          f" (threshold {THRESHOLD}); skills added/removed: {' '.join(moved) or 'none'}")
    print(f"GO designs with no landed commit or closing word ({len(go)}):")
    for g in go:
        print("  " + g)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
