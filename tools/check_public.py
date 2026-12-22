#!/usr/bin/env python3
"""Keep private details out of this public repo.

Reads the name and staged text of every tracked file, with no exemptions, and looks for:
  - shapes that leak from any machine: home directories, mounted disks, chat message ids;
  - your own private names (hosts, projects, folders): one regex per line, `#` for comments, in
    $SKILLS_PRIVATE_TERMS or ~/.config/skills/private-terms.txt. That list never belongs in the repo,
    because publishing it would leak what it protects.

  check_public.py           check what is staged (pre-commit)
  check_public.py FILE...   check these files instead, such as a pull request description
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHAPES = [
    ("a home directory", r"(?<![\w.-])/(?:home|Users)/(?!user/|you/)[\w.-]+/"),
    ("a mounted disk", r"(?<![\w.-])/mnt/[\w.-]+"),
    ("a chat message id", r"(?<!\w)i=\d{3,}\b"),
]


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, check=True).stdout.decode("utf-8", "replace")


def load_patterns():
    named = os.environ.get("SKILLS_PRIVATE_TERMS")
    path = os.path.expanduser(named or "~/.config/skills/private-terms.txt")
    out = [(what, re.compile(rx, re.I)) for what, rx in SHAPES]
    if not named and not os.path.exists(path):
        print(f"check_public: no list at {path}, so only general shapes were checked, not your private names", file=sys.stderr)
        return out
    with open(path, encoding="utf-8") as fh:  # a list you named but that cannot be read must fail, not pass
        for n, line in enumerate(fh, 1):
            if line.strip() and not line.startswith("#"):
                out.append((f"private-terms line {n}", re.compile(line.strip(), re.I)))
    return out


def find(name, text, patterns):
    """Say where, never what: this output may itself be pasted somewhere public."""
    lines = [(0, name), *enumerate(text.splitlines(), 1)]
    return [f"{name}:{n or 'file name'}: {what}" for n, line in lines for what, rx in patterns if rx.search(line)]


def main(argv):
    patterns = load_patterns()
    if argv:
        texts = {p: open(p, encoding="utf-8", errors="replace").read() for p in argv}
    else:
        texts = {p: git("show", f":{p}") for p in git("ls-files", "-z").split("\0") if p}
    found = [hit for name, text in texts.items() for hit in find(name, text, patterns)]
    if found:
        print("check_public: private text; reword it (there are no exemptions):\n  " + "\n  ".join(found), file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
