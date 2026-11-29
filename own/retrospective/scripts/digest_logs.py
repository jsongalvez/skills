"""Session-log reading for digest.py: redaction helpers, one Proc per log file, the scan.

Counts only; judges nothing. See digest.py for the shapes understood.
"""
import collections
import datetime as dt
import json
import os
import re

SECRET = re.compile(
    r"((?<![A-Za-z])sk-[A-Za-z0-9_-]{12,}|ghp_[A-Za-z0-9]{20,}|gh[ousr]_[A-Za-z0-9]{20,}|xox[abpr]-[A-Za-z0-9-]{10,}"
    r"|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]+"
    r"|(?i:bearer)\s+[A-Za-z0-9._~+/=-]{16,}|(?i:(?:api[_-]?key|token|secret|password|passwd|auth[_-]?key)[\"']?\s*[:=]\s*[\"']?)\S{6,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|[A-Fa-f0-9]{40,}|[A-Za-z0-9+/]{48,}={0,2}"
    # Prefixed provider keys (Kaggle, Hugging Face, NVIDIA, Groq, Modal, Google OAuth codes): 11-14 user messages.
    r"|(?<![\w-])(?:KGAT_|hf_|nvapi-|gsk_|ak-|as-|AQ\.|\d/0A)(?=[\w.-]*[\dA-Z])[A-Za-z0-9_.-]{16,}"
    # Any 20+ char word (no - or .) mixing upper, lower beyond hex, and digits (ids and run ids are lowercase hex).
    r"|(?<![\w.-])(?=\w*[A-Z])(?=\w*[g-z])(?=\w*\d)\w{20,}(?![\w.-]))"
)
HOME = os.path.expanduser("~")
RUN_ID = re.compile(r"\b\d{8}T\d{6}Z-[0-9a-f]{6}\b")  # litmt lake run ids
SLEEP = re.compile(r"\bsleep\s+(\d+(?:\.\d+)?)")
BASH_READ = re.compile(r"\b(?:cat|sed|head|tail|less|nl|bat)\b[^|;&\n]*?([\w./~-]+/SKILL\.md)")  # a bash open
SKILL_TAG = re.compile(r'<skill name="[^"]+" location="([^"]+)"')  # pi's /skill:<name> expansion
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
        self.claude_ids = set()  # Claude Code message ids already counted
        self.agy_steps = set()   # Antigravity (step_index, type) already counted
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
        self.skill_reads = [] # (line, t, SKILL.md path, "read" | "bash" | "/skill" | "Skill tool") for digest_skills
        self.cues = []        # (line, t) of pathfinder-cue messages the pi-cue hook added
        self.parent_sid = None  # session id of the process that started this one (helper record parentSession)
        self.parent, self.children = None, []  # joined Procs (digest_spend.link_children); spend stays per row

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
        p.turns += not m.get("dup")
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
                    p.skill_reads += [(n, t, path, "bash") for path in BASH_READ.findall(cmd)]
                if name == "read" and str(args.get("path", "")).endswith("SKILL.md"):
                    p.skill_reads.append((n, t, str(args["path"]), "read"))
                if name == "skill" and args.get("skill"):  # Claude Code's Skill tool names the skill, not a path
                    p.skill_reads.append((n, t, f'{args["skill"]}/SKILL.md', "Skill tool"))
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
        if not ms and t0 and t:
            ms = max(0, int((t - t0).total_seconds() * 1000))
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
        p.skill_reads += [(n, t, loc, "/skill") for loc in SKILL_TAG.findall(text)]
        if p.brief is None:
            p.brief = (n, text)
        else:
            p.human += 1
        p.lastline = (n, "user: " + text)


def _claude_args(a):
    a = dict(a) if isinstance(a, dict) else {}
    if "file_path" in a:
        a.setdefault("path", a["file_path"])
    return a


def from_claude(d, seen_msg):
    """Claude Code log line (type user/assistant, Anthropic content blocks) -> pi-shaped messages.
    One API reply is split over several lines sharing message.id; its usage counts once."""
    m = d.get("message") or {}
    out, blocks = [], m.get("content")
    blocks = [{"type": "text", "text": blocks}] if isinstance(blocks, str) else (blocks or [])
    if d.get("type") == "assistant":
        u, mid = m.get("usage") or {}, m.get("id")
        dup = mid in seen_msg
        tok = 0 if dup else sum(int(u.get(k) or 0) for k in (
            "input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        seen_msg.add(mid)
        content = [{"type": "toolCall", "id": b.get("id"), "name": str(b.get("name", "?")).lower(),
                    "arguments": _claude_args(b.get("input"))}
                   if b.get("type") == "tool_use" else b for b in blocks if isinstance(b, dict)]
        out.append({"role": "assistant", "provider": "anthropic", "model": m.get("model"),
                    "usage": {"totalTokens": tok}, "content": content, "dup": dup})
    else:
        text = [b for b in blocks if isinstance(b, dict) and b.get("type") == "text"]
        for b in blocks:
            if isinstance(b, dict) and b.get("type") == "tool_result":
                c = b.get("content")
                out.append({"role": "toolResult", "toolCallId": b.get("tool_use_id"), "isError": bool(b.get("is_error")),
                            "content": [{"type": "text", "text": c}] if isinstance(c, str) else c})
        if text and not d.get("isMeta"):
            out.append({"role": "user", "content": text})
    return out


def _agy_session_id(path):
    parts = os.path.normpath(path).split(os.sep)
    if "brain" in parts:
        idx = parts.index("brain")
        if idx + 1 < len(parts):
            return parts[idx + 1]
    return os.path.basename(os.path.dirname(path))


def _strip_user_request(text):
    m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", text, re.S)
    return m.group(1).strip() if m else text.strip()


def _is_automated_agy_prompt(text):
    return text.startswith("Do not call any tools, read files, or run commands.")


def on_antigravity(p, n, d, t, users):
    """Consume one Antigravity transcript_full.jsonl row; dedupe by (step_index, type)."""
    p.cwd = p.cwd or "antigravity"
    p.sid = p.sid or _agy_session_id(p.path)
    tp = d.get("type") or ""
    si = d.get("step_index")
    if si is not None:
        key = (si, tp)
        if key in p.agy_steps:
            return
        p.agy_steps.add(key)
    content = d.get("content") if isinstance(d.get("content"), str) else ""
    if tp == "USER_INPUT":
        text = _strip_user_request(content)
        if text:
            if p.brief is None:
                p.brief = (n, text)
            else:
                p.human += 1
            p.lastline = (n, "user: " + text)
            if t and not _is_automated_agy_prompt(text):
                users.append((t, p.path, n, text))
    elif tp == "PLANNER_RESPONSE":
        p.turns += 1
        inp = int(d.get("input_tokens") or 0)
        cr = int(d.get("cache_read_tokens") or 0)
        out = int(d.get("output_tokens") or 0)
        tok = inp + cr + out
        p.tokens += tok
        model = d.get("model") or "unknown"
        mkey = f"antigravity/{model}"
        p.models[mkey] += 1
        s = p.log_spend[mkey]
        s[0] += tok
        s[2] += 1
        tcs = d.get("tool_calls") or []
        if isinstance(tcs, list):
            for tc in tcs:
                if not isinstance(tc, dict):
                    continue
                name = str(tc.get("name") or "?")
                args = tc.get("args") if isinstance(tc.get("args"), dict) else {}
                p.tools[name] += 1
                fpath = str(args.get("Path") or "")
                cmd = str(args.get("CommandLine") or "")
                if name == "read_file" and fpath.endswith("SKILL.md"):
                    p.skill_reads.append((n, t, fpath, "read"))
                if name in ("write_file", "edit_file") and fpath:
                    p.writes.append((n, fpath))
                if name == "run_command" and cmd:
                    p.cmds[" ".join(cmd.split())].append((t, n))
                    p.sleeps += [float(sv) for sv in SLEEP.findall(cmd)]
                    p.skill_reads += [(n, t, sp, "bash") for sp in BASH_READ.findall(cmd)]
                    p.mention(cmd, t)
                    p.commits += "git commit" in cmd
                    p.pushes += "git push" in cmd
                    if "litmt" in cmd and t:
                        p.litmt.append((t, t, cmd))
        if content.strip():
            p.mention(content, t)
            p.final = (n, content)
            p.lastline = (n, "assistant: " + content)
    elif tp in ("GENERIC", "ERROR_MESSAGE"):
        if content:
            p.mention(content, t)
        if d.get("status") == "ERROR" or tp == "ERROR_MESSAGE" or d.get("error"):
            err_msg = str(d.get("error") or content)
            p.errors += 1
            p.errs.append((t, n, error_kind(err_msg, ""), err_msg[:120]))
        if content.strip():
            p.lastline = (n, f"{tp.lower()}: {content}")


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
    claude_cost = 0.0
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
            if d.get("type") == "cost-state" and d.get("totalCostUSD") is not None:
                try:
                    claude_cost = float(d["totalCostUSD"])
                except (TypeError, ValueError):
                    pass
                continue
            t = ts_of(d.get("timestamp") or d.get("date") or d.get("created_at") or (d.get("message") or {}).get("timestamp"))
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
            if d.get("type") == "custom_message" and d.get("customType") == "pathfinder-cue":
                p.cues.append((n, t))
            if d.get("type") == "message":
                on_message(p, n, d, t, bg)
            elif d.get("type") in ("USER_INPUT", "PLANNER_RESPONSE", "GENERIC", "ERROR_MESSAGE", "SYSTEM_MESSAGE") and "step_index" in d:
                on_antigravity(p, n, d, t, users)
            elif d.get("type") in ("assistant", "user") and isinstance(d.get("message"), dict):
                p.cwd = p.cwd or d.get("cwd")
                p.sid = p.sid or d.get("sessionId")
                for m in from_claude(d, p.claude_ids):
                    on_message(p, n, {"message": m}, t, bg)
            elif "text" in d:
                on_chat(p, n, d, t, users)
    if p.cost == 0.0 and claude_cost > 0.0 and (p.turns or p.human or p.brief):
        p.cost = claude_cost
        if p.log_spend:
            top = max(p.log_spend, key=lambda k: p.log_spend[k][0])
            p.log_spend[top][1] = claude_cost
    return p if (p.turns or p.human or p.brief) else None
