#!/usr/bin/env python3
"""Block silent safeguard weakening in staged code, tests, and hooks (ratchet-free).

Flags four concrete anti-bypass violations with Fix-in-error-message remediation:
  1. Unconditional test skips (`@pytest.mark.skip`, `pytest.skip(`, `@unittest.skip`, `@Disabled`,
     `test.skip(` / `it.skip(` / `describe.skip(`, `xit(` / `xtest(` / `xdescribe(`; conditional
     `skipif` / `skipIf` / `skipUnless` allowed).
  2. Silent exception swallowing (`except:` / `except Exception: pass` or `...`).
  3. Blanket lint/type suppressions with no rule code (`# noqa`, `# type: ignore`, `@ts-ignore`,
     bare `eslint-disable`, bare `oxlint-disable`, bare `//nolint`).
  4. Net deletion of >=2 assertions or test definitions across code/test diffs.

Unlocked ONLY by an explicit `Bypass:` or `Cuts:` commit message trailer (>=15 non-space chars).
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

UNCONDITIONAL_SKIP_PAT = re.compile(
    r"(?:"
    r"^\s*@pytest\.mark\.skip\b(?!if)"
    r"|(?<![`\"'])\bpytest\.skip\("
    r"|^\s*@unittest\.skip\b(?!If|Unless)"
    r"|^\s*@Disabled\b"
    r"|^\s*(?:test|it|describe)\s*\.\s*skip\("
    r"|^\s*x(?:it|test|describe)\s*\("
    r")",
    re.I,
)

BLANKET_SUPPRESS_PAT = re.compile(
    r"(?:"
    r"#\s*noqa\s*$"
    r"|#\s*type:\s*ignore\s*$"
    r"|(?://|/\*)\s*@ts-ignore\b"
    r"|(?://|/\*)\s*(?:eslint|oxlint)-disable(?:-next-line|-line)?\s*(?:\*/)?\s*$"
    r"|//\s*nolint\s*$"
    r")",
    re.I,
)

SILENT_EXCEPT_PAT = re.compile(r"^\s*except(?:\s+Exception)?\s*:\s*(?:pass|\.\.\.)\s*(?:#.*)?$", re.I)

ASSERT_PAT = re.compile(
    r"\b(?:assert\b|assertEqual|assertNotEqual|assertTrue|assertFalse|assertRaises|"
    r"expect\(|pytest\.raises|toThrow|def test_|@Test\b)"
)
COMMENT_ONLY = re.compile(r"^\s*(?://|#|\*)")
JUSTIFIED = re.compile(r"^[ \t]*(?:Bypass|Cuts):[ \t]*(.*)$", re.I | re.M)
HUNK_HEADER = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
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
    return git(root or os.getcwd(), "rev-parse", "--show-toplevel").strip()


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
    """Yield (inside_hunk, line); hunk contents cannot be mistaken for diff headers."""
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


def inspect_diff(diff_text: str) -> list[str]:
    """Return safeguard-weakening findings from a unified -U0 diff."""
    findings: list[str] = []
    cur_file = ""
    a_del = 0
    a_add = 0

    for in_hunk, line in diff_lines(diff_text):
        if not in_hunk:
            if line.startswith("+++ "):
                cur_file = header_path(line, "b/")
            continue
        if not cur_file or not is_code_file(cur_file):
            continue

        if line.startswith("+") and not line.startswith("+++"):
            body = line[1:]
            if UNCONDITIONAL_SKIP_PAT.search(body):
                findings.append(
                    f"{cur_file}: skipped test added (`{body.strip()[:80]}`). "
                    "Fix: repair the test instead of skipping it, or use conditional skipIf/skipif."
                )
            elif SILENT_EXCEPT_PAT.search(body):
                findings.append(
                    f"{cur_file}: silent exception swallowing (`{body.strip()[:80]}`). "
                    "Fix: narrow the exception type and surface or handle the failure explicitly."
                )
            elif BLANKET_SUPPRESS_PAT.search(body):
                findings.append(
                    f"{cur_file}: blanket suppression without rule code (`{body.strip()[:80]}`). "
                    "Fix: resolve the lint/type error directly or scope it to a specific rule code."
                )
            if not COMMENT_ONLY.match(body) and ASSERT_PAT.search(body):
                a_add += 1
        elif line.startswith("-") and not line.startswith("---"):
            body = line[1:]
            if not COMMENT_ONLY.match(body) and ASSERT_PAT.search(body):
                a_del += 1

    if a_del > a_add and (a_del - a_add) >= 2:
        findings.append(
            f"diff: net deletion of {a_del - a_add} assertions/tests ({a_del} removed, {a_add} added). "
            "Fix: preserve test coverage or explain intentional cuts with a `Cuts:`/`Bypass:` commit trailer."
        )
    return findings


def has_justification(msg: str) -> bool:
    clean = "\n".join(ln for ln in msg.splitlines() if not ln.lstrip().startswith("#"))
    return any(
        sum(not c.isspace() for c in m.group(1)) >= MIN_JUSTIFY_CHARS
        for m in JUSTIFIED.finditer(clean)
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Block silent safeguard weakening in staged diffs.")
    ap.add_argument("--root", help="git repository root (default: current repo)")
    ap.add_argument("--msg-file", help="commit message file (for git commit-msg hook)")
    ap.add_argument("--commit", help="replay commit REV against REV^")
    ap.add_argument("--check-only", action="store_true", help="report findings without checking commit message")
    args = ap.parse_args(argv)

    root = repo_root(args.root)
    findings = inspect_diff(diff_for(root, args.commit))
    if not findings:
        return 0

    if not args.check_only:
        msg = ""
        if args.msg_file:
            with open(args.msg_file, encoding="utf-8", errors="replace") as fh:
                msg = fh.read()
        elif args.commit:
            msg = git(root, "log", "-1", "--format=%B", args.commit)
        if msg and has_justification(msg):
            return 0

    print("guard-diff: staged change weakens existing safeguards:", file=sys.stderr)
    for f in findings:
        print(f"  - {f}", file=sys.stderr)
    print(
        f"guard-diff: Fix: address each finding above, OR add a commit message line starting\n"
        f"  'Bypass:' or 'Cuts:' (>={MIN_JUSTIFY_CHARS} non-space chars) explaining why.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
