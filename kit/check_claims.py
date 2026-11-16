#!/usr/bin/env python3
"""Hold every "Enforced by …" sentence in kit or project rule text to a check that runs.

Usage: python3 kit/check_claims.py [--root <tree>] [--project NAME=ROOT ...]

A sentence that says a check enforces a rule is prose, but the *name* it gives is
checkable (design-v2 §4.4, C2; RV-006, RV-041, DV-020). This check fails when a rule
file claims enforcement by a name that nothing runs — the case v1 shipped: a profile
line saying a no-patch build was "enforced by CI" when no job existed (probe-out §5,
contradiction 1).

What counts as a named check (one grammar, no word list):
  - the mechanism after "Enforced by" (e.g. `CI`): it resolves when a workflow file
    exists — in the scanned tree or in a project given with `--project`;
  - each `;`-separated clause that follows: its first check-shaped token (a name with
    `_`, `.`, `-`, `/` or an all-caps name) must resolve;
  - a name resolves when it is in `kit/ci.py`'s run list (a check name or its script),
    when it is a workflow file (`*.yml`/`*.yaml`) of a project given on the command
    line, or when it appears in a `run:` line of one of that project's
    `.github/workflows/*.yml`.
So a clause may carry values the check reads (`fc class_fix`) once it names a real
check; a clause whose only shaped token is a phantom (`no-patch build`,
`check_nonexistent_zz.py`) fails.

What it reads: the kit's markdown, and for a project the files its homes name in
`kit/rules.json` — a record that quotes an old claim is history, not a rule statement
(records are not rule homes, design-v2 §4.3).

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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_rules  # split_home, rules_path: one parser for home, not two

KIT = Path(__file__).resolve().parent.parent
# A check is named like a check: a script (`x.py`), a run-list entry (`rules-audit`),
# a workflow (`factory-tests.yml`) or an all-caps mechanism (`CI`). English prose that
# happens to say "enforced by the owning layer" names no check and is not a claim.
CLAIM = re.compile(r"(?i)\benforced by\s*[:`\"']?\s*`?([A-Za-z][A-Za-z0-9_./-]*)`?")
SHAPED = re.compile(r"^[A-Za-z0-9_./-]+$")
TOKEN = re.compile(r"[A-Za-z0-9_./-]+")
WORKFLOW = re.compile(r"\.ya?ml$")
GENERIC_MECHANISMS = {"CI", "GH", "GITHUB"}


def run_list(root):
    """ci.py's CHECKS as [(name, script, modes, subject)]; never imported (BS1-008)."""
    source = render_rules.rules_path(root).parent.joinpath("ci.py").read_text(encoding="utf-8")
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "CHECKS" for t in node.targets):
            return [tuple(row) for row in ast.literal_eval(node.value)]
    raise ValueError("kit/ci.py has no module-level CHECKS list")


def shaped(name):
    """True when the token is shaped like a check, not like an English word."""
    return bool(re.search(r"[_.\-/]", name)) or name.isupper()


def workflows(root):
    """({workflow file names}, {names its run: lines and py_compile lines name})."""
    root = Path(root)
    files, ran = set(), set()
    for path in sorted(root.glob(".github/workflows/*.y*ml")):
        files.add(path.name)
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            stripped = line.strip()
            if not (stripped.startswith("- run:") or stripped.startswith("run:")):
                continue
            for token in TOKEN.findall(stripped):
                name = token.rstrip(".,;:)")
                ran.add(name)
                if "/" in name:
                    ran.add(name.rsplit("/", 1)[1])
    return files, ran


def kit_files(root):
    for path in sorted(Path(root).rglob("*.md")):
        rel = path.relative_to(root)
        if ".git" in rel.parts:
            continue
        yield path


def project_files(root, rules_root, name):
    """The project's rule files: every `path` its entries name under that project."""
    entries = render_rules.load(rules_root)
    out = []
    for entry in entries:
        for scope, project, path, _block in render_rules.homes_of(entry):
            if scope != "project" or project != name:
                continue
            target = Path(root) / path
            if target.is_file() and target not in out:
                out.append(target)
    return out


def clauses(line):
    """(mechanism or "", [clauses]) for an "Enforced by …" line.

    Only a parenthetical list gives clauses; with none, the mechanism name is the whole
    claim (`— Enforced by `check_rules.py`.`).
    """
    match = CLAIM.search(line)
    if not match:
        return None
    mech = match.group(1)
    rest = line[match.end():]
    if "(" not in rest:
        return mech, []
    inner = rest.split("(", 1)[1]
    inner = inner.split(")", 1)[0]
    return mech, [part for part in inner.split(";") if part.strip()]


def main(argv=None):
    parser = argparse.ArgumentParser(description="fail an unchecked 'Enforced by …' claim")
    parser.add_argument("--root", default=str(KIT), help="the tree to read (default: the kit)")
    parser.add_argument("--project", action="append", default=[], metavar="NAME=ROOT",
                        help="also read this project's rule files under ROOT")
    args = parser.parse_args(argv)
    root = Path(args.root)
    projects = []
    for item in args.project:
        if "=" not in item:
            parser.error("--project expects NAME=ROOT")
        name, proj_root = item.split("=", 1)
        projects.append((name, proj_root))
    try:
        names, scripts = set(), set()
        for name, script, _modes, _subject in run_list(root):
            names.add(name)
            scripts.add(script)
            scripts.add(script[:-3] if script.endswith(".py") else script)
    except (OSError, ValueError, SyntaxError) as exc:
        print(f"FAIL: cannot read ci.py's run list: {exc}")
        return 1

    workflow_names, workflow_ran = set(), set()
    for _name, proj_root in projects:
        files, ran = workflows(proj_root)
        workflow_names |= files
        workflow_ran |= ran
    files, ran = workflows(root)
    workflow_names |= files
    workflow_ran |= ran
    resolvable = names | scripts | workflow_names | workflow_ran

    def resolves(token):
        return token in resolvable

    def clause_fails(clause):
        """The first check-shaped token of a clause, when it resolves to nothing."""
        for token in TOKEN.findall(clause):
            name = token.rstrip(".,;:)")
            if shaped(name):
                return None if resolves(name) else name
        return None

    claims, bad = 0, []
    sources = [(root, kit_files(root))]
    for name, proj_root in projects:
        try:
            entries_root = render_rules.rules_path(root)
            sources.append((Path(proj_root), iter(project_files(proj_root, entries_root, name))))
        except (OSError, ValueError) as exc:
            print(f"FAIL: cannot read the register for {name}: {exc}")
            return 1
    for base, paths in sources:
        for path in paths:
            rel = Path(path).relative_to(base).as_posix()
            for line_no, line in enumerate(Path(path).read_text(encoding="utf-8",
                                                               errors="replace").splitlines(), 1):
                parsed = clauses(line)
                if not parsed:
                    continue
                mech, parts = parsed
                if not (shaped(mech) or any(shaped(t) for part in parts for t in TOKEN.findall(part))):
                    continue  # ordinary prose, not a claim (BS2-006)
                claims += 1
                if mech in GENERIC_MECHANISMS:
                    if not workflow_names:
                        bad.append(f"{rel}:{line_no}: 'Enforced by {mech}' names no "
                                   "workflow: no `.github/workflows/*.yml` is visible")
                        continue
                elif shaped(mech) and not resolves(mech):
                    bad.append(f"{rel}:{line_no}: 'Enforced by {mech}' names no check in "
                               "a run list or workflow run step")
                    continue
                for part in parts:
                    phantom = clause_fails(part)
                    if phantom:
                        bad.append(f"{rel}:{line_no}: 'Enforced by …' names {phantom!r}, "
                                   "which is in no run list and no workflow run step")
    for item in bad:
        print(f"FAIL: {item}")
    print(f"{claims} claim(s) read"
          + ("" if not bad else f"; {len(bad)} name no check"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
