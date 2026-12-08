#!/usr/bin/env python3
"""Derive compact Skill Improvement Memory from structured JSONL telemetry (Seeds 2 & 5).

JSONL-native (zero markdown-table scraping — Rex raw-stream principle):
  - Ingests `evals/results/*.jsonl`
  - Ingests runtime policy telemetry (`$SKILLS_POLICY_LOG` or `~/.local/state/skills-policy/events.jsonl`)
  - Ingests structured retrospective JSONL digests (`*.jsonl` under `$RETRO_REPORT_DIR` or
    `retro_report_dir` in `~/.config/skills/policy.json` — zero hardcoded personal paths)
  - Reads structured `vehicle-ceiling` records (`{id, model, date, repro, reopen_on_model_upgrade}`)
    and emits `RETEST CEILING` alerts whenever `evals/GAUGE` or configured `production_models`
    upgrade beyond the recorded model.
  - Never copies raw model answers or raw transcript quotes.

Usage:
    python3 tools/memory/skill_memory.py [--json] [--skill NAME] [--retros DIR | --no-retros] [--policy-log FILE]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_policy_config() -> dict[str, Any]:
    path = Path(os.path.expanduser(os.environ.get("SKILLS_POLICY_CONFIG") or "~/.config/skills/policy.json"))
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def resolve_retros_dir(explicit: str | None = None) -> Path | None:
    """Resolve retrospective dir strictly from --retros, RETRO_REPORT_DIR, or policy.json (never hardcoded)."""
    if explicit:
        p = Path(os.path.expanduser(explicit))
        return p if p.is_dir() else None
    env = os.environ.get("RETRO_REPORT_DIR")
    if env:
        p = Path(os.path.expanduser(env))
        return p if p.is_dir() else None
    cfg_dir = str(_load_policy_config().get("retro_report_dir") or "").strip()
    if cfg_dir:
        p = Path(os.path.expanduser(cfg_dir))
        return p if p.is_dir() else None
    return None


def resolve_policy_log(explicit: str | None = None) -> Path | None:
    raw = explicit or os.environ.get("SKILLS_POLICY_LOG") or "~/.local/state/skills-policy/events.jsonl"
    p = Path(os.path.expanduser(raw))
    return p if p.is_file() else None


def _load_cases(evals_dir: Path) -> dict[str, dict]:
    cases: dict[str, dict] = {}
    cases_dir = evals_dir / "cases"
    if not cases_dir.is_dir():
        return cases
    for p in sorted(cases_dir.glob("*.md")):
        txt = p.read_text("utf-8", "replace")
        head = txt.split("\n---\n", 1)[0]
        meta = {}
        for line in head.splitlines()[1:]:
            if ": " in line:
                k, v = line.split(": ", 1)
                meta[k.strip()] = v.strip()
        cid = meta.get("id")
        if cid:
            cases[cid] = {
                "id": cid,
                "skill": meta.get("skill", ""),
                "kind": meta.get("kind", ""),
                "set": meta.get("set", ""),
                "retired": meta.get("discriminating", "").startswith("retired"),
            }
    return cases


def _current_gauge(evals_dir: Path) -> str:
    g = evals_dir / "GAUGE"
    return g.read_text("utf-8").split()[0] if g.is_file() else ""


def _git_skill_commits(repo_root: Path, limit: int = 80) -> dict[str, list[dict]]:
    if not (repo_root / ".git").exists():
        return {}
    p = subprocess.run(
        ["git", "-C", str(repo_root), "log", f"-n{limit}", "--name-only",
         "--pretty=format:@@@%h|%cs|%s", "--", "own/*/SKILL.md"],
        capture_output=True, text=True,
    )
    if p.returncode != 0:
        return {}
    by_skill: dict[str, list[dict]] = {}
    cur = None
    for line in p.stdout.splitlines():
        if line.startswith("@@@"):
            parts = line[3:].split("|", 2)
            cur = {"sha": parts[0], "date": parts[1], "subject": parts[2]} if len(parts) == 3 else None
        elif cur and (m := re.fullmatch(r"own/([^/]+)/SKILL\.md", line.strip())):
            sk = m.group(1)
            lst = by_skill.setdefault(sk, [])
            if len(lst) < 6 and not any(c["sha"] == cur["sha"] for c in lst):
                lst.append(cur)
    return by_skill


def _ingest_retro_jsonl(retros_dir: Path | None, max_files: int = 20) -> tuple[list[dict], list[dict]]:
    """Ingest structured JSONL retrospective digests and vehicle-ceiling records (zero markdown scraping)."""
    if not retros_dir or not retros_dir.is_dir():
        return [], []
    files = sorted(retros_dir.glob("*.jsonl"), reverse=True)[:max_files]
    classes: list[dict] = []
    ceilings: list[dict] = []
    seen_cls: set[tuple[str, str]] = set()
    seen_ceil: set[str] = set()
    for p in files:
        try:
            lines = p.read_text("utf-8", "replace").splitlines()
        except OSError:
            continue
        for raw in lines:
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(row, dict):
                continue
            kind = str(row.get("kind") or row.get("type") or "").lower()
            sub_reason = str(row.get("sub_reason") or row.get("sub-reason") or "").lower()
            if kind == "vehicle-ceiling" or sub_reason == "vehicle-ceiling":
                cid = str(row.get("id") or f"{p.stem}:{len(ceilings) + 1}")
                if cid not in seen_ceil:
                    seen_ceil.add(cid)
                    ceilings.append({
                        "id": cid,
                        "model": str(row.get("model") or ""),
                        "date": str(row.get("date") or p.stem),
                        "repro": str(row.get("repro") or "")[:160],
                        "reopen_on_model_upgrade": bool(row.get("reopen_on_model_upgrade", True)),
                        "source": p.name,
                    })
                continue
            if kind in ("failure_class", "strike", "retro_class") or ("severity" in row and "summary" in row):
                rid = str(row.get("id") or kind or "class")
                rdate = str(row.get("report_date") or row.get("date") or p.stem)
                key = (rdate, rid)
                if key not in seen_cls:
                    seen_cls.add(key)
                    classes.append({
                        "report_date": rdate,
                        "id": rid,
                        "severity": str(row.get("severity") or "")[:24],
                        "summary": str(row.get("summary") or "")[:140],
                        "status": str(row.get("status") or "")[:60],
                    })
    return classes[:25], ceilings


def _ingest_policy_events(policy_log: Path | None) -> dict[str, Any]:
    """Summarize runtime policy_engine JSONL telemetry (block/would_block/diagnose/unchecked counts)."""
    summary = {"events": 0, "block": 0, "would_block": 0, "diagnose_cues": 0, "unchecked": 0, "by_rule": {}}
    if not policy_log or not policy_log.is_file():
        return summary
    try:
        lines = policy_log.read_text("utf-8", "replace").splitlines()[-2000:]
    except OSError:
        return summary
    for raw in lines:
        if not raw.strip():
            continue
        try:
            ev = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        summary["events"] += 1
        d = ev.get("decision")
        if d == "block":
            summary["block"] += 1
        elif d == "would_block":
            summary["would_block"] += 1
        elif d == "diagnose_cue":
            summary["diagnose_cues"] += 1
        elif d == "unchecked":
            summary["unchecked"] += 1
        rule = ev.get("rule")
        if rule:
            summary["by_rule"][str(rule)] = summary["by_rule"].get(str(rule), 0) + 1
    return summary


def _load_repo_ceilings(repo_root: Path) -> list[dict]:
    """Load optional repo-local vehicle-ceiling JSONL records from evals/ceilings.jsonl."""
    path = repo_root / "evals" / "ceilings.jsonl"
    if not path.is_file():
        return []
    out: list[dict] = []
    for idx, raw in enumerate(path.read_text("utf-8", "replace").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("model"):
            out.append({
                "id": str(row.get("id") or f"ceiling-{idx}"),
                "model": str(row.get("model") or ""),
                "date": str(row.get("date") or ""),
                "repro": str(row.get("repro") or "")[:160],
                "reopen_on_model_upgrade": bool(row.get("reopen_on_model_upgrade", True)),
                "source": "evals/ceilings.jsonl",
            })
    return out


def compute_ceiling_retests(
    ceilings: list[dict],
    current_gauge: str,
    production_models: list[str] | None = None,
) -> list[dict]:
    """Emit RETEST CEILING alerts whenever current_gauge or production_models differ from a ceiling's recorded model."""
    active_models = [m.strip() for m in ([current_gauge] + list(production_models or [])) if isinstance(m, str) and m.strip()]
    alerts: list[dict] = []
    if not active_models:
        return alerts
    for rec in ceilings:
        if not rec.get("reopen_on_model_upgrade", True):
            continue
        recorded = str(rec.get("model") or "").strip()
        if not recorded:
            continue
        if recorded not in active_models:
            alerts.append({
                "alert": "RETEST CEILING",
                "id": rec["id"],
                "recorded_model": recorded,
                "current_models": active_models,
                "date": rec.get("date", ""),
                "repro": rec.get("repro", ""),
                "message": (
                    f"RETEST CEILING [{rec['id']}]: recorded on {recorded}; "
                    f"current model(s) {', '.join(active_models)} upgraded — re-run repro: {rec.get('repro', '(see record)')}"
                ),
            })
    return alerts


def derive_skill_memory(
    repo_root: Path = REPO_ROOT,
    retros_dir: Path | None = None,
    skill_filter: str | None = None,
    policy_log: Path | None = None,
    production_models: list[str] | None = None,
) -> dict:
    evals_dir = repo_root / "evals"
    cases = _load_cases(evals_dir)
    gauge = _current_gauge(evals_dir)
    commits = _git_skill_commits(repo_root)

    attempts_by_group: dict[str, dict[tuple[str, str, str, str], dict]] = {}
    prev_by_case: dict[str, str] = {}

    for rf in sorted(glob.glob(str(evals_dir / "results" / "*.jsonl"))):
        fname = os.path.basename(rf)
        ts = fname[:16] if len(fname) >= 16 else fname
        try:
            lines = Path(rf).read_text("utf-8", "replace").splitlines()
        except OSError:
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("zero_skill") is True or r.get("skill_sha") == "zero-skill":
                continue
            cid = r.get("case") or ""
            verdict = r.get("verdict") or ""
            if not cid or verdict not in ("PASS", "FAIL"):
                continue
            cmeta = cases.get(cid) or {}
            if cmeta.get("retired"):
                continue
            sk = r.get("skill") or cmeta.get("skill") or "unknown"
            if skill_filter and sk != skill_filter:
                continue
            group = (r.get("root_cause") or "").strip() or sk
            model = r.get("model") or ""
            sha = r.get("skill_sha") or ""
            key = (ts, sk, sha, model)
            att = attempts_by_group.setdefault(group, {}).setdefault(key, {
                "run_ts": ts,
                "skill": sk,
                "skill_sha": sha,
                "model": model,
                "passed": 0,
                "failed": 0,
                "failing_cases": [],
                "predicted_flips": [],
                "observed_flips": [],
                "predicted_misses": [],
                "regressions": [],
            })
            if verdict == "PASS":
                att["passed"] += 1
            else:
                att["failed"] += 1
                if cid not in att["failing_cases"]:
                    att["failing_cases"].append(cid)

            prev = r.get("prev_verdict") or prev_by_case.get(cid)
            if r.get("predicted_flip"):
                if cid not in att["predicted_flips"]:
                    att["predicted_flips"].append(cid)
                if verdict != "PASS" and cid not in att["predicted_misses"]:
                    att["predicted_misses"].append(cid)
            if r.get("observed_flip") or (prev == "FAIL" and verdict == "PASS"):
                if cid not in att["observed_flips"]:
                    att["observed_flips"].append(cid)
            if r.get("regression") or (prev == "PASS" and verdict == "FAIL"):
                if cid not in att["regressions"]:
                    att["regressions"].append(cid)
            prev_by_case[cid] = verdict

    groups = []
    for gname in sorted(attempts_by_group):
        atts = sorted(attempts_by_group[gname].values(), key=lambda a: a["run_ts"])
        recent = atts[-8:]
        latest = recent[-1]
        models_seen = sorted({a["model"] for a in atts if a["model"]})
        skills_in_group = sorted({a["skill"] for a in atts})
        stale_gauge = bool(gauge and latest["model"] and latest["model"] != gauge)
        recent_commits = [c for sk in skills_in_group for c in commits.get(sk, [])][:5]
        groups.append({
            "failure_class": gname,
            "skills": skills_in_group,
            "attempt_count": len(atts),
            "latest_verdict": f"{latest['passed']}/{latest['passed'] + latest['failed']} PASS",
            "latest_model": latest["model"],
            "models_seen": models_seen,
            "stale_gauge_check": (
                f"Latest completed replay used {latest['model']} != current gauge {gauge}; re-verify on {gauge}."
                if stale_gauge else None
            ),
            "recent_commits": recent_commits,
            "attempts": recent,
        })

    retro_classes, retro_ceilings = _ingest_retro_jsonl(retros_dir)
    all_ceilings = _load_repo_ceilings(repo_root) + retro_ceilings
    cfg_models = production_models if production_models is not None else list(_load_policy_config().get("production_models") or [])
    retest_alerts = compute_ceiling_retests(all_ceilings, gauge, cfg_models)
    runtime_telemetry = _ingest_policy_events(policy_log)

    return {
        "schema_version": 2,
        "current_gauge": gauge,
        "production_models": cfg_models,
        "group_count": len(groups),
        "groups": groups,
        "recent_retro_classes": retro_classes,
        "runtime_telemetry": runtime_telemetry,
        "vehicle_ceilings": all_ceilings,
        "retest_ceiling_alerts": retest_alerts,
    }


def render_text(data: dict) -> str:
    lines = [
        "# Derived Skill Improvement Memory (JSONL-Native)",
        f"Current gauge: {data['current_gauge'] or 'unknown'} | Groups: {data['group_count']}",
        "",
    ]
    if data.get("retest_ceiling_alerts"):
        lines.append("## RETEST CEILING Alerts")
        for al in data["retest_ceiling_alerts"]:
            lines.append(f"  - {al['message']}")
        lines.append("")

    for g in data["groups"]:
        lines.append(
            f"## {g['failure_class']} ({g['latest_verdict']}, {g['attempt_count']} runs, "
            f"latest_model={g['latest_model']})"
        )
        if g["stale_gauge_check"]:
            lines.append(f"  GAUGE PRUNE CHECK: {g['stale_gauge_check']}")
        if g["recent_commits"]:
            cs = "; ".join(f"{c['sha']} {c['date']} {c['subject']}" for c in g["recent_commits"][:3])
            lines.append(f"  commits: {cs}")
        for a in g["attempts"][-4:]:
            bits = [f"{a['run_ts']} sha={a['skill_sha']} {a['passed']}/{a['passed'] + a['failed']} ({a['model']})"]
            if a["predicted_flips"]:
                bits.append(f"pred={','.join(a['predicted_flips'])}")
            if a["observed_flips"]:
                bits.append(f"flipped={','.join(a['observed_flips'])}")
            if a["predicted_misses"]:
                bits.append(f"missed={','.join(a['predicted_misses'])}")
            if a["regressions"]:
                bits.append(f"REGRESSED={','.join(a['regressions'])}")
            if a["failing_cases"]:
                bits.append(f"fail={','.join(a['failing_cases'])}")
            lines.append("  - " + " | ".join(bits))
        lines.append("")

    rt = data.get("runtime_telemetry") or {}
    if rt.get("events"):
        lines.append(
            f"## Runtime Policy Telemetry: events={rt['events']} block={rt['block']} "
            f"would_block={rt['would_block']} diagnose={rt['diagnose_cues']} unchecked={rt['unchecked']}"
        )
        lines.append("")

    if data["recent_retro_classes"]:
        lines.append("## Recent Retrospective Strike & Failure Classes (JSONL)")
        for rc in data["recent_retro_classes"][:10]:
            lines.append(f"  - [{rc['report_date']}] {rc['id']} ({rc['severity']}): {rc['summary']} [{rc['status']}]")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Derive compact JSONL-native Skill Improvement Memory.")
    ap.add_argument("--json", action="store_true", help="output compact JSON")
    ap.add_argument("--skill", help="filter to one skill name")
    ap.add_argument("--retros", help="retrospectives JSONL dir (defaults to RETRO_REPORT_DIR or policy.json)")
    ap.add_argument("--no-retros", action="store_true", help="skip reading retrospective JSONL files")
    ap.add_argument("--policy-log", help="runtime policy events.jsonl path")
    a = ap.parse_args(argv)
    retros_dir = None if a.no_retros else resolve_retros_dir(a.retros)
    policy_log = resolve_policy_log(a.policy_log)
    data = derive_skill_memory(REPO_ROOT, retros_dir=retros_dir, skill_filter=a.skill, policy_log=policy_log)
    print(json.dumps(data, ensure_ascii=False, indent=2) if a.json else render_text(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
