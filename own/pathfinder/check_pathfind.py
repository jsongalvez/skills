#!/usr/bin/env python3
"""Check a pathfinder.md for the sections its later steps read.

Usage: python3 check_pathfind.py <workdir>/pathfinder.md

Exit 0 when the file carries the star, felt problem, readings, analogies and
first-principle sections, and the analogies table clears its bar: every shape
has at least five fields from at least three families, every row has a source
(a URL or "my inference") and the field's own term for its mechanism
(`concept`), and every shape (one per sub-problem) has one best fit with
where it breaks here and a URL.

The check is deliberately structural: it cannot tell whether an analogy is
faithful to its source. It sees a step that left no artefact, which is the
failure it exists for.
"""
import re
import sys

REQUIRED = (
    ("star and stop rule", ("star",)),
    ("felt problem", ("felt problem", "problem")),
    ("readings", ("reading",)),
    ("analogies", ("analog",)),
    ("first principle", ("first principle",)),
)

COLUMNS = ("shape", "family", "field", "concept", "mechanism", "condition", "break", "source", "verdict")
EMPTY = ("", "-", "n/a", "tbd", "?")


def headings(lines):
    """[(line index, level, title)] for every markdown heading."""
    out = []
    for i, line in enumerate(lines):
        m = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if m:
            out.append((i, len(m.group(1)), m.group(2).strip()))
    return out


def find_section(heads, keywords):
    for i, level, title in heads:
        low = title.lower()
        if any(k in low for k in keywords):
            return i, level
    return None, None


def section_lines(lines, start, level, heads):
    end = len(lines)
    for i, lv, _t in heads:
        if i > start and lv <= level:
            end = i
            break
    return [ln for ln in lines[start + 1:end] if ln.strip()]


def table(lines):
    """First table whose header carries every required column; (header, rows)."""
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


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: python3 check_pathfind.py <workdir>/pathfinder.md")
    path = sys.argv[1]
    try:
        text = open(path, encoding="utf-8").read()
    except OSError as exc:
        sys.exit(f"FAIL: cannot read {path}: {exc}")
    lines = text.splitlines()
    heads = headings(lines)
    problems = []

    for label, keywords in REQUIRED:
        start, level = find_section(heads, keywords)
        if start is None:
            problems.append(f"no section heading names the {label}")
        elif not section_lines(lines, start, level, heads):
            problems.append(f"the {label} section is empty")

    analog_start, analog_level = find_section(heads, ("analog",))
    rows = []
    if analog_start is not None:
        header, raw = table(section_lines(lines, analog_start, analog_level, heads))
        if header is None:
            problems.append("no analogy table with the columns: " + " | ".join(COLUMNS))
        else:
            idx = {k: next(i for i, h in enumerate(header) if k in h) for k in COLUMNS}
            for n, cells in enumerate(raw, start=2):
                if len(cells) < len(header):
                    problems.append(f"table row {n}: {len(cells)} cells, header has {len(header)}")
                    continue
                row = {k: cells[i] for k, i in idx.items()}
                for k in COLUMNS:
                    if row[k].strip().lower() in EMPTY:
                        problems.append(f"table row {n}: empty {k}")
                rows.append(row)
            if not rows:
                problems.append("the analogy table has no rows")
            by_shape = {}
            for row in rows:
                shape = row["shape"].strip("*` ")
                by_shape.setdefault(shape, []).append(row)
            for shape, rs in by_shape.items():
                families = {r["family"].strip().lower() for r in rs}
                if len(rs) < 5:
                    problems.append(f'shape "{shape}": {len(rs)} rows, needs at least 5')
                if len(families) < 3:
                    problems.append(f'shape "{shape}": {len(families)} families, needs at least 3')
                fits = [r for r in rs if "best fit" in r["verdict"].lower()]
                if not fits:
                    problems.append(f'shape "{shape}": no row with verdict "best fit"')
                for r in fits:
                    if not r["break"].strip():
                        problems.append(f'shape "{shape}": best fit "{r["field"]}" has no breaks here')
                    if "http" not in r["source"]:
                        problems.append(
                            f'shape "{shape}": best fit "{r["field"]}" has no URL source '
                            "(my inference cannot be the best fit)"
                        )

    if problems:
        print(f"FAIL: {path}")
        for p in problems:
            print(f"  - {p}")
        sys.exit(1)

    shapes = {r["shape"].strip("*` ") for r in rows}
    fits = [r for r in rows if "best fit" in r["verdict"].lower()]
    print(f"OK: {path}: {len(rows)} analogy rows, {len(shapes)} shapes, {len(fits)} best fit")


if __name__ == "__main__":
    main()
