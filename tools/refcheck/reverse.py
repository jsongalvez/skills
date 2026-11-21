#!/usr/bin/env python3
"""Warn, when a commit cuts lines from own/X/SKILL.md, about other files whose line about X
may now be false. Prose claims cannot be resolved, so this lists them; it never blocks.

Recorded misses (~/Work/tries/skills-staleness/pathfinder.md): b1f5412 moved the ladder out
of eliminate-the-class while retrospective still said "`eliminate-the-class` has the ladder"
(miss 1, fixed 25582fd); d22fd9f cut "run decompose-skill" (now decompose) from pathfinder step 3 while
decompose-skill still said pathfinder runs it there (miss 3, fixed c8388e0).

A line elsewhere is listed when it names X and either
  back   X's cut lines named that line's own skill and X's added lines do not (the call is gone), or
  section  a section of X lost >= SHRINK and >= SHRINK_WORDS of its words and the line holds a word of its heading
           (retrospective's "`eliminate-the-class` has the ladder" after step 5 "... ladder" shrank), or
  words  it shares >= MIN words with X's cut lines that X's added lines do not hold.

  reverse.py               staged changes (pre-commit)
  reverse.py --commit REV  replay REV against REV^
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refcheck import Repo, diff_args  # noqa: E402

MIN = 3
SHRINK = 0.25  # b1f5412: eliminate-the-class step 5 went 472 -> 310 words (34%)
SHRINK_WORDS = 80
WORD = re.compile(r"[a-z][a-z-]{4,}")
STOP = set("""skill skills which where their there these those every before after about would should
could other first still under until while being based since using using without within across
always never often again""".split())


def words(text: str, names: frozenset = frozenset()) -> set[str]:
    """Topic words, stemmed to 7 letters; skill names are pointers, not topic."""
    return {w[:7] for w in WORD.findall(text.lower()) if w not in STOP and w not in names}


def sections(text: str) -> dict[str, str]:
    """heading line -> body up to the next heading of any level."""
    out, head = {}, None
    for line in text.splitlines():
        if re.match(r"#{2,4}\s", line):
            head = line.strip(); out[head] = ""
        elif head:
            out[head] += line + "\n"
    return out


def cut_lines(repo: Repo, rev: str | None) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """skill -> lines the commit removes from its SKILL.md, and -> lines it adds there."""
    out: dict[str, list[str]] = {}
    add: dict[str, list[str]] = {}
    cur = None
    for line in repo.git("diff", "--unified=0", *diff_args(repo, rev), "--", "own/*/SKILL.md").splitlines():
        if line.startswith("--- "):
            m = re.match(r"--- a/own/([^/]+)/SKILL\.md", line)
            cur = m.group(1) if m else None
        elif line.startswith("+++ "):
            m = re.match(r"\+\+\+ b/own/([^/]+)/SKILL\.md", line)
            cur = m.group(1) if m else cur
        elif line.startswith("-") and cur and line[1:].strip():
            out.setdefault(cur, []).append(line[1:])
        elif line.startswith("+") and cur:
            add.setdefault(cur, []).append(line[1:])
    return out, add


def main(argv: list[str]) -> int:
    root = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
    rev = argv[argv.index("--commit") + 1] if "--commit" in argv else None
    repo = Repo(root, rev)
    cuts, adds = cut_lines(repo, rev)
    if not cuts:
        return 0
    files = [f for f in repo.files() if f.endswith(".md") and not f.startswith(("vendor/", "archive/")) and "/test/" not in f]
    skills = frozenset(f.split("/")[1] for f in files if re.fullmatch(r"own/[^/]+/SKILL\.md", f))
    hits = []
    for x, removed in cuts.items():
        now = repo.show(f"own/{x}/SKILL.md")
        gone = words("\n".join(removed), skills) - words("\n".join(adds.get(x, [])))
        mention = lambda s, text: re.search(rf"(?<![\w/-]){re.escape(s)}(?![\w/-])", text)
        named = {s for s in skills if s != x and mention(s, "\n".join(removed)) and not mention(s, "\n".join(adds.get(x, [])))}
        before = Repo(root, f"{rev}^" if rev else "HEAD").show(f"own/{x}/SKILL.md")
        shrunk = set()  # heading words of sections that lost >= SHRINK of their words
        old, new = sections(before), sections(now)
        for head, body in old.items():
            was, left = len(body.split()), len(new.get(head, "").split())
            if was - left >= SHRINK_WORDS and left <= (1 - SHRINK) * was:
                shrunk |= {(w, head) for w in words(re.sub(r"^#+\s*\d*\.?", "", head))}
        name = re.compile(rf"(?<![\w/-])`?{re.escape(x)}`?(?![\w/-])")
        for f in files:
            if f.startswith(f"own/{x}/"):
                continue
            me = f.split("/")[1] if f.startswith("own/") else None
            for n, line in enumerate(repo.show(f).splitlines(), 1):
                if not name.search(line):
                    continue
                shared = sorted(words(line) & gone)
                lost = sorted({h for w, h in shrunk if w in words(line)})
                if f == f"own/{me}/SKILL.md" and me in named:
                    hits.append(f"  {f}:{n}: back: {x} no longer has the line naming `{me}`; is this still true?")
                elif lost:
                    hits.append(f"  {f}:{n}: section: names {x} and a word of its shrunk section {lost[0]!r}")
                elif len(shared) >= MIN:
                    hits.append(f"  {f}:{n}: words: names {x}; shares {', '.join(shared)} with what {x} cut")
    if hits:
        print("reverse: this commit cuts lines from own/*/SKILL.md; these lines elsewhere name the skill"
              " and may now be false (warning only):\n" + "\n".join(hits), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
