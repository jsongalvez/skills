#!/usr/bin/env python3
"""Portable cross-project headless worker dispatch harness.

Enforces deterministic swarm coordination in code (stdlib Python only):
  1. Externalized config (`~/.config/worker-dispatch/config.json`, portable defaults):
     role presets (including explicit `grunt` opencode-free and `grunt-openrouter`
     OpenRouter `:free` options — never silent cross-pool rerouting), scratch root,
     quota file, and extension paths.
  2. Pre-flight admission & wave planning: disk/RAM, live 5h quota cap, free-tier
     429 cooldown, role concurrency caps, disjoint `--own` locks, and prompt-cache
     prefix ordering (`--batch-order prefix`) with TTL/model-swap warnings.
  3. Isolated `git clone -q --shared` under scratch root (never git worktrees) with
     post-run ownership audit, `cache_hit_ratio` receipts, and clean cleanup.
  4. Shared call-boundary quota ledger (`meter`) using `fcntl.flock`, exported via
     `WD_QUOTA_LEDGER` + `WD_RUN_ID` to nested batches (exit 75 on exhaustion).
  5. Explicit child stop-scope (`attached | detached-with-deadline`) with
     `systemd-run --user --scope` when available and `stop <run_id|wave_id>`
     sweeping detached `nohup`/`setsid` grandchildren via env-tag scan + clones.
  6. Atomic steering control gate (`control.json`: paused / stop / approval).
"""
from __future__ import annotations

import argparse
import fcntl
import fnmatch
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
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

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_FILE = Path.home() / ".config" / "worker-dispatch" / "config.json"
DEFAULT_STATE_DIR = Path.home() / ".local" / "state" / "worker-dispatch"
DEFAULT_SCRATCH_ROOT = Path(tempfile.gettempdir()) / "worker-dispatch-scratch"
DEFAULT_QUOTA_FILE = Path.home() / ".local" / "state" / "worker-dispatch" / "quota-readings.jsonl"
DEFAULT_GUARD_EXT = REPO_ROOT / "runtime" / "adapters" / "pi-policy.ts"
DEFAULT_WEB_EXT = Path.home() / ".pi" / "agent" / "npm" / "node_modules" / "pi-web-access" / "index.ts"

FREE_SERVICES = frozenset({"opencode-free", "openrouter-free"})
STOP_SCOPES = ("attached", "detached-with-deadline")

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
    service: str  # "opencode-free" | "openrouter-free" | "claude" | "plus" | custom
    read_only: bool
    web_access: bool
    max_concurrency: int
    default_timeout: int
    requires_own: bool
    requires_spec: bool
    needs_sol_review: bool


DEFAULT_ROLES: dict[str, RolePreset] = {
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
    "grunt-openrouter": RolePreset(
        name="grunt-openrouter",
        cli="opencode",
        provider="openrouter",
        model="openrouter/deepseek/deepseek-r1:free",
        effort="medium",
        tier="free",
        service="openrouter-free",
        read_only=False,
        web_access=False,
        max_concurrency=2,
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

ROLES: dict[str, RolePreset] = dict(DEFAULT_ROLES)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def config_file() -> Path:
    return Path(os.environ.get("WD_CONFIG") or DEFAULT_CONFIG_FILE).expanduser()


def load_user_config() -> dict[str, Any]:
    path = config_file()
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def load_roles() -> dict[str, RolePreset]:
    roles = dict(DEFAULT_ROLES)
    cfg = load_user_config()
    raw_roles = cfg.get("roles")
    if isinstance(raw_roles, dict):
        for name, spec in raw_roles.items():
            if not isinstance(spec, dict):
                continue
            base = roles.get(name)
            try:
                roles[name] = RolePreset(
                    name=name,
                    cli=str(spec.get("cli", base.cli if base else "pi")),
                    provider=str(spec.get("provider", base.provider if base else "")),
                    model=str(spec.get("model", base.model if base else "")),
                    effort=str(spec.get("effort", base.effort if base else "medium")),
                    tier=str(spec.get("tier", base.tier if base else "paid_subscription")),
                    service=str(spec.get("service", base.service if base else "plus")),
                    read_only=bool(spec.get("read_only", base.read_only if base else False)),
                    web_access=bool(spec.get("web_access", base.web_access if base else False)),
                    max_concurrency=int(spec.get("max_concurrency", base.max_concurrency if base else 2)),
                    default_timeout=int(spec.get("default_timeout", base.default_timeout if base else 600)),
                    requires_own=bool(spec.get("requires_own", base.requires_own if base else True)),
                    requires_spec=bool(spec.get("requires_spec", base.requires_spec if base else False)),
                    needs_sol_review=bool(spec.get("needs_sol_review", base.needs_sol_review if base else False)),
                )
            except (TypeError, ValueError):
                continue
    return roles


def state_dir() -> Path:
    if os.environ.get("WD_STATE_DIR"):
        return Path(os.environ["WD_STATE_DIR"]).expanduser()
    cfg = load_user_config()
    if isinstance(cfg.get("state_dir"), str) and cfg["state_dir"].strip():
        return Path(cfg["state_dir"]).expanduser()
    return DEFAULT_STATE_DIR


def scratch_root() -> Path:
    if os.environ.get("WD_SCRATCH_ROOT"):
        return Path(os.environ["WD_SCRATCH_ROOT"]).expanduser()
    cfg = load_user_config()
    if isinstance(cfg.get("scratch_root"), str) and cfg["scratch_root"].strip():
        return Path(cfg["scratch_root"]).expanduser()
    return DEFAULT_SCRATCH_ROOT


def quota_file() -> Path:
    if os.environ.get("WD_QUOTA_FILE"):
        return Path(os.environ["WD_QUOTA_FILE"]).expanduser()
    cfg = load_user_config()
    if isinstance(cfg.get("quota_file"), str) and cfg["quota_file"].strip():
        return Path(cfg["quota_file"]).expanduser()
    return DEFAULT_QUOTA_FILE


def guard_ext_path() -> Path:
    if os.environ.get("WD_GUARD_EXT"):
        return Path(os.environ["WD_GUARD_EXT"]).expanduser()
    cfg = load_user_config()
    if isinstance(cfg.get("guard_ext"), str) and cfg["guard_ext"].strip():
        return Path(cfg["guard_ext"]).expanduser()
    return DEFAULT_GUARD_EXT


def web_ext_path() -> Path:
    if os.environ.get("WD_WEB_EXT"):
        return Path(os.environ["WD_WEB_EXT"]).expanduser()
    cfg = load_user_config()
    if isinstance(cfg.get("web_ext"), str) and cfg["web_ext"].strip():
        return Path(cfg["web_ext"]).expanduser()
    return DEFAULT_WEB_EXT


def ledger_path(explicit: str | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser()
    if os.environ.get("WD_QUOTA_LEDGER"):
        return Path(os.environ["WD_QUOTA_LEDGER"]).expanduser()
    return state_dir() / "quota-budget.json"


def control_path(explicit: str | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser()
    if os.environ.get("WD_CONTROL_FILE"):
        return Path(os.environ["WD_CONTROL_FILE"]).expanduser()
    return state_dir() / "control.json"


def atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


# ---------------------------------------------------------------- host & quota readings

def read_mem_available_gb() -> float:
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    kb = int(line.split()[1])
                    return round(kb / (1024 * 1024), 2)
    except OSError:
        return -1.0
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
    if service in FREE_SERVICES:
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


# ---------------------------------------------------------------- free cooldown (per service)

def cooldown_file(service: str = "opencode-free") -> Path:
    if service == "opencode-free":
        return state_dir() / "free-cooldown.json"
    safe = re.sub(r"[^a-zA-Z0-9._-]", "_", service)
    return state_dir() / f"free-cooldown-{safe}.json"


def read_free_cooldown(service: str = "opencode-free", now_ts: float | None = None) -> dict[str, Any] | None:
    cf = cooldown_file(service)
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


def write_free_cooldown(
    retry_after_ms: int | None, run_id: str, reason: str, service: str = "opencode-free"
) -> dict[str, Any]:
    delay_s = max(60.0, (retry_after_ms / 1000.0) if retry_after_ms and retry_after_ms > 0 else 600.0)
    until = time.time() + delay_s
    payload = {
        "service": service,
        "run_id": run_id,
        "recorded_at": now_iso(),
        "retry_after_ms": int(delay_s * 1000),
        "retry_after_epoch": until,
        "retry_after_iso": datetime.fromtimestamp(until, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reason": reason[:300],
    }
    atomic_write_json(cooldown_file(service), payload)
    return payload


# ---------------------------------------------------------------- shared call-boundary quota meter (Seed 1)

def _with_ledger_lock(path: Path, fn):
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_file = path.with_suffix(path.suffix + ".lock")
    with open(lock_file, "a+", encoding="utf-8") as lf:
        fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            return fn(path)
        finally:
            fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


def meter_init(
    path: Path,
    *,
    max_calls: int,
    max_5h_pct: float = 80.0,
    wave_id: str | None = None,
    service: str | None = None,
) -> dict[str, Any]:
    def _op(p: Path) -> dict[str, Any]:
        data = {
            "wave_id": wave_id or f"wave-{uuid.uuid4().hex[:8]}",
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "max_calls": int(max_calls),
            "used_calls": 0,
            "max_5h_pct": float(max_5h_pct),
            "service": service,
            "acquisitions": [],
        }
        atomic_write_json(p, data)
        return data
    return _with_ledger_lock(path, _op)


def meter_status(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def meter_acquire(
    path: Path,
    *,
    calls: int = 1,
    run_id: str | None = None,
    service: str | None = None,
) -> tuple[bool, dict[str, Any], str]:
    """Atomically reserve `calls` from the shared wave ledger. Returns (ok, ledger, reason)."""
    def _op(p: Path) -> tuple[bool, dict[str, Any], str]:
        if not p.is_file():
            return False, {}, f"quota ledger missing at {p}"
        data = json.loads(p.read_text(encoding="utf-8"))
        max_calls = int(data.get("max_calls", 0))
        used = int(data.get("used_calls", 0))
        max_5h = float(data.get("max_5h_pct", 80.0))
        svc = service or data.get("service")
        if svc and svc not in FREE_SERVICES:
            snap = service_quota_snapshot(svc)
            pct5 = snap.get("five_hour_pct") if snap else None
            if snap and (snap.get("limit_reached") or (isinstance(pct5, (int, float)) and pct5 >= max_5h)):
                return False, data, f"live 5h quota for '{svc}' ({pct5}%) >= ledger cap {max_5h}%"
        if max_calls > 0 and (used + calls) > max_calls:
            return False, data, f"shared call budget exhausted ({used}/{max_calls} used, requested +{calls})"
        data["used_calls"] = used + calls
        data["updated_at"] = now_iso()
        acqs = list(data.get("acquisitions") or [])
        acqs.append({"ts": now_iso(), "run_id": run_id or os.environ.get("WD_RUN_ID") or "direct", "calls": calls})
        data["acquisitions"] = acqs[-200:]
        atomic_write_json(p, data)
        return True, data, "ok"
    return _with_ledger_lock(path, _op)


# ---------------------------------------------------------------- atomic steering control gate (Seed 7)

def read_control(path: Path | None = None) -> dict[str, Any]:
    cp = path or control_path()
    default = {"paused": False, "stop": False, "approval": "granted", "reason": "", "updated_at": ""}
    if not cp.is_file():
        return default
    try:
        raw = json.loads(cp.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            default.update(raw)
    except (OSError, ValueError):
        pass
    return default


def write_control(
    path: Path | None = None,
    *,
    paused: bool | None = None,
    stop: bool | None = None,
    approval: str | None = None,
    reason: str | None = None,
) -> dict[str, Any]:
    cp = path or control_path()
    cur = read_control(cp)
    if paused is not None:
        cur["paused"] = bool(paused)
    if stop is not None:
        cur["stop"] = bool(stop)
    if approval is not None:
        cur["approval"] = str(approval)
    if reason is not None:
        cur["reason"] = str(reason)
    cur["updated_at"] = now_iso()
    atomic_write_json(cp, cur)
    return cur


def poll_control_gate(
    path: Path | None = None,
    *,
    poll_interval_s: float = 0.1,
    max_wait_s: float = 0.0,
) -> tuple[str, dict[str, Any]]:
    """Check control.json before/between wave tasks. Returns ('ok'|'stopped'|'paused'|'awaiting_approval', data)."""
    deadline = time.monotonic() + max(0.0, max_wait_s)
    while True:
        ctrl = read_control(path)
        if ctrl.get("stop"):
            return "stopped", ctrl
        if ctrl.get("approval") == "required":
            if time.monotonic() >= deadline:
                return "awaiting_approval", ctrl
            time.sleep(min(poll_interval_s, max(0.01, deadline - time.monotonic())))
            continue
        if ctrl.get("paused"):
            if time.monotonic() >= deadline:
                return "paused", ctrl
            time.sleep(min(poll_interval_s, max(0.01, deadline - time.monotonic())))
            continue
        return "ok", ctrl


# ---------------------------------------------------------------- process tree, stop-scope & locks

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
        pid = int(row.get("pid") or -1)
        run_id = str(row.get("run_id") or "")
        wave_id = str(row.get("wave_id") or "")
        alive = pid_alive(pid) or bool(run_id and find_tagged_pids(run_id=run_id))
        if alive:
            live.append(row)
        else:
            p.unlink(missing_ok=True)
    return live


def find_tagged_pids(*, run_id: str | None = None, wave_id: str | None = None) -> list[int]:
    """Scan /proc/<pid>/environ to find detached nohup/setsid grandchildren carrying WD_RUN_ID / WD_WAVE_ID."""
    if not os.path.isdir("/proc"):
        return []
    me = os.getpid()
    matches: list[int] = []
    need_run = f"WD_RUN_ID={run_id}".encode("utf-8") if run_id else None
    need_wave = f"WD_WAVE_ID={wave_id}".encode("utf-8") if wave_id else None
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        pid = int(entry)
        if pid == me:
            continue
        try:
            raw = Path(f"/proc/{pid}/environ").read_bytes()
        except OSError:
            continue
        tokens = raw.split(b"\x00")
        if (need_run and need_run in tokens) or (need_wave and need_wave in tokens):
            matches.append(pid)
    return matches


def _systemd_user_scope_available() -> bool:
    if os.environ.get("WD_DISABLE_SYSTEMD_SCOPE") == "1":
        return False
    if not shutil.which("systemd-run") or not shutil.which("systemctl"):
        return False
    res = subprocess.run(
        ["systemctl", "--user", "is-system-running"],
        capture_output=True, text=True, timeout=2,
    )
    return res.returncode == 0 or res.stdout.strip() in ("running", "degraded")


def kill_run_tree(
    *,
    pid: int | None = None,
    pgid: int | None = None,
    run_id: str | None = None,
    wave_id: str | None = None,
    systemd_unit: str | None = None,
    grace_s: float = 1.5,
) -> list[int]:
    """Terminate the main process group, systemd scope, and any detached setsid/nohup grandchildren."""
    killed: set[int] = set()
    if systemd_unit and shutil.which("systemctl"):
        subprocess.run(["systemctl", "--user", "stop", systemd_unit], capture_output=True, check=False)

    targets: set[int] = set(find_tagged_pids(run_id=run_id, wave_id=wave_id))
    if pid and pid > 0 and pid != os.getpid():
        targets.add(pid)

    if pgid and pgid > 0:
        try:
            os.killpg(pgid, signal.SIGTERM)
        except OSError:
            pass
    for p in targets:
        try:
            os.kill(p, signal.SIGTERM)
            killed.add(p)
        except OSError:
            pass

    deadline = time.monotonic() + grace_s
    while time.monotonic() < deadline:
        remaining = [p for p in targets if pid_alive(p)]
        if not remaining:
            break
        time.sleep(0.05)

    # Re-scan /proc in case a child spawned a grandchild during SIGTERM
    targets.update(find_tagged_pids(run_id=run_id, wave_id=wave_id))
    if pgid and pgid > 0:
        try:
            os.killpg(pgid, signal.SIGKILL)
        except OSError:
            pass
    for p in targets:
        if pid_alive(p):
            try:
                os.kill(p, signal.SIGKILL)
                killed.add(p)
            except OSError:
                pass
    return sorted(killed)


# ---------------------------------------------------------------- ownership & preflight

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
    return fnmatch.fnmatchcase(rel, pat)


def patterns_overlap(a: str, b: str) -> bool:
    pa, pb = normalize_rel(a), normalize_rel(b)
    if not pa or not pb:
        return False
    if pa == pb or pa in ("*", "**") or pb in ("*", "**"):
        return True
    if path_matches_pattern(pa, pb) or path_matches_pattern(pb, pa):
        return True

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
        if not any(ch in pa for ch in "*?[") and not any(ch in pb for ch in "*?["):
            return False
        return True
    if sa.startswith(sb + "/") or sb.startswith(sa + "/"):
        outer = sb if sa.startswith(sb + "/") else sa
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
    roles = load_roles()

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
    role = roles.get(role_name) if role_name else None
    quota_snap: dict[str, Any] | None = None
    cooldown: dict[str, Any] | None = None

    if role_name and role is None:
        errors.append(f"unknown role '{role_name}' (configured: {', '.join(sorted(roles))})")

    if role:
        same_role = [a for a in active if a.get("role") == role.name]
        if len(same_role) >= role.max_concurrency:
            errors.append(f"{role.name} concurrency {len(same_role)} >= cap {role.max_concurrency}")

        if role.service in FREE_SERVICES:
            cooldown = read_free_cooldown(role.service)
            if cooldown:
                errors.append(
                    f"free pool '{role.service}' in 429 cooldown for {cooldown['remaining_s']}s "
                    f"(until {cooldown['retry_after_iso']}; pause, never silently reroute)"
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


# ---------------------------------------------------------------- output & cache parsing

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


def compute_cache_hit_ratio(tokens: dict[str, int] | None) -> float:
    if not tokens:
        return 0.0
    cr = int(tokens.get("cache_read") or 0)
    inp = int(tokens.get("input") or 0)
    denom = cr + inp
    return round(cr / denom, 4) if denom > 0 else 0.0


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


# ---------------------------------------------------------------- git & worker execution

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
    g_ext = guard_ext_path()
    w_ext = web_ext_path()
    cmd = [bin_name, "--no-session", "--no-mcp", "--no-extensions"]
    if g_ext.is_file():
        cmd.extend(["-e", str(g_ext)])
    if role.web_access and w_ext.is_file():
        cmd.extend(["-e", str(w_ext)])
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
    atomic_write_json(rpath, receipt)
    hpath = state_dir() / "history.jsonl"
    hpath.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        k: receipt.get(k)
        for k in (
            "run_id", "wave_id", "role", "status", "exit_code", "repo_root", "provider", "model",
            "effort", "tier", "service", "stop_scope", "tokens", "cache_hit_ratio", "duration_s",
            "changed_files", "needs_sol_review", "rerouted_to_paid", "started_at", "finished_at",
        )
    }
    with open(hpath, "a", encoding="utf-8") as f:
        f.write(json.dumps(summary) + "\n")
    return rpath


# ---------------------------------------------------------------- plan validator (with cache prefix ordering)

def _task_prefix_key(task: dict[str, Any], role: RolePreset) -> tuple[str, str, str, str]:
    pg = str(task.get("prefix_group") or task.get("shared_prefix") or "")
    if not pg:
        owns = task.get("own") or []
        if isinstance(owns, list) and owns:
            first = normalize_rel(str(owns[0]))
            pg = first.split("/", 1)[0] if "/" in first else first
    return (role.provider, role.model, role.name, pg)


def validate_plan(
    plan_data: dict[str, Any],
    default_repo: str | None = None,
    min_root_gb: float = 2.0,
    min_data_gb: float = 10.0,
    min_ram_gb: float = 1.5,
    max_5h_pct: float = 80.0,
    max_quota_age_s: int = 2700,
    allow_stale_quota: bool = False,
    batch_order: str = "fifo",
    cache_ttl_warn_s: int = 300,
) -> tuple[dict[str, Any], int]:
    """Validate a multi-wave worker split against live host/quota headroom and cache affinity."""
    schema_errors: list[str] = []
    ownership_errors: list[str] = []
    admission_errors: list[str] = []
    warnings: list[str] = []
    roles = load_roles()

    if not isinstance(plan_data, dict):
        return ({"ok": False, "errors": ["plan JSON must be an object"], "warnings": []}, EXIT_USAGE)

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
    engineer_waves: list[tuple[int, str]] = []
    review_waves: set[int] = set()
    parsed_waves: list[dict[str, Any]] = []
    prefix_models: dict[str, set[str]] = {}

    for idx, wobj in enumerate(raw_waves, 1):
        if not isinstance(wobj, dict):
            schema_errors.append(f"wave #{idx} must be an object")
            continue
        wnum = int(wobj.get("wave") or idx)
        tasks = wobj.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            schema_errors.append(f"wave {wnum} requires a non-empty 'tasks' list")
            continue

        # Cache TTL gap warning between waves
        gap_s = wobj.get("gap_s", wobj.get("wait_s", 0))
        if isinstance(gap_s, (int, float)) and gap_s > cache_ttl_warn_s:
            warnings.append(
                f"wave {wnum}: gap_s={int(gap_s)}s > {cache_ttl_warn_s}s prompt-cache TTL window; expect cold prefix cache"
            )

        role_counts: dict[str, int] = {}
        wave_owns: list[tuple[str, str, list[str]]] = []
        valid_tasks: list[dict[str, Any]] = []
        prev_model: str | None = None
        seen_models_in_wave: list[str] = []

        for tidx, t in enumerate(tasks, 1):
            if not isinstance(t, dict):
                schema_errors.append(f"wave {wnum} task #{tidx} must be an object")
                continue
            tid = str(t.get("id") or f"w{wnum}-t{tidx}")
            if tid in seen_ids:
                schema_errors.append(f"duplicate task id '{tid}'")
            seen_ids.add(tid)

            rname = str(t.get("role") or "")
            role = roles.get(rname)
            if not role:
                schema_errors.append(f"task '{tid}': unknown role '{rname}'")
                continue
            referenced_roles.add(rname)
            role_counts[rname] = role_counts.get(rname, 0) + 1
            if role.needs_sol_review:
                engineer_waves.append((wnum, tid))
            if rname == "review":
                review_waves.add(wnum)
            if role.requires_spec and not t.get("spec"):
                schema_errors.append(f"task '{tid}' (role={rname}) requires 'spec'")

            owns = t.get("own") or []
            if isinstance(owns, str):
                owns = [owns]
            if role.requires_own and not owns:
                schema_errors.append(f"task '{tid}' (role={rname}) requires non-empty 'own'")
            trepo = str(t.get("repo") or top_repo or "")
            if owns:
                wave_owns.append((tid, trepo, [str(x) for x in owns]))

            t_gap = t.get("gap_s", t.get("ttl_gap_s", 0))
            if isinstance(t_gap, (int, float)) and t_gap > cache_ttl_warn_s:
                warnings.append(
                    f"task '{tid}': gap_s={int(t_gap)}s > {cache_ttl_warn_s}s cache TTL; prefix cache likely cold"
                )
            pg = str(t.get("prefix_group") or t.get("shared_prefix") or "")
            if pg:
                prefix_models.setdefault(pg, set()).add(role.model)

            if prev_model and prev_model != role.model and role.model in seen_models_in_wave:
                warnings.append(
                    f"wave {wnum}: interleaved model swap ({prev_model} -> {role.model}); use --batch-order prefix to preserve warm prompt cache"
                )
            prev_model = role.model
            seen_models_in_wave.append(role.model)
            valid_tasks.append({**t, "id": tid, "role": rname, "_model": role.model})

        if batch_order == "prefix":
            valid_tasks.sort(key=lambda item: _task_prefix_key(item, roles[item["role"]]))

        for rname, cnt in role_counts.items():
            cap = roles[rname].max_concurrency
            if cnt > cap:
                admission_errors.append(f"wave {wnum}: schedules {cnt} '{rname}' tasks > cap {cap}")

        # Intra-wave disjoint ownership check
        for i in range(len(wave_owns)):
            tid_a, repo_a, owns_a = wave_owns[i]
            for j in range(i + 1, len(wave_owns)):
                tid_b, repo_b, owns_b = wave_owns[j]
                if repo_a and repo_b and repo_a != repo_b:
                    continue
                for pa in owns_a:
                    for pb in owns_b:
                        if patterns_overlap(pa, pb):
                            ownership_errors.append(
                                f"wave {wnum}: ownership overlap between '{tid_a}' ({pa}) and '{tid_b}' ({pb})"
                            )

        # Active-run ownership conflict check
        for tid, trepo, owns in wave_owns:
            if not trepo:
                continue
            try:
                canon = str(Path(trepo).resolve())
            except OSError:
                canon = trepo
            for lock in active:
                if lock.get("repo_root") != canon:
                    continue
                for existing in lock.get("owned_paths") or []:
                    for req in owns:
                        if patterns_overlap(existing, req):
                            ownership_errors.append(
                                f"wave {wnum} task '{tid}': conflicts with active run {lock.get('run_id')} ({existing} vs {req})"
                            )

        parsed_waves.append({
            "wave": wnum,
            "batch_order": batch_order,
            "task_order": [t["id"] for t in valid_tasks],
            "tasks": [{k: v for k, v in t.items() if k != "_model"} for t in valid_tasks],
        })

    for pg, mods in prefix_models.items():
        if len(mods) > 1:
            warnings.append(
                f"prefix_group '{pg}' swaps models mid-swarm ({', '.join(sorted(mods))}); cold prompt-cache penalty"
            )

    for ewave, etid in engineer_waves:
        if not any(rw > ewave for rw in review_waves):
            schema_errors.append(
                f"engineer task '{etid}' in wave {ewave} requires a downstream 'review' wave (wave > {ewave})"
            )

    # Check live service quotas & free cooldowns for all referenced roles
    services_report: dict[str, Any] = {}
    for rname in sorted(referenced_roles):
        role = roles[rname]
        svc = role.service
        if svc in services_report:
            continue
        if svc in FREE_SERVICES:
            cd = read_free_cooldown(svc)
            services_report[svc] = {"tier": "free", "cooldown": cd}
            if cd:
                admission_errors.append(f"free service '{svc}' in 429 cooldown ({cd['remaining_s']}s remaining)")
        else:
            snap = service_quota_snapshot(svc)
            if not snap:
                admission_errors.append(f"no live quota reading for service '{svc}' in {quota_file()}")
                services_report[svc] = {"tier": role.tier, "available": False}
            else:
                pct5 = snap.get("five_hour_pct")
                headroom = round(max_5h_pct - pct5, 2) if isinstance(pct5, (int, float)) else None
                services_report[svc] = {
                    **snap,
                    "cap_pct": max_5h_pct,
                    "headroom_below_cap_pct": headroom,
                }
                ts_epoch = parse_iso_ts(snap.get("ts"))
                if ts_epoch is not None and (time.time() - ts_epoch) > max_quota_age_s:
                    msg = f"quota reading for '{svc}' is stale ({int(time.time() - ts_epoch)}s old)"
                    if allow_stale_quota:
                        warnings.append(msg)
                    else:
                        admission_errors.append(msg)
                if snap.get("limit_reached"):
                    admission_errors.append(f"service '{svc}' reports limit_reached=true")
                elif isinstance(pct5, (int, float)) and pct5 >= max_5h_pct:
                    admission_errors.append(f"service '{svc}' 5h quota {pct5}% >= cap {max_5h_pct}%")
                elif isinstance(headroom, (int, float)) and headroom <= 30.0:
                    warnings.append(f"service '{svc}' has tight 5h headroom ({headroom}% below {max_5h_pct}% cap)")

    errors = schema_errors + ownership_errors + admission_errors
    if ownership_errors:
        code = EXIT_OWNERSHIP
    elif schema_errors:
        code = EXIT_USAGE
    elif admission_errors:
        code = EXIT_ADMISSION
    else:
        code = EXIT_OK

    return (
        {
            "ok": len(errors) == 0,
            "checked_at": now_iso(),
            "mode": "waves",
            "batch_order": batch_order,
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


# ---------------------------------------------------------------- CLI commands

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
        for w in res["warnings"]:
            print(f"  WARN: {w}")
        for e in res["errors"]:
            print(f"  BLOCK: {e}")
    return EXIT_OK if res["ok"] else EXIT_ADMISSION


def cmd_plan(args: argparse.Namespace) -> int:
    if args.solo:
        plan_data: dict[str, Any] = {"mode": "solo", "reason": args.solo}
    elif args.stdin:
        raw = sys.stdin.read()
        try:
            plan_data = json.loads(raw)
        except ValueError as exc:
            print(json.dumps({"ok": False, "errors": [f"invalid plan JSON: {exc}"], "warnings": []}))
            return EXIT_USAGE
    elif args.file:
        try:
            plan_data = json.loads(Path(args.file).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(json.dumps({"ok": False, "errors": [f"cannot read plan file: {exc}"], "warnings": []}))
            return EXIT_USAGE
    else:
        print("plan requires --stdin, --file, or --solo REASON", file=sys.stderr)
        return EXIT_USAGE

    cfg = load_user_config()
    ttl_warn = int(args.cache_ttl_warn_s if args.cache_ttl_warn_s is not None else cfg.get("cache_ttl_warn_s", 300))
    res, code = validate_plan(
        plan_data,
        default_repo=args.repo,
        min_root_gb=args.min_root_gb,
        min_data_gb=args.min_data_gb,
        min_ram_gb=args.min_ram_gb,
        max_5h_pct=args.max_5h_pct,
        allow_stale_quota=args.allow_stale_quota,
        batch_order=args.batch_order,
        cache_ttl_warn_s=ttl_warn,
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"plan {'PASS' if res['ok'] else 'BLOCKED'} (mode={res.get('mode')}, order={args.batch_order})")
        for w in res.get("warnings") or []:
            print(f"  WARN: {w}")
        for e in res.get("errors") or []:
            print(f"  BLOCK: {e}")
    return code


def _launch_worker(
    cmd: list[str],
    cwd: Path,
    env: dict[str, str],
    run_id: str,
    stop_scope: str,
    timeout_s: int,
    active_lock_path: Path,
    lock_payload: dict[str, Any],
) -> tuple[int, str, str, bool, str | None]:
    """Launch worker in attached or detached-with-deadline scope; return (rc, stdout, stderr, timed_out, unit)."""
    unit_name: str | None = None
    launch_cmd = list(cmd)
    if _systemd_user_scope_available():
        unit_name = f"wd-{re.sub(r'[^a-zA-Z0-9_-]', '-', run_id)}.scope"
        launch_cmd = ["systemd-run", "--user", "--scope", f"--unit={unit_name}", "--", *cmd]

    if stop_scope == "detached-with-deadline":
        out_log = state_dir() / "runs" / run_id / "stdout.log"
        err_log = state_dir() / "runs" / run_id / "stderr.log"
        out_log.parent.mkdir(parents=True, exist_ok=True)
        out_fh = open(out_log, "w", encoding="utf-8")
        err_fh = open(err_log, "w", encoding="utf-8")
        proc = subprocess.Popen(
            launch_cmd,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=out_fh,
            stderr=err_fh,
            start_new_session=True,
        )
        out_fh.close()
        err_fh.close()
        lock_payload["pid"] = proc.pid
        lock_payload["pgid"] = proc.pid
        lock_payload["systemd_unit"] = unit_name
        lock_payload["deadline_epoch"] = time.time() + timeout_s
        atomic_write_json(active_lock_path, lock_payload)
        return EXIT_OK, "", "", False, unit_name

    proc = subprocess.Popen(
        launch_cmd,
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    lock_payload["pid"] = proc.pid
    lock_payload["pgid"] = proc.pid
    lock_payload["systemd_unit"] = unit_name
    atomic_write_json(active_lock_path, lock_payload)

    timed_out = False
    try:
        stdout, stderr = proc.communicate(timeout=timeout_s)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        kill_run_tree(pid=proc.pid, pgid=proc.pid, run_id=run_id, systemd_unit=unit_name)
        try:
            stdout, stderr = proc.communicate(timeout=3)
        except subprocess.TimeoutExpired:
            stdout, stderr = "", ""
        rc = EXIT_TIMEOUT
    finally:
        # Ensure any straggler detached grandchild spawned during attached run is swept.
        kill_run_tree(run_id=run_id, systemd_unit=unit_name, grace_s=0.3)
    return rc, stdout, stderr, timed_out, unit_name


def cmd_run(args: argparse.Namespace) -> int:
    roles = load_roles()
    role = roles.get(args.role)
    if not role:
        print(f"unknown role: {args.role} (configured: {', '.join(sorted(roles))})", file=sys.stderr)
        return EXIT_USAGE

    owned = [normalize_rel(p) for p in (args.own or []) if p.strip()]
    if role.requires_own and not owned:
        print(f"role '{role.name}' requires at least one --own path", file=sys.stderr)
        return EXIT_USAGE
    spec_path = Path(args.spec).expanduser().resolve() if args.spec else None
    if role.requires_spec and (not spec_path or not spec_path.is_file()):
        print(f"role '{role.name}' requires an existing --spec file", file=sys.stderr)
        return EXIT_USAGE

    # Atomic steering control gate (Seed 7)
    ctrl_file = control_path(args.control)
    ctrl_state, ctrl_data = poll_control_gate(ctrl_file, max_wait_s=float(args.pause_wait_s))
    if ctrl_state != "ok":
        out = {
            "status": f"{ctrl_state}_by_control",
            "control": ctrl_data,
            "role": role.name,
            "rerouted_to_paid": False,
        }
        print(json.dumps(out, indent=2) if args.json else f"run halted by control.json ({ctrl_state})")
        return EXIT_ADMISSION

    repo_root, head_sha = resolve_repo(args.repo)
    base_ref = args.base_ref or head_sha

    # Preflight admission
    pf = preflight_check(
        role_name=role.name,
        repo_root=str(repo_root),
        owned_paths=owned,
        min_root_gb=args.min_root_gb,
        min_data_gb=args.min_data_gb,
        min_ram_gb=args.min_ram_gb,
        max_5h_pct=args.max_5h_pct,
        allow_stale_quota=args.allow_stale_quota,
    )
    if not pf["ok"]:
        is_cd = bool(pf.get("free_cooldown"))
        rec = {
            "run_id": None,
            "role": role.name,
            "status": "rate_limited_429" if is_cd else "admission_blocked",
            "exit_code": EXIT_RATE_LIMITED if is_cd else EXIT_ADMISSION,
            "rerouted_to_paid": False,
            "errors": pf["errors"],
            "free_cooldown": pf.get("free_cooldown"),
        }
        print(json.dumps(rec, indent=2) if args.json else f"BLOCKED: {'; '.join(pf['errors'])}")
        return EXIT_RATE_LIMITED if is_cd else EXIT_ADMISSION

    run_id = args.run_id or f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{role.name}-{uuid.uuid4().hex[:6]}"
    wave_id = args.wave_id or os.environ.get("WD_WAVE_ID") or f"wave-{uuid.uuid4().hex[:8]}"

    # Shared call-boundary quota ledger (Seed 1)
    active_ledger: Path | None = None
    if args.ledger or os.environ.get("WD_QUOTA_LEDGER"):
        active_ledger = ledger_path(args.ledger)
        if not active_ledger.is_file() and args.max_calls is not None:
            meter_init(active_ledger, max_calls=args.max_calls, max_5h_pct=args.max_5h_pct, wave_id=wave_id, service=role.service)
    elif args.max_calls is not None:
        active_ledger = ledger_path()
        meter_init(active_ledger, max_calls=args.max_calls, max_5h_pct=args.max_5h_pct, wave_id=wave_id, service=role.service)

    if active_ledger is not None:
        ok, led_data, why = meter_acquire(active_ledger, calls=1, run_id=run_id, service=role.service)
        if not ok:
            rec = {
                "run_id": run_id,
                "wave_id": wave_id,
                "role": role.name,
                "status": "quota_ledger_exhausted",
                "exit_code": EXIT_RATE_LIMITED,
                "rerouted_to_paid": False,
                "reason": why,
                "ledger": led_data,
            }
            print(json.dumps(rec, indent=2) if args.json else f"QUOTA EXHAUSTED: {why}")
            return EXIT_RATE_LIMITED

    started_at = now_iso()
    t0 = time.monotonic()
    quota_before = service_quota_snapshot(role.service)
    clone_dir = scratch_root() / f"wd-{run_id}"
    run_dir = state_dir() / "runs" / run_id
    lock_file = active_dir() / f"{run_id}.json"

    base_sha = clone_isolated(repo_root, base_ref, clone_dir, None if role.read_only else f"wd/{run_id}")
    prompt_text = compose_prompt(
        role, args.prompt, owned, spec_path, args.accept_cmd, args.review_run, args.max_searches
    )
    cmd = build_worker_command(role, prompt_text)
    timeout_s = int(args.timeout or role.default_timeout)

    child_env = os.environ.copy()
    child_env["WD_RUN_ID"] = run_id
    child_env["WD_WAVE_ID"] = wave_id
    child_env["WD_STOP_SCOPE"] = args.stop_scope
    if active_ledger is not None:
        child_env["WD_QUOTA_LEDGER"] = str(active_ledger)

    lock_payload: dict[str, Any] = {
        "run_id": run_id,
        "wave_id": wave_id,
        "pid": os.getpid(),
        "pgid": os.getpid(),
        "role": role.name,
        "repo_root": str(repo_root),
        "owned_paths": owned,
        "clone_dir": str(clone_dir),
        "stop_scope": args.stop_scope,
        "started_at": started_at,
    }
    atomic_write_json(lock_file, lock_payload)

    rc, stdout, stderr, timed_out, unit_name = _launch_worker(
        cmd, clone_dir, child_env, run_id, args.stop_scope, timeout_s, lock_file, lock_payload
    )

    if args.stop_scope == "detached-with-deadline":
        receipt = {
            "run_id": run_id,
            "wave_id": wave_id,
            "role": role.name,
            "status": "detached_running",
            "exit_code": EXIT_OK,
            "stop_scope": args.stop_scope,
            "pid": lock_payload["pid"],
            "pgid": lock_payload["pgid"],
            "systemd_unit": unit_name,
            "deadline_epoch": lock_payload.get("deadline_epoch"),
            "repo_root": str(repo_root),
            "base_sha": base_sha,
            "clone_dir": str(clone_dir),
            "clone_cleaned": False,
            "owned_paths": owned,
            "provider": role.provider,
            "model": role.model,
            "effort": role.effort,
            "tier": role.tier,
            "service": role.service,
            "started_at": started_at,
            "finished_at": None,
            "rerouted_to_paid": False,
        }
        save_receipt(run_dir, receipt)
        print(json.dumps(receipt, indent=2) if args.json else f"detached run {run_id} (wave={wave_id}, pid={lock_payload['pid']})")
        return EXIT_OK

    # Attached run completed: remove active lock
    lock_file.unlink(missing_ok=True)
    duration_s = round(time.monotonic() - t0, 2)
    quota_after = service_quota_snapshot(role.service)
    combined = (stdout or "") + "\n" + (stderr or "")

    tokens: dict[str, int] | None = None
    summary_text = ""
    provider_err: str | None = None
    if role.cli == "opencode":
        tokens, summary_text = parse_opencode_output(stdout)
    else:
        tokens, summary_text, provider_err = parse_pi_output(stdout)
    cache_ratio = compute_cache_hit_ratio(tokens)

    status = "ok"
    exit_code = EXIT_OK
    retry_after_ms: int | None = None
    changed_files: list[str] = []
    out_of_scope: list[str] = []
    patch_path: str | None = None
    clone_cleaned = False

    if timed_out:
        status = "timeout"
        exit_code = EXIT_TIMEOUT
        shutil.rmtree(clone_dir, ignore_errors=True)
        clone_cleaned = not clone_dir.exists()
    elif role.service in FREE_SERVICES and detect_free_429(combined, rc):
        status = "rate_limited_429"
        exit_code = EXIT_RATE_LIMITED
        retry_after_ms = parse_retry_after_ms(combined)
        write_free_cooldown(retry_after_ms, run_id, combined.strip()[:300], service=role.service)
        shutil.rmtree(clone_dir, ignore_errors=True)
        clone_cleaned = not clone_dir.exists()
    else:
        changed_files, patch_text = collect_changes(clone_dir, base_sha)
        if role.read_only:
            out_of_scope = list(changed_files)
        else:
            out_of_scope = [f for f in changed_files if not any(path_matches_pattern(f, pat) for pat in owned)]

        if out_of_scope:
            status = "ownership_violation"
            exit_code = EXIT_OWNERSHIP
            shutil.rmtree(clone_dir, ignore_errors=True)
            clone_cleaned = not clone_dir.exists()
        elif rc != 0 or provider_err:
            status = "failed"
            exit_code = EXIT_FAILED
            shutil.rmtree(clone_dir, ignore_errors=True)
            clone_cleaned = not clone_dir.exists()
        else:
            if args.accept_cmd and not role.read_only:
                acc = subprocess.run(args.accept_cmd, shell=True, cwd=clone_dir, capture_output=True, text=True)
                if acc.returncode != 0:
                    status = "accept_cmd_failed"
                    exit_code = EXIT_FAILED
            if status == "ok":
                if role.read_only:
                    shutil.rmtree(clone_dir, ignore_errors=True)
                    clone_cleaned = not clone_dir.exists()
                elif patch_text:
                    run_dir.mkdir(parents=True, exist_ok=True)
                    pp = run_dir / "changes.patch"
                    pp.write_text(patch_text, encoding="utf-8")
                    patch_path = str(pp)

    receipt = {
        "run_id": run_id,
        "wave_id": wave_id,
        "role": role.name,
        "status": status,
        "exit_code": exit_code,
        "stop_scope": args.stop_scope,
        "systemd_unit": unit_name,
        "repo_root": str(repo_root),
        "base_sha": base_sha,
        "clone_dir": str(clone_dir),
        "clone_cleaned": clone_cleaned,
        "owned_paths": owned,
        "changed_files": changed_files,
        "out_of_scope_files": out_of_scope,
        "patch_path": patch_path,
        "provider": role.provider,
        "model": role.model,
        "effort": role.effort,
        "tier": role.tier,
        "service": role.service,
        "tokens": tokens,
        "cache_hit_ratio": cache_ratio,
        "quota_before": quota_before,
        "quota_after": quota_after,
        "quota_delta": quota_delta(quota_before, quota_after),
        "needs_sol_review": role.needs_sol_review,
        "rerouted_to_paid": False,
        "retry_after_ms": retry_after_ms,
        "provider_error": provider_err,
        "summary": summary_text[:2000],
        "duration_s": duration_s,
        "started_at": started_at,
        "finished_at": now_iso(),
    }
    save_receipt(run_dir, receipt)
    if args.json:
        print(json.dumps(receipt, indent=2))
    else:
        print(f"run {run_id}: status={status} exit={exit_code} files={len(changed_files)} cache_hit={cache_ratio}")
    return exit_code


def cmd_apply(args: argparse.Namespace) -> int:
    run_dir = state_dir() / "runs" / args.run_id
    rpath = run_dir / "receipt.json"
    if not rpath.is_file():
        print(f"receipt not found for run_id={args.run_id}", file=sys.stderr)
        return EXIT_USAGE
    rec = json.loads(rpath.read_text(encoding="utf-8"))
    if rec.get("status") != "ok":
        print(f"cannot apply run with status={rec.get('status')}", file=sys.stderr)
        return EXIT_ADMISSION
    if rec.get("needs_sol_review") and not args.reviewed_by:
        print("apply blocked: engineer run requires --reviewed-by <review_run_id>", file=sys.stderr)
        return EXIT_ADMISSION
    if args.reviewed_by:
        rev_path = state_dir() / "runs" / args.reviewed_by / "receipt.json"
        if not rev_path.is_file():
            print(f"review receipt not found: {args.reviewed_by}", file=sys.stderr)
            return EXIT_ADMISSION
        rev_rec = json.loads(rev_path.read_text(encoding="utf-8"))
        if rev_rec.get("role") != "review" or rev_rec.get("status") != "ok":
            print(f"review run {args.reviewed_by} is not a passing review receipt", file=sys.stderr)
            return EXIT_ADMISSION

    repo_root = Path(rec["repo_root"])
    patch_path = rec.get("patch_path")
    if patch_path and Path(patch_path).is_file():
        ap = git_run(["apply", "--3way", patch_path], cwd=repo_root, check=False)
        if ap.returncode != 0:
            ap = git_run(["apply", patch_path], cwd=repo_root, check=False)
            if ap.returncode != 0:
                print(f"git apply failed: {ap.stderr}", file=sys.stderr)
                return EXIT_FAILED

    clone_dir = Path(rec["clone_dir"]) if rec.get("clone_dir") else None
    if clone_dir and clone_dir.exists():
        shutil.rmtree(clone_dir, ignore_errors=True)
    rec["clone_cleaned"] = not (clone_dir and clone_dir.exists())
    rec["applied_at"] = now_iso()
    rec["reviewed_by"] = args.reviewed_by
    atomic_write_json(rpath, rec)
    out = {
        "ok": True,
        "run_id": args.run_id,
        "changed_files": rec.get("changed_files") or [],
        "clone_cleaned": rec["clone_cleaned"],
        "reviewed_by": args.reviewed_by,
    }
    print(json.dumps(out, indent=2) if args.json else f"applied {args.run_id} ({len(out['changed_files'])} files)")
    return EXIT_OK


def cmd_stop(args: argparse.Namespace) -> int:
    """Stop a run_id or wave_id, sweeping detached setsid/nohup grandchildren and scratch clones."""
    target = args.target
    adir = active_dir()
    matched_locks: list[tuple[Path, dict[str, Any]]] = []
    if adir.is_dir():
        for p in sorted(adir.glob("*.json")):
            try:
                row = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if row.get("run_id") == target or row.get("wave_id") == target:
                matched_locks.append((p, row))

    stopped_runs: list[str] = []
    killed_pids: set[int] = set()
    cleaned_clones: list[str] = []

    for lock_path, row in matched_locks:
        rid = str(row.get("run_id") or "")
        wid = str(row.get("wave_id") or "")
        pids = kill_run_tree(
            pid=int(row.get("pid") or 0),
            pgid=int(row.get("pgid") or 0),
            run_id=rid or None,
            wave_id=wid or None,
            systemd_unit=row.get("systemd_unit"),
        )
        killed_pids.update(pids)
        clone = Path(row["clone_dir"]) if row.get("clone_dir") else None
        if clone and clone.exists():
            shutil.rmtree(clone, ignore_errors=True)
            cleaned_clones.append(str(clone))
        lock_path.unlink(missing_ok=True)
        stopped_runs.append(rid)

    # Also sweep any orphan tagged processes even if active lock was already gone
    orphan_pids = kill_run_tree(run_id=target, wave_id=target)
    killed_pids.update(orphan_pids)

    out = {
        "ok": True,
        "target": target,
        "stopped_runs": stopped_runs,
        "killed_pids": sorted(killed_pids),
        "cleaned_clones": cleaned_clones,
    }
    print(json.dumps(out, indent=2) if args.json else f"stopped {target}: runs={len(stopped_runs)} pids={len(killed_pids)}")
    return EXIT_OK


def cmd_meter(args: argparse.Namespace) -> int:
    lp = ledger_path(args.ledger)
    if args.meter_cmd == "init":
        data = meter_init(lp, max_calls=args.max_calls, max_5h_pct=args.max_5h_pct, wave_id=args.wave_id, service=args.service)
        print(json.dumps(data, indent=2) if args.json else f"meter initialized: max_calls={data['max_calls']} ({lp})")
        return EXIT_OK
    if args.meter_cmd == "acquire":
        ok, data, why = meter_acquire(lp, calls=args.calls, run_id=args.run_id, service=args.service)
        out = {"ok": ok, "reason": why, "ledger": data}
        print(json.dumps(out, indent=2) if args.json else (f"meter ok ({data.get('used_calls')}/{data.get('max_calls')})" if ok else f"meter exhausted: {why}"))
        return EXIT_OK if ok else EXIT_RATE_LIMITED
    if args.meter_cmd == "status":
        data = meter_status(lp)
        print(json.dumps(data or {}, indent=2))
        return EXIT_OK if data else EXIT_FAILED
    if args.meter_cmd == "reset":
        lp.unlink(missing_ok=True)
        print(json.dumps({"ok": True, "reset": str(lp)}) if args.json else f"meter reset: {lp}")
        return EXIT_OK
    return EXIT_USAGE


def cmd_control(args: argparse.Namespace) -> int:
    cp = control_path(args.control)
    if args.pause:
        data = write_control(cp, paused=True, reason=args.reason or "paused by operator")
    elif args.resume:
        data = write_control(cp, paused=False, stop=False, reason=args.reason or "resumed by operator")
    elif args.stop:
        data = write_control(cp, stop=True, reason=args.reason or "stopped by operator")
    elif args.require_approval:
        data = write_control(cp, approval="required", reason=args.reason or "approval required")
    elif args.approve:
        data = write_control(cp, approval="granted", reason=args.reason or "approved")
    else:
        data = read_control(cp)
    print(json.dumps(data, indent=2))
    return EXIT_OK


def cmd_status(args: argparse.Namespace) -> int:
    active = load_active_locks()
    out = {
        "checked_at": now_iso(),
        "state_dir": str(state_dir()),
        "scratch_root": str(scratch_root()),
        "active": active,
        "control": read_control(),
        "meter": meter_status(ledger_path()),
        "roles": sorted(load_roles()),
    }
    print(json.dumps(out, indent=2))
    return EXIT_OK


def cmd_clean(args: argparse.Namespace) -> int:
    active = load_active_locks()
    active_clones = {str(Path(a["clone_dir"]).resolve()) for a in active if a.get("clone_dir")}
    removed: list[str] = []
    sr = scratch_root()
    if sr.is_dir():
        for p in sorted(sr.glob("wd-*")):
            if str(p.resolve()) in active_clones:
                continue
            shutil.rmtree(p, ignore_errors=True)
            removed.append(str(p))
    out = {"ok": True, "removed": removed}
    print(json.dumps(out, indent=2) if args.json else f"cleaned {len(removed)} stale scratch clone(s)")
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="worker-dispatch", description="Portable headless worker dispatch harness.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add_host_flags(p: argparse.ArgumentParser) -> None:
        p.add_argument("--min-root-gb", type=float, default=2.0)
        p.add_argument("--min-data-gb", type=float, default=10.0)
        p.add_argument("--min-ram-gb", type=float, default=1.5)
        p.add_argument("--max-5h-pct", type=float, default=80.0)
        p.add_argument("--allow-stale-quota", action="store_true")
        p.add_argument("--json", action="store_true")

    p_pf = sub.add_parser("preflight", help="check disk, RAM, quota, concurrency, and ownership locks")
    p_pf.add_argument("--role")
    p_pf.add_argument("--repo")
    p_pf.add_argument("--own", action="append", default=[])
    add_host_flags(p_pf)

    p_plan = sub.add_parser("plan", help="validate multi-wave plan or solo escape hatch")
    p_plan.add_argument("--stdin", action="store_true")
    p_plan.add_argument("--file")
    p_plan.add_argument("--solo")
    p_plan.add_argument("--repo")
    p_plan.add_argument("--batch-order", choices=["fifo", "prefix"], default="fifo")
    p_plan.add_argument("--cache-ttl-warn-s", type=int, default=None)
    add_host_flags(p_plan)

    p_run = sub.add_parser("run", help="launch an isolated worker run")
    p_run.add_argument("--role", required=True)
    p_run.add_argument("--repo", required=True)
    p_run.add_argument("--base-ref")
    p_run.add_argument("--own", action="append", default=[])
    p_run.add_argument("--spec")
    p_run.add_argument("--accept-cmd")
    p_run.add_argument("--review-run")
    p_run.add_argument("--prompt", required=True)
    p_run.add_argument("--timeout", type=int)
    p_run.add_argument("--max-searches", type=int, default=15)
    p_run.add_argument("--run-id")
    p_run.add_argument("--wave-id")
    p_run.add_argument("--stop-scope", choices=list(STOP_SCOPES), default="attached")
    p_run.add_argument("--max-calls", type=int)
    p_run.add_argument("--ledger")
    p_run.add_argument("--control")
    p_run.add_argument("--pause-wait-s", type=float, default=0.0)
    add_host_flags(p_run)

    p_ap = sub.add_parser("apply", help="apply a verified patch from a completed run")
    p_ap.add_argument("run_id")
    p_ap.add_argument("--reviewed-by")
    p_ap.add_argument("--json", action="store_true")

    p_stop = sub.add_parser("stop", help="terminate a run_id or wave_id including detached grandchildren")
    p_stop.add_argument("target")
    p_stop.add_argument("--json", action="store_true")

    p_meter = sub.add_parser("meter", help="shared file-locked call-boundary quota ledger")
    msub = p_meter.add_subparsers(dest="meter_cmd", required=True)
    pm_init = msub.add_parser("init")
    pm_init.add_argument("--ledger")
    pm_init.add_argument("--wave-id")
    pm_init.add_argument("--max-calls", type=int, required=True)
    pm_init.add_argument("--max-5h-pct", type=float, default=80.0)
    pm_init.add_argument("--service")
    pm_init.add_argument("--json", action="store_true")

    pm_acq = msub.add_parser("acquire")
    pm_acq.add_argument("--ledger")
    pm_acq.add_argument("--calls", type=int, default=1)
    pm_acq.add_argument("--run-id")
    pm_acq.add_argument("--service")
    pm_acq.add_argument("--json", action="store_true")

    pm_st = msub.add_parser("status")
    pm_st.add_argument("--ledger")
    pm_st.add_argument("--json", action="store_true")

    pm_rs = msub.add_parser("reset")
    pm_rs.add_argument("--ledger")
    pm_rs.add_argument("--json", action="store_true")

    p_ctrl = sub.add_parser("control", help="read or atomically update control.json steering gate")
    p_ctrl.add_argument("--control")
    grp = p_ctrl.add_mutually_exclusive_group()
    grp.add_argument("--pause", action="store_true")
    grp.add_argument("--resume", action="store_true")
    grp.add_argument("--stop", action="store_true")
    grp.add_argument("--require-approval", action="store_true")
    grp.add_argument("--approve", action="store_true")
    p_ctrl.add_argument("--reason")

    sub.add_parser("status", help="show active runs, roles, control gate, and quota ledger")
    p_clean = sub.add_parser("clean", help="remove inactive scratch clones")
    p_clean.add_argument("--json", action="store_true")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "preflight":
        return cmd_preflight(args)
    if args.cmd == "plan":
        return cmd_plan(args)
    if args.cmd == "run":
        return cmd_run(args)
    if args.cmd == "apply":
        return cmd_apply(args)
    if args.cmd == "stop":
        return cmd_stop(args)
    if args.cmd == "meter":
        return cmd_meter(args)
    if args.cmd == "control":
        return cmd_control(args)
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "clean":
        return cmd_clean(args)
    return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
