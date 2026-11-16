#!/usr/bin/env python3
"""Audit the kit's rule register: every rule has one author, one home, one executor.

Usage: python3 kit/check_rules.py --audit [--root <tree>] [--project NAME=ROOT ...]

Fails (design-v2 §4.4, C2):
  (a) a rule id in kit text that no entry resolves (directly or as an alias);
  (b) a `home` that does not resolve — a kit file that is not there, a block id no
      file carries, a project file or block that is not there when that project is
      given on the command line, or a project name that is not a name;
  (c) an `enforcement` that names no check in `ci.py`'s run list (the phantom-executor
      case, DV-008: a rule that says CI enforces it when no job does);
  (d) a generated block that does not re-render (`render_rules.py --check`), or an
      entry whose block is gone, or a block with no entries;
  (e) a `reading-only` entry with no evidence line: the record the rule rests on;
  (f) a check in the run list that does not compile (BS1-008: a check that crashes on
      import must not reach a commit as a traceback).
  (g) a clause whose `for` names a home the entry does not have, a home that gets no
      clause, a clause with no text, or a rule with several homes still holding one
      string `text` — the union mechanism stage 2c removes (inflation/out.md §3 O4,
      IN-005). An `enforcement` object's `for` is held to the same homes.

What it cannot see, stated once: the audit tests entries, not prose. A sentence that
overclaims without naming a check is invisible here (§11); `check_claims.py` covers the
"Enforced by …" shape only. A project's tree is not searched for rule ids: a project's
records quote its own two- and three-digit decision and experiment numbers, which are
deliberately not rule ids (§4.14).

Homes: `kit/rules.json` means the JSON is the only author (no copy yet); a bare kit
path is a file whose prose holds the rule and has no block yet; `path#block` is
rendered; `<project>:path` and `<project>:path#block` are a project's files, resolved
under ROOT when `--project NAME=ROOT` is given and shape-checked otherwise (stage 3's
derived registry gives the membership test, DV-006).

Stdlib only, no network. Prints the number of ids resolved (entries + aliases).
"""
import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_rules  # split_home, rules_path: one parser for home, not two

KIT = Path(__file__).resolve().parent.parent
PLACEMENTS = {"KIT-C", "KIT-S", "KIT-R", "PROJECT", "ARCH", "DEL"}
FAMILIES = ("DG", "R", "D", "G", "Q", "K", "E", "V", "B")
WIDTH = {"DG": 3, "R": 3, "D": 3, "G": 3, "Q": 3, "K": 2, "E": 2, "V": 2, "B": 2}
# A rule id resolves only in its family's registered zero-padded width (D-###, K-##):
# a project's own decision and experiment numbers use their own widths and are
# deliberately not rule ids, so kit prose may quote them without a phantom entry
# (design-v2 §4.14's two vocabularies).
WIDTHS = "|".join(r"\d{%d}" % w for w in sorted({WIDTH[f] for f in FAMILIES}))
ID_IN_TEXT = re.compile(r"\b(" + "|".join(FAMILIES) + r")-(" + WIDTHS + r")\b")
PROJECT = re.compile(r"^[a-z][a-z0-9._-]*$")


def run_list(root):
    """ci.py's CHECKS as [(name, script, modes, subject)], read without importing it."""
    source = render_rules.rules_path(root).parent.joinpath("ci.py").read_text(encoding="utf-8")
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
    path = render_rules.rules_path(root)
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


def blocks_in_file(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    return set(re.findall(r"<!-- kit:rules:begin id=([A-Za-z0-9._-]+) -->", text))


def clause_problems(rule_id, entry):
    """The site-scoping marks (stage 2c, O4): every `for` a rendered home, every home a clause.

    A clause tagged for a home the entry does not have renders to nobody and is caught
    here; a home with no clause is a rule withheld from a reader without a record. Only a
    block home renders (a prose home is text in that file, not generated), so the marks
    read block homes. The residual they cannot see is a clause tagged for the wrong home
    of its entry — the audit bounds that to one clause, not the whole rule (IN-020).
    """
    problems = []
    homes = [h for h in render_rules.home_strings(entry) if h and h != "kit/rules.json"]
    rendered = [h for h in homes if render_rules.split_one(h)[3]]
    clauses = render_rules.clauses_of(entry)
    if not clauses or not any(str(text).strip() for text, _ in clauses):
        return [f"{rule_id}: no text"]
    if "clauses" not in entry:
        if len(rendered) > 1:
            problems.append(f"{rule_id}: one text rendered at {len(rendered)} homes (the union "
                            "mechanism; split it into {\"t\", \"for\"} clauses)")
        return problems
    joined = "\n".join(str(text) for text, _ in clauses)
    if joined != str(entry.get("text", "")):
        problems.append(f"{rule_id}: text is not its clauses' join (author each sentence in one "
                        "clause; `text` is checked, never typed)")
    covered = set()
    for number, (text, for_) in enumerate(clauses, 1):
        if not str(text).strip():
            problems.append(f"{rule_id}: clause {number} has no text")
        if for_ is None:
            problems.append(f"{rule_id}: clause {number} has no \"for\"")
            continue
        if not for_:
            problems.append(f"{rule_id}: clause {number} names no home")
        for home in for_:
            if home not in rendered:
                problems.append(f"{rule_id}: clause {number} is for {home!r}, which is no rendered "
                                f"home of this rule ({', '.join(rendered) or 'none'})")
            else:
                covered.add(home)
    for home in rendered:
        if home not in covered:
            problems.append(f"{rule_id}: home {home} gets no clause")
    value = entry.get("enforcement")
    if isinstance(value, dict):
        if not str(value.get("name", "")).strip():
            problems.append(f"{rule_id}: enforcement names no check")
        for_ = value.get("for", [])
        for home in ([for_] if isinstance(for_, str) else for_ or []):
            if home not in rendered:
                problems.append(f"{rule_id}: enforcement is for {home!r}, which is no rendered "
                                "home of this rule")
    return problems


def audit(root, projects):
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

    rendered_count = bare_count = author_only = project_rendered = project_bare = archive = 0
    project_names, author_ids = set(), []
    for entry in entries:
        rule_id = str(entry.get("id", "")).strip()
        placement = str(entry.get("placement", "")).strip()
        if not placement or not set(placement.split("+")) <= PLACEMENTS:
            problems.append(f"{rule_id}: placement {placement!r} is not "
                            f"{' | '.join(sorted(PLACEMENTS))} (or a '+' combination)")
        if not str(entry.get("text", "")).strip():
            problems.append(f"{rule_id}: no text")
        for problem in clause_problems(rule_id, entry):
            if not problem.endswith(": no text"):
                problems.append(problem)
        homes = render_rules.homes_of(entry)
        if not homes or homes == [("none", "", "", "")]:
            problems.append(f"{rule_id}: no home")
        for scope, project, path, block in homes:
            if scope == "none":
                problems.append(f"{rule_id}: no home")
            elif scope == "author":
                author_only += 1
                if rule_id not in author_ids:
                    author_ids.append(rule_id)
            elif scope == "project":
                if not PROJECT.match(project):
                    problems.append(f"{rule_id}: home {entry['home']!r} names no project")
                    continue
                if path.startswith("..") or path.startswith("/"):
                    problems.append(f"{rule_id}: home {entry['home']!r} leaves the project root")
                    continue
                project_names.add(project)
                if block:
                    project_rendered += 1
                else:
                    project_bare += 1
                if project in projects:
                    target = Path(projects[project]) / path
                    if not target.is_file():
                        problems.append(f"{rule_id}: home {path} does not resolve under "
                                        f"{projects[project]}")
                    elif block and block not in blocks_in_file(target):
                        problems.append(f"{rule_id}: home {path}#{block} names no block "
                                        "in that project file")
            else:
                target = root / path
                if not target.is_file():
                    problems.append(f"{rule_id}: home {path} does not resolve under {root}")
                elif block and (path, block) not in blocks:
                    problems.append(f"{rule_id}: home {path}#{block} names no block in "
                                    "that file")
                elif block:
                    rendered_count += 1
                else:
                    bare_count += 1
                if path.startswith("archive/"):
                    archive += 1
        enforcement = render_rules.enforcement_name(entry)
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
    cmd = [sys.executable, str(root / "kit" / "render_rules.py"),
           "--check", "--root", str(root)]
    for name, project_root in sorted(projects.items()):
        cmd += ["--project", f"{name}={project_root}"]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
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
    print(f"  rendered in kit blocks: {rendered_count}; prose home, no block yet: {bare_count}; "
          f"author-only (kit/rules.json): {author_only}; "
          f"project:<name> rendered: {project_rendered}; project prose, no block: {project_bare} "
          f"({', '.join(sorted(project_names)) or 'none'}); archive: {archive}")
    register = render_rules.rules_path(root)
    body = register.read_text(encoding="utf-8")
    print(f"  register {register.name}: {len(body):,} characters, "
          f"{body.count(chr(10))} line(s), {len(entries)} entries — no cap, and no reader per "
          "turn: a session reads it only when it edits a rule")
    if author_only:
        print("  author-only, no kit copy yet: " + " ".join(sorted(author_ids)))
    for problem in problems:
        print(f"FAIL: {problem}")
    print("OK: every rule has one author, a resolving home and a named executor"
          if not problems else f"{len(problems)} problem(s)")
    return 0 if not problems else 1


def project_arg(text):
    if "=" not in text:
        raise argparse.ArgumentTypeError("expected NAME=ROOT")
    name, root = text.split("=", 1)
    if not PROJECT.match(name) or not root:
        raise argparse.ArgumentTypeError("expected NAME=ROOT with a plain project name")
    return name, root


def main(argv=None):
    parser = argparse.ArgumentParser(description="audit kit/rules.json and the blocks")
    parser.add_argument("--audit", action="store_true", required=True,
                        help="run every rule-register mark")
    parser.add_argument("--root", default=str(KIT), help="the tree to audit (default: the kit)")
    parser.add_argument("--project", action="append", type=project_arg, default=[],
                        metavar="NAME=ROOT", help="also resolve this project's homes under ROOT")
    args = parser.parse_args(argv)
    try:
        return audit(args.root, dict(args.project))
    except (OSError, ValueError, SyntaxError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot audit the rule register: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
