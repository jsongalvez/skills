"""Session-log reading for digest.py: redaction helpers, one Proc per log file, the scan.

Counts only; judges nothing. See digest.py for the shapes understood.
"""
import collections
import datetime as dt
import json
import os
import re
import shlex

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
RUN_ID = re.compile(r"\b\d{8}T\d{6}Z-[0-9a-f]{6}\b")  # value-lake run ids
SLEEP = re.compile(r"\bsleep\s+(\d+(?:\.\d+)?)")
BASH_READ = re.compile(r"\b(?:cat|sed|head|tail|less|nl|bat)\b[^|;&\n]*?([\w./~-]+/SKILL\.md)")  # a bash open
SKILL_TAG = re.compile(r'<skill name="[^"]+" location="([^"]+)"')  # pi's /skill:<name> expansion
SKILL_BODY = re.compile(r'<skill name="([^"]+)"[^>]*>.*?</skill>', re.S)  # shown as /skill:<name> in owner turns
# A read inside a codemode script: tools.read({path: "...SKILL.md", offset?, limit?}).
CODEMODE_READ = re.compile(r"tools\.read\(\s*\{([^{}]*)\}")
CODEMODE_PATH = re.compile(r"""\bpath\s*:\s*(["'`])([^"'`$]+?SKILL\.md)\1""")
PARTIAL_ARG = re.compile(r"\b(?:offset|limit)\s*:\s*[^\s,}]")
RELAY = re.compile(r"^\[[\w .-]{2,30}: ")  # "[T3 Code: the agent in ...]": a machine relay, not the owner typing
MIRROR_S = 120  # the same owner text in another log this close in time is a mirror, listed once
GAP_S = 120  # a pause between two log entries at least this long is listed
# Landed commits and pushes are counted from what git printed, never from the command's words: a
# rejected or masked attempt prints no landing line, a commit run through another tool still does
# (seen: a hook-rejected commit hidden by `|| echo` counted as one; a commit inside an MCP check runner
# and `gh repo create --push` counted as zero).
# Recognize literal command positions, not shell argument text. This is a log reader, not a
# shell evaluator: substitutions, generated scripts and dynamic codemode calls are not evidence.
_SHELL_SYNTAX = re.compile(
    r"""(?P<literal>'[^']*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`)"""
    r"|(?P<escape>\\.)|(?P<comment>(?<![^ \t\r\n;&|(])#[^\n]*)"
    r"|(?P<here>(?<!<)<<-?(?!<))|(?P<redirect>[<>]&|&>>?|>[|])"
    r"|(?P<subopen>[$<>]\(|\$\{)|(?P<lparen>\()|(?P<rparen>\))|(?P<brace>\})|(?P<boundary>[;&|\n])"
    r"""|(?P<unknown>['"`]|\\\Z)""", re.S,
)
_HERE_WORD = re.compile(r"""[ \t]*('[^'\n]*'|"[^"\n]*"|\\?[^\s;&|<>'"]+)(?=[ \t\r\n;&|]|$)""")
_JS_LITERAL = r"""(?P<quote>['"`])(?P<body>(?:\\.|(?!(?P=quote))[^\\])*)(?P=quote)"""
_CODEMODE_BASH = re.compile(
    r"\btools\.bash\(\s*\{\s*(?:command|'command'|\"command\")\s*:\s*" + _JS_LITERAL
    + r"""(?=\s*[,}])|//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|`(?:\\.|[^`\\])*`""",
    re.S,
)
_JS_ESCAPE = re.compile(r"\\(.)|(\$\{)", re.S)
_JS_COOKED = {"n": "\n", "r": "\r", "t": "\t", "\n": "", **{c: c for c in "\\'\"`$"}}
_ENV_ASSIGN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_ENV_ARG = {"-u", "--unset", "-C", "--chdir"}
_ENV_FLAG = {"-i", "--ignore-environment", "-"}
_GIT_ARG = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env"}
_GIT_FLAG = {"-P", "-p", "--no-pager", "--paginate", "--bare", "--literal-pathspecs",
             "--glob-pathspecs", "--noglob-pathspecs", "--icase-pathspecs", "--no-optional-locks"}
_CLI_DIAGNOSTIC = re.compile(r"^[ \t]*(?:usage:[ \t]+([\w.-]+)(?=[ \t]|$)|([\w.-]+):[ \t]+error:)", re.M)
_GIT_DIAGNOSTICS = {"git", "pre-commit", "commit-msg", "pre-push", "pre-receive"}
_GROUP_PREFIX = {"if", "then", "elif", "else", "do", "!", "{"}
_GROUP_CLOSE = {"}", "fi", "done", "esac"}
_SHELL_SETUP_CMDS = {"cd", "pushd", "popd", "export", "unset", "true", ":", "set", "umask", "pwd"}
_HOOK_EVIDENCE = re.compile(r"\bhook\b|pre-commit|commit-msg|pre-push|pre-receive", re.I)
_GIT_VERB_ARGS = {
    "commit": {"-m", "--message", "-F", "--file", "-C", "--reuse-message", "-c", "--reedit-message",
               "--fixup", "--squash", "--author", "--date", "--cleanup", "--trailer", "--pathspec-from-file"},
    "push": {"-o", "--push-option", "--repo", "--receive-pack", "--exec"},
}
_EXIT_CODE = re.compile(r"(?:exited with code|exit (?:code|status)) (\d+)", re.I)
COMMIT_OUT = re.compile(r"^\[[^\]\n]*?\b([0-9a-f]{7,40})\] ", re.M)  # `[main (root-commit) 010e9ce] msg`
PUSH_TO = re.compile(r"^To (\S+)\s*$", re.M)
PUSH_REF = re.compile(r"^ ?[ +*=-]?\s+(\[new (?:branch|tag)\]|[0-9a-f]{7,40}\.\.\.?[0-9a-f]{7,40})\s+\S+\s+->\s+(\S+)", re.M)
AGY_TASK = re.compile(r"task id: (\S+/task-\d+)")
AGY_DONE = re.compile(r'Task id "(\S+/task-\d+)" finished with result:(.*)', re.S)
AGY_EXIT = re.compile(r"Command exited with code (\d+)")
BG_START = re.compile(r"Started (bg-[0-9a-f]+) \(pid \d+, log ([^)]+)\)")
BG_ID = re.compile(r"\bbg-[0-9a-f]{6,16}\b")
# Error kinds, first match wins; the text searched is the failed tool result. Kinds tied to a git
# write are checked only when the command makes one (seen: `git log` plus the word
# "hook" in a path listing was labelled a hook rejection).
ERROR_KINDS = [
    ("timeout", re.compile(r"timed? ?out|timeout", re.I)),
    ("hook rejected", _HOOK_EVIDENCE),
    ("commit refused", None),  # a commit ran, failed, and git printed no landed commit
    ("missing tool", re.compile(r"command not found|No module named|not installed|ModuleNotFoundError")),
    ("ENOENT", re.compile(r"No such file or directory|ENOENT|cannot access|does not exist")),
    ("non-zero exit", _EXIT_CODE),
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


def _after_heredocs(src, pos, pending):
    """Skip data lines, not commands, for the literal heredocs on the completed shell line."""
    for marker, strip_tabs in pending:
        while pos < len(src):
            end = src.find("\n", pos)
            if end < 0:
                end = len(src)
            line = src[pos:end]
            pos = min(end + 1, len(src))
            if (line.lstrip("\t") if strip_tabs else line) == marker:
                break
        else:
            return len(src)
    return pos


def _literal_words(src):
    try:
        return shlex.split(src)
    except ValueError:
        return []  # incomplete log text, not a proven command


def _is_subshell_open(raw_before):
    if not raw_before.strip():
        return True
    return raw_before[-1] in " \t\r\n" and set(_literal_words(raw_before)).issubset(_GROUP_PREFIX)


def _shell_argv(src):
    """Split at unquoted operators, then use shlex for argv. Leave opaque syntax unattributed."""
    start = pos = 0
    parts, pending, closers = [], [], []
    opaque_start = None
    subshell_depth = 0
    after_subshell = False
    while (m := _SHELL_SYNTAX.search(src, pos)) is not None:
        pos = m.end()
        if m["unknown"]:
            return
        if m["subopen"]:
            if not closers:
                opaque_start = m.start()
            closers.append("}" if m["subopen"] == "${" else ")")
        elif m["lparen"]:
            if closers:
                closers.append(")")
            elif (
                not after_subshell
                and not src.startswith("((", m.start())
                and _is_subshell_open("".join(parts) + src[start:m.start()])
            ):
                parts.clear()
                start = pos
                subshell_depth += 1
            else:
                opaque_start = m.start()
                closers.append(")")
        elif m["rparen"] or m["brace"]:
            if closers and m[0] == closers[-1]:
                closers.pop()
                if not closers:
                    parts.append(src[start:opaque_start] + "$substitution")
                    start = pos
            elif not closers and m["rparen"] and subshell_depth:
                if not after_subshell:
                    yield _literal_words("".join(parts) + src[start:m.start()])
                parts.clear()
                start = pos
                subshell_depth -= 1
                after_subshell = True
        elif m["here"]:
            marker = _HERE_WORD.match(src, pos)
            words = _literal_words(marker[1]) if marker else []
            if len(words) != 1:
                return
            pending.append((words[0], m["here"] == "<<-"))
            pos = marker.end()
        elif m["boundary"]:
            if not closers:
                if not after_subshell:
                    yield _literal_words("".join(parts) + src[start:m.start()])
                parts.clear()
                after_subshell = False
            if m["boundary"] == "\n" and pending:
                pos = _after_heredocs(src, pos, pending)
                pending.clear()
            if not closers:
                start = pos
        elif not closers:
            if m["escape"] == "\\\n" or m["comment"]:
                parts.append(src[start:m.start()])
                start = pos
            elif m["literal"] and m[0].startswith("`"):
                parts.append(src[start:m.start()] + "$substitution")
                start = pos
    if not closers and not subshell_depth and not after_subshell:
        yield _literal_words("".join(parts) + src[start:])


def _shell_scripts(src, codemode):
    if not codemode:
        yield src
        return
    for m in _CODEMODE_BASH.finditer(src):
        if m["body"] is None:
            continue
        escapes = list(_JS_ESCAPE.finditer(m["body"]))
        # Only static strings in the known shell-call field, never arbitrary strings or JS.
        if any((e[2] and m["quote"] == "`") or (e[1] and e[1] not in _JS_COOKED) for e in escapes):
            continue
        yield _JS_ESCAPE.sub(lambda e: _JS_COOKED[e[1]] if e[1] else e[2], m["body"])


def _command_argv(argv):
    """Strip only known command-position prefixes; ordinary operands cannot start a command."""
    i = 0
    # These shell keywords leave the first simple command in the same segment.
    while i < len(argv) and argv[i] in _GROUP_PREFIX:
        i += 1
    if i < len(argv) and argv[i] in _GROUP_CLOSE:
        return []
    while i < len(argv) and _ENV_ASSIGN.match(argv[i]):
        i += 1
    if i < len(argv) and os.path.basename(argv[i]) == "env":
        i += 1
        while i < len(argv):
            word = argv[i]
            if word == "--":
                i += 1
                break
            if word in _ENV_ARG:
                i += 2
            elif word in _ENV_FLAG or word.startswith(("--unset=", "--chdir=")) or _ENV_ASSIGN.match(word):
                i += 1
            else:
                break
        while i < len(argv) and _ENV_ASSIGN.match(argv[i]):
            i += 1
    if i < len(argv) and argv[i] == "command":
        i += 1
        if i < len(argv) and argv[i] in {"-p", "--"}:
            i += 1
    return argv[i:]


def _git_write_options(verb, args):
    values = _GIT_VERB_ARGS[verb]
    words = iter(args)
    for word in words:
        if word == "--":
            return
        if word in values:
            next(words, None)
        elif word.startswith("-"):
            yield word


def _git_command_info(cmd, codemode=False):
    writes, other_cmds = set(), set()
    for src in _shell_scripts(cmd, codemode):
        for argv in _shell_argv(src):
            argv = _command_argv(argv)
            if not argv:
                continue
            name = os.path.basename(argv[0])
            args = argv[1:]
            if name == "gh" and args[:2] == ["repo", "create"] and "--push" in args[2:]:
                writes.add("push")
                continue
            if name != "git":
                if name not in _SHELL_SETUP_CMDS:
                    other_cmds.add(name)
                continue
            i = 0
            while i < len(args):
                word = args[i]
                if word in _GIT_ARG:
                    i += 2
                elif word in _GIT_FLAG or ("=" in word and word.partition("=")[0] in _GIT_ARG):
                    i += 1
                else:
                    break
            verb, *opts = args[i:] or [""]
            if verb in _GIT_VERB_ARGS:
                non_writing = {"--dry-run", "--help", "-h"} | ({"-n"} if verb == "push" else set())
                if non_writing.isdisjoint(_git_write_options(verb, opts)):
                    writes.add(verb)
    return writes, other_cmds


def _non_git_diagnostic(text, other_cmds):
    if not other_cmds:
        return False
    usage, errors = set(), set()
    for program, term in _CLI_DIAGNOSTIC.findall(text):
        (usage if program else errors).add(program or term)
    # Named errors are explicit; bare usage can be successful help.
    exit_code = _EXIT_CODE.search(text)
    non_git_errors = errors - _GIT_DIAGNOSTICS
    card_usage_err = "card" in usage and exit_code is not None and exit_code[1] == "2"
    if not (non_git_errors or card_usage_err):
        return False
    # In a compound command, explicit Git hook evidence wins unless a diagnostic names
    # one of the non-Git commands present in the invocation.
    named = non_git_errors | ({"card"} if card_usage_err else set())
    if _HOOK_EVIDENCE.search(text) and not (named & other_cmds):
        return False
    return True


def error_kind(text, cmd, *, codemode=False):
    writes, other_cmds = _git_command_info(cmd, codemode)
    if _non_git_diagnostic(text, other_cmds):
        m = _EXIT_CODE.search(text)
        return f"exit {m[1]}" if m and m[1] != "0" else "CLI diagnostic"
    for kind, rx in ERROR_KINDS:
        if kind == "commit refused":
            if "commit" in writes and not COMMIT_OUT.search(text) and "nothing to commit" not in text:
                return kind
            continue
        m = rx.search(text)
        if m and (kind != "hook rejected" or writes):
            return f"exit {m[1]}" if kind == "non-zero exit" else kind
    return "other"


class Proc:
    def __init__(self, path, kind, value_cmd=""):
        self.path, self.kind = path, kind
        self.value_cmd = value_cmd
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
        self.value_calls = []    # (t_call, t_result, cmd) of matched value-CLI shell calls
        self.bg_value_calls = [] # (t, cmd) of matched value-CLI background commands
        self.mentions = {}    # lake run id -> first time seen in a command or tool result
        self.blocked_ms, self.longest = 0, (0, 0, "")  # ms, line, tool
        self.brief = self.final = self.lastline = None  # (line, text)
        self.after = False    # the log goes on past the window
        self.pending = {}
        self.usage = []       # usage.jsonl rows joined to this process (digest_spend)
        self.skill_reads = [] # (line, t, SKILL.md path, how) for digest_skills; how in SKILL_HOW
        self.skill_calls = {} # tool call id -> [(line, t, path, how)] awaiting the result that confirms them
        self.owner_msgs = []  # (t, path, line, text) user-role messages; owner turns only in an owner store
        self.chat_bound = False  # an OptChat profile binding (custom optchat.profile): the owner's chat
        self.parent_sid = None  # session id of the process that started this one (helper record parentSession)
        self.parent, self.children = None, []  # joined Procs (digest_spend.link_children); spend stays per row
        self.landed = set()     # commit hashes and (remote, ref, update) pushes shown to have landed
        self.unlanded = []      # (line, "commit" | "push", command, result text, t_call, t_result): no landing seen yet
        self.agy_calls = []     # Antigravity (name, command, t) of the last planner step, awaiting results in order
        self.agy_bg = {}        # Antigravity background task id -> (name, command, t) awaiting its finish message
        self.agy_exits = {}     # Antigravity background task id -> exit code from its finish message, or "unknown"

    def seen(self, t, n):
        if t:
            if self.last and (t - self.last).total_seconds() >= GAP_S:
                self.gaps.append(((t - self.last).total_seconds(), n))
            self.first = min(self.first or t, t)
            self.last = max(self.last or t, t)

    def mention(self, text, t):
        for rid in RUN_ID.findall(text):
            self.mentions.setdefault(rid, t)


def tool_result(p, n, cmd, text, t0=None, t1=None, *, codemode=False):
    """Keep positive Git output; do not infer failed writes from a named CLI diagnostic."""
    writes, other_cmds = _git_command_info(cmd, codemode)
    ambiguous = _non_git_diagnostic(text, other_cmds)
    if "commit" in writes:
        shas = set(COMMIT_OUT.findall(text))
        p.commits += len(shas - p.landed)
        p.landed |= shas
        if not shas and not ambiguous:
            p.unlanded.append((n, "commit", cmd, text, t0, t1))
    if "push" in writes:
        dest = PUSH_TO.search(text)
        refs = {(dest.group(1), ref, upd) for upd, ref in PUSH_REF.findall(text)} if dest else set()
        p.pushes += bool(refs - p.landed)
        p.landed |= refs
        if not refs and not ambiguous:
            p.unlanded.append((n, "push", cmd, text, t0, t1))


REPO_DIR = re.compile(r"(?:\bcd|\bgit\s+-C)\s+([~/][^\s;&|)`\"']*)")
HEX = re.compile(r"\b[0-9a-f]{7,40}\b")
SLACK_S = 120  # a quiet commit's time may sit this far outside its tool call (matched by hash too)
PUSH_SLACK_S = 10  # a push is matched by time alone, so its window stays tight


def _repo_commits(top, since, until, run):
    out = run(["git", "-C", top, "log", "--all", "--format=%H %ct",
               f"--since={since.timestamp() - 86400:.0f}", f"--until={until.timestamp() + 86400:.0f}"])
    return [(h, int(c)) for h, c in (ln.split() for ln in out.splitlines() if ln.count(" ") == 1)]


def _push_times(top, run):
    refs = run(["git", "-C", top, "for-each-ref", "--format=%(refname)", "refs/remotes"]).split()
    out = []
    for ref in refs:
        for ln in run(["git", "-C", top, "reflog", "show", "--date=unix", "--format=%gd|%gs", ref]).splitlines():
            when, _, what = ln.partition("|")
            if what.startswith("update by push") and "@{" in when:
                out.append((ref, int(when.rsplit("@{", 1)[1].rstrip("}"))))
    return out


def reconcile(procs, since, until, repos=(), run=None):
    """A quiet commit (`-q`, output piped away) prints no `[branch sha]` line. It counts as landed when its
    result names a hash that the repo's history has with a commit time inside the call; a quiet push counts
    when the repo's remote-tracking reflog records an "update by push" inside the call (git is the record,
    not the command's words). Anything else stays an attempt with no landing seen."""
    import subprocess
    run = run or (lambda argv: subprocess.run(argv, capture_output=True, text=True, timeout=30).stdout)
    tops, index = {}, []
    def top_of(d):
        d = os.path.expanduser(d)
        if d not in tops:
            tops[d] = run(["git", "-C", d, "rev-parse", "--show-toplevel"]).strip() if os.path.isdir(d) else ""
        return tops[d]
    dirs = set(repos)
    own = lambda p, cmd: set(REPO_DIR.findall(cmd)) | ({p.cwd} if p.cwd and os.path.isabs(p.cwd) else set())
    for p in procs:
        for n, kind, cmd, *_ in p.unlanded:
            dirs |= own(p, cmd)
    pushes = {}
    for top in {top_of(d) for d in dirs} - {""}:
        index += _repo_commits(top, since, until, run)
        pushes[top] = _push_times(top, run)
    for p in procs:
        keep = []
        for a in p.unlanded:
            n, kind, cmd, text, t0, t1 = a
            lo = (t0 or t1).timestamp() - SLACK_S if (t0 or t1) else None
            hi = (t1 or t0).timestamp() + SLACK_S if (t1 or t0) else None
            if lo is None:
                hits = set()
            elif kind == "commit":
                hits = {h for h, c in index if lo <= c <= hi and any(h.startswith(x) for x in HEX.findall(text))}
            else:
                tops_here = {top_of(d) for d in own(p, cmd)} - {""}
                hits = {(top, ref, c) for top in tops_here for ref, c in pushes.get(top, [])
                        if lo + SLACK_S - PUSH_SLACK_S <= c <= hi - SLACK_S + PUSH_SLACK_S}
            if hits - p.landed:
                p.commits += len(hits - p.landed) if kind == "commit" else 0
                p.pushes += kind == "push"
                p.landed |= hits
            elif not hits:
                keep.append(a)
        p.unlanded = keep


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
                cmd = str(args.get("command") or (args.get("code") if name == "codemode" else "") or "")
                p.tools[name] += 1
                p.pending[c.get("id")] = (name, cmd, t)
                p.mention(cmd, t)
                if name in ("bash", "codemode") and cmd:
                    p.cmds[" ".join(cmd.split())].append((t, n))
                    p.sleeps += [float(s) for s in SLEEP.findall(cmd)]
                    p.skill_reads += [(n, t, path, "bash") for path in BASH_READ.findall(cmd)]
                calls = []
                if name == "read" and str(args.get("path", "")).endswith("SKILL.md"):
                    part = args.get("offset") is not None or args.get("limit") is not None
                    calls.append((n, t, str(args["path"]), "read partial" if part else "read"))
                if name == "codemode":
                    for body in CODEMODE_READ.findall(cmd):
                        m_path = CODEMODE_PATH.search(body)
                        if m_path:
                            calls.append((n, t, m_path.group(2),
                                          "codemode partial" if PARTIAL_ARG.search(body) else "codemode"))
                if calls:
                    p.skill_calls[c.get("id")] = calls
                if name == "skill" and args.get("skill"):  # Claude Code's Skill tool names the skill, not a path
                    p.skill_reads.append((n, t, f'{args["skill"]}/SKILL.md', "Skill tool"))
                if name in ("write", "edit") and args.get("path"):
                    p.writes.append((n, args["path"]))
                if name == "background":
                    what = str(args.get("title") or cmd)
                    bg.append((p, n, t, what))
                    if p.value_cmd and p.value_cmd in cmd:
                        p.bg_value_calls.append((t, cmd))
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
        if p.value_cmd and p.value_cmd in cmd and t0 and t:
            p.value_calls.append((t0, t, cmd))
        for bid, log_path in BG_START.findall(text):
            what = f"{bid}: {cmd or os.path.basename(log_path)}"
            bg.append((p, n, t0 or t, what, bid, log_path))
            if p.value_cmd and p.value_cmd in cmd and (t0 or t):
                p.bg_value_calls.append((t0 or t, cmd))
        if m.get("isError"):
            p.errors += 1
            p.errs.append((t, n, error_kind(text, cmd, codemode=name == "codemode"), cmd or name))
        confirm_skill_reads(p, p.skill_calls.pop(m.get("toolCallId"), []), text, bool(m.get("isError")))
        tool_result(p, n, cmd, text, t0, t, codemode=name == "codemode")
        p.lastline = (n, f"{name} result: {text}")
    elif role == "user":
        text = text_of(m.get("content"))
        p.skill_reads += [(n, t, loc, "/skill") for loc in SKILL_TAG.findall(text)]
        said = SKILL_BODY.sub(lambda s: "/skill:" + s.group(1), text).strip()
        if t and said and not RELAY.match(said):
            p.owner_msgs.append((t, p.path, n, said))
        if p.brief is None:
            p.brief = (n, text)
        else:
            p.human += 1
        p.lastline = (n, "user: " + text)


def confirm_skill_reads(p, calls, text, failed):
    """Keep a SKILL.md read only as its result shows it: a read tool call that did not fail; a codemode read
    whose output shows the file's front matter (name: <skill>), or, for a partial read (offset/limit) that
    may skip the front matter, a script that did not fail. Anything else is kept as "unseen": the call ran
    but the model may never have seen the file (an awaited read whose value was not returned)."""
    for n, t, path, how in calls:
        if how.startswith("read"):
            ok = not failed
        else:
            name = os.path.basename(os.path.dirname(os.path.normpath(path)))
            ok = bool(re.search(r"^name:\s*['\"]?" + re.escape(name) + r"['\"]?\s*$", text, re.M)) or (
                how.endswith("partial") and not failed)
        if ok:
            p.skill_reads.append((n, t, path, how))
        elif not failed or how.startswith("codemode"):
            p.skill_reads.append((n, t, path, how + " unseen"))


def owner_store(p):
    """Does this log hold the owner's own chat? Pi's session store, bound to an OptChat profile, and not a
    helper run (no helper record). Agents' own `pi -p` probes in the same store carry no binding; helper
    briefs and guidance live in helper logs. Chat logs and Antigravity transcripts add their user messages
    during the scan. (A plain-pi chat with no OptChat binding is not counted: none on this host, 2026-12-05.)"""
    return "/.pi/agent/sessions/" in str(p.path) and p.rec is None and p.chat_bound


def dedupe_users(users):
    """One row per owner turn: drop exact repeats (same log, time, text) and mirrors (the same text in
    another log within MIRROR_S seconds, e.g. a forked session or a chat-log copy); the first copy stays."""
    out, last = [], {}
    for u in sorted(users, key=lambda u: (u[0], u[1], u[2])):
        key = " ".join(str(u[3]).split())
        prev = last.get(key)
        if prev and ((prev[1] == u[1] and prev[0] == u[0]) or
                     (prev[1] != u[1] and abs((u[0] - prev[0]).total_seconds()) <= MIRROR_S)):
            continue
        last[key] = u
        out.append(u)
    return out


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


def on_antigravity(p, n, d, t, users, bg=None):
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
        p.agy_calls = []
        if isinstance(tcs, list):
            for tc in tcs:
                if not isinstance(tc, dict):
                    continue
                name = str(tc.get("name") or "?")
                args = tc.get("args") if isinstance(tc.get("args"), dict) else {}
                p.tools[name] += 1
                fpath = str(args.get("Path") or "")
                cmd = str(args.get("CommandLine") or "")
                # A check runner's commands count as shell too: their results carry git's output.
                runs = cmd or "\n".join(str(c.get("command", "")) for c in args.get("commands") or [] if isinstance(c, dict))
                p.agy_calls.append((name, runs, t))
                if name == "read_file" and fpath.endswith("SKILL.md"):
                    p.skill_reads.append((n, t, fpath, "read"))
                if name in ("write_file", "edit_file") and fpath:
                    p.writes.append((n, fpath))
                if name == "run_command" and cmd:
                    p.cmds[" ".join(cmd.split())].append((t, n))
                    p.sleeps += [float(sv) for sv in SLEEP.findall(cmd)]
                    p.skill_reads += [(n, t, sp, "bash") for sp in BASH_READ.findall(cmd)]
                    p.mention(cmd, t)
                    if p.value_cmd and p.value_cmd in cmd and t:
                        p.value_calls.append((t, t, cmd))
        if content.strip():
            p.mention(content, t)
            p.final = (n, content)
            p.lastline = (n, "assistant: " + content)
    elif tp in ("GENERIC", "ERROR_MESSAGE"):
        # Results follow their planner step's calls in order (2288 of 2292 retained steps, 2026-12-03).
        name, cmd, t0 = p.agy_calls.pop(0) if p.agy_calls else ("?", "", None)
        if content:
            p.mention(content, t)
        task = AGY_TASK.search(content) if d.get("status") == "RUNNING" else None
        if task:
            p.agy_bg[task.group(1)] = (name, cmd, t0)
            if bg is not None:  # without this, Antigravity terminals read as zero background commands
                bg.append((p, n, t0 or t, f"{task.group(1).rsplit('/', 1)[-1]}: {cmd or name}", task.group(1), None))
        else:
            _agy_result(p, n, t0, t, cmd, str(d.get("error") or content),
                        d.get("status") == "ERROR" or tp == "ERROR_MESSAGE" or bool(d.get("error")))
        if content.strip():
            p.lastline = (n, f"{tp.lower()}: {content}")
    elif tp == "SYSTEM_MESSAGE":
        done = AGY_DONE.search(content)
        if done:
            code = AGY_EXIT.search(done.group(2))
            p.agy_exits[done.group(1)] = code.group(1) if code else "unknown"
        if done and done.group(1) in p.agy_bg:
            name, cmd, t0 = p.agy_bg.pop(done.group(1))
            p.mention(done.group(2), t)
            _agy_result(p, n, t0, t, cmd, done.group(2), False)


def _agy_result(p, n, t0, t, cmd, text, failed):
    """One Antigravity tool result: a non-zero shell exit is an error too (status stays DONE)."""
    code = AGY_EXIT.search(text)
    if failed or (code and code.group(1) != "0"):
        p.errors += 1
        p.errs.append((t, n, error_kind(text, cmd), (cmd or text)[:120]))
    if p.value_cmd and p.value_cmd in cmd and t0 and t:  # the call's real span, so a job it closes joins it
        p.value_calls.append((t0, t, cmd))
    tool_result(p, n, cmd, text, t0, t)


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


def scan(path, since, until, seen_ids, ranges, bg, users, value_cmd=""):
    p = Proc(path, "log", value_cmd=value_cmd)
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
            if d.get("type") == "custom" and d.get("customType") == "optchat.profile":
                p.chat_bound = True  # written before the window opens too, so read it outside the window check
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
            if d.get("type") == "message":
                on_message(p, n, d, t, bg)
            elif d.get("type") in ("USER_INPUT", "PLANNER_RESPONSE", "GENERIC", "ERROR_MESSAGE", "SYSTEM_MESSAGE") and "step_index" in d:
                on_antigravity(p, n, d, t, users, bg)
            elif d.get("type") in ("assistant", "user") and isinstance(d.get("message"), dict):
                p.cwd = p.cwd or d.get("cwd")
                p.sid = p.sid or d.get("sessionId")
                for m in from_claude(d, p.claude_ids):
                    on_message(p, n, {"message": m}, t, bg)
            elif "text" in d:
                on_chat(p, n, d, t, users)
    for calls in p.skill_calls.values():  # no result in the log: the read was never seen
        p.skill_reads += [(n, t, path, how + " unseen") for n, t, path, how in calls]
    p.skill_calls = {}
    if p.cost == 0.0 and claude_cost > 0.0 and (p.turns or p.human or p.brief):
        p.cost = claude_cost
        if p.log_spend:
            top = max(p.log_spend, key=lambda k: p.log_spend[k][0])
            p.log_spend[top][1] = claude_cost
    return p if (p.turns or p.human or p.brief) else None


def harness_of(path):
    """Which harness wrote a log, from its path (background-command coverage differs by harness)."""
    path = str(path or "")
    if "transcript_full.jsonl" in path or "antigravity" in path:
        return "antigravity"
    if "/.claude/" in path:
        return "claude-code"
    if "/.optchat/" in path:
        return "optchat"
    return "pi" if "/.pi/" in path else "other"


def join_bg_exits(bg, procs, bg_dirs, since, until):
    """Join background commands with their exits: OptChat runs/background/*.exit files, Antigravity task
    finish messages. Keeps 'unknown' when no exit was recorded; adds window .exit files not seen in tool
    results. Each row names its harness."""
    import glob as _glob
    by_id = {}
    out = []
    for entry in bg:
        p, n, t, what = entry[:4]
        bid = entry[4] if len(entry) > 4 else None
        log_path = entry[5] if len(entry) > 5 else None
        if bid and bid in by_id:
            continue
        rec = {"proc": p, "line": n, "t": t, "what": what, "id": bid, "log": log_path, "exit": None,
               "harness": harness_of(p.path if p else log_path)}
        if bid and p is not None and bid in getattr(p, "agy_exits", {}):
            rec["exit"] = p.agy_exits[bid]
        if bid:
            by_id[bid] = rec
        out.append(rec)

    dirs = {os.path.expanduser(d) for d in bg_dirs if d}
    for rec in out:
        if rec["log"]:
            dirs.add(os.path.dirname(os.path.expanduser(rec["log"])))

    for d in sorted(dirs):
        if not os.path.isdir(d):
            continue
        for ep in sorted(_glob.glob(os.path.join(d, "bg-*.exit"))):
            bid = os.path.basename(ep)[:-5]
            try:
                mt = os.path.getmtime(ep)
                code = open(ep, encoding="utf-8", errors="replace").read().strip()
            except OSError:
                continue
            et = dt.datetime.fromtimestamp(mt, dt.timezone.utc)
            if bid in by_id:
                by_id[bid]["exit"] = code if code != "" else "unknown"
                continue
            if not (since <= et < until):
                continue
            lp = ep[:-5] + ".log"
            head = ""
            if os.path.isfile(lp):
                try:
                    head = open(lp, encoding="utf-8", errors="replace").read(140)
                except OSError:
                    pass
            rec = {"proc": None, "line": 0, "t": et, "what": f"{bid}: {head or os.path.basename(ep)}",
                   "id": bid, "log": lp if os.path.isfile(lp) else ep, "exit": code if code != "" else "unknown",
                   "harness": harness_of(ep)}
            by_id[bid] = rec
            out.append(rec)

    for rec in out:
        if rec["exit"] is None and rec["log"]:
            ep = rec["log"][:-4] + ".exit" if rec["log"].endswith(".log") else rec["log"] + ".exit"
            if os.path.isfile(ep):
                try:
                    code = open(ep, encoding="utf-8", errors="replace").read().strip()
                    rec["exit"] = code if code != "" else "unknown"
                except OSError:
                    pass
    out.sort(key=lambda r: r["t"] or since)
    return out
