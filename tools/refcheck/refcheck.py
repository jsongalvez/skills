#!/usr/bin/env python3
"""Block a commit whose docs or skills point at something that is not there.

Reads the whole staged tree, so deleting a file (or an entire top-level folder) exposes every link to it.
No exemption list.

  links        relative Markdown paths and anchors resolve; repo-relative `paths/...` resolve
  references   every tracked skill reference is reachable from a routed root
  --corpus-map report index-derived provenance, inventory, edges, orphans, and term collisions
  frontmatter  own/<name>/SKILL.md says name: <name>, with a description (<=1024 chars) every harness can load
  router       own/principles/SKILL.md links every other skill outside comments and code fences
  portable     nothing under own/ runs a script by a path relative to this repo. Agents read skills
               from other projects, where that path does not exist
"""
import argparse
from bisect import bisect_right
from collections import namedtuple
import html
import json
import os
import posixpath
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROUTER = "own/principles/SKILL.md"
COMPOSITION = "own/dispatch/composition.json"
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)
CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
INLINE_TOKEN = re.compile(CODE.pattern + r"|<!--|`+")
FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})(.*)$")
HEADING = re.compile(r"^ {0,3}(?:>[ \t]*)*#{1,6}(?:[ \t]+|$)(.*)$")
SETEXT = re.compile(r" {0,3}(?:=+|-+)[ \t]*")
THEMATIC = re.compile(r" {0,3}(?:(?:\*[ \t]*){3,}|(?:_[ \t]*){3,}|(?:-[ \t]*){3,})")
QUOTE = re.compile(r"[ \t]*>[ \t]?")
CONTAINER = re.compile(r"[ \t]*(?:(?P<quote>>)[ \t]?|(?:[-+*]|[0-9]{1,9}[.)])(?:[ \t]+|$))")
TABLE = re.compile(r"[ \t]*\|")
TABLE_RULE = re.compile(r"\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?")
CELL_SPLIT = re.compile(r"(?<!\\)\|")
EMPHASIS = re.compile(r"(?<!\w)(_+)(?=\S)(.+?)(?<=\S)\1(?!\w)")
TAG = re.compile(r"""</?([a-z][\w:-]*)(?:\s+(?:"[^"]*"|'[^']*'|[^"'<>])*)?\s*/?>""", re.I)
ATTRIBUTE = re.compile(r"""([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'<>]+))""")
DEST = r"(?:(?:<(?P<angle>[^<>\n]+)>)|(?P<bare>(?:\\.|[^\s()<>\\]|\([^()\n]*\))+))"
TITLE = r"""(?:[ \t\n]+(?:"[^"]*"|'[^']*'|\([^\n)]*\)))?[ \t\n]*"""
LABEL = r"\[(?P<label>(?:\\.|[^\]\\\n])*)\]"
INLINE_DEST = re.compile(r"\([ \t\n]*" + DEST + TITLE + r"\)")
DEFINITION = re.compile(r" {0,3}" + LABEL + r":[ \t]*" + DEST + TITLE)
REFERENCE_LABEL = re.compile(r"\[((?:\\.|[^\[\]\\\n])*)\]")
BRACKETS = re.compile(r"\\[^\n]|!?\[|\]")
EXTERNAL = re.compile(r"(?:[a-z][a-z0-9+.-]*:|//)", re.I)
REFERENCE_PATH = re.compile(r"own/[^/]+/references/.+\.md")
KEYWORDS = {term: re.compile(rf"(?<!\w){re.escape(term)}(?:s)?(?!\w)", re.I)
            for term in ("evidence tier", "fail-closed", "owner sign-off", "prior art",
                         "proof ladder", "ratchet", "unknown", "whole-corpus")}
Page = namedtuple("Page", "lines anchors links")
MarkdownLine = namedtuple("MarkdownLine", "number visible prose comments")
Link = namedtuple("Link", "line target path anchor image")
LinkSpan = namedtuple("LinkSpan", "start label_start label_end end target image")
REPO_PATH = re.compile(r"`((?:\.\./|[\w.-]+/)[\w./-]*)`")
PLACEHOLDER = re.compile(r"[*<>{}$|\\]|(^|/)[A-Z](/|$)")
NAME = re.compile(r"[a-z0-9-]{1,64}")
REPO_COMMAND = re.compile(
    r"(?:\b(?:python3?|bash|sh|node|uv\s+run)\s+(?:\./)?(?:tools|scripts|hooks|own/[\w-]+/scripts)/"
    r"|\b(?:bash|sh)\s+(?:\./)?install\.sh\b|\./install\.sh\b)"
)


def parse_frontmatter(text):
    """Parse flat YAML frontmatter scalars, including folded/literal multi-line blocks (`>` / `|`)."""
    front = FRONTMATTER.match(text or "")
    if not front:
        return None
    meta = {}
    lines = front.group(1).splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^(\w+):(?:\s*(.*))?$", lines[i])
        if not m:
            i += 1
            continue
        key = m.group(1)
        raw = (m.group(2) or "").rstrip()
        if raw in (">", ">-", ">+", "|", "|-", "|+") or raw == "":
            block = []
            j = i + 1
            while j < len(lines) and (lines[j].startswith((" ", "\t")) or not lines[j].strip()):
                block.append(lines[j].strip())
                j += 1
            val = " ".join(s for s in block if s)
            meta[key] = (raw or "block", val)
            i = j
        else:
            cont = [raw]
            j = i + 1
            while j < len(lines) and lines[j].startswith((" ", "\t")):
                cont.append(lines[j].strip())
                j += 1
            full = " ".join(cont)
            meta[key] = (full, full)
            i = j
    return meta


def match_containers(text, active):
    """Consume only the prefix of the already-open containers."""
    pos = 0
    frames = []
    for frame in active:
        if frame is None:
            quote = QUOTE.match(text, pos)
            if not quote:
                break
            pos = quote.end()
        else:
            end = pos
            column = len(text[:pos].expandtabs(4))
            target = column + frame
            while end < len(text) and text[end] in " \t" and column < target:
                column += 4 - column % 4 if text[end] == "\t" else 1
                end += 1
            if column < target:
                break
            pos = end
        frames.append(frame)
    return pos, frames


def container_start(text, active=()):
    """A quote frame is None; a list frame is its continuation width in columns.

    Only prose can be lazy. A line with some (but not all) quote markers or
    an explicit new item opens a different paragraph.
    """
    pos, frames = match_containers(text, active)
    continued = len(frames) == len(active) or frames.count(None) in (0, active.count(None))
    while (marker := CONTAINER.match(text, pos)) and not THEMATIC.fullmatch(text[pos:]):
        if marker["quote"]:
            frames.append(None)
        else:
            frames.append(len(text[:marker.end()].expandtabs(4)) - len(text[:pos].expandtabs(4)))
        pos = marker.end()
        continued = False
    return pos, active if continued else tuple(frames), continued


def paragraph_break(text):
    return (not text.strip() or FENCE.match(text) or HEADING.match(text) or SETEXT.fullmatch(text)
            or THEMATIC.fullmatch(text) or TABLE.match(text) or DEFINITION.fullmatch(text))


def continued_code_end(raw_lines, line, delimiter, containers):
    """Code spans can continue only within the same paragraph as the opener."""
    for n in range(line + 1, len(raw_lines)):
        raw = raw_lines[n]
        start, _, continued = container_start(raw, containers)
        if not continued or paragraph_break(raw[start:]):
            break
        for marker in re.finditer(r"`+", raw[start:]):
            if marker[0] == delimiter:
                return n, start + marker.end()
    return None


def markdown_lines(text):
    """Keep aligned visible text, link-scanning text, and inserted comment gaps."""
    front = FRONTMATTER.match(text)
    front_lines = front[0].count("\n") if front else 0
    raw_lines = text.splitlines()
    fence = ""
    commenting = False
    code_end = None
    containers = ()
    for i, raw in enumerate(raw_lines):
        n = i + 1
        if fence:
            start, frames = match_containers(raw, containers)
            # A fence cannot lazily continue outside its containing quote/list.
            # A blank line may still belong to a list even without its indent.
            enclosed = len(frames) == len(containers) or (
                not raw[start:].strip() and None not in containers[len(frames):])
            if enclosed:
                marker = FENCE.match(raw[start:])
                if marker and marker[1].startswith(fence) and not marker[2].strip():
                    fence = ""
                    containers = ()
                else:
                    yield MarkdownLine(n, raw, None, ())
                continue
            fence = ""
            containers = ()
        if n <= front_lines:
            yield MarkdownLine(n, raw, None, ())
            continue
        if code_end and i < code_end[0]:
            yield MarkdownLine(n, raw, "", ())
            continue
        start, frame, _ = container_start(raw, containers)
        body = raw[start:]
        marker = FENCE.match(body)
        if marker and not commenting:
            fence = marker[1]
            containers = frame
            continue

        pos = code_end[1] if code_end else 0
        code_end = None
        visible, prose, comments = [raw[:pos]], [" " * pos], []
        width = pos

        def append(part, *, code=False, comment=False):
            nonlocal width
            if comment:
                comments.append(width)
            visible.append(part)
            prose.append(" " * len(part) if code else part)
            width += len(part)

        while pos < len(raw):
            if commenting:
                end = raw.find("-->", pos)
                if end < 0:
                    break
                commenting = False
                pos = end + 3
                continue
            match = INLINE_TOKEN.search(raw, pos)
            if not match:
                append(raw[pos:])
                break
            append(raw[pos:match.start()])
            pos = match.end()
            if match[1]:
                append(match[0], code=True)
            elif match[0] == "<!--":
                commenting = True
                append(" ", comment=True)
            else:
                if not paragraph_break(body):
                    code_end = continued_code_end(raw_lines, i, match[0], frame)
                if code_end:
                    append(raw[match.start():], code=True)
                    break
                append(match[0])
        # Keep code spans for executable-instruction checks, not as graph edges.
        visible = "".join(visible)
        start, frame, _ = container_start(visible, containers)
        containers = () if paragraph_break(visible[start:]) else frame
        yield MarkdownLine(n, visible, "".join(prose), tuple(comments))


def reference_key(label):
    return " ".join(label.split()).casefold()


def link_spans(text, definitions):
    """Scan one prose paragraph; keep source offsets for graph edges and labels for headings."""
    openers = []
    pos = 0
    last_link = -1
    while token := BRACKETS.search(text, pos):
        pos = token.end()
        if token[0] in ("[", "!["):
            openers.append(token)
        elif token[0] == "]" and openers:
            opening = openers.pop()
            image = opening[0] == "!["
            if not image and opening.start() < last_link:
                continue  # Links may contain images, but may not contain another link.
            suffix = INLINE_DEST.match(text, pos)
            if suffix:
                target = suffix["angle"] or suffix["bare"]
            elif definitions:
                suffix = REFERENCE_LABEL.match(text, pos)
                label = suffix if suffix and suffix[1] else REFERENCE_LABEL.fullmatch(
                    text, opening.end() - 1, pos)
                target = definitions.get(reference_key(label[1])) if label else None
            else:
                target = None
            if target is not None:
                if suffix:
                    pos = suffix.end()
                if not image:
                    last_link = opening.start()
                yield LinkSpan(opening.start(), opening.end(), token.start(), pos, target, image)


def plain_heading(parts, definitions):
    # Recognize syntax before removing any comment gap. Keep that gap's source
    # offset through link removal so inline emphasis can recognize its boundary.
    chunks, masks, comments = [], [], set()
    offset = 0
    for line, left, right in parts:
        chunks.append(line.visible[left:right])
        masks.append(line.prose[left:right])
        comments.update(offset + n - left for n in line.comments if left <= n < right)
        offset += right - left + 1
    text = " ".join(chunks)
    skip = set()
    for span in link_spans(" ".join(masks), definitions):
        skip.update(range(span.start, span.label_start))
        skip.update(range(span.label_end, span.end))
    keep = [n for n in range(len(text)) if n not in skip]
    text = "".join(text[n] for n in keep)
    comments = {i for i, n in enumerate(keep) if n in comments}

    def emit(left, right, omit):
        return "".join(text[n] for n in range(left, right) if n not in omit)

    def inline_markup(left, right):
        omit = set(comments)
        for tag in TAG.finditer(text, left, right):
            omit.update(range(tag.start(), tag.end()))
        # Underscores in a word are literal; matched emphasis delimiters are not.
        for match in EMPHASIS.finditer(text[left:right]):
            omit.update(range(left + match.start(1), left + match.end(1)))
            omit.update(range(left + match.end(2), left + match.end()))
        return html.unescape(emit(left, right, omit)).replace("*", "").replace("~", "")

    rendered = []
    start = 0
    for code in CODE.finditer(text):
        rendered.extend((inline_markup(start, code.start()), emit(code.start(2), code.end(2), comments)))
        start = code.end()
    rendered.append(inline_markup(start, len(text)))
    return "".join(rendered)


def heading_anchors(lines, definitions):
    """GitHub heading slugs from rendered text, with per-document collision numbering."""
    used = set()
    next_suffix = {}
    para = []
    for row in lines:
        line, prose = row.visible, row.prose
        opening = HEADING.match(line) if prose else None
        if opening and prose.lstrip().startswith(("#", ">")):
            heading = re.sub(r"[ \t]+#+[ \t]*$", "", opening[1])
            parts = [(row, opening.start(1), opening.start(1) + len(heading))]
        elif prose and para and SETEXT.fullmatch(line):
            parts = para
        else:
            cut, _, _ = container_start(line)
            if not prose or cut or line.startswith(("    ", "\t")) or paragraph_break(line):
                para = []
            else:
                para.append((row, len(line) - len(line.lstrip()), len(line.rstrip())))
            continue
        para = []
        plain = plain_heading(parts, definitions).strip().lower()
        base = "".join("-" if c == " " else c for c in plain
                       if c in " -_" or unicodedata.category(c)[0] in "LMN")
        slug = base
        if base in used:
            suffix = next_suffix.get(base, 1)
            while f"{base}-{suffix}" in used:
                suffix += 1
            slug = f"{base}-{suffix}"
            next_suffix[base] = suffix + 1
        used.add(slug)

    # Explicit attributes are independent of the heading slug numbering.
    for tag in TAG.finditer("\n".join(row.prose or "" for row in lines)):
        for attr in ATTRIBUTE.finditer(tag[0]):
            key = attr[1].lower()
            if key == "id" or (key == "name" and tag[1].lower() == "a"):
                used.add(html.unescape(next(v for v in attr.groups()[1:] if v is not None)))
    return used


def resolve_link(path, target):
    url = html.unescape(re.sub(r"\\([^\w\s])", r"\1", target))
    if EXTERNAL.match(url):
        return None
    name, _, anchor = url.partition("#")
    name = unquote(name.partition("?")[0])
    if name:
        target_file = posixpath.normpath(posixpath.join(posixpath.dirname(path), name))
        if name.startswith("/"):
            target_file = posixpath.normpath(name.lstrip("/"))
        if target_file == ".":
            target_file = ""
    else:
        target_file = path
    return target_file, unquote(anchor)


def begins_table(header, rule):
    # An outer pipe is optional on GFM rows. Require a real delimiter and the
    # same number of cells, rather than splitting arbitrary prose at pipe text.
    header, rule = header.strip(), rule.strip()
    return bool(TABLE_RULE.fullmatch(rule) and CELL_SPLIT.search(header) and CELL_SPLIT.search(rule)
                and len(CELL_SPLIT.split(header.strip("|"))) == len(CELL_SPLIT.split(rule.strip("|"))))


def link_paragraphs(uses):
    paragraph = []
    containers = ()
    previous_line, previous_text, table = 0, "", False
    for row in uses:
        n = row.number
        if n != previous_line + 1:
            if paragraph:
                yield paragraph
            paragraph, containers = [], ()
            previous_text, table = "", False
        start, frame, continued = container_start(row.visible, containers)
        body, prose = row.visible[start:], row.prose[start:]
        boundary = paragraph_break(body)
        table = continued and ((table and (not boundary or TABLE.match(body))) or begins_table(previous_text, prose))
        if paragraph and (boundary or table or not continued):
            yield paragraph
            paragraph = []
        part = n, prose
        if boundary or table:
            yield [part]  # Single-line links in headings and table cells still count.
        else:
            paragraph.append(part)
        containers = frame
        previous_line, previous_text = n, prose
    if paragraph:
        yield paragraph


def markdown(path, text):
    lines = list(markdown_lines(text))
    definitions = {}
    all_links = []
    uses = []
    for row in lines:
        prose = row.prose
        if not prose or not prose.strip():
            continue
        match = DEFINITION.fullmatch(prose)
        if match:
            definitions.setdefault(reference_key(match["label"]), match["angle"] or match["bare"])
        else:
            uses.append(row)
    for paragraph in link_paragraphs(uses):
        offsets = [0]
        for _, prose in paragraph:
            offsets.append(offsets[-1] + len(prose) + 1)
        joined = "\n".join(prose for _, prose in paragraph)
        image_end = 0
        for span in sorted(link_spans(joined, definitions)):
            if span.start < image_end:
                continue  # Rendered image descriptions are not navigation.
            if span.image:
                image_end = span.end
            resolved = resolve_link(path, span.target)
            if resolved is not None:
                n = paragraph[bisect_right(offsets, span.start) - 1][0]
                all_links.append(Link(n, span.target, *resolved, span.image))
    return Page(lines, heading_anchors(lines, definitions), all_links)


def check_lines(path, page, pages, tree, check_tops, removed_exact):
    for n, line, prose, _ in page.lines:
        if path.startswith("own/") and REPO_COMMAND.search(line):
            yield f"{path}:{n}: runs a script by a repo-relative path, which fails from any other project"
        if prose is None:
            continue
        for p in REPO_PATH.findall(line):
            if PLACEHOLDER.search(p):
                continue
            if path.startswith("own/"):
                if p.startswith(("references/", "../")):
                    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), p.rstrip("/")))
                    if resolved not in tree:
                        yield f"{path}:{n}: `{p}` is not in this repo"
                elif p.startswith("own/") and p.rstrip("/") not in tree:
                    yield f"{path}:{n}: `{p}` is not in this repo"
            elif p.split("/")[0] in check_tops and p.rstrip("/") not in tree:
                yield f"{path}:{n}: `{p}` is not in this repo"
        for needle, pat in removed_exact:
            if needle in line and pat.search(line):
                yield f"{path}:{n}: names removed path `{needle}`"
    for link in page.links:
        if link.path not in tree:
            yield f"{path}:{link.line}: link to {link.target} does not resolve"
        elif link.anchor and link.path in pages and link.anchor not in pages[link.path].anchors:
            yield (f"{path}:{link.line}: link to {link.target} has no anchor in {link.path}; "
                   "use an existing heading slug or add the named anchor")


def check_skill(name, text, routed):
    path = f"own/{name}/SKILL.md"
    meta = parse_frontmatter(text)
    if meta is None:
        yield f"{path}: missing, or does not start with frontmatter"
        return
    name_val = meta.get("name", ("", ""))[1].strip("\"'")
    if name_val != name or not NAME.fullmatch(name):
        yield f"{path}: name must equal the folder name: lowercase letters, digits, hyphens, 64 at most"
    raw_desc, desc_val = meta.get("description", ("", ""))
    is_block = raw_desc in (">", ">-", ">+", "|", "|-", "|+", "block")
    unquoted = desc_val[1:-1] if len(desc_val) >= 2 and desc_val[0] == desc_val[-1] and desc_val[0] in "\"'" else desc_val
    if not 0 < len(unquoted) <= 1024:
        yield f"{path}: description must be 1 to 1024 characters (the skill format's own limit), has {len(unquoted)}"
    elif not is_block and desc_val and desc_val[0] not in "\"'" and re.search(r": | #", desc_val):
        yield f"{path}: quote the description; an unquoted ': ' or ' #' is invalid YAML and hides the skill"
    if path != ROUTER and path not in routed:
        yield f"{path}: not linked from {ROUTER}, so agents will not find it"


def composition_edges(files):
    if COMPOSITION not in files:
        return []
    data = json.loads(files[COMPOSITION])

    def skill(name):
        return f"own/{name}/SKILL.md"

    edges = [{"role": None, "kind": "upload_base", "target": skill(name)}
             for name in sorted(data.get("upload_base", []))]
    for role, entry in sorted(data["roles"].items()):
        for name in sorted(entry.get("always", [])):
            edges.append({"role": role, "kind": "always", "target": skill(name)})
        for stage, names in sorted(entry.get("by_stage", {}).items()):
            for name in sorted(names):
                edges.append({"role": role, "kind": "by_stage", "stage": stage, "target": skill(name)})
        for trigger, name in sorted(entry.get("conditional", {}).items()):
            edges.append({"role": role, "kind": "conditional", "trigger": trigger, "target": skill(name)})
        for ref in entry["upload_refs"]:
            path, stages = (ref, []) if isinstance(ref, str) else (ref["path"], sorted(ref["stages"]))
            edges.append({"role": role, "kind": "upload_ref", "target": f"own/{path}", "stages": stages})
    return sorted(edges, key=lambda edge: json.dumps(edge, sort_keys=True))


class Corpus:
    """One indexed corpus supplies validation, reachability, and the read-only map."""

    def __init__(self, files):
        self.files = files
        self.tree = set(files)
        self.pages = {}
        for path, text in sorted(files.items()):
            parent = path
            while parent:
                parent = posixpath.dirname(parent)
                self.tree.add(parent)
            if path.endswith(".md"):
                self.pages[path] = markdown(path, text)
        self.links = {path: sorted({link.path for link in page.links if link.path in self.tree})
                      for path, page in self.pages.items()}
        self.composition = composition_edges(files)
        roots = {"README.md", ROUTER} | {edge["target"] for edge in self.composition
                                         if edge["kind"] == "upload_ref"}
        reachable = set()
        pending = list(roots)
        while pending:
            path = pending.pop()
            if path not in reachable:
                reachable.add(path)
                page = self.pages.get(path)
                if page:
                    pending.extend(link.path for link in page.links if not link.image and link.path in self.tree)
        self.orphans = [p for p in self.pages if REFERENCE_PATH.fullmatch(p) and p not in reachable]

    def check(self, removed=()):
        tops = {p.split("/")[0] for p in self.tree if "/" in p}
        tops |= {p.split("/")[0] for p in removed if "/" in p}
        removed_exact = [
            (r, re.compile(rf"(?<![\w/.~-]){re.escape(r)}(?![\w/-])"))
            for r in sorted(set(removed)) if r not in self.tree
        ]
        for path, page in self.pages.items():
            yield from check_lines(path, page, self.pages, self.tree, tops, removed_exact)
        router = self.pages.get(ROUTER)
        routed = {link.path for link in router.links
                  if not link.image and link.path
                  and link.target == posixpath.relpath(link.path, posixpath.dirname(ROUTER))} if router else set()
        for name in sorted({p.split("/")[1] for p in self.files if re.match(r"own/[^/]+/", p)}):
            yield from check_skill(name, self.files.get(f"own/{name}/SKILL.md"), routed)
        for path in self.orphans:
            yield (f"{path}: orphan reference; link it from a reachable skill, README, or "
                   f"{COMPOSITION} upload_refs, or remove the unused reference")

    def report(self, revision, has_staged):
        inventory = {"normative": [], "scripts_testdata": []}
        for path, text in sorted(self.files.items()):
            if path.startswith("own/"):
                # Files within a skill's scripts/testdata trees are not normative docs.
                kind = "scripts_testdata" if set(path.split("/")[2:-1]) & {"scripts", "testdata"} else "normative"
                inventory[kind].append({"path": path, "lines": len(text.splitlines()),
                                        "bytes": len(text.encode("utf-8", "surrogateescape"))})
        # These are review aids, not blocklists. A collision means the term occurs in multiple files.
        hits = {}
        for term, pattern in KEYWORDS.items():
            by_file = {path: [f"{path}:{n}" for n, _, prose, _ in page.lines if prose and pattern.search(prose)]
                       for path, page in self.pages.items()
                       if path.startswith("own/") or path in {"README.md", "AGENTS.md"}}
            if sum(bool(matches) for matches in by_file.values()) > 1:
                hits[term] = [hit for matches in by_file.values() for hit in matches]
        return {"source": "git index", "revision": revision, "staged": has_staged,
                "inventory": inventory, "links": self.links, "composition_edges": self.composition,
                "orphan_count": len(self.orphans), "orphans": self.orphans, "keyword_hits": hits}


def check(files, removed=()):
    return list(Corpus(files).check(removed))


def staged(root):
    """Read the tracked index, fetching Markdown and own/ blobs in one batch."""
    raw = subprocess.run(["git", "-C", root, "ls-files", "-s", "-z"], capture_output=True, check=True).stdout
    files = {}
    entries = []
    for rec in raw.split(b"\0"):
        if not rec:
            continue
        meta, path_b = rec.split(b"\t", 1)
        parts = meta.decode("ascii").split()
        if parts[2] != "0":
            raise ValueError("resolve unmerged index entries before checking references")
        if parts[0] == "160000":
            continue
        path = path_b.decode("utf-8", "surrogateescape")
        if path.endswith(".md") or path.startswith("own/"):
            entries.append((parts[1], path))
        else:
            files[path] = ""
    if entries:
        req = "".join(f"{oid}\n" for oid, _ in entries).encode("ascii")
        out = subprocess.run(["git", "-C", root, "cat-file", "--batch"], input=req, capture_output=True, check=True).stdout
        pos = 0
        for _, path in entries:
            nl = out.index(b"\n", pos)
            header = out[pos:nl].decode("ascii").split()
            pos = nl + 1
            if len(header) >= 3 and header[1] == "blob":
                size = int(header[2])
                files[path] = out[pos:pos + size].decode("utf-8", "surrogateescape")
                pos += size + 1
            else:
                raise ValueError(f"{path}: staged blob missing; restore it before checking references")
    return files


def staged_removed(root):
    """Paths deleted or renamed away in the staged index compared to HEAD."""
    r = subprocess.run(
        ["git", "-C", root, "diff", "--cached", "--name-status", "--find-renames"],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        return []
    gone = []
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0][:1] in ("D", "R"):
            gone.append(parts[1])
    return gone


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-map", action="store_true", help="emit a JSON report from the Git index; no writes")
    args = parser.parse_args()
    try:
        corpus = Corpus(staged(ROOT))
        if args.corpus_map:
            rev = subprocess.run(["git", "-C", ROOT, "rev-parse", "--verify", "--quiet", "HEAD"],
                                 capture_output=True, text=True)
            dirty = subprocess.run(["git", "-C", ROOT, "diff", "--cached", "--quiet", "--no-ext-diff", "--"])
            if rev.returncode not in (0, 1) or dirty.returncode not in (0, 1):
                raise ValueError("could not read the Git revision or index status")
            print(json.dumps(corpus.report(rev.stdout.strip() or None, dirty.returncode == 1),
                             indent=2, sort_keys=True))
            return 0
        found = list(corpus.check(staged_removed(ROOT)))
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"refcheck: repair the staged index or {COMPOSITION}: {exc}", file=sys.stderr)
        return 1
    if found:
        print("refcheck:\n  " + "\n  ".join(found), file=sys.stderr)
    return int(bool(found))


if __name__ == "__main__":
    sys.exit(main())
