#!/usr/bin/env python3
"""Block a commit whose docs or skills point at something that is not there.

Reads the whole staged tree, so deleting a file also exposes every link to it. No exemption list.

  links        relative Markdown links resolve; outside own/, so do `paths/inside/this/repo`
  frontmatter  own/<name>/SKILL.md says name: <name>, with a description every harness can load
  router       own/principles/SKILL.md links every other skill. It is the only text agents always see:
               skills left to be found by description alone were opened in 0 of 20 runs
  portable     nothing under own/ runs a script by a path relative to this repo. Agents read skills
               from other projects, where that path does not exist
"""
import os
import posixpath
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROUTER = "own/principles/SKILL.md"
CODE = re.compile(r"`[^`]*`")
LINK = re.compile(r"\]\(([^)\s]+)\)")
REPO_PATH = re.compile(r"`([\w.-]+/[\w./-]*)`")
NAME = re.compile(r"[a-z0-9-]{1,64}")
REPO_COMMAND = re.compile(r"\b(?:python3?|bash|sh|node)\s+(?:\./)?(?:tools|scripts)/")


def check_lines(path, text, tree):
    tops = {p.split("/")[0] for p in tree if "/" in p}
    fenced = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        for target in [] if fenced else LINK.findall(CODE.sub("", line)):
            if not re.match(r"[a-z][a-z0-9+.-]*:|#", target):
                if posixpath.normpath(posixpath.join(posixpath.dirname(path), target.split("#")[0])) not in tree:
                    yield f"{path}:{n}: link to {target} does not resolve"
        if path.startswith("own/"):
            if REPO_COMMAND.search(line):
                yield f"{path}:{n}: runs a script by a repo-relative path, which fails from any other project"
        else:
            for p in REPO_PATH.findall(line):
                if p.split("/")[0] in tops and p.rstrip("/") not in tree:
                    yield f"{path}:{n}: `{p}` is not in this repo"


def check_skill(name, text, router):
    path = f"own/{name}/SKILL.md"
    front = re.match(r"---\n(.*?)\n---\n", text or "", re.S)
    if not front:
        yield f"{path}: missing, or does not start with frontmatter"
        return
    meta = dict(re.findall(r"^(\w+): *(.*?) *$", front.group(1), re.M))
    if meta.get("name") != name or not NAME.fullmatch(name):
        yield f"{path}: name must equal the folder name: lowercase letters, digits, hyphens, 64 at most"
    desc = meta.get("description", "")
    if not 0 < len(desc) <= 1024:
        yield f"{path}: description must be 1 to 1024 characters (the skill format's own limit), has {len(desc)}"
    elif desc[0] not in "\"'" and re.search(r": | #", desc):
        yield f"{path}: quote the description; an unquoted ': ' or ' #' is invalid YAML and hides the skill"
    if path != ROUTER and f"](../{name}/SKILL.md)" not in router:
        yield f"{path}: not linked from {ROUTER}, so agents will not find it"


def check(files):
    tree = set(files)
    for f in files:
        while f:
            f = posixpath.dirname(f)
            tree.add(f)
    out = []
    for path, text in files.items():
        if path.endswith(".md"):
            out += check_lines(path, text, tree)
    for name in sorted({p.split("/")[1] for p in files if re.match(r"own/[^/]+/", p)}):
        out += check_skill(name, files.get(f"own/{name}/SKILL.md"), files.get(ROUTER, ""))
    return out


def staged(root):
    def git(*args):
        r = subprocess.run(["git", "-C", root, *args], capture_output=True, check=True)
        return r.stdout.decode("utf-8", "replace")
    return {p: git("show", f":{p}") if p.endswith(".md") else "" for p in git("ls-files", "-z").split("\0") if p}


if __name__ == "__main__":
    found = check(staged(ROOT))
    if found:
        print("refcheck:\n  " + "\n  ".join(found), file=sys.stderr)
    sys.exit(1 if found else 0)
