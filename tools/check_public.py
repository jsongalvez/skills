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


def read_staged_texts(root=ROOT):
    """Read every staged tracked blob in two git calls instead of one fork per file."""
    raw = subprocess.run(["git", "-C", root, "ls-files", "-s", "-z"], capture_output=True, check=True).stdout
    entries = []
    for rec in raw.split(b"\0"):
        if not rec:
            continue
        meta, path_b = rec.split(b"\t", 1)
        parts = meta.decode("ascii").split()
        if len(parts) < 2 or parts[0] == "160000":
            continue
        entries.append((parts[1], path_b.decode("utf-8", "replace")))
    if not entries:
        return {}
    req = "".join(f"{oid}\n" for oid, _ in entries).encode("ascii")
    out = subprocess.run(["git", "-C", root, "cat-file", "--batch"], input=req, capture_output=True, check=True).stdout
    texts = {}
    pos = 0
    for oid, path in entries:
        nl = out.index(b"\n", pos)
        header = out[pos:nl].decode("ascii").split()
        pos = nl + 1
        if len(header) >= 3 and header[1] != "missing":
            size = int(header[2])
            body = out[pos:pos + size]
            pos += size + 1  # trailing LF after each object
            texts[path] = body.decode("utf-8", "replace")
        else:
            texts[path] = ""
    return texts


def load_patterns():
    named = os.environ.get("SKILLS_PRIVATE_TERMS")
    path = os.path.expanduser(named or "~/.config/skills/private-terms.txt")
    out = [(what, re.compile(rx, re.I)) for what, rx in SHAPES]
    if not named and not os.path.exists(path):
        print(f"check_public: no list at {path}, so only general shapes were checked, not your private names", file=sys.stderr)
        return out
    with open(path, encoding="utf-8") as fh:  # a list you named but that cannot be read must fail, not pass
        for n, line in enumerate(fh, 1):
            stripped = line.strip()
            if stripped and not stripped.startswith("#"):
                out.append((f"private-terms line {n}", re.compile(stripped, re.I)))
    return out


def find(name, text, patterns):
    """Say where, never what: this output may itself be pasted somewhere public."""
    lines = [(0, name), *enumerate(text.splitlines(), 1)]
    return [f"{name}:{n or 'file name'}: {what}" for n, line in lines for what, rx in patterns if rx.search(line)]


def read_drafts(paths):
    for path in paths:
        with open(path, encoding="utf-8", errors="replace") as draft:
            yield os.path.basename(path), draft.read()


def main(argv):
    patterns = load_patterns()
    texts = read_drafts(argv) if argv else read_staged_texts(ROOT).items()
    found = [hit for name, text in texts for hit in find(name, text, patterns)]
    if found:
        print("check_public: private text; reword it (there are no exemptions):\n  " + "\n  ".join(found), file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
