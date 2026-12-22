#!/usr/bin/env python3
"""Check a 4-phase design/pathfind run file for the sections its later phases read.

Usage:
    python3 check_pathfind.py WORKDIR            # reads WORKDIR/pathfinder.md
    python3 check_pathfind.py path/to/pathfinder.md
    python3 check_pathfind.py WORKDIR --phase 2   # only what phases 1-2 write (--step alias supported)
    python3 check_pathfind.py WORKDIR --exit      # a routed or early exit
    python3 check_pathfind.py FILE --min-families 3
    python3 check_pathfind.py --past "the goal in words"   # earlier runs and plans to read first

Headings: ## Frame (or ## Goal / ## Problem), ## Shapes, ## Fields, ## First Principle, ## Options, ## Overturn,
## Handoff (or a sibling design.md) (a heading passes when it contains a matching keyword).

--phase N (default 4, whole run; --step N accepted as alias) requires the sections phases 1..N write:
  Phase 1: Frame (or Goal / Problem) + 'Past runs searched:' line
  Phase 2: Shapes + Fields table (columns, min-families, optional min-rows, best-fit URL, venue monoculture, Coverage boundary)
           + First Principle with watcher, falsifier and goal test results
  Phase 3: Options (bar written above first option + 'status quo' option)
  Phase 4: Overturn (also required in any mode when design.md exists beside the run file)
           + executable handoff (## Handoff / ## Build Handoff / ## Design, or a non-empty sibling design.md):
             Decision, Constraints with evidence or 'untested'/'unknown', First build slice + live acceptance check
             (template: ../references/handoff.md)

--exit checks the 'Past runs searched:' line and validates any sections already present.
--fast-track (or a 'Fast-track: <tests/checks that settle it>' line) is the short path for restores and
cheap reversible fixes: like --exit, plus the Fast-track line must name the settling tests.
An empty sibling design.md always fails.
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
    ("first principle", ("principle",), 2),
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

HEAD_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
LABEL_LINE = re.compile(r"^(?P<indent>\s*)(?:[>|]\s*)*(?:[-*+]\s+|\d+[.)]\s+)?(?P<label>[^:\n]{1,80}?)\s*:\s*(?P<val>.*)$")
PLACEHOLDER = re.compile(r"^(?:(?:tbd|todo|pending|n/a|\?+|\.\.\.)(?:\W.*)?|-+|none|unknown|<[^>]*>)$", re.I | re.S)
FIRST_PRINCIPLE_TESTS = ("watcher", "falsifier", "goal")
FAST_TRACK = re.compile(r"^[\s#>*_`|-]*fast[- ]track\b[^:\n]*:\s*(.*)$", re.I)
FAST_TRACK_EVIDENCE = re.compile(
    r"`[^`]+`|\b(?:test|tests|unittest|pytest|check|checks|verify|spec|script)\b|\.(?:py|ts|js|sh|tla|go|rs)\b",
    re.I,
)
CONSTRAINT_EVIDENCE = re.compile(
    r"https?://|\breceipt\b|\bmeasured\b|\bobserved\b|\btested\b|\buntested\b|"
    r"\bunknown\b|\bran\b|\.(?:md|jsonl?|py|log|txt|csv|tsv)\b",
    re.I,
)
CONSTRAINT_EVIDENCE_PENDING = re.compile(r"\bevidence\s+(?:pending|tbd|todo|none|missing)\b", re.I)
LIVE_CHECK_SYSTEM = re.compile(r"https?://|\blive\b|\brunning\b|\bprod(uction)?\b|\bdeployed\b|\bstaging\b|\be2e\b", re.I)
UNIT_ONLY_CMD = re.compile(r"^(?:python3?\s+-m\s+unittest|pytest|jest|vitest|go\s+test|cargo\s+test)\b", re.I)
TRIVIAL_NOOP_CMD = re.compile(r"^(?:/(?:usr/)?bin/)?(?:echo|printf|true|:|sleep|pwd|whoami|date|uname)\b", re.I)
ENV_PREFIX_RE = re.compile(
    r"^(?:[A-Za-z_][A-Za-z0-9_]*=\S+\s+|(?:command|builtin|env|exec|nohup|time|sudo)\s+|timeout\s+\S+\s+)+"
)
ACCEPTANCE_OUTCOME = re.compile(
    r"(?:->|<=|>=|==|!=|\b(?:shows?|returns?|outputs?|prints?|renders?|writes?|creates?|emits?|exits?|exit\s+\d|"
    r"status|200|201|204|404|500|http|fails?|passes?|matches?|alerts?|errors?|logs?|rows?|files?|artifacts?|"
    r"counts?|latenc(?:y|ies)|appears?|visible|opens?|serves?|responds?|verif(?:y|ies|ied)|confirms?|asserts?|checks?)\b)",
    re.I,
)
BULLET_LINE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.+)$")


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


def _clean(value):
    return re.sub(r"[*_`]", "", value or "").strip()


def filled(value):
    """True when a recorded value is more than a placeholder (TBD, n/a, ?, ...)."""
    text = _clean(value).rstrip(".")
    return bool(text) and not PLACEHOLDER.match(text)


def _label_matches(raw_label, patterns):
    norm = re.sub(r"\s+", " ", _clean(raw_label).lower()).strip(" :-")
    for pat in patterns:
        if isinstance(pat, re.Pattern):
            if pat.fullmatch(norm):
                return True
        elif norm == pat:
            return True
    return False


def labeled(lines, patterns):
    """Text recorded under the first heading or 'Label: value' line matching patterns; None when absent."""
    for i, ln in enumerate(lines):
        h = HEAD_RE.match(ln)
        if h:
            if _label_matches(h.group(2), patterns):
                level, body = len(h.group(1)), []
                for nxt in lines[i + 1:]:
                    m = HEAD_RE.match(nxt)
                    if m and len(m.group(1)) <= level:
                        break
                    body.append(nxt)
                return "\n".join(x for x in body if x.strip())
            continue
        m = LABEL_LINE.match(ln)
        if m and _label_matches(m.group("label"), patterns):
            indent, body = len(m.group("indent").expandtabs()), [m.group("val")]
            for nxt in lines[i + 1:]:
                if not nxt.strip():
                    continue
                if HEAD_RE.match(nxt) or len(nxt.expandtabs()) - len(nxt.expandtabs().lstrip()) <= indent:
                    break
                body.append(nxt)
            return "\n".join(body).strip()
    return None


def _non_test_principle_text(body):
    """Return joined prose in First Principle outside Watcher/Falsifier/Goal labeled blocks."""
    test_pats = tuple(
        p for t in FIRST_PRINCIPLE_TESTS for p in (t, f"{t} test", f"{t} result", f"{t} check")
    )
    kept = []
    i = 0
    while i < len(body):
        ln = body[i]
        h = HEAD_RE.match(ln)
        if h:
            if _label_matches(h.group(2), test_pats):
                level = len(h.group(1))
                i += 1
                while i < len(body):
                    nxt_h = HEAD_RE.match(body[i])
                    if nxt_h and len(nxt_h.group(1)) <= level:
                        break
                    i += 1
                continue
            i += 1
            continue
        m = LABEL_LINE.match(ln)
        if m and _label_matches(m.group("label"), test_pats):
            indent = len(m.group("indent").expandtabs())
            i += 1
            while i < len(body):
                nxt = body[i]
                if not nxt.strip():
                    i += 1
                    continue
                if HEAD_RE.match(nxt) or len(nxt.expandtabs()) - len(nxt.expandtabs().lstrip()) <= indent:
                    break
                i += 1
            continue
        kept.append(ln.strip())
        i += 1
    return "\n".join(x for x in kept if x)


def check_first_principle(body):
    """Problems with a First Principle section: a substantive principle plus watcher, falsifier and goal results."""
    problems = []
    explicit = labeled(body, ("principle", "first principle", "statement", "claim", "core principle"))
    if explicit is not None:
        has_principle = filled(explicit)
    else:
        has_principle = filled(_non_test_principle_text(body))
    if not has_principle:
        problems.append(
            "the first principle section states no substantive principle "
            "(write the principle itself or 'Principle: <statement>', not only watcher/falsifier/goal labels)"
        )
    for test in FIRST_PRINCIPLE_TESTS:
        pats = (test, f"{test} test", f"{test} result", f"{test} check")
        if not filled(labeled(body, pats)):
            problems.append(f"the first principle section records no {test} test result "
                            f"(write '{test.capitalize()}: <what the test showed>')")
    return problems


def _split_constraint_items(constraints):
    """Split a Constraints block into individual constraint entries so every critical constraint is checked."""
    lines = [ln for ln in (constraints or "").splitlines() if ln.strip()]
    has_bullets = any(BULLET_LINE.match(ln) for ln in lines)
    raw_items = []
    if has_bullets:
        cur = []
        for ln in lines:
            m = BULLET_LINE.match(ln)
            if m:
                if cur:
                    raw_items.append(" ".join(cur).strip())
                cur = [m.group(1).strip()]
            elif cur:
                cur.append(ln.strip())
            elif not ln.strip().endswith(":"):
                raw_items.append(ln.strip())
        if cur:
            raw_items.append(" ".join(cur).strip())
    else:
        raw_items = [ln.strip() for ln in lines]
    items = []
    for entry in raw_items:
        parts = [p.strip() for p in re.split(r";\s+", entry) if p.strip()]
        items.extend(parts or [entry])
    return [x for x in items if x]


def _is_real_path_cmd(cmd):
    """True when a shell snippet runs at least one real-path command (not unit-only or trivial echo/true)."""
    subcmds = re.split(r"\s*(?:&&|\|\||;|\|)\s*", cmd.strip())
    for raw in subcmds:
        s = ENV_PREFIX_RE.sub("", raw.strip())
        if not s:
            continue
        if UNIT_ONLY_CMD.match(s) or TRIVIAL_NOOP_CMD.match(s):
            continue
        return True
    return False


def _is_live_acceptance(text):
    cmds = re.findall(r"`([^`]+)`", text)
    prose = re.sub(r"`[^`]+`", " ", text).strip()
    if cmds:
        if not any(_is_real_path_cmd(c) for c in cmds):
            return False
        # Must name an observable outcome in prose alongside the real-path command.
        return bool(ACCEPTANCE_OUTCOME.search(prose)) and len(re.findall(r"[A-Za-z0-9]+", prose)) >= 2
    return bool(LIVE_CHECK_SYSTEM.search(text) and ACCEPTANCE_OUTCOME.search(text))


def check_handoff(text, where):
    """Problems with an executable build handoff: decision, evidenced constraints, first slice + live check."""
    lines = text.splitlines()
    problems = []
    if not filled(labeled(lines, ("decision", "chosen", "chosen option", "chosen direction"))):
        problems.append(f"the handoff ({where}) records no 'Decision: <chosen option>'")
    constraints = labeled(lines, ("constraints", "constraint", "critical constraints", "accepted constraints"))
    if not filled(constraints):
        problems.append(f"the handoff ({where}) records no 'Constraints:' (critical constraints)")
    else:
        for item in _split_constraint_items(constraints):
            if CONSTRAINT_EVIDENCE_PENDING.search(item) or not CONSTRAINT_EVIDENCE.search(item):
                problems.append(
                    f"the handoff ({where}) constraints carry no evidence for {item!r}; "
                    "cite a source/receipt or mark it 'untested'/'unknown'"
                )
    slice_ = labeled(lines, ("first build slice", "first slice", "build slice 1", "slice 1"))
    if not filled(slice_):
        problems.append(f"the handoff ({where}) records no 'First build slice:'")
    accept = labeled(lines, ("acceptance check", "live acceptance check", "acceptance"))
    if accept is None and slice_:
        m = re.search(r"(?:live\s+)?acceptance(?:\s+check)?\s*:\s*(.+)", slice_, re.I)
        accept = m.group(1) if m else None
    if not filled(accept):
        problems.append(f"the handoff ({where}) first build slice has no 'Acceptance check:'")
    elif not _is_live_acceptance(accept):
        problems.append(
            f"the handoff ({where}) acceptance check is not live: name a real-path `command` or live behaviour "
            "and its observable outcome on the running system (not a bare unit-test runner or `echo`)"
        )
    return problems


def find_handoff(heads):
    for i, level, title in heads:
        if "handoff" in title or (level >= 2 and title.strip(" :") == "design"):
            return i, level
    return None, None


def check(text, min_rows, min_families, phase=4, exit_=False, design_exists=False, max_host_share=DEFAULT_MAX_HOST_SHARE,
          step=None, design_text=None, fast_track=False):
    if step is not None:
        phase = step
    lines = text.splitlines()
    heads = headings(lines)
    problems = []
    design_exists = design_exists or design_text is not None

    marker = next((m.group(1) for m in map(FAST_TRACK.match, lines) if m), None)
    valid_fast_track = filled(marker) and bool(FAST_TRACK_EVIDENCE.search(marker or ""))
    if fast_track and not valid_fast_track:
        problems.append("fast-track needs a 'Fast-track: <tests/checks that settle it>' line naming a concrete test or check")
    elif marker is not None and not valid_fast_track:
        problems.append("fast-track line names no settling test/check (write 'Fast-track: <tests/checks that settle it>')")
    fast_track = fast_track or valid_fast_track
    short = exit_ or fast_track

    for label, keywords, writer in REQUIRED:
        exclude = ("first principle", "handoff") if label != "first principle" else ()
        start, level = find_section(heads, keywords, exclude)
        required = (not short and writer <= phase) or (label == "overturn" and design_exists)
        if start is None:
            if required:
                problems.append(f"no heading names the {label} section (e.g. '## {label.title()}')")
        elif not section_lines(lines, start, level, heads):
            problems.append(f"the {label} section is empty")
        elif label == "options":
            problems += check_options(section_lines(lines, start, level, heads))
        elif label == "first principle":
            problems += check_first_principle(section_lines(lines, start, level, heads))

    start, level = find_handoff(heads)
    if design_text is not None and not design_text.strip():
        problems.append("design.md beside the run file is empty; write the handoff (references/handoff.md) "
                        "or delete the empty file")
    elif start is not None and design_text is not None:
        inline_probs = check_handoff("\n".join(section_lines(lines, start, level, heads)), "## Handoff")
        design_probs = check_handoff(design_text, "design.md")
        if inline_probs and design_probs:
            problems += design_probs
    elif start is not None:
        problems += check_handoff("\n".join(section_lines(lines, start, level, heads)), "## Handoff")
    elif design_text is not None:
        problems += check_handoff(design_text, "design.md")
    elif not short and phase >= 4:
        problems.append("no executable handoff: add '## Handoff' (Decision, Constraints with evidence or "
                        "untested/unknown, First build slice + Acceptance check) or a sibling design.md")

    if not any(PAST_RUNS.match(ln) for ln in lines):
        problems.append("no 'Past runs searched: <runs and plans found on this goal, what they settled>' line; "
                        "search earlier plans before Phase 1 (candidates listed below)")

    rows = []
    start, level = find_section(heads, ("field", "analog"), ("first principle",))
    if start is not None and (short or phase < 2) and not any(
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
                if min_rows > 0 and len(rs) < min_rows:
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
    ap.add_argument("--min-rows", type=int, default=0, help="optional minimum rows per shape in the fields table (default 0, no row quota)")
    ap.add_argument("--min-families", type=int, default=3, help="distinct families per shape (default 3)")
    ap.add_argument("--max-host-share", type=float, default=DEFAULT_MAX_HOST_SHARE,
                    help=f"max fraction of per-shape Fields URL rows from one host or aclanthology/arxiv (default {DEFAULT_MAX_HOST_SHARE})")
    ap.add_argument("--phase", "--step", dest="phase", type=int, default=4, choices=range(0, 5), metavar="N",
                    help="require only the sections phases 1..N write (default 4, the whole run)")
    ap.add_argument("--exit", action="store_true", dest="exit_",
                    help="a routed or early exit: check Past runs searched and any present sections")
    ap.add_argument("--fast-track", action="store_true", dest="fast_track",
                    help="a restore or cheap reversible fix settled by the tests on its 'Fast-track:' line")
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

    design_path = os.path.join(os.path.dirname(os.path.abspath(path)), "design.md")
    design_text = None
    if os.path.exists(design_path):
        with open(design_path, encoding="utf-8", errors="replace") as fh:
            design_text = fh.read()
    problems, rows = check(text, args.min_rows, args.min_families, args.phase, args.exit_,
                           max_host_share=args.max_host_share, design_text=design_text, fast_track=args.fast_track)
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
