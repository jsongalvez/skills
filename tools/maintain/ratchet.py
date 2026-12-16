#!/usr/bin/env python3
"""Monotonic carrying-cost ratchet for any git repository.

Reads `<root>/.maintain-ratchet.json` (exits 0 cleanly if absent, so repos opt in).
Separates Target vs. Accepted Baseline (`max`) vs. Live Reading (Seed 6 `uphill`),
supports `--compact` counterfactual gap-to-target ranked output, blocks regressions
above `max`, and tightens `max` downward on `--update`.

Metric kinds:
  - file_words:        word count of `path`
  - file_bullets:      count of markdown bullet lines (`- ` / `* `) in `path`
  - dir_count:         count of unique parent dirs matching `glob` (e.g. `own/*/SKILL.md`)
  - glob_words:        total word count across files matching `glob` (optional `exclude`)
  - max_file_words:    longest file matching `glob` in words (optional `exclude`)
  - frontmatter_words: total words in frontmatter `key` (default `description`) across `glob`
  - rendered_routing_chars: exact rendered always-on routing chars (router body + `<available_skills>` index)
  - max_file_lines:    longest file matching `glob` (optional `exclude`)
  - regex_count:       total regex matches of `pattern` across files matching `glob`
  - import_cycles:     dependency-graph cycles (`count_by`: "sccs" | "edges" | "nodes")
  - forbidden_imports: count of internal imports matching `forbid`
  - metric_command:    declarative command emitting uphill metric lines:
                       `<metric> [<item>] <value> [target <t>] [note "<reason>"]`
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shlex
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import deps_graph  # noqa: E402
import verify_registry  # noqa: E402

BULLET_RE = re.compile(r"^\s*[-*]\s+\S")
METRIC_LINE_RE = re.compile(
    r'^(?P<metric>[A-Za-z0-9_.-]+)'
    r'(?:\s+(?P<item>(?!target\b|note\b)[^\s]+))?'
    r'\s+(?P<value>-?\d+(?:\.\d+)?)'
    r'(?:\s+target\s+(?P<target>-?\d+(?:\.\d+)?))?'
    r'(?:\s+note\s+"(?P<note>[^"]*)")?\s*$'
)


def git(root: str, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", root, *args],
        capture_output=True,
        text=True,
        check=True,
        errors="replace",
    ).stdout


def repo_root(root: str | None) -> str:
    base = root or os.getcwd()
    return git(base, "rev-parse", "--show-toplevel").strip()


def git_dir(root: str) -> str:
    raw = git(root, "rev-parse", "--git-dir").strip()
    return raw if os.path.isabs(raw) else os.path.normpath(os.path.join(root, raw))


def local_config_path(root: str) -> str:
    return os.path.join(git_dir(root), "skills-maintain-ratchet.json")


def resolve_config_path(root: str, explicit: str | None = None) -> str | None:
    if explicit:
        return explicit if os.path.isfile(explicit) else None
    tracked = os.path.join(root, ".maintain-ratchet.json")
    if os.path.isfile(tracked):
        return tracked
    local = local_config_path(root)
    if os.path.isfile(local):
        return local
    return None


class TreeReader:
    """Read tracked files either from the git index (staged) or working tree."""

    def __init__(self, root: str, staged: bool):
        self.root = root
        self.staged = staged
        self._files: list[str] | None = None

    def files(self) -> list[str]:
        if self._files is None:
            self._files = git(self.root, "ls-files").splitlines()
        return self._files

    def read(self, relpath: str) -> str:
        if self.staged:
            try:
                return git(self.root, "show", f":{relpath}")
            except subprocess.CalledProcessError:
                return ""
        full = os.path.join(self.root, relpath)
        try:
            with open(full, encoding="utf-8", errors="replace") as fh:
                return fh.read()
        except OSError:
            return ""


def matching_files(reader: TreeReader, pattern: str, excludes: list[str]) -> list[str]:
    out = []
    for f in reader.files():
        if fnmatch.fnmatch(f, pattern) and not any(fnmatch.fnmatch(f, ex) for ex in excludes):
            out.append(f)
    return out


def parse_metric_lines(stdout: str) -> list[dict]:
    """Parse uphill metric-line protocol: <metric> [<item>] <value> [target <t>] [note "<reason>"]."""
    rows: list[dict] = []
    for raw in stdout.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = METRIC_LINE_RE.match(line)
        if not m:
            continue
        val_raw = m.group("value")
        val = int(val_raw) if "." not in val_raw else float(val_raw)
        tgt_raw = m.group("target")
        tgt = (int(tgt_raw) if "." not in tgt_raw else float(tgt_raw)) if tgt_raw is not None else None
        rows.append({
            "metric": m.group("metric"),
            "item": m.group("item") or "",
            "value": val,
            "target": tgt,
            "note": m.group("note") or "",
        })
    return rows


BLOCK_SCALAR_RE = re.compile(r"^[|>](?:[+-]?\d+|\d+[+-]?|[+-])?$")


def extract_frontmatter_field(text: str, key: str = "description") -> str:
    """Extract a scalar/multiline YAML frontmatter field without external dependencies."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return ""
    fm_lines: list[str] = []
    for ln in lines[1:]:
        if not ln.startswith((" ", "\t")) and ln.rstrip() in ("---", "..."):
            break
        fm_lines.append(ln)
    else:
        return ""
    prefix = f"{key}:"
    for i, ln in enumerate(fm_lines):
        if ln.startswith(prefix):
            rest = ln[len(prefix):].strip()
            if rest.startswith(("[", "{")):
                raise ValueError(f"unsupported YAML flow value for frontmatter key {key!r}")
            parts: list[str] = []
            if rest and not BLOCK_SCALAR_RE.match(rest):
                parts.append(rest.strip("\"'"))
            for cont in fm_lines[i + 1:]:
                if cont.startswith((" ", "\t")):
                    parts.append(cont.strip())
                elif not cont.strip():
                    continue
                else:
                    break
            return " ".join(p for p in parts if p)
    return ""


def measure(reader: TreeReader, spec: dict) -> tuple[int | float, str]:
    kind = spec.get("kind")
    if kind == "file_words":
        path = spec["path"]
        return len(reader.read(path).split()), path
    if kind == "file_bullets":
        path = spec["path"]
        return sum(1 for ln in reader.read(path).splitlines() if BULLET_RE.match(ln)), path
    if kind == "dir_count":
        files = matching_files(reader, spec["glob"], spec.get("exclude", []))
        dirs = {os.path.dirname(f) for f in files}
        return len(dirs), spec["glob"]
    if kind == "glob_words":
        files = matching_files(reader, spec["glob"], spec.get("exclude", []))
        total = sum(len(reader.read(f).split()) for f in files)
        return total, f"{len(files)} files"
    if kind == "max_file_words":
        files = matching_files(reader, spec["glob"], spec.get("exclude", []))
        worst_n, worst_f = 0, "-"
        for f in files:
            n = len(reader.read(f).split())
            if n > worst_n:
                worst_n, worst_f = n, f
        return worst_n, worst_f
    if kind == "frontmatter_words":
        key = spec.get("key", "description")
        files = matching_files(reader, spec["glob"], spec.get("exclude", []))
        total = sum(len(extract_frontmatter_field(reader.read(f), key=key).split()) for f in files)
        return total, f"{len(files)} files ({key})"
    if kind == "rendered_routing_chars":
        router_path = spec.get("router_path", "own/principles/SKILL.md")
        router_text = reader.read(router_path)
        router_body = re.sub(r"\A---\n.*?\n---\n?", "", router_text, flags=re.S).strip()
        files = sorted(matching_files(reader, spec["glob"], spec.get("exclude", [])))
        idx_lines = ["<available_skills>"]
        for f in files:
            if f == router_path:
                continue
            txt = reader.read(f)
            sk_name = extract_frontmatter_field(txt, key="name") or os.path.basename(os.path.dirname(f))
            desc = extract_frontmatter_field(txt, key="description")
            idx_lines.append(f"- {sk_name} ({f}): {desc}")
        idx_lines.append("</available_skills>")
        rendered = router_body + "\n" + "\n".join(idx_lines)
        return len(rendered), f"{router_path} + {len(idx_lines) - 2} indexed skills"
    if kind == "max_file_lines":
        files = matching_files(reader, spec["glob"], spec.get("exclude", []))
        worst_n, worst_f = 0, "-"
        for f in files:
            n = len(reader.read(f).splitlines())
            if n > worst_n:
                worst_n, worst_f = n, f
        return worst_n, worst_f
    if kind == "regex_count":
        flags = re.I if spec.get("ignore_case") else 0
        pat = re.compile(spec["pattern"], flags)
        files = matching_files(reader, spec["glob"], spec.get("exclude", []))
        total = sum(sum(1 for ln in reader.read(f).splitlines() if pat.search(ln)) for f in files)
        return total, f"{len(files)} files"
    if kind == "import_cycles":
        res = deps_graph.analyze(
            reader,
            subpath=spec.get("subpath", ""),
            lang=spec.get("lang", "auto"),
            excludes=spec.get("exclude", []),
            package_prefix=spec.get("package_prefix"),
            top_level_only=bool(spec.get("top_level_only", False)),
            include_type_checking=bool(spec.get("include_type_checking", False)),
        )
        count_by = spec.get("count_by", "sccs")
        if count_by == "sccs":
            n = len(res["sccs"])
        elif count_by == "edges":
            n = len(res["cycle_edges"])
        elif count_by == "nodes":
            n = res["cycle_nodes"]
        else:
            raise ValueError(f"unsupported import_cycles count_by: {count_by!r}")
        preview = "; ".join(" <-> ".join(c[:4]) + ("..." if len(c) > 4 else "") for c in res["sccs"][:2])
        detail = f"{res['subpath']} {res['verdict']}" + (f": {preview}" if preview else "")
        return n, detail
    if kind == "forbidden_imports":
        forbid = [(pair[0], pair[1]) for pair in spec.get("forbid", [])]
        res = deps_graph.analyze(
            reader,
            subpath=spec.get("subpath", ""),
            lang=spec.get("lang", "auto"),
            excludes=spec.get("exclude", []),
            package_prefix=spec.get("package_prefix"),
            forbid=forbid,
            top_level_only=bool(spec.get("top_level_only", False)),
            include_type_checking=bool(spec.get("include_type_checking", False)),
        )
        hits = res["forbidden"]
        preview = "; ".join(f"{h['from']}->{h['to']}" for h in hits[:3])
        detail = f"{res['subpath']}" + (f": {preview}" if preview else ": clean")
        return len(hits), detail
    if kind == "metric_command":
        cmd = spec.get("command")
        argv = cmd if isinstance(cmd, list) else shlex.split(str(cmd or ""))
        if not argv:
            raise ValueError("metric_command requires non-empty 'command'")
        proc = subprocess.run(argv, cwd=reader.root, capture_output=True, text=True, check=True)
        parsed = parse_metric_lines(proc.stdout)
        want_metric = spec.get("metric")
        want_item = spec.get("item")
        for row in parsed:
            if want_metric and row["metric"] != want_metric:
                continue
            if want_item and row["item"] != want_item:
                continue
            label = f"{row['metric']}:{row['item']}" if row["item"] else row["metric"]
            return row["value"], label
        raise ValueError(f"metric_command produced no matching metric line (metric={want_metric!r})")
    raise ValueError(f"unsupported ratchet metric kind: {kind!r}")


def load_config(reader: TreeReader, root: str, config_path: str, staged: bool, update: bool) -> dict:
    """Read ratchet config from the staged git index when measuring staged files and config is tracked."""
    if staged and not update:
        abs_root = os.path.abspath(root)
        abs_cfg = os.path.abspath(config_path)
        try:
            rel = os.path.relpath(abs_cfg, abs_root).replace(os.sep, "/")
        except ValueError:
            rel = ""
        if rel and not rel.startswith("../") and rel in reader.files():
            raw = reader.read(rel)
            if raw.strip():
                return json.loads(raw)
    with open(config_path, encoding="utf-8") as fh:
        return json.load(fh)


def evaluate_rows(root: str, config_path: str, staged: bool, update: bool) -> tuple[int, list[dict], list[str], list[str]]:
    reader = TreeReader(root, staged=staged)
    cfg = load_config(reader, root, config_path, staged=staged, update=update)
    metrics = cfg.get("metrics", {})
    rows: list[dict] = []
    breaches: list[str] = []
    notes: list[str] = []
    changed = False

    for name, spec in metrics.items():
        extra = {}
        if spec.get("kind") == "anchor_drift":
            # Suppress only named findings in .maintain-verify.json, never a count.
            extra = {"rule_id": "anchor-drift", "evidence_tier": "static"}
            try:
                manifest = json.loads(reader.read(verify_registry.MANIFEST_NAME))
                if not isinstance(manifest, dict) or not manifest.get("anchors"):
                    raise ValueError("missing anchors")
                warnings = verify_registry.anchor_drift(root, manifest["anchors"], staged)
                allowed = spec.get("baseline", [])
                if not isinstance(allowed, list) or not all(isinstance(k, str) for k in allowed):
                    raise ValueError("invalid suppression list")
                stale = sorted(set(allowed) - warnings)
                if stale:
                    notes.append(f"  - {name}: {len(stale)} stale suppressions" +
                                 (" pruned" if update else " (run --update to prune)"))
                    if update:
                        spec["baseline"] = sorted(set(allowed) & warnings)
                        changed = True
                new = sorted(warnings.difference(allowed))
            except (ValueError, OSError):
                new = ["invalid manifest, anchor or baseline"]
            live, baseline = len(new), 0
            detail = "anchor-drift (static): " + (", ".join(new) or "no new warnings")
            extra["warnings"] = new
        else:
            live, detail = measure(reader, spec)
            baseline = spec["max"]
        target = spec.get("target")
        gap_to_target = (live - target) if target is not None else 0
        status = "ok"
        if live > baseline:
            status = "breach"
            target_str = f", target {target}" if target is not None else ""
            breaches.append(
                f"  - {name} ({detail}): live={live} > baseline={baseline}{target_str}"
                + (f" — {spec['note']}" if spec.get("note") else "")
            )
        elif live < baseline:
            status = "improved"
            target_str = f", target {target}" if target is not None else ""
            if update:
                spec["max"] = live
                changed = True
                notes.append(f"  - {name} ({detail}): tightened baseline {baseline} -> {live}{target_str}")
            else:
                notes.append(
                    f"  - {name} ({detail}): improved baseline {baseline} -> live {live}{target_str} "
                    "(run ratchet.py --update to lock in)"
                )
        rows.append({
            **extra,
            "name": name,
            "detail": detail,
            "live": live,
            "baseline": baseline,
            "target": target,
            "gap_to_target": gap_to_target,
            "status": status,
        })

    if update and changed:
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2)
            fh.write("\n")

    return (1 if breaches else 0), rows, breaches, notes


def evaluate(root: str, config_path: str, staged: bool, update: bool) -> tuple[int, list[str], list[str]]:
    code, _, breaches, notes = evaluate_rows(root, config_path, staged=staged, update=update)
    return code, breaches, notes


def format_compact(rows: list[dict]) -> str:
    """Rank metrics by counterfactual gap-to-target (largest gap first), separating Live/Baseline/Target."""
    ranked = sorted(
        rows,
        key=lambda r: (
            0 if r["status"] == "breach" else 1,
            -(r["gap_to_target"] if isinstance(r["gap_to_target"], (int, float)) else 0),
            r["name"],
        ),
    )
    lines = ["metric                    live    baseline  target    gap     status"]
    for r in ranked:
        tgt = "-" if r["target"] is None else str(r["target"])
        gap = "-" if r["target"] is None else f"{r['gap_to_target']:+g}"
        lines.append(
            f"{r['name']:<25} {str(r['live']):<7} {str(r['baseline']):<9} {tgt:<9} {gap:<7} {r['status']}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Enforce monotonic carrying-cost ratchets.")
    ap.add_argument("--root", help="git repository root (default: current repo)")
    ap.add_argument("--config", help="ratchet JSON path (default: <root>/.maintain-ratchet.json)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true", help="measure staged git index (default)")
    mode.add_argument("--workdir", action="store_true", help="measure working directory files")
    ap.add_argument("--update", action="store_true", help="tighten ceilings downward where metrics improved")
    ap.add_argument("--compact", action="store_true", help="print counterfactual gap-to-target ranked table")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit structured JSON readings")
    args = ap.parse_args(argv)

    root = repo_root(args.root)
    config_path = resolve_config_path(root, args.config)
    if not config_path:
        return 0

    staged = not args.workdir
    code, rows, breaches, notes = evaluate_rows(root, config_path, staged=staged, update=args.update)
    if args.as_json:
        print(json.dumps({"ok": code == 0, "metrics": rows}, indent=2))
    elif args.compact:
        print(format_compact(rows))
    if notes:
        print("ratchet: improvements:", file=sys.stderr)
        print("\n".join(notes), file=sys.stderr)
    if breaches:
        print("ratchet: carrying-cost regression blocked:", file=sys.stderr)
        print("\n".join(breaches), file=sys.stderr)
        return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
