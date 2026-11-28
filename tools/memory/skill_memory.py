#!/usr/bin/env python3
"""Derive compact Skill Improvement Memory (arXiv:2611.18856 pattern) from evals, git history, and retros.

Groups past skill-edit attempts by failure class / skill with pre-registered predictions,
observed flips, misses, regressions, gauge-model provenance, and stale-gauge prune flags.
Never copies raw model answers or raw transcript quotes.

Usage:
    python3 tools/memory/skill_memory.py [--json] [--skill NAME] [--retros DIR | --no-retros]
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

REPO_ROOT = Path(__file__).resolve().parents[2]
def _default_retros() -> Path:
    env = os.environ.get("RETRO_REPORT_DIR")
    if env:
        return Path(os.path.expanduser(env))
    work = Path.home() / "Work" / "retrospectives"
    return work if work.is_dir() else Path.home() / "retrospectives"


DEFAULT_RETROS = _default_retros()


def _load_cases(evals_dir: Path) -> dict[str, dict]:
    cases = {}
    for p in sorted((evals_dir / "cases").glob("*.md")):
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


def _parse_retro_classes(retros_dir: Path | None, max_files: int = 10) -> list[dict]:
    """Extract only structured class/strike headers from recent dated retro reports (no raw log quotes)."""
    if not retros_dir or not retros_dir.is_dir():
        return []
    dated = sorted(
        [p for p in retros_dir.glob("20*.md") if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.md", p.name)],
        reverse=True,
    )[:max_files]
    out = []
    seen = set()
    for p in dated:
        txt = p.read_text("utf-8", "replace")
        # Extract markdown table rows under Skills health strike table or Classes table.
        for line in txt.splitlines():
            s = line.strip()
            if not s.startswith("|") or s.startswith("|---") or s.startswith("| ---"):
                continue
            cols = [c.strip() for c in s.strip("|").split("|")]
            if len(cols) >= 4 and re.fullmatch(r"[A-Z]\d+-\d+|S[123]|FC-\d+", cols[0]):
                key = (p.stem, cols[0])
                if key in seen:
                    continue
                seen.add(key)
                out.append({
                    "report_date": p.stem,
                    "id": cols[0],
                    "severity": cols[1] if len(cols) > 1 else "",
                    "summary": cols[2][:140] if len(cols) > 2 else "",
                    "status": cols[-1][:60],
                })
            elif len(cols) >= 3 and re.search(r"\bstrike\s*[12]\b", cols[1], re.I):
                key = (p.stem, cols[0][:60])
                if key in seen:
                    continue
                seen.add(key)
                out.append({
                    "report_date": p.stem,
                    "id": "strike",
                    "severity": cols[1][:24],
                    "summary": cols[0][:140],
                    "status": cols[-1][:60],
                })
    return out[:25]


def derive_skill_memory(repo_root: Path = REPO_ROOT, retros_dir: Path | None = None,
                        skill_filter: str | None = None) -> dict:
    evals_dir = repo_root / "evals"
    cases = _load_cases(evals_dir)
    gauge = _current_gauge(evals_dir)
    commits = _git_skill_commits(repo_root)

    # Group replay runs by failure class (explicit root_cause if tagged, else skill).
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
        # Collapse consecutive identical (skill, skill_sha, model, passed, failed) noise? Keep last 8 distinct edits.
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

    return {
        "schema_version": 1,
        "current_gauge": gauge,
        "group_count": len(groups),
        "groups": groups,
        "recent_retro_classes": _parse_retro_classes(retros_dir),
    }


def render_text(data: dict) -> str:
    lines = [
        "# Derived Skill Improvement Memory (Optimizer-Facing)",
        f"Current gauge: {data['current_gauge'] or 'unknown'} | Groups: {data['group_count']}",
        "",
    ]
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
    if data["recent_retro_classes"]:
        lines.append("## Recent Retrospective Strike & Failure Classes")
        for rc in data["recent_retro_classes"][:10]:
            lines.append(f"  - [{rc['report_date']}] {rc['id']} ({rc['severity']}): {rc['summary']} [{rc['status']}]")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Derive compact Skill Improvement Memory from evals, git, and retros.")
    ap.add_argument("--json", action="store_true", help="output compact JSON")
    ap.add_argument("--skill", help="filter to one skill name")
    ap.add_argument("--retros", help=f"retrospectives dir (default: {DEFAULT_RETROS} if present)")
    ap.add_argument("--no-retros", action="store_true", help="skip reading retrospective reports")
    a = ap.parse_args(argv)
    retros_dir = None if a.no_retros else (Path(a.retros) if a.retros else (DEFAULT_RETROS if DEFAULT_RETROS.is_dir() else None))
    data = derive_skill_memory(REPO_ROOT, retros_dir=retros_dir, skill_filter=a.skill)
    print(json.dumps(data, ensure_ascii=False, indent=2) if a.json else render_text(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
