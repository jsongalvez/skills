#!/usr/bin/env python3
"""Check a design.md against pathfinder step 8's eight-section contract.

Usage: python3 check_design.py <workdir>/design.md
       python3 check_design.py --constraints <workdir>/design.md

Exit 0 when the document can be handed to the stop rule; 1 with one line per
problem; never another code on a file it can read. The check is structural: it
cannot tell whether a design is good, only whether the step left the artefacts
its later readers need.

What it requires, and why each one exists:

- R21 the eight sections of step 8, in order, none empty: felt problem; the
  reference (the field that already has the shape); the first principle; the
  design by failure class; dead ends; unknowns and decisions; cost; build
  stages. A section out of order is a step skipped or done twice.
- R21 a component that names no mechanism, or names no record that earned it,
  is a wish. Components are read from the design section's table (component |
  mechanism | earned by) or, failing that, from its `### C1 — ...` blocks
  (a `Mechanism` line and at least one record id).
- R21 every build stage ends in something usable and says how its check reads
  the live system back: a stage with no readback line, or a readback line with
  no command, is an activity.
- R09 the decisions table sorts every decision into the owner's or the lead's,
  and answers ends-or-means for each; the stop rule is applied, not quoted.
- R22 an owner decision without an `owner-wait` record and a document status of
  `awaiting-owner`, or no owner decision and a status other than
  `self-approved`, is a design that either hides a decision of his or
  self-approves past one.
- R33 a component that names a failure class (a record of what recurs) carries
  either the construction that removes the class (`fix=construction`) or the
  task that will (`fix=T#`); anything else is the per-case patch the skill
  exists to prevent.
- R21 (`--constraints`) the design's constraint ledger says, for every constraint
  it could have dropped, what the removal test did: the table's columns are
  `constraint | provenance | removal test | observed | disposition`; `observed`
  is not empty; a `keep` row whose test did not run says why; the removal test
  names a command, a path or a quoted observation; the disposition is one of
  `keep | removed | narrowed | changed | refuted`. It is presence-and-shape
  only: it cannot tell whether an observation is honest, which is why the
  review that reads the design re-runs the rows it doubts.
"""
import re
import sys

SECTIONS = (
    ("the felt problem", ("felt problem", "the problem")),
    ("the reference", ("reference",)),
    ("the first principle", ("first principle",)),
    ("the design, by failure class", ("design",)),
    ("dead ends", ("dead end", "dead-end", "rejected", "refused")),
    ("unknowns and decisions", ("unknown",)),
    ("cost", ("cost",)),
    ("build stages", ("build stage", "stages", "stage")),
)
ID = re.compile(r"\b[A-Z]{1,6}(?:#\d+|-\d{1,4})\b")
CLASS = re.compile(r"\bF-[A-Z]{2,}\b")
FIX = re.compile(r"\bfix\s*=\s*`?(construction|T\d+)\b", re.I)
STATUS = re.compile(r"(?im)^\s*(?:[-*]\s*)?\**status\**:?\s*`?"
                    r"(self-approved|awaiting-owner)\b")
HEAD = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
CELL_SPLIT = re.compile(r"(?<!\\)\|")
CONSTRAINT_COLS = ("constraint", "provenance", "removal test", "observed", "disposition")
DISPOSITIONS = ("keep", "removed", "narrowed", "changed", "refuted")


def headings(lines):
    return [(i, len(m.group(1)), m.group(2).strip())
            for i, line in enumerate(lines)
            for m in [HEAD.match(line)] if m]


def level_at(heads, start):
    for i, level, _title in heads:
        if i == start:
            return level
    return 6


def body(lines, heads, start):
    level = level_at(heads, start)
    end = len(lines)
    for i, lv, _t in heads:
        if i > start and lv <= level:
            end = i
            break
    return [(i, lines[i]) for i in range(start + 1, end)]


def filled(rows):
    return [r for r in rows if r[1].strip()]


def table(rows):
    """(header cells, [row cells]) for the first table in rows, else (None, None).

    A table is a run of lines starting with `|`; the second line may be the
    `|---|` rule and is dropped.
    """
    block = []
    for _i, line in rows:
        if line.strip().startswith("|"):
            block.append(line)
        elif block:
            break
    if not block:
        return None, None
    cells = [[c.strip() for c in CELL_SPLIT.split(ln.strip().strip("|"))] for ln in block]
    header = [c.lower() for c in cells[0]]
    body_rows = [c for c in cells[1:] if not all(re.fullmatch(r":?-{2,}:?", x or "-") for x in c)]
    return header, body_rows


def column(header, *names):
    for name in names:
        for i, cell in enumerate(header):
            if name in cell:
                return i
    return None


def ordered_sections(lines, heads, problems):
    """The eight sections, in order, each with content; returns their start indices."""
    found, cursor = [], 0
    for label, keys in SECTIONS:
        pick = None
        for i, _level, title in heads:
            if i <= cursor:
                continue
            low = title.lower()
            if any(k in low for k in keys):
                pick = i
                break
        if pick is None:
            problems.append(f"no section after line {cursor} names {label}")
            found.append(None)
            continue
        if not filled(body(lines, heads, pick)):
            problems.append(f"the section {label} (line {pick + 1}) is empty")
        found.append(pick)
        cursor = pick
    return found


def check_components(lines, heads, start, problems):
    """R21, R33: mechanisms, earning records, and a construction for every class."""
    rows = body(lines, heads, start)
    header, table_rows = table(rows)
    comp = column(header or [], "component") if header else None
    mech = column(header or [], "mechanism") if header else None
    earn = column(header or [], "earned", "earning", "finding", "record") if header else None
    klass = column(header or [], "class", "failure") if header else None
    fix = column(header or [], "fix") if header else None
    if header and comp is not None and mech is not None and earn is not None:
        if not table_rows:
            problems.append("the component table has no rows")
        for n, cells in enumerate(table_rows, start=2):
            name = cells[comp] if comp < len(cells) else ""
            what = cells[mech] if mech < len(cells) else ""
            who = cells[earn] if earn < len(cells) else ""
            row = " | ".join(cells)
            if not name.strip():
                problems.append(f"component table row {n}: no component name")
            if len(what.strip()) < 4:
                problems.append(f"component {name.strip() or n}: names no mechanism")
            if not ID.findall(who):
                problems.append(f"component {name.strip() or n}: names no record that earned it")
            cls = (cells[klass] if klass is not None and klass < len(cells) else "") or \
                  " ".join(CLASS.findall(row))
            if CLASS.search(cls) and not FIX.search(row):
                problems.append(f"component {name.strip() or n}: names a failure class "
                                f"({CLASS.search(cls).group(0)}) with no fix=construction or fix=T#")
        return
    # no table: components written as `### C1 — ...` blocks inside the design section.
    # Only blocks that carry a component id are components; a heading like
    # "### 4.8 What is code-enforced" is a subsection of the design, not one of its parts,
    # and judging it as a component would raise an alarm that is not about the design.
    blocks = [(i, title) for i, _lv, title in heads if start < i < _end(lines, heads, start)]
    with_id = [(i, t) for i, t in blocks if re.search(r"\bC\d+\b", t)]
    blocks = with_id or blocks
    if not blocks:
        problems.append("the design section has neither a component table "
                        "(component | mechanism | earned by) nor ### component blocks")
        return
    for n, (i, title) in enumerate(blocks):
        stop = blocks[n + 1][0] if n + 1 < len(blocks) else _end(lines, heads, start)
        text = "\n".join(lines[i:stop])
        if not re.search(r"(?im)^\s*(?:[-*]\s*)?\**mechanism\b", text):
            problems.append(f"component '{title}': no Mechanism line")
        if not ID.findall(text):
            problems.append(f"component '{title}': names no record that earned it")
        if CLASS.search(text) and not FIX.search(text):
            problems.append(f"component '{title}': names a failure class with no "
                            "fix=construction or fix=T#")


def _end(lines, heads, start):
    level = level_at(heads, start)
    for i, lv, _t in heads:
        if i > start and lv <= level:
            return i
    return len(lines)


def check_decisions(lines, heads, start, problems, document):
    """R09, R22: whose each decision is, ends-or-means, and owner-wait when it is his."""
    rows = body(lines, heads, start)
    header, table_rows = table(rows)
    dec = column(header or [], "decision") if header else None
    whose = column(header or [], "whose", "decision by", "owner") if header else None
    ends = column(header or [], "ends", "means", "kind") if header else None
    status = STATUS.search(document)
    if header is None or dec is None or whose is None:
        problems.append("the unknowns section has no decisions table "
                        "(decision | whose | ends or means)")
        return
    owners = 0
    for n, cells in enumerate(table_rows, start=2):
        row = " | ".join(cells)
        name = cells[dec] if dec < len(cells) else ""
        who = (cells[whose] if whose < len(cells) else "").strip().lower()
        if not name.strip():
            problems.append(f"decisions row {n}: no decision")
        if who not in ("owner", "lead", "you", "me", "mine", "his"):
            problems.append(f"decision '{name.strip() or n}': whose is {who or 'empty'!r}, "
                            "needs owner or lead")
        kind = (cells[ends] if ends is not None and ends < len(cells) else "").strip().lower()
        if not re.match(r"(end|means|stake|cost)", kind):
            problems.append(f"decision '{name.strip() or n}': no ends-or-means answer")
        if who == "owner":
            owners += 1
            if "owner-wait" not in row.lower():
                problems.append(f"decision '{name.strip() or n}': the owner decides it but the "
                                "row names no owner-wait record")
    if owners and (status is None or status.group(1) != "awaiting-owner"):
        problems.append(f"{owners} owner decision(s) but the document's status is "
                        f"{status.group(1) if status else 'unstated'}; it must be awaiting-owner")
    if not owners and status is not None and status.group(1) != "self-approved":
        problems.append("no owner decision but the document says awaiting-owner; "
                        "the stop rule has nothing to wait on")


def check_stages(lines, heads, start, problems):
    """R21: each stage ends in use and reads the live system back."""
    rows = body(lines, heads, start)
    marks = [(i, line) for i, line in rows
             if re.match(r"(?i)^\s*(?:\*\*|#{3,6}\s*)stage\b", line)]
    if not marks:
        problems.append("the build stages section has no `Stage N` block")
        return
    for n, (i, _line) in enumerate(marks):
        stop = marks[n + 1][0] if n + 1 < len(marks) else (rows[-1][0] + 1 if rows else i + 1)
        block = lines[i:stop]
        at = None
        for k, line in enumerate(block):
            m = re.search(r"(?i)\**(readback|check,? live|reads the live)\b", line)
            if m:
                at = k
                block = block[:k] + [line[m.end():]] + block[k + 1:]
                break
        if at is None:
            problems.append(f"stage at line {i + 1}: no readback line (what it reads on the live system)")
            continue
        # the readback may wrap over lines; it ends where the stage's Use line begins
        tail = re.split(r"(?im)^\s*\**Use\b", "\n".join(block[at:]))[0]
        if "`" not in tail and not re.search(
                r"\b(python3|git|gh|curl|npm|make|pytest|bash|sh)\b", tail):
            problems.append(f"stage at line {i + 1}: the readback line names no command")


def constraint_span(lines, heads):
    """(heading index, end) of the first section whose title names Constraints."""
    for i, _level, title in heads:
        if re.search(r"(?i)\bconstraints?\b", title):
            return i, _end(lines, heads, i)
    return None


def constraint_table(lines, span):
    """(header cells, row cells) of the first table under the Constraints heading."""
    return table([(i, lines[i]) for i in range(span[0] + 1, span[1])])


def has_constraints_table(text):
    """True when text has a Constraints heading with a table under it.

    `ci.py` asks this before it runs --constraints, so a file that keeps no ledger
    is not failed for keeping none; the same detector is used in both places so
    the caller and the check cannot disagree about what a ledger is.
    """
    lines = text.splitlines()
    span = constraint_span(lines, headings(lines))
    return span is not None and constraint_table(lines, span)[0] is not None


def names_a_test(cell):
    """A removal test is one backticked command someone can rerun (shape, not wording: BS1-005)."""
    return re.search(r"`[^`]+`", cell) is not None


def check_constraints(lines, heads, problems):
    """--constraints: every ledger row carries an observation and a removal test."""
    span = constraint_span(lines, heads)
    if span is None:
        return False
    header, rows = constraint_table(lines, span)
    if header is None:
        problems.append(f"the Constraints section (line {span[0] + 1}) has no table")
        return True
    pos = {}
    for name in CONSTRAINT_COLS:
        pos[name] = column(header, name)
        if pos[name] is None:
            problems.append(f"the Constraints table has no {name!r} column "
                            f"(needs {' | '.join(CONSTRAINT_COLS)})")
    if any(at is None for at in pos.values()):
        return True

    def cell(cells, name):
        at = pos[name]
        return cells[at].strip() if at < len(cells) else ""

    for n, cells in enumerate(rows, start=2):
        name = cell(cells, "constraint")
        label = name or f"row {n}"
        observed = cell(cells, "observed")
        test = cell(cells, "removal test")
        disposition = cell(cells, "disposition")
        if not name:
            problems.append(f"constraints row {n}: no constraint named")
        if not re.sub(r"[-\u2014\u2013\s]", "", observed):
            problems.append(f"constraint {label}: observed is empty; it must say what the "
                            "removal test did when it ran")
        if not names_a_test(test):
            problems.append(f"constraint {label}: the removal test has no "
                            "backticked command to rerun")
        words = re.findall(r"[A-Za-z]+", disposition)
        word = words[0].lower() if words else ""
        word = "keep" if word == "kept" else word
        if word not in DISPOSITIONS:
            problems.append(f"constraint {label}: disposition {disposition or 'empty'!r} "
                            f"is not one of {' | '.join(DISPOSITIONS)}")
        elif word == "keep" and re.search(r"(?i)\bnot run\b", observed):
            reason = re.sub(r"(?i)\bnot run\b", "", observed)
            if len(re.sub(r"[\W_]", "", reason)) < 10:
                problems.append(f"constraint {label}: kept with the test not run and no "
                                "reason; say why it could not run")
    return True


def check_ledger(path):
    """Read `path` as a constraint ledger; exit 0 only when every row has its shape."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        print(f"FAIL: cannot read {path}: {exc}")
        return 1
    lines = text.splitlines()
    problems = []
    if not check_constraints(lines, headings(lines), problems):
        print(f"OK: {path}: no Constraints ledger to read")
        return 0
    if problems:
        print(f"FAIL: {path}")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"OK: {path}: every Constraints row names an observation, a removal test "
          "and a disposition")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--has-constraints"]:
        # ci.py asks this before it runs --constraints, from a subprocess so that a
        # crash in this file is a failed check, not an import error in the runner
        # (BS1-008). One detector, two callers: the answer is "yes"/"no", never a code.
        if len(argv) != 2:
            sys.exit("usage: python3 check_design.py --has-constraints <workdir>/design.md")
        try:
            with open(argv[1], encoding="utf-8") as fh:
                text = fh.read()
        except (OSError, UnicodeDecodeError) as exc:
            print(f"cannot read {argv[1]}: {exc}")
            return 1
        print("yes" if has_constraints_table(text) else "no")
        return 0
    if argv[:1] == ["--constraints"]:
        if len(argv) != 2:
            sys.exit("usage: python3 check_design.py --constraints <workdir>/design.md")
        return check_ledger(argv[1])
    if len(argv) != 1:
        sys.exit("usage: python3 check_design.py <workdir>/design.md")
    path = argv[0]
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        print(f"FAIL: cannot read {path}: {exc}")
        return 1
    lines = text.splitlines()
    heads = headings(lines)
    problems = []
    if not filled([(i, line) for i, line in enumerate(lines)]):
        print(f"FAIL: {path}: the file is empty")
        return 1
    starts = ordered_sections(lines, heads, problems)
    starts = [s for s in starts if s is not None]
    if len(starts) == len(SECTIONS):
        check_components(lines, heads, starts[3], problems)
        check_decisions(lines, heads, starts[5], problems, text)
        check_stages(lines, heads, starts[7], problems)
    if problems:
        print(f"FAIL: {path}")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"OK: {path}: eight sections in order, "
          f"{len(heads)} headings, components and stages read the live system back")
    return 0


if __name__ == "__main__":
    sys.exit(main())
