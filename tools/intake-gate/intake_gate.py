#!/usr/bin/env python3
"""intake-gate: hold mutating and delegated tool calls until the owner says go.

One deterministic per-session state machine shared by thin adapters for agy hooks,
Claude Code hooks, and the Pi extension (pi-intake-gate.ts). Delegates to the same
rules as runtime/policy_engine.py with externalized config.

States (closed set):
  INTAKE_READ_ONLY  new substantive ask: read-only tools pass, mutating/delegation tools held
  AWAITING_GO       the intake turn ended; still held until an explicit go-ahead
  APPROVED_EXEC     owner approved; every tool passes
  BYPASS_TRIVIAL    '!' / 'quick:' / 'just:' prefix or a trivial lookup / 1-line fix; every tool passes

Config (re-read on every call): $INTAKE_GATE_CONFIG or ~/.config/skills/policy.json
  (or ~/.config/intake-gate/config.json if present)
  {"mode": "observe" | "enforce" | "off", "mid_session": "conservative" | "strict",
   "extra_read_only_cmds": []}
Headless workers: INTAKE_GATE_BYPASS=1 or a nonempty WD_RUN_ID turns the gate into a no-op.
State: $INTAKE_GATE_STATE_DIR or ~/.local/state/intake-gate/<session>.json (atomic replace).
Log:   $INTAKE_GATE_LOG or ~/.local/state/intake-gate/events.jsonl; `intake_gate.py summary`.
Any error fails open: empty stdout (`{}` for the pi bridge), exit 0.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import sys
import time

INTAKE = "INTAKE_READ_ONLY"
AWAITING = "AWAITING_GO"
APPROVED = "APPROVED_EXEC"
TRIVIAL = "BYPASS_TRIVIAL"
STATES = (INTAKE, AWAITING, APPROVED, TRIVIAL)
LOCKED = (INTAKE, AWAITING)

MODES = ("observe", "enforce", "off")
MID_MODES = ("conservative", "strict")

CUE = (
    "[intake-gate] Read-only intake active: open `frame`, inspect raw files, reaffirm scope, "
    "risks, and open decisions, then stop for the owner's go-ahead before editing files or "
    "running mutating/delegated jobs."
)


def deny_reason(state: str) -> str:
    return (
        f"intake-gate: read-only formulation hold active (state={state}). "
        "Fix: reaffirm plan and wait for go-ahead, or prefix next message with '!' / 'go'."
    )


# ---------------------------------------------------------------- config, state, log

def _path(env: str, default: str) -> str:
    return os.path.expanduser(os.environ.get(env) or default)


def _config_candidates() -> list[str]:
    if os.environ.get("INTAKE_GATE_CONFIG"):
        return [os.path.expanduser(os.environ["INTAKE_GATE_CONFIG"])]
    if os.environ.get("SKILLS_POLICY_CONFIG"):
        return [os.path.expanduser(os.environ["SKILLS_POLICY_CONFIG"])]
    return [
        os.path.expanduser("~/.config/skills/policy.json"),
        os.path.expanduser("~/.config/intake-gate/config.json"),
    ]


def load_config() -> dict:
    cfg: dict = {"mode": "observe", "mid_session": "conservative", "extra_read_only_cmds": []}
    for target in _config_candidates():
        if not os.path.isfile(target):
            continue
        try:
            with open(target, encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                if raw.get("mode") in MODES:
                    cfg["mode"] = raw["mode"]
                if raw.get("mid_session") in MID_MODES:
                    cfg["mid_session"] = raw["mid_session"]
                if isinstance(raw.get("extra_read_only_cmds"), list):
                    cfg["extra_read_only_cmds"] = raw["extra_read_only_cmds"]
            break
        except (OSError, ValueError):
            break
    return cfg


def env_bypassed() -> bool:
    return os.environ.get("INTAKE_GATE_BYPASS") == "1" or bool(os.environ.get("WD_RUN_ID"))


def safe_session_id(sid) -> str:
    s = re.sub(r"[^A-Za-z0-9._-]", "_", str(sid or ""))[:128].strip(".")
    return s or "unknown"


def state_dir() -> str:
    return _path("INTAKE_GATE_STATE_DIR", "~/.local/state/intake-gate")


def state_path(sid) -> str:
    return os.path.join(state_dir(), safe_session_id(sid) + ".json")


def load_state(sid) -> dict | None:
    try:
        with open(state_path(sid), encoding="utf-8") as f:
            st = json.load(f)
        if isinstance(st, dict) and st.get("state") in STATES:
            return st
    except (OSError, ValueError):
        return None
    return None


def save_state(st: dict) -> None:
    path = state_path(st["session_id"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, sort_keys=True)
    os.replace(tmp, path)


def log_event(**fields) -> None:
    try:
        path = _path("INTAKE_GATE_LOG", "~/.local/state/intake-gate/events.jsonl")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fields["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(fields, sort_keys=True) + "\n")
    except OSError:
        return


def sha(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8", "replace")).hexdigest()


# ---------------------------------------------------------------- turn classifier

APPROVAL_EXACT = {
    "go", "go ahead", "go with recommendation", "go with recommendations", "proceed", "approved",
    "approve", "yes", "yep", "yup", "ok", "okay", "ok go", "yes go", "yes, proceed", "yes proceed",
    "lgtm", "looks good", "ship it", "do it", "start", "build it", "run it", "sounds good",
    "option 1", "option 2", "1a",
}
APPROVAL_PREFIX = re.compile(r"^(go ahead|go with|go|proceed|yes|approved|approve|ok(?:ay)?|lgtm|looks good|ship it)\b", re.I)
APPROVAL_HARD_BLOCKER = re.compile(r"\b(no|don't|dont|wait|stop|hold|cancel|not yet|not sure)\b", re.I)
APPROVAL_DOUBT_Q = re.compile(r"^(?:go|proceed|yes|ok(?:ay)?|approve[d]?)\s*\?", re.I)
LOCK_PREFIX = re.compile(r"^(formulate:|/formulate\b|frame:|/frame\b)", re.I)
BYPASS_PREFIX = re.compile(r"^(!|quick:|just:)", re.I)
LOOKUP_START = re.compile(
    r"^(what is|what's|where is|show me|git status|check |list |explain |why does|why is|how do i|how does|which |who |when )",
    re.I,
)
INFO_QUESTION_START = re.compile(
    r"^(what|where|why|how|which|who|when|does|is|are|can you explain|could you explain|tell me)\b",
    re.I,
)
SCOPE_VERB = re.compile(
    r"\b(design|architect|build|refactor|migrate|research|pipeline|system|deliverable|implement)\w*",
    re.I,
)
MUTATE_VERB = re.compile(
    r"\b(edit|write|modify|delete|remove|rename|change|update|replace|create|deploy|fix|add)\b",
    re.I,
)
TINY_EDIT_VERB = re.compile(
    r"\b(fix|rename|change|update|replace|bump|set|correct|remove|delete|add)\b", re.I)
SPECIFIC_TARGET = re.compile(
    r"`[^`]+`|\b\w+\.[A-Za-z]\w{0,4}\b|\b\w+\(\)|\b[a-z]+_\w+|\b[a-z]+[A-Z]\w*"
    r"|(?i:\btypo\b|\bone[- ]line\b|\b1[- ]line\b|\boff[- ]by[- ]one\b)")
TASK_VERB = re.compile(
    r"\b(build|implement|design|refactor|migrate|create|research|audit|deliverable|plan)\w*", re.I)
CONTINUATION = re.compile(r"^(also|now|next|continue|fix that|update that|add tests)\b", re.I)


def _words(text: str) -> list[str]:
    return text.split()


def _clauses(text: str) -> list[str]:
    parts = re.split(r"[.;!?\n]+|,\s*(?:and|then)\s+|\s+then\s+", text)
    return [p for p in parts if p.strip()]


def is_approval(prompt: str) -> bool:
    raw = prompt.strip()
    if not raw:
        return False
    low = raw.lower()
    stripped = re.sub(r"[.!,\s]+$", "", low)
    if stripped in APPROVAL_EXACT:
        return True
    if APPROVAL_DOUBT_Q.match(low):
        return False
    if APPROVAL_HARD_BLOCKER.search(low):
        return False
    if len(_words(low)) > 28:
        return False
    if not APPROVAL_PREFIX.match(low):
        return False
    if "?" in low:
        head = re.split(r"[—–\-\n.;:!?]", low, maxsplit=1)[0].strip()
        return bool(head and APPROVAL_PREFIX.match(head))
    return True


def is_trivial(prompt: str) -> bool:
    p = prompt.strip()
    n = len(_words(p))
    has_scope = bool(SCOPE_VERB.search(p))
    # Fix (#3): check SCOPE_VERB before the `?` shortcut so scoped questions stay locked.
    if p.endswith("?"):
        if has_scope:
            return False
        if n <= 20 and not MUTATE_VERB.search(p):
            return True
        if n <= 20 and TINY_EDIT_VERB.search(p) and SPECIFIC_TARGET.search(p):
            return True
        if INFO_QUESTION_START.match(p) and not MUTATE_VERB.search(p):
            return True
        return False
    if LOOKUP_START.match(p) and not has_scope:
        return True
    if n <= 18 and not has_scope and TINY_EDIT_VERB.search(p) and SPECIFIC_TARGET.search(p):
        return True
    return False


def is_task_shift(prompt: str) -> bool:
    p = prompt.strip()
    if CONTINUATION.match(p):
        return False
    big = len(_words(p)) >= 25 or len(_clauses(p)) >= 2
    return big and bool(TASK_VERB.search(p))


def classify_turn(prompt, prev_state, mid_session: str = "conservative") -> tuple[str, str]:
    """Return (next_state, reason) for a new user turn."""
    p = (prompt or "").strip()
    if not p:
        return (prev_state or TRIVIAL), "empty_prompt"
    if LOCK_PREFIX.match(p):
        return INTAKE, "lock_prefix"
    if BYPASS_PREFIX.match(p):
        return TRIVIAL, "bypass_prefix"
    if prev_state in LOCKED and is_approval(p):
        return APPROVED, "approval"
    if is_trivial(p):
        if prev_state == APPROVED:
            return APPROVED, "trivial_while_approved"
        return TRIVIAL, "trivial"
    if prev_state == APPROVED:
        if mid_session == "strict":
            return INTAKE, "strict_new_turn"
        if is_task_shift(p):
            return INTAKE, "task_shift"
        return APPROVED, "continuation"
    if prev_state in LOCKED:
        return INTAKE, "still_intake"
    return INTAKE, "substantive"


# ---------------------------------------------------------------- tool classifier

READ_ONLY_TOOLS = {
    "agy": {"read_file", "list_dir", "find_by_name", "grep_search", "view_file", "view_file_outline",
            "view_code_item", "search_web", "read_url_content", "list_resources", "read_resource",
            "ask_question", "update_steps", "mcp_agy-fast_fast_batch_search",
            "mcp_agy-fast_fast_read_slices", "mcp_agy-fast_fast_quick_outline"},
    "claude": {"Read", "Grep", "Glob", "WebFetch", "WebSearch", "LS", "AskUserQuestion",
               "TodoRead", "TodoWrite"},
    "pi": {"read", "grep", "find", "ls", "web_search", "fetch_content"},
}
MUTATING_TOOLS = {
    "agy": {"write_file", "edit_file", "multi_replace_file_content", "replace_file_content",
            "mcp_agy-fast_fast_apply_edits", "invoke_subagent", "run_workflow", "swarm", "schedule"},
    "claude": {"Write", "Edit", "MultiEdit", "NotebookEdit", "Agent", "Task", "Subagent"},
    "pi": {"write", "edit", "spawn", "delegate_task", "swarm"},
}
SHELL_TOOLS = {"run_command": "CommandLine", "Bash": "command", "bash": "command"}
BATCH_TOOL = "mcp_agy-fast_fast_run_checks"

READ_ONLY_CMDS = {
    "ls", "cat", "head", "tail", "wc", "grep", "rg", "df", "free", "ps", "pgrep", "which",
    "command", "uname", "pwd", "stat", "file", "readlink", "realpath", "sha256sum", "du", "date",
    "echo", "printf", "true", "cd", "uniq", "cut", "tr", "jq", "diff", "tree", "basename",
    "dirname", "nl", "type", "whoami", "id", "hostname", "uptime", "md5sum", "less", "column",
}
WRAPPERS = {"env", "nohup", "time", "timeout", "nice", "xargs"}
GIT_READ = {"status", "log", "diff", "show", "branch", "rev-parse", "ls-files", "remote", "blame",
            "grep", "ls-tree", "cat-file", "describe", "shortlog"}
FIND_WRITE = {"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls"}
CURL_WRITE_METHODS = {"POST", "PUT", "DELETE", "PATCH"}
CURL_WRITE_FLAG = re.compile(
    r"^(--data\S*|--output\S*|--remote-name\S*|--upload-file\S*|--form\S*|-[a-zA-Z]*[oOdTF]\S*)$")
SED_WRITE = re.compile(r"(^|[;}/\s])w\s")
CODE_WRITE = re.compile(
    r"open\([^)]*['\"][wax]b?\+?['\"]|write_text|write_bytes|writeFileSync|appendFileSync|"
    r"writeFile\b|unlink|rmtree|os\.remove|os\.rename|shutil|subprocess|os\.system|mkdir|rmSync|"
    r"child_process|execSync|spawnSync|\.write\(", re.I)
ALLOWED_REDIRECT = re.compile(r"(?:\d|&)?>\s*/dev/null|\d?>&[12]")


def _split_segments(cmd: str) -> tuple[list[str], list[str], bool]:
    """Split on && || ; | newline outside quotes. Returns (segments, unquoted_masks, has_subst)."""
    segs, masks = [], []
    cur, mask = [], []
    quote = None
    subst = False
    i, n = 0, len(cmd)
    while i < n:
        c = cmd[i]
        if quote:
            cur.append(c)
            mask.append(" " if c != quote else c)
            if c == "\\" and quote == '"' and i + 1 < n:
                cur.append(cmd[i + 1]); mask.append(" "); i += 2; continue
            if c == quote:
                quote = None
            elif quote == '"' and (c == "`" or cmd.startswith("$(", i)):
                subst = True
            i += 1
            continue
        if c in "'\"":
            quote = c; cur.append(c); mask.append(c); i += 1; continue
        if c == "\\" and i + 1 < n:
            cur.append(cmd[i:i + 2]); mask.append("  "); i += 2; continue
        if c == "`" or cmd.startswith("$(", i) or cmd.startswith("<(", i) or cmd.startswith(">(", i):
            subst = True
        two = cmd[i:i + 2]
        if two in ("&&", "||"):
            segs.append("".join(cur)); masks.append("".join(mask)); cur, mask = [], []; i += 2; continue
        if c in ";|\n":
            segs.append("".join(cur)); masks.append("".join(mask)); cur, mask = [], []; i += 1; continue
        cur.append(c); mask.append(c); i += 1
    segs.append("".join(cur)); masks.append("".join(mask))
    pairs = [(s, m) for s, m in zip(segs, masks) if s.strip()]
    return [s for s, _ in pairs], [m for _, m in pairs], subst


def _matches_extra_ro(head: str, args: list[str], extra_cmds: list) -> bool:
    full = [head, *args]
    for entry in extra_cmds:
        prefix = shlex.split(entry) if isinstance(entry, str) else ([str(x) for x in entry] if isinstance(entry, list) else [])
        if prefix and len(full) >= len(prefix) and full[:len(prefix)] == prefix:
            return True
    return False


def _segment_words_read_only(words: list[str], extra_cmds: list | None = None) -> tuple[bool, str]:
    while words and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
        words = words[1:]
    if not words:
        return True, "assignment"
    head = os.path.basename(words[0])
    args = words[1:]
    if head in WRAPPERS:
        rest = [w for w in args if not w.startswith("-")]
        if head == "timeout" and rest:
            rest = rest[1:]
        if head == "env":
            rest = [w for w in rest if "=" not in w]
            if not rest:
                return True, "env"
        if not rest:
            return head != "xargs", head
        return _segment_words_read_only(rest, extra_cmds)
    if head == "sort":
        for a in args:
            if a == "--":
                break
            if a == "-o" or a == "--output" or a.startswith("--output=") or (
                a.startswith("-") and not a.startswith("--") and "o" in a[1:]
            ):
                return False, "sort output file"
        return True, "sort"
    if head == "sed":
        bad = any(a.startswith(("-i", "--in-place")) or SED_WRITE.search(a) for a in args)
        return (not bad), "sed write" if bad else "sed"
    if head == "find":
        bad = [a for a in args if a in FIND_WRITE]
        return (not bad), ("find " + bad[0]) if bad else "find"
    if head == "git":
        i = 0
        while i < len(args) and args[i].startswith("-"):
            i += 2 if args[i] in ("-C", "-c", "--git-dir", "--work-tree") else 1
        sub = args[i] if i < len(args) else ""
        rest = args[i + 1:]
        if sub not in GIT_READ:
            return False, f"git {sub or '(none)'}"
        if sub == "branch" and any(a in ("-d", "-D", "-m", "-M", "-c", "-C", "--delete", "--move",
                                         "--copy", "-f", "--force", "--set-upstream-to", "-u")
                                   or a.startswith("--set-upstream") for a in rest):
            return False, "git branch write"
        if sub == "branch" and any(not a.startswith("-") for a in rest):
            return False, "git branch create"
        if sub == "remote" and rest not in ([], ["-v"], ["--verbose"]):
            return False, "git remote " + " ".join(rest)
        if any(a.startswith("--output") for a in rest):
            return False, f"git {sub} --output"
        return True, f"git {sub}"
    if head == "curl":
        for i, a in enumerate(args):
            method = ""
            if a in ("-X", "--request"):
                method = args[i + 1] if i + 1 < len(args) else ""
            elif a.startswith("--request="):
                method = a.split("=", 1)[1]
            elif a.startswith("-X") and not a.startswith("--"):
                method = a[2:]
            if method.upper() in CURL_WRITE_METHODS:
                return False, "curl -X " + method
            if a.startswith("-") and not a.startswith("-X") and CURL_WRITE_FLAG.match(a):
                return False, "curl " + a
        return True, "curl"
    if head in ("python3", "python", "node"):
        flag = "-c" if head.startswith("python") else "-e"
        if len(args) >= 2 and args[0] in (flag, "--eval", "-p", "--print") and not CODE_WRITE.search(args[1]):
            return True, f"{head} {args[0]}"
        return False, f"{head} script"
    if head == "worker-dispatch":
        ok = bool(args) and args[0] in ("preflight", "plan", "status", "--help", "-h")
        return ok, "worker-dispatch " + " ".join(args[:1])
    if extra_cmds and _matches_extra_ro(head, args, extra_cmds):
        return True, f"configured read-only {head}"
    if head in READ_ONLY_CMDS:
        return True, head
    return False, f"unknown command {head}"


def classify_shell(cmd, extra_cmds: list | None = None) -> tuple[str, str]:
    if not isinstance(cmd, str) or not cmd.strip():
        return "read_only", "empty command"
    segs, masks, subst = _split_segments(cmd)
    if subst:
        return "mutating", "command substitution"
    for seg, mask in zip(segs, masks):
        if ">" in ALLOWED_REDIRECT.sub("", mask):
            return "mutating", "output redirection"
        try:
            words = shlex.split(seg, comments=True)
        except ValueError:
            return "mutating", "unparsable command"
        ok, why = _segment_words_read_only(words, extra_cmds)
        if not ok:
            return "mutating", why
    return "read_only", "read-only shell"


CODEMODE_CALL = re.compile(r"\btools\s*(?:\.\s*(\w+)|\[)")
CODEMODE_BASH = re.compile(r"\btools\s*\.\s*bash\s*\(\s*\{[^}]*?\bcommand\s*:\s*(\"|'|`)((?:\\.|(?!\1).)*)\1", re.S)
CODEMODE_READ = {"read", "grep", "find", "ls", "web_search", "fetch_content"}


def _strip_js_strings_and_comments(code: str) -> str:
    """Blank quoted strings and comments so call scanning ignores search literals."""
    out: list[str] = []
    i, n = 0, len(code)
    while i < n:
        c = code[i]
        two = code[i:i + 2]
        if two == "//":
            end = code.find("\n", i)
            if end < 0:
                break
            out.append("\n")
            i = end + 1
            continue
        if two == "/*":
            end = code.find("*/", i + 2)
            if end < 0:
                break
            out.append(" ")
            i = end + 2
            continue
        if c in ("'", '"', "`"):
            q = c
            out.append(" ")
            i += 1
            while i < n:
                ch = code[i]
                if ch == "\\" and i + 1 < n:
                    i += 2
                    continue
                if ch == q:
                    i += 1
                    break
                i += 1
            continue
        out.append(c)
        i += 1
    return "".join(out)


def classify_codemode(code, extra_cmds: list | None = None) -> tuple[str, str]:
    code = code if isinstance(code, str) else ""
    bash_cmds = [(q, c) for q, c in CODEMODE_BASH.findall(code)]
    stripped = _strip_js_strings_and_comments(code)
    bash_calls = 0
    for m in CODEMODE_CALL.finditer(stripped):
        name = m.group(1)
        if name is None:
            return "mutating", "codemode dynamic tool call"
        if name == "bash":
            bash_calls += 1
        elif name not in CODEMODE_READ:
            return "mutating", f"codemode tools.{name}"
    if bash_calls != len(bash_cmds):
        return "mutating", "codemode tools.bash with unreadable command"
    for q, c in bash_cmds:
        if q == "`" and "${" in c:
            return "mutating", "codemode tools.bash with interpolated command"
        kind, why = classify_shell(c, extra_cmds)
        if kind == "mutating":
            return "mutating", f"codemode tools.bash: {why}"
    return "read_only", "codemode read-only calls"


def classify_tool(harness: str, tool_name, tool_input, extra_cmds: list | None = None) -> tuple[str, str]:
    inp = tool_input if isinstance(tool_input, dict) else {}
    name = str(tool_name or "")
    if name in SHELL_TOOLS:
        return classify_shell(inp.get(SHELL_TOOLS[name], ""), extra_cmds)
    if name == BATCH_TOOL:
        cmds = inp.get("commands")
        if not isinstance(cmds, list):
            return "mutating", "run_checks without commands"
        for item in cmds:
            c = item.get("command") if isinstance(item, dict) else item
            kind, why = classify_shell(c, extra_cmds)
            if kind == "mutating":
                return kind, why
        return "read_only", "read-only checks"
    if name == "codemode":
        return classify_codemode(inp.get("code", ""), extra_cmds)
    allow = READ_ONLY_TOOLS.get(harness) or set().union(*READ_ONLY_TOOLS.values())
    deny = MUTATING_TOOLS.get(harness) or set().union(*MUTATING_TOOLS.values())
    if name in deny:
        return "mutating", f"mutating tool {name}"
    if name in allow:
        return "read_only", f"read-only tool {name}"
    return "mutating", f"unknown tool {name}"


# ---------------------------------------------------------------- shared events

def on_prompt(harness: str, sid, prompt, cfg: dict, dedupe: bool = False) -> dict:
    """Advance the state for a user turn. Returns {'state', 'changed', 'entered_lock'}."""
    prev = load_state(sid)
    digest = sha(prompt or "")
    if dedupe and prev and prev.get("last_prompt_sha256") == digest:
        return {"state": prev["state"], "changed": False, "entered_lock": False}
    prev_state = prev["state"] if prev else None
    new_state, reason = classify_turn(prompt, prev_state, cfg["mid_session"])
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st = {
        "session_id": safe_session_id(sid),
        "state": new_state,
        "last_prompt_sha256": digest,
        "updated_at": now,
        "turn_count": (prev or {}).get("turn_count", 0) + 1,
        "approved_at": None,
        "last_reason": reason,
    }
    if new_state == APPROVED:
        st["approved_at"] = (prev or {}).get("approved_at") if prev_state == APPROVED else now
    save_state(st)
    log_event(harness=harness, event="turn", session_id=st["session_id"], prev_state=prev_state,
              state=new_state, decision="turn", reason=reason, mode=cfg["mode"])
    return {"state": new_state, "changed": True, "entered_lock": new_state == INTAKE}


def on_tool(harness: str, sid, tool_name, tool_input, cfg: dict) -> tuple[bool, str]:
    """Return (block, state). Logs the decision."""
    st = load_state(sid)
    state = st["state"] if st else None
    kind, why = classify_tool(harness, tool_name, tool_input, cfg.get("extra_read_only_cmds"))
    if state in LOCKED:
        if kind == "mutating":
            decision = "block" if cfg["mode"] == "enforce" else "would_block"
        else:
            decision = "allow_read_only"
    elif state == APPROVED:
        decision = "allow_approved"
    elif state == TRIVIAL:
        decision = "allow_trivial"
    else:
        decision = "allow_no_state"
    log_event(harness=harness, event="tool", session_id=safe_session_id(sid), state=state,
              decision=decision, tool=str(tool_name), tool_class=kind, reason=why, mode=cfg["mode"])
    return decision == "block", state or ""


def on_stop(harness: str, sid, cfg: dict) -> str | None:
    st = load_state(sid)
    if st and st["state"] == INTAKE:
        st["state"] = AWAITING
        st["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        st["last_reason"] = "turn_end"
        save_state(st)
        log_event(harness=harness, event="stop", session_id=st["session_id"], state=AWAITING,
                  decision="await_go", mode=cfg["mode"])
    return st["state"] if st else None


# ---------------------------------------------------------------- adapters

def _emit(obj) -> str:
    return json.dumps(obj) if obj is not None else ""


def run_adapter(sub: str, payload) -> str:
    """Return the stdout text for one hook call. Empty string means no opinion."""
    pi = sub.startswith("pi-")
    quiet = "{}" if pi else ""
    if not isinstance(payload, dict):
        return quiet
    if env_bypassed():
        log_event(harness=sub.split("-")[0], event=sub, decision="bypass_env")
        return quiet
    cfg = load_config()
    if cfg["mode"] == "off":
        return quiet
    enforce = cfg["mode"] == "enforce"

    if sub == "agy-pre-invocation":
        r = on_prompt("agy", payload.get("conversationId"), payload.get("lastUserInput"), cfg, dedupe=True)
        if enforce and r["changed"] and r["entered_lock"]:
            return _emit({"injectSteps": [{"systemMessage": {"systemMessage": CUE}}]})
        return ""
    if sub == "agy-pre-tool":
        call = payload.get("toolCall") if isinstance(payload.get("toolCall"), dict) else None
        tool_name = call.get("name") if call else None
        if not isinstance(tool_name, str) or not tool_name.strip():
            log_event(harness="agy", event="tool", session_id=safe_session_id(payload.get("conversationId")),
                      mode=cfg["mode"], decision="unchecked", reason="missing toolCall.name")
            return ""
        block, state = on_tool("agy", payload.get("conversationId"), tool_name, call.get("args"), cfg)
        return _emit({"decision": "deny", "reason": deny_reason(state)}) if block else ""
    if sub == "agy-stop":
        on_stop("agy", payload.get("conversationId"), cfg)
        return ""
    if sub == "claude-prompt":
        r = on_prompt("claude", payload.get("session_id"), payload.get("prompt"), cfg)
        if enforce and r["entered_lock"]:
            return _emit({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": CUE}})
        return ""
    if sub == "claude-pre-tool":
        tool_name = payload.get("tool_name")
        if not isinstance(tool_name, str) or not tool_name.strip():
            log_event(harness="claude", event="tool", session_id=safe_session_id(payload.get("session_id")),
                      mode=cfg["mode"], decision="unchecked", reason="missing tool_name")
            return ""
        block, state = on_tool("claude", payload.get("session_id"), tool_name,
                               payload.get("tool_input"), cfg)
        if block:
            return _emit({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": deny_reason(state)}})
        return ""
    if sub == "claude-stop":
        on_stop("claude", payload.get("session_id"), cfg)
        return ""
    if sub == "pi-input":
        r = on_prompt("pi", payload.get("session_id"), payload.get("prompt"), cfg)
        out = {"state": r["state"]}
        if enforce and r["entered_lock"]:
            out["context"] = CUE
        return _emit(out)
    if sub == "pi-tool":
        tool_name = payload.get("tool_name")
        if not isinstance(tool_name, str) or not tool_name.strip():
            log_event(harness="pi", event="tool", session_id=safe_session_id(payload.get("session_id")),
                      mode=cfg["mode"], decision="unchecked", reason="missing tool_name")
            return "{}"
        block, state = on_tool("pi", payload.get("session_id"), tool_name,
                               payload.get("tool_input"), cfg)
        return _emit({"block": True, "reason": deny_reason(state)}) if block else "{}"
    if sub == "pi-agent-end":
        state = on_stop("pi", payload.get("session_id"), cfg)
        return _emit({"state": state}) if state else "{}"
    return quiet


# ---------------------------------------------------------------- summary

def summarize(log_path: str) -> dict:
    counts = {"block": 0, "would_block": 0, "allow_read_only": 0, "allow_approved": 0,
              "allow_trivial": 0, "allow_no_state": 0, "bypass_env": 0}
    turns, tool_checks, sessions = 0, 0, set()
    try:
        with open(log_path, encoding="utf-8") as f:
            for line in f:
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(ev, dict):
                    continue
                if ev.get("session_id"):
                    sessions.add(ev["session_id"])
                d = ev.get("decision")
                if d == "turn":
                    turns += 1
                if ev.get("event") == "tool":
                    tool_checks += 1
                if d in counts:
                    counts[d] += 1
    except OSError:
        return {
            "total_turns": 0, "unique_sessions": 0, "total_tool_checks": 0,
            **counts, "would_block_ratio": 0.0,
        }
    out = {"total_turns": turns, "unique_sessions": len(sessions), "total_tool_checks": tool_checks}
    out.update(counts)
    out["would_block_ratio"] = round(counts["would_block"] / tool_checks, 4) if tool_checks else 0.0
    return out


def main(argv: list[str]) -> int:
    sub = argv[1] if len(argv) > 1 else ""
    if sub == "summary":
        log = _path("INTAKE_GATE_LOG", "~/.local/state/intake-gate/events.jsonl")
        if "--log" in argv[2:]:
            i = argv.index("--log")
            if i + 1 < len(argv):
                log = os.path.expanduser(argv[i + 1])
        print(json.dumps(summarize(log), indent=2))
        return 0
    out = "{}" if sub.startswith("pi-") else ""
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
        out = run_adapter(sub, payload)
    except Exception as exc:
        log_event(harness=sub.split("-")[0] if sub else "unknown", event=sub or "unknown",
                  decision="unchecked", error=str(exc)[:200])
    if out:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
