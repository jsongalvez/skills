#!/usr/bin/env python3
"""Unified cross-harness runtime policy engine (Layer 0).

Standard-library Python only; zero hardcoded personal paths or project jargon.
Externalizes host/project configuration to ~/.config/skills/policy.json (template in
templates/policy.json), persists per-session state in ~/.local/state/skills-policy/<session>.json,
and logs all audit events to ~/.local/state/skills-policy/events.jsonl.

Events supported across Pi, Claude Code, and Antigravity (agy):
  - SessionStart: repo hook health check, untriaged retro latest.md pointer, unchecked error alert
  - UserPrompt:   read-only intake state machine (?+SCOPE_VERB fixed, long info questions allowed,
                  approval with trailing clarifying question, 1-line `frame` cue)
  - PreToolUse:   shared shell parser (wrapper/redirect/quoting), cross-harness sliding sleep window,
                  protected host paths, VCS --no-verify block, guard-file tamper protection,
                  Antigravity invoke_subagent quota guard, spawn spend-cap guard, intake hold
  - PostToolUse:  repeat-failure detector (2nd failure on same target -> 1-line `diagnose` cue)
  - Stop:         deterministic loose-ends check, portable plain-guard, deliverable user-view sensor

Every block/deny message emitted includes a concrete `Fix:` remediation command or safe path.
All blocking checks default to `mode: "observe"` (logs `would_block`, emits no deny) until
explicitly switched to `mode: "enforce"`. Any unexpected error fails open and logs `unchecked`.
"""
from __future__ import annotations

import copy
import fnmatch
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------- constants

INTAKE = "INTAKE_READ_ONLY"
AWAITING = "AWAITING_GO"
APPROVED = "APPROVED_EXEC"
TRIVIAL = "BYPASS_TRIVIAL"
STATES = (INTAKE, AWAITING, APPROVED, TRIVIAL)
LOCKED = (INTAKE, AWAITING)

MODES = ("observe", "enforce", "off")
MID_MODES = ("conservative", "strict")

FRAME_CUE = (
    "[policy-engine] Read-only intake active (open `frame`): inspect raw files, "
    "reaffirm scope, risks, and open decisions, then stop for the owner's go-ahead "
    "before editing files or running mutating/delegated jobs."
)

DEFAULT_PROTECTED_GUARD_FILES = [
    ".githooks/*",
    ".maintain-ratchet.json",
    "runtime/policy_engine.py",
    "evals/JUDGE",
    "evals/check.py",
    "tools/maintain/guard_diff.py",
]

DEFAULT_ID_PATTERNS = [
    {"pattern": r"\b\d{8}T\d{6}Z-[0-9a-f]{6,}\b", "label": "raw run ID"},
    {"pattern": r"\b0\d{2}-[a-z0-9-]+\b", "label": "internal job ID"},
    {"pattern": r"\b(?:CATCH|FND)-\d{3,}\b", "label": "internal finding ID"},
]

DEFAULT_CONFIG: dict[str, Any] = {
    "mode": "observe",
    "mid_session": "conservative",
    "protected_paths": [],
    "protected_guard_files": list(DEFAULT_PROTECTED_GUARD_FILES),
    "allow_guard_edits": False,
    "self_hosts": [],
    "extra_read_only_cmds": [],
    "front_door_urls": [],
    "retro_report_dir": "",
    "production_models": [],
    "jargon_terms": [],
    "id_patterns": list(DEFAULT_ID_PATTERNS),
    "sleep_budget_s": 30,
    "sleep_window_s": 120,
    "repeat_failure_threshold": 2,
    "subagent_quota": {
        "preferred_cli": "worker-dispatch",
        "allowed_low_cost_models": ["flash", "flash_lite", "flash-lite", "haiku", "mini"],
        "check_worker_dispatch_available": True,
    },
    "hooks": {
        "intake_gate": "inherit",
        "shell_guard": "inherit",
        "guard_tamper": "inherit",
        "subagent_quota": "inherit",
        "stop_loose_ends": "inherit",
        "stop_plain_guard": "inherit",
        "stop_deliverable_ux": "inherit",
    },
}


# ---------------------------------------------------------------- paths, config, state, audit log

def _env_path(env: str, default: str) -> str:
    return os.path.expanduser(os.environ.get(env) or default)


def config_path() -> str:
    return _env_path("SKILLS_POLICY_CONFIG", "~/.config/skills/policy.json")


def state_dir() -> str:
    return _env_path("SKILLS_POLICY_STATE_DIR", "~/.local/state/skills-policy")


def log_path() -> str:
    return _env_path("SKILLS_POLICY_LOG", "~/.local/state/skills-policy/events.jsonl")


def load_config(path: str | None = None) -> dict[str, Any]:
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    p = path or config_path()
    try:
        with open(p, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError):
        return cfg
    if not isinstance(raw, dict):
        return cfg
    if raw.get("mode") in MODES:
        cfg["mode"] = raw["mode"]
    if raw.get("mid_session") in MID_MODES:
        cfg["mid_session"] = raw["mid_session"]
    for list_key in (
        "protected_paths",
        "protected_guard_files",
        "self_hosts",
        "extra_read_only_cmds",
        "front_door_urls",
        "production_models",
        "jargon_terms",
        "id_patterns",
    ):
        if isinstance(raw.get(list_key), list):
            cfg[list_key] = raw[list_key]
    if isinstance(raw.get("allow_guard_edits"), bool):
        cfg["allow_guard_edits"] = raw["allow_guard_edits"]
    if isinstance(raw.get("retro_report_dir"), str):
        cfg["retro_report_dir"] = raw["retro_report_dir"]
    for num_key in ("sleep_budget_s", "sleep_window_s", "repeat_failure_threshold"):
        val = raw.get(num_key)
        if isinstance(val, (int, float)) and val > 0:
            cfg[num_key] = val
    if isinstance(raw.get("subagent_quota"), dict):
        sq = dict(cfg["subagent_quota"])
        sq.update(raw["subagent_quota"])
        cfg["subagent_quota"] = sq
    if isinstance(raw.get("hooks"), dict):
        hk = dict(cfg["hooks"])
        for k, v in raw["hooks"].items():
            if v in MODES or v == "inherit":
                hk[k] = v
        cfg["hooks"] = hk
    return cfg


def effective_mode(cfg: dict[str, Any], hook_key: str) -> str:
    if cfg.get("mode") == "off":
        return "off"
    ov = (cfg.get("hooks") or {}).get(hook_key, "inherit")
    if ov in MODES:
        return ov
    return str(cfg.get("mode", "observe"))


def env_bypassed() -> bool:
    return (
        os.environ.get("SKILLS_POLICY_BYPASS") == "1"
        or os.environ.get("INTAKE_GATE_BYPASS") == "1"
        or bool(os.environ.get("WD_RUN_ID"))
    )


def safe_session_id(sid: Any) -> str:
    s = re.sub(r"[^A-Za-z0-9._-]", "_", str(sid or ""))[:128].strip(".")
    return s or "unknown"


def state_path(sid: Any) -> str:
    return os.path.join(state_dir(), safe_session_id(sid) + ".json")


def _default_state(sid: Any) -> dict[str, Any]:
    return {
        "session_id": safe_session_id(sid),
        "state": None,
        "last_prompt_sha256": "",
        "updated_at": "",
        "turn_count": 0,
        "approved_at": None,
        "last_reason": "",
        "sleep_window": [],
        "failures": {},
        "written_artifacts": [],
        "scratch_paths": [],
    }


def load_state(sid: Any) -> dict[str, Any] | None:
    try:
        with open(state_path(sid), encoding="utf-8") as fh:
            raw = json.load(fh)
        if isinstance(raw, dict):
            st = _default_state(sid)
            st.update(raw)
            if st.get("state") not in STATES:
                st["state"] = None
            return st
    except (OSError, ValueError):
        return None
    return None


def save_state(st: dict[str, Any]) -> None:
    path = state_path(st["session_id"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(st, fh, sort_keys=True)
    os.replace(tmp, path)


def log_event(**fields: Any) -> None:
    try:
        path = log_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fields["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(fields, sort_keys=True) + "\n")
    except OSError:
        return


def sha(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8", "replace")).hexdigest()


# ---------------------------------------------------------------- shared shell parser (ported from guard.ts)

WRAPPERS = frozenset({
    "sudo", "env", "nohup", "nice", "time", "command", "exec", "builtin", "stdbuf", "ionice", "doas",
})
WRAPPER_ARG_FLAGS: dict[str, frozenset[str]] = {
    "sudo": frozenset({"-u", "-g", "-C", "-h", "-p", "-r", "-t", "-T", "-U"}),
    "env": frozenset({"-u", "--unset", "-C", "--chdir"}),
    "nice": frozenset({"-n", "--adjustment"}),
    "stdbuf": frozenset({"-i", "--input", "-o", "--output", "-e", "--error"}),
    "ionice": frozenset({"-c", "--class", "-n", "--classdata", "-p", "-P", "-u"}),
    "doas": frozenset({"-u", "-C"}),
    "timeout": frozenset({"-k", "--kill-after", "-s", "--signal"}),
}


def _base(word: str) -> str:
    return word.rsplit("/", 1)[-1] if word else ""


def parse_shell(src: str) -> list[dict[str, Any]]:
    """Split a shell command line into simple commands honoring quotes, escapes, comments, and redirects.

    Single shared lexer used by both shell guards and intake-gate read-only classification.
    """
    cmds: list[dict[str, Any]] = []
    cur: dict[str, Any] = {"words": [], "redirects": [], "has_subst": False}
    word = ""
    has = False
    pending_redirect = ""

    def end_word() -> None:
        nonlocal word, has, pending_redirect
        if not has:
            return
        if pending_redirect:
            cur["redirects"].append({"op": pending_redirect, "target": word})
            pending_redirect = ""
        else:
            cur["words"].append(word)
        word = ""
        has = False

    def end_cmd() -> None:
        nonlocal cur
        end_word()
        if cur["words"] or cur["redirects"]:
            cmds.append(cur)
        cur = {"words": [], "redirects": [], "has_subst": False}

    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        if c == "\\" and i + 1 < n:
            word += src[i + 1]
            has = True
            i += 2
            continue
        if c == "'":
            j = src.find("'", i + 1)
            end = n if j < 0 else j
            word += src[i + 1:end]
            has = True
            i = end + 1 if j >= 0 else n
            continue
        if c == '"':
            j = i + 1
            buf: list[str] = []
            while j < n and src[j] != '"':
                if src[j] == "\\" and j + 1 < n:
                    j += 1
                    buf.append(src[j])
                    j += 1
                    continue
                if src[j] == "`" or src.startswith("$(", j):
                    cur["has_subst"] = True
                buf.append(src[j])
                j += 1
            word += "".join(buf)
            has = True
            i = j + 1 if j < n else n
            continue
        if c == "#" and not has:
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if c in (" ", "\t"):
            end_word()
            i += 1
            continue
        if c == "$" and i + 1 < n and src[i + 1] == "(":
            cur["has_subst"] = True
            end_cmd()
            i += 2
            continue
        if c == "`":
            cur["has_subst"] = True
            end_cmd()
            i += 1
            continue
        if c in (";", "&", "|", "\n", "(", ")", "{", "}"):
            if c in ("{", "}") and has:
                word += c
                i += 1
                continue
            if c == "&" and i + 1 < n and src[i + 1] == ">":
                end_word()
                op = "&>"
                i += 2
                if i < n and src[i] == ">":
                    op += ">"
                    i += 1
                pending_redirect = op
                continue
            end_cmd()
            i += 1
            continue
        if c == ">" or (c == "<" and (i + 1 >= n or src[i + 1] != "(")):
            fd = word if (has and word.isdigit()) else ""
            if fd:
                word = ""
                has = False
            else:
                end_word()
            op = c
            while i + 1 < n and src[i + 1] in (">", "&", "|"):
                i += 1
                op += src[i]
            if "&" in op and op == ">&" and i + 1 < n and (src[i + 1].isdigit() or src[i + 1] == "-"):
                i += 2
                continue
            pending_redirect = fd + op
            i += 1
            continue
        if c == "<" and i + 1 < n and src[i + 1] == "(":
            cur["has_subst"] = True
            end_cmd()
            i += 2
            continue
        word += c
        has = True
        i += 1
    end_cmd()
    return cmds


def unwrap_shell(words: list[str]) -> tuple[list[str], str | None, dict[str, str]]:
    """Strip leading VAR=val assignments, wrappers (env/sudo/timeout/nice/...), and loop keywords."""
    w = list(words)
    chdir: str | None = None
    env_vars: dict[str, str] = {}
    while True:
        if w and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w[0]):
            k, v = w.pop(0).split("=", 1)
            env_vars[k] = v
            continue
        name = _base(w[0]) if w else ""
        if w and (name in WRAPPERS or name == "timeout"):
            w.pop(0)
            takes_arg = WRAPPER_ARG_FLAGS.get(name, frozenset())
            while w and w[0].startswith("-"):
                flag = w.pop(0)
                if flag == "--":
                    break
                if name == "env" and flag.startswith("--chdir="):
                    chdir = flag[len("--chdir="):]
                    continue
                if name == "env" and flag.startswith("-C") and len(flag) > 2:
                    chdir = flag[2:]
                    continue
                if name == "env" and flag in ("-C", "--chdir") and w:
                    chdir = w.pop(0)
                    continue
                if name == "env":
                    m_split = re.match(r"^--split-string(?:=([\s\S]*))?$", flag) or re.match(
                        r"^-[iv0]*S([\s\S]*)$", flag
                    )
                    if m_split:
                        text = m_split.group(1) or (w.pop(0) if w else "")
                        parsed = parse_shell(text)
                        extra = parsed[0]["words"] if parsed else []
                        w = list(extra) + w
                        break
                if flag in takes_arg and w:
                    w.pop(0)
            if name == "timeout" and w:
                w.pop(0)
            continue
        if w and w[0] in ("do", "then", "else", "!"):
            w.pop(0)
            continue
        return w, chdir, env_vars


def inner_scripts(words: list[str]) -> list[str]:
    c, _, _ = unwrap_shell(words)
    name = _base(c[0]) if c else ""
    if name in ("bash", "sh", "zsh", "dash"):
        for k in range(1, len(c)):
            if re.fullmatch(r"-[a-z]*c[a-z]*", c[k]) and k + 1 < len(c):
                return [c[k + 1]]
        return []
    if name == "eval":
        return [" ".join(c[1:])] if len(c) > 1 else []
    if name == "watch":
        rest = [x for x in c[1:] if not x.startswith("-")]
        return [" ".join(rest)] if rest else []
    return []


# ---------------------------------------------------------------- shell & tamper guards

REMOTE_CMDS = frozenset({"ssh", "scp", "sftp", "rsync", "mosh", "autossh", "sshfs"})
DELETERS = frozenset({"rm", "rmdir", "unlink", "shred", "truncate", "srm"})


def _self_hosts(cfg: dict[str, Any]) -> set[str]:
    hosts = {"localhost", "::1", "0.0.0.0"}
    try:
        hosts.add(socket.gethostname().lower())
    except OSError:
        pass
    for h in cfg.get("self_hosts") or []:
        if isinstance(h, str) and h.strip():
            hosts.add(h.strip().lower())
    return hosts


def _host_of(arg: str) -> str:
    h = re.sub(r"^[a-z]+://", "", arg)
    if "@" in h:
        h = h.rsplit("@", 1)[-1]
    if h.startswith("[") and "]" in h:
        return h[1:h.index("]")].lower()
    return re.split(r"[:/]", h, maxsplit=1)[0].lower()


def _ssh_to_self(c: list[str], self_hosts: set[str]) -> bool:
    name = _base(c[0]) if c else ""
    if name not in REMOTE_CMDS:
        return False
    args = c[1:]
    k = 0
    while k < len(args):
        a = args[k]
        opt: str | None = None
        if a == "-o":
            k += 1
            opt = args[k] if k < len(args) else ""
        elif a.startswith("-o"):
            opt = a[2:]
        if opt is not None:
            m = re.match(r"^\s*hostname\s*[=\s]\s*(\S+)", opt, re.I)
            if m:
                target = _host_of(m.group(1))
                if target in self_hosts or target.startswith("127."):
                    return True
            k += 1
            continue
        if a.startswith("-"):
            k += 1
            continue
        h = _host_of(a)
        if h in self_hosts or h.startswith("127."):
            if name in ("ssh", "mosh", "autossh") or ":" in a or "@" in a:
                return True
        k += 1
    return False


def _seconds(arg: str) -> float:
    if arg in ("infinity", "inf"):
        return float("inf")
    m = re.fullmatch(r"(\d*\.?\d+)([smhd]?)", arg)
    if not m:
        return 0.0
    mult = {"": 1.0, "s": 1.0, "m": 60.0, "h": 3600.0, "d": 86400.0}[m.group(2)]
    return float(m.group(1)) * mult


def _sleep_total(c: list[str]) -> float:
    name = _base(c[0]) if c else ""
    if name == "sleep":
        return sum(_seconds(a) for a in c[1:])
    if name == "read":
        for i in range(1, len(c)):
            a = c[i]
            if a == "-t" and i + 1 < len(c):
                return _seconds(c[i + 1])
            m = re.fullmatch(r"-[a-zA-Z]*t(\d*\.?\d+)", a)
            if m:
                return float(m.group(1))
    if re.fullmatch(r"(?:python3?|pypy3?)", name):
        for i in range(1, len(c) - 1):
            if c[i] == "-c":
                code = c[i + 1]
                total = sum(float(m.group(1)) for m in re.finditer(r"\bsleep\s*\(\s*(\d*\.?\d+)\s*\)", code))
                if total > 0:
                    return total
    if re.fullmatch(r"(?:node|bun|deno)", name):
        for i in range(1, len(c) - 1):
            if c[i] in ("-e", "--eval"):
                code = c[i + 1]
                total = sum(
                    float(m.group(1)) / 1000.0
                    for m in re.finditer(r"\bsetTimeout\s*\([^,]+,\s*(\d+)\s*\)", code)
                )
                if total > 0:
                    return total
    return -1.0


def command_sleep_seconds(command: str, depth: int = 0) -> float:
    if depth > 4:
        return 0.0
    total = 0.0
    for cmd in parse_shell(command):
        words = cmd["words"]
        head = words[1:] if (words and words[0] in ("while", "until")) else words
        c, _, _ = unwrap_shell(head)
        t = _sleep_total(c)
        if t > 0:
            total += t
        for script in inner_scripts(words):
            total += command_sleep_seconds(script, depth + 1)
    return total


def _resolve_norm(arg: str, cwd: str) -> str:
    expanded = os.path.expanduser(arg)
    p = expanded if os.path.isabs(expanded) else os.path.join(cwd, expanded)
    p = os.path.normpath(p).rstrip("/") or "/"
    p = re.sub(r"\*.*$", "", p).rstrip("/") or "/"
    try:
        return os.path.realpath(p)
    except OSError:
        return p


def _non_empty_file(path: str) -> bool:
    try:
        st = os.stat(path)
        return os.path.isfile(path) and st.st_size > 0
    except OSError:
        return False


def _match_protected_path(arg: str, cwd: str, protected_paths: list[str]) -> str | None:
    if not arg or arg.startswith("-") or not protected_paths:
        return None
    expanded = os.path.expanduser(arg)
    if re.search(r"[$`]", expanded) and not any(pp in expanded for pp in protected_paths):
        return None
    p = _resolve_norm(expanded, cwd)
    for raw_pp in protected_paths:
        pp = os.path.normpath(os.path.expanduser(raw_pp)).rstrip("/") or "/"
        try:
            pp_real = os.path.realpath(pp)
        except OSError:
            pp_real = pp
        for cand in (pp, pp_real):
            if p == cand or p.startswith(cand + "/"):
                return p
            if cand.startswith("/" if p == "/" else p + "/"):
                return p
    return None


def _protected_path_harm(
    c: list[str],
    redirects: list[dict[str, str]],
    cwd: str,
    pipeline: str,
    protected_paths: list[str],
) -> str | None:
    if not protected_paths:
        return None
    name = _base(c[0]) if c else ""
    args = [a for a in c[1:] if not a.startswith("-")]
    if name in DELETERS:
        for a in args:
            p = _match_protected_path(a, cwd, protected_paths)
            if p:
                return f"{name} {p}"
    if name == "find" and any(a in ("-delete", "-exec", "-execdir") for a in c) and any(
        a == "-delete" or _base(a) in DELETERS for a in c
    ):
        for a in args:
            p = _match_protected_path(a, cwd, protected_paths)
            if p:
                return f"find {p} -delete"
    if name == "xargs" and any(_base(a) in DELETERS for a in c):
        if any(os.path.expanduser(pp) in pipeline or pp in pipeline for pp in protected_paths):
            return "xargs rm on protected path"
    if name == "mv":
        t_idx = next((i for i, a in enumerate(c) if a == "-t" or a.startswith("--target-directory")), -1)
        tdir = None if t_idx < 0 else (c[t_idx].split("=", 1)[1] if "=" in c[t_idx] else (c[t_idx + 1] if t_idx + 1 < len(c) else None))
        sources = [a for a in args if a != tdir] if tdir else args[:-1]
        for a in sources:
            p = _match_protected_path(a, cwd, protected_paths)
            if p:
                return f"mv {p}"
        dest = tdir if tdir else (args[-1] if args else None)
        if dest:
            p = _match_protected_path(dest, cwd, protected_paths)
            if p and _non_empty_file(p):
                return f"mv over {p}"
    if name == "dd":
        if not any(re.match(r"^oflag=.*append", x) for x in c[1:]):
            for a in c[1:]:
                if a.startswith("of="):
                    p = _match_protected_path(a[3:], cwd, protected_paths)
                    if p and _non_empty_file(p):
                        return f"dd of={p}"
    if name == "tee" and not any(a == "--append" or re.match(r"^-[a-z]*a", a) for a in c[1:]):
        for a in args:
            p = _match_protected_path(a, cwd, protected_paths)
            if p and _non_empty_file(p):
                return f"tee {p}"
    if name in ("cp", "install") and not any(
        a in ("-n", "--no-clobber") or (name == "cp" and re.match(r"^-[a-zA-Z]*n", a)) for a in c[1:]
    ):
        t_idx = next((i for i, a in enumerate(c) if a == "-t" or a.startswith("--target-directory")), -1)
        tdir = None if t_idx < 0 else (c[t_idx].split("=", 1)[1] if "=" in c[t_idx] else (c[t_idx + 1] if t_idx + 1 < len(c) else None))
        files = [a for a in args if a != tdir and not a.startswith("--target-directory")]
        dest = tdir if tdir else (files[-1] if files else None)
        sources = files if tdir else files[:-1]
        if dest:
            d = _match_protected_path(dest, cwd, protected_paths)
            if d:
                targets = [d] if _non_empty_file(d) else [
                    os.path.join(d, _base(s.rstrip("/"))) for s in sources
                    if _non_empty_file(os.path.join(d, _base(s.rstrip("/"))))
                ]
                if targets:
                    return f"{name} over {targets[0]}"
    if name == "rsync" and any(a.startswith("--delete") or a == "--remove-source-files" for a in c[1:]):
        for a in args:
            p = _match_protected_path(a, cwd, protected_paths)
            if p:
                return f"rsync --delete {p}"
    for r in redirects:
        if ">" in r["op"] and ">>" not in r["op"]:
            p = _match_protected_path(r["target"], cwd, protected_paths)
            if p and _non_empty_file(p):
                return f"'{r['op']}' truncates {p}"
    return None


def _git_sub(c: list[str]) -> tuple[str | None, list[str], list[str]]:
    """Return (subcommand, rest_args, pre_flags) for a git invocation."""
    if not c or _base(c[0]) != "git":
        return None, [], []
    i = 1
    pre: list[str] = []
    while i < len(c) and c[i].startswith("-"):
        pre.append(c[i])
        if c[i] in ("-C", "-c", "--git-dir", "--work-tree") and i + 1 < len(c):
            pre.append(c[i + 1])
            i += 2
        else:
            i += 1
    sub = c[i] if i < len(c) else None
    return sub, c[i + 1:] if sub else [], pre


def _git_no_verify(c: list[str], env_vars: dict[str, str]) -> str | None:
    sub, rest, pre = _git_sub(c)
    if not sub:
        return None
    if env_vars.get("HUSKY") == "0":
        return "HUSKY=0 git hook bypass"
    for idx, tok in enumerate(pre):
        if tok == "-c" and idx + 1 < len(pre) and pre[idx + 1].lower().startswith("core.hookspath="):
            return f"git -c {pre[idx + 1]}"
        if tok.lower().startswith("-ccore.hookspath="):
            return f"git {tok}"
    if sub in ("commit", "push", "merge", "rebase", "cherry-pick", "am"):
        skip_next = False
        value_flags = {"-m", "-F", "-C", "-c", "--author", "--date", "-S", "-u", "--cleanup", "-t", "--template"}
        for tok in rest:
            if skip_next:
                skip_next = False
                continue
            if tok == "--":
                break
            if tok == "--no-verify":
                return f"git {sub} --no-verify"
            if sub == "commit":
                if tok in value_flags:
                    skip_next = True
                    continue
                if tok.startswith("-") and not tok.startswith("--") and len(tok) >= 2:
                    # Only inspect short-flag chars up to any option that consumes the rest of the token (like -mfoo)
                    chars = tok[1:]
                    for ch in chars:
                        if ch in ("m", "F", "C", "c", "S", "u", "t"):
                            break
                        if ch == "n":
                            return f"git commit {tok}"
    return None


def _git_remote_mutation(c: list[str]) -> str | None:
    sub, rest, _ = _git_sub(c)
    if sub == "remote" and (rest[0] if rest else "") in ("add", "set-url", "remove", "rm", "rename"):
        return f"git remote {rest[0]}"
    if sub == "config":
        if any(re.match(r"^remote\..+\.(url|pushurl)$", a, re.I) for a in rest):
            if "--get" not in c and "--get-all" not in c:
                positional = [a for a in rest if not a.startswith("-")]
                if len(positional) > 1:
                    return "git config remote.*.url"
    return None


def _git_worktree_add(c: list[str]) -> bool:
    sub, rest, _ = _git_sub(c)
    return sub == "worktree" and bool(rest) and rest[0] == "add"


def _broad_tmp_delete(c: list[str], cwd: str) -> str | None:
    name = _base(c[0]) if c else ""
    if name not in DELETERS:
        return None
    for a in c[1:]:
        if not a or a.startswith("-"):
            continue
        p = os.path.normpath(a if os.path.isabs(a) else os.path.join(cwd, a)).rstrip("/")
        if re.fullmatch(r"/(?:var/)?tmp(?:/(?:\*|\.\*|tmp\.\*))?", p):
            return f"{name} {a}"
    return None


def _guard_file_match(path_str: str, cwd: str, patterns: list[str]) -> str | None:
    if not path_str or not patterns:
        return None
    raw = path_str.strip().replace("\\", "/")
    norm = os.path.normpath(os.path.expanduser(raw) if os.path.isabs(os.path.expanduser(raw)) else os.path.join(cwd, raw))
    norm_slash = norm.replace("\\", "/")
    candidates = {raw.lstrip("./"), norm_slash}
    try:
        rel = os.path.relpath(norm, cwd).replace("\\", "/")
        if not rel.startswith(".."):
            candidates.add(rel.lstrip("./"))
    except ValueError:
        pass
    for pat in patterns:
        pat_clean = pat.strip().replace("\\", "/").lstrip("./")
        if not pat_clean:
            continue
        for cand in candidates:
            if fnmatch.fnmatch(cand, pat_clean) or fnmatch.fnmatch(cand, f"*/{pat_clean}"):
                return pat_clean
            if "/" not in pat_clean and fnmatch.fnmatch(os.path.basename(cand), pat_clean):
                return pat_clean
    return None


def _guard_edits_allowed(cfg: dict[str, Any]) -> bool:
    return bool(cfg.get("allow_guard_edits")) or os.environ.get("SKILLS_ALLOW_GUARD_EDIT") == "1"


def _shell_guard_tamper(
    c: list[str],
    redirects: list[dict[str, str]],
    cwd: str,
    cfg: dict[str, Any],
) -> str | None:
    if _guard_edits_allowed(cfg):
        return None
    patterns = cfg.get("protected_guard_files") or []
    if not patterns:
        return None
    name = _base(c[0]) if c else ""
    args = [a for a in c[1:] if not a.startswith("-")]
    mutating_targets: list[str] = []
    if name in DELETERS or name in ("chmod", "chown", "touch", "tee"):
        mutating_targets.extend(args)
    elif name in ("mv", "cp", "install"):
        mutating_targets.extend(args)
    elif name == "sed" and any(a.startswith(("-i", "--in-place")) for a in c[1:]):
        mutating_targets.extend(args)
    elif name == "dd":
        mutating_targets.extend(a[3:] for a in c[1:] if a.startswith("of="))
    for r in redirects:
        if ">" in r["op"]:
            mutating_targets.append(r["target"])
    for target in mutating_targets:
        hit = _guard_file_match(target, cwd, patterns)
        if hit:
            return f"{target} (matches {hit})"
    return None


def check_shell_guard(
    command: str,
    cwd: str,
    cfg: dict[str, Any],
    depth: int = 0,
) -> tuple[str, str] | None:
    """Return (rule_name, deny_reason_with_fix) or None."""
    if depth > 4:
        return None
    self_hosts = _self_hosts(cfg)
    protected_paths = cfg.get("protected_paths") or []
    budget_s = float(cfg.get("sleep_budget_s", 30))
    cmds = parse_shell(command)
    cur_dir = cwd
    loop = 0
    for cmd in cmds:
        words = cmd["words"]
        if words and words[0] in ("while", "until"):
            loop += 1
        head = words[1:] if (words and words[0] in ("while", "until")) else words
        c, chdir, env_vars = unwrap_shell(head)
        if c and c[0] == "done" and loop > 0:
            loop -= 1
            continue
        if c and c[0] in ("cd", "pushd"):
            idx = 1
            while idx < len(c) and c[idx].startswith("-") and c[idx] != "-":
                if c[idx] == "--":
                    idx += 1
                    break
                idx += 1
            if idx < len(c):
                cur_dir = os.path.normpath(os.path.join(cur_dir, os.path.expanduser(c[idx])))
            continue
        cmd_dir = os.path.normpath(os.path.join(cur_dir, os.path.expanduser(chdir))) if chdir else cur_dir

        nv = _git_no_verify(c, env_vars)
        if nv:
            return (
                "vcs_no_verify",
                f"policy-engine [vcs_no_verify]: hook bypass `{nv}` is blocked. "
                "Fix: remove `--no-verify`/`-n` and resolve the failing pre-commit or commit-msg check.",
            )

        tamper = _shell_guard_tamper(c, cmd["redirects"], cmd_dir, cfg)
        if tamper:
            return (
                "guard_tamper",
                f"policy-engine [guard_tamper]: shell edit to protected guard/eval file {tamper} is blocked. "
                "Fix: ask the owner for explicit approval, then run with `SKILLS_ALLOW_GUARD_EDIT=1` or set `allow_guard_edits: true` in `~/.config/skills/policy.json`.",
            )

        if _ssh_to_self(c, self_hosts):
            return (
                "ssh_self",
                "policy-engine [ssh_self]: command connects to the current machine over SSH/SCP/rsync. "
                "Fix: run the command directly on this host without ssh/scp/rsync.",
            )

        t = _sleep_total(c)
        if t >= budget_s:
            return (
                "sleep",
                f"policy-engine [sleep]: foreground wait >= {int(budget_s)}s (`{' '.join(c[:3])}`). "
                "Fix: run the slow command directly with a timeout, use `gh run watch`, or run it in the background.",
            )
        if t >= 0 and loop > 0:
            return (
                "sleep",
                "policy-engine [sleep]: foreground `sleep` inside a while/until polling loop. "
                "Fix: wait on the command/PID directly, use `gh run watch`, or launch it asynchronously.",
            )

        harm = _protected_path_harm(c, cmd["redirects"], cmd_dir, command, protected_paths)
        if harm:
            return (
                "protected_path",
                f"policy-engine [protected_path]: destructive operation on protected path ({harm}). "
                "Fix: ask the owner before modifying protected data, or write new output to a fresh scratch path.",
            )

        rem = _git_remote_mutation(c)
        if rem:
            return (
                "git_remote",
                f"policy-engine [git_remote]: modifying git remotes (`{rem}`) requires owner approval. "
                "Fix: ask the owner naming the repo and URL, or use push/fetch against existing remotes.",
            )

        if _git_worktree_add(c):
            return (
                "git_worktree",
                "policy-engine [git_worktree]: `git worktree add` is disabled to protect disk space. "
                "Fix: use `git clone -q --shared <repo> /tmp/<task-dir>` and delete the clone when finished.",
            )

        tmp_hit = _broad_tmp_delete(c, cmd_dir)
        if tmp_hit:
            return (
                "tmp_glob",
                f"policy-engine [tmp_glob]: broad wildcard delete in shared temp directory ({tmp_hit}). "
                "Fix: delete only your own task-specific path (for example `rm -rf /tmp/my-task-123`).",
            )

        for script in inner_scripts(words):
            res = check_shell_guard(script, cmd_dir, cfg, depth + 1)
            if res:
                return res

        if c and _base(c[0]) == "ssh":
            rest = [a for a in c[1:] if not a.startswith("-")]
            if len(rest) > 1:
                res = check_shell_guard(" ".join(rest[1:]), "/", cfg, depth + 1)
                if res and res[0] == "ssh_self":
                    return res

    total_sleep = command_sleep_seconds(command, depth)
    if total_sleep >= budget_s:
        return (
            "sleep",
            f"policy-engine [sleep]: chained waits total {round(total_sleep, 1)}s >= {int(budget_s)}s. "
            "Fix: run the slow command synchronously with a timeout or run it in the background instead of chaining sleeps.",
        )
    return None


def track_session_sleep(
    command: str,
    st: dict[str, Any],
    cfg: dict[str, Any],
    now_ms: float | None = None,
) -> tuple[str, str] | None:
    """Cross-harness persisted sliding-window sleep budget (blocks burst polling across Pi/Claude/Agy)."""
    secs = command_sleep_seconds(command)
    if secs <= 0:
        return None
    budget_s = float(cfg.get("sleep_budget_s", 30))
    window_ms = float(cfg.get("sleep_window_s", 120)) * 1000.0
    now = (time.time() * 1000.0) if now_ms is None else now_ms
    cutoff = now - window_ms
    win = [e for e in (st.get("sleep_window") or []) if isinstance(e, dict) and float(e.get("ts", 0)) >= cutoff]
    total = sum(float(e.get("secs", 0)) for e in win) + secs
    if total >= budget_s:
        st["sleep_window"] = win
        return (
            "sleep_window",
            f"policy-engine [sleep_window]: cumulative {round(total)}s sleep within {int(window_ms / 1000)}s window. "
            "Fix: stop polling with repeated short sleeps; wait on the process/job or run it in the background.",
        )
    win.append({"ts": now, "secs": secs})
    st["sleep_window"] = win
    return None


# ---------------------------------------------------------------- guard-file tamper (file tools)

FILE_WRITE_TOOLS = frozenset({
    "Write", "Edit", "MultiEdit", "NotebookEdit",
    "write_file", "edit_file", "replace_file_content", "multi_replace_file_content",
    "mcp_agy-fast_fast_apply_edits",
    "write", "edit",
})


def _extract_file_paths(tool_input: dict[str, Any]) -> list[str]:
    paths: list[str] = []
    for key in ("file_path", "path", "TargetFile", "AbsolutePath", "target_file", "notebook_path"):
        val = tool_input.get(key)
        if isinstance(val, str) and val.strip():
            paths.append(val.strip())
    for list_key in ("edits", "files"):
        items = tool_input.get(list_key)
        if isinstance(items, list):
            for it in items:
                if isinstance(it, dict):
                    for k in ("file_path", "path", "TargetFile", "AbsolutePath"):
                        v = it.get(k)
                        if isinstance(v, str) and v.strip():
                            paths.append(v.strip())
    return paths


def check_guard_tamper_tool(
    tool_name: str,
    tool_input: dict[str, Any],
    cwd: str,
    cfg: dict[str, Any],
) -> tuple[str, str] | None:
    if _guard_edits_allowed(cfg) or tool_name not in FILE_WRITE_TOOLS:
        return None
    patterns = cfg.get("protected_guard_files") or []
    for p in _extract_file_paths(tool_input):
        hit = _guard_file_match(p, cwd, patterns)
        if hit:
            return (
                "guard_tamper",
                f"policy-engine [guard_tamper]: modifying protected guard/eval file `{p}` (matches `{hit}`) is blocked. "
                "Fix: ask the owner for explicit approval, then re-run with `SKILLS_ALLOW_GUARD_EDIT=1` or set `allow_guard_edits: true` in `~/.config/skills/policy.json`.",
            )
    return None


# ---------------------------------------------------------------- Antigravity invoke_subagent quota guard & spawn cap

_NUM = r"~?\$?\d[\d.,]*\s*[kKmM]?"
_UNIT = (
    r"(?:%|tokens?|tok|calls?|rounds?|searches|passes|runs?|attempts?|tries|iterations?|"
    r"min(?:ute)?s?|h(?:ou)?rs?|h|spawns?|helpers?|agents?|quer(?:y|ies)|fetch(?:es)?|"
    r"requests?|turns?|cycles?|arms?|variants?|replays?|dollars?|USD)\b"
)
_STOP_RES = [
    re.compile(rf"\bcap(?:s|ped)?\b\s*(?::|at|of|is|to)?\s*(?:none\b|{_NUM}\s*(?:[A-Za-z-]+\s+){{0,2}}{_UNIT})|--cap-[a-z]+", re.I),
    re.compile(r"\b(?:stop|halt|give up|abort|bail out|kill it)\b[^.\n]{0,60}?(?:\bif\b|\bwhen\b|\bonce\b|\bafter\b|\bat\b\s*\d|\d+\s*%)", re.I),
    re.compile(rf"(?:\bat most|\bno more than|\bmax(?:imum)?(?: of)?|\bup to|≤|<=|\bwithin|\blimit(?:ed)? to|\bbudget(?: of)?)\s*{_NUM}\s*(?:[A-Za-z-]+\s+){{0,2}}{_UNIT}", re.I),
    re.compile(rf"{_NUM}\s*(?:[A-Za-z-]+\s+){{0,2}}{_UNIT}\s*(?:max(?:imum)?|total|at most|cap|budget)\b", re.I),
    re.compile(r"\b(?:weekly|quota|usage|limit)\b[^.\n]{0,30}?(?:>=?|≥|\bover|\babove|\bpast|\breach(?:es)?|\bhits?)\s*\d+\s*%", re.I),
    re.compile(r"\bquota\b[^\n]{0,120}?(?:>=?|≥)\s*\d+\s*%", re.I),
    re.compile(r"\b(?:time-?box(?:ed)?|wall[- ]?time|deadline|stop rule|kill (?:if|when|rule|clause))", re.I),
]
_NO_ANSWER_RES = [
    re.compile(r"\bno (?:defensible |clear |good |firm |single |real )?(?:answer|pick|winner|verdict)\b", re.I),
    re.compile(r"\b(?:if|when)\b[^.\n]{0,60}?\b(?:not found|no evidence|nothing (?:is )?found|(?:can(?:'|no)?t|cannot|could not) be (?:found|answered|settled|decided|shown)|unanswerable|is unknown|does not exist)", re.I),
    re.compile(r"\bsay (?:so|that)\b[^.\n]{0,20}\band stop\b", re.I),
    re.compile(r"\breport (?:it |that )?(?:as )?(?:unknown|open|unsettled|unanswered)\b", re.I),
]
NON_REPO_JUSTIFICATION = re.compile(
    r"\b(?:non[- ]repo|browser[- ]only|ui[- ]only|cap:\s*none\s*\(lookup\))\b", re.I
)


def brief_stop(text: str) -> str | None:
    cleaned = re.sub(r"[^.\n]*\blimit\s+(?:hits|is hit|is reached|stops you)[^.\n]*", "", text or "", flags=re.I)
    for rx in (*_STOP_RES, *_NO_ANSWER_RES):
        m = rx.search(cleaned)
        if m:
            return m.group(0)
    return None


def _worker_dispatch_available(cfg: dict[str, Any]) -> bool:
    ov = os.environ.get("SKILLS_WD_AVAILABLE")
    if ov == "1":
        return True
    if ov == "0":
        return False
    sq = cfg.get("subagent_quota") or {}
    if not sq.get("check_worker_dispatch_available", True):
        return True
    cli = str(sq.get("preferred_cli") or "worker-dispatch")
    if shutil.which(cli):
        return True
    local = os.path.expanduser(f"~/.local/bin/{cli}")
    return os.path.isfile(local) and os.access(local, os.X_OK)


def check_subagent_quota(
    tool_name: str,
    tool_input: dict[str, Any],
    cfg: dict[str, Any],
) -> tuple[str, str] | None:
    """Antigravity invoke_subagent quota guard (redirects repo work to worker-dispatch)."""
    if tool_name != "invoke_subagent":
        return None
    if not _worker_dispatch_available(cfg):
        return None
    sq = cfg.get("subagent_quota") or {}
    low_cost = [str(m).lower() for m in (sq.get("allowed_low_cost_models") or [])]
    model = str(tool_input.get("Model") or tool_input.get("model") or "").strip().lower()
    if model and any(tok in model for tok in low_cost):
        return None
    task_text = " ".join(
        str(tool_input.get(k) or "")
        for k in ("Task", "task", "Prompt", "prompt", "Description", "description")
    )
    if NON_REPO_JUSTIFICATION.search(task_text):
        return None
    model_desc = f"model='{model}'" if model else "default/inherited model"
    return (
        "subagent_quota",
        f"policy-engine [subagent_quota]: `invoke_subagent` with {model_desc} burns primary session quota while `worker-dispatch` is available. "
        "Fix: run `worker-dispatch run --role research|grunt|engineer|review|fix ...`, or specify a low-cost model (`flash`/`flash_lite`) or `non-repo:` justification.",
    )


DELEGATION_TOOLS = frozenset({"spawn", "Agent", "Task", "Subagent", "delegate_task", "invoke_subagent"})


def check_spawn_cap(tool_name: str, tool_input: dict[str, Any]) -> tuple[str, str] | None:
    if tool_name not in DELEGATION_TOOLS:
        return None
    tasks = tool_input.get("tasks")
    if isinstance(tasks, list):
        bare = []
        for i, t in enumerate(tasks):
            if not isinstance(t, dict):
                continue
            if brief_stop(str(t.get("task") or t.get("prompt") or "")) is None:
                bare.append(str(t.get("title") or f"task {i + 1}"))
        if bare:
            names = ", ".join(json.dumps(x) for x in bare)
            return (
                "spawn_cap",
                f"policy-engine [spawn_cap]: delegated brief has no spend cap or no-answer exit (missing in: {names}). "
                "Fix: add a spend cap (e.g. 'Cap: 20 tool calls' or 'Cap: none (lookup)') and a no-answer exit to each task.",
            )
        return None
    body = " ".join(
        str(tool_input.get(k) or "")
        for k in ("prompt", "Prompt", "task", "Task")
    ).strip()
    if body and brief_stop(body) is None:
        return (
            "spawn_cap",
            f"policy-engine [spawn_cap]: `{tool_name}` prompt names no spend cap or no-answer exit. "
            "Fix: add a spend cap (e.g. 'Cap: 20 calls' or 'Cap: none (lookup)') and a no-answer stop rule to the prompt.",
        )
    return None


# ---------------------------------------------------------------- intake-gate turn & tool classifier

APPROVAL_EXACT = {
    "go", "go ahead", "go with recommendation", "go with recommendations", "proceed", "approved",
    "approve", "yes", "yep", "yup", "ok", "okay", "ok go", "yes go", "yes, proceed", "yes proceed",
    "lgtm", "looks good", "ship it", "do it", "start", "build it", "run it", "sounds good",
    "option 1", "option 2", "1a",
}
APPROVAL_PREFIX = re.compile(r"^(?:go with|go ahead|go|proceed|yes|approved|approve|looks good|lgtm|ship it|sounds good|ok(?:ay)?\s+go)\b", re.I)
APPROVAL_HARD_BLOCKER = re.compile(r"\b(no|don't|dont|wait|stop|hold|cancel|not yet)\b", re.I)
LOCK_PREFIX = re.compile(r"^(?:formulate:|frame:|/formulate\b|/frame\b)", re.I)
BYPASS_PREFIX = re.compile(r"^(?:!|quick:|just:)", re.I)
LOOKUP_START = re.compile(
    r"^(?:what is|what's|where is|show me|git status|check |list |explain |why does|how do i|how does|which |describe |compare )",
    re.I,
)
REQUEST_QUESTION = re.compile(
    r"^(?:can|could|would|will|should|shall)\s+(?:you|we)\b|^please\b",
    re.I,
)
INFO_QUESTION = re.compile(
    r"^(?:what(?:'s| is| are| does| did| was| were)?|where(?:'s| is| are)?|why(?:'s| is| are| does| did)?|"
    r"how(?:'s| does| do| did| is| are| can i| would you explain)?|who(?:'s| is| are)?|"
    r"when(?:'s| is| did| does)?|which\b|is\b|are\b|does\b|do\b|did\b|explain\b|describe\b|compare\b)\b",
    re.I,
)
SCOPE_VERB = re.compile(
    r"\b(design|architect|build|refactor|migrate|research|pipeline|system|deliverable|implement)\w*",
    re.I,
)
TINY_EDIT_VERB = re.compile(
    r"\b(fix|rename|change|update|replace|bump|set|correct|remove|delete|add)\b",
    re.I,
)
SPECIFIC_TARGET = re.compile(
    r"`[^`]+`|\b\w+\.[A-Za-z]\w{0,4}\b|\b\w+\(\)|\b[a-z]+_\w+|\b[a-z]+[A-Z]\w*"
    r"|(?i:\btypo\b|\bone[- ]line\b|\b1[- ]line\b|\boff[- ]by[- ]one\b)"
)
TASK_VERB = re.compile(
    r"\b(build|implement|design|refactor|migrate|create|research|audit|deliverable|plan)\w*",
    re.I,
)
CONTINUATION = re.compile(r"^(also|now|next|continue|fix that|update that|add tests)\b", re.I)


def _clauses(text: str) -> list[str]:
    parts = re.split(r"[.;!?\n]+|,\s*(?:and|then)\s+|\s+then\s+", text)
    return [p for p in parts if p.strip()]


def is_approval(prompt: str) -> bool:
    raw = (prompt or "").strip()
    p = re.sub(r"[.!,\s]+$", "", raw.lower())
    if not p:
        return False
    if p in APPROVAL_EXACT:
        return True
    if APPROVAL_HARD_BLOCKER.search(p):
        return False
    if len(p.split()) > 25:
        return False
    if "?" in p:
        # Reject uncertain approvals ("go? or wait", "proceed? not sure"),
        # but allow clear approval followed by a separate clarifying question
        # ("Go ahead with option 1. Did the tests pass?").
        head = re.split(r"(?:[.!;—\n]|\s+-\s+|\s+--\s+|,\s*(?:also|and)\s+)", raw, maxsplit=1)[0].strip()
        head_low = re.sub(r"[.!,\s]+$", "", head.lower())
        if "?" in head_low or not head_low:
            return False
        return head_low in APPROVAL_EXACT or bool(APPROVAL_PREFIX.match(head_low))
    return bool(APPROVAL_PREFIX.match(p))


def is_trivial(prompt: str) -> bool:
    p = (prompt or "").strip()
    words = p.split()
    n = len(words)
    if not n:
        return True
    has_scope = bool(SCOPE_VERB.search(p))
    # Fix ? + SCOPE_VERB bypass: "Can you refactor auth and migrate the DB?" is NOT trivial.
    if REQUEST_QUESTION.match(p) and has_scope:
        return False
    # Pure informational questions (even >20 words) do not require a read-only intake hold.
    if p.endswith("?") and INFO_QUESTION.match(p) and not REQUEST_QUESTION.match(p):
        return True
    if p.endswith("?") and n <= 20 and not has_scope:
        return True
    if LOOKUP_START.match(p) and not REQUEST_QUESTION.match(p):
        return True
    if n <= 18 and not has_scope and TINY_EDIT_VERB.search(p) and SPECIFIC_TARGET.search(p):
        return True
    return False


def is_task_shift(prompt: str) -> bool:
    p = (prompt or "").strip()
    if CONTINUATION.match(p):
        return False
    big = len(p.split()) >= 25 or len(_clauses(p)) >= 2
    return big and bool(TASK_VERB.search(p))


def classify_turn(prompt: str, prev_state: str | None, mid_session: str = "conservative") -> tuple[str, str]:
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


READ_ONLY_TOOLS = {
    "agy": {
        "read_file", "list_dir", "find_by_name", "grep_search", "view_file", "view_file_outline",
        "view_code_item", "search_web", "read_url_content", "list_resources", "read_resource",
        "ask_question", "update_steps", "mcp_agy-fast_fast_batch_search",
        "mcp_agy-fast_fast_read_slices", "mcp_agy-fast_fast_quick_outline",
    },
    "claude": {
        "Read", "Grep", "Glob", "WebFetch", "WebSearch", "LS", "AskUserQuestion",
        "TodoRead", "TodoWrite",
    },
    "pi": {"read", "grep", "find", "ls", "web_search", "fetch_content"},
}
MUTATING_TOOLS = {
    "agy": {
        "write_file", "edit_file", "multi_replace_file_content", "replace_file_content",
        "mcp_agy-fast_fast_apply_edits", "invoke_subagent", "run_workflow", "swarm", "schedule",
    },
    "claude": {"Write", "Edit", "MultiEdit", "NotebookEdit", "Agent", "Task", "Subagent"},
    "pi": {"write", "edit", "spawn", "delegate_task", "swarm"},
}
SHELL_TOOLS = {"run_command": "CommandLine", "Bash": "command", "bash": "command"}
BATCH_TOOL = "mcp_agy-fast_fast_run_checks"

READ_ONLY_CMDS = frozenset({
    "ls", "cat", "head", "tail", "wc", "grep", "rg", "df", "free", "ps", "pgrep", "which",
    "command", "uname", "pwd", "stat", "file", "readlink", "realpath", "sha256sum", "du", "date",
    "echo", "printf", "true", "cd", "uniq", "cut", "tr", "jq", "diff", "tree", "basename",
    "dirname", "nl", "type", "whoami", "id", "hostname", "uptime", "md5sum", "less", "column",
})
GIT_READ = frozenset({
    "status", "log", "diff", "show", "branch", "rev-parse", "ls-files", "remote", "blame",
    "grep", "ls-tree", "cat-file", "describe", "shortlog",
})
FIND_WRITE = frozenset({"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls"})
CURL_WRITE_METHODS = frozenset({"POST", "PUT", "DELETE", "PATCH"})
CURL_WRITE_FLAG = re.compile(
    r"^(--data\S*|--output\S*|--remote-name\S*|--upload-file\S*|--form\S*|-[a-zA-Z]*[oOdTF]\S*)$"
)
SED_WRITE = re.compile(r"(^|[;}/\s])w\s")
CODE_WRITE = re.compile(
    r"open\([^)]*['\"][wax]b?\+?['\"]|write_text|write_bytes|writeFileSync|appendFileSync|"
    r"writeFile\b|unlink|rmtree|os\.remove|os\.rename|shutil|subprocess|os\.system|mkdir|rmSync|"
    r"child_process|execSync|spawnSync|\.write\(",
    re.I,
)


def _extra_read_only_match(words: list[str], cfg: dict[str, Any]) -> bool:
    if not words:
        return False
    norm = [_base(words[0])] + words[1:]
    for prefix in cfg.get("extra_read_only_cmds") or []:
        if isinstance(prefix, list) and prefix and norm[:len(prefix)] == prefix:
            return True
    return False


def _cmd_words_read_only(words: list[str], cfg: dict[str, Any]) -> tuple[bool, str]:
    c, _, _ = unwrap_shell(words)
    if not c:
        return True, "assignment"
    if _extra_read_only_match(c, cfg):
        return True, " ".join(c[:3])
    head = _base(c[0])
    args = c[1:]
    if head == "xargs":
        rest = [w for w in args if not w.startswith("-")]
        if not rest:
            return False, "xargs"
        return _cmd_words_read_only(rest, cfg)
    if head == "sort":
        for a in args:
            if a == "--":
                break
            if a in ("-o", "--output") or a.startswith("--output=") or (
                a.startswith("-") and not a.startswith("--") and "o" in a[1:]
            ):
                return False, "sort output file"
        return True, "sort"
    if head == "sed":
        bad = any(a.startswith(("-i", "--in-place")) or SED_WRITE.search(a) for a in args)
        return (not bad), ("sed write" if bad else "sed")
    if head == "find":
        bad = [a for a in args if a in FIND_WRITE]
        return (not bad), (f"find {bad[0]}" if bad else "find")
    if head == "git":
        sub, rest, _ = _git_sub(c)
        if not sub or sub not in GIT_READ:
            return False, f"git {sub or '(none)'}"
        if sub == "branch" and (
            any(
                a in ("-d", "-D", "-m", "-M", "-c", "-C", "--delete", "--move", "--copy", "-f", "--force", "--set-upstream-to", "-u")
                or a.startswith("--set-upstream")
                for a in rest
            )
            or any(not a.startswith("-") for a in rest)
        ):
            return False, "git branch write"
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
                return False, f"curl -X {method}"
            if a.startswith("-") and not a.startswith("-X") and CURL_WRITE_FLAG.match(a):
                return False, f"curl {a}"
        return True, "curl"
    if head in ("python3", "python", "node"):
        flag = "-c" if head.startswith("python") else "-e"
        if len(args) >= 2 and args[0] in (flag, "--eval", "-p", "--print") and not CODE_WRITE.search(args[1]):
            return True, f"{head} {args[0]}"
        return False, f"{head} script"
    if head == "worker-dispatch":
        ok = bool(args) and args[0] in ("preflight", "plan", "status", "--help", "-h")
        return ok, "worker-dispatch " + " ".join(args[:1])
    if head in READ_ONLY_CMDS:
        return True, head
    return False, f"unknown command {head}"


def classify_shell(cmd: Any, cfg: dict[str, Any] | None = None) -> tuple[str, str]:
    """Classify a shell command as read_only or mutating using the single shared shell parser."""
    if not isinstance(cmd, str) or not cmd.strip():
        return "read_only", "empty command"
    cfg = cfg or DEFAULT_CONFIG
    parsed = parse_shell(cmd)
    for item in parsed:
        if item.get("has_subst"):
            return "mutating", "command substitution"
        for redir in item.get("redirects") or []:
            op = redir.get("op", "")
            target = redir.get("target", "")
            if ">" in op and target != "/dev/null":
                return "mutating", "output redirection"
        words = item.get("words") or []
        if not words:
            continue
        ok, why = _cmd_words_read_only(words, cfg)
        if not ok:
            return "mutating", why
        for script in inner_scripts(words):
            kind, inner_why = classify_shell(script, cfg)
            if kind == "mutating":
                return kind, inner_why
    return "read_only", "read-only shell"


CODEMODE_CALL = re.compile(r"\btools\s*(?:\.\s*(\w+)|\[)")
CODEMODE_BASH = re.compile(r"\btools\s*\.\s*bash\s*\(\s*\{[^}]*?\bcommand\s*:\s*(\"|'|`)((?:\\.|(?!\1).)*)\1", re.S)
CODEMODE_READ = frozenset({"read", "grep", "find", "ls", "web_search", "fetch_content"})


def _strip_js(code: str) -> str:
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


def classify_codemode(code: Any, cfg: dict[str, Any]) -> tuple[str, str]:
    src = code if isinstance(code, str) else ""
    bash_cmds = [(q, c) for q, c in CODEMODE_BASH.findall(src)]
    stripped = _strip_js(src)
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
        kind, why = classify_shell(c, cfg)
        if kind == "mutating":
            return "mutating", f"codemode tools.bash: {why}"
    return "read_only", "codemode read-only calls"


def classify_tool(harness: str, tool_name: Any, tool_input: Any, cfg: dict[str, Any]) -> tuple[str, str]:
    inp = tool_input if isinstance(tool_input, dict) else {}
    name = str(tool_name or "")
    if name in SHELL_TOOLS:
        return classify_shell(inp.get(SHELL_TOOLS[name], ""), cfg)
    if name == BATCH_TOOL:
        cmds = inp.get("commands")
        if not isinstance(cmds, list):
            return "mutating", "run_checks without commands"
        for item in cmds:
            c = item.get("command") if isinstance(item, dict) else item
            kind, why = classify_shell(c, cfg)
            if kind == "mutating":
                return kind, why
        return "read_only", "read-only checks"
    if name == "codemode":
        return classify_codemode(inp.get("code", ""), cfg)
    allow = READ_ONLY_TOOLS.get(harness) or set().union(*READ_ONLY_TOOLS.values())
    deny = MUTATING_TOOLS.get(harness) or set().union(*MUTATING_TOOLS.values())
    if name in deny:
        return "mutating", f"mutating tool {name}"
    if name in allow:
        return "read_only", f"read-only tool {name}"
    return "mutating", f"unknown tool {name}"


# ---------------------------------------------------------------- Stop sensors (loose-ends, plain-guard, deliverable UX)

FENCE_RE = re.compile(r"```.*?```", re.S)
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
URL_RE = re.compile(r"https?://[^\s<>)\]]+")
CODE_PATH_RE = re.compile(r"`[^`]*(?:/|\.(?:py|md|json|jsonl|ts|js|sh|html|tsv|yaml|yml))[^`]*`")
USER_ARTIFACT_RE = re.compile(
    r"(?:^|/)(?:[^/]+\.html?|manuscript\.md|report[^/]*\.md|design\.md|dashboard[^/]*\.md|[^/]+\.pdf)$",
    re.I,
)
LOCAL_HANDOFF_RE = re.compile(
    r"(?:(?:^|[\s`('\"])(?:/(?:mnt|home|Users|tmp|var|srv|opt)/[^\s`'\")]+\.(?:html?|md|csv|tsv|json|jsonl|pdf|txt)|"
    r"(?:runs|outputs|reports|artifacts)/[^\s`'\")]+))",
    re.I,
)
CLI_ONLY_HANDOFF_RE = re.compile(
    r"\b(?:view|inspect|open|read|check|see)\b[^\n]{0,60}?(?:`(?:cat|less|jq|head|tail|ls|open|python3)\b|(?:/(?:mnt|home|Users|tmp)/|\b(?:runs|outputs|reports)/))",
    re.I,
)


def _strip_non_prose(text: str) -> str:
    out = FENCE_RE.sub(" ", text)
    out = MD_LINK_RE.sub(r"\1", out)
    out = URL_RE.sub(" ", out)
    out = CODE_PATH_RE.sub(" ", out)
    return out


def _is_explained_in_line(line: str, match: re.Match) -> bool:
    low = line.lower()
    if re.search(r"\b(?:stands for|means|which is|i\.e\.|short for)\b", low):
        return True
    after = line[match.end():match.end() + 140]
    m_after = re.match(r"[\s`*\"':]*\(([^)]{6,120})\)", after)
    if m_after and not m_after.group(1).strip("` ").startswith("--"):
        return True
    before = line[max(0, match.start() - 80):match.start()]
    after_close = line[match.end():match.end() + 8]
    if re.search(r"[A-Za-z]{3,}\s+[A-Za-z]{2,}[\s`*\"']*\($", before) and after_close.lstrip("`*'\" ").startswith(")"):
        return True
    if match.start() < 25 and re.match(r"^\s*[-*]\s*\*\*[^*]{1,40}\*\*\s*:", line):
        return True
    return False


def check_plain_guard(text: str, cfg: dict[str, Any]) -> list[dict[str, str]]:
    if not text:
        return []
    prose = _strip_non_prose(text)
    lines = prose.splitlines()
    findings: list[dict[str, str]] = []
    seen: set[str] = set()

    for spec in cfg.get("jargon_terms") or []:
        if not isinstance(spec, dict) or not spec.get("pattern"):
            continue
        label = str(spec.get("label") or spec["pattern"])
        plain = str(spec.get("plain") or "plain English description")
        try:
            rx = re.compile(spec["pattern"])
        except re.error:
            continue
        first_match = None
        explained = False
        for line in lines:
            m = rx.search(line)
            if not m:
                continue
            if first_match is None:
                first_match = (line, m)
            if _is_explained_in_line(line, m):
                explained = True
                break
        if first_match and not explained and label not in seen:
            seen.add(label)
            findings.append({"kind": "jargon", "label": label, "plain": plain})

    for spec in cfg.get("id_patterns") or []:
        if not isinstance(spec, dict) or not spec.get("pattern"):
            continue
        label = str(spec.get("label") or "internal ID")
        try:
            rx = re.compile(spec["pattern"])
        except re.error:
            continue
        for line in lines:
            m = rx.search(line)
            if m and label not in seen:
                seen.add(label)
                findings.append({
                    "kind": "internal_id",
                    "label": f"{label} ({m.group(0)})",
                    "plain": "plain description of the work item",
                })
                break
    return findings


def check_deliverable_ux(reply: str, st: dict[str, Any] | None, cfg: dict[str, Any]) -> list[str]:
    """Seed 4 deliverable user-view sensor: flags file/CLI-only handoffs lacking a clickable URL."""
    artifacts = list((st or {}).get("written_artifacts") or [])
    urls = URL_RE.findall(reply or "")
    if urls:
        return []
    front_doors = [u for u in (cfg.get("front_door_urls") or []) if isinstance(u, str) and u.strip()]
    hint = f" (e.g. {front_doors[0]})" if front_doors else ""

    findings: list[str] = []
    if artifacts:
        sample = ", ".join(artifacts[:3])
        findings.append(
            f"wrote user-facing artifact ({sample}) without sharing a clickable URL or view link{hint}"
        )
        return findings

    if reply:
        non_fenced = FENCE_RE.sub(" ", reply)
        if LOCAL_HANDOFF_RE.search(non_fenced) and (
            CLI_ONLY_HANDOFF_RE.search(non_fenced)
            or re.search(r"\b(?:report|manuscript|dashboard|deck|preview|output|artifact|result|summary)\b", non_fenced, re.I)
        ):
            findings.append(
                f"replied with raw local file path / CLI-only handoff without a clickable URL{hint}"
            )
    return findings


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def check_loose_ends(cwd: str, st: dict[str, Any] | None) -> list[str]:
    issues: list[str] = []
    if cwd and os.path.isdir(cwd):
        r = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--is-inside-work-tree"],
            capture_output=True, text=True, timeout=3,
        )
        if r.returncode == 0 and r.stdout.strip() == "true":
            st_out = subprocess.run(
                ["git", "-C", cwd, "status", "--porcelain"],
                capture_output=True, text=True, timeout=3,
            ).stdout.splitlines()
            if st_out:
                issues.append(f"dirty git tree ({len(st_out)} uncommitted path(s))")
            up = subprocess.run(
                ["git", "-C", cwd, "rev-list", "--count", "@{u}..HEAD"],
                capture_output=True, text=True, timeout=3,
            )
            if up.returncode == 0 and up.stdout.strip().isdigit() and int(up.stdout.strip()) > 0:
                issues.append(f"{up.stdout.strip()} unpushed commit(s)")

    wd_active = Path(os.environ.get("WD_STATE_DIR") or (Path.home() / ".local" / "state" / "worker-dispatch")) / "active"
    if wd_active.is_dir():
        live = []
        for p in sorted(wd_active.glob("*.json")):
            try:
                row = json.loads(p.read_text(encoding="utf-8"))
                if _pid_alive(int(row.get("pid") or -1)):
                    live.append(str(row.get("run_id") or p.stem))
            except (OSError, ValueError):
                continue
        if live:
            issues.append(f"live background worker(s): {', '.join(live[:3])}")

    scratch = [p for p in ((st or {}).get("scratch_paths") or []) if isinstance(p, str) and os.path.exists(p)]
    if scratch:
        issues.append(f"uncleaned session scratch path(s): {', '.join(scratch[:3])}")
    return issues


def _latest_reply_from_transcript(transcript_path: str) -> str:
    p = Path(transcript_path)
    if not p.is_file():
        return ""
    full_p = p.with_name("transcript_full.jsonl")
    content = ""
    target_idx: int | None = None
    truncated = False
    for raw in p.read_text("utf-8", "replace").splitlines():
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if row.get("type") == "PLANNER_RESPONSE" and not row.get("tool_calls"):
            val = row.get("content")
            if isinstance(val, str) and val.strip():
                content = val
                target_idx = row.get("step_index")
                truncated = "content" in (row.get("truncated_fields") or [])
    if truncated and target_idx is not None and full_p.is_file():
        for raw in full_p.read_text("utf-8", "replace").splitlines():
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            if row.get("step_index") == target_idx and isinstance(row.get("content"), str):
                return row["content"]
    return content


# ---------------------------------------------------------------- event handlers

def _count_unchecked_errors() -> int:
    path = log_path()
    if not os.path.isfile(path):
        return 0
    count = 0
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"unchecked"' not in line:
                    continue
                try:
                    ev = json.loads(line)
                    if ev.get("decision") == "unchecked" or ev.get("event") == "unchecked":
                        count += 1
                except ValueError:
                    continue
    except OSError:
        return 0
    return count


def on_session_start(harness: str, sid: Any, cwd: str, cfg: dict[str, Any]) -> list[str]:
    notes: list[str] = []
    # 1. Check repo git hooks via skills-maintain install-hooks --check
    sm_bin = shutil.which("skills-maintain") or os.path.expanduser("~/.local/bin/skills-maintain")
    if cwd and os.path.isdir(cwd) and os.path.isfile(sm_bin) and os.access(sm_bin, os.X_OK):
        is_git = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--is-inside-work-tree"],
            capture_output=True, text=True, timeout=3,
        )
        if is_git.returncode == 0 and is_git.stdout.strip() == "true":
            chk = subprocess.run(
                [sm_bin, "install-hooks", "--check", cwd],
                capture_output=True, text=True, timeout=4,
            )
            if chk.returncode != 0:
                msg = (chk.stdout or chk.stderr).strip().splitlines()
                notes.append(msg[0] if msg else "skills-maintain: hooks missing; run `skills-maintain install-hooks`.")

    # 2. Check RETRO_REPORT_DIR/latest.md for missing `## Lead triage`
    retro_dir = os.environ.get("RETRO_REPORT_DIR") or str(cfg.get("retro_report_dir") or "")
    if retro_dir:
        latest = Path(os.path.expanduser(retro_dir)) / "latest.md"
        if latest.is_file():
            try:
                text = latest.read_text(encoding="utf-8", errors="replace")
                if "## Lead triage" not in text:
                    notes.append(
                        f"[policy-engine] Untriaged retrospective at {latest}: open `retrospective` to add `## Lead triage`."
                    )
            except OSError:
                pass

    # 3. Surface any unchecked hook errors
    unchecked = _count_unchecked_errors()
    if unchecked > 0:
        notes.append(
            f"[policy-engine] {unchecked} unchecked hook error(s) recorded in {log_path()}; inspect before relying on enforcement."
        )

    log_event(
        harness=harness,
        event="session_start",
        session_id=safe_session_id(sid),
        notes_count=len(notes),
        mode=cfg["mode"],
    )
    return notes


def on_prompt(harness: str, sid: Any, prompt: Any, cfg: dict[str, Any], dedupe: bool = False) -> dict[str, Any]:
    prev = load_state(sid)
    digest = sha(str(prompt or ""))
    if dedupe and prev and prev.get("last_prompt_sha256") == digest:
        return {"state": prev["state"], "changed": False, "entered_lock": False}
    prev_state = prev["state"] if prev else None
    new_state, reason = classify_turn(str(prompt or ""), prev_state, cfg["mid_session"])
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st = prev or _default_state(sid)
    st["session_id"] = safe_session_id(sid)
    st["state"] = new_state
    st["last_prompt_sha256"] = digest
    st["updated_at"] = now
    st["turn_count"] = int(st.get("turn_count") or 0) + 1
    st["last_reason"] = reason
    if new_state == APPROVED:
        st["approved_at"] = st.get("approved_at") if prev_state == APPROVED else now
    else:
        st["approved_at"] = None
    save_state(st)
    log_event(
        harness=harness,
        event="turn",
        session_id=st["session_id"],
        prev_state=prev_state,
        state=new_state,
        decision="turn",
        reason=reason,
        mode=cfg["mode"],
    )
    return {"state": new_state, "changed": True, "entered_lock": new_state == INTAKE}


def _record_session_side_effects(tool_name: str, tool_input: dict[str, Any], st: dict[str, Any]) -> bool:
    changed = False
    if tool_name in FILE_WRITE_TOOLS:
        artifacts = list(st.get("written_artifacts") or [])
        for p in _extract_file_paths(tool_input):
            if USER_ARTIFACT_RE.search(p) and p not in artifacts:
                artifacts.append(p)
                changed = True
        if changed:
            st["written_artifacts"] = artifacts[-20:]
    if tool_name in SHELL_TOOLS:
        cmd = str(tool_input.get(SHELL_TOOLS[tool_name]) or "")
        scratch = list(st.get("scratch_paths") or [])
        for m in re.finditer(r"(/tmp/[A-Za-z0-9._-]+)", cmd):
            cand = m.group(1)
            if cand not in scratch and any(kw in cmd for kw in ("mkdir", "clone", "mktemp", ">", "touch", "cp ", "mv ")):
                scratch.append(cand)
                changed = True
        if changed:
            st["scratch_paths"] = scratch[-20:]
    return changed


def on_tool(
    harness: str,
    sid: Any,
    tool_name: str,
    tool_input: Any,
    cwd: str,
    cfg: dict[str, Any],
    *,
    background: bool = False,
    now_ms: float | None = None,
) -> tuple[bool, str, str]:
    """Evaluate PreToolUse across all guards. Returns (block, rule, reason)."""
    inp = tool_input if isinstance(tool_input, dict) else {}
    st = load_state(sid) or _default_state(sid)
    state_changed = False

    def resolve_hit(rule: str, reason: str, hook_key: str) -> tuple[bool, str, str]:
        m = effective_mode(cfg, hook_key)
        if m == "off":
            return False, "", ""
        decision = "block" if m == "enforce" else "would_block"
        log_event(
            harness=harness,
            event="tool",
            session_id=st["session_id"],
            state=st.get("state"),
            decision=decision,
            rule=rule,
            tool=tool_name,
            reason=reason,
            mode=m,
        )
        return (decision == "block"), rule, reason

    # 1. Guard-file tamper protection on file-editing tools
    tamper = check_guard_tamper_tool(tool_name, inp, cwd, cfg)
    if tamper:
        return resolve_hit(tamper[0], tamper[1], "guard_tamper")

    # 2. Shell guard + persisted cross-harness sliding sleep window
    if tool_name in SHELL_TOOLS:
        cmd = str(inp.get(SHELL_TOOLS[tool_name]) or "")
        hit = check_shell_guard(cmd, cwd, cfg)
        if hit and not (background and hit[0] == "sleep"):
            hk = "guard_tamper" if hit[0] in ("guard_tamper", "vcs_no_verify") else "shell_guard"
            return resolve_hit(hit[0], hit[1], hk)
        if not background:
            sw = track_session_sleep(cmd, st, cfg, now_ms=now_ms)
            state_changed = True
            if sw:
                save_state(st)
                return resolve_hit(sw[0], sw[1], "shell_guard")

    # 3. Antigravity invoke_subagent quota guard
    sq_hit = check_subagent_quota(tool_name, inp, cfg)
    if sq_hit:
        return resolve_hit(sq_hit[0], sq_hit[1], "subagent_quota")

    # 4. Spawn / delegation spend-cap check
    sp_hit = check_spawn_cap(tool_name, inp)
    if sp_hit:
        return resolve_hit(sp_hit[0], sp_hit[1], "shell_guard")

    # 5. Intake read-only hold
    cur_state = st.get("state")
    kind, why = classify_tool(harness, tool_name, inp, cfg)
    if cur_state in LOCKED and kind == "mutating":
        reason = (
            f"policy-engine [intake_gate]: read-only formulation hold active (state={cur_state}, reason={why}). "
            "Fix: reaffirm scope/plan and wait for owner 'go', or have the owner prefix the message with '!' or 'quick:'."
        )
        return resolve_hit("intake_gate", reason, "intake_gate")

    if _record_session_side_effects(tool_name, inp, st):
        state_changed = True
    if state_changed:
        save_state(st)

    decision = (
        "allow_read_only" if cur_state in LOCKED
        else "allow_approved" if cur_state == APPROVED
        else "allow_trivial" if cur_state == TRIVIAL
        else "allow_no_state"
    )
    log_event(
        harness=harness,
        event="tool",
        session_id=st["session_id"],
        state=cur_state,
        decision=decision,
        tool=tool_name,
        tool_class=kind,
        reason=why,
        mode=cfg["mode"],
    )
    return False, "", ""


def _failure_target(tool_name: str, tool_input: dict[str, Any]) -> str:
    if tool_name in SHELL_TOOLS:
        cmd = str(tool_input.get(SHELL_TOOLS[tool_name]) or "").strip()
        parsed = parse_shell(cmd)
        if parsed and parsed[0]["words"]:
            c, _, _ = unwrap_shell(parsed[0]["words"])
            return " ".join(c[:3])[:80] if c else tool_name
    paths = _extract_file_paths(tool_input)
    if paths:
        return f"{tool_name}:{os.path.basename(paths[0])}"
    return tool_name


def on_post_tool(
    harness: str,
    sid: Any,
    tool_name: str,
    tool_input: Any,
    is_error: bool,
    cfg: dict[str, Any],
) -> str | None:
    """Track per-target failures; inject 1-line `diagnose` cue on the Nth (default 2nd) failure."""
    inp = tool_input if isinstance(tool_input, dict) else {}
    st = load_state(sid) or _default_state(sid)
    failures = dict(st.get("failures") or {})
    target = _failure_target(tool_name, inp)
    threshold = int(cfg.get("repeat_failure_threshold", 2))

    if not is_error:
        if target in failures:
            failures.pop(target, None)
            st["failures"] = failures
            save_state(st)
        return None

    count = int(failures.get(target, 0)) + 1
    failures[target] = count
    st["failures"] = failures
    save_state(st)

    log_event(
        harness=harness,
        event="post_tool",
        session_id=st["session_id"],
        tool=tool_name,
        target=target,
        failure_count=count,
        decision="diagnose_cue" if count >= threshold else "failure_recorded",
        mode=cfg["mode"],
    )
    if count >= threshold:
        return (
            f"[policy-engine] Failure #{count} on `{target}` — stop patching symptoms and open `diagnose` "
            "to isolate the root cause before trying another edit."
        )
    return None


def on_stop(
    harness: str,
    sid: Any,
    cwd: str,
    payload: dict[str, Any],
    cfg: dict[str, Any],
) -> dict[str, Any]:
    st = load_state(sid)
    if st and st.get("state") == INTAKE:
        st["state"] = AWAITING
        st["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        st["last_reason"] = "turn_end"
        save_state(st)
        log_event(
            harness=harness,
            event="stop",
            session_id=st["session_id"],
            state=AWAITING,
            decision="await_go",
            mode=cfg["mode"],
        )

    if payload.get("continuationActive"):
        return {"state": st["state"] if st else None, "continue": False, "reasons": []}
    if payload.get("terminationReason") and payload.get("terminationReason") != "NO_TOOL_CALL":
        return {"state": st["state"] if st else None, "continue": False, "reasons": []}

    reply = str(payload.get("reply") or payload.get("last_assistant_message") or "")
    if not reply and isinstance(payload.get("transcriptPath"), str):
        reply = _latest_reply_from_transcript(payload["transcriptPath"])

    enforce_reasons: list[str] = []
    observed_reasons: list[str] = []

    def record_sensor(hook_key: str, rule: str, msg: str) -> None:
        m = effective_mode(cfg, hook_key)
        if m == "off":
            return
        decision = "continue" if m == "enforce" else "would_continue"
        log_event(
            harness=harness,
            event="stop_sensor",
            session_id=safe_session_id(sid),
            rule=rule,
            decision=decision,
            reason=msg,
            mode=m,
        )
        if m == "enforce":
            enforce_reasons.append(msg)
        else:
            observed_reasons.append(msg)

    # 1. Deterministic loose-ends sensor
    le = check_loose_ends(cwd, st)
    if le:
        record_sensor(
            "stop_loose_ends",
            "stop_loose_ends",
            f"loose-ends: {'; '.join(le)}. Fix: run `skills-maintain loose-ends`, commit/clean or report status before finishing.",
        )

    # 2. Portable plain-guard sensor
    pg = check_plain_guard(reply, cfg)
    if pg:
        items = "; ".join(f"{f['label']} -> {f['plain']}" for f in pg[:6])
        record_sensor(
            "stop_plain_guard",
            "stop_plain_guard",
            f"plain-guard: unexplained jargon or internal IDs ({items}). Fix: rewrite in plain English or define on first use.",
        )

    # 3. Deliverable user-view sensor (Seed 4)
    ux = check_deliverable_ux(reply, st, cfg)
    if ux:
        record_sensor(
            "stop_deliverable_ux",
            "stop_deliverable_ux",
            f"deliverable-ux: {'; '.join(ux)}. Fix: include a clickable http(s):// preview/dashboard URL or host it before handoff.",
        )

    return {
        "state": st["state"] if st else None,
        "continue": bool(enforce_reasons),
        "reasons": enforce_reasons,
        "observed": observed_reasons,
    }


# ---------------------------------------------------------------- harness adapters

def _emit(obj: Any) -> str:
    return json.dumps(obj) if obj is not None else ""


def _post_tool_is_error(payload: dict[str, Any]) -> bool:
    if payload.get("is_error") or payload.get("isError"):
        return True
    ec = payload.get("exit_code")
    if ec is None:
        ec = payload.get("exitCode")
    if isinstance(ec, int) and ec != 0:
        return True
    resp = payload.get("tool_response") or payload.get("toolResponse") or payload.get("result")
    if isinstance(resp, dict):
        if resp.get("is_error") or resp.get("isError") or resp.get("error"):
            return True
        if isinstance(resp.get("exit_code"), int) and resp["exit_code"] != 0:
            return True
        if isinstance(resp.get("exitCode"), int) and resp["exitCode"] != 0:
            return True
    return False


def run_adapter(sub: str, payload: Any) -> str:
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

    cwd = str(payload.get("cwd") or os.getcwd())

    # ---- SessionStart
    if sub == "claude-session-start":
        notes = on_session_start("claude", payload.get("session_id"), cwd, cfg)
        if notes:
            return _emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "\n".join(notes)}})
        return ""
    if sub == "agy-session-start":
        notes = on_session_start("agy", payload.get("conversationId"), cwd, cfg)
        if notes:
            return _emit({"injectSteps": [{"systemMessage": {"systemMessage": "\n".join(notes)}}]})
        return ""
    if sub == "pi-session-start":
        notes = on_session_start("pi", payload.get("session_id"), cwd, cfg)
        return _emit({"context": "\n".join(notes)}) if notes else "{}"

    # ---- UserPrompt
    if sub == "agy-pre-invocation":
        r = on_prompt("agy", payload.get("conversationId"), payload.get("lastUserInput"), cfg, dedupe=True)
        if effective_mode(cfg, "intake_gate") == "enforce" and r["changed"] and r["entered_lock"]:
            return _emit({"injectSteps": [{"systemMessage": {"systemMessage": FRAME_CUE}}]})
        return ""
    if sub == "claude-prompt":
        r = on_prompt("claude", payload.get("session_id"), payload.get("prompt"), cfg)
        if effective_mode(cfg, "intake_gate") == "enforce" and r["entered_lock"]:
            return _emit({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": FRAME_CUE}})
        return ""
    if sub == "pi-input":
        r = on_prompt("pi", payload.get("session_id"), payload.get("prompt"), cfg)
        out: dict[str, Any] = {"state": r["state"]}
        if effective_mode(cfg, "intake_gate") == "enforce" and r["entered_lock"]:
            out["context"] = FRAME_CUE
        return _emit(out)

    # ---- PreToolUse
    if sub == "agy-pre-tool":
        call = payload.get("toolCall") if isinstance(payload.get("toolCall"), dict) else None
        tool_name = call.get("name") if call else None
        if not isinstance(tool_name, str) or not tool_name.strip():
            log_event(harness="agy", event="tool", session_id=safe_session_id(payload.get("conversationId")),
                      mode=cfg["mode"], decision="unchecked", reason="missing toolCall.name")
            return ""
        args = call.get("args") if isinstance(call.get("args"), dict) else {}
        tool_cwd = str(args.get("Cwd") or cwd)
        bg = args.get("Blocking") is False
        block, _, reason = on_tool("agy", payload.get("conversationId"), tool_name, args, tool_cwd, cfg, background=bg)
        return _emit({"decision": "deny", "reason": reason}) if block else ""
    if sub == "claude-pre-tool":
        tool_name = payload.get("tool_name")
        if not isinstance(tool_name, str) or not tool_name.strip():
            log_event(harness="claude", event="tool", session_id=safe_session_id(payload.get("session_id")),
                      mode=cfg["mode"], decision="unchecked", reason="missing tool_name")
            return ""
        inp = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
        bg = inp.get("run_in_background") is True
        block, _, reason = on_tool("claude", payload.get("session_id"), tool_name, inp, cwd, cfg, background=bg)
        if block:
            return _emit({
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            })
        return ""
    if sub == "pi-tool":
        tool_name = payload.get("tool_name")
        if not isinstance(tool_name, str) or not tool_name.strip():
            log_event(harness="pi", event="tool", session_id=safe_session_id(payload.get("session_id")),
                      mode=cfg["mode"], decision="unchecked", reason="missing tool_name")
            return "{}"
        inp = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
        bg = inp.get("background") is True or inp.get("run_in_background") is True
        block, _, reason = on_tool("pi", payload.get("session_id"), tool_name, inp, cwd, cfg, background=bg)
        return _emit({"block": True, "reason": reason}) if block else "{}"

    # ---- PostToolUse
    if sub == "claude-post-tool":
        cue = on_post_tool(
            "claude",
            payload.get("session_id"),
            str(payload.get("tool_name") or ""),
            payload.get("tool_input"),
            _post_tool_is_error(payload),
            cfg,
        )
        if cue:
            return _emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": cue}})
        return ""
    if sub == "agy-post-tool":
        call = payload.get("toolCall") if isinstance(payload.get("toolCall"), dict) else {}
        cue = on_post_tool(
            "agy",
            payload.get("conversationId"),
            str(call.get("name") or payload.get("tool_name") or ""),
            call.get("args") or payload.get("tool_input"),
            _post_tool_is_error(payload),
            cfg,
        )
        if cue:
            return _emit({"injectSteps": [{"systemMessage": {"systemMessage": cue}}]})
        return ""
    if sub == "pi-post-tool":
        cue = on_post_tool(
            "pi",
            payload.get("session_id"),
            str(payload.get("tool_name") or ""),
            payload.get("tool_input"),
            _post_tool_is_error(payload),
            cfg,
        )
        return _emit({"context": cue}) if cue else "{}"

    # ---- Stop
    if sub == "agy-stop":
        res = on_stop("agy", payload.get("conversationId"), cwd, payload, cfg)
        if res["continue"]:
            return _emit({"decision": "continue", "reason": " | ".join(res["reasons"])})
        return ""
    if sub == "claude-stop":
        res = on_stop("claude", payload.get("session_id"), cwd, payload, cfg)
        if res["continue"]:
            return _emit({"decision": "block", "reason": " | ".join(res["reasons"])})
        return ""
    if sub == "pi-stop":
        res = on_stop("pi", payload.get("session_id"), cwd, payload, cfg)
        out = {}
        if res["state"]:
            out["state"] = res["state"]
        if res["continue"]:
            out["warn"] = True
            out["reason"] = " | ".join(res["reasons"])
        return _emit(out) if out else "{}"

    return quiet


# ---------------------------------------------------------------- hook installer & summary

def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _seed_policy_config(repo_root: Path) -> str:
    dst = Path(config_path())
    if dst.exists():
        return f"policy config kept: {dst}"
    src = repo_root / "templates" / "policy.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.is_file():
        dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    else:
        _atomic_write_json(dst, DEFAULT_CONFIG)
    return f"policy config seeded (mode=observe): {dst}"


def _install_pi_hooks(repo_root: Path) -> str:
    settings_path = Path(os.path.expanduser(os.environ.get("PI_SETTINGS") or "~/.pi/agent/settings.json"))
    data: dict[str, Any] = {}
    if settings_path.is_file():
        data = json.loads(settings_path.read_text(encoding="utf-8"))
    ext_abs = str((repo_root / "runtime" / "adapters" / "pi-policy.ts").resolve())
    home = os.path.expanduser("~")
    entry = ("~" + ext_abs[len(home):]) if ext_abs.startswith(home + "/") else ext_abs
    exts = list(data.get("extensions") or [])
    if any(os.path.expanduser(str(e)) == ext_abs for e in exts):
        return f"hooks pi: unchanged ({settings_path})"
    exts.append(entry)
    data["extensions"] = exts
    _atomic_write_json(settings_path, data)
    return f"hooks pi: wired pi-policy.ts -> {settings_path}"


def _merge_hook_entry(entries: list[dict[str, Any]], marker: str, new_entry: dict[str, Any]) -> tuple[list[dict[str, Any]], bool]:
    kept: list[dict[str, Any]] = []
    for item in entries:
        if not isinstance(item, dict):
            kept.append(item)
            continue
        hooks = item.get("hooks") if isinstance(item.get("hooks"), list) else []
        if any(isinstance(h, dict) and marker in str(h.get("command") or "") for h in hooks):
            continue
        kept.append(item)
    updated = kept + [new_entry]
    return updated, updated != entries


def _install_claude_hooks(repo_root: Path) -> str:
    settings_path = Path(os.path.expanduser(os.environ.get("CLAUDE_SETTINGS") or "~/.claude/settings.json"))
    data: dict[str, Any] = {}
    if settings_path.is_file():
        data = json.loads(settings_path.read_text(encoding="utf-8"))
    adapter = str((repo_root / "runtime" / "adapters" / "claude-policy").resolve())
    marker = "runtime/adapters/claude-policy"
    hooks_map = dict(data.get("hooks") or {})
    spec = [
        ("SessionStart", None, f'bash "{adapter}" session-start'),
        ("UserPromptSubmit", None, f'bash "{adapter}" prompt'),
        ("PreToolUse", "*", f'bash "{adapter}" pre-tool'),
        ("PostToolUse", "*", f'bash "{adapter}" post-tool'),
        ("Stop", None, f'bash "{adapter}" stop'),
    ]
    changed = False
    for event_name, matcher, cmd in spec:
        existing = list(hooks_map.get(event_name) or [])
        entry: dict[str, Any] = {"hooks": [{"type": "command", "command": cmd, "timeout": 10}]}
        if matcher is not None:
            entry["matcher"] = matcher
        merged, did_change = _merge_hook_entry(existing, marker, entry)
        hooks_map[event_name] = merged
        changed = changed or did_change
    if not changed and settings_path.is_file():
        return f"hooks claude: unchanged ({settings_path})"
    data["hooks"] = hooks_map
    _atomic_write_json(settings_path, data)
    return f"hooks claude: wired -> {settings_path}"


def _install_agy_hooks(repo_root: Path) -> str:
    hooks_path = Path(os.path.expanduser(os.environ.get("AGY_HOOKS") or "~/.gemini/config/hooks.json"))
    data: dict[str, Any] = {}
    if hooks_path.is_file():
        data = json.loads(hooks_path.read_text(encoding="utf-8"))
    adapter = str((repo_root / "runtime" / "adapters" / "agy-policy").resolve())
    marker = "runtime/adapters/agy-policy"
    group = dict(data.get("skills-policy") or {})
    spec = [
        ("SessionStart", None, f'bash "{adapter}" session-start'),
        ("PreInvocation", None, f'bash "{adapter}" pre-invocation'),
        ("PreToolUse", "*", f'bash "{adapter}" pre-tool'),
        ("PostToolUse", "*", f'bash "{adapter}" post-tool'),
        ("Stop", None, f'bash "{adapter}" stop'),
    ]
    changed = False
    for event_name, matcher, cmd in spec:
        existing = list(group.get(event_name) or [])
        entry: dict[str, Any] = {"hooks": [{"type": "command", "command": cmd, "timeout": 10}]}
        if matcher is not None:
            entry["matcher"] = matcher
        merged, did_change = _merge_hook_entry(existing, marker, entry)
        group[event_name] = merged
        changed = changed or did_change
    if not changed and hooks_path.is_file() and "skills-policy" in data:
        return f"hooks agy: unchanged ({hooks_path})"
    data["skills-policy"] = group
    _atomic_write_json(hooks_path, data)
    return f"hooks agy: wired -> {hooks_path}"


def install_hooks(targets: list[str], repo_root: Path) -> int:
    print(_seed_policy_config(repo_root))
    expanded: list[str] = []
    for t in targets:
        for part in t.split(","):
            p = part.strip().lower()
            if not p:
                continue
            if p == "all":
                expanded.extend(["pi", "claude", "agy"])
            elif p in ("pi", "claude", "agy"):
                expanded.append(p)
            else:
                print(f"policy-engine: unknown hook target {p!r} (expected pi, claude, agy, or all)", file=sys.stderr)
                return 2
    seen: set[str] = set()
    for target in expanded:
        if target in seen:
            continue
        seen.add(target)
        if target == "pi":
            print(_install_pi_hooks(repo_root))
        elif target == "claude":
            print(_install_claude_hooks(repo_root))
        elif target == "agy":
            print(_install_agy_hooks(repo_root))
    return 0


def summarize(path: str | None = None) -> dict[str, Any]:
    target = path or log_path()
    counts: dict[str, int] = {
        "block": 0, "would_block": 0, "continue": 0, "would_continue": 0,
        "allow_read_only": 0, "allow_approved": 0, "allow_trivial": 0,
        "allow_no_state": 0, "bypass_env": 0, "unchecked": 0,
    }
    by_rule: dict[str, int] = {}
    turns, tool_checks, sessions = 0, 0, set()
    try:
        with open(target, encoding="utf-8", errors="replace") as fh:
            for line in fh:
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
                rule = ev.get("rule")
                if isinstance(rule, str) and rule:
                    by_rule[rule] = by_rule.get(rule, 0) + 1
    except OSError:
        pass
    out: dict[str, Any] = {
        "total_turns": turns,
        "unique_sessions": len(sessions),
        "total_tool_checks": tool_checks,
        "by_rule": by_rule,
    }
    out.update(counts)
    out["would_block_ratio"] = round(counts["would_block"] / tool_checks, 4) if tool_checks else 0.0
    return out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    sub = args[0] if args else ""
    if sub == "summary":
        lp = log_path()
        if "--log" in args[1:]:
            idx = args.index("--log")
            if idx + 1 < len(args):
                lp = os.path.expanduser(args[idx + 1])
        print(json.dumps(summarize(lp), indent=2))
        return 0
    if sub == "install-hooks":
        repo_root = Path(__file__).resolve().parents[1]
        targets: list[str] = []
        i = 1
        while i < len(args):
            if args[i] == "--root" and i + 1 < len(args):
                repo_root = Path(args[i + 1]).resolve()
                i += 2
            else:
                targets.append(args[i])
                i += 1
        if not targets:
            print("usage: policy_engine.py install-hooks <pi|claude|agy|all> [--root DIR]", file=sys.stderr)
            return 2
        return install_hooks(targets, repo_root)

    out = "{}" if sub.startswith("pi-") else ""
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
        out = run_adapter(sub, payload)
    except Exception as exc:  # fail open: log unchecked so SessionStart surfaces it
        log_event(harness=sub.split("-")[0] if sub else "unknown", event=sub or "unknown",
                  decision="unchecked", error=str(exc)[:200])
    if out:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
