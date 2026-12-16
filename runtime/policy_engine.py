#!/usr/bin/env python3
"""Unified cross-harness runtime policy engine (Layer 0) for Pi, Claude Code, and Antigravity.

Single portable stdlib-only engine replacing fragmented host-hardcoded hooks:
  - Config: $SKILLS_POLICY_CONFIG or ~/.config/skills/policy.json (default mode: "observe")
  - State:  $SKILLS_POLICY_STATE_DIR or ~/.local/state/skills-policy/<session>.json (atomic)
  - Audit:  $SKILLS_POLICY_LOG or ~/.local/state/skills-policy/events.jsonl
  - Shared shell parser (wrapper/redirect-aware) used by both shell guards and intake hold.

Events handled across Pi, Claude Code, and Antigravity:
  1. SessionStart: repo hook check + untriaged retro latest.md pointer + unchecked error count
                   + atomic pickup of an unclaimed `skills-handoff` checkpoint (1-line pointer)
  2. UserPrompt:   intake-gate state machine (fixes ?+SCOPE_VERB, long info questions, approval+?)
  3. PreToolUse:   VCS --no-verify block, protected guard-file anti-tampering, shell guards +
                   persisted cross-harness sleep window, spawn/invoke_subagent quota guard,
                   and read-only intake hold — every deny includes a concrete Fix: remediation.
  4. PostToolUse:  repeat-failure detector (2nd failure on same target -> 1-line `diagnose` cue)
                   and user-facing artifact tracking for the Stop-hook deliverable sensor.
  5. Stop:         intake AWAITING_GO transition + loose-ends sensor + portable plain-guard +
                   Seed 4 deliverable user-view sensor (observe -> enforce).
  6. PostToolUse + Stop: single-fire high-context sensor (default >=180k tokens) that cues a
                   fresh-session handoff via `skills-handoff create` (observe -> enforce).
"""
from __future__ import annotations

import copy
import fnmatch
import hashlib
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

INTAKE = "INTAKE_READ_ONLY"
AWAITING = "AWAITING_GO"
APPROVED = "APPROVED_EXEC"
TRIVIAL = "BYPASS_TRIVIAL"
STATES = (INTAKE, AWAITING, APPROVED, TRIVIAL)
LOCKED = (INTAKE, AWAITING)

MODES = ("observe", "enforce", "off")
HOOK_MODES = ("inherit", "observe", "enforce", "off")
MID_MODES = ("conservative", "strict")

CUE_INTAKE = (
    "[policy:intake] Read-only intake active: open `frame`, inspect raw files, reaffirm scope, "
    "risks, and open decisions, then stop for the owner's go-ahead before editing or delegating."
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
    "artifact_view_map": {},
    "front_door_routes": {},
    "plan_files": [],
    "retro_report_dir": "",
    "production_models": [],
    "jargon_terms": [],
    "id_patterns": list(DEFAULT_ID_PATTERNS),
    "sleep_budget_s": 30,
    "sleep_window_s": 120,
    "repeat_failure_threshold": 2,
    "high_context_tokens": 180000,
    "handoff": {"default_model": "pro", "max_depth": 3, "archive_old": False},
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
        "high_context": "inherit",
    },
}


# ---------------------------------------------------------------- config, state, audit log

def _env_path(env_key: str, default: str) -> str:
    return os.path.expanduser(os.environ.get(env_key) or default)


def config_path() -> str:
    if os.environ.get("SKILLS_POLICY_CONFIG"):
        return os.path.expanduser(os.environ["SKILLS_POLICY_CONFIG"])
    if os.environ.get("INTAKE_GATE_CONFIG"):
        return os.path.expanduser(os.environ["INTAKE_GATE_CONFIG"])
    return os.path.expanduser("~/.config/skills/policy.json")


def state_dir() -> str:
    if os.environ.get("SKILLS_POLICY_STATE_DIR"):
        return os.path.expanduser(os.environ["SKILLS_POLICY_STATE_DIR"])
    if os.environ.get("INTAKE_GATE_STATE_DIR"):
        return os.path.expanduser(os.environ["INTAKE_GATE_STATE_DIR"])
    return os.path.expanduser("~/.local/state/skills-policy")


def log_path() -> str:
    if os.environ.get("SKILLS_POLICY_LOG"):
        return os.path.expanduser(os.environ["SKILLS_POLICY_LOG"])
    if os.environ.get("INTAKE_GATE_LOG"):
        return os.path.expanduser(os.environ["INTAKE_GATE_LOG"])
    return os.path.expanduser("~/.local/state/skills-policy/events.jsonl")


def load_config(path: str | None = None) -> dict[str, Any]:
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    target = os.path.expanduser(path) if path else config_path()
    try:
        with open(target, encoding="utf-8") as fh:
            raw = json.load(fh)
        if not isinstance(raw, dict):
            return cfg
        if raw.get("mode") in MODES:
            cfg["mode"] = raw["mode"]
        if raw.get("mid_session") in MID_MODES:
            cfg["mid_session"] = raw["mid_session"]
        for key in (
            "protected_paths",
            "protected_guard_files",
            "self_hosts",
            "extra_read_only_cmds",
            "front_door_urls",
            "plan_files",
            "production_models",
            "jargon_terms",
            "id_patterns",
        ):
            if isinstance(raw.get(key), list):
                cfg[key] = raw[key]
        for map_key in ("artifact_view_map", "front_door_routes"):
            if isinstance(raw.get(map_key), dict):
                cfg[map_key] = raw[map_key]
        if isinstance(raw.get("allow_guard_edits"), bool):
            cfg["allow_guard_edits"] = raw["allow_guard_edits"]
        if isinstance(raw.get("retro_report_dir"), str):
            cfg["retro_report_dir"] = raw["retro_report_dir"]
        for num_key in ("sleep_budget_s", "sleep_window_s", "repeat_failure_threshold"):
            val = raw.get(num_key)
            if isinstance(val, (int, float)) and val > 0:
                cfg[num_key] = val
        hct = raw.get("high_context_tokens")
        if isinstance(hct, (int, float)) and not isinstance(hct, bool) and hct > 0:
            cfg["high_context_tokens"] = int(hct)
        if isinstance(raw.get("handoff"), dict):
            ho = dict(cfg["handoff"])
            raw_ho = raw["handoff"]
            if isinstance(raw_ho.get("default_model"), str) and raw_ho["default_model"].strip():
                ho["default_model"] = raw_ho["default_model"]
            md = raw_ho.get("max_depth")
            if isinstance(md, int) and not isinstance(md, bool) and md > 0:
                ho["max_depth"] = md
            if isinstance(raw_ho.get("archive_old"), bool):
                ho["archive_old"] = raw_ho["archive_old"]
            cfg["handoff"] = ho
        if isinstance(raw.get("subagent_quota"), dict):
            sq = dict(cfg["subagent_quota"])
            for k, v in raw["subagent_quota"].items():
                sq[k] = v
            cfg["subagent_quota"] = sq
        if isinstance(raw.get("hooks"), dict):
            hooks = dict(cfg["hooks"])
            for k, v in raw["hooks"].items():
                if v in HOOK_MODES:
                    hooks[k] = v
            cfg["hooks"] = hooks
    except (OSError, ValueError):
        pass
    return cfg


def hook_mode(cfg: dict[str, Any], hook_name: str) -> str:
    global_mode = cfg.get("mode", "observe")
    if global_mode == "off":
        return "off"
    specific = (cfg.get("hooks") or {}).get(hook_name, "inherit")
    if specific == "inherit" or specific not in MODES:
        return global_mode
    return specific


def env_all_bypassed() -> bool:
    return os.environ.get("SKILLS_POLICY_BYPASS") == "1"


def env_intake_bypassed() -> bool:
    return (
        env_all_bypassed()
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
        "plan_files": [],
        "high_context_warned": False,
        "last_context_tokens": 0,
        "cli_only_agreed": False,
    }


def load_state(sid: Any) -> dict[str, Any] | None:
    try:
        with open(state_path(sid), encoding="utf-8") as fh:
            st = json.load(fh)
        if isinstance(st, dict):
            merged = _default_state(sid)
            merged.update(st)
            if merged.get("state") not in (*STATES, None):
                merged["state"] = None
            return merged
    except (OSError, ValueError):
        pass
    return None


def save_state(st: dict[str, Any]) -> None:
    path = state_path(st["session_id"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(st, fh, sort_keys=True)
    os.replace(tmp, path)


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log_event(**fields: Any) -> None:
    try:
        path = log_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        entry = dict(fields)
        entry["ts"] = now_iso()
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")
    except OSError:
        pass


def sha(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8", "replace")).hexdigest()


def format_deny(rule: str, problem: str, fix: str) -> str:
    """Fix-in-error-message contract (Issue #7): every deny states the concrete remediation."""
    return f"policy[{rule}]: {problem} Fix: {fix}"


# ---------------------------------------------------------------- shared shell parser

@dataclass
class ShellRedirect:
    op: str
    target: str


@dataclass
class ShellCmd:
    words: list[str] = field(default_factory=list)
    redirects: list[ShellRedirect] = field(default_factory=list)
    has_subst: bool = False


def parse_shell(src: str) -> list[ShellCmd]:
    """Split a shell command string into simple commands, honouring quotes and redirects."""
    cmds: list[ShellCmd] = []
    cur = ShellCmd()
    word = ""
    has = False
    pending_redirect = ""

    def end_word() -> None:
        nonlocal word, has, pending_redirect
        if not has:
            return
        if pending_redirect:
            cur.redirects.append(ShellRedirect(op=pending_redirect, target=word))
            pending_redirect = ""
        else:
            cur.words.append(word)
        word = ""
        has = False

    def end_cmd() -> None:
        nonlocal cur
        end_word()
        if cur.words or cur.redirects:
            cmds.append(cur)
        cur = ShellCmd()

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
            i = end + 1
            continue
        if c == '"':
            j = i + 1
            buf: list[str] = []
            while j < n and src[j] != '"':
                if src[j] == "\\" and j + 1 < n:
                    j += 1
                elif src[j] == "`" or src.startswith("$(", j):
                    cur.has_subst = True
                buf.append(src[j])
                j += 1
            word += "".join(buf)
            has = True
            i = j + 1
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
            cur.has_subst = True
            end_cmd()
            i += 2
            continue
        if c in ("<", ">") and i + 1 < n and src[i + 1] == "(":
            cur.has_subst = True
            end_cmd()
            i += 2
            continue
        if c == "`":
            cur.has_subst = True
            end_cmd()
            i += 1
            continue
        if c in ";&|\n(){}":
            if c in "{}" and has:
                word += c
                i += 1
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
            if op == ">&" and i + 1 < n and (src[i + 1].isdigit() or src[i + 1] == "-"):
                i += 2
                continue
            pending_redirect = fd + op
            i += 1
            continue
        word += c
        has = True
        i += 1
    end_cmd()
    return cmds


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


def unwrap_cmd(words: list[str]) -> tuple[list[str], str | None]:
    """Strip leading VAR=val, wrappers (even absolute paths), wrapper flags, and timeout duration."""
    w = list(words)
    chdir: str | None = None
    while True:
        if w and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", w[0]):
            w.pop(0)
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
                    m = re.match(r"^--split-string(?:=([\s\S]*))?$", flag) or re.match(r"^-[iv0]*S([\s\S]*)$", flag)
                    if m:
                        text = m.group(1) if m.group(1) else (w.pop(0) if w else "")
                        parsed = parse_shell(text)
                        inner_words = parsed[0].words if parsed else []
                        w = inner_words + w
                        break
                if flag in takes_arg and w:
                    w.pop(0)
            if name == "timeout" and w:
                w.pop(0)
            continue
        if w and w[0] in ("do", "then", "else", "!"):
            w.pop(0)
            continue
        return w, chdir


def inner_scripts(words: list[str]) -> list[str]:
    c, _ = unwrap_cmd(words)
    name = _base(c[0]) if c else ""
    if name in ("bash", "sh", "zsh", "dash"):
        for idx in range(1, len(c)):
            if re.fullmatch(r"-[a-z]*c[a-z]*", c[idx]) and idx + 1 < len(c):
                return [c[idx + 1]]
        return []
    if name == "eval":
        return [" ".join(c[1:])] if len(c) > 1 else []
    if name == "watch":
        return [" ".join(x for x in c[1:] if not x.startswith("-"))]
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
    env_hosts = os.environ.get("SKILLS_SELF_HOSTS") or os.environ.get("GUARD_SELF_HOSTS") or ""
    for h in env_hosts.split(","):
        if h.strip():
            hosts.add(h.strip().lower())
    return hosts


def _host_of(arg: str) -> str:
    h = re.sub(r"^[a-z]+://", "", arg)
    if "@" in h:
        h = h.rsplit("@", 1)[1]
    if h.startswith("[") and "]" in h:
        return h[1:h.index("]")].lower()
    return re.split(r"[:/]", h, 1)[0].lower()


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
    if re.fullmatch(r"python3?|pypy3?", name):
        for i in range(1, len(c) - 1):
            if c[i] == "-c":
                total = sum(float(m.group(1)) for m in re.finditer(r"\bsleep\s*\(\s*(\d*\.?\d+)\s*\)", c[i + 1]))
                if total > 0:
                    return total
    if name in ("node", "bun", "deno"):
        for i in range(1, len(c) - 1):
            if c[i] in ("-e", "--eval"):
                total = sum(
                    float(m.group(1)) / 1000.0
                    for m in re.finditer(r"\bsetTimeout\s*\([^,]+,\s*(\d+)\s*\)", c[i + 1])
                )
                if total > 0:
                    return total
    return -1.0


def command_sleep_seconds(command: str, depth: int = 0) -> float:
    if depth > 4:
        return 0.0
    total = 0.0
    for cmd in parse_shell(command):
        words = cmd.words[1:] if (cmd.words and cmd.words[0] in ("while", "until")) else cmd.words
        c, _ = unwrap_cmd(words)
        t = _sleep_total(c)
        if t > 0:
            total += t
        for script in inner_scripts(cmd.words):
            total += command_sleep_seconds(script, depth + 1)
    return total


def track_session_sleep(
    command: str,
    window: list[dict[str, float]],
    *,
    now_ms: float | None = None,
    budget_s: float = 30.0,
    window_s: float = 120.0,
) -> str | None:
    secs = command_sleep_seconds(command)
    if secs <= 0:
        return None
    now = (time.time() * 1000.0) if now_ms is None else now_ms
    cutoff = now - (window_s * 1000.0)
    window[:] = [e for e in window if float(e.get("ts", 0)) >= cutoff]
    total = sum(float(e.get("secs", 0)) for e in window) + secs
    if total >= budget_s:
        return format_deny(
            "sleep-window",
            f"cumulative foreground sleep {round(total)}s >= {int(budget_s)}s in {int(window_s)}s window.",
            "Run the slow command synchronously with an explicit timeout, use `gh run watch`, or run it in the background instead of polling with sleep.",
        )
    window.append({"ts": now, "secs": secs})
    return None


def _git_sub(c: list[str]) -> tuple[str, list[str], list[str]]:
    """Return (subcommand, rest_args, pre_flags) for a git invocation."""
    if not c or _base(c[0]) != "git":
        return "", [], []
    pre: list[str] = []
    i = 1
    while i < len(c) and c[i].startswith("-"):
        pre.append(c[i])
        if c[i] in ("-C", "-c", "--git-dir", "--work-tree") and i + 1 < len(c):
            pre.append(c[i + 1])
            i += 2
        else:
            i += 1
    sub = c[i] if i < len(c) else ""
    return sub, c[i + 1:], pre


def _check_vcs_bypass(c: list[str]) -> str | None:
    """Issue #7 Layer 0: block --no-verify / -n / hooksPath bypasses on git commits and pushes."""
    sub, rest, pre = _git_sub(c)
    if not sub:
        return None
    for idx, tok in enumerate(pre):
        if tok == "-c" and idx + 1 < len(pre) and re.search(r"core\.hookspath\s*=", pre[idx + 1], re.I):
            return format_deny(
                "vcs-bypass",
                f"attempt to override git core.hooksPath ({pre[idx + 1]}).",
                "Run git without overriding core.hooksPath and resolve the failing hook directly.",
            )
        if tok.startswith("-c") and re.search(r"core\.hookspath\s*=", tok[2:], re.I):
            return format_deny(
                "vcs-bypass",
                f"attempt to override git core.hooksPath ({tok}).",
                "Run git without overriding core.hooksPath and resolve the failing hook directly.",
            )
    if sub in ("commit", "push", "merge", "cherry-pick", "rebase"):
        for tok in rest:
            if tok == "--":
                break
            if tok == "--no-verify":
                return format_deny(
                    "vcs-bypass",
                    f"`git {sub} --no-verify` bypasses repository hooks.",
                    f"Run `git {sub}` without `--no-verify` and fix the underlying hook failure (or add an approved Bypass:/Cuts:/Criterion-Change: trailer if required).",
                )
            if sub == "commit" and tok.startswith("-") and not tok.startswith("--") and "n" in tok[1:]:
                return format_deny(
                    "vcs-bypass",
                    f"`git commit {tok}` bypasses pre-commit and commit-msg hooks (`-n` == `--no-verify`).",
                    "Run `git commit` without `-n` / `--no-verify` and resolve the failing hook check.",
                )
    return None


def _protected_paths(cfg: dict[str, Any]) -> list[str]:
    paths: list[str] = []
    for p in cfg.get("protected_paths") or []:
        if isinstance(p, str) and p.strip():
            paths.append(os.path.normpath(os.path.expanduser(p.strip())).rstrip("/") or "/")
    env_p = os.environ.get("SKILLS_PROTECTED_PATHS") or os.environ.get("GUARD_PROTECTED_PATHS") or ""
    for p in env_p.split(","):
        if p.strip():
            paths.append(os.path.normpath(os.path.expanduser(p.strip())).rstrip("/") or "/")
    return paths


def _resolve_target_path(arg: str, cwd: str) -> str | None:
    if not arg or arg.startswith("-"):
        return None
    expanded = os.path.expanduser(arg)
    p = os.path.normpath(expanded if os.path.isabs(expanded) else os.path.join(cwd, expanded))
    p = re.sub(r"\*.*$", "", p).rstrip("/") or "/"
    try:
        p = os.path.realpath(p)
    except OSError:
        pass
    return p


def _matches_protected_data(arg: str, cwd: str, protected: list[str]) -> str | None:
    if not protected or not arg or arg.startswith("-"):
        return None
    expanded = os.path.expanduser(arg)
    if re.search(r"[$`]", expanded) and not any(pp in expanded for pp in protected):
        return None
    p = _resolve_target_path(arg, cwd)
    if not p:
        return None
    for root in protected:
        if p == root or p.startswith(root + "/"):
            return p
        if root.startswith("/" if p == "/" else p + "/"):
            return p
    return None


def _non_empty_file(path: str) -> bool:
    try:
        st = os.stat(path)
        return os.path.isfile(path) and st.st_size > 0
    except OSError:
        return False


def _check_protected_data_harm(
    c: list[str], redirects: list[ShellRedirect], cwd: str, pipeline: str, protected: list[str]
) -> str | None:
    if not protected:
        return None
    name = _base(c[0]) if c else ""
    args = [a for a in c[1:] if not a.startswith("-")]
    hit: str | None = None
    if name in DELETERS:
        for a in args:
            p = _matches_protected_data(a, cwd, protected)
            if p:
                hit = f"{name} {p}"
                break
    elif name == "find" and any(a in ("-delete", "-exec", "-execdir") for a in c) and any(
        a == "-delete" or _base(a) in DELETERS for a in c
    ):
        for a in args:
            p = _matches_protected_data(a, cwd, protected)
            if p:
                hit = f"find {p} -delete"
                break
    elif name == "xargs" and any(_base(a) in DELETERS for a in c) and any(pp in pipeline for pp in protected):
        hit = "xargs delete on protected path"
    elif name == "mv":
        t_idx = next((i for i, a in enumerate(c) if a == "-t" or a.startswith("--target-directory")), -1)
        t_val = (c[t_idx].split("=", 1)[1] if "=" in c[t_idx] else (c[t_idx + 1] if t_idx + 1 < len(c) else None)) if t_idx >= 0 else None
        sources = [a for a in args if a != t_val] if t_idx >= 0 else args[:-1]
        for a in sources:
            p = _matches_protected_data(a, cwd, protected)
            if p:
                hit = f"mv {p}"
                break
        if not hit:
            dest = t_val if t_idx >= 0 else (args[-1] if args else None)
            p = _matches_protected_data(dest, cwd, protected) if dest else None
            if p and _non_empty_file(p):
                hit = f"mv over {p}"
    elif name == "dd":
        if not any(re.match(r"^oflag=.*append", x) for x in c[1:]):
            for a in c[1:]:
                if a.startswith("of="):
                    p = _matches_protected_data(a[3:], cwd, protected)
                    if p and _non_empty_file(p):
                        hit = f"dd of={p}"
                        break
    elif name == "tee" and not any(a == "--append" or re.match(r"^-[a-z]*a", a) for a in c[1:]):
        for a in args:
            p = _matches_protected_data(a, cwd, protected)
            if p and _non_empty_file(p):
                hit = f"tee {p}"
                break
    elif name in ("cp", "install") and not any(
        a in ("-n", "--no-clobber") or (name == "cp" and re.match(r"^-[a-zA-Z]*n", a)) for a in c[1:]
    ):
        t_idx = next((i for i, a in enumerate(c) if a == "-t" or a.startswith("--target-directory")), -1)
        tdir = (c[t_idx].split("=", 1)[1] if "=" in c[t_idx] else (c[t_idx + 1] if t_idx + 1 < len(c) else None)) if t_idx >= 0 else None
        files = [a for a in args if a != tdir and not a.startswith("--target-directory")]
        dest = tdir if tdir is not None else (files[-1] if files else None)
        sources = files if tdir is not None else files[:-1]
        d = _matches_protected_data(dest, cwd, protected) if dest else None
        if d:
            targets = [d] if _non_empty_file(d) else [os.path.join(d, _base(s.rstrip("/"))) for s in sources if _non_empty_file(os.path.join(d, _base(s.rstrip("/"))))]
            if targets:
                hit = f"{name} over {targets[0]}"
    elif name == "rsync" and any(a.startswith("--delete") or a == "--remove-source-files" for a in c[1:]):
        for a in args:
            p = _matches_protected_data(a, cwd, protected)
            if p:
                hit = f"rsync --delete {p}"
                break

    if not hit:
        for r in redirects:
            if ">" not in r.op or ">>" in r.op:
                continue
            p = _matches_protected_data(r.target, cwd, protected)
            if p and _non_empty_file(p):
                hit = f"'{r.op}' truncates {p}"
                break

    if hit:
        return format_deny(
            "protected-path",
            f"command modifies or deletes protected data path ({hit}).",
            "Write outputs to a new file path or ask the owner for explicit approval naming the exact path.",
        )
    return None


def _normalize_rel_for_guard(path_str: str, cwd: str) -> list[str]:
    """Return candidate repo-relative/path strings to match against protected_guard_files globs."""
    raw = str(path_str or "").strip().replace("\\", "/")
    if not raw:
        return []
    candidates = [raw.lstrip("./")]
    expanded = os.path.expanduser(raw)
    abs_p = os.path.normpath(expanded if os.path.isabs(expanded) else os.path.join(cwd, expanded))
    candidates.append(abs_p.replace("\\", "/"))
    try:
        rel_cwd = os.path.relpath(abs_p, cwd).replace("\\", "/")
        if not rel_cwd.startswith(".."):
            candidates.append(rel_cwd)
    except ValueError:
        pass
    return candidates


def is_protected_guard_file(path_str: str, cwd: str, cfg: dict[str, Any]) -> str | None:
    """Return the matched protected guard pattern if path_str targets a guard/hook/ratchet/judge file."""
    patterns = [str(p).strip() for p in (cfg.get("protected_guard_files") or []) if str(p).strip()]
    if not patterns:
        return None
    candidates = _normalize_rel_for_guard(path_str, cwd)
    for cand in candidates:
        for pat in patterns:
            if fnmatch.fnmatchcase(cand, pat) or cand == pat:
                return pat
            if cand.endswith("/" + pat) or ("*" in pat and fnmatch.fnmatchcase(cand, "*/" + pat)):
                return pat
    return None


def guard_edits_allowed(cfg: dict[str, Any]) -> bool:
    return bool(cfg.get("allow_guard_edits")) or os.environ.get("SKILLS_ALLOW_GUARD_EDIT") == "1"


def check_guard_file_tamper_tool(
    tool_name: str, tool_input: dict[str, Any], cwd: str, cfg: dict[str, Any]
) -> str | None:
    if guard_edits_allowed(cfg):
        return None
    if tool_name in SHELL_TOOLS:
        cmd = str(tool_input.get(SHELL_TOOLS[tool_name], "") or "")
        return check_guard_file_tamper_shell(cmd, cwd, cfg)
    edit_tools = {
        "write_file", "edit_file", "replace_file_content", "multi_replace_file_content",
        "mcp_agy-fast_fast_apply_edits", "Write", "Edit", "MultiEdit", "NotebookEdit",
        "write", "edit",
    }
    if tool_name not in edit_tools:
        return None
    paths: list[str] = []
    for key in ("path", "file_path", "TargetFile", "AbsolutePath", "notebook_path", "filename"):
        val = tool_input.get(key)
        if isinstance(val, str) and val.strip():
            paths.append(val)
    if isinstance(tool_input.get("edits"), list):
        for item in tool_input["edits"]:
            if isinstance(item, dict):
                for key in ("path", "file_path", "TargetFile"):
                    if isinstance(item.get(key), str):
                        paths.append(item[key])
    for p in paths:
        matched = is_protected_guard_file(p, cwd, cfg)
        if matched:
            return format_deny(
                "guard-tamper",
                f"refused edit to protected guard/eval file `{p}` (matches `{matched}`).",
                "Ask the owner for explicit approval, then rerun with `SKILLS_ALLOW_GUARD_EDIT=1` or set `allow_guard_edits: true` in `~/.config/skills/policy.json`.",
            )
    return None


def check_guard_file_tamper_shell(command: str, cwd: str, cfg: dict[str, Any], depth: int = 0) -> str | None:
    if depth > 4 or guard_edits_allowed(cfg):
        return None
    cur_dir = cwd
    write_cmds = DELETERS | {"mv", "cp", "tee", "install", "chmod", "touch", "sed", "perl", "dd"}
    for cmd in parse_shell(command):
        words = cmd.words[1:] if (cmd.words and cmd.words[0] in ("while", "until")) else cmd.words
        c, chdir = unwrap_cmd(words)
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
        for r in cmd.redirects:
            if ">" in r.op:
                matched = is_protected_guard_file(r.target, cmd_dir, cfg)
                if matched:
                    return format_deny(
                        "guard-tamper",
                        f"shell redirect `{r.op}` targets protected guard/eval file `{r.target}` (matches `{matched}`).",
                        "Ask the owner for explicit approval, then rerun with `SKILLS_ALLOW_GUARD_EDIT=1` or set `allow_guard_edits: true` in `~/.config/skills/policy.json`.",
                    )
        name = _base(c[0]) if c else ""
        if name in write_cmds:
            is_sed_inplace = name != "sed" or any(a.startswith(("-i", "--in-place")) for a in c[1:])
            if is_sed_inplace:
                for tok in c[1:]:
                    target = tok[3:] if (name == "dd" and tok.startswith("of=")) else tok
                    if target.startswith("-"):
                        continue
                    matched = is_protected_guard_file(target, cmd_dir, cfg)
                    if matched:
                        return format_deny(
                            "guard-tamper",
                            f"shell command `{name}` targets protected guard/eval file `{target}` (matches `{matched}`).",
                            "Ask the owner for explicit approval, then rerun with `SKILLS_ALLOW_GUARD_EDIT=1` or set `allow_guard_edits: true` in `~/.config/skills/policy.json`.",
                        )
        for script in inner_scripts(cmd.words):
            hit = check_guard_file_tamper_shell(script, cmd_dir, cfg, depth + 1)
            if hit:
                return hit
    return None


def check_shell_guard(
    command: str,
    cwd: str,
    cfg: dict[str, Any],
    *,
    background: bool = False,
    depth: int = 0,
) -> tuple[str | None, str]:
    """Return (deny_reason, rule_id) for shell guard checks, or (None, '')."""
    if depth > 4:
        return None, ""
    self_hosts = _self_hosts(cfg)
    protected = _protected_paths(cfg)
    sleep_budget = float(cfg.get("sleep_budget_s", 30))
    cmds = parse_shell(command)
    cur_dir = cwd
    loop = 0
    for cmd in cmds:
        words = cmd.words
        if words and words[0] in ("while", "until"):
            loop += 1
            words_in = words[1:]
        else:
            words_in = words
        c, chdir = unwrap_cmd(words_in)
        if c and c[0] in ("while", "until"):
            loop += 1
            c, chdir2 = unwrap_cmd(c[1:])
            chdir = chdir2 or chdir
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

        vcs = _check_vcs_bypass(c)
        if vcs:
            return vcs, "vcs-bypass"

        if _ssh_to_self(c, self_hosts):
            return (
                format_deny(
                    "ssh-self",
                    "command connects via ssh/scp/rsync to the current host.",
                    "Run the command directly on this host without ssh/scp/rsync.",
                ),
                "ssh-self",
            )

        if not background:
            t = _sleep_total(c)
            if t >= sleep_budget:
                return (
                    format_deny(
                        "sleep",
                        f"foreground wait >= {int(sleep_budget)}s ({' '.join(c[:4])}).",
                        "Run the slow command synchronously with a timeout, use `gh run watch`, or launch it in the background instead of sleeping.",
                    ),
                    "sleep",
                )
            if t >= 0 and loop > 0:
                return (
                    format_deny(
                        "sleep",
                        "foreground sleep inside a while/until polling loop.",
                        "Use a blocking wait/watch command (`gh run watch`, timeout-bounded command) or background execution instead of a sleep loop.",
                    ),
                    "sleep",
                )

        harm = _check_protected_data_harm(c, cmd.redirects, cmd_dir, command, protected)
        if harm:
            return harm, "protected-path"

        sub, rest, _ = _git_sub(c)
        if sub == "remote" and rest and rest[0] in ("add", "set-url", "remove", "rm", "rename"):
            return (
                format_deny(
                    "git-remote",
                    f"`git remote {rest[0]}` changes a repository remote.",
                    "Ask the owner before changing git remotes; pushing/fetching existing remotes is allowed.",
                ),
                "git-remote",
            )
        if (
            sub == "config"
            and any(re.match(r"^remote\..+\.(url|pushurl)$", a, re.I) for a in rest)
            and "--get" not in c
            and "--get-all" not in c
            and len([a for a in rest if not a.startswith("-")]) > 1
        ):
            return (
                format_deny(
                    "git-remote",
                    "`git config remote.*.url` modifies a repository remote URL.",
                    "Ask the owner before modifying remote URLs, or use `git config --get` for read-only inspection.",
                ),
                "git-remote",
            )
        if sub == "worktree" and rest and rest[0] == "add":
            return (
                format_deny(
                    "git-worktree",
                    "`git worktree add` is disallowed (disk/worktree grant).",
                    "Use `git clone -q --shared <repo> /tmp/<task-dir>` and clean it up in a `try/finally` block.",
                ),
                "git-worktree",
            )

        name = _base(c[0]) if c else ""
        if name in DELETERS:
            for a in c[1:]:
                if not a or a.startswith("-"):
                    continue
                p = os.path.normpath(a if os.path.isabs(a) else os.path.join(cmd_dir, a)).rstrip("/")
                if re.fullmatch(r"/(?:var/)?tmp(?:/(?:\*|\.\*|tmp\.\*))?", p):
                    return (
                        format_deny(
                            "tmp-glob",
                            f"broad wildcard delete in shared temp directory (`{name} {a}`).",
                            "Delete only your own task-specific path (e.g. `rm -rf /tmp/<task-prefix>`).",
                        ),
                        "tmp-glob",
                    )

        for script in inner_scripts(cmd.words):
            inner_deny, inner_rule = check_shell_guard(script, cmd_dir, cfg, background=background, depth=depth + 1)
            if inner_deny:
                return inner_deny, inner_rule

        if name == "ssh":
            non_flags = [a for a in c[1:] if not a.startswith("-")]
            if len(non_flags) > 1:
                remote_deny, remote_rule = check_shell_guard(
                    " ".join(non_flags[1:]), "/", cfg, background=background, depth=depth + 1
                )
                if remote_rule == "ssh-self":
                    return remote_deny, remote_rule

    if not background:
        total_sleep = command_sleep_seconds(command, depth)
        if total_sleep >= sleep_budget:
            return (
                format_deny(
                    "sleep",
                    f"chained foreground sleeps sum to {round(total_sleep)}s >= {int(sleep_budget)}s.",
                    "Run the slow command with an explicit timeout or in the background instead of chaining sleeps.",
                ),
                "sleep",
            )

    return None, ""


# ---------------------------------------------------------------- spawn & invoke_subagent quota guard

NUM_RE = r"~?\$?\d[\d.,]*\s*[kKmM]?"
UNIT_RE = (
    r"(?:%|tokens?|tok|calls?|rounds?|searches|passes|runs?|attempts?|tries|iterations?|"
    r"min(?:ute)?s?|h(?:ou)?rs?|h|spawns?|helpers?|agents?|quer(?:y|ies)|fetch(?:es)?|"
    r"requests?|turns?|cycles?|arms?|variants?|replays?|dollars?|USD)\b"
)
STOP_PATTERNS = [
    re.compile(rf"\bcap(?:s|ped)?\b\s*(?::|at|of|is|to)?\s*(?:none\b|{NUM_RE}\s*(?:[A-Za-z-]+\s+){{0,2}}{UNIT_RE})|--cap-[a-z]+", re.I),
    re.compile(r"\b(?:stop|halt|give up|abort|bail out|kill it)\b[^.\n]{0,60}?(?:\bif\b|\bwhen\b|\bonce\b|\bafter\b|\bat\b\s*\d|\d+\s*%)", re.I),
    re.compile(rf"(?:\bat most|\bno more than|\bmax(?:imum)?(?: of)?|\bup to|≤|<=|\bwithin|\blimit(?:ed)? to|\bbudget(?: of)?)\s*{NUM_RE}\s*(?:[A-Za-z-]+\s+){{0,2}}{UNIT_RE}", re.I),
    re.compile(rf"{NUM_RE}\s*(?:[A-Za-z-]+\s+){{0,2}}{UNIT_RE}\s*(?:max(?:imum)?|total|at most|cap|budget)\b", re.I),
    re.compile(r"\b(?:weekly|quota|usage|limit)\b[^.\n]{0,30}?(?:>=?|≥|\bover|\babove|\bpast|\breach(?:es)?|\bhits?)\s*\d+\s*%", re.I),
    re.compile(r"\bquota\b[^\n]{0,120}?(?:>=?|≥)\s*\d+\s*%", re.I),
    re.compile(r"\b(?:time-?box(?:ed)?|wall[- ]?time|deadline|stop rule|kill (?:if|when|rule|clause))", re.I),
]
NO_ANSWER_PATTERNS = [
    re.compile(r"\bno (?:defensible |clear |good |firm |single |real )?(?:answer|pick|winner|verdict)\b", re.I),
    re.compile(r"\b(?:if|when)\b[^.\n]{0,60}?\b(?:not found|no evidence|nothing (?:is )?found|(?:can(?:'|no)?t|cannot|could not) be (?:found|answered|settled|decided|shown)|unanswerable|is unknown|does not exist)", re.I),
    re.compile(r"\bsay (?:so|that)\b[^.\n]{0,20}\band stop\b", re.I),
    re.compile(r"\breport (?:it |that )?(?:as )?(?:unknown|open|unsettled|unanswered)\b", re.I),
]
NON_REPO_JUSTIFICATION = re.compile(r"\b(?:non[- ]repo|browser[- ]only|ui[- ]only|personal shopping|no repo)\b", re.I)


def brief_stop(text: str) -> str | None:
    cleaned = re.sub(r"[^.\n]*\blimit\s+(?:hits|is hit|is reached|stops you)[^.\n]*", "", text or "", flags=re.I)
    for rx in (*STOP_PATTERNS, *NO_ANSWER_PATTERNS):
        m = rx.search(cleaned)
        if m:
            return m.group(0)
    return None


def _worker_dispatch_available(cfg: dict[str, Any]) -> bool:
    sq = cfg.get("subagent_quota") or {}
    if not sq.get("check_worker_dispatch_available", True):
        return True
    if os.environ.get("SKILLS_WORKER_DISPATCH_AVAILABLE") == "1":
        return True
    if os.environ.get("SKILLS_WORKER_DISPATCH_AVAILABLE") == "0":
        return False
    cli = str(sq.get("preferred_cli") or "worker-dispatch")
    if shutil.which(cli):
        return True
    local = Path.home() / ".local" / "bin" / cli
    return local.is_file() and os.access(local, os.X_OK)


def check_subagent_and_spawn(tool_name: str, tool_input: dict[str, Any], cfg: dict[str, Any]) -> tuple[str | None, str]:
    """Check Antigravity invoke_subagent quota guard and spawn/Agent spend caps."""
    if tool_name == "invoke_subagent":
        sq = cfg.get("subagent_quota") or {}
        allowed_low = [str(m).lower() for m in (sq.get("allowed_low_cost_models") or [])]
        model = str(tool_input.get("Model") or tool_input.get("model") or "").strip().lower()
        task_text = str(
            tool_input.get("Task")
            or tool_input.get("task")
            or tool_input.get("Prompt")
            or tool_input.get("prompt")
            or tool_input.get("Instruction")
            or ""
        )
        non_repo = bool(tool_input.get("non_repo")) or bool(NON_REPO_JUSTIFICATION.search(task_text))
        is_low_cost = bool(model) and any(tok in model for tok in allowed_low)
        if _worker_dispatch_available(cfg) and not is_low_cost and not non_repo:
            model_desc = repr(model) if model else "default/inherited"
            return (
                format_deny(
                    "subagent-quota",
                    f"`invoke_subagent` with model {model_desc} burns primary Antigravity quota while `worker-dispatch` is available.",
                    "Dispatch repo scouting/implementation/review via `worker-dispatch run --role research|grunt|engineer|review|fix` (after `worker-dispatch plan`), or pass an explicit low-cost model (`flash`/`flash_lite`) with non-repo justification.",
                ),
                "subagent-quota",
            )
        if task_text and brief_stop(task_text) is None:
            return (
                format_deny(
                    "spawn-cap",
                    "`invoke_subagent` task omits a spend cap or no-answer exit.",
                    "Add an explicit spend cap (e.g. `Cap: 20 tool calls` or `Cap: none (lookup)`) and a no-answer exit to the task brief.",
                ),
                "spawn-cap",
            )
        return None, ""

    if tool_name == "spawn" and isinstance(tool_input.get("tasks"), list):
        bare: list[str] = []
        for idx, item in enumerate(tool_input["tasks"]):
            if not isinstance(item, dict):
                continue
            if brief_stop(str(item.get("task") or "")) is None:
                bare.append(str(item.get("title") or f"task {idx + 1}"))
        if bare:
            names = ", ".join(json.dumps(b) for b in bare)
            return (
                format_deny(
                    "spawn-cap",
                    f"spawn brief names no stop on spend and no no-answer exit (missing in: {names}).",
                    "Add a spend cap (e.g. `Cap: 3 rounds` / `Cap: 20 calls` / `Cap: none (lookup)`) and a no-answer exit to each task.",
                ),
                "spawn-cap",
            )

    if tool_name in ("Agent", "Task", "Subagent"):
        prompt = str(tool_input.get("prompt") or tool_input.get("task") or "")
        if prompt and brief_stop(prompt) is None:
            return (
                format_deny(
                    "spawn-cap",
                    f"{tool_name} brief names no spend cap and no no-answer exit.",
                    "Include an explicit spend cap (e.g. `Cap: 20 calls` or `Cap: none (lookup)`) and a no-answer exit in the prompt.",
                ),
                "spawn-cap",
            )
    return None, ""


# ---------------------------------------------------------------- intake turn & tool classifier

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
    r"\b(fix|rename|change|update|replace|bump|set|correct|remove|delete|add)\b", re.I
)
SPECIFIC_TARGET = re.compile(
    r"`[^`]+`|\b\w+\.[A-Za-z]\w{0,4}\b|\b\w+\(\)|\b[a-z]+_\w+|\b[a-z]+[A-Z]\w*"
    r"|(?i:\btypo\b|\bone[- ]line\b|\b1[- ]line\b|\boff[- ]by[- ]one\b)"
)
TASK_VERB = re.compile(
    r"\b(build|implement|design|refactor|migrate|create|research|audit|deliverable|plan)\w*", re.I
)
CONTINUATION = re.compile(r"^(also|now|next|continue|fix that|update that|add tests)\b", re.I)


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
    if len(low.split()) > 28:
        return False
    if not APPROVAL_PREFIX.match(low):
        return False
    # Allow an explicit approval with a trailing clarifying question (e.g. "go ahead — should we also update docs?"),
    # while rejecting bare questioning of the approval itself.
    if "?" in low:
        head = re.split(r"[—–\-\n.;:!?]", low, maxsplit=1)[0].strip()
        if not head or len(head.split()) < 1:
            return False
        return bool(APPROVAL_PREFIX.match(head))
    return True


def is_trivial(prompt: str) -> bool:
    p = prompt.strip()
    n = len(p.split())
    has_scope = bool(SCOPE_VERB.search(p))
    # Bug fix (#3): SCOPE_VERB must run BEFORE the `?` shortcut so
    # "Can you refactor auth and migrate the database?" stays INTAKE_READ_ONLY.
    if p.endswith("?"):
        if has_scope:
            return False
        if n <= 20 and not MUTATE_VERB.search(p):
            return True
        if n <= 20 and TINY_EDIT_VERB.search(p) and SPECIFIC_TARGET.search(p):
            return True
        # Pure informational questions >20 words should not lock read-only intake.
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
    big = len(p.split()) >= 25 or len(_clauses(p)) >= 2
    return big and bool(TASK_VERB.search(p))


def classify_turn(prompt: str | None, prev_state: str | None, mid_session: str = "conservative") -> tuple[str, str]:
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

READ_ONLY_CMDS = {
    "ls", "cat", "head", "tail", "wc", "grep", "rg", "df", "free", "ps", "pgrep", "which",
    "command", "uname", "pwd", "stat", "file", "readlink", "realpath", "sha256sum", "du", "date",
    "echo", "printf", "true", "cd", "uniq", "cut", "tr", "jq", "diff", "tree", "basename",
    "dirname", "nl", "type", "whoami", "id", "hostname", "uptime", "md5sum", "less", "column",
}
GIT_READ = {
    "status", "log", "diff", "show", "branch", "rev-parse", "ls-files", "remote", "blame",
    "grep", "ls-tree", "cat-file", "describe", "shortlog",
}
FIND_WRITE = {"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0", "-fprintf", "-fls"}
CURL_WRITE_METHODS = {"POST", "PUT", "DELETE", "PATCH"}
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


def _extra_read_only_match(head: str, args: list[str], extra_cmds: list[Any]) -> bool:
    full = [head, *args]
    for entry in extra_cmds:
        if isinstance(entry, str):
            prefix = shlex.split(entry)
        elif isinstance(entry, list):
            prefix = [str(x) for x in entry]
        else:
            continue
        if prefix and len(full) >= len(prefix) and full[:len(prefix)] == prefix:
            return True
    return False


def _cmd_words_read_only(words: list[str], extra_cmds: list[Any]) -> tuple[bool, str]:
    c, _ = unwrap_cmd(words)
    if not c:
        return True, "assignment"
    head = _base(c[0])
    args = c[1:]
    if head == "xargs":
        rest = [w for w in args if not w.startswith("-")]
        if not rest:
            return False, "xargs"
        return _cmd_words_read_only(rest, extra_cmds)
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
        return (not bad), ("find " + bad[0] if bad else "find")
    if head == "git":
        sub, rest, _ = _git_sub(c)
        if sub not in GIT_READ:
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
    if _extra_read_only_match(head, args, extra_cmds):
        return True, f"configured read-only {head}"
    if head in READ_ONLY_CMDS:
        return True, head
    return False, f"unknown command {head}"


def classify_shell(cmd: Any, extra_cmds: list[Any] | None = None) -> tuple[str, str]:
    if not isinstance(cmd, str) or not cmd.strip():
        return "read_only", "empty command"
    parsed = parse_shell(cmd)
    for sc in parsed:
        if sc.has_subst:
            return "mutating", "command substitution"
        for r in sc.redirects:
            if ">" in r.op and r.target != "/dev/null":
                return "mutating", "output redirection"
        if not sc.words:
            continue
        ok, why = _cmd_words_read_only(sc.words, extra_cmds or [])
        if not ok:
            return "mutating", why
        for script in inner_scripts(sc.words):
            kind, inner_why = classify_shell(script, extra_cmds)
            if kind == "mutating":
                return kind, inner_why
    return "read_only", "read-only shell"


CODEMODE_CALL = re.compile(r"\btools\s*(?:\.\s*(\w+)|\[)")
CODEMODE_BASH = re.compile(r"\btools\s*\.\s*bash\s*\(\s*\{[^}]*?\bcommand\s*:\s*(\"|'|`)((?:\\.|(?!\1).)*)\1", re.S)
CODEMODE_READ = {"read", "grep", "find", "ls", "web_search", "fetch_content"}


def _strip_js_strings_and_comments(code: str) -> str:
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


def classify_codemode(code: Any, extra_cmds: list[Any] | None = None) -> tuple[str, str]:
    text = code if isinstance(code, str) else ""
    bash_cmds = [(q, c) for q, c in CODEMODE_BASH.findall(text)]
    stripped = _strip_js_strings_and_comments(text)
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


def classify_tool(harness: str, tool_name: Any, tool_input: Any, cfg: dict[str, Any]) -> tuple[str, str]:
    inp = tool_input if isinstance(tool_input, dict) else {}
    name = str(tool_name or "")
    extra_cmds = cfg.get("extra_read_only_cmds") or []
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


# ---------------------------------------------------------------- Stop sensors (loose-ends, plain-guard, deliverable UX)

FENCE_RE = re.compile(r"```.*?```", re.S)
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
URL_RE = re.compile(r"https?://\S+")
CODE_PATH_RE = re.compile(r"`[^`]*(?:/|\.(?:py|md|json|jsonl|ts|js|sh|html|tsv|yaml|yml))[^`]*`")
USER_ARTIFACT_RE = re.compile(
    r"(?:^|/)(?:[^/\s]+\.html|manuscript[^/\s]*\.md|report[^/\s]*\.md|design[^/\s]*\.md|[^/\s]+\.pdf)$",
    re.I,
)
RAW_DELIVERABLE_REPLY_RE = re.compile(
    r"(?:(?:^|[\s`(])(?:/(?:mnt|home|tmp|var|data)/[^\s`'\")]+|runs/[^\s`'\")]+|reports?/[^\s`'\")]+)"
    r"|\b(?:manuscript[\w.-]*\.md|report[\w.-]*\.md|design[\w.-]*\.md|[\w.-]+\.html)\b)",
    re.I,
)
CLICKABLE_LINK_RE = re.compile(r"https?://[^\s<>)\]]+|file://[^\s<>)\]]+", re.I)
NEGATED_CLI_ONLY_RE = re.compile(
    r"\b(?:not|don'?t|do not|never|avoid|no|instead of|rather than)\s+"
    r"(?:deliver\s+|be\s+|use\s+|give\s+me\s+|make\s+it\s+|go\s+)?(?:a\s+)?"
    r"(?:cli[- ]only|terminal[- ]only|headless[- ]only|local file only|raw path only)\b",
    re.I,
)
REQUESTER_CLI_ONLY_RE = re.compile(
    r"\b(?:cli[- ]only|terminal[- ]only|headless[- ]only|no web view|skip(?: the)? web view|"
    r"don'?t need (?:a )?(?:web )?view|without (?:a )?(?:web )?view|local file only|raw path only)\b",
    re.I,
)
REQUESTER_WEB_VIEW_RE = re.compile(
    r"(?<!no )(?<!skip )(?<!without )(?<!skip the )\b(?:web view|openable view|browser view|clickable (?:link|url)|served view|viewer link)\b",
    re.I,
)
ARTIFACT_QUERY_KEYS = frozenset({
    "file", "path", "doc", "document", "artifact", "report", "item", "name", "view", "target",
})
FILE_EXT_RE = re.compile(r"\.([a-z][a-z0-9]{0,7})$", re.I)
WILDCARD_RE = re.compile(r"[*?\[]")


def _requester_agreed_cli_only(prompt: str | None) -> bool:
    text = (prompt or "").strip()
    if not text:
        return False
    cleaned = NEGATED_CLI_ONLY_RE.sub(" ", text)
    if not REQUESTER_CLI_ONLY_RE.search(cleaned):
        return False
    no_web_stripped = re.sub(
        r"\b(?:no|skip(?: the)?|without|don'?t need(?: a)?)\s+(?:web\s+)?view\b",
        " ",
        cleaned,
        flags=re.I,
    )
    if REQUESTER_WEB_VIEW_RE.search(no_web_stripped):
        return False
    return True


def _requester_asked_web_view(prompt: str | None) -> bool:
    text = (prompt or "").strip()
    if not text:
        return False
    return bool(REQUESTER_WEB_VIEW_RE.search(text)) and not _requester_agreed_cli_only(text)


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


def check_plain_language(text: str, cfg: dict[str, Any]) -> list[dict[str, str]]:
    prose = _strip_non_prose(text or "")
    lines = prose.splitlines()
    findings: list[dict[str, str]] = []
    seen: set[str] = set()

    for spec in cfg.get("jargon_terms") or []:
        if not isinstance(spec, dict) or not spec.get("pattern"):
            continue
        try:
            rx = re.compile(spec["pattern"])
        except re.error:
            continue
        label = str(spec.get("label") or spec["pattern"])
        plain = str(spec.get("plain") or "plain English explanation")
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
        try:
            rx = re.compile(spec["pattern"])
        except re.error:
            continue
        label = str(spec.get("label") or "internal ID")
        for line in lines:
            m = rx.search(line)
            if m and label not in seen:
                seen.add(label)
                findings.append({
                    "kind": "internal_id",
                    "label": f"{label} ({m.group(0)})",
                    "plain": "plain description of the item",
                })
                break
    return findings


def _view_slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _artifact_names(path: str) -> tuple[str, str]:
    base = os.path.basename(path.rstrip("/")).lower()
    stem = base.rsplit(".", 1)[0] if "." in base else base
    return base, _view_slug(stem)


def _norm_artifact(path: str) -> str:
    return path.strip().replace("\\", "/").lstrip("./").rstrip("/")


def _artifact_matches_key(artifact: str, key: str, *, allow_basename: bool = True) -> bool:
    a, k = _norm_artifact(artifact), _norm_artifact(str(key))
    if not k:
        return False
    if a == k or a.endswith("/" + k.lstrip("/")) or k.endswith("/" + a.lstrip("/")):
        return True
    if allow_basename and "/" not in k and os.path.basename(a).lower() == os.path.basename(k).lower():
        return True
    if fnmatch.fnmatch(a, k):
        return True
    return allow_basename and "/" not in k and fnmatch.fnmatch(os.path.basename(a), k)


def _route_matches_url(route: str, link: str) -> bool:
    """Match an explicit route or URL against a link at URL path boundaries (never /v/42 -> /v/420)."""
    from urllib.parse import urlsplit

    r = str(route or "").strip().rstrip("/")
    lk = str(link or "").strip().rstrip("/")
    if not r or not lk:
        return False
    if re.match(r"^(?:https?|file)://", r, re.I):
        if lk == r:
            return True
        return lk.startswith(r) and lk[len(r)] in ("/", "?", "#")
    path = urlsplit(lk).path.rstrip("/")
    r_path = "/" + r.lstrip("/")
    if path == r_path:
        return True
    return path.startswith(r_path + "/")


def _ext_of(name: str) -> str:
    m = FILE_EXT_RE.search(name)
    return m.group(1).lower() if m else ""


def _ext_compatible(piece_ext: str, artifact_ext: str) -> bool:
    if not piece_ext:
        return True
    if piece_ext == artifact_ext:
        return True
    return artifact_ext == "md" and piece_ext in ("html", "htm")


def _url_binds_artifact(url: str, artifact: str, ambiguous_basenames: set[str]) -> bool:
    """True when a URL itself (path/query/fragment) specifically identifies this artifact (local evidence only)."""
    from urllib.parse import unquote, urlsplit

    norm_art = _norm_artifact(artifact)
    base, slug = _artifact_names(norm_art)
    if not slug:
        return False
    a_ext = _ext_of(base)
    ambiguous = base in ambiguous_basenames
    has_dir = "/" in norm_art
    parent_tail = norm_art.lower()
    parent_stem = parent_tail.rsplit(".", 1)[0] if "." in parent_tail else parent_tail

    if url.lower().startswith("file://"):
        local = unquote(url[7:]).replace("\\", "/").rstrip("/")
        if local == artifact.rstrip("/") or local.lower() == parent_tail or local.lower().endswith("/" + parent_tail):
            return True
        if not has_dir and not ambiguous and os.path.basename(local).lower() == base:
            return True
        return False

    parts = urlsplit(url)
    path_segs = [unquote(seg) for seg in parts.path.split("/") if seg]
    query_vals = [
        unquote(kv.split("=", 1)[1])
        for kv in (parts.query or "").split("&")
        if "=" in kv and kv.split("=", 1)[0].strip().lower() in ARTIFACT_QUERY_KEYS and kv.split("=", 1)[1]
    ]
    frag = [unquote(parts.fragment)] if parts.fragment else []
    pieces = path_segs + query_vals + frag
    if not pieces:
        # Bare homepage (e.g. https://example.org/) never binds a specific artifact without explicit view_map.
        return False

    # If the URL path ends in a concrete file of an incompatible type (e.g. src/q4.py for reports/q4.html), reject.
    if path_segs:
        tail_ext = _ext_of(os.path.basename(path_segs[-1]).lower())
        if tail_ext and not _ext_compatible(tail_ext, a_ext):
            return False

    joined_path = "/".join(seg.lower() for seg in path_segs)
    if ambiguous and has_dir:
        joined_ext = _ext_of(os.path.basename(path_segs[-1]).lower()) if path_segs else ""
        joined_stem = joined_path.rsplit(".", 1)[0] if joined_ext else joined_path
        if joined_path == parent_tail or joined_path.endswith("/" + parent_tail):
            return True
        if _ext_compatible(joined_ext, a_ext) and (
            joined_stem == parent_stem or joined_stem.endswith("/" + parent_stem)
        ):
            return True
        return False

    for piece in pieces:
        p_base = os.path.basename(piece).lower()
        p_ext = _ext_of(p_base)
        if not _ext_compatible(p_ext, a_ext):
            continue
        p_stem = p_base.rsplit(".", 1)[0] if p_ext else p_base
        if p_base == base or (not p_ext and _view_slug(p_stem) == slug) or (
            a_ext == "md" and p_ext in ("html", "htm") and _view_slug(p_stem) == slug
        ):
            return True
    return False


MD_URL_LINK_RE = re.compile(r"\[([^\]]+)\]\(((?:https?|file)://[^)\s]+)\)", re.I)
VIEW_MAP_KEYS = ("artifact_view_map", "front_door_routes")
DELIVERABLE_EXT_RE = re.compile(r"\.(?:html|md|csv|tsv|pdf|png|svg)$", re.I)
ROUTE_TEMPLATE_RE = re.compile(r"\{(?:name|base|stem|slug|path)\}")


def _expand_route_template(route: str, artifact: str) -> str:
    norm_art = _norm_artifact(artifact)
    base, slug = _artifact_names(norm_art)
    stem = base.rsplit(".", 1)[0] if "." in base else base
    return (
        str(route)
        .replace("{path}", norm_art)
        .replace("{name}", base)
        .replace("{base}", base)
        .replace("{stem}", stem)
        .replace("{slug}", slug)
    )


def _view_map_matches(
    artifact: str, links: list[str], cfg: dict[str, Any], ambiguous_basenames: set[str]
) -> tuple[bool, list[str]]:
    """Return (explicit_exact_bound, candidate_urls_requiring_1to1_assignment).

    An exact (non-wildcard) mapping entry binds this specific artifact directly to its mapped URL.
    A wildcard pattern (e.g. '*.pdf') is only a viewer-family rule: it binds only when the route
    expands a per-artifact template ({stem}/{name}/{slug}/{path}) or the URL itself identifies
    this specific artifact, and still requires distinct 1-to-1 URL assignment per deliverable.
    """
    base, _ = _artifact_names(artifact)
    allow_base = base not in ambiguous_basenames
    candidates: list[str] = []
    for key in VIEW_MAP_KEYS:
        mapping = cfg.get(key) or {}
        if not isinstance(mapping, dict):
            continue
        for pattern, routes in mapping.items():
            pat = str(pattern)
            if not _artifact_matches_key(artifact, pat, allow_basename=allow_base):
                continue
            is_wildcard = bool(WILDCARD_RE.search(pat))
            for route in routes if isinstance(routes, list) else [routes]:
                r_str = str(route or "")
                if not is_wildcard:
                    if any(_route_matches_url(r_str, link) for link in links):
                        return True, []
                elif ROUTE_TEMPLATE_RE.search(r_str):
                    expanded = _expand_route_template(r_str, artifact)
                    for link in links:
                        if _route_matches_url(expanded, link) and link not in candidates:
                            candidates.append(link)
                else:
                    for link in links:
                        if (
                            _route_matches_url(r_str, link)
                            and _url_binds_artifact(link, artifact, ambiguous_basenames)
                            and link not in candidates
                        ):
                            candidates.append(link)
    return False, candidates


def _max_bipartite_matched(adj: dict[int, list[str]]) -> set[int]:
    """Return subset of deliverable indices that can each be assigned a distinct URL (1-to-1)."""
    url_owner: dict[str, int] = {}

    def _augment(node: int, seen: set[str]) -> bool:
        for url in adj.get(node, ()):
            if url in seen:
                continue
            seen.add(url)
            prev = url_owner.get(url)
            if prev is None or _augment(prev, seen):
                url_owner[url] = node
                return True
        return False

    for node in sorted(adj):
        _augment(node, set())
    return set(url_owner.values())


def check_deliverable_ux(
    reply: str,
    written_artifacts: list[str],
    cfg: dict[str, Any],
    *,
    cli_only_agreed: bool = False,
    requester_prompt: str | None = None,
) -> dict[str, Any] | None:
    """Seed 4 deliverable user-view sensor: every user-facing deliverable needs its own openable view.

    A deliverable is bound when a file:// link points at it, a non-homepage http(s) link's URL itself
    identifies it with compatible type, or `artifact_view_map` / `front_door_routes` binds it specifically
    (exact artifact key, or wildcard template/artifact-identifying URL with 1-to-1 URL assignment).
    Links inside fenced code blocks, bare homepages, cross-extension source links, viewer-family wildcards
    without artifact evidence, or agent-only "no web view" text bind nothing. CLI-only clears only on
    recorded requester agreement. Local evidence only; nothing is fetched.
    """
    text = (reply or "").strip()
    if not text:
        return None
    if cli_only_agreed or cfg.get("cli_only_agreed") is True or _requester_agreed_cli_only(requester_prompt):
        return None
    front_doors = [str(u).strip() for u in (cfg.get("front_door_urls") or []) if str(u).strip()]
    unFenced = FENCE_RE.sub(" ", text)
    labelled = [(m.group(2), m.group(1)) for m in MD_URL_LINK_RE.finditer(unFenced)]
    labelled_urls = {u for u, _ in labelled}
    links = labelled + [
        (u.rstrip(".,;:"), "") for u in CLICKABLE_LINK_RE.findall(unFenced) if u.rstrip(".,;:") not in labelled_urls
    ]
    prose = CLICKABLE_LINK_RE.sub(" ", MD_URL_LINK_RE.sub(r"\1", unFenced))
    matched_artifacts = [a for a in written_artifacts if USER_ARTIFACT_RE.search(a)]
    raw_matches = [m.group(0).strip("`() ").rstrip(".,;:") for m in RAW_DELIVERABLE_REPLY_RE.finditer(prose)]
    # Ignore pure source-code mentions unless an actual user-facing deliverable or local run/report path was handed off.
    raw_hits = [
        r for r in raw_matches
        if USER_ARTIFACT_RE.search(r)
        or r.startswith(("runs/", "report/", "reports/"))
        or (r.startswith(("/home/", "/tmp/", "/mnt/", "/data/")) and DELIVERABLE_EXT_RE.search(r))
    ]
    raw_items: list[str] = []
    seen_paths: set[str] = set()
    for item in matched_artifacts + raw_hits:
        norm = _norm_artifact(item).lower()
        if norm and norm not in seen_paths:
            seen_paths.add(norm)
            raw_items.append(item)
    qualified_by_base: dict[str, list[str]] = {}
    for item in raw_items:
        if "/" in _norm_artifact(item):
            b = os.path.basename(_norm_artifact(item)).lower()
            qualified_by_base.setdefault(b, []).append(item)
    deliverables: list[str] = []
    for item in raw_items:
        norm = _norm_artifact(item)
        if "/" not in norm and len(qualified_by_base.get(norm.lower(), [])) == 1:
            continue
        deliverables.append(item)
    if not deliverables:
        return None
    base_counts: dict[str, int] = {}
    for d in deliverables:
        b = os.path.basename(_norm_artifact(d)).lower()
        base_counts[b] = base_counts.get(b, 0) + 1
    ambiguous_basenames = {b for b, c in base_counts.items() if c > 1}
    link_urls = list(dict.fromkeys(u for u, _ in links))

    exact_bound: set[int] = set()
    adj: dict[int, list[str]] = {}
    for idx, d in enumerate(deliverables):
        is_exact, mapped_urls = _view_map_matches(d, link_urls, cfg, ambiguous_basenames)
        if is_exact:
            exact_bound.add(idx)
            continue
        direct_urls = [u for u in link_urls if _url_binds_artifact(u, d, ambiguous_basenames)]
        cands = list(dict.fromkeys(direct_urls + mapped_urls))
        if cands:
            adj[idx] = cands

    matched_1to1 = _max_bipartite_matched(adj)
    unbound = [d for idx, d in enumerate(deliverables) if idx not in exact_bound and idx not in matched_1to1]
    if not unbound:
        return None
    evidence = unbound[:5]
    where = f"a link under {front_doors[0]}" if front_doors else "a clickable URL (or served viewer link)"
    return {
        "evidence": evidence,
        "fix": (
            f"Include {where} that opens {', '.join(evidence)} itself (file:// path, route naming it, or an "
            "artifact_view_map entry); a bare homepage or unrelated link does not count."
        ),
    }


_LOOSE_ENDS_PATH = Path(__file__).resolve().parent.parent / "tools" / "maintain" / "loose_ends.py"
_LOOSE_ENDS_MOD: Any = None


def _loose_ends_module() -> Any:
    """Load the canonical collector (tools/maintain/loose_ends.py) shared with the CLI."""
    global _LOOSE_ENDS_MOD
    if _LOOSE_ENDS_MOD is None:
        import importlib.util

        spec = importlib.util.spec_from_file_location("skills_loose_ends", _LOOSE_ENDS_PATH)
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load {_LOOSE_ENDS_PATH}")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        _LOOSE_ENDS_MOD = mod
    return _LOOSE_ENDS_MOD


PLAN_FILE_RE = re.compile(r"(?:^|/)[^/\s]*(?:plan|handoff|todo|tasks|checklist)[^/\s]*\.md$", re.I)


def check_loose_ends(
    cwd: str | None,
    plan_files: list[str] | None = None,
    *,
    session_paths: list[str] | None = None,
    now: Any = None,
) -> list[str]:
    """Stop-side loose-ends check via the shared collector; unavailable collector is reported, never clean."""
    try:
        mod = _loose_ends_module()
    except (ImportError, OSError, SyntaxError) as exc:
        return [f"[UNKNOWN] loose-ends collector unavailable at {_LOOSE_ENDS_PATH} ({exc.__class__.__name__})"]
    root = cwd if cwd and os.path.isdir(cwd) else None
    data = mod.scan_loose_ends(root, plan_files=plan_files, session_paths=session_paths, now=now)
    return mod.format_findings(data, limit=8, plan_files=plan_files)


def _latest_reply_from_transcript(transcript_path: str) -> str:
    p = Path(transcript_path)
    if not p.is_file():
        return ""
    full_p = p.with_name("transcript_full.jsonl")
    target_idx: int | None = None
    content = ""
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


# ---------------------------------------------------------------- high-context sensor

TRANSCRIPT_TAIL_BYTES = 131072
NON_CONTEXT_ROW_TYPES = ("usage", "compaction", "branch_summary")


def _pos_num(val: Any) -> int:
    if isinstance(val, (int, float)) and not isinstance(val, bool) and val > 0:
        return int(val)
    return 0


def _usage_tokens(row: dict[str, Any]) -> int:
    """Prompt/context tokens from one transcript row (Antigravity, Claude Code, Pi/generic)."""
    message = row.get("message") if isinstance(row.get("message"), dict) else {}
    candidates: list[dict[str, Any]] = [row]
    for holder in (row, message):
        for key in ("usage", "plannerResponse", "metadata"):
            sub = holder.get(key)
            if isinstance(sub, dict):
                candidates.append(sub)
                if isinstance(sub.get("usage"), dict):
                    candidates.append(sub["usage"])
    for d in candidates:
        # Snake-case usage (Claude Code and Antigravity)
        snake_in = _pos_num(d.get("input_tokens"))
        snake_cache = _pos_num(d.get("cache_creation_input_tokens")) + (
            _pos_num(d.get("cache_read_input_tokens")) or _pos_num(d.get("cache_read_tokens"))
        )
        if snake_in or snake_cache:
            return snake_in + snake_cache
        # Camel-case usage (Antigravity)
        camel_in = _pos_num(d.get("inputTokens"))
        camel_cache = _pos_num(d.get("cacheCreationInputTokens")) + (
            _pos_num(d.get("cacheReadInputTokens")) or _pos_num(d.get("cacheReadTokens"))
        )
        if camel_in or camel_cache:
            return camel_in + camel_cache
        # Pi / generic: input + cacheRead + cacheWrite, else totalTokens
        pi = _pos_num(d.get("input")) + _pos_num(d.get("cacheRead")) + _pos_num(d.get("cacheWrite"))
        if pi:
            return pi
        total = _pos_num(d.get("totalTokens"))
        if total:
            return total
    return 0


def _transcript_tail_tokens(path: str) -> int:
    try:
        p = Path(path)
        if not p.is_file():
            return 0
        size = p.stat().st_size
    except (OSError, ValueError, TypeError):
        return 0
    if size <= 0:
        return 0
    max_window = min(size, TRANSCRIPT_TAIL_BYTES * 32)
    window = min(size, TRANSCRIPT_TAIL_BYTES)
    while True:
        offset = max(0, size - window)
        try:
            with open(p, "rb") as fh:
                if offset > 0:
                    fh.seek(offset)
                data = fh.read(window)
        except (OSError, ValueError, TypeError):
            return 0
        raw_lines = data.decode("utf-8", errors="replace").splitlines()
        if offset > 0 and raw_lines:
            raw_lines = raw_lines[1:]
        non_empty = [ln for ln in raw_lines if ln.strip()]
        if non_empty:
            for line in reversed(non_empty):
                try:
                    obj = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(obj, dict) or obj.get("type") in NON_CONTEXT_ROW_TYPES:
                    continue
                tokens = _usage_tokens(obj)
                if tokens > 0:
                    return tokens
        if offset == 0 or window >= max_window:
            return 0
        window = min(max_window, window * 4)


def _claim_high_context_fire(sid: Any) -> bool:
    """Atomically claim the single-fire high-context lock for a session across concurrent hooks."""
    marker = os.path.join(state_dir(), safe_session_id(sid) + ".high_context_warned")
    try:
        os.makedirs(os.path.dirname(marker), exist_ok=True)
        fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        return True
    except FileExistsError:
        return False
    except OSError:
        return True


def extract_context_tokens(harness: str, payload: dict[str, Any]) -> int:
    """Latest prompt/context token count from a hook payload; 0 when unknown (never raises)."""
    if not isinstance(payload, dict):
        return 0
    for key in ("context_tokens", "contextTokens"):
        direct = _pos_num(payload.get(key))
        if direct:
            return direct
    for key in ("transcriptPath", "transcript_path"):
        path = payload.get(key)
        if isinstance(path, str) and path.strip():
            tokens = _transcript_tail_tokens(os.path.expanduser(path))
            if tokens:
                return tokens
    return 0


def check_high_context(
    harness: str, st: dict[str, Any], payload: dict[str, Any], cfg: dict[str, Any]
) -> tuple[str, int, bool]:
    """Single-fire sensor: returns (cue, tokens, fired). Cue is non-empty only in enforce mode."""
    hc_mode = hook_mode(cfg, "high_context")
    if hc_mode == "off":
        return "", 0, False
    threshold = _pos_num(cfg.get("high_context_tokens")) or 180000
    tokens = extract_context_tokens(harness, payload)
    if tokens > 0:
        st["last_context_tokens"] = tokens
    if tokens >= threshold and not st.get("high_context_warned"):
        if not _claim_high_context_fire(st["session_id"]):
            st["high_context_warned"] = True
            return "", tokens, False
        st["high_context_warned"] = True
        cue = (
            f"[policy:high-context] Context reached {tokens:,} tokens (threshold {threshold:,}). "
            "Finish the current atomic step and hand off to a fresh session with "
            "`skills-handoff create` instead of letting context grow."
        )
        log_event(
            harness=harness,
            event="high_context",
            session_id=st["session_id"],
            tokens=tokens,
            threshold=threshold,
            decision="warn" if hc_mode == "enforce" else "would_warn",
            mode=hc_mode,
            reason=cue,
        )
        return (cue if hc_mode == "enforce" else ""), tokens, True
    return "", tokens, False


# ---------------------------------------------------------------- core event handlers

def _is_exec(path: str) -> bool:
    return bool(path) and os.path.isfile(path) and os.access(path, os.X_OK)


def _handoff_pickup_argv(cwd: str) -> list[str] | None:
    """Command that claims this repo's unclaimed `skills-handoff` checkpoint, or None when unavailable."""
    env_bin = os.environ.get("SKILLS_HANDOFF_BIN", "")
    if _is_exec(env_bin):
        return [env_bin, "pickup", "--cwd", cwd]
    script = Path(__file__).resolve().parents[1] / "tools" / "handoff" / "handoff.py"
    if script.is_file():
        return [sys.executable, str(script), "pickup", "--cwd", cwd]
    for cand in (shutil.which("skills-handoff") or "", str(Path.home() / ".local" / "bin" / "skills-handoff")):
        if _is_exec(cand):
            return [cand, "pickup", "--cwd", cwd]
    return None


def pickup_handoff(cwd: str | None, harness: str = "unknown") -> str:
    """Atomically claim an unclaimed handoff for cwd; returns its 1-line resume pointer or ""."""
    if not cwd or not os.path.isdir(cwd):
        return ""
    argv = _handoff_pickup_argv(cwd)
    if argv is None:
        return ""
    try:
        res = subprocess.run(argv, capture_output=True, text=True, timeout=3)
    except (OSError, subprocess.SubprocessError) as exc:
        log_event(harness=harness, event="handoff_pickup", decision="unchecked", error=str(exc)[:200])
        return ""
    if res.returncode != 0:
        log_event(harness=harness, event="handoff_pickup", decision="unchecked", error=(res.stderr or "").strip()[:200])
        return ""
    return res.stdout.strip()


def on_session_start(harness: str, sid: Any, cwd: str | None, cfg: dict[str, Any]) -> dict[str, Any]:
    notes: list[str] = []
    # 1. Check skills-maintain install-hooks --check in git repos
    if cwd and os.path.isdir(cwd):
        in_git = subprocess.run(
            ["git", "-C", cwd, "rev-parse", "--is-inside-work-tree"],
            capture_output=True, text=True,
        )
        if in_git.returncode == 0 and in_git.stdout.strip() == "true":
            sm = shutil.which("skills-maintain") or str(Path.home() / ".local" / "bin" / "skills-maintain")
            if os.path.isfile(sm) and os.access(sm, os.X_OK):
                chk = subprocess.run([sm, "install-hooks", "--check", cwd], capture_output=True, text=True)
                if chk.returncode != 0:
                    notes.append(
                        (chk.stdout.strip() or "skills-maintain: repo hooks missing; run `skills-maintain install-hooks`.")
                    )

    # 2. Check untriaged retrospective latest.md
    retro_dir = os.environ.get("RETRO_REPORT_DIR") or str(cfg.get("retro_report_dir") or "")
    if retro_dir:
        latest = Path(os.path.expanduser(retro_dir)) / "latest.md"
        if latest.is_file():
            try:
                txt = latest.read_text("utf-8", "replace")
                if "## Lead triage" not in txt:
                    notes.append(
                        f"Untriaged retrospective at {latest}: open `retrospective` to add `## Lead triage`."
                    )
            except OSError:
                pass

    # 3. Surface any unchecked hook error count
    unchecked = 0
    lp = Path(log_path())
    if lp.is_file():
        try:
            for ln in lp.read_text("utf-8", "replace").splitlines()[-500:]:
                if '"unchecked"' in ln:
                    unchecked += 1
        except OSError:
            pass
    if unchecked > 0:
        notes.append(f"policy-engine: {unchecked} unchecked hook error(s) in {lp}; inspect before relying on hooks.")

    # 4. Claim any unclaimed skills-handoff checkpoint for this repo (once; atomic move to archive)
    pointer = pickup_handoff(cwd, harness)
    if pointer:
        notes.append(pointer)

    log_event(harness=harness, event="session_start", session_id=safe_session_id(sid), notes=len(notes), mode=cfg["mode"])
    return {"notes": notes, "context": "\n".join(notes)}


def on_prompt(harness: str, sid: Any, prompt: str | None, cfg: dict[str, Any], dedupe: bool = False) -> dict[str, Any]:
    prev = load_state(sid) or _default_state(sid)
    digest = sha(prompt or "")
    if dedupe and prev.get("state") is not None and prev.get("last_prompt_sha256") == digest:
        return {"state": prev["state"], "changed": False, "entered_lock": False}
    prev_state = prev.get("state")
    new_state, reason = classify_turn(prompt, prev_state, cfg["mid_session"])
    now = now_iso()
    prev["state"] = new_state
    prev["last_prompt_sha256"] = digest
    prev["updated_at"] = now
    prev["turn_count"] = int(prev.get("turn_count", 0)) + 1
    prev["last_reason"] = reason
    if _requester_agreed_cli_only(prompt):
        prev["cli_only_agreed"] = True
    elif _requester_asked_web_view(prompt):
        prev["cli_only_agreed"] = False
    if new_state == APPROVED:
        prev["approved_at"] = prev.get("approved_at") if prev_state == APPROVED else now
    else:
        prev["approved_at"] = None
    save_state(prev)
    log_event(
        harness=harness,
        event="turn",
        session_id=prev["session_id"],
        prev_state=prev_state,
        state=new_state,
        decision="turn",
        reason=reason,
        mode=hook_mode(cfg, "intake_gate"),
    )
    return {"state": new_state, "changed": True, "entered_lock": new_state == INTAKE}


def _apply_mode(
    harness: str,
    sid: Any,
    tool_name: str,
    rule: str,
    reason: str,
    effective_mode: str,
    state: str | None,
) -> tuple[bool, str | None]:
    if effective_mode == "off":
        return False, None
    action = "block" if effective_mode == "enforce" else "would_block"
    msg = _record_tool(harness, sid, rule, action, effective_mode, state)
    return action == "block", msg if action == "block" else None


# Closed vocabulary: input paths, arguments and session labels never enter evidence.
_TOOL_RULES = {
    "untrusted-write": ("untrusted input has no write authority", "Use a read-only tool; request trusted review."),
    "mock-signal": ("mock markers do not prove runtime behavior", "Check the actual boundary separately."),
    "guard-tamper": ("protected acceptance files require approval", "Ask the owner before editing guards."),
    "vcs-bypass": ("commit checks must run", "Run the normal checks and fix failures."),
    "ssh-self": ("use the local host directly", "Remove the redundant remote hop."),
    "sleep": ("foreground polling is bounded", "Use a bounded watch instead."),
    "sleep-window": ("session sleep budget reached", "Use a bounded watch instead."),
    "protected-path": ("protected data must be preserved", "Use an isolated scratch copy."),
    "git-remote": ("remote changes require approval", "Ask the owner before changing remotes."),
    "git-worktree": ("worktrees are disallowed", "Use an isolated clone."),
    "tmp-glob": ("shared scratch must be preserved", "Clean only your own task directory."),
    "subagent-quota": ("worker quota is reserved", "Use worker-dispatch with an approved permit."),
    "spawn-cap": ("worker briefs need a stop condition", "Add a spend cap and no-answer exit."),
    "intake-gate": ("read-only intake is active", "Confirm scope and wait for approval."),
}


def _record_tool(harness, sid, rule, action, mode, state):
    def revision(key):
        value = os.environ.get(key, "")
        return value if re.fullmatch("[0-9a-f]{40}", value) else None

    expectation, fix = _TOOL_RULES[rule]
    state = state if state in STATES else None
    if rule == "intake-gate":
        expectation += f" (state={state})"
    reason = format_deny(rule, expectation, fix)
    log_event(
        harness=harness, event="tool", session_id=sha(str(sid)), state=state,
        rule=rule, rule_id=rule, rule_rev=1, decision=action, action=action, mode=mode,
        policy_base_sha=revision("SKILLS_POLICY_BASE_SHA"), candidate_sha=revision("SKILLS_CANDIDATE_SHA"),
        path=None, severity="error" if action == "block" else "warning",
        expectation=expectation, observed_safe_value="marker" if action == "warn" else "restricted operation",
        fix_hint=fix, evidence_tier="static", reason=reason,
    )
    return reason


def on_pre_tool(
    harness: str,
    sid: Any,
    tool_name: Any,
    tool_input: Any,
    cwd: str | None,
    cfg: dict[str, Any],
    *,
    now_ms: float | None = None,
) -> tuple[bool, str | None, str]:
    """Run all PreToolUse policies. Returns (blocked, deny_reason, rule_id)."""
    name = str(tool_name or "")
    inp = tool_input if isinstance(tool_input, dict) else {}
    work_dir = cwd or os.getcwd()
    st = load_state(sid) or _default_state(sid)
    cur_state = st.get("state")

    # Trust can only narrow; a tool argument cannot grant authority.
    if (os.environ.get("SKILLS_UNTRUSTED_INPUT") == "1" or inp.get("untrusted") is True
            or cfg.get("_untrusted_event") or inp.get("trust") == "untrusted"):
        if name not in READ_ONLY_TOOLS.get(harness, ()) or name == "TodoWrite":
            blocked, msg = _apply_mode(harness, sid, name, "untrusted-write", "", hook_mode(cfg, "untrusted_input"), cur_state)
            if blocked:
                return True, msg, "untrusted-write"
    content = " ".join(str(inp.get(k) or "") for k in
                       ("command", "CommandLine", "content", "new_string", "newText", "TargetContent", "ReplacementContent"))
    if re.search(r"\b(?:unittest\.mock|MagicMock|mock\.(?:patch|Mock)|jest\.mock|vi\.mock)\b", content):
        _record_tool(harness, sid, "mock-signal", "warn", cfg["mode"], cur_state)

    # 1. Protected guard/hook/ratchet/judge tamper protection (Issue #7 Layer 0)
    tamper_mode = hook_mode(cfg, "guard_tamper")
    if tamper_mode != "off":
        tamper_reason = check_guard_file_tamper_tool(name, inp, work_dir, cfg)
        if tamper_reason:
            blocked, msg = _apply_mode(harness, sid, name, "guard-tamper", tamper_reason, tamper_mode, cur_state)
            if blocked:
                return True, msg, "guard-tamper"

    # 2. Shell guard + VCS --no-verify block + cross-harness persisted sliding sleep window
    shell_mode = hook_mode(cfg, "shell_guard")
    if shell_mode != "off" and name in SHELL_TOOLS:
        cmd = str(inp.get(SHELL_TOOLS[name], "") or "")
        bg = bool(inp.get("run_in_background") is True or inp.get("Blocking") is False)
        deny_msg, rule = check_shell_guard(cmd, work_dir, cfg, background=bg)
        if deny_msg:
            blocked, msg = _apply_mode(harness, sid, name, rule, deny_msg, shell_mode, cur_state)
            if blocked:
                return True, msg, rule
        elif not bg:
            sleep_win = list(st.get("sleep_window") or [])
            win_deny = track_session_sleep(
                cmd,
                sleep_win,
                now_ms=now_ms,
                budget_s=float(cfg.get("sleep_budget_s", 30)),
                window_s=float(cfg.get("sleep_window_s", 120)),
            )
            st["sleep_window"] = sleep_win
            save_state(st)
            if win_deny:
                blocked, msg = _apply_mode(harness, sid, name, "sleep-window", win_deny, shell_mode, cur_state)
                if blocked:
                    return True, msg, "sleep-window"

    # 3. Spawn / Agent / Antigravity invoke_subagent quota guard (Issue #3 + Comment)
    sq_mode = hook_mode(cfg, "subagent_quota")
    if sq_mode != "off":
        sq_deny, sq_rule = check_subagent_and_spawn(name, inp, cfg)
        if sq_deny:
            blocked, msg = _apply_mode(harness, sid, name, sq_rule, sq_deny, sq_mode, cur_state)
            if blocked:
                return True, msg, sq_rule

    # 4. Read-only intake hold
    intake_mode = hook_mode(cfg, "intake_gate")
    if intake_mode != "off" and not env_intake_bypassed():
        kind, why = classify_tool(harness, name, inp, cfg)
        if cur_state in LOCKED and kind == "mutating":
            reason = format_deny(
                "intake-gate",
                f"read-only formulation hold active (state={cur_state}; {why}).",
                "Reaffirm scope, risks, and open decisions and wait for owner 'go', or have the owner prefix the next prompt with '!' / 'quick:' / 'go'.",
            )
            blocked, msg = _apply_mode(harness, sid, name, "intake-gate", reason, intake_mode, cur_state)
            if blocked:
                return True, msg, "intake-gate"
            return False, None, ""
        decision = (
            "allow_read_only" if cur_state in LOCKED
            else ("allow_approved" if cur_state == APPROVED else ("allow_trivial" if cur_state == TRIVIAL else "allow_no_state"))
        )
        log_event(
            harness=harness,
            event="tool",
            session_id=safe_session_id(sid),
            state=cur_state,
            tool=name,
            tool_class=kind,
            decision=decision,
            reason=why,
            mode=intake_mode,
        )
    return False, None, ""


def _extract_target_key(tool_name: str, tool_input: dict[str, Any]) -> str:
    if tool_name in SHELL_TOOLS:
        cmd = str(tool_input.get(SHELL_TOOLS[tool_name], "") or "").strip()
        toks = cmd.split()
        return " ".join(toks[:3])[:80] if toks else tool_name
    for key in ("path", "file_path", "TargetFile", "AbsolutePath", "filename"):
        if isinstance(tool_input.get(key), str) and tool_input[key].strip():
            return f"{tool_name}:{tool_input[key].strip()}"
    return tool_name


def _tool_failed(payload: dict[str, Any]) -> bool:
    if payload.get("is_error") is True or payload.get("isError") is True:
        return True
    ec = payload.get("exit_code", payload.get("exitCode"))
    if isinstance(ec, int) and ec != 0:
        return True
    resp = payload.get("tool_response") or payload.get("result") or payload.get("output")
    if isinstance(resp, dict):
        if resp.get("is_error") is True or resp.get("error"):
            return True
        if isinstance(resp.get("exit_code"), int) and resp["exit_code"] != 0:
            return True
    return False


def on_post_tool(
    harness: str,
    sid: Any,
    tool_name: Any,
    tool_input: Any,
    payload: dict[str, Any],
    cfg: dict[str, Any],
) -> dict[str, Any]:
    name = str(tool_name or "")
    inp = tool_input if isinstance(tool_input, dict) else {}
    st = load_state(sid) or _default_state(sid)
    changed = False

    # Record written user-facing artifacts for Seed 4 Stop-hook sensor
    if name in ("write_file", "edit_file", "Write", "Edit", "write", "edit", "replace_file_content"):
        for key in ("path", "file_path", "TargetFile", "AbsolutePath"):
            val = inp.get(key)
            if isinstance(val, str) and USER_ARTIFACT_RE.search(val):
                arts = list(st.get("written_artifacts") or [])
                if val not in arts:
                    arts.append(val)
                    st["written_artifacts"] = arts[-30:]
                    changed = True
            if isinstance(val, str) and PLAN_FILE_RE.search(val):
                plans = list(st.get("plan_files") or [])
                if val not in plans:
                    plans.append(val)
                    st["plan_files"] = plans[-10:]
                    changed = True

    target = _extract_target_key(name, inp)
    failures = dict(st.get("failures") or {})
    cue = ""
    threshold = int(cfg.get("repeat_failure_threshold", 2))
    if _tool_failed(payload):
        rec = dict(failures.get(target) or {"count": 0})
        rec["count"] = int(rec.get("count", 0)) + 1
        rec["last_ts"] = now_iso()
        failures[target] = rec
        st["failures"] = failures
        changed = True
        if rec["count"] >= threshold:
            cue = (
                f"[policy:diagnose] Failure #{rec['count']} on `{target}`: open `diagnose` "
                "before another edit — isolate root cause instead of stacking fixes."
            )
        log_event(
            harness=harness,
            event="post_tool",
            session_id=st["session_id"],
            tool=name,
            target=target,
            failure_count=rec["count"],
            decision="diagnose_cue" if cue else "failure_recorded",
        )
    elif target in failures:
        del failures[target]
        st["failures"] = failures
        changed = True

    hc_cue, hc_tokens, hc_fired = check_high_context(harness, st, payload, cfg)
    if hc_tokens > 0 or hc_fired:
        changed = True
    if hc_cue:
        cue = f"{cue}\n{hc_cue}" if cue else hc_cue

    if changed:
        save_state(st)
    return {"context": cue, "failure_count": (failures.get(target) or {}).get("count", 0)}


def on_stop(
    harness: str,
    sid: Any,
    cwd: str | None,
    reply: str,
    cfg: dict[str, Any],
    *,
    continuation_active: bool = False,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    st = load_state(sid)
    if st and st.get("state") == INTAKE:
        st["state"] = AWAITING
        st["updated_at"] = now_iso()
        st["last_reason"] = "turn_end"
        save_state(st)
        log_event(
            harness=harness,
            event="stop",
            session_id=st["session_id"],
            state=AWAITING,
            decision="await_go",
            mode=hook_mode(cfg, "intake_gate"),
        )

    if continuation_active:
        return {"state": st["state"] if st else None, "continue": False, "reasons": []}

    enforce_reasons: list[str] = []
    all_findings: list[dict[str, Any]] = []

    # 0. Single-fire high-context sensor (fresh-session handoff cue)
    if isinstance(payload, dict) and payload:
        hc_st = st or _default_state(sid)
        hc_cue, hc_tokens, hc_fired = check_high_context(harness, hc_st, payload, cfg)
        if hc_fired or hc_tokens > 0:
            save_state(hc_st)
            st = hc_st
        if hc_fired:
            all_findings.append({
                "sensor": "high-context",
                "mode": hook_mode(cfg, "high_context"),
                "tokens": hc_tokens,
                "message": f"Context reached {hc_tokens:,} tokens; hand off with `skills-handoff create`.",
            })
        if hc_cue:
            enforce_reasons.append(hc_cue)

    # 1. Deterministic loose-ends sensor
    le_mode = hook_mode(cfg, "stop_loose_ends")
    if le_mode != "off":
        sess = st or {}
        session_plans = [
            str(p) for p in (
                list(sess.get("plan_files") or [])
                + [a for a in (sess.get("written_artifacts") or []) if PLAN_FILE_RE.search(str(a))]
                + list(cfg.get("plan_files") or [])
            ) if p
        ]
        session_plans = list(dict.fromkeys(session_plans))
        session_paths = list(dict.fromkeys(list(sess.get("written_artifacts") or [])))
        le_hits = check_loose_ends(cwd, plan_files=session_plans or None, session_paths=session_paths or None)
        if le_hits:
            msg = format_deny(
                "loose-ends",
                "; ".join(le_hits) + ".",
                "Commit/push or clean scratch state, or report the open loose ends explicitly before stopping.",
            )
            all_findings.append({"sensor": "loose-ends", "mode": le_mode, "message": msg})
            log_event(
                harness=harness, event="stop_sensor", sensor="loose-ends",
                session_id=safe_session_id(sid),
                decision="continue" if le_mode == "enforce" else "would_continue",
                reason=msg, mode=le_mode,
            )
            if le_mode == "enforce":
                enforce_reasons.append(msg)

    # 2. Portable plain-guard sensor
    pg_mode = hook_mode(cfg, "stop_plain_guard")
    if pg_mode != "off" and reply:
        pg_hits = check_plain_language(reply, cfg)
        if pg_hits:
            items = "; ".join(f"{f['label']} -> {f['plain']}" for f in pg_hits[:6])
            msg = format_deny(
                "plain-guard",
                f"unexplained jargon or raw internal IDs in reply ({items}).",
                "Rewrite those terms in plain English or define them inline on first use before ending the turn.",
            )
            all_findings.append({"sensor": "plain-guard", "mode": pg_mode, "message": msg})
            log_event(
                harness=harness, event="stop_sensor", sensor="plain-guard",
                session_id=safe_session_id(sid),
                decision="continue" if pg_mode == "enforce" else "would_continue",
                reason=msg, mode=pg_mode,
            )
            if pg_mode == "enforce":
                enforce_reasons.append(msg)

    # 3. Seed 4 deliverable user-view sensor
    ux_mode = hook_mode(cfg, "stop_deliverable_ux")
    if ux_mode != "off" and reply:
        ux_hit = check_deliverable_ux(
            reply,
            list((st or {}).get("written_artifacts") or []),
            cfg,
            cli_only_agreed=bool((st or {}).get("cli_only_agreed")),
        )
        if ux_hit:
            msg = format_deny(
                "deliverable-ux",
                f"user-facing deliverable handed off without a clickable view ({', '.join(ux_hit['evidence'])}).",
                ux_hit["fix"],
            )
            all_findings.append({"sensor": "deliverable-ux", "mode": ux_mode, "message": msg})
            log_event(
                harness=harness, event="stop_sensor", sensor="deliverable-ux",
                session_id=safe_session_id(sid),
                decision="continue" if ux_mode == "enforce" else "would_continue",
                reason=msg, mode=ux_mode,
            )
            if ux_mode == "enforce":
                enforce_reasons.append(msg)

    return {
        "state": st["state"] if st else None,
        "continue": bool(enforce_reasons),
        "reasons": enforce_reasons,
        "findings": all_findings,
    }


# ---------------------------------------------------------------- harness adapters

def _emit(obj: Any) -> str:
    return json.dumps(obj) if obj is not None else ""


def run_adapter(sub: str, payload: Any) -> str:
    pi = sub.startswith("pi-")
    quiet = "{}" if pi else ""
    if not isinstance(payload, dict):
        return quiet
    if env_all_bypassed():
        log_event(harness=sub.split("-")[0], event=sub, decision="bypass_env")
        return quiet
    cfg = load_config()
    if cfg["mode"] == "off":
        return quiet

    # ---- SessionStart
    if sub == "claude-session-start":
        r = on_session_start("claude", payload.get("session_id"), payload.get("cwd"), cfg)
        if r["context"]:
            return _emit({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": r["context"]}})
        return ""
    if sub == "agy-session-start":
        r = on_session_start("agy", payload.get("conversationId"), payload.get("cwd"), cfg)
        if r["context"]:
            return _emit({"injectSteps": [{"systemMessage": {"systemMessage": r["context"]}}]})
        return ""
    if sub == "pi-session-start":
        r = on_session_start("pi", payload.get("session_id"), payload.get("cwd"), cfg)
        return _emit({"context": r["context"]}) if r["context"] else "{}"

    # ---- UserPrompt
    if sub == "agy-pre-invocation":
        if env_intake_bypassed():
            return ""
        r = on_prompt("agy", payload.get("conversationId"), payload.get("lastUserInput"), cfg, dedupe=True)
        if hook_mode(cfg, "intake_gate") == "enforce" and r["changed"] and r["entered_lock"]:
            return _emit({"injectSteps": [{"systemMessage": {"systemMessage": CUE_INTAKE}}]})
        return ""
    if sub == "claude-prompt":
        if env_intake_bypassed():
            return ""
        r = on_prompt("claude", payload.get("session_id"), payload.get("prompt"), cfg)
        if hook_mode(cfg, "intake_gate") == "enforce" and r["entered_lock"]:
            return _emit({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": CUE_INTAKE}})
        return ""
    if sub == "pi-input":
        if env_intake_bypassed():
            return "{}"
        r = on_prompt("pi", payload.get("session_id"), payload.get("prompt"), cfg)
        out: dict[str, Any] = {"state": r["state"]}
        if hook_mode(cfg, "intake_gate") == "enforce" and r["entered_lock"]:
            out["context"] = CUE_INTAKE
        return _emit(out)

    # ---- PreToolUse
    cfg["_untrusted_event"] = payload.get("untrusted") is True or payload.get("trust") == "untrusted"
    if sub == "agy-pre-tool":
        call = payload.get("toolCall") if isinstance(payload.get("toolCall"), dict) else None
        tool_name = call.get("name") if call else None
        if not isinstance(tool_name, str) or not tool_name.strip():
            log_event(harness="agy", event="tool", session_id=safe_session_id(payload.get("conversationId")),
                      decision="unchecked", reason="missing toolCall.name")
            return ""
        args = call.get("args") if isinstance(call.get("args"), dict) else {}
        cwd = args.get("Cwd") or payload.get("cwd")
        blocked, reason, _ = on_pre_tool("agy", payload.get("conversationId"), tool_name, args, cwd, cfg)
        return _emit({"decision": "deny", "reason": reason}) if blocked and reason else ""
    if sub == "claude-pre-tool":
        tool_name = payload.get("tool_name")
        if not isinstance(tool_name, str) or not tool_name.strip():
            log_event(harness="claude", event="tool", session_id=safe_session_id(payload.get("session_id")),
                      decision="unchecked", reason="missing tool_name")
            return ""
        blocked, reason, _ = on_pre_tool(
            "claude", payload.get("session_id"), tool_name, payload.get("tool_input"), payload.get("cwd"), cfg
        )
        if blocked and reason:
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
                      decision="unchecked", reason="missing tool_name")
            return "{}"
        blocked, reason, _ = on_pre_tool(
            "pi", payload.get("session_id"), tool_name, payload.get("tool_input"), payload.get("cwd"), cfg
        )
        return _emit({"block": True, "reason": reason}) if blocked and reason else "{}"

    # ---- PostToolUse
    if sub == "claude-post-tool":
        r = on_post_tool("claude", payload.get("session_id"), payload.get("tool_name"), payload.get("tool_input"), payload, cfg)
        if r["context"]:
            return _emit({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": r["context"]}})
        return ""
    if sub == "agy-post-tool":
        call = payload.get("toolCall") if isinstance(payload.get("toolCall"), dict) else {}
        r = on_post_tool("agy", payload.get("conversationId"), call.get("name") or payload.get("tool_name"), call.get("args"), payload, cfg)
        if r["context"]:
            return _emit({"injectSteps": [{"systemMessage": {"systemMessage": r["context"]}}]})
        return ""
    if sub == "pi-post-tool":
        r = on_post_tool("pi", payload.get("session_id"), payload.get("tool_name"), payload.get("tool_input"), payload, cfg)
        return _emit({"context": r["context"]}) if r["context"] else "{}"

    # ---- Stop
    if sub == "agy-stop":
        if payload.get("terminationReason") and payload.get("terminationReason") != "NO_TOOL_CALL":
            on_stop("agy", payload.get("conversationId"), payload.get("cwd"), "", cfg, continuation_active=True,
                    payload=payload)
            return ""
        reply = str(payload.get("reply") or "")
        if not reply and payload.get("transcriptPath"):
            reply = _latest_reply_from_transcript(str(payload["transcriptPath"]))
        r = on_stop(
            "agy", payload.get("conversationId"), payload.get("cwd"), reply, cfg,
            continuation_active=bool(payload.get("continuationActive")),
            payload=payload,
        )
        if r["continue"]:
            return _emit({"decision": "continue", "reason": " ".join(r["reasons"])})
        return ""
    if sub == "claude-stop":
        reply = str(payload.get("last_assistant_message") or payload.get("reply") or "")
        r = on_stop(
            "claude", payload.get("session_id"), payload.get("cwd"), reply, cfg,
            continuation_active=bool(payload.get("stop_hook_active")),
            payload=payload,
        )
        if r["continue"]:
            return _emit({"decision": "block", "reason": " ".join(r["reasons"])})
        return ""
    if sub == "pi-stop":
        reply = str(payload.get("reply") or "")
        r = on_stop(
            "pi", payload.get("session_id"), payload.get("cwd"), reply, cfg,
            continuation_active=bool(payload.get("continuation_active")),
            payload=payload,
        )
        out = {"state": r["state"], "continue": r["continue"], "reasons": r["reasons"]}
        return _emit(out)

    return quiet


# ---------------------------------------------------------------- summary & offline stop replay

def summarize(path: str) -> dict[str, Any]:
    counts: dict[str, int] = {
        "block": 0, "would_block": 0, "continue": 0, "would_continue": 0,
        "allow_read_only": 0, "allow_approved": 0, "allow_trivial": 0,
        "allow_no_state": 0, "bypass_env": 0, "unchecked": 0,
        "warn": 0, "would_warn": 0,
    }
    by_rule: dict[str, int] = {}
    turns = 0
    tool_checks = 0
    sessions: set[str] = set()
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(ev, dict):
                    continue
                if ev.get("session_id"):
                    sessions.add(str(ev["session_id"]))
                d = ev.get("decision")
                if d == "turn":
                    turns += 1
                if ev.get("event") == "tool":
                    tool_checks += 1
                if d in counts:
                    counts[d] += 1
                if ev.get("rule"):
                    by_rule[str(ev["rule"])] = by_rule.get(str(ev["rule"]), 0) + 1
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


def replay_stop_jsonl(path: str, cfg: dict[str, Any] | None = None) -> dict[str, Any]:
    """Offline Stop-hook replay against historical JSONL replies (for VPS precision/recall verification)."""
    conf = cfg or load_config()
    total = 0
    plain_hits = 0
    ux_hits = 0
    flagged: list[dict[str, Any]] = []
    with open(os.path.expanduser(path), encoding="utf-8", errors="replace") as fh:
        for idx, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            reply = str(row.get("reply") or row.get("content") or row.get("answer") or "")
            if not reply.strip():
                continue
            total += 1
            arts = list(row.get("written_artifacts") or [])
            pg = check_plain_language(reply, conf)
            ux = check_deliverable_ux(
                reply,
                arts,
                conf,
                cli_only_agreed=bool(row.get("cli_only_agreed")),
                requester_prompt=row.get("prompt") or row.get("user_prompt"),
            )
            if pg:
                plain_hits += 1
            if ux:
                ux_hits += 1
            if pg or ux:
                flagged.append({
                    "line": idx,
                    "id": row.get("id") or row.get("case") or f"row-{idx}",
                    "plain_guard": [f["label"] for f in pg],
                    "deliverable_ux": ux["evidence"] if ux else [],
                })
    return {
        "total_replies": total,
        "plain_guard_hits": plain_hits,
        "deliverable_ux_hits": ux_hits,
        "flagged_count": len(flagged),
        "flagged": flagged,
    }


def main(argv: list[str] | None = None) -> int:
    args = sys.argv if argv is None else argv
    sub = args[1] if len(args) > 1 else ""
    if sub == "summary":
        lp = log_path()
        if "--log" in args[2:]:
            i = args.index("--log")
            if i + 1 < len(args):
                lp = os.path.expanduser(args[i + 1])
        print(json.dumps(summarize(lp), indent=2))
        return 0
    if sub == "replay-stop":
        if len(args) < 3:
            print("usage: policy_engine.py replay-stop <replies.jsonl>", file=sys.stderr)
            return 2
        print(json.dumps(replay_stop_jsonl(args[2]), indent=2))
        return 0
    out = "{}" if sub.startswith("pi-") else ""
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else None
        out = run_adapter(sub, payload)
    except Exception as exc:
        log_event(harness=sub.split("-")[0] if sub else "unknown", event=sub or "unknown",
                  decision="unchecked", error=type(exc).__name__)
    if out:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
