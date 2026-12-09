#!/usr/bin/env python3
"""Check, snapshot/diff, and optionally install external host CLI tools declared in tools.tsv.

Single source of truth for host tool dependencies (used by ./install.sh
--check-tools / --install-tools and `deps.py snapshot`). Python 3.8+ stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MANIFEST = os.path.join(ROOT, "tools.tsv")
DEFAULT_SNAPSHOT_PATH = os.path.expanduser("~/.local/state/skills-env/snapshot.json")
MANAGER_BIN = {
    "uv": "uv",
    "pipx": "pipx",
    "brew": "brew",
    "apt": "apt-get",
    "npm": "npm",
    "cargo": "cargo",
}


@dataclass
class Tool:
    name: str
    level: str
    check: str
    used_by: str
    recipes: list[tuple[str, str]]
    notes: str


def load(path: str = MANIFEST) -> list[Tool]:
    tools: list[Tool] = []
    with open(path, encoding="utf-8") as fh:
        for lineno, raw in enumerate(fh, 1):
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            cols = raw.rstrip("\n").split("\t")
            if len(cols) != 6:
                raise ValueError(f"{path}:{lineno}: expected 6 tab-separated columns, got {len(cols)}")
            recipes = []
            for entry in cols[4].split(";"):
                entry = entry.strip()
                if not entry:
                    continue
                mgr, cmd = entry.split(":", 1)
                recipes.append((mgr.strip(), cmd.strip()))
            tools.append(Tool(cols[0], cols[1], cols[2], cols[3], recipes, cols[5]))
    return tools


def find_bin(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    local_bin = os.path.expanduser(f"~/.local/bin/{name}")
    if os.path.isfile(local_bin) and os.access(local_bin, os.X_OK):
        return local_bin
    return None


def pick_recipe(tool: Tool) -> tuple[str, str] | None:
    for mgr, cmd in tool.recipes:
        if mgr == "url":
            continue
        bin_name = MANAGER_BIN.get(mgr, mgr)
        if shutil.which(bin_name):
            return mgr, cmd
    for mgr, cmd in tool.recipes:
        if mgr == "url":
            return mgr, cmd
    return tool.recipes[0] if tool.recipes else None


def select(tools: list[Tool], names: list[str]) -> list[Tool]:
    if not names:
        return tools
    by_name = {t.name: t for t in tools}
    unknown = [n for n in names if n not in by_name]
    if unknown:
        known = ", ".join(by_name)
        print(f"deps: unknown tool(s): {', '.join(unknown)} (known: {known})", file=sys.stderr)
        sys.exit(2)
    return [by_name[n] for n in names]


TOOLS_LAYER = "tools.tsv"
RESERVED_LAYERS = frozenset({TOOLS_LAYER, "tool"})
PROBE_TIMEOUT = 10.0


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def probe_capabilities(
    tools: list[Tool],
    extra_layers: dict[str, list[str]] | None = None,
    finder=None,
    tool_scope: list[str] | None = None,
    timeout: float = PROBE_TIMEOUT,
) -> dict[str, Any]:
    """Capture live capabilities plus per-layer probe status.

    snapshot["layers"][name] records status ("ok" | "failed" | "timed_out"), the probe, observed_at,
    count (on "ok"; 0 means a successful empty probe), and error/returncode on failure. A failed or
    timed-out probe contributes no capabilities but is never reported as an empty "ok" layer.
    tool_scope names the tools.tsv subset requested; None means the whole manifest.
    """
    resolve_fn = finder or find_bin
    caps: dict[str, dict[str, Any]] = {}
    layers: dict[str, dict[str, Any]] = {}

    for layer_name in extra_layers or {}:
        if layer_name in RESERVED_LAYERS:
            raise ValueError(f"reserved layer name: {layer_name!r}")

    observed_at = _now()
    scope = sorted(tool_scope) if tool_scope else None
    tool_probe = f"{TOOLS_LAYER}[{','.join(scope)}]" if scope else TOOLS_LAYER
    tool_caps: dict[str, dict[str, Any]] = {}
    try:
        for t in tools:
            path = resolve_fn(t.check)
            if path:
                tool_caps[f"tool:{t.name}"] = {
                    "layer": TOOLS_LAYER,
                    "name": t.name,
                    "level": t.level,
                    "path": path,
                    "observation": "current",
                }
    except OSError as exc:
        layers[TOOLS_LAYER] = {
            "status": "failed",
            "requested": True,
            "probe": tool_probe,
            "scope": scope,
            "observed_at": observed_at,
            "returncode": None,
            "error": f"{type(exc).__name__}: {exc}",
        }
    else:
        caps.update(tool_caps)
        layers[TOOLS_LAYER] = {
            "status": "ok",
            "requested": True,
            "probe": tool_probe,
            "scope": scope,
            "observed_at": observed_at,
            "count": len(tool_caps),
        }

    for layer_name, cmd in (extra_layers or {}).items():
        meta: dict[str, Any] = {"requested": True, "probe": list(cmd), "observed_at": _now()}
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            meta.update(status="timed_out", returncode=None, error=f"probe exceeded {timeout:g}s timeout")
        except (OSError, subprocess.SubprocessError) as exc:
            meta.update(status="failed", returncode=None, error=f"{type(exc).__name__}: {exc}")
        else:
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout or "").strip().splitlines()
                meta.update(
                    status="failed",
                    returncode=proc.returncode,
                    error=err[-1][:200] if err else f"exit {proc.returncode}",
                )
            else:
                count = 0
                for line in proc.stdout.splitlines():
                    item = line.strip()
                    if item:
                        key = f"{layer_name}:{item}"
                        if key not in caps:
                            count += 1
                        caps[key] = {"layer": layer_name, "name": item, "observation": "current"}
                meta.update(status="ok", count=count)
        layers[layer_name] = meta

    return {"captured_at": observed_at, "layers": layers, "capabilities": caps}


def _prior_caps(prev: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Every capability the previous snapshot held: current ones and retained last-known ones."""
    prev = prev or {}
    merged: dict[str, dict[str, Any]] = {}
    for key, entry in (prev.get("last_known_capabilities") or {}).items():
        merged[key] = entry
    for key, entry in (prev.get("capabilities") or {}).items():
        merged[key] = dict(entry, last_observed_at=entry.get("last_observed_at") or prev.get("captured_at"))
    return merged


def _layer_of(key: str, entry: dict[str, Any]) -> str:
    return entry.get("layer") or key.split(":", 1)[0]


def _in_scope(entry: dict[str, Any], meta: dict[str, Any]) -> bool:
    scope = meta.get("scope")
    return not scope or entry.get("name") in scope


def _curr_layers(curr: dict[str, Any]) -> dict[str, dict[str, Any]]:
    layers = curr.get("layers")
    if layers is not None:
        return layers
    # Snapshot built before per-layer status existed: every layer holding a capability was probed ok.
    found: dict[str, dict[str, Any]] = {}
    for key, entry in (curr.get("capabilities") or {}).items():
        found.setdefault(_layer_of(key, entry), {"status": "ok", "requested": True})
    return found


def _prior_layers(prev: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Every layer previously observed: prefer last-known 'ok' observation over transient probe failures."""
    prev = prev or {}
    merged: dict[str, dict[str, Any]] = {}
    for name, meta in (prev.get("last_known_layers") or {}).items():
        if isinstance(meta, dict):
            merged[name] = dict(meta)
    for name, meta in _curr_layers(prev).items():
        if isinstance(meta, dict):
            row = dict(meta)
            row.setdefault("observed_at", prev.get("captured_at"))
            existing = merged.get(name)
            if row.get("status") != "ok" and existing and existing.get("status") == "ok":
                # Keep the last verified 'ok' observation (including count=0) across failed -> omitted hops.
                continue
            merged[name] = row
    return merged


def _classify(prev: dict[str, Any] | None, curr: dict[str, Any]) -> tuple[set[str], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Split prior capabilities into (comparable keys, unknown last-known, unobserved last-known)."""
    layers = _curr_layers(curr)
    comparable: set[str] = set()
    unknown: dict[str, dict[str, Any]] = {}
    unobserved: dict[str, dict[str, Any]] = {}
    for key, entry in _prior_caps(prev).items():
        meta = layers.get(_layer_of(key, entry))
        if meta is None or not _in_scope(entry, meta):
            unobserved[key] = entry
        elif meta.get("status") == "ok":
            comparable.add(key)
        else:
            unknown[key] = entry
    return comparable, unknown, unobserved


def _by_layer(caps: dict[str, dict[str, Any]]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for key, entry in caps.items():
        out.setdefault(_layer_of(key, entry), []).append(key)
    return {layer: sorted(keys) for layer, keys in sorted(out.items())}


def diff_snapshots(prev: dict[str, Any] | None, curr: dict[str, Any]) -> dict[str, Any]:
    """Diff within successfully probed scope only.

    orphaned lists removals observed by an "ok" probe of the same layer/scope. Prior capabilities of a
    failed/timed-out layer land in "unknown"; those of a layer (or tools.tsv scope) not requested in
    this refresh land in "unobserved". Layer-level observations (including verified empty count=0 layers)
    are retained as unobserved when omitted. Neither unknown nor unobserved is ever reported as orphaned.
    """
    curr_caps = curr.get("capabilities") or {}
    comparable, unknown, unobserved = _classify(prev, curr)
    curr_keys = set(curr_caps)
    layers = _curr_layers(curr)
    prior_layers = _prior_layers(prev)
    unknown_by_layer = _by_layer(unknown)
    unobserved_by_layer = _by_layer(unobserved)

    layer_report: dict[str, dict[str, Any]] = {}
    for name, meta in sorted(layers.items()):
        row = {"outcome": "observed" if meta.get("status") == "ok" else "unknown", "status": meta.get("status")}
        if meta.get("status") == "ok":
            row["count"] = meta.get("count", sum(1 for k, e in curr_caps.items() if _layer_of(k, e) == name))
        else:
            row["returncode"] = meta.get("returncode")
            row["error"] = meta.get("error")
            prev_meta = prior_layers.get(name)
            if prev_meta:
                row["last_known_status"] = prev_meta.get("status")
                if prev_meta.get("count") is not None:
                    row["last_known_count"] = prev_meta.get("count")
                if prev_meta.get("observed_at"):
                    row["last_observed_at"] = prev_meta.get("observed_at")
        layer_report[name] = row
    for name, keys in unknown_by_layer.items():
        layer_report[name]["last_known"] = keys
    for name, prev_meta in sorted(prior_layers.items()):
        if name in layers:
            continue
        kept = unobserved_by_layer.setdefault(name, [])
        row: dict[str, Any] = {
            "outcome": "unobserved",
            "status": None,
            "last_known_status": prev_meta.get("status"),
            "last_observed_at": prev_meta.get("observed_at"),
            "unobserved_last_known": kept,
        }
        if prev_meta.get("count") is not None:
            row["last_known_count"] = prev_meta.get("count")
        if prev_meta.get("probe") is not None:
            row["last_known_probe"] = prev_meta.get("probe")
        layer_report[name] = row
    for name, keys in unobserved_by_layer.items():
        row = layer_report.setdefault(name, {"outcome": "unobserved", "status": None})
        row["unobserved_last_known"] = keys

    return {
        "captured_at": curr.get("captured_at"),
        "previous_at": (prev or {}).get("captured_at"),
        "total": len(curr_keys),
        "new": sorted(curr_keys - comparable),
        "orphaned": sorted(comparable - curr_keys),
        "unchanged_count": len(curr_keys & comparable),
        "unknown": unknown_by_layer,
        "unobserved": dict(sorted(unobserved_by_layer.items())),
        "layers": dict(sorted(layer_report.items())),
    }


def merge_snapshots(prev: dict[str, Any] | None, curr: dict[str, Any]) -> dict[str, Any]:
    """Snapshot to persist: current observations plus prior evidence for unknown/unobserved scope.

    Retained capabilities move to last_known_capabilities and retained layer records (including
    previously verified empty count=0 layers) move to last_known_layers with observation "last_known"
    and reason ("unknown" | "unobserved"); they never mix with current observations.
    """
    _, unknown, unobserved = _classify(prev, curr)
    last_known: dict[str, dict[str, Any]] = {}
    for reason, caps in (("unknown", unknown), ("unobserved", unobserved)):
        for key, entry in caps.items():
            last_known[key] = dict(entry, observation="last_known", reason=reason)
    curr_layers = _curr_layers(curr)
    last_known_layers: dict[str, dict[str, Any]] = {}
    for name, prev_meta in sorted(_prior_layers(prev).items()):
        cur_meta = curr_layers.get(name)
        if cur_meta is None:
            last_known_layers[name] = dict(prev_meta, observation="last_known", reason="unobserved")
        elif cur_meta.get("status") != "ok":
            last_known_layers[name] = dict(prev_meta, observation="last_known", reason="unknown")
    merged = dict(curr)
    merged["capabilities"] = {k: dict(v, observation="current") for k, v in (curr.get("capabilities") or {}).items()}
    merged["last_known_capabilities"] = dict(sorted(last_known.items()))
    merged["last_known_layers"] = last_known_layers
    return merged


def _print_human(snap_path: Path, delta: dict[str, Any]) -> None:
    n_unknown = sum(len(v) for v in delta["unknown"].values())
    n_unobserved = sum(len(v) for v in delta["unobserved"].values())
    unknown_layers = [n for n, r in delta["layers"].items() if r["outcome"] == "unknown"]
    unobserved_layers = [n for n, r in delta["layers"].items() if r["outcome"] == "unobserved"]
    head = (
        f"snapshot ({snap_path}): total={delta['total']} new={len(delta['new'])} "
        f"orphaned={len(delta['orphaned'])} unchanged={delta['unchanged_count']}"
    )
    if unknown_layers or unobserved_layers or n_unobserved:
        head += f" unknown_layers={len(unknown_layers)} last_known={n_unknown + n_unobserved}"
        if unobserved_layers:
            head += f" unobserved_layers={len(unobserved_layers)}"
    print(head)
    for item in delta["new"]:
        print(f"  + NEW      {item}")
    for item in delta["orphaned"]:
        print(f"  - ORPHANED {item}")
    for name, row in sorted(delta["layers"].items()):
        if row["outcome"] == "observed" and row.get("count") == 0:
            print(f"  = EMPTY      layer {name} (probed ok, count=0)")
    for name in unknown_layers:
        row = delta["layers"][name]
        kept = row.get("last_known", [])
        rc = row.get("returncode")
        why = row["status"] + (f" rc={rc}" if rc is not None else "")
        print(f"  ? UNKNOWN    layer {name} ({why}: {row.get('error')}) last-known={len(kept)}")
        for item in kept:
            print(f"      LAST-KNOWN {item}")
    for name, kept in sorted(delta["unobserved"].items()):
        row = delta["layers"].get(name) or {}
        why = "outside requested scope" if row.get("outcome") == "observed" else "not requested this refresh"
        suffix = ""
        if not kept and row.get("last_known_status"):
            cnt = row.get("last_known_count")
            cnt_txt = f", count={cnt}" if cnt is not None else ""
            suffix = f" (last-known {row['last_known_status']}{cnt_txt})"
        print(f"  . UNOBSERVED layer {name} ({why}) last-known={len(kept)}{suffix}")
        for item in kept:
            print(f"      LAST-KNOWN {item}")


def cmd_snapshot(
    tools: list[Tool],
    snapshot_file: str,
    write: bool,
    as_json: bool,
    layer_specs: list[str] | None = None,
    tool_scope: list[str] | None = None,
    timeout: float = PROBE_TIMEOUT,
) -> int:
    """Exit 1 when any requested layer probe failed or timed out (its capabilities are unknown)."""
    extra_layers: dict[str, list[str]] = {}
    for spec in layer_specs or []:
        if "=" not in spec:
            print(f"deps snapshot: --layer expects NAME=CMD, got {spec!r}", file=sys.stderr)
            return 2
        lname, lcmd = spec.split("=", 1)
        lname = lname.strip()
        if not lname or lname in RESERVED_LAYERS:
            print(f"deps snapshot: --layer name {lname!r} is reserved or empty", file=sys.stderr)
            return 2
        extra_layers[lname] = shlex.split(lcmd.strip())

    snap_path = Path(os.path.expanduser(snapshot_file))
    prev: dict[str, Any] | None = None
    if snap_path.is_file():
        try:
            prev = json.loads(snap_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"deps snapshot: cannot read prior snapshot {snap_path}: {exc}", file=sys.stderr)
            return 2

    curr = probe_capabilities(tools, extra_layers=extra_layers, tool_scope=tool_scope, timeout=timeout)
    delta = diff_snapshots(prev, curr)
    stored = merge_snapshots(prev, curr)

    if write:
        snap_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = snap_path.with_name(f"{snap_path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(stored, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, snap_path)

    if as_json:
        print(json.dumps({"snapshot_path": str(snap_path), "written": write, "diff": delta, "snapshot": stored}, indent=2))
    else:
        _print_human(snap_path, delta)
    return 1 if any(r["outcome"] == "unknown" for r in delta["layers"].values()) else 0


def cmd_check(tools: list[Tool], strict: bool) -> int:
    missing_req = 0
    missing_opt = 0
    for t in tools:
        path = find_bin(t.check)
        if path:
            print(f"OK       {t.name:<12} {t.level:<9} {t.used_by:<32} {path}")
            continue
        if t.level == "required":
            missing_req += 1
        else:
            missing_opt += 1
        rec = pick_recipe(t)
        hint = f"manual: {rec[1]}" if rec and rec[0] == "url" else (rec[1] if rec else "no recipe")
        print(f"MISSING  {t.name:<12} {t.level:<9} {t.used_by:<32} {hint}")
    print(
        f"summary: {len(tools) - missing_req - missing_opt}/{len(tools)} installed"
        f" ({missing_req} required missing, {missing_opt} optional missing)"
    )
    if missing_req or (strict and missing_opt):
        return 1
    return 0


def cmd_install(tools: list[Tool], dry_run: bool) -> int:
    failures = 0
    for t in tools:
        existing = find_bin(t.check)
        if existing:
            print(f"OK       {t.name:<12} already installed at {existing}")
            continue
        rec = pick_recipe(t)
        if not rec or rec[0] == "url":
            url = rec[1] if rec else "no recipe"
            print(f"MANUAL   {t.name:<12} no supported package manager found; install from {url}", file=sys.stderr)
            failures += 1
            continue
        mgr, cmd = rec
        if dry_run:
            print(f"DRY-RUN  {t.name:<12} [{mgr}] {cmd}")
            continue
        print(f"INSTALL  {t.name:<12} [{mgr}] {cmd}")
        rc = subprocess.run(shlex.split(cmd)).returncode
        if rc != 0:
            print(f"FAILED   {t.name:<12} command exited {rc}", file=sys.stderr)
            failures += 1
            continue
        verified = find_bin(t.check)
        if not verified:
            print(
                f"FAILED   {t.name:<12} command succeeded but `{t.check}` not found on PATH or ~/.local/bin",
                file=sys.stderr,
            )
            failures += 1
            continue
        print(f"OK       {t.name:<12} verified at {verified}")
    return 1 if failures else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Check, snapshot, or install external host CLI tools from tools.tsv.")
    ap.add_argument("--manifest", default=MANIFEST, help="path to tools.tsv manifest")
    sub = ap.add_subparsers(dest="action", required=True)

    p_chk = sub.add_parser("check", help="check which tools in tools.tsv are installed")
    p_chk.add_argument("--strict", action="store_true", help="exit 1 if any optional tool is missing too")
    p_chk.add_argument("tools", nargs="*", help="optional subset of tool names")

    p_ins = sub.add_parser("install", help="install missing tools via the first available package manager")
    p_ins.add_argument("--dry-run", action="store_true", help="print commands without executing")
    p_ins.add_argument("tools", nargs="*", help="optional subset of tool names (default: all missing)")

    p_snap = sub.add_parser("snapshot", help="capture live capabilities and diff new vs orphaned against prior snapshot")
    p_snap.add_argument("--file", default=DEFAULT_SNAPSHOT_PATH, help="snapshot JSON path")
    p_snap.add_argument("--write", action="store_true", help="persist updated snapshot to --file")
    p_snap.add_argument("--layer", action="append", default=[], help="extra layer probe NAME=CMD (repeatable)")
    p_snap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON output")
    p_snap.add_argument("--timeout", type=float, default=PROBE_TIMEOUT, help="per-layer probe timeout in seconds")
    p_snap.add_argument("tools", nargs="*", help="optional subset of tool names")

    args = ap.parse_args(argv)
    all_tools = load(args.manifest)
    picked = select(all_tools, args.tools)
    if args.action == "check":
        return cmd_check(picked, args.strict)
    if args.action == "install":
        return cmd_install(picked, args.dry_run)
    return cmd_snapshot(picked, args.file, args.write, args.as_json, args.layer, args.tools or None, args.timeout)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
