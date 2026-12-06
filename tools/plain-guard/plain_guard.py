#!/usr/bin/env python3
"""Stop hook: catches unexplained configured acronyms/jargon and generic raw internal IDs.

Reads generic id_patterns from terms.json and merges user-configured `jargon_terms`
(and optional `id_patterns`) from $SKILLS_POLICY_CONFIG or ~/.config/skills/policy.json
(or $PLAIN_GUARD_TERMS for tests). Zero project-specific acronyms live in repo source.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

TERMS_FILE = Path(__file__).with_name("terms.json")

FENCE_RE = re.compile(r"```.*?```", re.S)
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
URL_RE = re.compile(r"https?://\S+")
CODE_PATH_RE = re.compile(r"`[^`]*(?:/|\.(?:py|md|json|jsonl|ts|js|sh|html|tsv|yaml|yml))[^`]*`")


def _policy_config_path() -> Path:
    return Path(os.path.expanduser(os.environ.get("SKILLS_POLICY_CONFIG") or "~/.config/skills/policy.json"))


def load_rules() -> dict:
    base = {"terms": [], "id_patterns": []}
    if TERMS_FILE.is_file():
        try:
            raw = json.loads(TERMS_FILE.read_text("utf-8"))
            if isinstance(raw, dict):
                base["terms"] = list(raw.get("terms") or [])
                base["id_patterns"] = list(raw.get("id_patterns") or [])
        except (OSError, ValueError):
            pass

    extra_path = os.environ.get("PLAIN_GUARD_TERMS")
    if extra_path and Path(extra_path).is_file():
        try:
            raw = json.loads(Path(extra_path).read_text("utf-8"))
            if isinstance(raw, dict):
                base["terms"].extend(raw.get("terms") or raw.get("jargon_terms") or [])
                if raw.get("id_patterns"):
                    base["id_patterns"].extend(raw["id_patterns"])
        except (OSError, ValueError):
            pass

    cfg_path = _policy_config_path()
    if cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text("utf-8"))
            if isinstance(cfg, dict):
                base["terms"].extend(cfg.get("jargon_terms") or [])
                if cfg.get("id_patterns"):
                    base["id_patterns"] = list(cfg["id_patterns"])
        except (OSError, ValueError):
            pass

    return base


def strip_non_prose(text: str) -> str:
    """Remove fenced code, URLs, and file-path inline code while keeping visible prose."""
    out = FENCE_RE.sub(" ", text)
    out = MD_LINK_RE.sub(r"\1", out)
    out = URL_RE.sub(" ", out)
    out = CODE_PATH_RE.sub(" ", out)
    return out


def _is_explained_in_line(line: str, match: re.Match) -> bool:
    """Return True if the term is defined or paired with a plain explanation on the same line."""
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


def check_text(text: str, rules: dict | None = None) -> list[dict[str, str]]:
    """Return list of unexplained jargon/ID findings in visible prose."""
    rules = rules or load_rules()
    prose = strip_non_prose(text)
    lines = prose.splitlines()
    findings: list[dict[str, str]] = []
    seen: set[str] = set()

    for spec in rules.get("terms") or []:
        if not isinstance(spec, dict) or not spec.get("pattern"):
            continue
        rx = re.compile(spec["pattern"], re.I if spec.get("ignore_case") else 0)
        label = str(spec.get("label") or spec["pattern"])
        plain = str(spec.get("plain") or "plain English explanation")
        first_match = None
        explained_anywhere = False
        for line in lines:
            m = rx.search(line)
            if not m:
                continue
            if first_match is None:
                first_match = (line, m)
            if _is_explained_in_line(line, m):
                explained_anywhere = True
                break
        if first_match and not explained_anywhere and label not in seen:
            seen.add(label)
            findings.append({"kind": "jargon", "label": label, "plain": plain})

    for spec in rules.get("id_patterns") or []:
        if not isinstance(spec, dict) or not spec.get("pattern"):
            continue
        rx = re.compile(spec["pattern"])
        label = str(spec.get("label") or "internal ID")
        for line in lines:
            m = rx.search(line)
            if m and label not in seen:
                seen.add(label)
                findings.append({
                    "kind": "internal_id",
                    "label": f"{label} ({m.group(0)})",
                    "plain": "plain description of what the work was",
                })
                break

    return findings


def _latest_assistant_reply(transcript_path: str) -> str:
    """Read the last no-tool PLANNER_RESPONSE content from transcriptPath."""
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


def run_hook(payload: dict) -> dict:
    """Evaluate Stop hook stdin payload and return hook JSON."""
    if payload.get("terminationReason") != "NO_TOOL_CALL":
        return {}
    if payload.get("continuationActive"):
        return {}
    tpath = payload.get("transcriptPath") or ""
    reply = _latest_assistant_reply(tpath)
    if not reply:
        return {}
    findings = check_text(reply)
    if not findings:
        return {}
    items = "; ".join(f"{f['label']} -> {f['plain']}" for f in findings[:6])
    return {
        "decision": "continue",
        "reason": (
            "Plain-language guard caught unexplained internal jargon or IDs in your reply: "
            f"{items}. Fix: rewrite those terms in plain English (or explain them inline on first use) "
            "before ending the turn."
        ),
    }


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        out = run_hook(payload)
    except (OSError, ValueError):
        out = {}
    sys.stdout.write(json.dumps(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
