#!/usr/bin/env python3
"""Block a commit that leaves a pointer to something gone: a path, a skill or a step.

Recorded misses: a historical skill still cited a removed step pointer after a trim
(miss 3, fixed c8388e0); another repo cited a nonexistent path (miss 5, fixed 7048604). Each pointer is resolved against the tree, no model:

  path   a backtick path or markdown link on a line the commit adds (code: comment lines) resolves (file dir,
         skill dir, repo root; ~/ and / on this machine)
  gone   no tracked file still names a path or skill the commit deletes or renames
  sha    (warn only) a hex id on an added line is a commit here; one found in another ~/Work repo
         or nowhere warns unless that repo is named on the line or the one before (8 hex: session id, skipped)
  step   in own/*/SKILL.md, "`X` step N" / "`X` ... its step N": X has step N and that
         step names this skill (a back-pointer is a claim about X); a bare "step N" exists here
         (checked over all of own/ whenever an own/*/SKILL.md changes)
  reach  every own/X/SKILL.md is linked from another own/*/SKILL.md (`X`, own/X/ or ../X/), or its
         frontmatter declares `discovery: index-only` (under `metadata:`): found only by its description
         in the skill index, on purpose (same trigger as step)
  graph  directed skill references among non-router own/ skills are acyclic (no mutual loops) and each
         non-router skill links at most MAX_SKILL_FANOUT (4) other non-router skills (same trigger as reach)

Ratchet: only lines a commit adds, paths it removes and steps of skills it touches; --all
checks everything. Findings matching a row of ignore.txt are counted and printed, never hidden.

  refcheck.py              staged changes (pre-commit; exit 1 blocks)
  refcheck.py --commit REV replay REV against REV^
  refcheck.py --all [REV]  whole tree at REV (default: index)
  --root DIR               another repo (paths only; own/ steps where it has them)
"""
from __future__ import annotations

import fnmatch
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEXT = (".md", ".txt", ".ts", ".mjs", ".js", ".py", ".sh", ".json", ".toml", ".yaml", ".yml")
TICK = re.compile(r"`([^`\s]+)`")
LINK = re.compile(r"\]\(([^)\s]+)\)")
COMMENT = re.compile(r"^\s*(//|#|\*|/\*)")  # in code files only comment lines carry prose pointers
STEP_HEAD = re.compile(r"^#{2,4}\s+(\d+)\.", re.M)
STEPS = re.compile(r"\bsteps? (\d+)(?:\s*[–-]\s*(\d+))?")


class Repo:
    def __init__(self, root: str, rev: str | None):
        self.root, self.rev = root, rev  # rev None = index

    def git(self, *a: str) -> str:
        return subprocess.run(["git", "-C", self.root, *a], capture_output=True, text=True, check=True).stdout

    def files(self) -> list[str]:
        out = self.git("ls-tree", "-r", "--name-only", self.rev) if self.rev else self.git("ls-files")
        return out.splitlines()

    def show(self, path: str) -> str:
        try:
            return self.git("show", f"{self.rev or ''}:{path}")
        except (subprocess.CalledProcessError, UnicodeDecodeError):
            return ""


EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def diff_args(repo: "Repo", rev: str | None) -> list[str]:
    if not rev:
        return ["--cached"]
    has_parent = subprocess.run(["git", "-C", repo.root, "rev-parse", "-q", "--verify", f"{rev}^"], capture_output=True).returncode == 0
    return [f"{rev}^" if has_parent else EMPTY_TREE, rev]


def added_lines(repo: Repo, rev: str | None) -> dict[str, list[tuple[int, str]]]:
    out: dict[str, list[tuple[int, str]]] = {}
    cur, n = None, 0
    for line in repo.git("diff", "--unified=0", "--no-renames", *diff_args(repo, rev)).splitlines():
        if line.startswith("+++ "):
            cur = line[6:] if line.startswith("+++ b/") else None
        elif line.startswith("@@"):
            n = int(re.search(r"\+(\d+)", line).group(1))
        elif line.startswith("+") and cur:
            out.setdefault(cur, []).append((n, line[1:]))
            n += 1
    return out


def removed_paths(repo: Repo, rev: str | None) -> list[str]:
    rows = repo.git("diff", "--name-status", "--find-renames", *diff_args(repo, rev)).splitlines()
    gone = [r.split("\t")[1] for r in rows if r[:1] in "DR"]
    return gone


def path_tokens(line: str) -> list[str]:
    toks = TICK.findall(line) + LINK.findall(line)
    out = []
    for t in toks:
        t = t.rstrip(".,;:)")
        t = re.sub(r"(:\d+(-\d+)?|#.*)$", "", t)
        if "/" not in t or "://" in t or t.startswith(("-", "/dev/")) or re.search(r"[*<>{}$|\\]|\.\.\.", t):
            continue
        t = t.rstrip("/")
        if "/" in t.lstrip("/") and not re.search(r"(^|/)[A-Z](/|$)", t):  # `/name`: slash command; `X`: placeholder
            out.append(t)
    return out


def resolves(tok: str, src: str, tree: set[str], root: str) -> bool:
    if tok.startswith(("~", "/")):
        p = os.path.realpath(os.path.expanduser(tok))
        if p.startswith(os.path.realpath(root) + "/"):  # inside this repo: the replayed tree decides
            return os.path.relpath(p, os.path.realpath(root)) in tree
        return os.path.exists(p)  # elsewhere: this machine now
    bases = [os.path.dirname(src), ""]
    m = re.match(r"(own/[^/]+)/", src)
    if m:
        bases.insert(1, m.group(1))
    return any(os.path.normpath(os.path.join(b, tok)) in tree for b in bases)


def skill_steps(repo: Repo, files: list[str]) -> dict[str, dict[int, str]]:
    """own skill name -> {step number: that step's text}."""
    out = {}
    for f in files:
        m = re.fullmatch(r"own/([^/]+)/SKILL\.md", f)
        if not m:
            continue
        text, steps = repo.show(f), {}
        heads = list(STEP_HEAD.finditer(text))
        for i, h in enumerate(heads):
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            steps[int(h.group(1))] = text[h.start():end]
        out[m.group(1)] = steps
    return out


def step_findings(repo: Repo, files: list[str]) -> list[tuple[str, int, str]]:
    """Each "step N" in own/Y/SKILL.md belongs to: X right before it ("`X` step", "X's step");
    else, after "its", the nearest skill named earlier in the line; else the skill an earlier
    step in the same line belonged to; else Y itself."""
    skills = skill_steps(repo, files)
    names = "|".join(sorted(map(re.escape, skills), key=len, reverse=True))
    name_re = re.compile(rf"(?<![\w/-])`?({names})`?(?![\w/-])")
    found = []
    for me, steps in skills.items():
        for i, line in enumerate(repo.show(f"own/{me}/SKILL.md").splitlines(), 1):
            owner = None
            for m in STEPS.finditer(line):
                before = line[:m.start()]
                direct = re.search(rf"`?\b({names})\b`?(?:'s)? $", before)
                mentions = [x.group(1) for x in name_re.finditer(before) if x.group(1) != me]
                if direct:
                    owner = direct.group(1)
                elif before.endswith("its ") and mentions:
                    owner = mentions[-1]
                elif owner is None:
                    owner = me
                lo, hi = int(m.group(1)), int(m.group(2) or m.group(1))
                where = f"own/{me}/SKILL.md"
                for n in range(lo, hi + 1):
                    if owner == me:
                        if steps and n not in steps:
                            found.append((where, i, f"step: this skill has no step {n}"))
                    elif n not in skills[owner]:
                        found.append((where, i, f"step: `{owner}` has no step {n}"))
                    elif not re.search(rf"\b{re.escape(me)}\b", skills[owner][n]):
                        found.append((where, i, f"step: `{owner}` step {n} does not name `{me}` (stale back-pointer?)"))
    return found


INDEX_ONLY = re.compile(r"^\s*discovery:\s*index-only\s*$", re.M)
MAX_SKILL_FANOUT = 4


def unreachable(texts: dict[str, str]) -> list[str]:
    """Skills (name -> SKILL.md text) no other skill links to and that do not declare discovery: index-only."""
    out = []
    for name in sorted(texts):
        n = re.escape(name)
        link = re.compile(rf"`{n}(?:`|\s[^`]*`)|(?<![\w-])own/{n}/|\.\./{n}/")
        if any(link.search(t) for other, t in texts.items() if other != name):
            continue
        fm = re.match(r"---\n(.*?)\n---", texts[name], re.S)
        if not (fm and INDEX_ONLY.search(fm.group(1))):
            out.append(name)
    return out


def skill_refs(texts: dict[str, str], router: str = "principles") -> dict[str, set[str]]:
    """Directed reference graph among non-router own/ skills (src -> set of linked dst skills)."""
    non_router = sorted(name for name in texts if name != router)
    patterns = {
        name: re.compile(rf"`{re.escape(name)}(?:`|\s[^`]*`)|(?<![\w-])own/{re.escape(name)}/|\.\./{re.escape(name)}/")
        for name in non_router
    }
    return {
        src: {dst for dst in non_router if dst != src and patterns[dst].search(texts[src])}
        for src in non_router
    }


def skill_graph_findings(
    texts: dict[str, str], max_fanout: int = MAX_SKILL_FANOUT, router: str = "principles"
) -> list[tuple[str, int, str]]:
    """Detect directed reference cycles and excessive cross-skill fanout among non-router own/ skills."""
    graph = skill_refs(texts, router=router)
    found: list[tuple[str, int, str]] = []
    for src, targets in sorted(graph.items()):
        if len(targets) > max_fanout:
            listed = ", ".join(sorted(targets))
            found.append((
                f"own/{src}/SKILL.md",
                1,
                f"fanout: links {len(targets)} other own/ skills ({listed}; max {max_fanout}); reduce cross-skill fanout",
            ))

    seen_cycles: set[tuple[str, ...]] = set()
    state: dict[str, int] = {}
    stack: list[str] = []

    def dfs(u: str) -> None:
        state[u] = 1
        stack.append(u)
        for v in sorted(graph.get(u, ())):
            st = state.get(v, 0)
            if st == 1:
                cyc = stack[stack.index(v):]
                m = min(range(len(cyc)), key=lambda i: cyc[i])
                canon = tuple(cyc[m:] + cyc[:m])
                if canon not in seen_cycles:
                    seen_cycles.add(canon)
                    chain = " -> ".join([*canon, canon[0]])
                    found.append((
                        f"own/{canon[0]}/SKILL.md",
                        1,
                        f"cycle: skill reference cycle {chain}; break mutual links to keep skill graph acyclic",
                    ))
            elif st == 0:
                dfs(v)
        stack.pop()
        state[u] = 2

    for node in sorted(graph):
        if state.get(node, 0) == 0:
            dfs(node)
    return found


HEX = re.compile(r"(?<![\w/.-])([0-9a-f]{7,40})(?![\w/-])")


def sha_where(sha: str, root: str) -> str | None:
    """The repo (this one first, then optional SKILLS_OTHER_REPOS) that has commit SHA, or None."""
    raw = os.environ.get("SKILLS_OTHER_REPOS", "")
    others = [
        os.path.expanduser(p.strip())
        for p in raw.split(os.pathsep)
        if p.strip() and os.path.isdir(os.path.join(os.path.expanduser(p.strip()), ".git"))
    ]
    for r in [root] + [o for o in others if os.path.realpath(o) != os.path.realpath(root)]:
        if subprocess.run(["git", "-C", r, "cat-file", "-e", f"{sha}^{{commit}}"], capture_output=True).returncode == 0:
            return r
    return None


def load_ignore(path: str) -> list[tuple[str, str, str]]:
    rows = []
    if os.path.exists(path):
        for line in open(path):
            if line.strip() and not line.startswith("#"):
                glob, pat, why = (line.rstrip("\n").split("\t") + ["", ""])[:3]
                rows.append((glob, pat, why))
    return rows


def main(argv: list[str]) -> int:
    root = os.getcwd()
    if "--root" in argv:
        i = argv.index("--root"); root = os.path.expanduser(argv[i + 1]); del argv[i:i + 2]
    root = subprocess.run(["git", "-C", root, "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip()
    full = "--all" in argv
    rev = None
    if "--commit" in argv:
        rev = argv[argv.index("--commit") + 1]
    elif full and argv[argv.index("--all") + 1:]:
        rev = argv[argv.index("--all") + 1]
    repo = Repo(root, rev)
    files = repo.files()
    tree = set(files) | {os.path.dirname(f) for f in files}
    for f in files:
        while f:
            f = os.path.dirname(f); tree.add(f)
    text_files = [f for f in files if f.endswith(TEXT) or "/" not in f and "." not in f or f.startswith(".githooks/")]

    found: list[tuple[str, int, str]] = []
    if full:
        lines = {f: [(n, l) for n, l in enumerate(repo.show(f).splitlines(), 1) if f.endswith(".md") or COMMENT.match(l)]
                 for f in text_files}
        gone: list[str] = []
    else:
        lines = {f: v if f.endswith(".md") else [(n, l) for n, l in v if COMMENT.match(l)]
                 for f, v in added_lines(repo, rev).items() if f in text_files}
        gone = removed_paths(repo, rev)
    for f, rows in lines.items():
        for n, line in rows:
            for tok in path_tokens(line):
                if not resolves(tok, f, tree, root):
                    found.append((f, n, f"path: `{tok}` not found"))
    warns: list[tuple[str, int, str]] = []
    for f, rows in lines.items():
        body = repo.show(f).splitlines()
        for n, line in rows:
            near = " ".join(body[max(0, n - 2):n])  # this line and the one before
            for sha in {h for h in HEX.findall(line) if re.search(r"[a-f]", h) and re.search(r"\d", h) and len(h) != 8}:  # 8 hex = an OptChat session id
                where = sha_where(sha, root)
                if where is None:
                    warns.append((f, n, f"sha: {sha} is no commit in this repo or SKILLS_OTHER_REPOS"))
                elif os.path.realpath(where) != os.path.realpath(root) and os.path.basename(where) not in near:
                    warns.append((f, n, f"sha: {sha} is a commit in {os.path.basename(where)}, not here; name the repo"))
    gone_dirs = {os.path.dirname(g) for g in gone if os.path.dirname(g) not in tree}
    gone_names = {g.split("/")[1] for g in gone if re.fullmatch(r"own/[^/]+/SKILL\.md", g)} - {f.split("/")[1] for f in files if f.startswith("own/")}
    targets = [(p, p) for p in sorted(set(gone) | gone_dirs)] + [(f"`{s}`", f"skill `{s}`") for s in sorted(gone_names)]
    if targets:
        compiled = [(needle, label, re.compile(rf"(?<![\w/.~-]){re.escape(needle)}(?![\w/-])")) for needle, label in targets]
        for f in text_files:
            body = repo.show(f)
            active = [(needle, label, pat) for needle, label, pat in compiled if needle in body]
            if not active:
                continue
            for n, line in enumerate(body.splitlines(), 1):
                for needle, label, pat in active:
                    if needle in line and pat.search(line):
                        found.append((f, n, f"gone: names {label}, which this commit removes"))
    touched = full or any(re.fullmatch(r"own/[^/]+/SKILL\.md", f) for f in set(lines) | set(gone)) \
        or any(re.fullmatch(r"own/[^/]+/SKILL\.md", f) for f in repo.git("diff", "--name-only", *diff_args(repo, rev)).split())
    if touched:
        found += step_findings(repo, files)
        own_texts = {m.group(1): repo.show(f) for f in files if (m := re.fullmatch(r"own/([^/]+)/SKILL\.md", f))}
        for name in unreachable(own_texts):
            found.append((f"own/{name}/SKILL.md", 1, f"reach: no other own/*/SKILL.md links `{name}`; link it where it "
                          "should fire, or declare `discovery: index-only` under `metadata:` in its frontmatter"))
        found += skill_graph_findings(own_texts)
    if full or "own/principles/SKILL.md" in set(lines) or "own/principles/SKILL.md" in set(repo.git("diff", "--name-only", *diff_args(repo, rev)).split()):
        for n, line in enumerate(repo.show("own/principles/SKILL.md").splitlines(), 1):
            if re.search(r"\b(pstack|vendor/)", line, re.I):
                found.append(("own/principles/SKILL.md", n, "portable: own/principles/SKILL.md must stay self-contained (no vendored or pstack reference)"))

    # markers: this repo's tools/refcheck/ignore.txt; another repo's own .refcheck-ignore
    own_repo = os.path.realpath(root) == os.path.realpath(os.path.join(HERE, "..", ".."))
    ignore = load_ignore(os.path.join(HERE, "ignore.txt") if own_repo else os.path.join(root, ".refcheck-ignore"))
    hidden: dict = {}

    def visible(rows: list[tuple[str, int, str]]) -> list[str]:
        out = []
        for f, n, msg in sorted(set(rows)):
            hit = next((r for r in ignore if fnmatch.fnmatch(f, r[0]) and re.search(r[1], msg)), None)
            if hit:
                hidden[hit] = hidden.get(hit, 0) + 1
            else:
                out.append(f"  {f}:{n}: {msg}")
        return out

    shown, warned = visible(found), visible(warns)
    for (g, p, why), k in hidden.items():
        print(f"refcheck: ignored {k} by marker {g} /{p}/ ({why})", file=sys.stderr)
    if warned:
        print("refcheck: warning only (a hex id may be a session id, not a commit):\n" + "\n".join(warned), file=sys.stderr)
    if shown:
        print("refcheck: pointers that do not resolve:\n" + "\n".join(shown), file=sys.stderr)
        if rev is None and not full:
            print("refcheck: fix each, or add a marker row (glob<TAB>regex<TAB>reason) to tools/refcheck/ignore.txt", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
