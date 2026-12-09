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
  - Derives a live `corpus_review` cue (`CORPUS REVIEW DUE`) when >= 2 documented failure-class /
    strike / obligation-scatter records (or still-failing cross-skill eval root causes) spanning
    >= 2 distinct skills accumulate after the latest verified `corpus_review` ledger record. Size
    caps play no part; skill-wording commits and a single isolated miss never fire it.
  - `--record-review` appends that `corpus_review` record (`reviewed_through`, scope, replay
    evidence) only when every supplied replay row is PASS; any FAIL/ERROR or empty replay refuses
    and the review stays unresolved.
  - Never copies raw model answers or raw transcript quotes.

Usage:
    python3 tools/memory/skill_memory.py [--json] [--skill NAME] [--retros DIR | --no-retros] [--policy-log FILE]
    python3 tools/memory/skill_memory.py --record-review --review-rev REV --review-scope SCOPE \
        --replay-jsonl evals/results/<run>.jsonl [--replay-jsonl ...] [--retros DIR]
    (the record is appended to <retros>/corpus-review.jsonl, which later runs read back)
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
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


CORPUS_FAILURE_KINDS = ("failure_class", "strike", "retro_class", "obligation_scatter",
                        "obligation-scatter", "scattered_obligation", "scattered-obligation")
CORPUS_REVIEW_KIND = "corpus_review"
CORPUS_LEDGER_NAME = "corpus-review.jsonl"
CORPUS_MIN_RECORDS = 2
CORPUS_MIN_SKILLS = 2


def _ts_key(value: str) -> str:
    """Digits-only sortable key for ISO dates/timestamps and eval run prefixes ('' when undated)."""
    digits = re.sub(r"\D", "", value or "")
    return digits if len(digits) >= 8 else ""


def _parse_run_ts(fname: str) -> str:
    """Preserve full timestamp prefix (including seconds) from an eval result filename."""
    m = re.match(r"^(\d{4}-?\d{2}-?\d{2}T\d{2}:?\d{2}:?\d{2}Z?)", fname)
    if m:
        return m.group(1)
    m2 = re.match(r"^(\d{4}-?\d{2}-?\d{2})", fname)
    if m2:
        return m2.group(1)
    return fname[:16] if len(fname) >= 16 else fname


def _strictly_after(value: str, cutoff: str) -> bool:
    """True when `value` is strictly newer than `cutoff` at full available precision."""
    a, b = _ts_key(value), _ts_key(cutoff)
    if not a or not b:
        return True
    # Pad shorter date-only keys conservatively? Only compare full timestamps when both have time;
    # if both are full (>=14 digits), compare exact seconds.
    if len(a) >= 14 and len(b) >= 14:
        return a[:14] > b[:14]
    n = min(len(a), len(b))
    return a[:n] > b[:n]


def _on_or_before(value: str, cutoff: str) -> bool:
    """True when `value` is dated on or before `cutoff` (full second precision when available)."""
    a, b = _ts_key(value), _ts_key(cutoff)
    if not a or not b:
        return False
    if len(a) >= 14 and len(b) >= 14:
        return a[:14] <= b[:14]
    n = min(len(a), len(b))
    return a[:n] <= b[:n]


def _row_skills(row: dict) -> list[str]:
    out: list[str] = []
    for key in ("skill", "skills", "hosts"):
        val = row.get(key)
        items = val if isinstance(val, list) else [val] if isinstance(val, str) else []
        for it in items:
            name = str(it or "").strip()
            if name and name not in out:
                out.append(name)
    return out


def _read_retro_rows(retros_dir: Path | None) -> list[tuple[Path, int, dict]]:
    if not retros_dir or not retros_dir.is_dir():
        return []
    rows: list[tuple[Path, int, dict]] = []
    for p in sorted(retros_dir.glob("*.jsonl")):
        try:
            lines = p.read_text("utf-8", "replace").splitlines()
        except OSError:
            continue
        for lineno, raw in enumerate(lines, 1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                continue
            if isinstance(row, dict):
                rows.append((p, lineno, row))
    return rows


def _corpus_reviews(rows: list[tuple[Path, int, dict]]) -> list[dict]:
    reviews = [r for _, _, r in rows if str(r.get("kind") or "").lower() == CORPUS_REVIEW_KIND
               and r.get("reviewed_through") and _ts_key(str(r.get("reviewed_at") or ""))]
    return sorted(reviews, key=lambda r: _ts_key(str(r["reviewed_at"])))


def _latest_corpus_review(rows: list[tuple[Path, int, dict]]) -> dict | None:
    reviews = _corpus_reviews(rows)
    return reviews[-1] if reviews else None


def _corpus_failure_records(rows: list[tuple[Path, int, dict]]) -> list[dict]:
    """Documented cross-skill evidence rows from the retrospective JSONL ledger.

    Requires skill attribution so unattributed rows never inflate counts; deduplicates by explicit
    (date, id) when an id is provided, or by occurrence (file:line) when no id is present.
    """
    out: list[dict] = []
    seen_ids: set[tuple[str, str]] = set()
    for p, lineno, row in rows:
        kind = str(row.get("kind") or row.get("type") or "").lower()
        if kind not in CORPUS_FAILURE_KINDS:
            continue
        skills = _row_skills(row)
        if not skills:
            continue
        raw_id = str(row.get("id") or "").strip()
        rdate = str(row.get("report_date") or row.get("date") or p.stem)
        if raw_id:
            if (rdate, raw_id) in seen_ids:
                continue
            seen_ids.add((rdate, raw_id))
            rid = raw_id
            rkey = f"retro:{p.name}:{rdate}:{rid}"
        else:
            rid = f"{kind}@{p.name}:{lineno}"
            rkey = f"retro:{p.name}:{lineno}:{kind}"
        out.append({
            "record_key": rkey,
            "source": "retro",
            "kind": kind,
            "id": rid,
            "date": rdate,
            "skills": skills,
        })
    return out


def _eval_cross_skill_records(
    latest_cases: dict[tuple[str, str], dict],
    installed: set[str],
    reviews: list[dict],
) -> list[dict]:
    """Current unresolved eval failures (not superseded by a later PASS) grouped by shared root_cause."""
    by_rc: dict[str, list[dict]] = {}
    for (_cid, sk), info in latest_cases.items():
        if info["verdict"] != "FAIL" or sk not in installed:
            continue
        rc = info.get("root_cause") or ""
        if not rc or rc == sk:
            continue
        by_rc.setdefault(rc, []).append(info)

    out: list[dict] = []
    for rc, items in sorted(by_rc.items()):
        skills = sorted({i["skill"] for i in items})
        if len(skills) < CORPUS_MIN_SKILLS:
            continue
        latest_ts = max((i["run_ts"] for i in items), key=_ts_key)
        rkey = f"eval:{rc}:{latest_ts}"
        # Covered only if a verified review explicitly resolved this exact eval record (or class+skills at/after latest_ts)
        is_covered = False
        for rev in reviews:
            res_keys = set(rev.get("resolved_records") or [])
            if rkey in res_keys:
                is_covered = True
                break
            if not res_keys:
                rev_at = str(rev.get("reviewed_at") or "")
                res_cls = set(rev.get("resolved_classes") or [])
                cov_sk = set(rev.get("covered_skills") or [])
                if rc in res_cls and (not cov_sk or set(skills).issubset(cov_sk)) and _on_or_before(latest_ts, rev_at):
                    is_covered = True
                    break
        if not is_covered:
            out.append({
                "record_key": rkey,
                "source": "eval",
                "kind": "eval_root_cause",
                "id": rc,
                "date": latest_ts,
                "skills": skills,
            })
    return out


def derive_corpus_review(
    retro_rows: list[tuple[Path, int, dict]],
    latest_cases: dict[tuple[str, str], dict],
    installed_skills: set[str],
    commits: dict[str, list[dict]],
) -> dict:
    """Live corpus-review cue: repeated documented cross-skill misses since the last verified review.

    Size caps and ratchets are not inputs. Skill-wording commits are reported but never trigger.
    Completion is bound to exact resolved record keys (or explicit scope+class on legacy reviews),
    so partial replays never clear unreviewed skills and same-day post-review misses stay visible.
    """
    reviews = _corpus_reviews(retro_rows)
    last = reviews[-1] if reviews else None
    reviewed_at = str(last.get("reviewed_at") or "") if last else ""

    resolved_keys: set[str] = set()
    legacy_resolved: list[tuple[set[str], set[str], str]] = []
    for rev in reviews:
        rk = set(rev.get("resolved_records") or [])
        if rk:
            resolved_keys.update(rk)
        else:
            legacy_resolved.append((
                {str(c) for c in (rev.get("resolved_classes") or [])},
                {str(s) for s in (rev.get("covered_skills") or [])},
                str(rev.get("reviewed_at") or ""),
            ))

    def covered(rec: dict) -> bool:
        if rec["record_key"] in resolved_keys:
            return True
        for res_cls, cov_sk, rev_at in legacy_resolved:
            if rec["id"] in res_cls and (not cov_sk or set(rec["skills"]).issubset(cov_sk)):
                if not _ts_key(rec["date"]) or not _strictly_after(rec["date"], rev_at):
                    return True
        return False

    records = [r for r in _corpus_failure_records(retro_rows) if not covered(r)]
    records += _eval_cross_skill_records(latest_cases, installed_skills, reviews)
    skills = sorted({s for r in records for s in r["skills"]})
    classes = sorted({r["id"] for r in records})
    due = len(records) >= CORPUS_MIN_RECORDS and len(skills) >= CORPUS_MIN_SKILLS
    churn = sum(
        1 for lst in commits.values() for c in lst
        if not (reviewed_at and _on_or_before(c.get("date", ""), reviewed_at))
    )
    if due:
        reason = (f"{len(records)} documented cross-skill failure/obligation records across "
                  f"{len(skills)} skills since last verified review")
    elif records:
        reason = (f"{len(records)} record(s) across {len(skills)} skill(s) since last verified review; "
                  f"needs >= {CORPUS_MIN_RECORDS} records spanning >= {CORPUS_MIN_SKILLS} skills")
    else:
        reason = "no documented cross-skill failures since last verified review"
    return {
        "review_due": due,
        "reason": reason,
        "triggering_skills": skills if due else [],
        "triggering_classes": classes if due else [],
        "pending_records": records,
        "reviewed_through": str(last.get("reviewed_through") or "") if last else "",
        "reviewed_at": reviewed_at,
        "review_scope": str(last.get("scope") or "") if last else "",
        "skill_wording_commits_since_review": churn,
    }


def _installed_skills(repo_root: Path) -> set[str]:
    return {p.parent.name for p in (repo_root / "own").glob("*/SKILL.md")}


def _parse_scope_tokens(scope: str) -> set[str]:
    return {t.strip() for t in re.split(r"[\s,;]+", scope or "") if t.strip()}


def _verify_git_rev(repo_root: Path, review_rev: str) -> tuple[bool, str]:
    """Verify review_rev resolves to a real git commit in repo_root."""
    rev = (review_rev or "").strip()
    if not rev or rev.startswith("-"):
        return False, f"invalid --review-rev {review_rev!r}"
    try:
        p = subprocess.run(
            ["git", "-C", str(repo_root), "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}"],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"git rev-parse failed for {rev!r}: {exc}"
    if p.returncode != 0 or not p.stdout.strip():
        return False, f"--review-rev {rev!r} does not resolve to a real commit in {repo_root}"
    return True, p.stdout.strip()


def _skill_shas_at_rev(repo_root: Path, rev: str) -> tuple[bool, dict[str, str], str]:
    """Return (ok, {skill_name: sha256[:12]}, err) for own/<skill>/SKILL.md at commit `rev` (fail-closed)."""
    try:
        p = subprocess.run(
            ["git", "-C", str(repo_root), "ls-tree", "-r", "--name-only", rev, "--", "own"],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, {}, f"git ls-tree own failed at {rev}: {exc}"
    if p.returncode != 0:
        return False, {}, f"git ls-tree own failed at {rev}: {p.stderr.strip() or p.returncode}"
    shas: dict[str, str] = {}
    for rel in p.stdout.splitlines():
        m = re.fullmatch(r"own/([^/]+)/SKILL\.md", rel.strip())
        if not m:
            continue
        try:
            blob = subprocess.run(
                ["git", "-C", str(repo_root), "show", f"{rev}:{rel}"],
                capture_output=True, timeout=5,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return False, {}, f"git show {rev}:{rel} failed: {exc}"
        if blob.returncode != 0:
            return False, {}, f"git show {rev}:{rel} failed: {blob.stderr.decode('utf-8', 'replace').strip()}"
        shas[m.group(1)] = hashlib.sha256(blob.stdout).hexdigest()[:12]
    return True, shas, ""


def _case_ids_at_rev(repo_root: Path, rev: str) -> tuple[bool, set[str], str]:
    """Return (ok, {case_id}, err) for evals/cases/*.md at commit `rev` (fail-closed)."""
    try:
        p = subprocess.run(
            ["git", "-C", str(repo_root), "ls-tree", "-r", "--name-only", rev, "--", "evals/cases"],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, set(), f"git ls-tree evals/cases failed at {rev}: {exc}"
    if p.returncode != 0:
        return False, set(), f"git ls-tree evals/cases failed at {rev}: {p.stderr.strip() or p.returncode}"
    ids: set[str] = set()
    for rel in p.stdout.splitlines():
        m = re.fullmatch(r"evals/cases/([^/]+)\.md", rel.strip())
        if m:
            ids.add(m.group(1))
    return True, ids, ""


def check_replay(
    paths: list[Path],
    *,
    expected_shas: dict[str, str] | None = None,
    valid_cases: set[str] | None = None,
) -> tuple[bool, list[dict], str, set[str]]:
    """-> (passed, evidence, problem, replayed_skills).

    Passed only when >= 1 completed row exists and every result row has exact verdict == 'PASS'
    plus explicit non-empty 'case' and 'skill' attribution. When `expected_shas` is provided
    (derived from `--review-rev`), every row must also prove its `skill_sha`, `router_sha`,
    and case existence against the checked revision.
    """
    evidence: list[dict] = []
    problems: list[str] = []
    replayed_skills: set[str] = set()
    expected_router_sha = (expected_shas or {}).get("principles", "")
    for path in paths:
        if not path.is_file():
            problems.append(f"{path}: replay file not found")
            continue
        counts: dict[str, int] = {}
        failing: list[str] = []
        file_skills: set[str] = set()
        file_cases: list[str] = []
        malformed = 0
        for lineno, raw in enumerate(path.read_text("utf-8", "replace").splitlines(), 1):
            if not raw.strip():
                continue
            try:
                row = json.loads(raw)
            except ValueError:
                problems.append(f"{path}:{lineno}: unparseable JSONL row")
                malformed += 1
                continue
            if not isinstance(row, dict):
                problems.append(f"{path}:{lineno}: non-object JSONL row")
                malformed += 1
                continue
            if "verdict" not in row:
                if str(row.get("kind") or row.get("type") or "").lower() == "meta":
                    continue
                problems.append(f"{path}:{lineno}: missing 'verdict' field")
                malformed += 1
                continue
            verdict = row.get("verdict")
            if not isinstance(verdict, str) or not verdict:
                vlabel = "EMPTY"
            else:
                vlabel = verdict
            if row.get("zero_skill") is True:
                problems.append(f"{path}:{lineno}: zero_skill row cannot certify a skill review")
                malformed += 1
            raw_case = row.get("case")
            raw_sk = row.get("skill")
            case_id = raw_case.strip() if isinstance(raw_case, str) else ""
            sk = raw_sk.strip() if isinstance(raw_sk, str) else ""
            if not case_id:
                problems.append(f"{path}:{lineno}: missing string 'case' identifier")
                malformed += 1
            elif valid_cases is not None and case_id not in valid_cases:
                problems.append(f"{path}:{lineno}: case {case_id!r} not found in evals/cases at checked rev")
                malformed += 1
            if not sk:
                problems.append(f"{path}:{lineno}: missing string 'skill' attribution")
                malformed += 1
            if expected_shas is not None and sk:
                row_rsha = str(row.get("router_sha") or "").strip()
                row_ssha = str(row.get("skill_sha") or "").strip()
                if sk == "principles":
                    if not expected_router_sha:
                        problems.append(f"{path}:{lineno}: skill 'principles' not present at checked rev")
                        malformed += 1
                    elif row_rsha != expected_router_sha:
                        problems.append(
                            f"{path}:{lineno}: router_sha {row_rsha or '(missing)'!r} != "
                            f"checked rev {expected_router_sha!r}"
                        )
                        malformed += 1
                else:
                    want_ssha = expected_shas.get(sk, "")
                    if not want_ssha:
                        problems.append(f"{path}:{lineno}: skill {sk!r} not present at checked rev")
                        malformed += 1
                    elif row_ssha != want_ssha:
                        problems.append(
                            f"{path}:{lineno}: skill_sha for {sk!r} is {row_ssha or '(missing)'!r} != "
                            f"checked rev {want_ssha!r}"
                        )
                        malformed += 1
                    if expected_router_sha and row_rsha != expected_router_sha:
                        problems.append(
                            f"{path}:{lineno}: router_sha {row_rsha or '(missing)'!r} != "
                            f"checked rev {expected_router_sha!r}"
                        )
                        malformed += 1
            counts[vlabel] = counts.get(vlabel, 0) + 1
            if vlabel != "PASS":
                failing.append(f"{case_id or '?' }={vlabel}")
            if sk:
                replayed_skills.add(sk)
                file_skills.add(sk)
            if case_id:
                file_cases.append(case_id)
        total = sum(counts.values())
        if not total and not malformed:
            problems.append(f"{path}: zero completed replay rows")
        if failing:
            problems.append(f"{path}: non-PASS rows {', '.join(failing[:8])}")
        evidence.append({
            "path": str(path),
            "rows": total,
            "pass": counts.get("PASS", 0),
            "skills": sorted(file_skills),
            "cases": sorted(set(file_cases)),
        })
    if not paths:
        problems.append("no --replay-jsonl supplied")
    return (not problems), evidence, "; ".join(problems), replayed_skills


def _select_covered_records(
    pending_records: list[dict], scope: str, replayed_skills: set[str]
) -> tuple[list[dict], list[str]]:
    """Return (covered_records, covered_skills) bound strictly to scope and attributed replayed skills."""
    tokens = _parse_scope_tokens(scope)
    wildcard = bool(tokens & {"*", "all"})
    covered: list[dict] = []
    for rec in pending_records:
        rec_skills = set(rec.get("skills") or [])
        in_scope = wildcard or (rec["id"] in tokens) or (bool(rec_skills) and rec_skills.issubset(tokens))
        if not in_scope:
            continue
        if not rec_skills or not rec_skills.issubset(replayed_skills):
            continue
        covered.append(rec)
    covered_skills = sorted({s for r in covered for s in r.get("skills") or []})
    return covered, covered_skills


def record_review(
    ledger: Path,
    review_rev: str,
    scope: str,
    replay_paths: list[Path],
    pending_records: list[dict],
    reviewed_at: str | None = None,
    *,
    repo_root: Path = REPO_ROOT,
) -> tuple[bool, str]:
    """Append a verified `corpus_review` record to `ledger` only on a real git rev and attributed clean replay."""
    rev_ok, rev_or_err = _verify_git_rev(repo_root, review_rev)
    if not rev_ok:
        return False, rev_or_err
    shas_ok, expected_shas, shas_err = _skill_shas_at_rev(repo_root, rev_or_err)
    if not shas_ok:
        return False, shas_err
    cases_ok, valid_cases, cases_err = _case_ids_at_rev(repo_root, rev_or_err)
    if not cases_ok:
        return False, cases_err
    ok, evidence, problem, replayed_skills = check_replay(
        replay_paths, expected_shas=expected_shas, valid_cases=valid_cases
    )
    if not ok:
        return False, problem
    installed = set(expected_shas)
    scope_tokens = _parse_scope_tokens(scope)
    pending_ids = {str(r.get("id") or "") for r in pending_records if r.get("id")}
    unknown_tokens = sorted(
        t for t in scope_tokens if t not in {"*", "all"} and t not in installed and t not in pending_ids
    )
    if unknown_tokens:
        return (
            False,
            f"unknown or uninstalled --review-scope token(s) at checked rev {review_rev}: {unknown_tokens}",
        )
    rewired_hosts = sorted(t for t in scope_tokens if t in installed)
    missing_hosts = [h for h in rewired_hosts if h not in replayed_skills]
    if missing_hosts:
        return (
            False,
            f"rewired host(s) in --review-scope missing replay evidence: {missing_hosts} "
            f"(replayed_skills={sorted(replayed_skills)})",
        )
    covered, covered_skills = _select_covered_records(pending_records, scope, replayed_skills)
    if pending_records and not covered:
        return (
            False,
            f"replay/scope ({scope!r}, replayed_skills={sorted(replayed_skills)}) does not cover any pending review records",
        )
    all_covered_skills = sorted(set(covered_skills) | set(rewired_hosts))
    rec = {
        "kind": CORPUS_REVIEW_KIND,
        "reviewed_through": review_rev,
        "reviewed_commit": rev_or_err,
        "reviewed_at": reviewed_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "scope": scope,
        "replay_evidence": evidence,
        "covered_skills": all_covered_skills,
        "resolved_classes": sorted({r["id"] for r in covered}),
        "resolved_records": sorted({r["record_key"] for r in covered}),
    }
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return True, f"recorded corpus_review reviewed_through={review_rev} ({rev_or_err[:12]}) in {ledger}"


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
    latest_cases: dict[tuple[str, str], dict] = {}

    for rf in sorted(glob.glob(str(evals_dir / "results" / "*.jsonl"))):
        fname = os.path.basename(rf)
        ts = _parse_run_ts(fname)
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
            rc_tag = (r.get("root_cause") or "").strip()
            latest_cases[(cid, sk)] = {"case": cid, "skill": sk, "verdict": verdict, "root_cause": rc_tag, "run_ts": ts}
            group = rc_tag or sk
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
    corpus_review = derive_corpus_review(
        _read_retro_rows(retros_dir), latest_cases, _installed_skills(repo_root), commits,
    )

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
        "corpus_review": corpus_review,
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

    cr = data.get("corpus_review") or {}
    if cr.get("review_due"):
        lines.append(f"## CORPUS REVIEW DUE: {cr['reason']}")
        lines.append(f"  skills: {', '.join(cr['triggering_skills'])}")
        lines.append(f"  classes: {', '.join(cr['triggering_classes'])}")
        lines.append(f"  last verified review: {cr['reviewed_through'] or 'none'} {cr['reviewed_at']}".rstrip())
        lines.append("  Next: run distill §2 corpus review, replay, then close with "
                     "`skill_memory.py --record-review --review-rev REV --review-scope SCOPE --replay-jsonl FILE`.")
        lines.append("")
    elif cr:
        lines.append(f"Corpus review: not due ({cr['reason']}; last verified {cr['reviewed_through'] or 'none'})")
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


def _cmd_record_review(a: argparse.Namespace, retros_dir: Path | None, policy_log: Path | None) -> int:
    if not a.review_rev or not a.review_scope:
        print("record-review: missing --review-rev or --review-scope. "
              "Fix: pass the reviewed git revision and the review scope.", file=sys.stderr)
        return 2
    if retros_dir is None:
        print("record-review: no retro JSONL ledger dir resolved. Fix: pass --retros DIR "
              "or set RETRO_REPORT_DIR.", file=sys.stderr)
        return 2
    ledger = retros_dir / CORPUS_LEDGER_NAME
    repo_root = Path(a.root)
    data = derive_skill_memory(repo_root, retros_dir=retros_dir, policy_log=policy_log)
    pending = data["corpus_review"]["pending_records"]
    ok, msg = record_review(ledger, a.review_rev, a.review_scope,
                            [Path(os.path.expanduser(p)) for p in a.replay_jsonl], pending, a.reviewed_at,
                            repo_root=repo_root)
    if not ok:
        print(f"record-review: REFUSED, review stays unresolved: {msg}. "
              "Fix: repair the failing cases and re-run the replay until every row is PASS.", file=sys.stderr)
        return 1
    print(msg)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Derive compact JSONL-native Skill Improvement Memory.")
    ap.add_argument("--json", action="store_true", help="output compact JSON")
    ap.add_argument("--skill", help="filter to one skill name")
    ap.add_argument("--retros", help="retrospectives JSONL dir (defaults to RETRO_REPORT_DIR or policy.json)")
    ap.add_argument("--no-retros", action="store_true", help="skip reading retrospective JSONL files")
    ap.add_argument("--policy-log", help="runtime policy events.jsonl path")
    ap.add_argument("--record-review", action="store_true",
                    help="append a verified corpus_review record (requires clean --replay-jsonl)")
    ap.add_argument("--review-rev", help="git revision the corpus review covers (reviewed_through)")
    ap.add_argument("--review-scope", help="scope of the corpus review (skills/classes covered)")
    ap.add_argument("--replay-jsonl", action="append", default=[], help="replay results JSONL (repeatable)")
    ap.add_argument("--root", default=str(REPO_ROOT), help="skills repo root (default: this repo)")
    ap.add_argument("--reviewed-at", help="ISO UTC timestamp for the record (default: now)")
    a = ap.parse_args(argv)
    retros_dir = None if a.no_retros else resolve_retros_dir(a.retros)
    policy_log = resolve_policy_log(a.policy_log)
    if a.record_review:
        return _cmd_record_review(a, retros_dir, policy_log)
    data = derive_skill_memory(Path(a.root), retros_dir=retros_dir, skill_filter=a.skill, policy_log=policy_log)
    print(json.dumps(data, ensure_ascii=False, indent=2) if a.json else render_text(data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
