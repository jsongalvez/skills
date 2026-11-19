"""Session-log reading for digest.py: redaction helpers, one Proc per log file, the scan.

Counts only; judges nothing. See digest.py for the shapes understood.
"""
import collections
import datetime as dt
import json
import os
import re

SECRET = re.compile(
    r"(sk-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{20,}|gh[ousr]_[A-Za-z0-9]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}"
    r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+"
    r"|(?i:bearer)\s+[A-Za-z0-9._~+/=-]{16,}|(?i:(?:api[_-]?key|token|secret|password|passwd)\s*[:=]\s*)\S{6,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|[A-Fa-f0-9]{40,}|[A-Za-z0-9+/]{48,}={0,2})"
)
HOME = os.path.expanduser("~")
RUN_ID = re.compile(r"\b\d{8}T\d{6}Z-[0-9a-f]{6}\b")  # litmt lake run ids
SLEEP = re.compile(r"\bsleep\s+(\d+(?:\.\d+)?)")
GAP_S = 120  # a pause between two log entries at least this long is listed
# Error kinds, first match wins; the text searched is the failed tool result.
ERROR_KINDS = [
    ("timeout", re.compile(r"timed? ?out|timeout", re.I)),
    ("hook rejected", re.compile(r"\bhook\b|pre-commit|commit-msg", re.I)),
    ("missing tool", re.compile(r"command not found|No module named|not installed|ModuleNotFoundError")),
    ("ENOENT", re.compile(r"No such file or directory|ENOENT|cannot access|does not exist")),
    ("non-zero exit", re.compile(r"exited with code (\d+)|exit (?:code|status) (\d+)", re.I)),
]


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


def error_kind(text, cmd):
    for kind, rx in ERROR_KINDS:
        m = rx.search(text)
        if m and (kind != "hook rejected" or "git " in cmd):
            if kind == "non-zero exit":
                return f"exit {m.group(1) or m.group(2)}"
            return kind
    return "other"


class Proc:
    def __init__(self, path, kind):
        self.path, self.kind = path, kind
        self.cwd = self.sid = self.rec = None
        self.models, self.tools = collections.Counter(), collections.Counter()
        self.log_spend = collections.defaultdict(lambda: [0, 0.0, 0])  # provider/model -> tokens, $, calls
        self.thinking = set()
        self.first = self.last = None
        self.turns = self.tokens = self.errors = self.commits = self.pushes = self.human = 0
        self.cost = 0.0
        self.writes, self.errs, self.gaps, self.sleeps = [], [], [], []
        self.cmds = collections.defaultdict(list)  # normalized bash command -> [(t, line)]
        self.litmt = []       # (t_call, t_result, cmd) of litmt shell calls
        self.bg_litmt = []    # (t, cmd) of litmt background commands
        self.mentions = {}    # lake run id -> first time seen in a command or tool result
        self.blocked_ms, self.longest = 0, (0, 0, "")  # ms, line, tool
        self.brief = self.final = self.lastline = None  # (line, text)
        self.after = False    # the log goes on past the window
        self.pending = {}
        self.usage = []       # usage.jsonl rows joined to this process (digest_spend)

    def seen(self, t, n):
        if t:
            if self.last and (t - self.last).total_seconds() >= GAP_S:
                self.gaps.append(((t - self.last).total_seconds(), n))
            self.first = min(self.first or t, t)
            self.last = max(self.last or t, t)

    def mention(self, text, t):
        for rid in RUN_ID.findall(text):
            self.mentions.setdefault(rid, t)


def on_message(p, n, d, t, bg):
    m = d.get("message") or {}
    role = m.get("role")
    if role == "assistant":
        p.turns += 1
        u = m.get("usage") or {}
        tok, cost = int(u.get("totalTokens") or 0), float((u.get("cost") or {}).get("total") or 0)
        p.tokens += tok
        p.cost += cost
        if m.get("model"):
            key = f'{m.get("provider", "")}/{m["model"]}'
            p.models[key] += 1
            s = p.log_spend[key]
            s[0] += tok; s[1] += cost; s[2] += 1
        for c in m.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "toolCall":
                name, args = c.get("name", "?"), c.get("arguments") if isinstance(c.get("arguments"), dict) else {}
                cmd = str(args.get("command", ""))
                p.tools[name] += 1
                p.pending[c.get("id")] = (name, cmd, t)
                p.mention(cmd, t)
                if name == "bash" and cmd:
                    p.cmds[" ".join(cmd.split())].append((t, n))
                    p.sleeps += [float(s) for s in SLEEP.findall(cmd)]
                if name in ("write", "edit") and args.get("path"):
                    p.writes.append((n, args["path"]))
                if name == "background":
                    what = str(args.get("title") or cmd)
                    bg.append((p, n, t, what))
                    if "litmt" in cmd:
                        p.bg_litmt.append((t, cmd))
        words = text_of(m.get("content"))
        if words.strip():
            p.final = (n, words)
            p.lastline = (n, "assistant: " + words)
        elif p.pending:
            p.lastline = (n, "tool call: " + "; ".join(f"{a} {b}" for a, b, _ in list(p.pending.values())[-1:]))
    elif role == "toolResult":
        name, cmd, t0 = p.pending.pop(m.get("toolCallId"), ("?", "", None))
        text = text_of(m.get("content"))
        p.mention(text, t)
        ms = int(m.get("durationMs") or 0)
        p.blocked_ms += ms
        if ms > p.longest[0]:
            p.longest = (ms, n, name)
        if "litmt" in cmd and t0 and t:
            p.litmt.append((t0, t, cmd))
        if m.get("isError"):
            p.errors += 1
            p.errs.append((t, n, error_kind(text, cmd), cmd or name))
        else:
            p.commits += "git commit" in cmd
            p.pushes += "git push" in cmd
        p.lastline = (n, f"{name} result: {text}")
    elif role == "user":
        text = text_of(m.get("content"))
        if p.brief is None:
            p.brief = (n, text)
        else:
            p.human += 1
        p.lastline = (n, "user: " + text)


def on_chat(p, n, d, t, users):
    kind, text = d.get("kind") or "", d.get("text") or ""
    if not kind and d.get("l") == 0 and ":" in text:
        kind, text = text.split(":", 1)
    if kind == "user":
        p.human += 1
        p.brief = p.brief or (n, text)
        if t:
            users.append((t, p.path, n, text))
    elif kind == "tool":
        p.turns += 1
        p.tools[text.strip().split(" ", 1)[0]] += 1
    elif kind == "talk":
        p.final = (n, text)


def scan(path, since, until, seen_ids, ranges, bg, users):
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
                p.cwd, p.sid = d.get("cwd"), d.get("id")
            if d.get("type") == "thinking_level_change":
                p.thinking.add(str(d.get("thinkingLevel")))
            t = ts_of(d.get("timestamp") or d.get("date") or (d.get("message") or {}).get("timestamp"))
            if t is not None:
                in_window = since <= t < until
                p.after |= t >= until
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
            p.seen(t, n)
            if d.get("type") == "message":
                on_message(p, n, d, t, bg)
            elif "text" in d:
                on_chat(p, n, d, t, users)
    return p if (p.turns or p.human or p.brief) else None
