#!/usr/bin/env python3
"""Check a pathfinder run file for the sections its later steps read.

Usage:
    python3 check_pathfind.py WORKDIR            # reads WORKDIR/pathfinder.md
    python3 check_pathfind.py path/to/pathfinder.md
    python3 check_pathfind.py FILE --min-rows 5 --min-families 3

Exit 0 when the file has the Goal, Problem, Shapes, Fields and First principle
sections, and the Fields table clears its bar: each shape (sub-problem) has at
least --min-rows rows from at least --min-families families, every row has a
source (a URL or "my inference") and the field's own term for its mechanism
(`concept`), and each shape has one "best fit" row with a URL and a non-empty
"breaks here".

Exit 1 when a check fails (each failure is printed). Exit 2 on a usage error
or an unreadable file.

The check is structural: it cannot tell whether an analogy is faithful to its
source. It catches a step that left nothing on disk. Python 3.8+, stdlib only.
"""
import argparse
import os
import re
import sys

# (label, heading keywords): a section passes when any heading contains a keyword.
REQUIRED = (
    ("goal", ("goal",)),
    ("problem", ("problem",)),
    ("shapes", ("shape", "reading")),
    ("fields", ("field", "analog")),
    ("first principle", ("first principle",)),
)

COLUMNS = ("shape", "family", "field", "concept", "mechanism", "condition", "break", "source", "verdict")
EMPTY = ("", "-", "n/a", "tbd", "?")


def headings(lines):
    """[(line index, level, lowercased title)] for every markdown heading."""
    out = []
    for i, line in enumerate(lines):
        m = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if m:
            out.append((i, len(m.group(1)), m.group(2).strip().lower()))
    return out


def find_section(heads, keywords, exclude=()):
    for i, level, title in heads:
        if any(k in title for k in keywords) and not any(x in title for x in exclude):
            return i, level
    return None, None


def section_lines(lines, start, level, heads):
    end = len(lines)
    for i, lv, _t in heads:
        if i > start and lv <= level:
            end = i
            break
    return [ln for ln in lines[start + 1:end] if ln.strip()]


def find_table(lines):
    """First table whose header carries every required column: (header, rows)."""
    blocks, cur = [], []
    for ln in lines:
        if ln.strip().startswith("|"):
            cur.append(ln)
        elif cur:
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    for block in blocks:
        header = [c.strip().lower() for c in block[0].strip().strip("|").split("|")]
        if all(any(k in h for h in header) for k in COLUMNS):
            rows = []
            for ln in block[1:]:
                cells = [c.strip() for c in ln.strip().strip("|").split("|")]
                if cells and all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                    continue
                rows.append(cells)
            return header, rows
    return None, None


def check(text, min_rows, min_families):
    lines = text.splitlines()
    heads = headings(lines)
    problems = []

    for label, keywords in REQUIRED:
        # "first principle" must not satisfy the "problem"/"field" searches by accident.
        exclude = ("first principle",) if label != "first principle" else ()
        start, level = find_section(heads, keywords, exclude)
        if start is None:
            problems.append(f"no heading names the {label} section (e.g. '## {label.capitalize()}')")
        elif not section_lines(lines, start, level, heads):
            problems.append(f"the {label} section is empty")

    rows = []
    start, level = find_section(heads, ("field", "analog"), ("first principle",))
    if start is not None:
        header, raw = find_table(section_lines(lines, start, level, heads))
        if header is None:
            problems.append("the fields section has no table with the columns: " + " | ".join(COLUMNS))
        else:
            idx = {k: next(i for i, h in enumerate(header) if k in h) for k in COLUMNS}
            for n, cells in enumerate(raw, start=1):
                if len(cells) < len(header):
                    problems.append(f"table row {n}: {len(cells)} cells, header has {len(header)}")
                    continue
                row = {k: cells[i] for k, i in idx.items()}
                for k in COLUMNS:
                    if row[k].strip().lower() in EMPTY:
                        problems.append(f"table row {n}: empty '{k}'")
                rows.append(row)
            if not rows:
                problems.append("the fields table has no rows")
            by_shape = {}
            for row in rows:
                by_shape.setdefault(row["shape"].strip("*` "), []).append(row)
            for shape, rs in by_shape.items():
                families = {r["family"].strip().lower() for r in rs}
                if len(rs) < min_rows:
                    problems.append(f'shape "{shape}": {len(rs)} rows, needs at least {min_rows}')
                if len(families) < min_families:
                    problems.append(f'shape "{shape}": {len(families)} families, needs at least {min_families}')
                fits = [r for r in rs if "best fit" in r["verdict"].lower()]
                if not fits:
                    problems.append(f'shape "{shape}": no row with verdict "best fit"')
                for r in fits:
                    if "http" not in r["source"]:
                        problems.append(f'shape "{shape}": best fit "{r["field"]}" needs a URL source '
                                        "(\"my inference\" cannot be the best fit)")
    return problems, rows


def main():
    ap = argparse.ArgumentParser(description="Check a pathfinder run file (pathfinder.md).")
    ap.add_argument("path", help="the run file, or the work directory that holds pathfinder.md")
    ap.add_argument("--min-rows", type=int, default=5, help="rows per shape in the fields table (default 5)")
    ap.add_argument("--min-families", type=int, default=3, help="distinct families per shape (default 3)")
    args = ap.parse_args()

    path = args.path
    if os.path.isdir(path):
        path = os.path.join(path, "pathfinder.md")
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"error: cannot read {path}: {exc.strerror}", file=sys.stderr)
        sys.exit(2)

    problems, rows = check(text, args.min_rows, args.min_families)
    if problems:
        print(f"FAIL: {path}")
        for p in problems:
            print(f"  - {p}")
        sys.exit(1)
    shapes = {r["shape"].strip("*` ") for r in rows}
    print(f"OK: {path}: {len(rows)} field rows, {len(shapes)} shapes")


if __name__ == "__main__":
    main()
