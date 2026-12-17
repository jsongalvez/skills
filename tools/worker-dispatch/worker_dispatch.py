#!/usr/bin/env python3
"""Portable cross-project headless worker dispatch harness enforcing swarm invariants in code.

Features:
  1. Externalized config (`$WD_CONFIG` or `~/.config/worker-dispatch/config.json`) holding
     role presets (including explicit `grunt` [`opencode-free`] and `grunt-openrouter`
     [`openrouter-free` `:free`] pools — never silent cross-pool rerouting on 429) and
     host paths (`scratch_root`, `quota_file`, extensions).
  2. Pre-flight admission & wave planning (disk, RAM, live 5h quota <80%, free-pool 429
     cooldown, role concurrency caps, disjoint `--own` locks, `--batch-order prefix`,
     cache-TTL gap and cold-prefix swap warnings).
  3. Isolated `git clone -q --shared` clones (never `git worktree add`), ownership audit,
     receipts with `cache_hit_ratio`, and post-apply / post-failure cleanup.
  4. Shared file-locked call-boundary quota ledger (`worker-dispatch meter`) exporting
     `WD_QUOTA_LEDGER` + `WD_RUN_ID` + `WD_WAVE_ID` to nested child batches (exit 75 on cap).
  5. Explicit child stop-scope (`attached | detached-with-deadline`) + `worker-dispatch stop`
     capturing detached `nohup`/`setsid` grandchildren via `systemd-run --user --scope` (when
     available) and `/proc` wave-tag process sweeps.
  6. Atomic steering gate (`~/.local/state/worker-dispatch/control.json` + `control` CLI)
     supporting `paused`, `stop`, and `approval` between wave tasks.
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

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "worker-dispatch" / "config.json"
DEFAULT_STATE_DIR = Path.home() / ".local" / "state" / "worker-dispatch"
DEFAULT_SCRATCH_ROOT = Path(tempfile.gettempdir()) / "worker-dispatch-scratch"
DEFAULT_QUOTA_FILE = DEFAULT_STATE_DIR / "quota-readings.jsonl"
MAX_QUOTA_AGE_S = 2700
DEFAULT_GUARD_EXT = Path(__file__).resolve().parents[1] / "guard" / "guard.ts"
DEFAULT_WEB_EXT = Path.home() / ".pi" / "agent" / "npm" / "node_modules" / "pi-web-access" / "index.ts"
DEFAULT_CACHE_TTL_WARN_S = 300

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
    service: str  # "opencode-free" | "openrouter-free" | "claude" | "plus"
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
        model="openrouter/deepseek/deepseek-chat-v3-0324:free",
        effort="medium",
        tier="free",
        service="openrouter-free",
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

ROLES: dict[str, RolePreset] = dict(DEFAULT_ROLES)


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def config_path() -> Path:
    return Path(os.environ.get("WD_CONFIG") or DEFAULT_CONFIG_PATH).expanduser()


def load_user_config() -> dict[str, Any]:
    path = config_path()
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def get_roles() -> dict[str, RolePreset]:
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
                    provider=str(spec.get("provider", base.provider if base else "openai-codex")),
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
    cfg = load_user_config()
    raw = os.environ.get("WD_STATE_DIR") or cfg.get("state_dir") or DEFAULT_STATE_DIR
    return Path(raw).expanduser()


def scratch_root() -> Path:
    cfg = load_user_config()
    raw = os.environ.get("WD_SCRATCH_ROOT") or cfg.get("scratch_root") or DEFAULT_SCRATCH_ROOT
    return Path(raw).expanduser()


def quota_file() -> Path:
    cfg = load_user_config()
    raw = os.environ.get("WD_QUOTA_FILE") or cfg.get("quota_file") or DEFAULT_QUOTA_FILE
    return Path(raw).expanduser()


def guard_ext_path() -> Path:
    cfg = load_user_config()
    raw = os.environ.get("WD_GUARD_EXT") or cfg.get("guard_ext") or DEFAULT_GUARD_EXT
    return Path(raw).expanduser()


def web_ext_path() -> Path:
    cfg = load_user_config()
    raw = os.environ.get("WD_WEB_EXT") or cfg.get("web_ext") or DEFAULT_WEB_EXT
    return Path(raw).expanduser()


def quota_ledger_path() -> Path:
    raw = os.environ.get("WD_QUOTA_LEDGER")
    if raw:
        return Path(raw).expanduser()
    return state_dir() / "quota-budget.json"


def control_file_path() -> Path:
    raw = os.environ.get("WD_CONTROL_FILE")
    if raw:
        return Path(raw).expanduser()
    return state_dir() / "control.json"


def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{uuid.uuid4().hex[:6]}.tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


# ---------------------------------------------------------------- atomic control.json steering gate

def read_control() -> dict[str, Any]:
    path = control_file_path()
    default = {"paused": False, "stop": False, "approval": "", "note": "", "updated_at": None}
    if not path.is_file():
        return default
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            out = dict(default)
            out["paused"] = bool(raw.get("paused", False))
            out["stop"] = bool(raw.get("stop", False))
            out["approval"] = str(raw.get("approval") or "")
            out["note"] = str(raw.get("note") or "")
            out["updated_at"] = raw.get("updated_at")
            return out
    except (OSError, ValueError):
        pass
    return default


def write_control(
    *,
    paused: bool | None = None,
    stop: bool | None = None,
    approval: str | None = None,
    note: str | None = None,
    clear: bool = False,
) -> dict[str, Any]:
    cur = {"paused": False, "stop": False, "approval": "", "note": ""} if clear else read_control()
    if paused is not None:
        cur["paused"] = paused
    if stop is not None:
        cur["stop"] = stop
    if approval is not None:
        cur["approval"] = approval
    if note is not None:
        cur["note"] = note
    cur["updated_at"] = now_iso()
    _atomic_write_json(control_file_path(), cur)
    return cur


def check_control_gate(wait_on_pause: bool = False, poll_interval_s: float = 0.25, max_wait_s: float = 30.0) -> tuple[str, dict[str, Any]]:
    """Return ('ok' | 'paused' | 'stop', control_state)."""
    deadline = time.monotonic() + max_wait_s
    while True:
        ctrl = read_control()
        if ctrl["stop"]:
            return "stop", ctrl
        if not ctrl["paused"]:
            return "ok", ctrl
        if not wait_on_pause or time.monotonic() >= deadline:
            return "paused", ctrl
        time.sleep(min(poll_interval_s, max(0.05, deadline - time.monotonic())))


# ---------------------------------------------------------------- nested call-boundary quota meter

class PermitError(ValueError):
    pass


def _with_ledger_lock(fn):
    path = quota_ledger_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(".lock")
    with open(lock_path, "a+", encoding="utf-8") as lfh:
        fcntl.flock(lfh.fileno(), fcntl.LOCK_EX)
        try:
            data: dict[str, Any] = {}
            if path.is_file():
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except ValueError as exc:
                    raise PermitError("unreadable budget") from exc
                if not isinstance(data, dict) or not isinstance(data.get("budgets", {}), dict):
                    raise PermitError("invalid budget ledger")
            result, modified = fn(data)
            if modified:
                _atomic_write_json(path, data)
            return result
        finally:
            fcntl.flock(lfh.fileno(), fcntl.LOCK_UN)


def meter_init(
    budget_id: str,
    max_calls: int,
    max_5h_pct: float = 80.0,
    service: str | None = None,
) -> dict[str, Any]:
    def _op(data: dict[str, Any]):
        budgets = data.setdefault("budgets", {})
        if (not budget_id.strip() or budget_id in budgets or type(max_calls) is not int
                or max_calls <= 0 or not 0 < max_5h_pct <= 100 or os.environ.get("WD_RUN_ID")):
            raise PermitError("expected a fresh owner budget with positive caps")
        rec = {
            "budget_id": budget_id,
            "max_calls": int(max_calls),
            "used_calls": 0,
            "max_5h_pct": float(max_5h_pct),
            "service": service or "",
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "history": [],
        }
        budgets[budget_id] = rec
        data["active_budget_id"] = budget_id
        return rec, True

    return _with_ledger_lock(_op)


def meter_consume(
    budget_id: str | None = None,
    calls: int = 1,
    service: str | None = None,
    caller_run_id: str | None = None,
    dispatch_cap: int | None = None,
    dispatch_max_5h_pct: float | None = None,
    allow_stale_quota: bool = False,
) -> tuple[bool, dict[str, Any]]:
    """Atomically draw calls from the shared wave ledger; return (allowed, info)."""
    def _op(data: dict[str, Any]):
        budgets = data.get("budgets") or {}
        inherited = os.environ.get("WD_BUDGET_ID")
        bid = budget_id or inherited
        if not bid and not caller_run_id:
            bid = data.get("active_budget_id")
        rec = budgets.get(bid) if isinstance(bid, str) else None
        if (not isinstance(rec, dict) or rec.get("budget_id") != bid
                or (inherited and bid != inherited) or (os.environ.get("WD_RUN_ID") and not inherited)
                or type(calls) is not int or calls <= 0):
            raise PermitError("missing or invalid scoped permit")
        svc = rec.get("service")
        if not isinstance(svc, str) or (service is not None and service != svc) or (caller_run_id and not svc):
            raise PermitError("service outside granted scope")
        used, cap, max_pct = rec.get("used_calls"), rec.get("max_calls"), rec.get("max_5h_pct")
        if (type(used) is not int or used < 0 or type(cap) is not int or cap <= 0
                or type(max_pct) not in (int, float) or not 0 < max_pct <= 100
                or not isinstance(rec.get("history"), list)):
            raise PermitError("invalid budget counters")
        if dispatch_cap is not None:
            if dispatch_cap <= 0 or dispatch_cap > cap:
                raise PermitError("run cap must be within the granted budget")
            cap = dispatch_cap
        if svc and not svc.endswith("-free"):
            if dispatch_max_5h_pct is not None:
                if not 0 < dispatch_max_5h_pct <= 100:
                    raise PermitError("invalid run percentage cap")
                max_pct = min(max_pct, dispatch_max_5h_pct)
            snap = service_quota_snapshot(svc)
            if not snap or not valid_quota_percent(snap.get("five_hour_pct")):
                raise PermitError("missing or invalid metered quota reading")
            age = quota_age_seconds(snap.get("ts"))
            if age is None:
                raise PermitError("missing or invalid metered quota timestamp")
            if age > MAX_QUOTA_AGE_S and not allow_stale_quota:
                raise PermitError("stale metered quota reading")
            pct5 = snap["five_hour_pct"]
            if snap.get("limit_reached") or pct5 >= max_pct:
                return (
                    False,
                    {
                        "budget_id": bid,
                        "active": True,
                        "exhausted": True,
                        "reason": f"5h quota for '{svc}' ({pct5}%) >= cap {max_pct}%",
                        "used_calls": used,
                        "max_calls": cap,
                    },
                ), False
        if used + calls > cap:
            return (
                False,
                {
                    "budget_id": bid,
                    "active": True,
                    "exhausted": True,
                    "reason": f"call budget exhausted ({used}/{cap}, requested +{calls})",
                    "used_calls": used,
                    "max_calls": cap,
                },
            ), False
        rec["used_calls"] = used + calls
        rec["updated_at"] = now_iso()
        hist = list(rec.get("history") or [])
        hist.append({"ts": now_iso(), "run_id": caller_run_id or os.environ.get("WD_RUN_ID") or "", "calls": calls})
        rec["history"] = hist[-200:]
        budgets[bid] = rec
        return (
            True,
            {
                "budget_id": bid,
                "active": True,
                "exhausted": False,
                "used_calls": rec["used_calls"],
                "max_calls": cap,
                "remaining_calls": max(0, cap - rec["used_calls"]) if cap > 0 else None,
            },
        ), True

    return _with_ledger_lock(_op)


def meter_status(budget_id: str | None = None) -> dict[str, Any]:
    def _op(data: dict[str, Any]):
        budgets = data.get("budgets") or {}
        bid = budget_id or os.environ.get("WD_BUDGET_ID") or data.get("active_budget_id")
        if bid and bid in budgets:
            return {"active_budget_id": data.get("active_budget_id"), "budget": budgets[bid]}, False
        return {"active_budget_id": data.get("active_budget_id"), "budgets": budgets}, False

    return _with_ledger_lock(_op)


def meter_reset(budget_id: str | None = None) -> dict[str, Any]:
    def _op(data: dict[str, Any]):
        if os.environ.get("WD_RUN_ID"):
            raise PermitError("only the owner may reset the meter")
        budgets = data.setdefault("budgets", {})
        if budget_id:
            removed = budgets.pop(budget_id, None) is not None
            if data.get("active_budget_id") == budget_id:
                data["active_budget_id"] = None
            return {"reset": budget_id, "removed": removed}, True
        data.clear()
        return {"reset": "all", "removed": True}, True

    return _with_ledger_lock(_op)


# ---------------------------------------------------------------- host & quota helpers

def _read_cgroup_mem_available_bytes(cgroup_root: Path = Path("/sys/fs/cgroup")) -> int | None:
    """Return remaining RAM inside finite cgroup v2/v1 limits (excluding swap), or None if uncapped."""
    # cgroup v2: memory.max / memory.current
    v2_max = cgroup_root / "memory.max"
    v2_cur = cgroup_root / "memory.current"
    if v2_max.is_file() and v2_cur.is_file():
        try:
            raw_max = v2_max.read_text(encoding="utf-8").strip()
            if raw_max != "max":
                limit = int(raw_max)
                used = int(v2_cur.read_text(encoding="utf-8").strip())
                if 0 < limit < (1 << 60):
                    return max(0, limit - used)
        except (OSError, ValueError):
            pass
    # cgroup v1: memory/memory.limit_in_bytes / memory/memory.usage_in_bytes
    v1_max = cgroup_root / "memory" / "memory.limit_in_bytes"
    v1_cur = cgroup_root / "memory" / "memory.usage_in_bytes"
    if v1_max.is_file() and v1_cur.is_file():
        try:
            limit = int(v1_max.read_text(encoding="utf-8").strip())
            used = int(v1_cur.read_text(encoding="utf-8").strip())
            if 0 < limit < (1 << 60):
                return max(0, limit - used)
        except (OSError, ValueError):
            pass
    return None


def read_mem_available_gb(
    meminfo_path: Path = Path("/proc/meminfo"),
    cgroup_root: Path = Path("/sys/fs/cgroup"),
) -> float:
    """Return effective available RAM in GiB: min(host MemAvailable, cgroup headroom), excluding swap."""
    host_bytes: int | None = None
    try:
        with open(meminfo_path, encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    host_bytes = int(line.split()[1]) * 1024
                    break
    except (OSError, ValueError):
        pass
    cg_bytes = _read_cgroup_mem_available_bytes(cgroup_root)
    candidates = [b for b in (host_bytes, cg_bytes) if b is not None]
    if not candidates:
        return -1.0
    return round(min(candidates) / (1024 ** 3), 2)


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
                if not isinstance(row, dict) or row.get("kind") != "reading" or not isinstance(row.get("windows"), dict):
                    continue
                svc = row.get("service")
                if not isinstance(svc, str):
                    continue
                if svc not in latest or str(row.get("ts", "")) >= str(latest[svc].get("ts", "")):
                    latest[svc] = row
    except OSError:
        return {}
    return latest


def quota_age_seconds(ts: object) -> float | None:
    if not isinstance(ts, str) or not ts:
        return None
    try:
        reading = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if reading.utcoffset() is None:
            return None
        age = time.time() - reading.timestamp()
        return age if age >= 0 else None
    except (ValueError, OverflowError, OSError):
        return None


def valid_quota_percent(value: object) -> bool:
    return type(value) in (int, float) and 0 <= value <= 100


def service_quota_snapshot(service: str, qpath: Path | None = None) -> dict[str, Any] | None:
    if service.endswith("-free"):
        return {"service": service, "tier": "free", "five_hour_pct": None, "weekly_pct": None, "ts": now_iso()}
    latest = read_latest_quotas(qpath).get(service)
    if not latest:
        return None
    windows = latest.get("windows") or {}
    w5, ww, wm = [windows[k] if isinstance(windows.get(k), dict) else {}
                  for k in ("five_hour", "weekly", "monthly")]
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


def cooldown_file(service: str = "opencode-free") -> Path:
    if service == "opencode-free":
        return state_dir() / "free-cooldown.json"
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", service)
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
    retry_after_ms: int | None,
    run_id: str,
    reason: str,
    service: str = "opencode-free",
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
    _atomic_write_json(cooldown_file(service), payload)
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


def load_active_locks(*, prune: bool = True) -> list[dict[str, Any]]:
    adir = active_dir()
    if not adir.is_dir():
        return []
    live: list[dict[str, Any]] = []
    for p in sorted(adir.glob("*.json")):
        try:
            row = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            if prune:
                p.unlink(missing_ok=True)
            continue
        pid = int(row.get("pid") or -1)
        run_id = str(row.get("run_id") or p.stem)
        tagged_alive = bool(find_tagged_pids(run_id=run_id, wave_id=row.get("wave_id")))
        if pid_alive(pid) or tagged_alive:
            live.append(row)
        elif prune:
            # Preserve durable unfinished-run evidence before removing a stale lock.
            rpath = state_dir() / "runs" / run_id / "receipt.json"
            if not rpath.is_file():
                try:
                    rpath.parent.mkdir(parents=True, exist_ok=True)
                    _atomic_write_json(rpath, {
                        "run_id": run_id,
                        "pid": pid,
                        "role": row.get("role", ""),
                        "status": "orphaned_dead",
                        "pruned_lock_at": now_iso(),
                    })
                except OSError:
                    pass
            p.unlink(missing_ok=True)
    return live


def find_tagged_pids(*, run_id: str | None = None, wave_id: str | None = None) -> list[int]:
    """Scan /proc/<pid>/environ for processes tagged with WD_RUN_ID or WD_WAVE_ID (catches setsid/nohup children)."""
    if not run_id and not wave_id:
        return []
    me = os.getpid()
    found: list[int] = []
    proc_root = Path("/proc")
    if not proc_root.is_dir():
        return found
    for entry in proc_root.iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        if pid == me:
            continue
        try:
            raw = (entry / "environ").read_bytes()
        except OSError:
            continue
        env_items = raw.split(b"\x00")
        matched = False
        if run_id and f"WD_RUN_ID={run_id}".encode() in env_items:
            matched = True
        if wave_id and f"WD_WAVE_ID={wave_id}".encode() in env_items:
            matched = True
        if matched:
            found.append(pid)
    return sorted(found)


def _systemd_scope_available() -> bool:
    if os.environ.get("WD_NO_SYSTEMD") == "1":
        return False
    if not shutil.which("systemd-run") or not shutil.which("systemctl"):
        return False
    chk = subprocess.run(
        ["systemctl", "--user", "is-system-running"],
        capture_output=True,
        text=True,
    )
    return chk.returncode == 0 or chk.stdout.strip() in ("running", "degraded")


def terminate_scope(
    *,
    pid: int | None = None,
    pgid: int | None = None,
    run_id: str | None = None,
    wave_id: str | None = None,
    systemd_unit: str | None = None,
) -> list[int]:
    """Kill direct process group, systemd user scope, and any detached setsid grandchildren tagged with WD_RUN_ID/WD_WAVE_ID."""
    killed: set[int] = set()
    if systemd_unit and shutil.which("systemctl"):
        subprocess.run(["systemctl", "--user", "stop", systemd_unit], capture_output=True)

    targets = set(find_tagged_pids(run_id=run_id, wave_id=wave_id))
    if pid and pid > 0 and pid != os.getpid():
        targets.add(pid)

    if pgid and pgid > 0 and pgid != os.getpgrp():
        try:
            os.killpg(pgid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    for tp in list(targets):
        try:
            os.kill(tp, signal.SIGTERM)
            killed.add(tp)
        except ProcessLookupError:
            pass

    deadline = time.monotonic() + 2.0
    while time.monotonic() < deadline:
        remaining = [tp for tp in targets if pid_alive(tp)]
        if not remaining:
            break
        time.sleep(0.05)

    # Re-scan once in case a child spawned during SIGTERM
    targets.update(find_tagged_pids(run_id=run_id, wave_id=wave_id))
    if pgid and pgid > 0 and pgid != os.getpgrp():
        try:
            os.killpg(pgid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    for tp in list(targets):
        if pid_alive(tp):
            try:
                os.kill(tp, signal.SIGKILL)
                killed.add(tp)
            except ProcessLookupError:
                pass
    return sorted(killed)


# ---------------------------------------------------------------- path ownership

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
        outer, _ = (sb, sa) if sa.startswith(sb + "/") else (sa, sb)
        outer_pat = pb if outer == sb else pa
        if any(ch in outer_pat for ch in "*?[") or outer_pat == outer:
            return True
    return False


# ---------------------------------------------------------------- preflight & planning

def preflight_check(
    role_name: str | None = None,
    repo_root: str | None = None,
    owned_paths: list[str] | None = None,
    min_root_gb: float = 2.0,
    min_data_gb: float = 10.0,
    min_ram_gb: float = 1.5,
    max_5h_pct: float = 80.0,
    max_quota_age_s: int = MAX_QUOTA_AGE_S,
    allow_stale_quota: bool = False,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    roles = get_roles()

    ctrl = read_control()
    if ctrl["stop"]:
        errors.append(f"steering control.json has stop=true ({ctrl['note'] or 'operator stop'})")
    elif ctrl["paused"]:
        warnings.append(f"steering control.json has paused=true ({ctrl['note'] or 'operator pause'})")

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

    if role_name and not role:
        errors.append(f"unknown role '{role_name}' (known: {', '.join(sorted(roles))})")

    if role:
        same_role = [a for a in active if a.get("role") == role.name]
        if len(same_role) >= role.max_concurrency:
            errors.append(f"{role.name} concurrency {len(same_role)} >= cap {role.max_concurrency}")

        if role.service.endswith("-free"):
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
                age = quota_age_seconds(quota_snap.get("ts"))
                if age is None:
                    errors.append(f"missing or invalid quota timestamp for '{role.service}'")
                elif age > max_quota_age_s:
                    msg = f"quota reading for '{role.service}' is stale ({int(age)}s old)"
                    if allow_stale_quota:
                        warnings.append(msg)
                    else:
                        errors.append(msg)
                pct5 = quota_snap.get("five_hour_pct")
                if quota_snap.get("limit_reached"):
                    errors.append(f"service '{role.service}' reports limit_reached=true")
                elif not valid_quota_percent(pct5):
                    errors.append(f"missing or invalid 5h quota percentage for '{role.service}'")
                elif pct5 >= max_5h_pct:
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
        "control": ctrl,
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


def compute_cache_hit_ratio(tokens: dict[str, int] | None) -> float:
    if not tokens:
        return 0.0
    inp = int(tokens.get("input") or 0)
    cr = int(tokens.get("cache_read") or 0)
    denom = inp + cr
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
    guard_ext = guard_ext_path()
    web_ext = web_ext_path()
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


def run_process_with_scope(
    cmd: list[str],
    cwd: Path,
    timeout_s: int,
    *,
    env: dict[str, str],
    run_id: str,
    wave_id: str,
    stop_scope: str,
    on_spawn=None,
) -> tuple[int, str, str, bool, int, str | None]:
    """Run worker with process-group/systemd-scope tracking.

    In `attached` mode: waits up to timeout_s, kills the full tree (including detached setsid
    grandchildren) on timeout.
    In `detached-with-deadline` mode: launches detached with a recorded deadline and returns
    immediately without killing the worker at parent turn-end (caller stops via `worker-dispatch stop`).
    """
    systemd_unit: str | None = None
    launch_cmd = list(cmd)
    if _systemd_scope_available():
        safe_id = re.sub(r"[^A-Za-z0-9._-]", "-", run_id)[:40]
        systemd_unit = f"wd-{safe_id}.scope"
        launch_cmd = ["systemd-run", "--user", "--scope", f"--unit={systemd_unit}", "--", *cmd]

    if stop_scope == "detached-with-deadline":
        run_dir = state_dir() / "runs" / run_id
        run_dir.mkdir(parents=True, exist_ok=True)
        out_f = open(run_dir / "stdout.log", "w", encoding="utf-8")
        err_f = open(run_dir / "stderr.log", "w", encoding="utf-8")
        proc = subprocess.Popen(
            launch_cmd,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=out_f,
            stderr=err_f,
            env=env,
            start_new_session=True,
        )
        out_f.close()
        err_f.close()
        if on_spawn:
            on_spawn(proc.pid, systemd_unit)
        return EXIT_OK, "", "", False, proc.pid, systemd_unit

    proc = subprocess.Popen(
        launch_cmd,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        start_new_session=True,
    )
    if on_spawn:
        on_spawn(proc.pid, systemd_unit)
    timed_out = False
    try:
        stdout, stderr = proc.communicate(timeout=timeout_s)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        timed_out = True
        terminate_scope(pid=proc.pid, pgid=proc.pid, run_id=run_id, wave_id=wave_id, systemd_unit=systemd_unit)
        try:
            stdout, stderr = proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            stdout, stderr = "", ""
        rc = EXIT_TIMEOUT
    return rc, stdout, stderr, timed_out, proc.pid, systemd_unit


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
    _atomic_write_json(rpath, receipt)
    hpath = state_dir() / "history.jsonl"
    hpath.parent.mkdir(parents=True, exist_ok=True)
    summary = {
        k: receipt.get(k)
        for k in (
            "run_id", "wave_id", "stop_scope", "role", "status", "exit_code", "repo_root",
            "provider", "model", "effort", "tier", "service", "tokens", "cache_hit_ratio",
            "duration_s", "changed_files", "needs_sol_review", "rerouted_to_paid",
            "started_at", "finished_at",
        )
    }
    with open(hpath, "a", encoding="utf-8") as f:
        f.write(json.dumps(summary) + "\n")
    return rpath


# ---------------------------------------------------------------- plan validation + prefix ordering + TTL warnings

def validate_plan(
    plan_data: dict[str, Any],
    default_repo: str | None = None,
    min_root_gb: float = 2.0,
    min_data_gb: float = 10.0,
    min_ram_gb: float = 1.5,
    max_5h_pct: float = 80.0,
    max_quota_age_s: int = MAX_QUOTA_AGE_S,
    allow_stale_quota: bool = False,
    batch_order: str = "given",
) -> tuple[dict[str, Any], int]:
    """Validate a multi-wave worker split (or solo declaration) against live host/quota headroom."""
    schema_errors: list[str] = []
    ownership_errors: list[str] = []
    admission_errors: list[str] = []
    warnings: list[str] = []
    roles = get_roles()
    cfg = load_user_config()
    ttl_warn_s = float(cfg.get("cache_ttl_warn_s") or DEFAULT_CACHE_TTL_WARN_S)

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
    prev_wave_models: set[str] = set()

    for w_idx, wave in enumerate(raw_waves, 1):
        if not isinstance(wave, dict):
            schema_errors.append(f"wave #{w_idx} must be an object")
            continue
        wave_num = int(wave.get("wave", w_idx))
        gap_s = wave.get("estimated_gap_s", wave.get("ttl_gap_s"))
        if isinstance(gap_s, (int, float)) and gap_s > ttl_warn_s:
            warnings.append(
                f"wave {wave_num}: cache TTL gap {gap_s}s > {int(ttl_warn_s)}s may expire prompt cache; batch closer or run with --batch-order prefix"
            )
        tasks = wave.get("tasks")
        if not isinstance(tasks, list) or not tasks:
            schema_errors.append(f"wave {wave_num} requires a non-empty 'tasks' list")
            continue

        role_counts: dict[str, int] = {}
        wave_own: list[tuple[str, str, str]] = []  # (repo, task_id, pattern)
        wave_tasks_out: list[dict[str, Any]] = []
        wave_models: list[str] = []

        for t_idx, task in enumerate(tasks, 1):
            if not isinstance(task, dict):
                schema_errors.append(f"wave {wave_num} task #{t_idx} must be an object")
                continue
            tid = str(task.get("id") or f"w{wave_num}-t{t_idx}")
            if tid in seen_ids:
                schema_errors.append(f"duplicate task id '{tid}'")
            seen_ids.add(tid)

            rname = str(task.get("role") or "")
            role = roles.get(rname)
            if not role:
                schema_errors.append(f"task '{tid}': unknown role '{rname}'")
                continue
            referenced_roles.add(rname)
            role_counts[rname] = role_counts.get(rname, 0) + 1
            wave_models.append(f"{role.provider}/{role.model}")

            own = task.get("own") or []
            if isinstance(own, str):
                own = [own]
            if role.requires_own and not own:
                schema_errors.append(f"task '{tid}' (role '{rname}') requires non-empty 'own'")
            if role.requires_spec and not task.get("spec"):
                schema_errors.append(f"task '{tid}' (role '{rname}') requires 'spec'")
            if rname == "engineer":
                engineer_waves.append((wave_num, tid, task.get("spec")))
            if rname == "review":
                review_waves.add(wave_num)

            trepo = str(task.get("repo") or top_repo or "")
            canon_repo = str(Path(trepo).expanduser().resolve()) if trepo else ""
            for pat in own:
                for prev_repo, prev_tid, prev_pat in wave_own:
                    if prev_repo == canon_repo and patterns_overlap(prev_pat, pat):
                        ownership_errors.append(
                            f"wave {wave_num} ownership overlap between '{prev_tid}' ('{prev_pat}') and '{tid}' ('{pat}')"
                        )
                for lock in active:
                    if canon_repo and lock.get("repo_root") == canon_repo:
                        for ex in lock.get("owned_paths") or []:
                            if patterns_overlap(ex, pat):
                                ownership_errors.append(
                                    f"wave {wave_num} task '{tid}' overlaps active run {lock.get('run_id')} ('{ex}' vs '{pat}')"
                                )
                wave_own.append((canon_repo, tid, pat))

            t_gap = task.get("estimated_gap_s", task.get("ttl_gap_s"))
            if isinstance(t_gap, (int, float)) and t_gap > ttl_warn_s:
                warnings.append(
                    f"wave {wave_num} task '{tid}': cache TTL gap {t_gap}s > {int(ttl_warn_s)}s risks cold prompt cache"
                )

            prefix_key = str(task.get("cache_prefix") or (own[0].split("/")[0] if own else ""))
            wave_tasks_out.append({
                "id": tid,
                "role": rname,
                "model": role.model,
                "provider": role.provider,
                "cache_prefix": prefix_key,
                "own": list(own),
            })

        # Cold-prefix model swap warning within a wave when models alternate (e.g. A -> B -> A)
        transitions = sum(1 for i in range(1, len(wave_models)) if wave_models[i] != wave_models[i - 1])
        distinct_models = set(wave_models)
        if len(distinct_models) > 1 and transitions > (len(distinct_models) - 1):
            warnings.append(
                f"wave {wave_num}: interleaved model swaps ({' -> '.join(wave_models)}) cause cold prompt-cache prefixes; use --batch-order prefix"
            )
        if prev_wave_models and distinct_models and prev_wave_models.isdisjoint(distinct_models):
            warnings.append(
                f"wave {wave_num}: cold-prefix model swap from prior wave ({sorted(prev_wave_models)} -> {sorted(distinct_models)})"
            )
        prev_wave_models = distinct_models

        if batch_order == "prefix":
            wave_tasks_out.sort(key=lambda item: (item["provider"], item["model"], item["cache_prefix"], item["id"]))

        for rname, count in role_counts.items():
            cap = roles[rname].max_concurrency
            if count > cap:
                admission_errors.append(f"wave {wave_num} schedules {count} '{rname}' tasks > cap {cap}")

        parsed_waves.append({"wave": wave_num, "batch_order": batch_order, "tasks": wave_tasks_out})

    for wnum, tid, _ in engineer_waves:
        if not any(rw > wnum for rw in review_waves):
            schema_errors.append(
                f"task '{tid}' (engineer in wave {wnum}) requires a downstream 'review' wave (> {wnum})"
            )

    services_out: dict[str, Any] = {}
    checked_svcs: set[str] = set()
    for rname in sorted(referenced_roles):
        role = roles[rname]
        svc = role.service
        if svc in checked_svcs:
            continue
        checked_svcs.add(svc)
        if svc.endswith("-free"):
            cd = read_free_cooldown(svc)
            services_out[svc] = {"tier": "free", "cooldown": cd}
            if cd:
                admission_errors.append(f"free pool '{svc}' in 429 cooldown ({cd['remaining_s']}s remaining)")
        else:
            snap = service_quota_snapshot(svc)
            if not snap:
                admission_errors.append(f"no live quota reading for service '{svc}' in {quota_file()}")
                services_out[svc] = {"error": "missing"}
                continue
            pct5 = snap.get("five_hour_pct")
            headroom = round(max_5h_pct - pct5, 2) if valid_quota_percent(pct5) else None
            services_out[svc] = {
                "five_hour_pct": pct5,
                "weekly_pct": snap.get("weekly_pct"),
                "headroom_below_cap_pct": headroom,
                "ts": snap.get("ts"),
            }
            age = quota_age_seconds(snap.get("ts"))
            if age is None:
                admission_errors.append(f"missing or invalid quota timestamp for '{svc}'")
            elif age > max_quota_age_s:
                msg = f"quota reading for '{svc}' is stale ({int(age)}s old)"
                if allow_stale_quota:
                    warnings.append(msg)
                else:
                    admission_errors.append(msg)
            if snap.get("limit_reached"):
                admission_errors.append(f"service '{svc}' reports limit_reached=true")
            elif not valid_quota_percent(pct5):
                admission_errors.append(f"missing or invalid 5h quota percentage for '{svc}'")
            elif pct5 >= max_5h_pct:
                admission_errors.append(f"service '{svc}' 5h quota {pct5}% >= cap {max_5h_pct}%")
            elif headroom is not None and headroom <= 30.0:
                warnings.append(f"service '{svc}' has tight 5h headroom ({headroom}% below {max_5h_pct}% cap)")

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
            "mode": mode,
            "batch_order": batch_order,
            "host": {
                "disk_root_free_gb": host["disk_root_free_gb"],
                "disk_scratch_free_gb": host["disk_scratch_free_gb"],
                "ram_available_gb": host["ram_available_gb"],
                "active_runs": host["active_runs"],
            },
            "services": services_out,
            "waves": parsed_waves,
            "errors": errors,
            "warnings": warnings,
        },
        code,
    )


# ---------------------------------------------------------------- CLI subcommands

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
        plan_data = json.loads(sys.stdin.read())
    elif args.file:
        plan_data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    else:
        print("plan requires --stdin, --file, or --solo <reason>", file=sys.stderr)
        return EXIT_USAGE

    res, code = validate_plan(
        plan_data,
        default_repo=args.repo,
        min_root_gb=args.min_root_gb,
        min_data_gb=args.min_data_gb,
        min_ram_gb=args.min_ram_gb,
        max_5h_pct=args.max_5h_pct,
        allow_stale_quota=args.allow_stale_quota,
        batch_order=args.batch_order,
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"plan {'OK' if res['ok'] else 'BLOCKED'} (mode={res['mode']}, batch_order={res.get('batch_order', 'given')})")
        for w in res["warnings"]:
            print(f"  WARN: {w}")
        for e in res["errors"]:
            print(f"  BLOCK: {e}")
    return code


def cmd_run(args: argparse.Namespace) -> int:
    roles = get_roles()
    role = roles.get(args.role)
    if not role:
        print(f"unknown role '{args.role}' (known: {', '.join(roles)})", file=sys.stderr)
        return EXIT_USAGE

    owned = [normalize_rel(p) for p in (args.own or []) if normalize_rel(p)]
    if role.requires_own and not owned:
        print(f"role '{role.name}' requires at least one --own path/glob", file=sys.stderr)
        return EXIT_USAGE
    spec_path = Path(args.spec).expanduser().resolve() if args.spec else None
    if role.requires_spec and (not spec_path or not spec_path.is_file()):
        print(f"role '{role.name}' requires an existing --spec file", file=sys.stderr)
        return EXIT_USAGE

    raw_prompt = args.prompt or ""
    if args.prompt_file:
        raw_prompt = Path(args.prompt_file).expanduser().read_text(encoding="utf-8")
    if not raw_prompt.strip():
        print("run requires --prompt or --prompt-file", file=sys.stderr)
        return EXIT_USAGE

    repo_root, head_sha = resolve_repo(args.repo)
    base_ref = args.base_ref or head_sha

    # Check steering control.json before launching
    ctrl_status, ctrl_data = check_control_gate(wait_on_pause=args.wait_on_pause, max_wait_s=args.pause_timeout)
    if ctrl_status in ("stop", "paused"):
        out = {
            "status": f"{ctrl_status}_by_control",
            "control": ctrl_data,
            "role": role.name,
            "rerouted_to_paid": False,
        }
        print(json.dumps(out, indent=2) if args.json else f"run {ctrl_status}_by_control: {ctrl_data.get('note', '')}")
        return EXIT_ADMISSION

    budget_id = args.budget_id or os.environ.get("WD_BUDGET_ID")

    run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{role.name}-{uuid.uuid4().hex[:6]}"
    wave_id = args.wave_id or os.environ.get("WD_WAVE_ID") or f"wave-{uuid.uuid4().hex[:8]}"
    stop_scope = args.stop_scope

    # Free-pool 429 cooldown check -> EXIT_RATE_LIMITED (75) with rerouted_to_paid=False
    if role.service.endswith("-free"):
        cd = read_free_cooldown(role.service)
        if cd:
            rec = {
                "run_id": run_id,
                "wave_id": wave_id,
                "stop_scope": stop_scope,
                "role": role.name,
                "status": "rate_limited_429",
                "exit_code": EXIT_RATE_LIMITED,
                "repo_root": str(repo_root),
                "provider": role.provider,
                "model": role.model,
                "effort": role.effort,
                "tier": role.tier,
                "service": role.service,
                "rerouted_to_paid": False,
                "retry_after_ms": cd.get("retry_after_ms"),
                "cooldown": cd,
                "clone_dir": "",
                "clone_cleaned": True,
                "started_at": now_iso(),
                "finished_at": now_iso(),
            }
            print(json.dumps(rec, indent=2) if args.json else f"run {run_id}: rate_limited_429 (cooldown)")
            return EXIT_RATE_LIMITED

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
        print(json.dumps(pf, indent=2) if args.json else "preflight blocked: " + "; ".join(pf["errors"]))
        return EXIT_ADMISSION

    # A launch spends a call even if the child subsequently fails.
    allowed_meter, meter_info = meter_consume(budget_id=budget_id, calls=1, service=role.service,
                                              caller_run_id=run_id, dispatch_cap=args.max_calls,
                                              dispatch_max_5h_pct=args.max_5h_pct,
                                              allow_stale_quota=args.allow_stale_quota)
    if not allowed_meter:
        rec = {
            "rule_id": "dispatch-permit", "evidence_tier": "static", "action": "block",
            "run_id": run_id,
            "wave_id": wave_id,
            "role": role.name,
            "status": "quota_budget_exhausted",
            "exit_code": EXIT_RATE_LIMITED,
            "meter": meter_info,
            "rerouted_to_paid": False,
        }
        print(json.dumps(rec, indent=2) if args.json else f"meter blocked: {meter_info.get('reason')}")
        return EXIT_RATE_LIMITED

    clone_dir = scratch_root() / f"wd-{run_id}"
    run_dir = state_dir() / "runs" / run_id
    lock_file = active_dir() / f"{run_id}.json"
    started = now_iso()
    t0 = time.monotonic()
    quota_before = service_quota_snapshot(role.service)
    timeout_s = args.timeout if args.timeout is not None else role.default_timeout

    base_sha = clone_isolated(repo_root, base_ref, clone_dir, args.branch)
    full_prompt = compose_prompt(role, raw_prompt, owned, spec_path, args.accept_cmd, args.review_run, args.max_searches)
    cmd = build_worker_command(role, full_prompt)

    child_env = os.environ.copy()
    child_env["WD_RUN_ID"] = run_id
    child_env["WD_WAVE_ID"] = wave_id
    child_env["WD_STOP_SCOPE"] = stop_scope
    child_env["WD_QUOTA_LEDGER"] = str(quota_ledger_path())
    if budget_id:
        child_env["WD_BUDGET_ID"] = budget_id

    lock_payload: dict[str, Any] = {
        "run_id": run_id,
        "wave_id": wave_id,
        "stop_scope": stop_scope,
        "deadline_epoch": time.time() + timeout_s,
        "pid": os.getpid(),
        "child_pid": None,
        "pgid": None,
        "systemd_unit": None,
        "role": role.name,
        "repo_root": str(repo_root),
        "owned_paths": owned,
        "clone_dir": str(clone_dir),
        "started_at": started,
    }
    _atomic_write_json(lock_file, lock_payload)

    def _on_spawn(child_pid: int, unit: str | None) -> None:
        lock_payload["pid"] = child_pid if stop_scope == "detached-with-deadline" else os.getpid()
        lock_payload["child_pid"] = child_pid
        lock_payload["pgid"] = child_pid
        lock_payload["systemd_unit"] = unit
        _atomic_write_json(lock_file, lock_payload)

    if stop_scope == "detached-with-deadline":
        _, _, _, _, child_pid, unit = run_process_with_scope(
            cmd,
            clone_dir,
            timeout_s,
            env=child_env,
            run_id=run_id,
            wave_id=wave_id,
            stop_scope=stop_scope,
            on_spawn=_on_spawn,
        )
        receipt = {
            "run_id": run_id,
            "wave_id": wave_id,
            "stop_scope": stop_scope,
            "pid": child_pid,
            "systemd_unit": unit,
            "deadline_epoch": lock_payload["deadline_epoch"],
            "role": role.name,
            "status": "running_detached",
            "exit_code": EXIT_OK,
            "repo_root": str(repo_root),
            "base_sha": base_sha,
            "clone_dir": str(clone_dir),
            "clone_cleaned": False,
            "provider": role.provider,
            "model": role.model,
            "effort": role.effort,
            "tier": role.tier,
            "service": role.service,
            "owned_paths": owned,
            "rerouted_to_paid": False,
            "started_at": started,
            "finished_at": None,
        }
        save_receipt(run_dir, receipt)
        print(json.dumps(receipt, indent=2) if args.json else f"detached {run_id} wave={wave_id} pid={child_pid}")
        return EXIT_OK

    clone_cleaned = False
    try:
        rc, stdout, stderr, timed_out, _, _ = run_process_with_scope(
            cmd,
            clone_dir,
            timeout_s,
            env=child_env,
            run_id=run_id,
            wave_id=wave_id,
            stop_scope=stop_scope,
            on_spawn=_on_spawn,
        )
    finally:
        lock_file.unlink(missing_ok=True)

    duration_s = round(time.monotonic() - t0, 2)
    quota_after = service_quota_snapshot(role.service)
    combined = (stdout or "") + "\n" + (stderr or "")
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "stdout.log").write_text(stdout or "", encoding="utf-8")
    (run_dir / "stderr.log").write_text(stderr or "", encoding="utf-8")

    tokens: dict[str, int] | None = None
    answer = ""
    err_msg: str | None = None
    if role.cli == "opencode":
        tokens, answer = parse_opencode_output(stdout or "")
    else:
        tokens, answer, err_msg = parse_pi_output(stdout or "")

    status = "ok"
    exit_code = EXIT_OK
    retry_after_ms: int | None = None
    changed_files: list[str] = []
    out_of_scope: list[str] = []
    patch_path: str | None = None

    if timed_out:
        status = "timeout"
        exit_code = EXIT_TIMEOUT
    elif role.service.endswith("-free") and detect_free_429(combined, rc):
        status = "rate_limited_429"
        exit_code = EXIT_RATE_LIMITED
        retry_after_ms = parse_retry_after_ms(combined)
        write_free_cooldown(retry_after_ms, run_id, combined.strip()[:300], service=role.service)
    elif rc != 0 or err_msg:
        status = "failed"
        exit_code = EXIT_FAILED
    else:
        changed_files, patch_text = collect_changes(clone_dir, base_sha)
        if role.read_only and changed_files:
            out_of_scope = list(changed_files)
            status = "ownership_violation"
            exit_code = EXIT_OWNERSHIP
        elif not role.read_only:
            out_of_scope = [f for f in changed_files if not any(path_matches_pattern(f, pat) for pat in owned)]
            if out_of_scope:
                status = "ownership_violation"
                exit_code = EXIT_OWNERSHIP
            elif patch_text:
                pp = run_dir / "changes.patch"
                pp.write_text(patch_text, encoding="utf-8")
                patch_path = str(pp)

        if status == "ok" and args.accept_cmd:
            ac = subprocess.run(args.accept_cmd, shell=True, cwd=clone_dir, capture_output=True, text=True)
            if ac.returncode != 0:
                status = "accept_cmd_failed"
                exit_code = EXIT_FAILED
                err_msg = (ac.stderr or ac.stdout).strip()[:400]

    # Clean clone automatically for read-only roles and failed/timeout/429/ownership-violating runs
    if role.read_only or status != "ok":
        shutil.rmtree(clone_dir, ignore_errors=True)
        clone_cleaned = not clone_dir.exists()

    receipt = {
        "run_id": run_id,
        "wave_id": wave_id,
        "stop_scope": stop_scope,
        "role": role.name,
        "status": status,
        "exit_code": exit_code,
        "repo_root": str(repo_root),
        "base_sha": base_sha,
        "clone_dir": str(clone_dir),
        "clone_cleaned": clone_cleaned,
        "provider": role.provider,
        "model": role.model,
        "effort": role.effort,
        "tier": role.tier,
        "service": role.service,
        "owned_paths": owned,
        "changed_files": changed_files,
        "out_of_scope_files": out_of_scope,
        "patch_path": patch_path,
        "tokens": tokens,
        "cache_hit_ratio": compute_cache_hit_ratio(tokens),
        "quota_before": quota_before,
        "quota_after": quota_after,
        "quota_delta": quota_delta(quota_before, quota_after),
        "needs_sol_review": role.needs_sol_review,
        "rerouted_to_paid": False,
        "retry_after_ms": retry_after_ms,
        "answer_excerpt": answer[:1000],
        "error": err_msg,
        "duration_s": duration_s,
        "started_at": started,
        "finished_at": now_iso(),
    }
    save_receipt(run_dir, receipt)
    if args.json:
        print(json.dumps(receipt, indent=2))
    else:
        print(
            f"run {run_id}: status={status} role={role.name} changed={len(changed_files)} "
            f"cache_hit={receipt['cache_hit_ratio']} duration={duration_s}s"
        )
    return exit_code


def cmd_apply(args: argparse.Namespace) -> int:
    run_dir = state_dir() / "runs" / args.run_id
    rpath = run_dir / "receipt.json"
    if not rpath.is_file():
        print(f"receipt not found for run '{args.run_id}'", file=sys.stderr)
        return EXIT_USAGE
    receipt = json.loads(rpath.read_text(encoding="utf-8"))
    if receipt.get("status") != "ok":
        print(f"cannot apply run '{args.run_id}' with status={receipt.get('status')}", file=sys.stderr)
        return EXIT_ADMISSION

    if receipt.get("needs_sol_review"):
        rev_id = args.reviewed_by
        if not rev_id:
            print(f"run '{args.run_id}' requires --reviewed-by <review_run_id> before apply", file=sys.stderr)
            return EXIT_ADMISSION
        rev_path = state_dir() / "runs" / rev_id / "receipt.json"
        if not rev_path.is_file():
            print(f"review receipt '{rev_id}' not found", file=sys.stderr)
            return EXIT_ADMISSION
        rev_rec = json.loads(rev_path.read_text(encoding="utf-8"))
        if rev_rec.get("role") != "review" or rev_rec.get("status") != "ok":
            print(f"review run '{rev_id}' is not a passing review", file=sys.stderr)
            return EXIT_ADMISSION

    repo_root = Path(receipt["repo_root"])
    patch_path = receipt.get("patch_path")
    if patch_path and Path(patch_path).is_file():
        ap = git_run(["apply", "--3way", patch_path], cwd=repo_root, check=False)
        if ap.returncode != 0:
            ap2 = git_run(["apply", patch_path], cwd=repo_root, check=False)
            if ap2.returncode != 0:
                print(f"git apply failed: {ap2.stderr.strip()}", file=sys.stderr)
                return EXIT_FAILED

    clone_cleaned = False
    clone_dir = Path(receipt.get("clone_dir") or "")
    if not args.keep_clone and str(clone_dir):
        shutil.rmtree(clone_dir, ignore_errors=True)
        clone_cleaned = not clone_dir.exists()

    receipt["applied_at"] = now_iso()
    receipt["reviewed_by"] = args.reviewed_by
    receipt["clone_cleaned"] = clone_cleaned
    _atomic_write_json(rpath, receipt)

    out = {"ok": True, "run_id": args.run_id, "applied_files": receipt.get("changed_files", []), "clone_cleaned": clone_cleaned}
    print(json.dumps(out, indent=2) if args.json else f"applied {args.run_id} ({len(out['applied_files'])} files)")
    return EXIT_OK


def cmd_stop(args: argparse.Namespace) -> int:
    """Stop a running worker or entire wave (killing detached setsid grandchildren + cleaning scratch clones)."""
    target = args.target
    adir = active_dir()
    matched: list[dict[str, Any]] = []
    if adir.is_dir():
        for p in sorted(adir.glob("*.json")):
            try:
                row = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if row.get("run_id") == target or row.get("wave_id") == target:
                matched.append({"path": p, "row": row})

    killed_pids: set[int] = set()
    cleaned_clones: list[str] = []

    for item in matched:
        row = item["row"]
        pids = terminate_scope(
            pid=row.get("child_pid") or row.get("pid"),
            pgid=row.get("pgid"),
            run_id=row.get("run_id"),
            wave_id=row.get("wave_id"),
            systemd_unit=row.get("systemd_unit"),
        )
        killed_pids.update(pids)
        cdir = Path(row.get("clone_dir") or "")
        if str(cdir) and cdir.exists():
            shutil.rmtree(cdir, ignore_errors=True)
            if not cdir.exists():
                cleaned_clones.append(str(cdir))
        item["path"].unlink(missing_ok=True)
        rpath = state_dir() / "runs" / str(row.get("run_id") or "") / "receipt.json"
        if rpath.is_file():
            try:
                rec = json.loads(rpath.read_text(encoding="utf-8"))
                rec["status"] = "stopped"
                rec["finished_at"] = now_iso()
                rec["clone_cleaned"] = not cdir.exists()
                _atomic_write_json(rpath, rec)
            except (OSError, ValueError):
                pass

    # Also sweep any orphan tagged processes whose lock file was already gone
    orphan_pids = terminate_scope(run_id=target, wave_id=target)
    killed_pids.update(orphan_pids)

    out = {
        "ok": True,
        "target": target,
        "stopped_runs": [m["row"].get("run_id") for m in matched],
        "killed_pids": sorted(killed_pids),
        "cleaned_clones": cleaned_clones,
    }
    print(json.dumps(out, indent=2) if args.json else f"stopped {target}: runs={len(out['stopped_runs'])} pids={out['killed_pids']}")
    return EXIT_OK


def cmd_meter(args: argparse.Namespace) -> int:
    if args.meter_cmd == "init":
        bid = args.budget_id or f"budget-{uuid.uuid4().hex[:8]}"
        rec = meter_init(bid, max_calls=args.max_calls, max_5h_pct=args.max_5h_pct, service=args.service)
        print(json.dumps(rec, indent=2) if args.json else f"meter init {bid}: max_calls={rec['max_calls']} max_5h_pct={rec['max_5h_pct']}")
        return EXIT_OK
    if args.meter_cmd == "consume":
        allowed, info = meter_consume(budget_id=args.budget_id, calls=args.calls, service=args.service)
        print(json.dumps(info, indent=2) if args.json else f"meter consume: allowed={allowed} {info}")
        return EXIT_OK if allowed else EXIT_RATE_LIMITED
    if args.meter_cmd == "status":
        st = meter_status(args.budget_id)
        print(json.dumps(st, indent=2) if args.json else json.dumps(st))
        return EXIT_OK
    if args.meter_cmd == "reset":
        res = meter_reset(args.budget_id)
        print(json.dumps(res, indent=2) if args.json else f"meter reset: {res}")
        return EXIT_OK
    return EXIT_USAGE


def cmd_control(args: argparse.Namespace) -> int:
    if args.clear:
        res = write_control(clear=True)
    elif args.pause or args.resume or args.stop or args.approval is not None or args.note is not None:
        paused = True if args.pause else (False if args.resume else None)
        stop = True if args.stop else (False if args.resume else None)
        res = write_control(paused=paused, stop=stop, approval=args.approval, note=args.note)
    else:
        res = read_control()
    print(json.dumps(res, indent=2) if args.json else f"control: paused={res['paused']} stop={res['stop']} approval={res['approval']!r}")
    return EXIT_OK


def cmd_status(args: argparse.Namespace) -> int:
    out = {
        "state_dir": str(state_dir()),
        "scratch_root": str(scratch_root()),
        "active_runs": load_active_locks(prune=False),
        "control": read_control(),
        "meter": meter_status(),
        "roles": sorted(get_roles()),
    }
    print(json.dumps(out, indent=2) if args.json else f"active={len(out['active_runs'])} paused={out['control']['paused']} stop={out['control']['stop']}")
    return EXIT_OK


def cmd_clean(args: argparse.Namespace) -> int:
    sroot = scratch_root()
    active_clones = {a.get("clone_dir") for a in load_active_locks()}
    removed: list[str] = []
    if sroot.is_dir():
        for p in sorted(sroot.glob("wd-*")):
            if str(p) in active_clones:
                continue
            if not args.dry_run:
                shutil.rmtree(p, ignore_errors=True)
            removed.append(str(p))
    out = {"ok": True, "dry_run": args.dry_run, "removed": removed}
    print(json.dumps(out, indent=2) if args.json else f"clean: {len(removed)} scratch dir(s)")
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

    p_pf = sub.add_parser("preflight", help="check disk, RAM, quota, cooldown, and ownership locks")
    p_pf.add_argument("--role")
    p_pf.add_argument("--repo")
    p_pf.add_argument("--own", action="append", default=[])
    add_host_flags(p_pf)

    p_pl = sub.add_parser("plan", help="validate multi-wave plan or --solo escape hatch")
    p_pl.add_argument("--stdin", action="store_true")
    p_pl.add_argument("--file")
    p_pl.add_argument("--solo")
    p_pl.add_argument("--repo")
    p_pl.add_argument("--batch-order", choices=("given", "prefix"), default="given")
    add_host_flags(p_pl)

    p_run = sub.add_parser("run", help="run an isolated worker in a shared git clone")
    p_run.add_argument("--role", required=True)
    p_run.add_argument("--repo", default=".")
    p_run.add_argument("--base-ref")
    p_run.add_argument("--branch")
    p_run.add_argument("--spec")
    p_run.add_argument("--own", action="append", default=[])
    p_run.add_argument("--accept-cmd")
    p_run.add_argument("--review-run")
    p_run.add_argument("--prompt")
    p_run.add_argument("--prompt-file")
    p_run.add_argument("--timeout", type=int)
    p_run.add_argument("--max-searches", type=int, default=15)
    p_run.add_argument("--wave-id")
    p_run.add_argument("--stop-scope", choices=STOP_SCOPES, default="attached")
    p_run.add_argument("--budget-id", help="owner-issued meter init --service SERVICE --max-calls N budget or WD_BUDGET_ID")
    p_run.add_argument("--max-calls", type=int, help="optional tighter cap, never creates or refills a budget")
    p_run.add_argument("--wait-on-pause", action="store_true")
    p_run.add_argument("--pause-timeout", type=float, default=30.0)
    add_host_flags(p_run)

    p_ap = sub.add_parser("apply", help="apply a passing run's patch to the target repo and clean its clone")
    p_ap.add_argument("run_id")
    p_ap.add_argument("--reviewed-by")
    p_ap.add_argument("--keep-clone", action="store_true")
    p_ap.add_argument("--json", action="store_true")

    p_stop = sub.add_parser("stop", help="stop a running worker or wave and sweep detached grandchildren + clones")
    p_stop.add_argument("target", help="run_id or wave_id")
    p_stop.add_argument("--json", action="store_true")

    p_meter = sub.add_parser("meter", help="manage shared nested call-boundary quota ledger")
    msub = p_meter.add_subparsers(dest="meter_cmd", required=True)
    pm_init = msub.add_parser("init")
    pm_init.add_argument("--budget-id")
    pm_init.add_argument("--max-calls", type=int, required=True)
    pm_init.add_argument("--max-5h-pct", type=float, default=80.0)
    pm_init.add_argument("--service")
    pm_init.add_argument("--json", action="store_true")
    pm_con = msub.add_parser("consume")
    pm_con.add_argument("--budget-id")
    pm_con.add_argument("--calls", type=int, default=1)
    pm_con.add_argument("--service")
    pm_con.add_argument("--json", action="store_true")
    pm_st = msub.add_parser("status")
    pm_st.add_argument("--budget-id")
    pm_st.add_argument("--json", action="store_true")
    pm_rs = msub.add_parser("reset")
    pm_rs.add_argument("--budget-id")
    pm_rs.add_argument("--json", action="store_true")

    p_ctrl = sub.add_parser("control", help="read or atomically update steering control.json")
    p_ctrl.add_argument("--pause", action="store_true")
    p_ctrl.add_argument("--resume", action="store_true")
    p_ctrl.add_argument("--stop", action="store_true")
    p_ctrl.add_argument("--clear", action="store_true")
    p_ctrl.add_argument("--approval")
    p_ctrl.add_argument("--note")
    p_ctrl.add_argument("--json", action="store_true")

    p_st = sub.add_parser("status", help="show active runs, control state, and quota meter")
    p_st.add_argument("--json", action="store_true")

    p_cl = sub.add_parser("clean", help="remove inactive scratch clones")
    p_cl.add_argument("--dry-run", action="store_true")
    p_cl.add_argument("--json", action="store_true")

    return ap


def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    args = ap.parse_args(argv)
    if args.cmd == "preflight":
        return cmd_preflight(args)
    if args.cmd == "plan":
        return cmd_plan(args)
    if args.cmd in ("run", "meter"):
        try:
            return cmd_run(args) if args.cmd == "run" else cmd_meter(args)
        except PermitError as exc:
            rec = {"rule_id": "dispatch-permit", "evidence_tier": "static", "action": "block",
                   "status": "invalid_permit", "reason": str(exc), "rerouted_to_paid": False}
            print(json.dumps(rec) if args.json else f"dispatch-permit: {exc}. Ask the owner for a scoped budget.")
            return EXIT_ADMISSION
    if args.cmd == "apply":
        return cmd_apply(args)
    if args.cmd == "stop":
        return cmd_stop(args)
    if args.cmd == "control":
        return cmd_control(args)
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd == "clean":
        return cmd_clean(args)
    return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
