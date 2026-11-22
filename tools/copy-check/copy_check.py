#!/usr/bin/env python3
"""Warn when a commit writes the same words in a second tracked file (single-source: one home).

Recorded miss: 09124b4 wrote the cap cut order in both .githooks/commit-msg and
own/pathfinder/references/sources.md; it drifted until 19b4ba1 replaced one copy with a pointer.

A copy is a run of N=6 words (lowercased, punctuation dropped) that a staged file gains and
another tracked file already holds or gains in the same commit. It is a ratchet: a run two
files already shared before the commit never warns, so old overlaps (vendor copies, quotes)
stay quiet and only new copies show. The generated principles block in ~/Work/owner/machine-AGENTS.md
(between `principles:start` and `principles:end`) is a copy by design and is skipped.

It warns and never blocks: two files may rightly share a phrase; the author judges.

  copy_check.py                        staged changes vs HEAD (pre-commit runs this)
  copy_check.py --commit REV           replay a past commit: REV vs REV^
  copy_check.py --file PATH            every run PATH shares with another tracked file,
                                       old or new (where to cut duplicates first at a cap)
"""
from __future__ import annotations

import re
import subprocess
import sys

N = 6
WORD = re.compile(r"[a-z0-9][a-z0-9'_-]*")
BLOCK = re.compile(r"<!-- principles:start.*?principles:end -->", re.S)
# Recorded text (replay prompts, model answers) quotes other files by design.
SKIP_DIRS = ("evals/cases/", "evals/results/")
SKIP_SUFFIX = (".png", ".jpg", ".gif", ".pdf", ".lock", ".svg", ".ico", ".woff", ".woff2")


def git(*args: str, data: bytes | None = None) -> bytes:
    return subprocess.run(["git", *args], input=data, capture_output=True, check=True).stdout


def blobs(tree: str | None) -> dict[str, str]:
    """path -> text at a tree-ish, or in the index when tree is None."""
    if tree is None:
        rows = [line.split(b"\t", 1) for line in git("ls-files", "-s", "-z").split(b"\0") if line]
        entries = [(r[1].decode(), r[0].split()[1].decode()) for r in rows]
    else:
        rows = [line.split(b"\t", 1) for line in git("ls-tree", "-r", "-z", tree).split(b"\0") if line]
        entries = [(r[1].decode(), r[0].split()[2].decode()) for r in rows if r[0].split()[1] == b"blob"]
    entries = [(p, s) for p, s in entries if not p.lower().endswith(SKIP_SUFFIX) and not p.startswith(SKIP_DIRS)]
    out: dict[str, str] = {}
    raw = git("cat-file", "--batch", data="".join(f"{s}\n" for _, s in entries).encode())
    pos = 0
    for path, _ in entries:
        header_end = raw.index(b"\n", pos)
        size = int(raw[pos:header_end].split()[2])
        body = raw[header_end + 1:header_end + 1 + size]
        pos = header_end + 1 + size + 1
        if b"\0" in body[:8000]:
            continue
        text = body.decode("utf-8", "replace")
        out[path] = BLOCK.sub(" ", text) if BLOCK.search(text) else text
    return out


def words(text: str) -> list[str]:
    return WORD.findall(text.lower())


def grams(ws: list[str]) -> set[tuple[str, ...]]:
    return {tuple(ws[i:i + N]) for i in range(len(ws) - N + 1)}


def runs(ws: list[str], hit: set[tuple[str, ...]]) -> list[str]:
    """Merge overlapping shared grams into the phrases a reader can find."""
    out, i = [], 0
    while i <= len(ws) - N:
        if tuple(ws[i:i + N]) in hit:
            j = i
            while j + 1 <= len(ws) - N and tuple(ws[j + 1:j + 1 + N]) in hit:
                j += 1
            out.append(" ".join(ws[i:j + N]))
            i = j + N
        else:
            i += 1
    return out


def report(new: dict[str, str], old: dict[str, str], changed: list[str], ratchet: bool) -> int:
    index = {p: grams(words(t)) for p, t in new.items()}
    pairs: dict[tuple[str, str], set] = {}
    for f in changed:
        if f not in index:
            continue
        gained = index[f] - (grams(words(old[f])) if ratchet and f in old else set())
        if not gained:
            continue
        for g, gg in index.items():
            if g == f:
                continue
            shared = gained & gg
            if shared:
                key = tuple(sorted((f, g)))
                pairs.setdefault(key, set()).update(shared)
    for (a, b), shared in sorted(pairs.items(), key=lambda kv: -len(kv[1])):
        phrases = runs(words(new[a]), shared)
        print(f"copy-check: {a} and {b} share {len(phrases)} run(s) of {N}+ words:", file=sys.stderr)
        for p in phrases[:3]:
            print(f"    \"{p[:160]}\"", file=sys.stderr)
    if pairs:
        print("copy-check: warning only. If it is one fact, give it one home and point to it (single-source).",
              file=sys.stderr)
    return len(pairs)


def main(argv: list[str]) -> int:
    try:
        if "--file" in argv:
            f = argv[argv.index("--file") + 1]
            report(blobs(None), {}, [f], ratchet=False)
        elif "--commit" in argv:
            rev = argv[argv.index("--commit") + 1]
            changed = git("diff", "--name-only", "--diff-filter=AM", f"{rev}^", rev).decode().split()
            report(blobs(rev), blobs(f"{rev}^"), changed, ratchet=True)
        else:
            changed = git("diff", "--cached", "--name-only", "--diff-filter=AM").decode().split()
            if changed:
                has_head = subprocess.run(["git", "rev-parse", "-q", "--verify", "HEAD"], capture_output=True).returncode == 0
                report(blobs(None), blobs("HEAD") if has_head else {}, changed, ratchet=True)
    except Exception as e:  # a warning tool must not stop a commit; say it did not run
        print(f"copy-check: did not run ({type(e).__name__}: {e})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
