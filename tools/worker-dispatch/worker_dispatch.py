#!/usr/bin/env python3
"""Reusable cross-project headless worker dispatch harness enforcing `coordinate` in code.

Replaces Pi swarm across all repos (literary-mt, skills, company_app, etc.) with:
  1. Pre-flight admission & plan validation (disk `/`, `/mnt/data`, RAM, live service quota
     <80% 5h cap, free-tier 429 cooldown, role concurrency caps, disjoint `--own` locks).
  2. Isolated `git clone --shared` under `/mnt/data/scratch/` (never git worktrees, G02)
     with post-run ownership audit and clean post-merge / post-failure cleanup.
  3. Exact role presets (grunt, engineer, research, review, fix) with hard process-group
     timeout, structured JSON receipts, and strict 429 pause-on-limit on free routes.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_OWNERSHIP = 3
EXIT_ADMISSION = 4
EXIT_TIMEOUT = 124
EXIT_RATE_LIMITED = 75  # BSD EX_TEMPFAIL

DEFAULT_STATE_DIR = Path.home() / ".local" / "state" / "worker-dispatch"
DEFAULT_SCRATCH_ROOT = Path("/mnt/data/scratch")
DEFAULT_QUOTA_FILE = Path.home() / ".local" / "state" / "quota-ntfy" / "readings.jsonl"
DEFAULT_GUARD_EXT = Path.home() / "Work" / "skills" / "tools" / "guard" / "guard.ts"
DEFAULT_WEB_EXT = Path.home() / ".pi" / "agent" / "npm" / "node_modules" / "pi-web-access" / "index.ts"

# Exact 429 / free-limit patterns proven in pi-optchat/src/board/opencode.ts
FREE_LIMIT_RE = re.compile(
    r"FreeUsageLimitError|rate[\s-]?limit|too many requests|free[^\n]{0,24}limit|"
    r"limit[^\n]{0,24}free|quota exceeded|(?:http|status|error)[^\n]{0,24}\b429\b|"
    r"\b429\b[^\n]{0,24}(?:rate|limit|too many)",
    re.IGNORECASE,
)
JSON_429_RE = re.compile(r'"(?:code|statusCode)"\s*:\s*(?:429\s*[,}]|"429")', re.IGNORECASE)
NON_ERROR_OPENCODE_EVENTS = frozenset({"text", "reasoning", "tool_use", "tool_result", "step_start", "step_finish"})


@dataclass(frozen=True)
class RolePreset:
    name: str
    cli: str  # "opencode" | "pi"
    provider: str
    model: str
    effort: str
    tier: str  # "free" | "paid_subscription"
    service: str  # "opencode-free" | "claude" | "plus"
    read_only: bool
    web_access: bool
    max_concurrency: int
    default_timeout: int
    requires_own: bool
    requires_spec: bool
    needs_sol_review: bool


ROLES: dict[str, RolePreset] = {
    "grunt": RolePreset(
        name="grunt",
        cli="opencode",
        provider="opencode",
        model="opencode/deepseek-v4.1-flash-free",
        effort="max",
        tier="free",
        service="opencode-free",
        read_only=False,
        web_access=False,
        max_concurrency=3,
        default_timeout=900,
        requires_own=True,
        requires_spec=False,
        needs_sol_review=False,
    ),
    "engineer": RolePreset(
        name="engineer",
        cli="pi",
        provider="anthropic",
        model="claude-opus-5-5",
        effort="medium",
        tier="paid_subscription",
        service="claude",
        read_only=False,
        web_access=False,
        max_concurrency=2,
        default_timeout=900,
        requires_own=True,
        requires_spec=True,
        needs_sol_review=True,
    ),
    "research": RolePreset(
        name="research",
        cli="pi",
        provider="openai-codex",
        model="gpt-6.2-sol",
        effort="medium",
        tier="paid_subscription",
        service="plus",
        read_only=True,
        web_access=True,
        max_concurrency=2,
        default_timeout=600,
        requires_own=False,
        requires_spec=False,
        needs_sol_review=False,
    ),
    "review": RolePreset(
        name="review",
        cli="pi",
        provider="openai-codex",
        model="gpt-6.2-sol",
        effort="medium",
        tier="paid_subscription",
        service="plus",
        read_only=True,
        web_access=False,
        max_concurrency=2,
        default_timeout=600,
        requires_own=False,
        requires_spec=False,
        needs_sol_review=False,
    ),
    "fix": RolePreset(
        name="fix",
        cli="pi",
        provider="openai-codex",
        model="gpt-6.2-sol",
        effort="low",
        tier="paid_subscription",
        service="plus",
        read_only=False,
        web_access=False,
        max_concurrency=2,
        default_timeout=300,
        requires_own=True,
        requires_spec=False,
        needs_sol_review=False,
    ),
}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def state_dir() -> Path:
    return Path(os.environ.get("WD_STATE_DIR") or DEFAULT_STATE_DIR).expanduser()


def scratch_root() -> Path:
    return Path(os.environ.get("WD_SCRATCH_ROOT") or DEFAULT_SCRATCH_ROOT).expanduser()


def quota_file() -> Path:
    return Path(os.environ.get("WD_QUOTA_FILE") or DEFAULT_QUOTA_FILE).expanduser()


def read_mem_available_gb() -> float:
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    kb = int(line.split()[1])
                    return round(kb / (1024 * 1024), 2)
    except OSError:
        pass
    return -1.0


def disk_free_gb(path: Path) -> float:
    target = path
    while not target.exists() and target != target.parent:
        target = target.parent
    try:
        usage = shutil.disk_usage(target)
        return round(usage.free / (1024 ** 3), 2)
    except OSError:
        return -1.0


def read_latest_quotas(qpath: Path | None = None) -> dict[str, dict[str, Any]]:
    path = qpath or quota_file()
    latest: dict[str, dict[str, Any]] = {}
    if not path.is_file():
        return latest
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("kind") != "reading" or not isinstance(row.get("windows"), dict):
                    continue
                svc = row.get("service")
                if not isinstance(svc, str):
                    continue
                if svc not in latest or str(row.get("ts", "")) >= str(latest[svc].get("ts", "")):
                    latest[svc] = row
    except OSError:
        return {}
    return latest


def parse_iso_ts(ts: str | None) -> float | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def service_quota_snapshot(service: str, qpath: Path | None = None) -> dict[str, Any] | None:
    if service == "opencode-free":
        return {"service": service, "tier": "free", "five_hour_pct": None, "weekly_pct": None, "ts": now_iso()}
    latest = read_latest_quotas(qpath).get(service)
    if not latest:
        return None
    windows = latest.get("windows") or {}
    w5 = windows.get("five_hour") or {}
    ww = windows.get("weekly") or {}
    wm = windows.get("monthly") or {}
    return {
        "service": service,
        "ts": latest.get("ts"),
        "five_hour_pct": w5.get("percent"),
        "five_hour_resets_at": w5.get("resets_at"),
        "weekly_pct": ww.get("percent"),
        "weekly_resets_at": ww.get("resets_at"),
        "monthly_pct": wm.get("percent"),
        "limit_reached": bool(latest.get("limit_reached", False)),
    }


def quota_delta(before: dict[str, Any] | None, after: dict[str, Any] | None) -> dict[str, Any]:
    if not before or not after:
        return {}
    out: dict[str, Any] = {}
    for key in ("five_hour_pct", "weekly_pct", "monthly_pct"):
        b, a = before.get(key), after.get(key)
        if isinstance(b, (int, float)) and isinstance(a, (int, float)):
            out[key] = round(a - b, 2)
    return out


def cooldown_file() -> Path:
    return state_dir() / "free-cooldown.json"


def read_free_cooldown(now_ts: float | None = None) -> dict[str, Any] | None:
    cf = cooldown_file()
    if not cf.is_file():
        return None
    try:
        data = json.loads(cf.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    until = data.get("retry_after_epoch")
    now = time.time() if now_ts is None else now_ts
    if isinstance(until, (int, float)) and until > now:
        data["remaining_s"] = round(until - now, 1)
        return data
    return None


def write_free_cooldown(retry_after_ms: int | None, run_id: str, reason: str) -> dict[str, Any]:
    delay_s = max(60.0, (retry_after_ms / 1000.0) if retry_after_ms and retry_after_ms > 0 else 600.0)
    until = time.time() + delay_s
    payload = {
        "run_id": run_id,
        "recorded_at": now_iso(),
        "retry_after_ms": int(delay_s * 1000),
        "retry_after_epoch": until,
        "retry_after_iso": datetime.fromtimestamp(until, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reason": reason[:300],
    }
    cf = cooldown_file()
    cf.parent.mkdir(parents=True, exist_ok=True)
    cf.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def active_dir() -> Path:
    return state_dir() / "active"


def load_active_locks() -> list[dict[str, Any]]:
    adir = active_dir()
    if not adir.is_dir():
        return []
    live: list[dict[str, Any]] = []
    for p in sorted(adir.glob("*.json")):
        try:
            row = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            p.unlink(missing_ok=True)
            continue
        if pid_alive(int(row.get("pid") or -1)):
            live.append(row)
        else:
            p.unlink(missing_ok=True)
    return live


def normalize_rel(path: str) -> str:
    p = path.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.rstrip("/")


def path_matches_pattern(rel_path: str, pattern: str) -> bool:
    rel = normalize_rel(rel_path)
    pat = normalize_rel(pattern)
    if not pat:
        return False
    if pat in ("*", "**"):
        return True
    if rel == pat or rel.startswith(pat + "/"):
        return True
    if pat.endswith("/**"):
        prefix = pat[:-3].rstrip("/")
        if not prefix or rel == prefix or rel.startswith(prefix + "/"):
            return True
    if fnmatch.fnmatchcase(rel, pat):
        return True
    return False


def patterns_overlap(a: str, b: str) -> bool:
    pa, pb = normalize_rel(a), normalize_rel(b)
    if not pa or not pb:
        return False
    if pa == pb or pa in ("*", "**") or pb in ("*", "**"):
        return True
    if path_matches_pattern(pa, pb) or path_matches_pattern(pb, pa):
        return True
    # Conservative static-prefix overlap check for globs like foo/*.py vs foo/bar.py
    def static_prefix(p: str) -> str:
        parts = []
        for seg in p.split("/"):
            if any(ch in seg for ch in "*?["):
                break
            parts.append(seg)
        return "/".join(parts)

    sa, sb = static_prefix(pa), static_prefix(pb)
    if not sa or not sb:
        return True
    if sa == sb:
        # Both share the exact same static dir prefix; only disjoint if concrete files differ
        if not any(ch in pa for ch in "*?[") and not any(ch in pb for ch in "*?["):
            return False
        return True
    if sa.startswith(sb + "/") or sb.startswith(sa + "/"):
        # Nested prefixes overlap unless the outer one is a concrete file (no glob and not a dir)
        outer, inner = (sb, sa) if sa.startswith(sb + "/") else (sa, sb)
        outer_pat = pb if outer == sb else pa
        if any(ch in outer_pat for ch in "*?[") or outer_pat == outer:
            return True
    return False


def preflight_check(
    role_name: str | None = None,
    repo_root: str | None = None,
    owned_paths: list[str] | None = None,
    min_root_gb: float = 2.0,
    min_data_gb: float = 10.0,
    min_ram_gb: float = 1.5,
    max_5h_pct: float = 80.0,
    max_quota_age_s: int = 2700,
    allow_stale_quota: bool = False,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    root_gb = disk_free_gb(Path("/"))
    data_target = scratch_root()
    data_gb = disk_free_gb(data_target)
    ram_gb = read_mem_available_gb()

    if root_gb < min_root_gb:
        errors.append(f"root disk free {root_gb} GiB < {min_root_gb} GiB")
    if data_gb < min_data_gb:
        errors.append(f"scratch disk ({data_target}) free {data_gb} GiB < {min_data_gb} GiB")
    if 0 <= ram_gb < min_ram_gb:
        errors.append(f"RAM available {ram_gb} GiB < {min_ram_gb} GiB")

    active = load_active_locks()
    role = ROLES.get(role_name) if role_name else None
    quota_snap: dict[str, Any] | None = None
    cooldown: dict[str, Any] | None = None

    if role:
        same_role = [a for a in active if a.get("role") == role.name]
        if len(same_role) >= role.max_concurrency:
            errors.append(f"{role.name} concurrency {len(same_role)} >= cap {role.max_concurrency}")

        if role.service == "opencode-free":
            cooldown = read_free_cooldown()
            if cooldown:
                errors.append(
                    f"free pool in 429 cooldown for {cooldown['remaining_s']}s "
                    f"(until {cooldown['retry_after_iso']}; pause, never fall back)"
                )
            quota_snap = service_quota_snapshot(role.service)
        else:
            quota_snap = service_quota_snapshot(role.service)
            if not quota_snap:
                errors.append(f"no live quota reading for service '{role.service}' in {quota_file()}")
            else:
                ts_epoch = parse_iso_ts(quota_snap.get("ts"))
                if ts_epoch is not None and (time.time() - ts_epoch) > max_quota_age_s:
                    msg = f"quota reading for '{role.service}' is stale ({int(time.time() - ts_epoch)}s old)"
                    if allow_stale_quota:
                        warnings.append(msg)
                    else:
                        errors.append(msg)
                pct5 = quota_snap.get("five_hour_pct")
                if quota_snap.get("limit_reached"):
                    errors.append(f"service '{role.service}' reports limit_reached=true")
                elif isinstance(pct5, (int, float)) and pct5 >= max_5h_pct:
                    errors.append(f"service '{role.service}' 5h quota {pct5}% >= cap {max_5h_pct}%")

        if repo_root and owned_paths:
            canon = str(Path(repo_root).resolve())
            for lock in active:
                if lock.get("repo_root") != canon:
                    continue
                for existing in lock.get("owned_paths") or []:
                    for req in owned_paths:
                        if patterns_overlap(existing, req):
                            errors.append(
                                f"ownership conflict with active run {lock.get('run_id')} "
                                f"('{existing}' overlaps '{req}')"
                            )

    return {
        "ok": len(errors) == 0,
        "checked_at": now_iso(),
        "disk_root_free_gb": root_gb,
        "disk_scratch_free_gb": data_gb,
        "ram_available_gb": ram_gb,
        "active_runs": len(active),
        "role": role_name,
        "quota": quota_snap,
        "free_cooldown": cooldown,
        "errors": errors,
        "warnings": warnings,
    }


def detect_free_429(output: str, exit_code: int | None) -> bool:
    if exit_code == 429:
        return True
    for line in output.splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            ev = json.loads(s)
        except ValueError:
            if exit_code != 0 and FREE_LIMIT_RE.search(line):
                return True
            continue
        if not isinstance(ev, dict):
            continue
        etype = ev.get("type")
        if etype in NON_ERROR_OPENCODE_EVENTS:
            continue
        err = ev.get("error")
        if etype != "error" and not isinstance(err, (str, dict)):
            continue
        payload = json.dumps(err if err is not None else ev)
        if FREE_LIMIT_RE.search(payload) or JSON_429_RE.search(payload):
            return True
    return False


def parse_retry_after_ms(output: str) -> int | None:
    m = re.search(r"retryAfterMs[\"']?\s*[:=]\s*(\d+(?:\.\d+)?)", output, re.IGNORECASE)
    if not m:
        m = re.search(r"retry[-\s_]?after[-\s_]?ms[\"']?\s*[:=]\s*(\d+(?:\.\d+)?)", output, re.IGNORECASE)
    if m:
        return int(float(m.group(1)))
    m = re.search(r"retryAfterSeconds[\"']?\s*[:=]\s*(\d+(?:\.\d+)?)", output, re.IGNORECASE)
    if m:
        return int(float(m.group(1)) * 1000)
    m = re.search(
        r"retry[-\s]?after\s+(\d+(?:\.\d+)?)\s*(milliseconds?|ms|seconds?|secs?|s|minutes?|mins?|m)\b",
        output,
        re.IGNORECASE,
    )
    if m:
        val, unit = float(m.group(1)), m.group(2).lower()
        if unit == "m" or unit.startswith("min"):
            return int(val * 60_000)
        if unit == "s" or unit.startswith("sec"):
            return int(val * 1000)
        return int(val)
    return None


def parse_opencode_output(stdout: str) -> tuple[dict[str, int] | None, str]:
    found = False
    tok = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "reasoning": 0, "total": 0}
    texts: list[str] = []
    for line in stdout.splitlines():
        if not line.lstrip().startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        part = ev.get("part") if isinstance(ev.get("part"), dict) else {}
        if ev.get("type") == "text" and isinstance(part.get("text"), str):
            texts.append(part["text"])
        if ev.get("type") == "step_finish" and isinstance(part.get("tokens"), dict):
            k = part["tokens"]
            inp = int(k.get("input") or 0)
            out = int(k.get("output") or 0)
            reas = int(k.get("reasoning") or 0)
            cache = k.get("cache") if isinstance(k.get("cache"), dict) else {}
            cr = int(cache.get("read") or 0)
            cw = int(cache.get("write") or 0)
            tok["input"] += inp
            tok["output"] += out
            tok["reasoning"] += reas
            tok["cache_read"] += cr
            tok["cache_write"] += cw
            tok["total"] += int(k.get("total") or (inp + out + cr + cw))
            found = True
    return (tok if found else None), "".join(texts).strip()


def parse_pi_output(stdout: str) -> tuple[dict[str, int] | None, str, str | None]:
    found = False
    tok = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "reasoning": 0, "total": 0}
    texts: list[str] = []
    err_msg: str | None = None
    for line in stdout.splitlines():
        if not line.lstrip().startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        if ev.get("type") == "message_end":
            msg = ev.get("message") if isinstance(ev.get("message"), dict) else {}
            if msg.get("role") != "assistant":
                continue
            if msg.get("stopReason") == "error" or msg.get("errorMessage"):
                err_msg = str(msg.get("errorMessage") or "pi provider error")
            raw_u = msg.get("usage") if isinstance(msg.get("usage"), dict) else {}
            if raw_u:
                inp = int(raw_u.get("input") or 0)
                out = int(raw_u.get("output") or 0)
                cr = int(raw_u.get("cacheRead") or 0)
                cw = int(raw_u.get("cacheWrite") or 0)
                reas = int(raw_u.get("reasoning") or 0)
                tot = int(raw_u.get("totalTokens") or (inp + out + cr + cw))
                tok["input"] += inp
                tok["output"] += out
                tok["cache_read"] += cr
                tok["cache_write"] += cw
                tok["reasoning"] += reas
                tok["total"] += tot
                found = True
            chunk = "".join(
                c.get("text", "")
                for c in (msg.get("content") or [])
                if isinstance(c, dict) and c.get("type") == "text"
            )
            if chunk:
                texts.append(chunk)
    return (tok if found else None), "\n".join(texts).strip(), err_msg


def git_run(args: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=check)


def resolve_repo(repo_arg: str) -> tuple[Path, str]:
    p = Path(repo_arg).expanduser().resolve()
    res = git_run(["rev-parse", "--show-toplevel"], cwd=p, check=False)
    if res.returncode != 0:
        raise ValueError(f"not a git repository: {p}")
    root = Path(res.stdout.strip()).resolve()
    sha = git_run(["rev-parse", "HEAD"], cwd=root).stdout.strip()
    return root, sha


def clone_isolated(repo_root: Path, base_ref: str, clone_dir: Path, create_branch: str | None) -> str:
    clone_dir.parent.mkdir(parents=True, exist_ok=True)
    git_run(["clone", "-q", "--shared", str(repo_root), str(clone_dir)], cwd=clone_dir.parent)
    git_run(["checkout", "-q", base_ref], cwd=clone_dir)
    sha = git_run(["rev-parse", "HEAD"], cwd=clone_dir).stdout.strip()
    if create_branch:
        git_run(["checkout", "-q", "-b", create_branch], cwd=clone_dir)
    return sha


def collect_changes(clone_dir: Path, base_sha: str) -> tuple[list[str], str]:
    # Stage untracked files with intent-to-add so `git diff <base_sha>` captures everything cleanly.
    untracked = git_run(["ls-files", "--others", "--exclude-standard"], cwd=clone_dir).stdout.splitlines()
    if untracked:
        git_run(["add", "-N", "--", *untracked], cwd=clone_dir)
    names_raw = git_run(["diff", "--name-only", base_sha], cwd=clone_dir).stdout.splitlines()
    changed = sorted({normalize_rel(x) for x in names_raw if x.strip()})
    patch = git_run(["diff", "--binary", base_sha], cwd=clone_dir).stdout if changed else ""
    return changed, patch


def build_worker_command(role: RolePreset, prompt: str) -> list[str]:
    if role.cli == "opencode":
        bin_name = os.environ.get("WD_OPENCODE_BIN") or "opencode"
        return [
            bin_name,
            "run",
            "-m",
            f"{role.model}#{role.effort}",
            "--format",
            "json",
            "--auto",
            prompt,
        ]
    bin_name = os.environ.get("WD_PI_BIN") or "pi"
    guard_ext = Path(os.environ.get("WD_GUARD_EXT") or DEFAULT_GUARD_EXT)
    web_ext = Path(os.environ.get("WD_WEB_EXT") or DEFAULT_WEB_EXT)
    cmd = [bin_name, "--no-session", "--no-mcp", "--no-extensions"]
    if guard_ext.is_file():
        cmd.extend(["-e", str(guard_ext)])
    if role.web_access and web_ext.is_file():
        cmd.extend(["-e", str(web_ext)])
    if role.read_only:
        tools = "read,grep,find,ls"
        if role.web_access:
            tools += ",web_enable,web_search,fetch_content,get_search_content,source_check"
        cmd.extend(["--tools", tools])
    cmd.extend([
        "--provider",
        role.provider,
        "--model",
        role.model,
        "--thinking",
        role.effort,
        "--mode",
        "json",
        "-p",
        prompt,
    ])
    return cmd


def run_process_with_timeout(cmd: list[str], cwd: Path, timeout_s: int) -> tuple[int, str, str, bool]:
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    timed_out = False
    try:
        stdout, stderr = proc.communicate(timeout=timeout_s)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            stdout, stderr = proc.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            stdout, stderr = proc.communicate()
        rc = EXIT_TIMEOUT
    return rc, stdout, stderr, timed_out


def compose_prompt(
    role: RolePreset,
    raw_prompt: str,
    owned_paths: list[str],
    spec_path: Path | None,
    accept_cmd: str | None,
    review_run: str | None,
    max_searches: int,
) -> str:
    header: list[str] = [f"[worker-dispatch role={role.name}]"]
    if role.read_only:
        header.append("Read-only task: do NOT edit, create, or delete files.")
    else:
        header.append(f"Owned write scope (strict): {', '.join(owned_paths)}. Touch NOTHING outside these paths.")
    if spec_path:
        header.append(f"Locked spec file: {spec_path}")
    if accept_cmd:
        header.append(f"Acceptance check to pass: `{accept_cmd}`")
    if role.name == "research":
        header.append(
            f"Cap: at most {max_searches} web searches; call web_enable first if web tools are inactive. "
            "No answer: if no primary source settles a point, say so and stop."
        )
    if role.name == "review" and review_run:
        rdir = state_dir() / "runs" / review_run
        header.append(f"Target run to audit: {review_run} (receipt: {rdir / 'receipt.json'}, patch: {rdir / 'changes.patch'}).")
    header.append("")
    return "\n".join(header) + raw_prompt


def save_receipt(run_dir: Path, receipt: dict[str, Any]) -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)
    rpath = run_dir / "receipt.json"
    rpath.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    hpath = state_dir() / "history.jsonl"
    hpath.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        k: receipt.get(k)
        for k in (
            "run_id", "role", "status", "exit_code", "repo_root", "provider", "model",
            "effort", "tier", "service", "tokens", "duration_s", "changed_files",
            "needs_sol_review", "rerouted_to_paid", "started_at", "finished_at",
        )
    }
    with open(hpath, "a", encoding="utf-8") as f:
        f.write(json.dumps(summary) + "\n")
    return rpath


def cmd_preflight(args: argparse.Namespace) -> int:
    repo_root = None
    if args.repo:
        repo_root, _ = resolve_repo(args.repo)
    res = preflight_check(
        role_name=args.role,
        repo_root=str(repo_root) if repo_root else None,
        owned_paths=args.own or [],
        min_root_gb=args.min_root_gb,
        min_data_gb=args.min_data_gb,
        min_ram_gb=args.min_ram_gb,
        max_5h_pct=args.max_5h_pct,
        allow_stale_quota=args.allow_stale_quota,
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        status = "PASS" if res["ok"] else "BLOCKED"
        print(
            f"preflight {status}: /={res['disk_root_free_gb']}G "
            f"scratch={res['disk_scratch_free_gb']}G ram={res['ram_available_gb']}G "
            f"active={res['active_runs']}"
        )
        if res.get("quota") and res["quota"].get("five_hour_pct") is not None:
            q = res["quota"]
            print(f"  quota {q['service']}: 5h={q['five_hour_pct']}% weekly={q.get('weekly_pct')}%")
        for w in res["warnings"]:
            print(f"  WARN: {w}")
        for e in res["errors"]:
            print(f"  BLOCK: {e}")
    return EXIT_OK if res["ok"] else EXIT_ADMISSION


def validate_plan(
    plan_data: dict[str, Any],
    default_repo: str | None = None,
    min_root_gb: float = 2.0,
    min_data_gb: float = 10.0,
    min_ram_gb: float = 1.5,
    max_5h_pct: float = 80.0,
    max_quota_age_s: int = 2700,
    allow_stale_quota: bool = False,
) -> tuple[dict[str, Any], int]:
    """Validate a multi-wave worker split (or solo declaration) against live host/quota headroom."""
    schema_errors: list[str] = []
    ownership_errors: list[str] = []
    admission_errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(plan_data, dict):
        return (
            {"ok": False, "errors": ["plan JSON must be an object"], "warnings": []},
            EXIT_USAGE,
        )

    host = preflight_check(
        role_name=None,
        min_root_gb=min_root_gb,
        min_data_gb=min_data_gb,
        min_ram_gb=min_ram_gb,
        max_5h_pct=max_5h_pct,
        max_quota_age_s=max_quota_age_s,
        allow_stale_quota=allow_stale_quota,
    )
    admission_errors.extend(host["errors"])
    warnings.extend(host["warnings"])

    mode = str(plan_data.get("mode") or "waves").strip().lower()
    if mode == "solo":
        reason = str(plan_data.get("reason") or "").strip()
        if not reason:
            schema_errors.append("solo plan requires a non-empty 'reason'")
        errors = schema_errors + ownership_errors + admission_errors
        code = EXIT_USAGE if schema_errors else (EXIT_ADMISSION if admission_errors else EXIT_OK)
        return (
            {
                "ok": len(errors) == 0,
                "checked_at": now_iso(),
                "mode": "solo",
                "reason": reason,
                "host": {
                    "disk_root_free_gb": host["disk_root_free_gb"],
                    "disk_scratch_free_gb": host["disk_scratch_free_gb"],
                    "ram_available_gb": host["ram_available_gb"],
                    "active_runs": host["active_runs"],
                },
                "services": {},
                "waves": [],
                "errors": errors,
                "warnings": warnings,
            },
            code,
        )

    if mode != "waves":
        schema_errors.append(f"unknown plan mode '{mode}' (expected 'waves' or 'solo')")

    raw_waves = plan_data.get("waves")
    if not isinstance(raw_waves, list) or not raw_waves:
        schema_errors.append("plan requires a non-empty 'waves' list (or mode='solo' with 'reason')")
        raw_waves = []

    top_repo = default_repo or plan_data.get("repo")
    active = load_active_locks()
    seen_ids: set[str] = set()
    referenced_roles: set[str] = set()
    engineer_waves: list[tuple[int, str, Any]] = []
    review_waves: set[int] = set()
    parsed_waves: list[dict[str, Any]] = []

    for w_idx, raw_wave in enumerate(raw_waves):
        if not isinstance(raw_wave, dict):
            schema_errors.append(f"wave #{w_idx + 1} must be an object")
            continue
        wave_label = raw_wave.get("wave", w_idx + 1)
        raw_tasks = raw_wave.get("tasks")
        if not isinstance(raw_tasks, list) or not raw_tasks:
            schema_errors.append(f"wave {wave_label} requires a non-empty 'tasks' list")
            continue

        wave_tasks: list[dict[str, Any]] = []
        wave_role_counts: dict[str, int] = {}

        for t_idx, raw_task in enumerate(raw_tasks):
            if not isinstance(raw_task, dict):
                schema_errors.append(f"wave {wave_label} task #{t_idx + 1} must be an object")
                continue
            rname = str(raw_task.get("role") or "").strip()
            if rname not in ROLES:
                schema_errors.append(
                    f"wave {wave_label} task #{t_idx + 1}: unknown role '{rname}' "
                    f"(choices: {', '.join(sorted(ROLES))})"
                )
                continue
            role = ROLES[rname]
            tid = str(raw_task.get("id") or f"w{wave_label}-{rname}-{t_idx + 1}").strip()
            if tid in seen_ids:
                schema_errors.append(f"duplicate task id '{tid}'")
            seen_ids.add(tid)
            referenced_roles.add(rname)
            wave_role_counts[rname] = wave_role_counts.get(rname, 0) + 1

            raw_own = raw_task.get("own")
            if raw_own is None:
                owned: list[str] = []
            elif isinstance(raw_own, list) and all(isinstance(x, str) for x in raw_own):
                owned = [normalize_rel(p) for p in raw_own if normalize_rel(p)]
            else:
                schema_errors.append(f"task '{tid}': 'own' must be a list of path strings")
                owned = []

            if role.requires_own and not owned:
                ownership_errors.append(f"task '{tid}' (role={rname}) requires non-empty 'own' paths")
            if role.read_only and owned:
                ownership_errors.append(f"read-only task '{tid}' (role={rname}) forbids 'own' paths")

            spec_val = raw_task.get("spec")
            if role.requires_spec:
                spec_ok = (spec_val is True) or (isinstance(spec_val, str) and bool(spec_val.strip()))
                if not spec_ok:
                    schema_errors.append(
                        f"task '{tid}' (role={rname}) requires 'spec' (spec path or true)"
                    )

            if "timeout" in raw_task:
                tv = raw_task["timeout"]
                if not isinstance(tv, int) or isinstance(tv, bool) or tv <= 0:
                    schema_errors.append(f"task '{tid}': 'timeout' must be a positive integer")
            if "max_searches" in raw_task:
                ms = raw_task["max_searches"]
                if not isinstance(ms, int) or isinstance(ms, bool) or ms <= 0:
                    schema_errors.append(f"task '{tid}': 'max_searches' must be a positive integer")

            repo_raw = raw_task.get("repo") or top_repo
            repo_key = str(Path(str(repo_raw)).expanduser().resolve()) if repo_raw else "<default>"

            if role.needs_sol_review:
                engineer_waves.append((w_idx, tid, wave_label))
            if rname == "review":
                review_waves.add(w_idx)

            wave_tasks.append({
                "id": tid,
                "role": rname,
                "model": f"{role.model}:{role.effort}",
                "service": role.service,
                "tier": role.tier,
                "repo": repo_key,
                "own": owned,
                "read_only": role.read_only,
                "web_access": role.web_access,
                "timeout": raw_task.get("timeout", role.default_timeout),
                "max_searches": raw_task.get("max_searches") if rname == "research" else None,
            })

        # Per-wave role concurrency cap
        for rname, cnt in sorted(wave_role_counts.items()):
            cap = ROLES[rname].max_concurrency
            if cnt > cap:
                admission_errors.append(
                    f"wave {wave_label} schedules {cnt} '{rname}' tasks > cap {cap}"
                )
            elif w_idx == 0:
                live_cnt = sum(1 for a in active if a.get("role") == rname)
                if live_cnt + cnt > cap:
                    warnings.append(
                        f"wave {wave_label} schedules {cnt} '{rname}' tasks while {live_cnt} already active (cap {cap})"
                    )

        # Per-wave disjoint ownership check
        for i in range(len(wave_tasks)):
            t1 = wave_tasks[i]
            if not t1["own"]:
                continue
            for j in range(i + 1, len(wave_tasks)):
                t2 = wave_tasks[j]
                if not t2["own"] or t1["repo"] != t2["repo"]:
                    continue
                for p1 in t1["own"]:
                    for p2 in t2["own"]:
                        if patterns_overlap(p1, p2):
                            ownership_errors.append(
                                f"wave {wave_label} ownership overlap: '{t1['id']}' ('{p1}') "
                                f"overlaps '{t2['id']}' ('{p2}')"
                            )
            if w_idx == 0 and t1["repo"] != "<default>":
                for lock in active:
                    if lock.get("repo_root") != t1["repo"]:
                        continue
                    for existing in lock.get("owned_paths") or []:
                        for req in t1["own"]:
                            if patterns_overlap(existing, req):
                                warnings.append(
                                    f"wave {wave_label} task '{t1['id']}' ('{req}') overlaps active run "
                                    f"{lock.get('run_id')} ('{existing}')"
                                )

        parsed_waves.append({"wave": wave_label, "tasks": wave_tasks})

    # Engineer patches require a downstream review task in a later wave
    for w_idx, tid, wave_label in engineer_waves:
        if not any(rw > w_idx for rw in review_waves):
            schema_errors.append(
                f"engineer task '{tid}' (wave {wave_label}) requires a downstream 'review' task in a later wave"
            )

    # Live service quota & free-cooldown check across every referenced service
    services_report: dict[str, Any] = {}
    referenced_services = sorted({ROLES[r].service for r in referenced_roles})
    for svc in referenced_services:
        if svc == "opencode-free":
            cd = read_free_cooldown()
            services_report[svc] = {"tier": "free", "cooldown": cd}
            if cd:
                admission_errors.append(
                    f"free pool in 429 cooldown for {cd['remaining_s']}s "
                    f"(until {cd['retry_after_iso']}; pause, never switch routes silently)"
                )
        else:
            q = service_quota_snapshot(svc)
            if not q:
                services_report[svc] = {"tier": "paid_subscription", "present": False}
                admission_errors.append(f"no live quota reading for service '{svc}' in {quota_file()}")
                continue
            pct5 = q.get("five_hour_pct")
            headroom = round(max_5h_pct - pct5, 1) if isinstance(pct5, (int, float)) else None
            services_report[svc] = {
                "tier": "paid_subscription",
                "five_hour_pct": pct5,
                "weekly_pct": q.get("weekly_pct"),
                "headroom_below_cap_pct": headroom,
                "limit_reached": bool(q.get("limit_reached")),
                "ts": q.get("ts"),
            }
            ts_epoch = parse_iso_ts(q.get("ts"))
            if ts_epoch is not None and (time.time() - ts_epoch) > max_quota_age_s:
                msg = f"quota reading for '{svc}' is stale ({int(time.time() - ts_epoch)}s old)"
                if allow_stale_quota:
                    warnings.append(msg)
                else:
                    admission_errors.append(msg)
            if q.get("limit_reached"):
                admission_errors.append(f"service '{svc}' reports limit_reached=true")
            elif isinstance(pct5, (int, float)) and pct5 >= max_5h_pct:
                admission_errors.append(f"service '{svc}' 5h quota {pct5}% >= cap {max_5h_pct}%")
            elif isinstance(headroom, (int, float)) and headroom <= 30.0:
                warnings.append(
                    f"service '{svc}' tight 5h headroom: {pct5}% used ({headroom}% below {max_5h_pct}% cap); "
                    f"bound concurrency/searches"
                )

    errors = schema_errors + ownership_errors + admission_errors
    if schema_errors:
        code = EXIT_USAGE
    elif ownership_errors:
        code = EXIT_OWNERSHIP
    elif admission_errors:
        code = EXIT_ADMISSION
    else:
        code = EXIT_OK

    return (
        {
            "ok": len(errors) == 0,
            "checked_at": now_iso(),
            "mode": "waves",
            "host": {
                "disk_root_free_gb": host["disk_root_free_gb"],
                "disk_scratch_free_gb": host["disk_scratch_free_gb"],
                "ram_available_gb": host["ram_available_gb"],
                "active_runs": host["active_runs"],
            },
            "services": services_report,
            "waves": parsed_waves,
            "errors": errors,
            "warnings": warnings,
        },
        code,
    )


def cmd_plan(args: argparse.Namespace) -> int:
    if args.solo:
        plan_data: dict[str, Any] = {"mode": "solo", "reason": args.solo}
    elif args.file:
        p = Path(args.file).expanduser().resolve()
        if not p.is_file():
            print(f"error: plan file not found: {p}", file=sys.stderr)
            return EXIT_USAGE
        try:
            plan_data = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as exc:
            print(f"error: invalid plan JSON: {exc}", file=sys.stderr)
            return EXIT_USAGE
    elif args.stdin:
        raw = sys.stdin.read()
        try:
            plan_data = json.loads(raw)
        except ValueError as exc:
            print(f"error: invalid plan JSON on stdin: {exc}", file=sys.stderr)
            return EXIT_USAGE
    else:
        print(
            "error: pass --file <plan.json>, --stdin, or --solo '<reason>'",
            file=sys.stderr,
        )
        return EXIT_USAGE

    res, code = validate_plan(
        plan_data,
        default_repo=args.repo,
        min_root_gb=args.min_root_gb,
        min_data_gb=args.min_data_gb,
        min_ram_gb=args.min_ram_gb,
        max_5h_pct=args.max_5h_pct,
        allow_stale_quota=args.allow_stale_quota,
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        status = "PASS" if res["ok"] else "BLOCKED"
        h = res["host"]
        print(
            f"plan {status} ({res['mode']}): /={h['disk_root_free_gb']}G "
            f"scratch={h['disk_scratch_free_gb']}G ram={h['ram_available_gb']}G "
            f"active={h['active_runs']}"
        )
        if res["mode"] == "solo":
            print(f"  solo: {res.get('reason')}")
        for svc, info in sorted((res.get("services") or {}).items()):
            if info.get("tier") == "free":
                print(f"  service {svc}: free cooldown={bool(info.get('cooldown'))}")
            elif info.get("five_hour_pct") is not None:
                print(
                    f"  service {svc}: 5h={info['five_hour_pct']}% "
                    f"(headroom={info['headroom_below_cap_pct']}%) weekly={info.get('weekly_pct')}%"
                )
        for w in res.get("waves") or []:
            print(f"  wave {w['wave']}:")
            for t in w["tasks"]:
                scope = ", ".join(t["own"]) if t["own"] else "read-only"
                print(f"    - {t['id']} [{t['role']} {t['model']}] ({scope})")
        for w in res["warnings"]:
            print(f"  WARN: {w}")
        for e in res["errors"]:
            print(f"  BLOCK: {e}")
    return code


def cmd_run(args: argparse.Namespace) -> int:
    role = ROLES[args.role]
    owned = [normalize_rel(p) for p in (args.own or []) if normalize_rel(p)]

    if role.requires_own and not owned:
        print(f"error: role '{role.name}' requires at least one --own path/glob", file=sys.stderr)
        return EXIT_USAGE
    if role.read_only and owned:
        print(f"error: read-only role '{role.name}' forbids --own write paths", file=sys.stderr)
        return EXIT_USAGE
    spec_path = Path(args.spec).expanduser().resolve() if args.spec else None
    if spec_path and not spec_path.is_file():
        print(f"error: --spec file not found: {spec_path}", file=sys.stderr)
        return EXIT_USAGE
    if role.requires_spec and not (spec_path or args.prompt_file):
        print(
            "error: role 'engineer' (claude-opus-5-5) requires a locked --spec or --prompt-file",
            file=sys.stderr,
        )
        return EXIT_USAGE
    if role.requires_spec and not args.accept_cmd and not args.allow_no_accept:
        print(
            "error: role 'engineer' requires --accept-cmd '<test command>' (or explicit --allow-no-accept)",
            file=sys.stderr,
        )
        return EXIT_USAGE

    raw_prompt = args.prompt
    if args.prompt_file:
        raw_prompt = Path(args.prompt_file).expanduser().read_text(encoding="utf-8")
    if not raw_prompt or not raw_prompt.strip():
        print("error: prompt is empty", file=sys.stderr)
        return EXIT_USAGE

    repo_root, head_sha = resolve_repo(args.repo)
    base_ref = args.ref or head_sha

    pre = preflight_check(
        role_name=role.name,
        repo_root=str(repo_root),
        owned_paths=owned,
        min_root_gb=args.min_root_gb,
        min_data_gb=args.min_data_gb,
        min_ram_gb=args.min_ram_gb,
        max_5h_pct=args.max_5h_pct,
        allow_stale_quota=args.allow_stale_quota,
    )
    if not pre["ok"]:
        is_429 = pre.get("free_cooldown") is not None
        out = {
            "status": "rate_limited_429" if is_429 else "admission_blocked",
            "role": role.name,
            "rerouted_to_paid": False,
            "preflight": pre,
        }
        print(json.dumps(out, indent=2) if args.json else f"BLOCKED: {'; '.join(pre['errors'])}")
        return EXIT_RATE_LIMITED if is_429 else EXIT_ADMISSION

    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{role.name}-{uuid.uuid4().hex[:6]}"
    clone_dir = scratch_root() / f"wd-{run_id}"
    run_dir = state_dir() / "runs" / run_id
    lock_path = active_dir() / f"{run_id}.json"
    timeout_s = args.timeout or role.default_timeout
    full_prompt = compose_prompt(role, raw_prompt, owned, spec_path, args.accept_cmd, args.review_run, args.max_searches)
    cmd = build_worker_command(role, full_prompt)

    if args.dry_run:
        preview = {
            "dry_run": True,
            "run_id": run_id,
            "role": role.name,
            "repo_root": str(repo_root),
            "base_ref": base_ref,
            "clone_dir": str(clone_dir),
            "owned_paths": owned,
            "timeout_s": timeout_s,
            "command_redacted": cmd[:-1] + ["<prompt>"],
            "preflight": pre,
        }
        print(json.dumps(preview, indent=2))
        return EXIT_OK

    started_at = now_iso()
    t0 = time.monotonic()
    quota_before = pre.get("quota")
    active_dir().mkdir(parents=True, exist_ok=True)
    lock_path.write_text(
        json.dumps(
            {
                "run_id": run_id,
                "pid": os.getpid(),
                "role": role.name,
                "repo_root": str(repo_root),
                "owned_paths": owned,
                "clone_dir": str(clone_dir),
                "started_at": started_at,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    base_sha = base_ref
    clone_cleaned = False
    try:
        base_sha = clone_isolated(
            repo_root,
            base_ref,
            clone_dir,
            create_branch=None if role.read_only else f"wd/{run_id}",
        )
        rc, stdout, stderr, timed_out = run_process_with_timeout(cmd, clone_dir, timeout_s)
        duration_s = round(time.monotonic() - t0, 2)
        run_dir.mkdir(parents=True, exist_ok=True)
        stdout_path = run_dir / "stdout.log"
        stderr_path = run_dir / "stderr.log"
        stdout_path.write_text(stdout, encoding="utf-8")
        stderr_path.write_text(stderr, encoding="utf-8")

        combined = stdout + ("\n" + stderr if stderr else "")
        tokens: dict[str, int] | None = None
        response_text = ""
        provider_err: str | None = None
        if role.cli == "opencode":
            tokens, response_text = parse_opencode_output(stdout)
        else:
            tokens, response_text, provider_err = parse_pi_output(stdout)

        response_path = run_dir / "response.txt"
        response_path.write_text(response_text, encoding="utf-8")

        rate_limited = role.tier == "free" and detect_free_429(combined, rc)
        retry_after_ms = parse_retry_after_ms(combined) if rate_limited else None
        if rate_limited:
            write_free_cooldown(retry_after_ms, run_id, stderr or stdout[:300])

        changed_files, patch_text = collect_changes(clone_dir, base_sha)
        out_of_scope: list[str] = []
        if role.read_only:
            out_of_scope = list(changed_files)
        else:
            out_of_scope = [f for f in changed_files if not any(path_matches_pattern(f, pat) for pat in owned)]
        ownership_ok = len(out_of_scope) == 0

        patch_path: Path | None = None
        if patch_text and ownership_ok and not role.read_only:
            patch_path = run_dir / "changes.patch"
            patch_path.write_text(patch_text, encoding="utf-8")

        accept_rc: int | None = None
        accept_out = ""
        if args.accept_cmd and not timed_out and not rate_limited and rc == 0 and ownership_ok:
            ares = subprocess.run(
                args.accept_cmd,
                shell=True,
                cwd=clone_dir,
                capture_output=True,
                text=True,
                timeout=min(timeout_s, 300),
            )
            accept_rc = ares.returncode
            accept_out = (ares.stdout + "\n" + ares.stderr).strip()[:4000]

        if rate_limited:
            status, exit_out = "rate_limited_429", EXIT_RATE_LIMITED
        elif timed_out:
            status, exit_out = "timeout", EXIT_TIMEOUT
        elif not ownership_ok:
            status, exit_out = "ownership_violation", EXIT_OWNERSHIP
        elif rc != 0 or provider_err:
            status, exit_out = "failed", EXIT_FAILED
        elif accept_rc is not None and accept_rc != 0:
            status, exit_out = "accept_failed", EXIT_FAILED
        else:
            status, exit_out = "ok", EXIT_OK

        # Automatic cleanup: always clean read-only clones, failed/429/timeout/no-change clones.
        should_clean = (
            not args.keep_clone
            and (role.read_only or status in ("rate_limited_429", "timeout", "failed") or not changed_files)
        )
        if should_clean and clone_dir.exists():
            shutil.rmtree(clone_dir, ignore_errors=True)
            clone_cleaned = True

        quota_after = service_quota_snapshot(role.service)
        receipt: dict[str, Any] = {
            "run_id": run_id,
            "role": role.name,
            "status": status,
            "exit_code": exit_out,
            "worker_exit_code": rc,
            "repo_root": str(repo_root),
            "base_sha": base_sha,
            "clone_dir": str(clone_dir),
            "clone_cleaned": clone_cleaned,
            "owned_paths": owned,
            "provider": role.provider,
            "model": role.model,
            "effort": role.effort,
            "tier": role.tier,
            "service": role.service,
            "tokens": tokens,
            "quota_before": quota_before,
            "quota_after": quota_after,
            "quota_delta": quota_delta(quota_before, quota_after),
            "preflight": {
                "disk_root_free_gb": pre["disk_root_free_gb"],
                "disk_scratch_free_gb": pre["disk_scratch_free_gb"],
                "ram_available_gb": pre["ram_available_gb"],
            },
            "retry_after_ms": retry_after_ms,
            "rerouted_to_paid": False,
            "provider_error": provider_err,
            "changed_files": changed_files,
            "out_of_scope_files": out_of_scope,
            "ownership_ok": ownership_ok,
            "patch_path": str(patch_path) if patch_path else None,
            "accept_cmd": args.accept_cmd,
            "accept_rc": accept_rc,
            "accept_output": accept_out[:1000] if accept_out else "",
            "needs_sol_review": role.needs_sol_review,
            "review_target_run": args.review_run,
            "duration_s": duration_s,
            "started_at": started_at,
            "finished_at": now_iso(),
            "stdout_log": str(stdout_path),
            "stderr_log": str(stderr_path),
            "response_path": str(response_path),
            "response_excerpt": response_text[:600],
            "command_redacted": cmd[:-1] + ["<prompt>"],
        }
        rpath = save_receipt(run_dir, receipt)
        if args.json:
            print(json.dumps(receipt, indent=2))
        else:
            tok_total = tokens["total"] if tokens else "unknown"
            print(
                f"{run_id} [{role.name}] {status} (rc={exit_out}, {duration_s}s, "
                f"model={role.provider}/{role.model}:{role.effort}, tier={role.tier}, tokens={tok_total})"
            )
            print(f"  receipt: {rpath}")
            if changed_files:
                print(f"  changed ({len(changed_files)}): {', '.join(changed_files[:10])}")
            if out_of_scope:
                print(f"  OUT OF SCOPE: {', '.join(out_of_scope)}")
            if role.needs_sol_review and status == "ok" and patch_path:
                print(
                    f"  next: worker-dispatch run --role review --repo {repo_root} "
                    f"--review-run {run_id} --prompt 'Audit patch for bugs and spec compliance.'"
                )
        return exit_out
    finally:
        lock_path.unlink(missing_ok=True)


def load_receipt(run_id: str) -> tuple[Path, dict[str, Any]]:
    rpath = state_dir() / "runs" / run_id / "receipt.json"
    if not rpath.is_file():
        raise FileNotFoundError(f"receipt not found for run_id '{run_id}': {rpath}")
    return rpath, json.loads(rpath.read_text(encoding="utf-8"))


def cmd_apply(args: argparse.Namespace) -> int:
    rpath, rec = load_receipt(args.run_id)
    if rec.get("status") != "ok":
        print(f"error: run {args.run_id} has status '{rec.get('status')}', refusing apply", file=sys.stderr)
        return EXIT_FAILED
    if not rec.get("ownership_ok"):
        print(f"error: run {args.run_id} failed ownership check", file=sys.stderr)
        return EXIT_OWNERSHIP
    patch_str = rec.get("patch_path")
    if not patch_str or not Path(patch_str).is_file():
        print(f"error: run {args.run_id} has no patch to apply", file=sys.stderr)
        return EXIT_FAILED

    if rec.get("needs_sol_review") and not args.force:
        if not args.reviewed_by:
            print(
                f"error: engineer run {args.run_id} requires Sol review before landing "
                f"(--reviewed-by <review_run_id> or explicit --force)",
                file=sys.stderr,
            )
            return EXIT_ADMISSION
        _, rev = load_receipt(args.reviewed_by)
        if rev.get("role") != "review" or rev.get("status") != "ok":
            print(
                f"error: review run {args.reviewed_by} is not a passing 'review' receipt "
                f"(role={rev.get('role')}, status={rev.get('status')})",
                file=sys.stderr,
            )
            return EXIT_ADMISSION

    repo_root = Path(rec["repo_root"])
    changed = rec.get("changed_files") or []
    dirty = git_run(["status", "--porcelain", "--", *changed], cwd=repo_root).stdout.strip()
    if dirty:
        print(f"error: target repo has uncommitted changes in owned files:\n{dirty}", file=sys.stderr)
        return EXIT_FAILED

    ap = git_run(["apply", "--3way", patch_str], cwd=repo_root, check=False)
    if ap.returncode != 0:
        print(f"error: git apply failed:\n{ap.stderr}", file=sys.stderr)
        return EXIT_FAILED

    accept_cmd = args.accept_cmd or rec.get("accept_cmd")
    if accept_cmd:
        ares = subprocess.run(accept_cmd, shell=True, cwd=repo_root, capture_output=True, text=True, timeout=300)
        if ares.returncode != 0:
            print(f"error: post-apply acceptance check failed (rc={ares.returncode}):\n{ares.stderr[:1000]}", file=sys.stderr)
            return EXIT_FAILED

    clone_dir = Path(rec.get("clone_dir") or "")
    cleaned = False
    if not args.keep_clone and clone_dir and clone_dir.exists():
        shutil.rmtree(clone_dir, ignore_errors=True)
        cleaned = True

    rec["applied_at"] = now_iso()
    rec["reviewed_by"] = args.reviewed_by
    rec["apply_forced"] = bool(args.force)
    if cleaned:
        rec["clone_cleaned"] = True
    rpath.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")

    out = {"ok": True, "run_id": args.run_id, "applied_files": changed, "clone_cleaned": cleaned}
    print(json.dumps(out, indent=2) if args.json else f"applied {args.run_id} ({len(changed)} files); clone_cleaned={cleaned}")
    return EXIT_OK


def cmd_clean(args: argparse.Namespace) -> int:
    removed: list[str] = []
    if args.run_id:
        rpath, rec = load_receipt(args.run_id)
        cdir = Path(rec.get("clone_dir") or "")
        if cdir.exists():
            shutil.rmtree(cdir, ignore_errors=True)
            removed.append(str(cdir))
        rec["clone_cleaned"] = True
        rpath.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    elif args.all_stale:
        active_clones = {str(a.get("clone_dir")) for a in load_active_locks()}
        cutoff = time.time() - (args.max_age_hours * 3600)
        sroot = scratch_root()
        if sroot.is_dir():
            for p in sorted(sroot.glob("wd-*")):
                if str(p) in active_clones:
                    continue
                try:
                    if p.stat().st_mtime <= cutoff:
                        shutil.rmtree(p, ignore_errors=True)
                        removed.append(str(p))
                except OSError:
                    continue
    else:
        print("error: specify RUN_ID or --all-stale", file=sys.stderr)
        return EXIT_USAGE
    out = {"ok": True, "removed": removed}
    print(json.dumps(out, indent=2) if args.json else f"cleaned {len(removed)} scratch clone(s)")
    return EXIT_OK


def cmd_status(args: argparse.Namespace) -> int:
    if args.run_id:
        _, rec = load_receipt(args.run_id)
        print(json.dumps(rec, indent=2))
        return EXIT_OK
    active = load_active_locks()
    hpath = state_dir() / "history.jsonl"
    recent: list[dict[str, Any]] = []
    if hpath.is_file():
        lines = [l for l in hpath.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
        for l in lines[-args.limit:]:
            try:
                recent.append(json.loads(l))
            except ValueError:
                continue
    out = {"active": active, "free_cooldown": read_free_cooldown(), "recent": recent}
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        print(f"active: {len(active)} | free_cooldown: {bool(out['free_cooldown'])}")
        for r in recent:
            print(f"  {r.get('run_id')} [{r.get('role')}] {r.get('status')} {r.get('model')}:{r.get('effort')} ({r.get('duration_s')}s)")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="worker-dispatch", description="Cross-project headless worker dispatcher (coordinate in code).")
    sub = p.add_subparsers(dest="cmd", required=True)

    pf = sub.add_parser("preflight", help="Check disk, RAM, live quota, and active locks.")
    pf.add_argument("--role", choices=sorted(ROLES))
    pf.add_argument("--repo")
    pf.add_argument("--own", action="append", default=[])
    pf.add_argument("--min-root-gb", type=float, default=2.0)
    pf.add_argument("--min-data-gb", type=float, default=10.0)
    pf.add_argument("--min-ram-gb", type=float, default=1.5)
    pf.add_argument("--max-5h-pct", type=float, default=80.0)
    pf.add_argument("--allow-stale-quota", action="store_true")
    pf.add_argument("--json", action="store_true")
    pf.set_defaults(func=cmd_preflight)

    pl = sub.add_parser("plan", help="Read-only validation of a wave worker split (or solo plan) against live quotas and disjoint --own.")
    pl.add_argument("--file", help="Path to plan JSON file.")
    pl.add_argument("--stdin", action="store_true", help="Read plan JSON from stdin.")
    pl.add_argument("--solo", help="Validate a solo (no worker split) declaration with reason.")
    pl.add_argument("--repo", help="Default repo path if omitted in tasks.")
    pl.add_argument("--min-root-gb", type=float, default=2.0)
    pl.add_argument("--min-data-gb", type=float, default=10.0)
    pl.add_argument("--min-ram-gb", type=float, default=1.5)
    pl.add_argument("--max-5h-pct", type=float, default=80.0)
    pl.add_argument("--allow-stale-quota", action="store_true")
    pl.add_argument("--json", action="store_true")
    pl.set_defaults(func=cmd_plan)

    rn = sub.add_parser("run", help="Dispatch one isolated worker with role preset and structured receipt.")
    rn.add_argument("--role", required=True, choices=sorted(ROLES))
    rn.add_argument("--repo", required=True)
    rn.add_argument("--prompt")
    rn.add_argument("--prompt-file")
    rn.add_argument("--spec")
    rn.add_argument("--own", action="append", default=[])
    rn.add_argument("--accept-cmd")
    rn.add_argument("--allow-no-accept", action="store_true")
    rn.add_argument("--review-run")
    rn.add_argument("--timeout", type=int)
    rn.add_argument("--max-searches", type=int, default=20)
    rn.add_argument("--ref")
    rn.add_argument("--min-root-gb", type=float, default=2.0)
    rn.add_argument("--min-data-gb", type=float, default=10.0)
    rn.add_argument("--min-ram-gb", type=float, default=1.5)
    rn.add_argument("--max-5h-pct", type=float, default=80.0)
    rn.add_argument("--allow-stale-quota", action="store_true")
    rn.add_argument("--keep-clone", action="store_true")
    rn.add_argument("--dry-run", action="store_true")
    rn.add_argument("--json", action="store_true")
    rn.set_defaults(func=cmd_run)

    ap = sub.add_parser("apply", help="Apply a passing worker patch to its repo and clean the scratch clone.")
    ap.add_argument("run_id")
    ap.add_argument("--reviewed-by")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--accept-cmd")
    ap.add_argument("--keep-clone", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.set_defaults(func=cmd_apply)

    cl = sub.add_parser("clean", help="Delete one run's scratch clone or stale inactive clones.")
    cl.add_argument("run_id", nargs="?")
    cl.add_argument("--all-stale", action="store_true")
    cl.add_argument("--max-age-hours", type=float, default=24.0)
    cl.add_argument("--json", action="store_true")
    cl.set_defaults(func=cmd_clean)

    st = sub.add_parser("status", help="Show active workers, cooldown, and recent receipts.")
    st.add_argument("run_id", nargs="?")
    st.add_argument("--limit", type=int, default=15)
    st.add_argument("--json", action="store_true")
    st.set_defaults(func=cmd_status)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    raise SystemExit(main())
