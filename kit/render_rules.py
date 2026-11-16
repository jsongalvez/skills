#!/usr/bin/env python3
"""Render the kit's rules from their one author into every file that reads them.

Usage:
  python3 kit/render_rules.py --write [--root <tree>] [--project NAME=ROOT ...]
  python3 kit/render_rules.py --check [--root <tree>] [--project NAME=ROOT ...]

`kit/rules.json` holds one statement per rule (C1, design-v2 §4.3). A kit file that
carries rules holds them between two markers and nowhere else:

  <!-- kit:rules:begin id=<block> -->
  - **K-02** <the statement, verbatim from rules.json>
  <!-- kit:rules:end -->

A statement is `text`, one string, rendered at every home of a rule one reader reads. An
entry two readers read instead carries `clauses`, each `{"t": <text>, "for": [<home>...]}`
— the site-scoped form
(stage 2c, inflation/out.md §3 O4). A clause is rendered only at the homes its `for`
names, and every home of the entry is written out: two readers with different needs
means two clauses, not one text rendered twice, and one text at N homes is how a union
of both files' sentences gets into every file (IN-005, IN-019). The audit holds every
`for` to a real home of its entry and every home to at least one clause.

`enforcement` is metadata: a bare name is never rendered. `{"name": …, "for": [<home>…]}`
renders `— Enforced by `<name>`.` at those homes only, because a register field that says
what enforces a rule is reader-visible text and must be chosen per reader, not appended
to every copy (IN-009: `check_design.py` was appended to two rules it cannot see).

An entry's `home` names where its statement is read:
  `path`               a kit file whose prose holds the rule and has no block yet;
  `path#block`         rendered into that block of that kit file;
  `<project>:path`     the same, in a project's file (no block: prose home);
  `<project>:path#block`  rendered into that block of that project file;
  `kit/rules.json`     the kit has no copy yet: the JSON is the only author.
A project is named on the command line as `--project NAME=ROOT`; without it only the
kit is rendered, exactly as stage 2a did. The same entry may be homed in a kit file and
in a project file only by being rendered in both — the copy is generated text, never a
hand copy (design-v2 §4.3, stage 2b).

A rule with a check also states its executor in the block, so `check_claims.py` can
hold the claim to the run list (DV-020).

`--check` re-renders from the current `rules.json` and fails on any difference, naming
each file that differs; it also fails a block with no entries and an entry whose block
does not exist — a rendered copy that nothing re-renders is the drift this removes
(F-DRIFT-COPY, DV-009). `ci.py` runs it against the kit's staged index, not their
working tree, so a staged edit is seen (DV-004).

Stdlib only, no network (design-v2 §4.1, constraint 13).
"""
import argparse
import json
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
BEGIN = re.compile(r"<!-- kit:rules:begin id=([A-Za-z0-9._-]+) -->")
END = "<!-- kit:rules:end -->"
NUM = re.compile(r"(\d+)")
SCOPES = ("kit", "project", "author", "none")


def rules_path(root):
    """The register: <root>/kit/rules.json when the root is a kit, else this kit's."""
    root_path = Path(root) / "kit" / "rules.json"
    return root_path if root_path.is_file() else KIT / "kit" / "rules.json"


def load(root):
    """The rule entries from the register (a list, or {"rules": [...]})."""
    path = rules_path(root)
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("rules", []) if isinstance(data, dict) else data
    if not isinstance(entries, list):
        raise ValueError(f"{path}: no list of rules")
    return entries


def split_one(home):
    """(scope, project, path, block) for one home string.

    scope is "kit" (a kit file), "project" (a project file named before the colon),
    "author" (kit/rules.json) or "none" (no home at all).
    """
    home = str(home).strip()
    if not home:
        return ("none", "", "", "")
    if home == "kit/rules.json":
        return ("author", "", home, "")
    if ":" in home:
        project, rest = home.split(":", 1)
        path, _, block = rest.partition("#")
        return ("project", project, path, block)
    path, _, block = home.partition("#")
    return ("kit", "", path, block)


def home_strings(entry):
    """The `home` value as a list of raw home strings (one entry may have several)."""
    home = entry.get("home", "")
    return [str(h) for h in home] if isinstance(home, list) else [str(home)]


def homes_of(entry):
    """Every home of one entry: `home` is a string, or a list when two files read it.

    The same entry rendered in two files is generated text, not a drift: one author,
    two rendered copies, both re-rendered by this tool (design-v2 §4.3, stage 2b).
    """
    return [split_one(h) for h in home_strings(entry)]


def clauses_of(entry):
    """[(text, homes or None)] for one entry: None means every home (`text`, unscoped).

    `text` stays the entry's whole statement, a string, for a rule one reader reads; a
    `clauses` list of `{"t": …, "for": [<home>…]}` is the site-scoped form (stage 2c,
    O4), and then `text` is their join — the audit holds the two equal, so each
    sentence is authored once (in a clause) and the join is checked, not typed.
    """
    if "clauses" not in entry:
        return [(str(entry.get("text", "")), None)]
    out = []
    for clause in entry.get("clauses") or []:
        if isinstance(clause, str):
            out.append((clause, None))
            continue
        if not isinstance(clause, dict):
            continue
        for_ = clause.get("for")
        if isinstance(for_, str):
            for_ = [for_]
        out.append((str(clause.get("t", "")), for_))
    return out


def text_for(entry, home):
    """The statement this home reads: its clauses, in register order."""
    picked = []
    for text, for_ in clauses_of(entry):
        if for_ is None or home in for_:
            picked.append(text)
    return "\n".join(picked)


def enforcement_name(entry):
    """The check an entry names, or "" — `reading-only` says no check exists."""
    value = entry.get("enforcement", "")
    if isinstance(value, dict):
        value = value.get("name", "")
    return str(value or "").strip()


def enforcement_homes(entry):
    """The homes that render `— Enforced by …`; none by default (IN-009)."""
    value = entry.get("enforcement", "")
    if not isinstance(value, dict):
        return []
    for_ = value.get("for", [])
    return [for_] if isinstance(for_, str) else [str(h) for h in for_ or []]


def split_home(entry):
    """The first home of one entry, for callers that need one."""
    return homes_of(entry)[0]


def sort_key(entry, block=""):
    """Block order: `order` when a rule's place in the file is not its id order, else id.

    Ids sort naturally (R-021 before R-101, K-05 before K-13); a rule that must stay
    where the file had it carries an explicit `order` — an int for every block, or
    {block: int} when two blocks read the same entry in different places (blind-spots'
    "three rules" section leads with level-triggered, as its heading always has).
    """
    rule_id = entry["id"]
    head, _, tail = rule_id.partition("-")
    number = NUM.match(tail)
    order = entry.get("order", 50)
    if isinstance(order, dict):
        order = order.get(block, 50)
    return (int(order), head, int(number.group(1)) if number else 0, tail)


def line_for(entry, home=""):
    """One rendered bullet: the id, this home's clauses, and its executor if it has one.

    The statement keeps the source's own line breaks (a paragraph stays a paragraph, a
    list inside a rule stays a list): continuation lines are indented two spaces so
    markdown keeps them inside the bullet, and a blank line in the source breaks the
    paragraph inside the bullet instead of collapsing into the previous line (register
    granularity, stage 4: an entry's `text` can hold one paragraph per unit). Rendering
    moves text; it never reflows it.
    The executor is appended only where `enforcement.for` names this home (IN-009).
    """
    lines = [line.rstrip() for line in text_for(entry, home).strip().splitlines()]
    first = next((line.strip() for line in lines if line.strip()), "")
    if first.startswith("- "):
        first = first[2:].strip()
    line = f"- **{entry['id']}** {first}"
    blank = False
    for cont in lines[1:]:
        if not cont.strip():
            blank = True
            continue
        line += ("\n\n  " if blank else "\n  ") + cont.strip()
        blank = False
    enforcement = enforcement_name(entry)
    if enforcement and enforcement != "reading-only" and home in enforcement_homes(entry):
        line += f" — Enforced by `{enforcement}`."
    return line


def rendered(entries, scope, project=""):
    """({(path, block): [entries]}, [entries in this scope whose home has no block])."""
    blocks, bare = {}, []
    for entry in entries:
        for kind, name, path, block in homes_of(entry):
            if kind != scope or (scope == "project" and name != project):
                continue
            if block:
                blocks.setdefault((path, block), []).append(entry)
            else:
                bare.append(entry)
    return blocks, bare


def body_for(entries, block="", path="", project=""):
    home = f"{path}#{block}" if block else path
    if project and block:
        home = f"{project}:{home}"
    return "\n".join(line_for(e, home) for e in sorted(entries, key=lambda e: sort_key(e, block)))


def blocks_in(text):
    """[(block id, begin offset, body start, body end, indent)] for every block in text."""
    found = []
    for match in BEGIN.finditer(text):
        end = text.find(END, match.end())
        line_start = text.rfind("\n", 0, match.start()) + 1
        indent = text[line_start:match.start()]
        if end < 0:
            found.append((match.group(1), match.start(), match.end(), -1, indent))
            continue
        found.append((match.group(1), match.start(), match.end(), end, indent))
    return found


def tilde_files(root, skip=(".git",)):
    """Every markdown file under root, minus the skipped directory names."""
    root = Path(root)
    out = []
    for path in sorted(root.rglob("*.md")):
        if any(part in skip for part in path.relative_to(root).parts):
            continue
        out.append(path)
    return out


def render(root, write, scope="kit", project=""):
    """Render every block of this scope under root; return (problems, changes, count)."""
    root = Path(root)
    entries = load(root)
    groups, bare = rendered(entries, scope, project)
    homes = {f"{path}#{block}": rules for (path, block), rules in groups.items()}
    problems, changes = [], []
    seen = set()

    for path in tilde_files(root):
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(root).as_posix()
        blocks = blocks_in(text)
        if not blocks:
            continue
        if not text.count(END) == len(blocks):
            problems.append(f"{rel}: a kit:rules:begin marker has no kit:rules:end")
        new_text, at = text, 0
        for block, begin, start, end, indent in blocks:
            key = f"{rel}#{block}"
            seen.add(key)
            if end < 0:
                problems.append(f"{rel}: block {block} has no end marker")
                continue
            if (rel, block) not in groups:
                problems.append(f"{rel}: block {block} has no rules in rules.json "
                                "(an empty generated block is drift waiting to happen)")
                continue
            body = body_for(groups[(rel, block)], block, rel, project)
            want = "\n" + "".join((indent + line if line else line) + "\n"
                                  for line in body.splitlines()) + indent
            have = text[start:end]
            if have == want:
                continue
            changes.append(f"{rel}: block {block} differs from rules.json")
            if write:
                new_text = new_text[:at + start] + want + new_text[at + end:]
                at += len(want) - len(have)
        if write and new_text != text:
            path.write_text(new_text, encoding="utf-8")

    for key in sorted(homes):
        if key not in seen:
            path, block = key.split("#", 1)
            problems.append(f"{path}: no block id={block} (named by {len(homes[key])} rule(s))")
    return problems, changes, len(seen)


def project_arg(text):
    """(--project NAME=ROOT) -> (name, root)."""
    if "=" not in text:
        raise argparse.ArgumentTypeError("expected NAME=ROOT")
    name, root = text.split("=", 1)
    if not re.match(r"^[a-z][a-z0-9._-]*$", name) or not root:
        raise argparse.ArgumentTypeError("expected NAME=ROOT with a plain project name")
    return name, root


def main(argv=None):
    parser = argparse.ArgumentParser(description="render kit/rules.json into its files")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="write every block")
    mode.add_argument("--check", action="store_true", help="fail when a block differs")
    parser.add_argument("--root", default=str(KIT), help="the kit tree to render (default: the kit)")
    parser.add_argument("--project", action="append", type=project_arg, default=[],
                        metavar="NAME=ROOT", help="also render this project's homes under ROOT")
    args = parser.parse_args(argv)
    targets = [("kit", "", Path(args.root))] + [("project", name, Path(root))
                                                for name, root in args.project]
    failed = False
    for scope, project, root in targets:
        name = project or "the kit"
        try:
            problems, changes, count = render(root, args.write, scope, project)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"FAIL: cannot render rules for {name}: {exc}")
            return 1
        for problem in problems:
            print(f"FAIL: {problem}")
        for change in changes:
            print(("DRIFT: " if args.check else "WROTE: ") + change)
        if problems or (args.check and changes):
            failed = True
            continue
        verb = "wrote" if args.write else "checked"
        print(f"OK: {verb} {count} block(s) in {name} from {rules_path(root)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
