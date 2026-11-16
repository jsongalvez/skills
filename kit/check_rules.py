#!/usr/bin/env python3
"""Audit the kit's rule register: every rule has one author, one home, one executor.

Usage: python3 kit/check_rules.py --audit [--root <tree>]

Fails (design-v2 §4.4, C2):
  (a) a rule id in kit text that no entry resolves (directly or as an alias);
  (b) a `home` that does not resolve — a kit file that is not there, a block id no
      file carries, a `project:` name that is not a name;
  (c) an `enforcement` that names no check in `ci.py`'s run list (the phantom-executor
      case, DV-008: a rule that says CI enforces it when no job does);
  (d) a generated block that does not re-render (`render_rules.py --check`), or an
      entry whose block is gone, or a block with no entries;
  (e) a `reading-only` entry with no evidence line: the record the rule rests on;
  (f) a check in the run list that does not compile (BS1-008: a check that crashes on
      import must not reach a commit as a traceback).

What it cannot see, stated once: the audit tests entries, not prose. A sentence that
overclaims without naming a check is invisible here (§11); `check_claims.py` covers the
"Enforced by …" shape only.

Homes: `kit/rules.json` means the JSON is the only author (no kit copy yet);
`project:<name>` means the instance lives in a project (stage 2b writes those files, and
stage 3's derived registry gives the membership test, DV-006 — until then the name's
shape is checked and the audit prints the names it saw); a bare path is a file whose
prose holds the rule and has no block yet; `path#block` is rendered.

Stdlib only, no network. Prints the number of ids resolved (entries + aliases).
"""
import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
PLACEMENTS = {"KIT-C", "KIT-S", "KIT-R", "PROJECT", "ARCH", "DEL"}
FAMILIES = ("DG", "R", "D", "G", "Q", "K", "E", "V", "B")
WIDTH = {"DG": 3, "R": 3, "D": 3, "G": 3, "Q": 3, "K": 2, "E": 2, "V": 2, "B": 2}
# A rule id resolves only in its family's registered zero-padded width (D-###, K-##):
# the project's own ids (D-14, D-18, EXP-035) are deliberately not rule ids, so kit
# prose may quote them without a phantom entry (design-v2 §4.14's two vocabularies).
WIDTHS = "|".join(r"\d{%d}" % w for w in sorted({WIDTH[f] for f in FAMILIES}))
ID_IN_TEXT = re.compile(r"\b(" + "|".join(FAMILIES) + r")-(" + WIDTHS + r")\b")
PROJECT = re.compile(r"^project:([a-z][a-z0-9._-]*)$")


def run_list(root):
    """ci.py's CHECKS as [(name, script, modes, subject)], read without importing it."""
    source = (Path(root) / "kit" / "ci.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "CHECKS" for t in node.targets):
            return [tuple(row) for row in ast.literal_eval(node.value)]
    raise ValueError("kit/ci.py has no module-level CHECKS list")


def checks_of(root):
    """(entry names, script names) the runner runs."""
    names, scripts = set(), set()
    for name, script, _modes, _subject in run_list(root):
        names.add(name)
        scripts.add(script)
        scripts.add(script[:-3] if script.endswith(".py") else script)
    return names, scripts


def load(root):
    path = Path(root) / "kit" / "rules.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("rules", []) if isinstance(data, dict) else data
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{path}: no list of rules")
    return entries


def markdown(root):
    root = Path(root)
    for path in sorted(root.rglob("*.md")):
        if ".git" in path.relative_to(root).parts:
            continue
        yield path


def block_ids(root):
    """{(file, block id)} for every generated block under root."""
    found = set()
    for path in markdown(root):
        text = path.read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"<!-- kit:rules:begin id=([A-Za-z0-9._-]+) -->", text):
            found.add((path.relative_to(root).as_posix(), match.group(1)))
    return found


def audit(root):
    root = Path(root)
    entries = load(root)
    problems = []
    run_names, run_scripts = checks_of(root)
    blocks = block_ids(root)
    ids = {}
    for entry in entries:
        rule_id = str(entry.get("id", "")).strip()
        if not rule_id:
            problems.append("an entry has no id")
            continue
        if rule_id in ids:
            problems.append(f"{rule_id}: two entries use the same id")
        ids[rule_id] = entry
        for alias in entry.get("aliases", []) or []:
            if alias in ids:
                problems.append(f"{alias}: alias collides with an id already registered")
            ids[alias] = entry

    rendered_count = bare_count = author_only = project = archive = 0
    projects, author_ids = set(), []
    for entry in entries:
        rule_id = str(entry.get("id", "")).strip()
        placement = str(entry.get("placement", "")).strip()
        if not placement or not set(placement.split("+")) <= PLACEMENTS:
            problems.append(f"{rule_id}: placement {placement!r} is not "
                            f"{' | '.join(sorted(PLACEMENTS))} (or a '+' combination)")
        if not str(entry.get("text", "")).strip():
            problems.append(f"{rule_id}: no text")
        home = str(entry.get("home", "")).strip()
        if not home:
            problems.append(f"{rule_id}: no home")
        elif home == "kit/rules.json":
            author_only += 1
            author_ids.append(rule_id)
        elif PROJECT.match(home):
            project += 1
            projects.add(home.split(":", 1)[1])
        elif home in ("probe", "project"):
            problems.append(f"{rule_id}: home {home!r} names no file")
        else:
            path, _, block = home.partition("#")
            target = root / path
            if not target.is_file():
                problems.append(f"{rule_id}: home {path} does not resolve under {root}")
            elif block and (path, block) not in blocks:
                problems.append(f"{rule_id}: home {path}#{block} names no block in that file")
            elif block:
                rendered_count += 1
            else:
                bare_count += 1
            if path.startswith("archive/"):
                archive += 1
        enforcement = str(entry.get("enforcement", "")).strip()
        if enforcement == "reading-only":
            evidence = str(entry.get("evidence", "")).strip()
            if not evidence:
                problems.append(f"{rule_id}: reading-only with no evidence")
            elif not re.search(r"[A-Z]{1,5}-\d+|\w+/\w+|\d{4}-\d\d-\d\d", evidence):
                problems.append(f"{rule_id}: evidence {evidence!r} names no record, "
                                "path or date to read")
        elif enforcement in run_names or enforcement in run_scripts:
            pass
        elif enforcement:
            problems.append(f"{rule_id}: enforcement {enforcement!r} is no check in "
                            f"ci.py's run list ({', '.join(sorted(run_names))})")
        else:
            problems.append(f"{rule_id}: no enforcement (a check, or reading-only + evidence)")

    # (a) every rule id written in kit text resolves to an entry or an alias
    unresolved = set()
    for path in markdown(root):
        for line_no, line in enumerate(path.read_text(encoding="utf-8",
                                                      errors="replace").splitlines(), 1):
            for match in ID_IN_TEXT.finditer(line):
                token = match.group(0)
                if token in ids:
                    continue
                if len(match.group(2)) == WIDTH[match.group(1)]:
                    unresolved.add(f"{path.relative_to(root).as_posix()}:{line_no}: {token}")
    for item in sorted(unresolved):
        problems.append(f"{item} (no entry)")

    # (d) every block re-renders
    proc = subprocess.run([sys.executable, str(root / "kit" / "render_rules.py"),
                           "--check", "--root", str(root)],
                          capture_output=True, text=True, timeout=120)
    if proc.returncode:
        for line in (proc.stdout + proc.stderr).rstrip().splitlines():
            problems.append(f"render: {line}")

    # (f) every check in the run list compiles; a check that cannot import is caught
    # by the runner as a failed run, but a syntax error must never reach a commit.
    compiled = set()
    for _name, script, _modes, _subject in run_list(root):
        if script in compiled:
            continue
        compiled.add(script)
        source_file = root / "kit" / script
        if not source_file.is_file():
            problems.append(f"run list names kit/{script}; the file is not there")
            continue
        try:
            compile(source_file.read_text(encoding="utf-8"), str(source_file), "exec")
        except SyntaxError as exc:
            problems.append(f"kit/{script} does not compile: {exc}")

    resolved = len(ids)
    print(f"{resolved} ids resolved ({len(entries)} entries + {resolved - len(entries)} "
          f"aliases)")
    print(f"  rendered in blocks: {rendered_count}; prose home, no block yet: {bare_count}; "
          f"author-only (kit/rules.json): {author_only}; "
          f"project: {project} ({', '.join(sorted(projects)) or 'none'}); archive: {archive}")
    if author_only:
        print("  author-only, no kit copy yet: " + " ".join(sorted(author_ids)))
    for problem in problems:
        print(f"FAIL: {problem}")
    print("OK: every rule has one author, a resolving home and a named executor"
          if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="audit kit/rules.json and the blocks")
    parser.add_argument("--audit", action="store_true", required=True,
                        help="run every rule-register mark")
    parser.add_argument("--root", default=str(KIT), help="the tree to audit (default: the kit)")
    args = parser.parse_args(argv)
    try:
        return audit(args.root)
    except (OSError, ValueError, SyntaxError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot audit the rule register: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
