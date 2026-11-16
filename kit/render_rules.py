#!/usr/bin/env python3
"""Render the kit's rules from their one author into every kit file that reads them.

Usage:
  python3 kit/render_rules.py --write [--root <tree>]
  python3 kit/render_rules.py --check [--root <tree>]

`kit/rules.json` holds one statement per rule (C1, design-v2 §4.3). A kit file that
carries rules holds them between two markers and nowhere else:

  <!-- kit:rules:begin id=<block> -->
  - **K-02** <the statement, verbatim from rules.json>
  <!-- kit:rules:end -->

An entry's `home` names where its statement is read: `path` (the file has no block, the
statement is prose there and is not rendered yet), `path#block` (rendered into that
block), `project:<name>` (the instance lives in a project; stage 2b writes those
files) or `kit/rules.json` (the kit has no copy yet: the JSON is the only author).
A rule with a check also states its executor in the block, so `check_claims.py` can
hold the claim to the run list (DV-020).

`--check` re-renders from the current `rules.json` and fails on any difference, naming
each file that differs; it also fails a block with no entries and an entry whose block
does not exist — a rendered copy that nothing re-renders is the drift this removes
(F-DRIFT-COPY, DV-009). `ci.py` runs it against the kit's staged index, not the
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


def load(root):
    """The rule entries from <root>/kit/rules.json (a list, or {"rules": [...]})."""
    path = Path(root) / "kit" / "rules.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data.get("rules", []) if isinstance(data, dict) else data
    if not isinstance(entries, list):
        raise ValueError(f"{path}: no list of rules")
    return entries


def split_home(entry):
    """(path, block) for one entry's home; block is "" when the file has no block."""
    home = str(entry.get("home", "")).strip()
    if "#" in home:
        path, block = home.split("#", 1)
        return path, block
    return home, ""


def sort_key(entry):
    """Block order: `order` when a rule's place in the file is not its id order, else id.

    Ids sort naturally (R-021 before R-101, K-05 before K-13); a rule that must stay
    where the file had it carries an explicit `order` (blind-spots' "three rules"
    section leads with level-triggered, as its heading always has).
    """
    rule_id = entry["id"]
    head, _, tail = rule_id.partition("-")
    number = NUM.match(tail)
    return (int(entry.get("order", 50)), head, int(number.group(1)) if number else 0, tail)


def line_for(entry):
    """One rendered bullet: the id, the verbatim statement, and its executor if it has one.

    The statement keeps the source's own line breaks (a paragraph stays a paragraph, a
    list inside a rule stays a list): continuation lines are indented two spaces so
    markdown keeps them inside the bullet. Rendering moves text; it never reflows it.
    """
    lines = [line.rstrip() for line in str(entry.get("text", "")).strip().splitlines()]
    lines = [line for line in lines if line.strip()]
    first = lines[0].strip() if lines else ""
    if first.startswith("- "):
        first = first[2:].strip()
    line = f"- **{entry['id']}** {first}"
    for cont in lines[1:]:
        line += "\n  " + cont.strip()
    enforcement = str(entry.get("enforcement", "")).strip()
    if enforcement and enforcement != "reading-only":
        line += f" — Enforced by `{enforcement}`."
    return line


def rendered(entries):
    """({(path, block): [entries]}, [entries whose home has no block])."""
    blocks, bare = {}, []
    for entry in entries:
        path, block = split_home(entry)
        if not path or path.startswith("project:") or path == "kit/rules.json":
            continue
        if block:
            blocks.setdefault((path, block), []).append(entry)
        else:
            bare.append(entry)
    return blocks, bare


def body_for(entries):
    return "\n".join(line_for(e) for e in sorted(entries, key=sort_key))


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


def render(root, write):
    """Render every block under root; return (rc, report lines, number of blocks)."""
    root = Path(root)
    entries = load(root)
    groups, bare = rendered(entries)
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
            body = body_for(groups[(rel, block)])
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


def main(argv=None):
    parser = argparse.ArgumentParser(description="render kit/rules.json into its kit files")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="write every block")
    mode.add_argument("--check", action="store_true", help="fail when a block differs")
    parser.add_argument("--root", default=str(KIT), help="the tree to render (default: the kit)")
    args = parser.parse_args(argv)
    try:
        problems, changes, count = render(args.root, args.write)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot render rules: {exc}")
        return 1
    for problem in problems:
        print(f"FAIL: {problem}")
    for change in changes:
        print(("DRIFT: " if args.check else "WROTE: ") + change)
    if problems:
        return 1
    if args.check and changes:
        return 1
    verb = "wrote" if args.write else "checked"
    print(f"OK: {verb} {count} block(s) from {args.root}/kit/rules.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
