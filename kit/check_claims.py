#!/usr/bin/env python3
"""Hold every "Enforced by …" sentence in kit text to the runner's run list.

Usage: python3 kit/check_claims.py [--root <tree>]

A sentence that says a check enforces a rule is prose, but the *name* it gives is
checkable (design-v2 §4.4, C2; RV-006, RV-041, DV-020). This check fails when a kit
`.md` file claims enforcement by a name that `ci.py` does not run — the case v1 shipped:
a profile line saying a no-patch build was "enforced by CI" when no job existed.

What it cannot see: an overclaim that names no mechanism ("kept honest by review"),
which is why the audit of entries and this check of claims are two of the three
instruments, not one (§11).

Stdlib only, no network.
"""
import argparse
import ast
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
# A check is named like a check: a script (`x.py`), a run-list entry (`rules-audit`),
# or a system (CI). English prose that happens to say "enforced by the owning layer"
# names no check and is not a claim, so the shape does the filtering (no word list).
CLAIM = re.compile(r"(?i)\benforced by\s*[:`\"']?\s*`?([A-Za-z][A-Za-z0-9_./-]*)`?")
CHECK_SHAPE = re.compile(r"[_.\-/]")


def run_list(root):
    """ci.py's CHECKS as [(name, script, modes, subject)]; never imported (BS1-008)."""
    source = (Path(root) / "kit" / "ci.py").read_text(encoding="utf-8")
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "CHECKS" for t in node.targets):
            return [tuple(row) for row in ast.literal_eval(node.value)]
    raise ValueError("kit/ci.py has no module-level CHECKS list")


def main(argv=None):
    parser = argparse.ArgumentParser(description="fail an unchecked 'Enforced by …' claim")
    parser.add_argument("--root", default=str(KIT), help="the tree to read (default: the kit)")
    args = parser.parse_args(argv)
    root = Path(args.root)
    try:
        names, scripts = set(), set()
        for name, script, _modes, _subject in run_list(root):
            names.add(name)
            scripts.add(script)
            scripts.add(script[:-3] if script.endswith(".py") else script)
    except (OSError, ValueError, SyntaxError) as exc:
        print(f"FAIL: cannot read ci.py's run list: {exc}")
        return 1

    claims, bad = 0, []
    for path in sorted(root.rglob("*.md")):
        rel = path.relative_to(root)
        if ".git" in rel.parts:
            continue
        for line_no, line in enumerate(path.read_text(encoding="utf-8",
                                                     errors="replace").splitlines(), 1):
            for match in CLAIM.finditer(line):
                name = match.group(1)
                if not (CHECK_SHAPE.search(name) or name.isupper()):
                    continue
                claims += 1
                if name in names or name in scripts:
                    continue
                bad.append(f"{rel.as_posix()}:{line_no}: 'Enforced by {name}' names no "
                           f"check in ci.py's run list ({', '.join(sorted(names))})")
    for item in bad:
        print(f"FAIL: {item}")
    print(f"{claims} claim(s) read"
          + ("" if not bad else f"; {len(bad)} name no check"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
