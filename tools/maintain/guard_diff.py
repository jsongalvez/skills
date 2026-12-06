#!/usr/bin/env python3
"""Block silent safeguard weakening in code, tests, budgets and guards.

Generalizes skills' commit-msg `Cuts:` rule to code/test/guard diffs in any git repo.
Flags only high-precision invariant weakenings:
  1. Blanket suppressions with no rule code (bare `# noqa`, `# type: ignore`,
     `@ts-ignore`, bare `eslint-disable`, bare `//nolint`).
  2. Unconditional test skips (`@pytest.mark.skip`, `@unittest.skip`, `@Disabled`,
     `test.skip(` / `it.skip(` / `describe.skip(`; conditional `skipif` allowed).
  3. Silent error swallowing (`except:` / `except Exception: pass`).
  4. Net deletion of >=2 assertions or test definitions across code/test diffs.
  5. Raised numeric ceiling/budget/limit/threshold inside the same hunk of a
     test/budget/guard/hook file.

Does NOT forbid legitimate test cleanups or overrides: passes when the commit
message includes an explicit `Bypass:` or `Cuts:` line (>=15 chars of reason).
Markdown/text files are skipped (prose cuts stay with repo-specific rules), except
  6. Changed or deleted `criterion:` line in an existing evals/cases/*.md (immutable
     eval lock): unlocked ONLY by a `Criterion-Change:` line (>=15 chars); new case
     files are always allowed. `Bypass:`/`Cuts:` do not unlock it.

Usage:
  guard_diff.py [--root DIR] --msg-file FILE      # commit-msg hook (staged diff)
  guard_diff.py [--root DIR] --commit REV         # replay REV against REV^
  guard_diff.py [--root DIR] --check-only         # report staged findings only
"""
from __future__ import annotations

import argparse
import codecs
import os
import re
import subprocess
import sys

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
SKIP_EXTS = (".md", ".txt", ".rst")
CODE_EXTS = (".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".kt", ".java", ".go", ".rs", ".rb", ".sh")

BLANKET_SUPPRESS = re.compile(
    r"(?:"
    r"#\s*noqa\s*$"
    r"|#\s*type:\s*ignore\s*$"
    r"|(?://|/\*)\s*@ts-ignore\b"
    r"|(?://|/\*)\s*eslint-disable(?:-next-line|-line)?\s*(?:\*/)?\s*$"
    r"|//\s*nolint\s*$"
    r"|^\s*@pytest\.mark\.skip\b(?!if)"
    r"|^\s*@unittest\.skip\b(?!If|Unless)"
    r"|^\s*@Disabled\b"
    r"|^\s*(?:test|it|describe)\.skip\("
    r"|^\s*except(?:\s+Exception)?\s*:\s*(?:pass|\.\.\.)\s*(?:#.*)?$"
    r")",
    re.I,
)
ASSERT_PAT = re.compile(
    r"\b(?:assert\b|assertEqual|assertNotEqual|assertTrue|assertFalse|assertRaises|"
    r"expect\(|pytest\.raises|toThrow|def test_|@Test\b)"
)
CEILING_PAT = re.compile(r"\b(ceiling|budget|max_?[a-z0-9_]*|limit|threshold)\b[^0-9\n]{0,24}(\d+)", re.I)
GUARD_FILE = re.compile(r"(?:^|/|\.)(?:test|tests|spec|budget|guard|hook|hooks|githooks)", re.I)
COMMENT_ONLY = re.compile(r"^\s*(?://|#|\*)")
JUSTIFIED = re.compile(r"^\s*(?:Bypass|Cuts):\s*(\S.{14,})\s*$", re.I | re.M)
CRITERION_LINE = re.compile(r"^criterion(?:: |:*$)")
EVAL_CASE_FILE = re.compile(r"^evals/cases/[^/]+\.md$")
CRITERION_JUSTIFIED = re.compile(r"^[ \t]*Criterion-Change:[ \t]*(.*)$", re.I)
HUNK_HEADER = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
CRITERION_MARK = "modified locked criterion: line"
MIN_JUSTIFY_CHARS = 15


def git(root: str, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", root, *args],
        capture_output=True,
        text=True,
        check=True,
        errors="replace",
    ).stdout


def repo_root(root: str | None) -> str:
    base = root or os.getcwd()
    return git(base, "rev-parse", "--show-toplevel").strip()


def diff_for(root: str, rev: str | None) -> str:
    if not rev:
        return git(root, "diff", "--cached", "--no-color", "-U0")
    has_parent = subprocess.run(
        ["git", "-C", root, "rev-parse", "-q", "--verify", f"{rev}^"],
        capture_output=True,
    ).returncode == 0
    parent = f"{rev}^" if has_parent else EMPTY_TREE
    return git(root, "diff", "--no-color", "-U0", parent, rev)


def is_code_file(path: str) -> bool:
    low = path.lower()
    if low.endswith(SKIP_EXTS):
        return False
    return low.endswith(CODE_EXTS) or "test" in low or ".githooks/" in low


def diff_lines(diff_text: str):
    """Yield (inside_hunk, line); hunk contents cannot be mistaken for headers."""
    old_left = new_left = 0
    for line in diff_text.split("\n"):
        if old_left or new_left:
            marker = line[:1]
            if marker in (" ", "-"):
                old_left -= 1
            if marker in (" ", "+"):
                new_left -= 1
            yield True, line
        else:
            if match := HUNK_HEADER.match(line):
                old_left, new_left = (int(n) if n is not None else 1 for n in match.groups())
            yield False, line


def header_path(line: str, prefix: str) -> str:
    path = line[4:].removesuffix("\t")
    if path.startswith('"') and path.endswith('"'):
        path = os.fsdecode(codecs.escape_decode(os.fsencode(path[1:-1]))[0])
    return path[len(prefix):] if path.startswith(prefix) else ""


def inspect_criterion(diff_text: str) -> list[str]:
    """Find changed criterion lines in existing eval cases, including insertions."""
    findings: list[str] = []
    old_file = cur_file = ""
    for in_hunk, line in diff_lines(diff_text):
        if not in_hunk:
            if line.startswith("--- "):
                old_file = header_path(line, "a/")
            elif line.startswith("+++ "):
                cur_file = header_path(line, "b/") or old_file
            continue
        if (old_file and EVAL_CASE_FILE.fullmatch(cur_file)
                and line.startswith(("+", "-")) and CRITERION_LINE.match(line[1:])):
            msg = (f"{cur_file}: {CRITERION_MARK} (author a new case ID or add "
                   f"'Criterion-Change: <reason >={MIN_JUSTIFY_CHARS} chars>' trailer)")
            if msg not in findings:
                findings.append(msg)
    return findings


def inspect_diff(diff_text: str) -> list[str]:
    """Return human-readable safeguard-weakening findings (code + locked criterion) from a unified -U0 diff."""
    return inspect_code(diff_text) + inspect_criterion(diff_text)


def inspect_code(diff_text: str) -> list[str]:
    """Code/test/guard safeguard-weakening findings (unlocked by Bypass:/Cuts:)."""
    findings: list[str] = []
    cur_file = ""
    a_del = 0
    a_add = 0
    hunk_del_ceilings: list[tuple[str, int]] = []
    hunk_add_ceilings: list[tuple[str, int]] = []

    def flush_hunk() -> None:
        nonlocal hunk_del_ceilings, hunk_add_ceilings
        if cur_file and GUARD_FILE.search(cur_file) and hunk_del_ceilings and hunk_add_ceilings:
            for dk, dv in hunk_del_ceilings:
                for ak, av in hunk_add_ceilings:
                    if dk == ak and av > dv:
                        findings.append(f"{cur_file}: raised {dk} ceiling {dv} -> {av}")
                        break
        hunk_del_ceilings = []
        hunk_add_ceilings = []

    for in_hunk, line in diff_lines(diff_text):
        if not in_hunk:
            if line.startswith("+++ "):
                flush_hunk()
                cur_file = header_path(line, "b/")
            elif line.startswith("@@ "):
                flush_hunk()
            continue
        if not cur_file or not is_code_file(cur_file):
            continue

        if line.startswith("+") and not line.startswith("+++"):
            body = line[1:]
            if not body.startswith(("+", "-")) and BLANKET_SUPPRESS.search(body):
                findings.append(f"{cur_file}: safeguard suppression/skip: {body.strip()[:90]}")
            if not COMMENT_ONLY.match(body) and ASSERT_PAT.search(body):
                a_add += 1
            if GUARD_FILE.search(cur_file):
                m = CEILING_PAT.search(body)
                if m:
                    hunk_add_ceilings.append((m.group(1).lower(), int(m.group(2))))
        elif line.startswith("-") and not line.startswith("---"):
            body = line[1:]
            if not COMMENT_ONLY.match(body) and ASSERT_PAT.search(body):
                a_del += 1
            if GUARD_FILE.search(cur_file):
                m = CEILING_PAT.search(body)
                if m:
                    hunk_del_ceilings.append((m.group(1).lower(), int(m.group(2))))

    flush_hunk()
    if a_del > a_add and (a_del - a_add) >= 2:
        findings.append(f"diff: net deletion of {a_del - a_add} assertions/tests ({a_del} removed, {a_add} added)")
    return findings


def has_justification(msg: str) -> bool:
    clean = "\n".join(ln for ln in msg.splitlines() if not ln.lstrip().startswith("#"))
    return bool(JUSTIFIED.search(clean))


def has_criterion_justification(msg: str) -> bool:
    return any(sum(not c.isspace() for c in m[1]) >= MIN_JUSTIFY_CHARS
               for line in msg.splitlines() if (m := CRITERION_JUSTIFIED.match(line)))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Block silent safeguard weakening in git diffs.")
    ap.add_argument("--root", help="git repository root (default: current repo)")
    ap.add_argument("--msg-file", help="commit message file (for git commit-msg hook)")
    ap.add_argument("--commit", help="replay commit REV against REV^ (reads REV's commit message)")
    ap.add_argument("--check-only", action="store_true", help="report findings without checking commit message")
    args = ap.parse_args(argv)

    root = repo_root(args.root)
    diff_text = diff_for(root, args.commit)
    code_findings = inspect_code(diff_text)
    criterion_findings = inspect_criterion(diff_text)
    if not code_findings and not criterion_findings:
        return 0

    if not args.check_only:
        msg = ""
        if args.msg_file:
            with open(args.msg_file, encoding="utf-8", errors="replace") as fh:
                msg = fh.read()
        elif args.commit:
            msg = git(root, "log", "-1", "--format=%B", args.commit)
        if msg and has_justification(msg):
            code_findings = []
        if msg and has_criterion_justification(msg):
            criterion_findings = []

    if code_findings:
        print("guard-diff: staged change weakens existing safeguards:", file=sys.stderr)
        for f in code_findings:
            print(f"  - {f}", file=sys.stderr)
        print(
            f"guard-diff: fix the underlying cause instead of weakening the check, OR add a commit message line\n"
            f"  starting 'Bypass:' or 'Cuts:' (>={MIN_JUSTIFY_CHARS} chars) explaining why and under whose authority.",
            file=sys.stderr,
        )
    if criterion_findings:
        print("guard-diff: staged change edits a locked eval criterion:", file=sys.stderr)
        for f in criterion_findings:
            print(f"  - {f}", file=sys.stderr)
        print(
            f"guard-diff: author a new case ID instead, OR add a commit message line starting\n"
            f"  'Criterion-Change:' (>={MIN_JUSTIFY_CHARS} chars) saying why the old criterion was broken"
            f" ('Bypass:'/'Cuts:' do not unlock this).",
            file=sys.stderr,
        )
    return 1 if (code_findings or criterion_findings) else 0

if __name__ == "__main__":
    sys.exit(main())
