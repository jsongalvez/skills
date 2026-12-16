#!/usr/bin/env python3
"""Derive volatile README sections, plugin manifests, and pi settings from tracked files.

Recorded miss: b1f5412 added a new own skill but README's own/ list still lacked it
until c8388e0 (miss 2). Volatile README blocks
(token budget, eval bank summary, own/ skill tiers, vendor table) and plugin manifests are
derived deterministically so no hand copy can drift.

  derive.py readme              pre-commit: staged README.md derived blocks must match staged
                                files; if stale, rewrite README.md and exit 1 (stage it)
  derive.py readme --write      write derived blocks into working README.md from working files
  derive.py readme --rev REV    replay: check README.md at REV against files at REV
  derive.py manifests           pre-commit: Claude/Codex plugin manifests must match staged own/
  derive.py manifests --write   write derived plugin manifests from working own/
  derive.py all --write         write both README.md blocks and plugin manifests
  derive.py pi-settings FILE    install.sh: sync own/ entries in FILE's "skills" list
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys

def completed(row: dict) -> bool:
    return row.get("verdict") in ("PASS", "FAIL")

ROOT = subprocess.run(
    ["git", "rev-parse", "--show-toplevel"],
    capture_output=True,
    text=True,
    check=True,
    cwd=os.path.dirname(os.path.abspath(__file__)),
).stdout.strip()

LEGACY_LINE = re.compile(r"^- `own/` — skills I wrote: .*$", re.M)
BLOCK_NAMES = ("tokens", "evals", "skills", "vendor")
FM_RE = re.compile(r"\A---\n(.*?)\n---\n?(.*)", re.S)


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, check=True).stdout


def _round_tok(chars: int, step: int = 100) -> int:
    raw = round(chars / 4)
    if step <= 1 or raw < step:
        return raw
    return int(round(raw / step) * step)


def _fmt_tok(n: int) -> str:
    return f"~{n:,}"


class TreeSource:
    """Uniform read-only view over a git rev, the staged index, or the working tree."""

    def __init__(self, mode: str, rev: str | None = None):
        self.mode = mode  # "rev" | "staged" | "work"
        self.rev = rev
        self._files: list[str] | None = None

    def files(self) -> list[str]:
        if self._files is not None:
            return self._files
        if self.mode == "rev":
            out = git("ls-tree", "-r", "--name-only", self.rev or "HEAD")
            self._files = sorted(out.splitlines())
        elif self.mode == "staged":
            out = git("ls-files")
            self._files = sorted(out.splitlines())
        else:
            found: list[str] = []
            for base, dirs, fnames in os.walk(ROOT):
                dirs[:] = sorted(d for d in dirs if d not in (".git", "__pycache__", "node_modules"))
                for fn in sorted(fnames):
                    rel = os.path.relpath(os.path.join(base, fn), ROOT).replace(os.sep, "/")
                    found.append(rel)
            self._files = sorted(found)
        return self._files

    def read_bytes(self, rel: str) -> bytes | None:
        if self.mode == "work":
            full = os.path.join(ROOT, rel)
            if not os.path.isfile(full):
                return None
            with open(full, "rb") as fh:
                return fh.read()
        spec = f"{self.rev or ''}:{rel}"
        r = subprocess.run(["git", "-C", ROOT, "show", spec], capture_output=True)
        return r.stdout if r.returncode == 0 else None

    def read_text(self, rel: str) -> str | None:
        raw = self.read_bytes(rel)
        return raw.decode("utf-8", errors="replace") if raw is not None else None


def own_skills_from(src: TreeSource) -> list[str]:
    return sorted({p.split("/")[1] for p in src.files() if re.fullmatch(r"own/[^/]+/SKILL\.md", p)})


def own_skills(rev: str | None) -> list[str]:
    """Names of own skills (directory names) in the index, or at REV."""
    src = TreeSource("rev", rev) if rev else TreeSource("staged")
    return own_skills_from(src)


def legacy_readme_line(names: list[str]) -> str:
    return "- `own/` — skills I wrote: " + ", ".join(names) + "."


def _split_frontmatter(text: str) -> tuple[str, str]:
    m = FM_RE.match(text)
    if not m:
        return "", text.strip()
    return m.group(1), m.group(2).strip()


def render_tokens_block(src: TreeSource) -> str:
    names = own_skills_from(src)
    p_text = src.read_text("own/principles/SKILL.md") or ""
    p_fm, p_body = _split_frontmatter(p_text)
    p_body_words = len(p_body.split())
    p_file_words = len(p_text.split())
    p_body_tok = _round_tok(len(p_body), 50)

    ratchet_note = ""
    ratchet_raw = src.read_text(".maintain-ratchet.json")
    if ratchet_raw:
        try:
            metrics = json.loads(ratchet_raw).get("metrics", {})
            w_max = metrics.get("principles_words", {}).get("max")
            b_max = metrics.get("principles_bullets", {}).get("max")
            if w_max and b_max:
                ratchet_note = f" (ratchet cap ≤{w_max} file words / ≤{b_max} bullets)"
        except json.JSONDecodeError:
            pass

    fm_chars = 0
    non_router_body_chars: list[int] = []
    all_body_chars = len(p_body)
    for name in names:
        txt = src.read_text(f"own/{name}/SKILL.md") or ""
        fm, body = _split_frontmatter(txt)
        fm_chars += len(fm)
        if name != "principles":
            non_router_body_chars.append(len(body))
            all_body_chars += len(body)

    idx_tok = _round_tok(fm_chars, 50)
    avg_fm = round((fm_chars / 4) / len(names)) if names else 0
    non_router_body_chars.sort()
    if non_router_body_chars:
        med_tok = _round_tok(non_router_body_chars[len(non_router_body_chars) // 2], 100)
        lo_tok = _round_tok(non_router_body_chars[0], 100)
        hi_tok = _round_tok(non_router_body_chars[-1], 100)
    else:
        med_tok = lo_tok = hi_tok = 0
    full_tok = _round_tok(all_body_chars, 100)
    startup_tok = p_body_tok + idx_tok
    saved_pct = round((1 - (len(p_body) + fm_chars) / all_body_chars) * 100) if all_body_chars else 0

    lines = [
        "| Layer | What loads | Size (~chars / 4 est., body-only) |",
        "|---|---|---|",
        f"| **Always-on router** | [own/principles/SKILL.md](own/principles/SKILL.md) body synced into global context (sent every turn) | {p_body_words} body words / {p_file_words} file words ({_fmt_tok(p_body_tok)} tokens){ratchet_note} |",
        f"| **Skill index** | YAML frontmatter across {len(names)} `own/` skills (sent in system prompt) | {_fmt_tok(idx_tok)} tokens (~{avg_fm} tokens/skill) |",
        f"| **On-demand skill** | Single `SKILL.md` read only when a gate fires | median {_fmt_tok(med_tok)} tokens (range {_fmt_tok(lo_tok)}–{_fmt_tok(hi_tok)}) |",
        f"| **Baseline context vs. full corpus** | Router + `own/` index vs. loading all {len(names)} bodies ({_fmt_tok(full_tok)} tokens) | {_fmt_tok(startup_tok)} tokens (~{saved_pct}% saved) |",
    ]
    return "\n".join(lines)


def render_evals_block(src: TreeSource) -> str:
    if not any(p.startswith("evals/") for p in src.files()):
        return "_Eval harness removed; deterministic hook/runtime tests live in [tests/test_hooks.py](tests/test_hooks.py)._"
    own = own_skills_from(src)
    cases: dict[str, dict[str, str]] = {}
    for p in src.files():
        if not re.fullmatch(r"evals/cases/[^/]+\.md", p):
            continue
        cid = os.path.splitext(os.path.basename(p))[0]
        txt = src.read_text(p) or ""
        fm, _ = _split_frontmatter(txt)
        meta: dict[str, str] = {}
        for line in fm.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
        cases[cid] = meta

    active_cases = {cid: m for cid, m in cases.items() if not m.get("discriminating", "").startswith("retired")}
    retired_count = len(cases) - len(active_cases)
    pos_total = sum(1 for m in active_cases.values() if m.get("kind") == "positive")
    neg_total = sum(1 for m in active_cases.values() if m.get("kind") == "negative")
    skills_with_cases = {m.get("skill", "") for m in active_cases.values()} & set(own)

    gauge = (src.read_text("evals/GAUGE") or "").strip() or "unknown"

    skill_shas: dict[str, str] = {}
    for name in own:
        raw = src.read_bytes(f"own/{name}/SKILL.md")
        if raw is not None:
            skill_shas[name] = hashlib.sha256(raw).hexdigest()[:12]
    router_sha = skill_shas.get("principles", "")

    latest_any: dict[str, dict] = {}
    latest_gauge: dict[str, dict] = {}
    latest_any_matched: set[str] = set()
    latest_gauge_matched: set[str] = set()
    sha_matched: set[str] = set()
    result_files = sorted(p for p in src.files() if re.fullmatch(r"evals/results/[^/]+\.jsonl", p))
    for rp in result_files:
        txt = src.read_text(rp) or ""
        for line in txt.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            cid = row.get("case") or row.get("id")
            sk = row.get("skill")
            row_matches_shipped = (
                (sk == "principles" and bool(router_sha) and row.get("router_sha") == router_sha)
                or (
                    sk in skill_shas
                    and row.get("skill_sha") == skill_shas[sk]
                    and (not row.get("router_sha") or not router_sha or row.get("router_sha") == router_sha)
                )
            )
            if cid and cid in active_cases and completed(row):
                if row_matches_shipped or cid not in latest_any_matched:
                    latest_any[cid] = row
                    if row_matches_shipped:
                        latest_any_matched.add(cid)
                if row.get("model") == gauge:
                    if row_matches_shipped or cid not in latest_gauge_matched:
                        latest_gauge[cid] = row
                        if row_matches_shipped:
                            latest_gauge_matched.add(cid)
                if sk == "principles" and router_sha and row.get("router_sha") == router_sha:
                    sha_matched.add(sk)
                elif sk in skill_shas and row.get("skill_sha") == skill_shas[sk]:
                    sha_matched.add(sk)

    any_pass = sum(1 for r in latest_any.values() if r.get("verdict") == "PASS")
    any_pos = [c for c in latest_any if active_cases[c].get("kind") == "positive"]
    any_neg = [c for c in latest_any if active_cases[c].get("kind") == "negative"]
    any_pos_pass = sum(1 for c in any_pos if latest_any[c].get("verdict") == "PASS")
    any_neg_pass = sum(1 for c in any_neg if latest_any[c].get("verdict") == "PASS")
    gauge_pass = sum(1 for r in latest_gauge.values() if r.get("verdict") == "PASS")

    other_only = len(latest_any) - len(latest_gauge)
    gauge_note = f" (remaining {other_only} recorded on other models)" if other_only > 0 else ""
    retired_note = f" + {retired_count} retired" if retired_count else ""

    lines = [
        "| Metric | Current value | Source |",
        "|---|---|---|",
        f"| **Recorded cases** | {len(active_cases)} active ({pos_total} positive, {neg_total} negative){retired_note} covering {len(skills_with_cases)}/{len(own)} `own/` skills | [evals/README.md](evals/README.md) |",
        f"| **Exact-text commit coverage** | {len(sha_matched)}/{len(own)} `own/` skills have completed (PASS/FAIL) eval rows matching current `SKILL.md` hash | [evals/check.py](evals/check.py) |",
        f"| **Default gauge** | {gauge} | [evals/calibration.md](evals/calibration.md) |",
        f"| **Latest verdicts (all models)** | {any_pass}/{len(latest_any)} PASS ({any_pos_pass}/{len(any_pos)} positive, {any_neg_pass}/{len(any_neg)} negative) | `evals/results/` |",
        f"| **Latest verdicts (default gauge)** | {gauge_pass}/{len(latest_gauge)} PASS{gauge_note} | `evals/results/` |",
    ]
    return "\n".join(lines)


def render_skills_block(src: TreeSource) -> str:
    own = own_skills_from(src)
    p_text = src.read_text("own/principles/SKILL.md") or ""
    routed = [s for s in own if s != "principles" and f"`{s}`" in p_text]
    on_demand = [s for s in own if s != "principles" and f"`{s}`" not in p_text]

    def link(name: str) -> str:
        return f"[{name}](own/{name}/SKILL.md)"

    texts = {s: src.read_text(f"own/{s}/SKILL.md") or "" for s in own}

    def fmt_on_demand(name: str) -> str:
        linkers = [
            other for other in own
            if other not in ("principles", name) and f"`{name}`" in texts[other]
        ]
        if linkers:
            via = ", ".join(link(other) for other in linkers)
            return f"{link(name)} (also linked from {via})"
        return link(name)

    lines = [
        f"- **Always-on router (1):** {link('principles')}" if "principles" in own else "- **Always-on router (0):** none",
        f"- **Routed via `principles` ({len(routed)}):** " + (", ".join(link(s) for s in routed) if routed else "none") + ".",
        f"- **Discovered via skill index, not in always-on router ({len(on_demand)}):** " + (", ".join(fmt_on_demand(s) for s in on_demand) if on_demand else "none") + ".",
    ]
    return "\n".join(lines)


def _detect_license(text: str | None) -> str:
    if not text:
        return "see upstream"
    head = text[:400]
    if "Apache License" in head and "Version 2.0" in head:
        return "Apache-2.0"
    if "MIT License" in head or "free of charge" in text[:800]:
        return "MIT"
    return "see LICENSE"


def render_vendor_block(src: TreeSource) -> str:
    files = src.files()
    upstreams = sorted(p for p in files if re.fullmatch(r"vendor/[^/]+/UPSTREAM", p))
    if not upstreams:
        tsv = src.read_text("upstreams.tsv")
        if tsv:
            rows = [
                "| Upstream | Repository (pinned SHA) | Watched skills glob |",
                "|---|---|---|",
            ]
            count = 0
            for raw in tsv.splitlines():
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                cols = raw.rstrip("\r\n").split("\t")
                while len(cols) < 6:
                    cols.append("")
                name, repo, sha, subdir, sk_glob, _paths = [c.strip() for c in cols[:6]]
                if not name:
                    continue
                short_repo = repo.replace("https://github.com/", "") if repo else name
                pin = f"`{sha[:7]}`" if sha else "-"
                repo_cell = f"[{short_repo}]({repo}) ({pin})" if repo else pin
                glob_cell = f"`{subdir}/{sk_glob}`" if subdir else f"`{sk_glob or '*'}`"
                rows.append(f"| `{name}` | {repo_cell} | {glob_cell} |")
                count += 1
            rows.append(f"| **Total watched** | **{count} upstream repos** ([upstreams.tsv](upstreams.tsv)) | 0 local vendored copies |")
            return "\n".join(rows)
    rows: list[str] = [
        "| Pack | Skills | License | Upstream (pinned) |",
        "|---|---:|---|---|",
    ]
    total = 0
    for u in upstreams:
        vdir = os.path.dirname(u)
        vname = os.path.basename(vdir)
        utxt = src.read_text(u) or ""
        rm = re.search(r"^REPO=(.+)$", utxt, re.M)
        gm = re.search(r'^SKILLS="?([^"\n]+)"?$', utxt, re.M)
        repo = rm.group(1).strip() if rm else ""
        sk_glob = gm.group(1).strip() if gm else "skills/*"
        pattern = f"{vdir}/{sk_glob}/SKILL.md"
        count = sum(1 for f in files if fnmatch.fnmatch(f, pattern))
        total += count
        lic = _detect_license(src.read_text(f"{vdir}/LICENSE"))
        short_repo = repo.replace("https://github.com/", "") if repo else vname
        up_cell = f"[{short_repo}]({repo}) ([UPSTREAM]({u}))" if repo else f"[UPSTREAM]({u})"
        rows.append(f"| `{vdir}/` | {count} | {lic} | {up_cell} |")
    rows.append(f"| **Total vendored** | **{total}** | MIT / Apache-2.0 | See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |")
    return "\n".join(rows)


BLOCK_RENDERERS = {
    "tokens": render_tokens_block,
    "evals": render_evals_block,
    "skills": render_skills_block,
    "vendor": render_vendor_block,
}


def apply_readme_blocks(text: str, src: TreeSource) -> tuple[str, list[str]]:
    """Replace every <!-- derive:NAME:start -->...<!-- derive:NAME:end --> block; return (new_text, missing_markers)."""
    missing: list[str] = []
    out = text
    for name in BLOCK_NAMES:
        start = f"<!-- derive:{name}:start -->"
        end = f"<!-- derive:{name}:end -->"
        pat = re.compile(rf"{re.escape(start)}.*?{re.escape(end)}", re.S)
        if not pat.search(out):
            missing.append(name)
            continue
        rendered = BLOCK_RENDERERS[name](src)
        block = f"{start}\n{rendered}\n{end}"
        out = pat.sub(lambda _, b=block: b, out, count=1)
    return out, missing


def manifest_blobs(names: list[str]) -> dict[str, str]:
    """Derived Claude Code and Codex plugin/marketplace manifests from own/*/SKILL.md."""
    desc = f"Portable personal agent skills ({len(names)} skills: {', '.join(names)})."
    hook_desc = "Optional SessionStart boundary reminder for the skills principles router."
    files = {
        ".claude-plugin/plugin.json": {
            "name": "skills",
            "version": "0.1.0",
            "description": desc,
            "license": "MIT",
            "author": {"name": "jsongalvez"},
            "skills": "./own",
        },
        ".claude-plugin/marketplace.json": {
            "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
            "name": "jsongalvez-skills",
            "description": "Personal agent skills and optional session-boundary hook.",
            "owner": {"name": "jsongalvez"},
            "plugins": [
                {
                    "name": "skills",
                    "description": desc,
                    "source": "./",
                    "category": "productivity",
                },
                {
                    "name": "skills-session-hook",
                    "description": hook_desc,
                    "source": "./hooks/session-start",
                    "category": "productivity",
                },
            ],
        },
        ".codex-plugin/plugin.json": {
            "name": "skills",
            "version": "0.1.0",
            "description": desc,
            "license": "MIT",
            "author": {"name": "jsongalvez"},
            "skills": "./own/",
        },
        ".agents/plugins/marketplace.json": {
            "name": "jsongalvez-skills",
            "interface": {"displayName": "Skills"},
            "plugins": [
                {
                    "name": "skills",
                    "source": {"source": "local", "path": "./"},
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    "category": "Productivity",
                },
                {
                    "name": "skills-session-hook",
                    "source": {"source": "local", "path": "./hooks/session-start"},
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    "category": "Productivity",
                },
            ],
        },
    }
    return {k: json.dumps(v, indent=2) + "\n" for k, v in files.items()}


def manifests(rev: str | None, write_only: bool = False) -> int:
    src = TreeSource("work") if write_only else (TreeSource("rev", rev) if rev else TreeSource("staged"))
    want = manifest_blobs(own_skills_from(src))
    if write_only:
        for rel, body in want.items():
            full = os.path.join(ROOT, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(body)
        print("derive: wrote " + ", ".join(sorted(want)))
        return 0
    stale = []
    for rel, body in want.items():
        have = src.read_text(rel)
        if have != body:
            stale.append(rel)
    if not stale:
        return 0
    print(f"derive: plugin manifests stale{' at ' + rev if rev else ''}: {', '.join(stale)}", file=sys.stderr)
    if rev is None:
        for rel in stale:
            full = os.path.join(ROOT, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(want[rel])
        print("derive: rewrote " + ", ".join(stale) + "; stage them and commit again", file=sys.stderr)
    return 1


def readme(rev: str | None, write_only: bool = False) -> int:
    if write_only:
        src = TreeSource("work")
        path = os.path.join(ROOT, "README.md")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        new_text, missing = apply_readme_blocks(text, src)
        if missing:
            print(f"derive: README.md missing derive marker(s): {', '.join(missing)}", file=sys.stderr)
            return 1
        if new_text != text:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(new_text)
            print("derive: wrote README.md")
        else:
            print("derive: README.md unchanged")
        return 0

    src = TreeSource("rev", rev) if rev else TreeSource("staged")
    text = src.read_text("README.md")
    if text is None:
        print("derive: README.md not found", file=sys.stderr)
        return 1

    # Preserve replay compatibility for historical revisions before marker blocks existed.
    if rev is not None and "<!-- derive:" not in text:
        want = legacy_readme_line(own_skills_from(src))
        m = LEGACY_LINE.search(text)
        if not m:
            print(f"derive: README.md at {rev} has no legacy own/ line", file=sys.stderr)
            return 1
        if m.group(0) == want:
            return 0
        print(f"derive: README own/ list is stale at {rev}.\n  has:  {m.group(0)}\n  want: {want}", file=sys.stderr)
        return 1

    want_text, missing = apply_readme_blocks(text, src)
    if missing:
        print(f"derive: README.md missing derive marker(s): {', '.join(missing)}", file=sys.stderr)
        return 1
    if want_text == text:
        return 0
    print(f"derive: README.md derived blocks are stale{' at ' + rev if rev else ''}.", file=sys.stderr)
    if rev is None:
        path = os.path.join(ROOT, "README.md")
        with open(path, encoding="utf-8") as fh:
            work = fh.read()
        if work != text:
            print("derive: README.md has unstaged edits; run `python3 tools/derive/derive.py readme --write`, then stage it", file=sys.stderr)
            return 1
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(want_text)
        print("derive: rewrote README.md; run `git add README.md` and commit again", file=sys.stderr)
    return 1


def pi_settings(path: str) -> int:
    path = os.path.expanduser(path)
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    home = os.path.expanduser("~")
    prefix = os.path.join(ROOT, "own") + "/"
    short = ("~" + prefix[len(home):]) if prefix.startswith(home + "/") else prefix
    names = own_skills("HEAD")
    old = data.get("skills", [])
    is_own = lambda e: os.path.expanduser(e).startswith(prefix)
    kept = [e for e in old if not is_own(e) or os.path.basename(e.rstrip("/")) in names]
    have = {os.path.basename(e.rstrip("/")) for e in kept if is_own(e)}
    new = kept + [short + n for n in names if n not in have]

    # pi also auto-loads every skill in the shared ~/.agents/skills folder, where install.sh links
    # own/ (plus any SKILLS_VENDOR picks) for other agents. pi gets its skills from the list above,
    # so hide our links there with one derived "!" glob; skills others put in that folder stay.
    agents = os.path.expanduser(os.environ.get("AGENTS_SKILLS_DIR") or "~/.agents/skills")
    agents_short = ("~" + agents[len(home):]) if agents.startswith(home + "/") else agents
    ours = sorted(
        n for n in (os.listdir(agents) if os.path.isdir(agents) else [])
        if os.path.islink(os.path.join(agents, n))
        and os.path.realpath(os.path.join(agents, n)).startswith(ROOT + "/")
    )
    mark = "!" + agents_short + "/"
    new = [e for e in new if not e.startswith(mark)]
    if ours:
        new.append(mark + (ours[0] if len(ours) == 1 else "{" + ",".join(ours) + "}"))

    # Also register the portable pi session-start bootstrap extension (preserving user extensions).
    ext_abs = os.path.join(ROOT, "hooks", "session-start", "pi-bootstrap.ts")
    old_ext = data.get("extensions", [])
    new_ext = list(old_ext)
    if os.path.isfile(ext_abs):
        ext_entry = ("~" + ext_abs[len(home):]) if ext_abs.startswith(home + "/") else ext_abs
        if not any(os.path.expanduser(e) == ext_abs for e in new_ext):
            new_ext.append(ext_entry)

    if new == old and new_ext == old_ext:
        return 0
    data["skills"] = new
    if new_ext != old_ext:
        data["extensions"] = new_ext
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    added, gone = set(new) - set(old), set(old) - set(new)
    ext_note = " +pi-bootstrap" if new_ext != old_ext else ""
    print(f"pi settings -> {path}: +{sorted(added)} -{sorted(gone)}{ext_note} (run /reload in pi)")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["all"] and a[1:2] == ["--write"]:
        rc1 = readme(None, write_only=True)
        rc2 = manifests(None, write_only=True)
        sys.exit(rc1 or rc2)
    if a[:1] == ["readme"]:
        if a[1:2] == ["--write"]:
            sys.exit(readme(None, write_only=True))
        sys.exit(readme(a[2] if a[1:2] == ["--rev"] else None))
    if a[:1] == ["manifests"]:
        if a[1:2] == ["--write"]:
            sys.exit(manifests(None, write_only=True))
        sys.exit(manifests(a[2] if a[1:2] == ["--rev"] else None))
    if a[:1] == ["pi-settings"] and len(a) == 2:
        sys.exit(pi_settings(a[1]))
    print(__doc__, file=sys.stderr)
    sys.exit(2)
