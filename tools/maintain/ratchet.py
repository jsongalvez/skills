#!/usr/bin/env python3
"""Monotonic carrying-cost ratchet for any git repository.

Reads `<root>/.maintain-ratchet.json` (exits 0 cleanly if absent, so repos opt in).
Blocks regressions above recorded `max`, permits neutral changes, and tightens
`max` downward on `--update` whenever a metric improves.

Declarative built-in metric kinds ONLY (no arbitrary shell execution in config):
  - file_words:        word count of `path`
  - file_bullets:      count of markdown bullet lines (`- ` / `* `) in `path`
  - max_file_lines:    longest file matching `glob` (optional `exclude` globs)
  - regex_count:       total regex matches of `pattern` across files matching `glob`
                       (optional `exclude` globs, `ignore_case`: bool)
  - import_cycles:     dependency-graph cycles (`count_by`: "sccs" | "edges" | "nodes")
                       over `subpath` (`lang`, `exclude`, `package_prefix`, `top_level_only`)
  - forbidden_imports: count of internal imports matching `forbid` (`[[src_glob, dst_glob], ...]`)
                       over `subpath` (`lang`, `exclude`, `package_prefix`, `top_level_only`)

Usage:
  ratchet.py [--root DIR] [--staged | --workdir] [--config FILE] [--update]
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import deps_graph  # noqa: E402

BULLET_RE = re.compile(r"^\s*[-*]\s+\S")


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


def measure(reader: TreeReader, spec: dict) -> tuple[int, str]:
    kind = spec.get("kind")
    if kind == "file_words":
        path = spec["path"]
        text = reader.read(path)
        return len(text.split()), path
    if kind == "file_bullets":
        path = spec["path"]
        text = reader.read(path)
        return sum(1 for ln in text.splitlines() if BULLET_RE.match(ln)), path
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
        total = 0
        for f in files:
            total += sum(1 for ln in reader.read(f).splitlines() if pat.search(ln))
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
    raise ValueError(f"unsupported ratchet metric kind: {kind!r}")


def evaluate(root: str, config_path: str, staged: bool, update: bool) -> tuple[int, list[str], list[str]]:
    with open(config_path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    metrics = cfg.get("metrics", {})
    reader = TreeReader(root, staged=staged)
    breaches: list[str] = []
    notes: list[str] = []
    changed = False

    for name, spec in metrics.items():
        actual, detail = measure(reader, spec)
        ceiling = int(spec["max"])
        target = spec.get("target")
        target_str = f", target {target}" if target is not None else ""
        if actual > ceiling:
            breaches.append(
                f"  - {name} ({detail}): {actual} > max {ceiling}{target_str}"
                + (f" — {spec['note']}" if spec.get("note") else "")
            )
        elif actual < ceiling:
            if update:
                spec["max"] = actual
                changed = True
                notes.append(f"  - {name} ({detail}): tightened {ceiling} -> {actual}{target_str}")
            else:
                notes.append(
                    f"  - {name} ({detail}): improved {ceiling} -> {actual}{target_str} "
                    "(run ratchet.py --update to lock in)"
                )

    if update and changed:
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, indent=2)
            fh.write("\n")

    return (1 if breaches else 0), breaches, notes


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Enforce monotonic carrying-cost ratchets.")
    ap.add_argument("--root", help="git repository root (default: current repo)")
    ap.add_argument("--config", help="ratchet JSON path (default: <root>/.maintain-ratchet.json)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--staged", action="store_true", help="measure staged git index (default)")
    mode.add_argument("--workdir", action="store_true", help="measure working directory files")
    ap.add_argument("--update", action="store_true", help="tighten ceilings downward where metrics improved")
    args = ap.parse_args(argv)

    root = repo_root(args.root)
    config_path = resolve_config_path(root, args.config)
    if not config_path:
        return 0

    staged = not args.workdir
    code, breaches, notes = evaluate(root, config_path, staged=staged, update=args.update)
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
