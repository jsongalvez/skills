#!/usr/bin/env python3
"""Block a commit whose docs or skills point at something that is not there.

Reads the whole staged tree, so deleting a file (or an entire top-level folder) exposes every link to it.
No exemption list.

  links        relative Markdown links resolve; repo-relative `paths/...` resolve (including deleted roots)
  frontmatter  own/<name>/SKILL.md says name: <name>, with a description (<=1024 chars) every harness can load
  router       own/principles/SKILL.md links every other skill outside comments and code fences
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
REPO_PATH = re.compile(r"`((?:\.\./|[\w.-]+/)[\w./-]*)`")
PLACEHOLDER = re.compile(r"[*<>{}$|\\]|(^|/)[A-Z](/|$)")
NAME = re.compile(r"[a-z0-9-]{1,64}")
REPO_COMMAND = re.compile(
    r"(?:\b(?:python3?|bash|sh|node|uv\s+run)\s+(?:\./)?(?:tools|scripts|hooks|own/[\w-]+/scripts)/"
    r"|\b(?:bash|sh)\s+(?:\./)?install\.sh\b|\./install\.sh\b)"
)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)


def parse_frontmatter(text):
    """Parse flat YAML frontmatter scalars, including folded/literal multi-line blocks (`>` / `|`)."""
    front = re.match(r"---\n(.*?)\n---\n", text or "", re.S)
    if not front:
        return None
    meta = {}
    lines = front.group(1).splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^(\w+):(?:\s*(.*))?$", lines[i])
        if not m:
            i += 1
            continue
        key = m.group(1)
        raw = (m.group(2) or "").rstrip()
        if raw in (">", ">-", ">+", "|", "|-", "|+") or raw == "":
            block = []
            j = i + 1
            while j < len(lines) and (lines[j].startswith((" ", "\t")) or not lines[j].strip()):
                block.append(lines[j].strip())
                j += 1
            val = " ".join(s for s in block if s)
            meta[key] = (raw or "block", val)
            i = j
        else:
            cont = [raw]
            j = i + 1
            while j < len(lines) and lines[j].startswith((" ", "\t")):
                cont.append(lines[j].strip())
                j += 1
            full = " ".join(cont)
            meta[key] = (full, full)
            i = j
    return meta


def strip_fences_and_comments(text):
    out = []
    fenced = False
    for line in HTML_COMMENT.sub("", text).splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if not fenced:
            out.append(line)
    return "\n".join(out)


def check_lines(path, text, tree, check_tops, removed_exact):
    fenced = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if path.startswith("own/") and REPO_COMMAND.search(line):
            yield f"{path}:{n}: runs a script by a repo-relative path, which fails from any other project"
        if fenced:
            continue
        for target in LINK.findall(CODE.sub("", line)):
            if not re.match(r"[a-z][a-z0-9+.-]*:|#", target):
                if posixpath.normpath(posixpath.join(posixpath.dirname(path), target.split("#")[0])) not in tree:
                    yield f"{path}:{n}: link to {target} does not resolve"
        if path.startswith("own/"):
            for p in REPO_PATH.findall(line):
                if PLACEHOLDER.search(p):
                    continue
                if p.startswith(("references/", "../")):
                    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), p.rstrip("/")))
                    if resolved not in tree:
                        yield f"{path}:{n}: `{p}` is not in this repo"
                elif p.startswith("own/") and p.rstrip("/") not in tree:
                    yield f"{path}:{n}: `{p}` is not in this repo"
        else:
            for p in REPO_PATH.findall(line):
                if PLACEHOLDER.search(p):
                    continue
                if p.split("/")[0] in check_tops and p.rstrip("/") not in tree:
                    yield f"{path}:{n}: `{p}` is not in this repo"
        for needle, pat in removed_exact:
            if needle in line and pat.search(line):
                yield f"{path}:{n}: names removed path `{needle}`"


def check_skill(name, text, clean_router):
    path = f"own/{name}/SKILL.md"
    meta = parse_frontmatter(text)
    if meta is None:
        yield f"{path}: missing, or does not start with frontmatter"
        return
    name_val = meta.get("name", ("", ""))[1].strip("\"'")
    if name_val != name or not NAME.fullmatch(name):
        yield f"{path}: name must equal the folder name: lowercase letters, digits, hyphens, 64 at most"
    raw_desc, desc_val = meta.get("description", ("", ""))
    is_block = raw_desc in (">", ">-", ">+", "|", "|-", "|+", "block")
    unquoted = desc_val[1:-1] if len(desc_val) >= 2 and desc_val[0] == desc_val[-1] and desc_val[0] in "\"'" else desc_val
    if not 0 < len(unquoted) <= 1024:
        yield f"{path}: description must be 1 to 1024 characters (the skill format's own limit), has {len(unquoted)}"
    elif not is_block and desc_val and desc_val[0] not in "\"'" and re.search(r": | #", desc_val):
        yield f"{path}: quote the description; an unquoted ': ' or ' #' is invalid YAML and hides the skill"
    if path != ROUTER and f"](../{name}/SKILL.md)" not in clean_router:
        yield f"{path}: not linked from {ROUTER}, so agents will not find it"


def check(files, removed=()):
    tree = set(files)
    for f in files:
        while f:
            f = posixpath.dirname(f)
            tree.add(f)
    tops = {p.split("/")[0] for p in tree if "/" in p}
    dead_tops = {r.split("/")[0] for r in removed if "/" in r} - tops
    check_tops = tops | dead_tops
    removed_exact = [
        (r, re.compile(rf"(?<![\w/.~-]){re.escape(r)}(?![\w/-])"))
        for r in sorted(set(removed))
        if r not in tree
    ]
    out = []
    for path, text in files.items():
        if path.endswith(".md"):
            out += check_lines(path, text, tree, check_tops, removed_exact)
    clean_router = strip_fences_and_comments(files.get(ROUTER, ""))
    for name in sorted({p.split("/")[1] for p in files if re.match(r"own/[^/]+/", p)}):
        out += check_skill(name, files.get(f"own/{name}/SKILL.md"), clean_router)
    return out


def staged(root):
    """Read staged tracked paths and .md contents in two git calls."""
    raw = subprocess.run(["git", "-C", root, "ls-files", "-s", "-z"], capture_output=True, check=True).stdout
    files = {}
    md_entries = []
    for rec in raw.split(b"\0"):
        if not rec:
            continue
        meta, path_b = rec.split(b"\t", 1)
        parts = meta.decode("ascii").split()
        if len(parts) < 2 or parts[0] == "160000":
            continue
        path = path_b.decode("utf-8", "replace")
        if path.endswith(".md"):
            md_entries.append((parts[1], path))
        else:
            files[path] = ""
    if md_entries:
        req = "".join(f"{oid}\n" for oid, _ in md_entries).encode("ascii")
        out = subprocess.run(["git", "-C", root, "cat-file", "--batch"], input=req, capture_output=True, check=True).stdout
        pos = 0
        for _, path in md_entries:
            nl = out.index(b"\n", pos)
            header = out[pos:nl].decode("ascii").split()
            pos = nl + 1
            if len(header) >= 3 and header[1] != "missing":
                size = int(header[2])
                files[path] = out[pos:pos + size].decode("utf-8", "replace")
                pos += size + 1
            else:
                files[path] = ""
    return files


def staged_removed(root):
    """Paths deleted or renamed away in the staged index compared to HEAD."""
    r = subprocess.run(
        ["git", "-C", root, "diff", "--cached", "--name-status", "--find-renames"],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        return []
    gone = []
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0][:1] in ("D", "R"):
            gone.append(parts[1])
    return gone


if __name__ == "__main__":
    found = check(staged(ROOT), staged_removed(ROOT))
    if found:
        print("refcheck:\n  " + "\n  ".join(found), file=sys.stderr)
    sys.exit(1 if found else 0)
