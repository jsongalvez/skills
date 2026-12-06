#!/usr/bin/env python3
"""Portable corpus fitness & compaction trigger for own/*/SKILL.md (plus unlanded GO designs).

Reads the single-source repo watermark in `own/principles/references/compaction.json` so every
clone gets identical structural drift sensing with zero machine-local paths:

  compaction_due  words changed (git word diff, added + removed) in own/*/SKILL.md between
                  `covered_sha` and HEAD exceed `word_diff_threshold` (1000: calibrated from
                  b1f5412^..703d9b0 = 1,358w vs 703d9b0..8f9f06c = 291w), or an own/ skill was
                  added or removed since `covered_sha`.
  crowded_hosts   own/*/SKILL.md files at or above `host_word_warn` (1400w of 1500w cap),
                  surfacing hosts close to compressing or splitting distinct capabilities.
  go              optional local scan of `~/Work/tries/*/pathfinder.md` for unlanded GO rows
                  (empty when ~/Work/tries is absent, keeping fresh clones 100% portable).

Read-only (except `--advance`), no network, stdlib only; well under 1s.

  drift.py [--root DIR]          full corpus fitness & GO-design report
  drift.py line [--root DIR]     one status token, empty when nothing is due
  drift.py --advance [--root DIR] update compaction.json covered_sha to HEAD after consolidation
"""
from __future__ import annotations

import datetime
import glob
import json
import os
import re
import subprocess
import sys

SKILLS = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
WATERMARK_REL = os.path.join("own", "principles", "references", "compaction.json")
WORK = os.path.expanduser("~/Work")
DEFAULT_THRESHOLD = 1000
DEFAULT_HOST_WARN = 1400
HEX = re.compile(r"(?<![\w/.-])([0-9a-f]{7,40})(?![\w/-])")
CLOSED = re.compile(r"\b(landed|parked|dropped|deferred|killed|not built|held|absorbed)\b", re.I)
ITEM = re.compile(r"^\s*-\s+\**([A-Z][a-z]?\d*)\b(?![-'’])")
HEAD = re.compile(r"^#{2,4}\s+([A-Z][a-z]?\d*)\b")
GO = re.compile(r"\bGO\b")
BUILT = re.compile(r"\b(applied|build|built|landed|commits?|shipped)\b", re.I)


def git(root: str, *args: str, data: str | None = None) -> str:
    return subprocess.run(
        ["git", "-C", root, *args],
        input=data,
        capture_output=True,
        text=True,
        timeout=5,
    ).stdout


def load_watermark(root: str) -> dict | None:
    path = os.path.join(root, WATERMARK_REL)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    return data if isinstance(data, dict) else None


def measure_corpus(root: str) -> dict:
    """Measure drift since compaction.json covered_sha and host word-cap pressure."""
    wm = load_watermark(root)
    if not wm or not wm.get("covered_sha"):
        return {
            "has_watermark": False,
            "covered_sha": None,
            "covered_date": None,
            "words_changed": 0,
            "threshold": DEFAULT_THRESHOLD,
            "skills_delta": [],
            "crowded_hosts": [],
            "host_word_warn": DEFAULT_HOST_WARN,
            "compaction_due": False,
        }
    sha = str(wm["covered_sha"])
    threshold = int(wm.get("word_diff_threshold", DEFAULT_THRESHOLD))
    host_warn = int(wm.get("host_word_warn", DEFAULT_HOST_WARN))

    diff = git(root, "diff", "--word-diff=porcelain", sha, "HEAD", "--", "own/*/SKILL.md")
    words_changed = sum(
        len(line[1:].split())
        for line in diff.splitlines()
        if line[:1] in "+-" and not line.startswith(("+++ ", "--- "))
    )
    then = {
        p.split("/")[1]
        for p in git(root, "ls-tree", "-r", "--name-only", sha, "own").split()
        if p.endswith("/SKILL.md")
    }
    now = {
        p.split("/")[1]
        for p in git(root, "ls-tree", "-r", "--name-only", "HEAD", "own").split()
        if p.endswith("/SKILL.md")
    }
    skills_delta = [f"+{s}" for s in sorted(now - then)] + [f"-{s}" for s in sorted(then - now)]

    crowded_hosts: list[tuple[str, int]] = []
    for skill_path in sorted(glob.glob(os.path.join(root, "own", "*", "SKILL.md"))):
        skill_name = os.path.basename(os.path.dirname(skill_path))
        with open(skill_path, encoding="utf-8", errors="replace") as fh:
            wc = len(fh.read().split())
        if wc >= host_warn:
            crowded_hosts.append((skill_name, wc))
    crowded_hosts.sort(key=lambda pair: (-pair[1], pair[0]))

    compaction_due = (words_changed > threshold) or bool(skills_delta)
    return {
        "has_watermark": True,
        "covered_sha": sha,
        "covered_date": wm.get("covered_date"),
        "words_changed": words_changed,
        "threshold": threshold,
        "skills_delta": skills_delta,
        "crowded_hosts": crowded_hosts,
        "host_word_warn": host_warn,
        "compaction_due": compaction_due,
    }


def advance_watermark(root: str) -> str:
    """Advance compaction.json covered_sha to HEAD and return the new short sha."""
    path = os.path.join(root, WATERMARK_REL)
    wm = load_watermark(root) or {
        "word_diff_threshold": DEFAULT_THRESHOLD,
        "host_word_warn": DEFAULT_HOST_WARN,
        "host_word_cap": 1500,
    }
    head = git(root, "rev-parse", "--short=7", "HEAD").strip()
    if not head:
        raise RuntimeError(f"could not resolve HEAD in {root}")
    wm["covered_sha"] = head
    wm["covered_date"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(wm, fh, indent=2)
        fh.write("\n")
    return head


def commits(shas: set[str], work_root: str = WORK) -> set[str]:
    """The shas that are commits in some repo under work_root."""
    if not os.path.isdir(work_root):
        return set()
    repos = [d for d in glob.glob(os.path.join(work_root, "*")) if os.path.isdir(os.path.join(d, ".git"))]
    found: set[str] = set()
    for r in repos:
        left = sorted(shas - found)
        if not left:
            break
        out = subprocess.run(
            ["git", "-C", r, "cat-file", "--batch-check"],
            input="".join(f"{s}^{{commit}}\n" for s in left),
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.splitlines()
        found |= {s for s, o in zip(left, out) if not o.endswith("missing") and " commit " in o + " "}
    return found


def unlanded(work_root: str = WORK) -> list[str]:
    tries_glob = os.path.join(work_root, "tries", "*", "pathfinder.md")
    files = sorted(glob.glob(tries_glob))
    if not files:
        return []
    texts: dict[str, list[str]] = {}
    for f in files:
        with open(f, encoding="utf-8", errors="replace") as fh:
            texts[f] = fh.read().splitlines()
    shas = {
        h
        for t in texts.values()
        for l in t
        for h in HEX.findall(l)
        if re.search(r"\d", h) and re.search(r"[a-f]", h) and len(h) != 8
    }
    real = commits(shas, work_root=work_root)
    out = []
    for f, lines in texts.items():
        heading, item, rows = "", None, []
        for n, l in enumerate(lines, 1):
            if l.startswith("#"):
                heading = l
            m = ITEM.match(l) if not l.startswith((" ", "\t")) else None
            if m or HEAD.match(l):
                item = (m or HEAD.match(l)).group(1)
            rows.append((n, l, heading, item))
        for n, l, _, item in rows:
            if not GO.search(l) or not item or CLOSED.search(l):
                continue
            if re.match(r"^\s+-", l) is None and ITEM.match(l) is None and HEAD.match(l) is None:
                continue
            esc = re.escape(item)
            near = lambda pat: re.compile(
                rf"(?<![\w-]){esc}(?![\w-])\W+(?:[\w&.-]+\W+){{0,3}}?{pat}|{pat}\W+(?:[\w&.-]+\W+){{0,3}}?{esc}(?![\w-])",
                re.I,
            )
            closed, sha = near(CLOSED.pattern), near(HEX.pattern)
            done = False
            for _, l2, h2, _ in rows:
                if (
                    closed.search(l2)
                    or any(m.group(0) and set(HEX.findall(m.group(0))) & real for m in sha.finditer(l2))
                    or (re.search(rf"(?<![\w-]){esc}(?![\w-])", l2) and BUILT.search(h2) and set(HEX.findall(h2)) & real)
                ):
                    done = True
                    break
            if not done:
                out.append(f"{os.path.relpath(f, work_root)}:{n} {item}: {l.strip()[:110]}")
    return out


def render_section(repos: list[str]) -> list[str]:
    """Render a compact retrospective digest section for any repo carrying compaction.json."""
    rows: list[str] = []
    for repo in repos:
        root = os.path.realpath(os.path.expanduser(repo))
        if not os.path.isfile(os.path.join(root, WATERMARK_REL)):
            continue
        m = measure_corpus(root)
        name = os.path.basename(root)
        status = "**COMPACTION DUE** (queue `distill` / ratchet)" if m["compaction_due"] else "clean"
        delta = f", skills {' '.join(m['skills_delta'])}" if m["skills_delta"] else ""
        crowded = ", ".join(f"`{s}` ({w}w)" for s, w in m["crowded_hosts"]) or "none"
        rows.append(
            f"- `{name}`: {status} — {m['words_changed']} words changed since `{m['covered_sha']}`"
            f" (threshold {m['threshold']}){delta}; hosts >={m['host_word_warn']}w: {crowded}."
        )
    if not rows:
        return []
    return ["## Corpus fitness (compaction trigger)", "", *rows]


def format_line(m: dict, go: list[str]) -> str:
    toks = []
    if not m["has_watermark"]:
        toks.append(f"compaction unread (no {WATERMARK_REL})")
    elif m["compaction_due"]:
        delta = f", skills {' '.join(m['skills_delta'])}" if m["skills_delta"] else ""
        toks.append(f"compaction due (run compact): {m['words_changed']} words changed since {m['covered_sha'][:7]}{delta}")
    if m["crowded_hosts"]:
        crowded = ", ".join(f"{s}:{w}w" for s, w in m["crowded_hosts"])
        toks.append(f"crowded hosts (>={m['host_word_warn']}w): {crowded}")
    if go:
        toks.append(f"{len(go)} GO designs unlanded")
    return "; ".join(toks) + " (python3 tools/drift/drift.py)" if toks else ""


def main(argv: list[str]) -> int:
    args = list(argv)
    root = SKILLS
    if "--root" in args:
        i = args.index("--root")
        root = os.path.realpath(os.path.expanduser(args[i + 1]))
        del args[i : i + 2]
    if "--advance" in args:
        head = advance_watermark(root)
        print(f"drift: advanced {WATERMARK_REL} covered_sha -> {head}")
        return 0
    try:
        m = measure_corpus(root)
        go = unlanded() if os.path.realpath(root) == SKILLS else []
    except Exception as e:
        print(f"drift unread ({type(e).__name__})")
        return 0
    if args[:1] == ["line"]:
        line = format_line(m, go)
        if line:
            print(line)
        return 0
    status = "COMPACTION DUE (run compact)" if m["compaction_due"] else "clean"
    print(
        f"compaction: {status}; covered_sha {m['covered_sha'] or '(missing)'} ({m['covered_date'] or 'unknown'}); "
        f"{m['words_changed']} words changed in own/*/SKILL.md since (threshold {m['threshold']}); "
        f"skills added/removed: {' '.join(m['skills_delta']) or 'none'}"
    )
    crowded = ", ".join(f"{s} ({w}w)" for s, w in m["crowded_hosts"]) or "none"
    print(f"crowded hosts (>={m['host_word_warn']}w): {crowded}")
    if go:
        print(f"GO designs with no landed commit or closing word ({len(go)}):")
        for g in go:
            print("  " + g)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
