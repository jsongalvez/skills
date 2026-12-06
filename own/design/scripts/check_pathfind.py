#!/usr/bin/env python3
"""Check a 4-phase design/pathfind run file for the sections its later phases read.

Usage:
    python3 check_pathfind.py WORKDIR            # reads WORKDIR/pathfinder.md
    python3 check_pathfind.py path/to/pathfinder.md
    python3 check_pathfind.py WORKDIR --phase 2   # only what phases 1-2 write (--step alias supported)
    python3 check_pathfind.py WORKDIR --exit      # a routed or early exit
    python3 check_pathfind.py FILE --min-rows 5 --min-families 3
    python3 check_pathfind.py --past "the goal in words"   # earlier runs and plans to read first

Headings: ## Frame (or ## Goal / ## Problem), ## Shapes, ## Fields, ## Options, ## Overturn
(a heading passes when it contains a matching keyword).

--phase N (default 4, whole run; --step N accepted as alias) requires the sections phases 1..N write:
  Phase 1: Frame (or Goal / Problem) + 'Past runs searched:' line
  Phase 2: Shapes + Fields table (columns, min-rows, min-families, best-fit URL, venue monoculture, Coverage boundary)
  Phase 3: Options (bar written above first option + 'status quo' option)
  Phase 4: Overturn (also required in any mode when design.md exists beside the run file)

--exit checks the 'Past runs searched:' line and validates any sections already present.
Exit 1 when a check fails; exit 2 on usage error or unreadable/empty file.
Python 3.8+, stdlib only.
"""
import argparse
import os
import re
import sys

# (label, heading keywords, phase that writes it): a section passes when any heading contains a keyword.
REQUIRED = (
    ("frame", ("frame", "goal", "problem"), 1),
    ("shapes", ("shape", "reading"), 2),
    ("fields", ("field", "analog"), 2),
    ("options", ("option", "direction"), 3),
    ("overturn", ("overturn",), 4),
)
BAR_WORDS = ("bar", "criteri", "kill")
OPTION_LINE = re.compile(r"^\s*(\||[-*+]\s|\d+[.)]\s)")
PAST_RUNS = re.compile(r"^[\s#>*_`|-]*past (runs|plans)( searched)?\b\W*\S", re.I)
PAST_NAMES = ("pathfinder.md", "route.md", "design.md")

COLUMNS = ("shape", "family", "field", "concept", "mechanism", "condition", "break", "source", "verdict")
EMPTY = ("", "-", "n/a", "tbd", "?")
COVERAGE_BOUNDARY = re.compile(r"coverage\s+(boundary|matrix)", re.I)
COVERAGE_STATUS = re.compile(r"\b(searched[- ]hits|searched[- ]empty|not[- ]searched|unindexed|inaccessible)\b", re.I)
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
RAW_URL_RE = re.compile(r"https?://[^\s)\]>]+")
REDIRECT_HOSTS = {"vertexaisearch.cloud.google.com", "www.google.com", "google.com"}
ACADEMIC_MONOCULTURE_HOSTS = {"aclanthology.org", "arxiv.org"}
DEFAULT_MAX_HOST_SHARE = 0.65


def extract_hosts(cell):
    """Return normalized effective source hosts from a Fields source cell."""
    hosts = []
    seen_urls = set()
    for label, url in MD_LINK_RE.findall(cell):
        seen_urls.add(url)
        m = re.match(r"https?://([^/:?#]+)", url, re.I)
        host = m.group(1).lower().removeprefix("www.") if m else ""
        if host in REDIRECT_HOSTS:
            lm = re.search(r"\b([a-z0-9-]+(?:\.[a-z0-9-]+)+)\b", label.lower())
            host = lm.group(1).removeprefix("www.") if lm else ""
        if host:
            hosts.append(host)
    for url in RAW_URL_RE.findall(cell):
        if url in seen_urls:
            continue
        m = re.match(r"https?://([^/:?#]+)", url, re.I)
        if m:
            h = m.group(1).lower().removeprefix("www.")
            if h not in REDIRECT_HOSTS:
                hosts.append(h)
    return hosts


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


def check_options(body):
    """Problems with an Options section: bar above the first option, a status quo option."""
    problems = []
    first_option = next((i for i, ln in enumerate(body)
                         if OPTION_LINE.match(ln) and not any(w in ln.lower() for w in BAR_WORDS)),
                        len(body))
    bar = next((i for i, ln in enumerate(body) if any(w in ln.lower() for w in BAR_WORDS)), None)
    if bar is None:
        problems.append("the options section has no bar (a line naming the criteria, bar or kill signs)")
    elif bar > first_option:
        problems.append("the options bar is written below the first option; write it above, before scoring")
    if not any(re.search(r"status[- ]quo", ln, re.I) for ln in body):
        problems.append('the options section has no "status quo" option')
    return problems


def check(text, min_rows, min_families, phase=4, exit_=False, design_exists=False, max_host_share=DEFAULT_MAX_HOST_SHARE, step=None):
    if step is not None:
        phase = step
    lines = text.splitlines()
    heads = headings(lines)
    problems = []

    for label, keywords, writer in REQUIRED:
        exclude = ("first principle",) if label != "first principle" else ()
        start, level = find_section(heads, keywords, exclude)
        required = (not exit_ and writer <= phase) or (label == "overturn" and design_exists)
        if start is None:
            if required:
                problems.append(f"no heading names the {label} section (e.g. '## {label.capitalize()}')")
        elif not section_lines(lines, start, level, heads):
            problems.append(f"the {label} section is empty")
        elif label == "options":
            problems += check_options(section_lines(lines, start, level, heads))

    if not any(PAST_RUNS.match(ln) for ln in lines):
        problems.append("no 'Past runs searched: <runs and plans found on this goal, what they settled>' line; "
                        "search earlier plans before Phase 1 (candidates listed below)")

    rows = []
    start, level = find_section(heads, ("field", "analog"), ("first principle",))
    if start is not None and (exit_ or phase < 2) and not any(
            ln.strip().startswith("|") for ln in section_lines(lines, start, level, heads)):
        start = None  # a Fields heading with no table yet is not checked before phase 2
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
                                        '("my inference" cannot be the best fit)')
                shape_hosts = [hs[0] for r in rs if (hs := extract_hosts(r["source"]))]
                if len(shape_hosts) >= 3:
                    counts = {}
                    for h in shape_hosts:
                        counts[h] = counts.get(h, 0) + 1
                    top_host, top_n = max(counts.items(), key=lambda kv: kv[1])
                    if top_n / len(shape_hosts) > max_host_share:
                        problems.append(f'shape "{shape}": venue monoculture ({top_n}/{len(shape_hosts)} URL rows, '
                                        f'{top_n / len(shape_hosts):.0%} > {max_host_share:.0%}, from \'{top_host}\'); '
                                        "search sibling domains, contrasting paradigms, or practitioner custodians")
                    acad_n = sum(1 for h in shape_hosts if h in ACADEMIC_MONOCULTURE_HOSTS)
                    if acad_n / len(shape_hosts) > max_host_share:
                        problems.append(f'shape "{shape}": academic venue monoculture ({acad_n}/{len(shape_hosts)} URL rows, '
                                        f'{acad_n / len(shape_hosts):.0%} > {max_host_share:.0%}, from aclanthology.org/arxiv.org); '
                                        "broaden to sibling disciplines, standards, or practitioner/code sources")
            fields_body = section_lines(lines, start, level, heads)
            fields_text = "\n".join(fields_body)
            has_coverage = bool(COVERAGE_BOUNDARY.search(fields_text) and COVERAGE_STATUS.search(fields_text))
            if not has_coverage:
                problems.append("the fields section has no populated 'Coverage boundary:' "
                                "(record at least one explicit status: searched-hits, searched-empty, not-searched, or unindexed/inaccessible)")
    return problems, rows


def words(text):
    return {w for w in re.findall(r"[a-z]{5,}", text.lower())}


def past_runs(root, skip, text):
    """Folders under root holding earlier run files or plans, most words shared with text first."""
    mine, found = words(text), {}
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x not in ("node_modules", "vendor", "own")]
        for f in files:
            full = os.path.join(d, f)
            if f.lower() in PAST_NAMES and os.path.abspath(d) != os.path.dirname(skip):
                with open(full, encoding="utf-8", errors="replace") as fh:
                    head = fh.read(6000)
                title = next((ln.strip() for ln in head.splitlines() if ln.startswith("#")), "")
                score = len(mine & words(head))
                if score > found.get(d, (-1,))[0]:
                    found[d] = (score, title)
    return sorted(((s, d, t) for d, (s, t) in found.items()), reverse=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", nargs="?", help="the run file, or the work directory that holds pathfinder.md")
    ap.add_argument("--past", metavar="TEXT", help="list earlier run and plan folders sharing most words with TEXT")
    ap.add_argument("--min-rows", type=int, default=5, help="rows per shape in the fields table (default 5)")
    ap.add_argument("--min-families", type=int, default=3, help="distinct families per shape (default 3)")
    ap.add_argument("--max-host-share", type=float, default=DEFAULT_MAX_HOST_SHARE,
                    help=f"max fraction of per-shape Fields URL rows from one host or aclanthology/arxiv (default {DEFAULT_MAX_HOST_SHARE})")
    ap.add_argument("--phase", "--step", dest="phase", type=int, default=4, choices=range(0, 5), metavar="N",
                    help="require only the sections phases 1..N write (default 4, the whole run)")
    ap.add_argument("--exit", action="store_true", dest="exit_",
                    help="a routed or early exit: check Past runs searched and any present sections")
    args = ap.parse_args()

    root = os.environ.get("DESIGN_ROOT") or os.environ.get("PATHFIND_ROOT") or os.getcwd()
    if args.past:
        for _s, folder, title in past_runs(root, "", args.past)[:15]:
            print(f"{folder}: {title[:100]}")
        return
    if not args.path:
        ap.error("give the run file or its work directory, or --past TEXT")
    path = args.path
    if os.path.isdir(path):
        path = os.path.join(path, "pathfinder.md")
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        print(f"error: cannot read {path}: {exc.strerror}", file=sys.stderr)
        sys.exit(2)
    if not text.strip():
        print(f"error: {path} is empty; run the check after the write that fills it finishes",
              file=sys.stderr)
        sys.exit(2)

    design_exists = os.path.exists(os.path.join(os.path.dirname(os.path.abspath(path)), "design.md"))
    problems, rows = check(text, args.min_rows, args.min_families, args.phase, args.exit_, design_exists, args.max_host_share)
    if problems:
        print(f"FAIL: {path}")
        for p in problems:
            print(f"  - {p}")
        if any("Past runs searched" in p for p in problems):
            for _s, folder, title in past_runs(root, os.path.abspath(path), text)[:15]:
                print(f"    {folder}: {title[:100]}")
        sys.exit(1)
    shapes = {r["shape"].strip("*` ") for r in rows}
    print(f"OK: {path}: {len(rows)} field rows, {len(shapes)} shapes")


if __name__ == "__main__":
    main()
