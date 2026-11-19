#!/usr/bin/env python3
"""Reduce a window of agent session logs to one redacted row per process.

Usage:
    digest.py --since ISO --until ISO [--records GLOB]... [--max-chars 60000] LOG_GLOB...
    digest.py --scrub < report.md > clean.md     # redact secret-looking strings, keep lines

A process is a session, a helper run, or a background command a session started.
Each row gives start/end, wall time, turns, tokens, logged cost, model, tool calls by
tool, errored calls, files written, commits, the helper record's state, and short
excerpts of the first brief and the final words, each with `path:line`. The script
judges nothing: it only redacts and reduces. Logs are read in place, read-only.

Understood shapes, detected per line: message logs ({"type": "message", "message":
{"role", "content", "usage"}}), chat logs ({"kind", "text", "date"?, "i"?}; undated
entries count when their "i" falls inside the dated window of the same profile, and
an "i" already seen is skipped), and helper records (JSON with "task" and "state").
Python 3.8+, stdlib only.
"""
import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import sys

SECRET = re.compile(
    r"(sk-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{20,}|gh[ousr]_[A-Za-z0-9]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}"
    r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+"
    r"|(?i:bearer)\s+[A-Za-z0-9._~+/=-]{16,}|(?i:(?:api[_-]?key|token|secret|password|passwd)\s*[:=]\s*)\S{6,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|[A-Fa-f0-9]{40,}|[A-Za-z0-9+/]{48,}={0,2})"
)
HOME = os.path.expanduser("~")


def scrub(text, n):
    text = SECRET.sub("[REDACTED]", " ".join(str(text).split()))
    return text if len(text) <= n else text[: n - 1] + "…"


def short(path):
    return str(path).replace(HOME, "~", 1)


def ts_of(value):
    if isinstance(value, (int, float)):
        return dt.datetime.fromtimestamp(value / (1000 if value > 1e11 else 1), dt.timezone.utc)
    if isinstance(value, str):
        try:
            return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(c.get("text", "") for c in content or [] if isinstance(c, dict) and c.get("type") == "text")


class Proc:
    def __init__(self, path, kind):
        self.path, self.kind = path, kind
        self.cwd = None
        self.models, self.tools = collections.Counter(), collections.Counter()
        self.thinking = set()
        self.first = self.last = None
        self.turns = self.tokens = self.errors = self.commits = self.human = 0
        self.cost = 0.0
        self.writes = []
        self.brief = self.final = None  # (line, text)
        self.pending = {}

    def seen(self, t):
        if t:
            self.first = min(self.first or t, t)
            self.last = max(self.last or t, t)


def on_message(p, n, d, t, bg):
    m = d.get("message") or {}
    role = m.get("role")
    if role == "assistant":
        p.turns += 1
        u = m.get("usage") or {}
        p.tokens += int(u.get("totalTokens") or 0)
        p.cost += float((u.get("cost") or {}).get("total") or 0)
        if m.get("model"):
            p.models[f'{m.get("provider", "")}/{m["model"]}'] += 1
        for c in m.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "toolCall":
                name, args = c.get("name", "?"), c.get("arguments") if isinstance(c.get("arguments"), dict) else {}
                p.tools[name] += 1
                p.pending[c.get("id")] = str(args.get("command", ""))
                if name in ("write", "edit") and args.get("path"):
                    p.writes.append((n, args["path"]))
                if name == "background":
                    bg.append((p, n, t, str(args.get("title") or args.get("command", ""))))
        words = text_of(m.get("content"))
        if words.strip():
            p.final = (n, words)
    elif role == "toolResult":
        cmd = p.pending.pop(m.get("toolCallId"), "")
        if m.get("isError"):
            p.errors += 1
        elif "git commit" in cmd:
            p.commits += 1
    elif role == "user":
        if p.brief is None:
            p.brief = (n, text_of(m.get("content")))
        else:
            p.human += 1


def on_chat(p, n, d):
    kind, text = d.get("kind") or "", d.get("text") or ""
    if not kind and d.get("l") == 0 and ":" in text:
        kind, text = text.split(":", 1)
    if kind == "user":
        p.human += 1
        p.brief = p.brief or (n, text)
    elif kind == "tool":
        p.turns += 1
        p.tools[text.strip().split(" ", 1)[0]] += 1
    elif kind == "talk":
        p.final = (n, text)


def scan(path, since, until, seen_ids, ranges, bg):
    p = Proc(path, "log")
    profile = os.path.dirname(os.path.dirname(path))
    in_window = False
    with open(path, encoding="utf-8", errors="replace") as fh:
        for n, raw in enumerate(fh, 1):
            try:
                d = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            if d.get("type") == "session":
                p.cwd = d.get("cwd")
            if d.get("type") == "thinking_level_change":
                p.thinking.add(str(d.get("thinkingLevel")))
            t = ts_of(d.get("timestamp") or d.get("date") or (d.get("message") or {}).get("timestamp"))
            if t is not None:
                in_window = since <= t < until
                if in_window and "i" in d:
                    lo, hi = ranges.get(profile, (d["i"], d["i"]))
                    ranges[profile] = (min(lo, d["i"]), max(hi, d["i"]))
            elif "i" in d and profile in ranges:
                in_window = ranges[profile][0] <= d["i"] <= ranges[profile][1]
            if not in_window:
                continue
            if "i" in d and ("kind" in d or "l" in d):
                key = (profile, d["i"], d.get("l", 0))
                if key in seen_ids:
                    continue
                seen_ids.add(key)
            p.seen(t)
            if d.get("type") == "message":
                on_message(p, n, d, t, bg)
            elif "text" in d:
                on_chat(p, n, d)
    return p if (p.turns or p.human or p.brief) else None


def load_records(globs, since):
    recs = {}
    for g in globs:
        for path in glob.glob(os.path.expanduser(g), recursive=True):
            try:
                if os.path.getmtime(path) < since.timestamp():
                    continue
                d = json.load(open(path))
            except (OSError, ValueError):
                continue
            if isinstance(d, dict) and "task" in d and "state" in d:
                recs[os.path.realpath(os.path.expanduser(str(d.get("sessionFile", path))))] = d
    return recs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--scrub", action="store_true", help="copy stdin to stdout with secrets redacted")
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--records", action="append", default=[], help="glob of helper-run JSON records")
    ap.add_argument("--max-chars", type=int, default=60000, help="cap on digest size (the model's input budget)")
    ap.add_argument("--links", help="dir for short P<n>.jsonl symlinks the digest cites instead of long log paths")
    ap.add_argument("globs", nargs="*")
    a = ap.parse_args()
    if a.scrub:
        for line in sys.stdin:
            sys.stdout.write(SECRET.sub("[REDACTED]", line))
        return
    if not (a.since and a.until and a.globs):
        ap.error("--since, --until and at least one LOG_GLOB are required")
    since, until = ts_of(a.since), ts_of(a.until)
    paths = sorted({p for g in a.globs for p in glob.glob(os.path.expanduser(g), recursive=True)
                    if os.path.isfile(p) and os.path.getmtime(p) >= since.timestamp()},
                   key=lambda p: ("/tree/" in p, p))
    recs = load_records(a.records, since)
    seen_ids, ranges, bg, procs = set(), {}, [], []
    for path in paths:
        p = scan(path, since, until, seen_ids, ranges, bg)
        if p:
            rec = recs.get(os.path.realpath(path))
            p.kind = f"helper {rec.get('id')} ({rec.get('state')})" if rec else ("chat" if p.cwd is None else "session")
            p.rec = rec
            procs.append(p)
    procs.sort(key=lambda p: -p.tokens)  # truncation drops the smallest spenders
    total = sum(p.tokens for p in procs)
    # Long uuid paths get mistyped by the reviewing model (ENOENT on 11-18 and 11-19 runs),
    # so each process is cited by a short symlink when --links is given.
    show = {}
    if a.links:
        os.makedirs(a.links, exist_ok=True)
        for old in glob.glob(os.path.join(a.links, "P*.jsonl")):
            os.remove(old)
        for i, p in enumerate(procs, 1):
            link = os.path.join(a.links, f"P{i}.jsonl")
            os.symlink(os.path.realpath(p.path), link)
            show[p.path] = link
    cite = lambda p: show.get(p.path) or short(p.path)

    out = [f"# Process digest {a.since} → {a.until}", "",
           f"{len(procs)} processes from {len(paths)} log files, {len(bg)} background commands, "
           f"{total:,} tokens in all. Tokens include cache reads; logged $ is the list price the harness "
           "recorded (a fixed plan may bill nothing). Plan quota points are not in the logs. "
           "Processes are listed by tokens, largest first; those under 0.5% of the window get one line.", ""]
    for i, p in enumerate(procs, 1):
        wall = (p.last - p.first).total_seconds() / 60 if p.first else 0
        model = ", ".join(p.models) or "-"
        if p.thinking:
            model += " (" + "/".join(sorted(p.thinking)) + ")"
        tools = ", ".join(f"{k} {v}" for k, v in p.tools.most_common(6)) or "none"
        if p.tokens < total / 200:
            out.append(f"- P{i} {p.kind} `{cite(p)}` {p.first:%H:%M}–{p.last:%H:%M}, {wall:.0f} min, "
                       f"{p.turns} turns, {p.tokens:,} tokens, ${p.cost:.2f}, {model}; commits {p.commits}, "
                       f"files {len({w for _, w in p.writes})}; final `:{p.final[0] if p.final else '-'}`: "
                       f"{scrub(p.final[1], 120) if p.final else '-'}")
            continue
        out.append(f"## P{i} {p.kind}: `{cite(p)}`")
        out.append(f"{p.first:%m-%d %H:%M}–{p.last:%H:%M} UTC, {wall:.0f} min; cwd {short(p.cwd or '-')}; {model}")
        out.append(f"turns {p.turns}, tokens {p.tokens:,} ({100 * p.tokens / (total or 1):.1f}%), logged ${p.cost:.2f}; "
                   f"tool calls: {tools}; errored {p.errors}; messages after the brief {p.human}")
        writes = ", ".join(f"`{short(w)}`:{n}" for n, w in p.writes[:4])
        out.append(f"produced: commits {p.commits}; files written {len({w for _, w in p.writes})}"
                   + (f" ({writes}{' …' if len(p.writes) > 4 else ''})" if writes else ""))
        if p.rec and p.rec.get("report"):
            out.append(f"record report: {scrub(p.rec['report'], 200)}")
        if p.brief:
            out.append(f"brief `:{p.brief[0]}`: {scrub(p.brief[1], 220)}")
        if p.final:
            out.append(f"final `:{p.final[0]}`: {scrub(p.final[1], 260)}")
        out.append("")
    if bg:
        out += ["## Background commands", ""]
        for p, n, t, what in bg:
            out.append(f"- `{cite(p)}:{n}` {t:%H:%M} {scrub(what, 120)}")
    text = "\n".join(out) + "\n"
    if len(text) > a.max_chars:
        text = text[: a.max_chars].rsplit("\n", 1)[0] + "\n… truncated at --max-chars\n"
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
