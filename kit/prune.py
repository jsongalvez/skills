#!/usr/bin/env python3
"""Derive each skill's use from the logs, and archive the dormant ones by evidence.

Usage:
  python3 kit/prune.py --evidence [--root DIR] [--runs DIR] [--settings FILE]
                                   [--links DIR] [--now YYYY-MM-DD] [--json]
  python3 kit/prune.py --apply <skill> [--root DIR]
Exit: 0 the report was made / the skill moved to archive/; 1 --apply refused (naming
the skill and why); 2 an input is missing or unreadable (naming it).

Why this exists (design-v2.md:308-315, C6; DV-013): a skill's uses are recorded in the
run manifests and the session transcripts, and nothing read them. "No use" was a person
noticing, so a dormant skill stayed in `own/` for ever. This derives a per-skill table
from four live sources plus the kit's own path check, and the three rules decide:

  permanent: true (SKILL.md front matter)   -> never proposed; the marker travels with
                                               the skill, so it has one home (decision 7)
  0 runs and 0 reads                        -> archive at once (never used)
  last use more than 60 days before --now    -> archive (stale)
  a skill already in archive/                -> archived, never proposed

A mention is not a use (DV-013): `runs` counts a manifest whose `task`, `title` or
`report` names the skill as a whole word; `reads` counts a tool-call block in a session
transcript whose arguments name `own/<skill>/SKILL.md`, one per block. A skill named
three times in one manifest is one run; a read with no manifest is one read.

`--apply <skill>` moves `own/<skill>` to `archive/<skill>` with `git mv`: a reversible
move, never a delete (owner, 2026-11-16: archive, not delete). It refuses an absent
skill, a skill not in own/, a permanent skill, and an archive/ name already taken.

`hits` is `check_paths.py`'s own `hits()` over `<root>/own`, attributed to the skill
whose directory holds the file — one instrument, no text parsing (decision 16).

Stdlib only, no network.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "kit"))
import check_paths  # noqa: E402  (the same kit's path check; one instrument)

STALE_DAYS = 60
DEFAULT_SETTINGS = os.path.join(os.path.expanduser("~"), ".pi", "agent", "settings.json")
DEFAULT_LINKS = os.path.join(os.path.expanduser("~"), ".claude", "skills")
DEFAULT_RUNS = os.path.join(os.path.expanduser("~"), ".optchat", "profiles", "*", "runs")
COLUMNS = ("skill", "location", "last commit", "settings", "link", "runs", "reads",
           "last use", "hits", "proposal")
SKILL_LINE = re.compile(r"^\s*permanent:\s*true\s*$", re.M | re.I)


class InputError(Exception):
    """An input this report cannot read: exit 2, naming it."""


def front_matter_permanent(path):
    """True when the SKILL.md's front matter carries `permanent: true` (decision 7)."""
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    if not text.startswith("---"):
        return False
    end = text.find("\n---", 3)
    return bool(SKILL_LINE.search(text[: end if end >= 0 else len(text)]))


def day_of(value):
    """'YYYY-MM-DD' from an epoch (ms or s) or an ISO string, or ''."""
    if value in (None, ""):
        return ""
    try:
        number = float(value)
    except (TypeError, ValueError):
        text = str(value)
        return text[:10] if re.match(r"^\d{4}-\d{2}-\d{2}", text) else ""
    if number > 10 ** 11:
        number /= 1000.0
    return datetime.fromtimestamp(number, timezone.utc).date().isoformat()


def runs_dir(path):
    """The dirs to read: one named dir, or the default profile glob's existing dirs."""
    if path != DEFAULT_RUNS:
        base = Path(os.path.expanduser(path))
        if not base.is_dir():
            raise InputError(f"runs: not a directory: {path}")
        return [base]
    found = [Path(p) for p in sorted(glob.glob(DEFAULT_RUNS)) if os.path.isdir(p)]
    if not found:
        return []
    return found


def manifest_runs(directory, name):
    """([dates], count): manifests in `directory` that name the skill as a whole word."""
    word = re.compile(r"\b" + re.escape(name) + r"\b", re.I)
    dates = []
    for path in sorted(Path(directory).glob("*.optchat.json")):
        try:
            rec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(rec, dict):
            continue
        text = " ".join(str(rec.get(key) or "") for key in ("task", "title", "report"))
        if word.search(text):
            dates.append(day_of(rec.get("ended") or rec.get("started")))
    return dates


def tool_call_paths(node, found):
    """Append the string arguments of every tool-call block under `node`."""
    if isinstance(node, dict):
        if str(node.get("type") or "") in ("toolCall", "tool_call"):
            arguments = node.get("arguments")
            if isinstance(arguments, dict):
                found.extend(str(value) for value in arguments.values()
                             if isinstance(value, str))
        for value in node.values():
            tool_call_paths(value, found)
    elif isinstance(node, list):
        for value in node:
            tool_call_paths(value, found)


def session_reads(directory, name):
    """([dates], count): transcript blocks whose arguments name `own/<name>/SKILL.md`."""
    needle = f"own/{name}/SKILL.md"
    dates, count = [], 0
    for path in sorted(Path(directory).glob("*.jsonl")):
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            if needle not in line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            found = []
            tool_call_paths(rec, found)
            hits = sum(1 for value in found if needle in value)
            if hits:
                count += hits
                dates.append(day_of(rec.get("timestamp")))
    return dates, count


def skills(root):
    """[(skill, location, dir)] for every directory with a SKILL.md in own/ and archive/."""
    rows = []
    for location in ("own", "archive"):
        base = Path(root) / location
        if not base.is_dir():
            continue
        for directory in sorted(base.iterdir()):
            if directory.is_dir() and (directory / "SKILL.md").is_file():
                rows.append((directory.name, location, directory))
    return rows


def last_commit(root, directory):
    rel = directory.relative_to(root).as_posix()
    try:
        out = subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%cs", "--", rel],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    value = out.stdout.strip()
    return value if re.match(r"^\d{4}-\d{2}-\d{2}$", value) else None


def settings_paths(path):
    """The installed skill directories named in the pi settings file."""
    if not os.path.isfile(path):
        raise InputError(f"settings: not a file: {path}")
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"settings: cannot read {path}: {exc}")
    values = data.get("skills", []) if isinstance(data, dict) else []
    out = []
    for value in values if isinstance(values, list) else []:
        if isinstance(value, str):
            out.append(value)
        elif isinstance(value, dict) and isinstance(value.get("path"), str):
            out.append(value["path"])
    return out


def linked_names(path):
    """The link names in the link dir and what they resolve to (missing dir: none)."""
    if not os.path.isdir(path):
        raise InputError(f"links: not a directory: {path}")
    out = {}
    for entry in sorted(Path(path).iterdir()):
        if entry.is_symlink():
            out[entry.name] = os.path.realpath(entry)
    return out


def evidence(root, runs=None, settings=None, links=None, now=None):
    """The per-skill table and the proposals (`--evidence`'s one output shape)."""
    root = Path(os.path.expanduser(root)).resolve()
    if not root.is_dir():
        raise InputError(f"root: not a directory: {root}")
    now = now or date.today().isoformat()
    try:
        date.fromisoformat(now)
    except ValueError:
        raise InputError(f"now: not YYYY-MM-DD: {now}")
    directories = runs_dir(runs or DEFAULT_RUNS)
    installed = settings_paths(settings or DEFAULT_SETTINGS)
    links_now = linked_names(links or DEFAULT_LINKS)
    found_hits = {}
    try:
        for rel, line, _token, _kind in check_paths.hits(root / "own"):
            skill = rel.split("/", 1)[0]
            found_hits.setdefault(skill, []).append(f"own/{rel}:{line}")
    except check_paths.ConfigError as exc:
        raise InputError(f"hits: {exc}")

    rows, proposals = [], []
    for name, location, directory in skills(root):
        run_dates = []
        for one in directories:
            run_dates.extend(manifest_runs(one, name))
        read_dates = []
        read_count = 0
        for one in directories:
            dates, count = session_reads(one, name)
            read_dates.extend(dates)
            read_count += count
        uses = [d for d in run_dates + read_dates if d]
        last_use = max(uses) if uses else None
        in_settings = any(os.path.basename(item.rstrip("/")) == name or
                          os.path.realpath(os.path.expanduser(item)) == os.path.realpath(directory)
                          for item in installed)
        linked = any(real == os.path.realpath(directory) for real in links_now.values())
        permanent = front_matter_permanent(directory / "SKILL.md")
        row = {"skill": name, "location": location,
               "last_commit": last_commit(root, directory), "in_settings": in_settings,
               "linked": linked, "runs": len(run_dates), "reads": read_count,
               "last_use": last_use, "hits": found_hits.get(name, []),
               "proposal": "keep", "reason": ""}
        if permanent:
            row["proposal"], row["reason"] = "permanent", "permanent: true"
        elif location == "archive":
            row["proposal"], row["reason"] = "archived", "already in archive/"
        elif not run_dates and not read_count:
            row["proposal"], row["reason"] = "archive", "never-used"
        elif last_use and (date.fromisoformat(now) - date.fromisoformat(last_use)).days > STALE_DAYS:
            row["proposal"] = "archive"
            row["reason"] = f"stale: last use {last_use}, over {STALE_DAYS} days before {now}"
        else:
            row["reason"] = (f"used {len(run_dates)} run(s), {read_count} read(s)"
                             + (f", last {last_use}" if last_use else ""))
        if row["proposal"] == "archive":
            proposals.append(name)
        rows.append(row)
    return {"now": now, "rows": rows, "proposals": proposals}


def print_text(data):
    header = "  ".join(f"{column:<12}" for column in COLUMNS)
    print(header)
    for row in data["rows"]:
        cells = [str(row["skill"]), str(row["location"]), str(row["last_commit"] or "-"),
                 "yes" if row["in_settings"] else "no", "yes" if row["linked"] else "no",
                 str(row["runs"]), str(row["reads"]), str(row["last_use"] or "-"),
                 ",".join(row["hits"]) or "-", f"{row['proposal']}"]
        print("  ".join(f"{cell:<12}" for cell in cells))
    for name in data["proposals"]:
        row = next(item for item in data["rows"] if item["skill"] == name)
        print(f"propose: {name} ({row['reason']})")


def apply(root, skill):
    """`git mv own/<skill> archive/<skill>`; never deletes. (return code, message)."""
    root = Path(os.path.expanduser(root)).resolve()
    if not root.is_dir():
        raise InputError(f"root: not a directory: {root}")
    source = root / "own" / skill
    target = root / "archive" / skill
    if not source.is_dir() or not (source / "SKILL.md").is_file():
        return 1, f"refusing to archive {skill}: not in own/ (no own/{skill}/SKILL.md)"
    if front_matter_permanent(source / "SKILL.md"):
        return 1, f"refusing to archive {skill}: its SKILL.md says permanent: true"
    if target.exists():
        return 1, f"refusing to archive {skill}: archive/{skill} already exists"
    (root / "archive").mkdir(exist_ok=True)
    try:
        moved = subprocess.run(["git", "-C", str(root), "mv", f"own/{skill}",
                                f"archive/{skill}"], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, f"refusing to archive {skill}: git mv failed: {exc}"
    if moved.returncode:
        return 1, f"refusing to archive {skill}: git mv failed: {moved.stderr.strip()[:200]}"
    return 0, f"archived {skill}: own/{skill} -> archive/{skill} (reversible with git mv)"


def main(argv=None):
    parser = argparse.ArgumentParser(description="derive skill use, archive the dormant")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--evidence", action="store_true", help="print the use table")
    mode.add_argument("--apply", metavar="SKILL", help="git mv own/SKILL archive/SKILL")
    parser.add_argument("--root", default=str(KIT), help="the skill repo (default: this kit)")
    parser.add_argument("--runs", default=DEFAULT_RUNS, help="run manifests and transcripts")
    parser.add_argument("--settings", default=DEFAULT_SETTINGS, help="pi settings JSON")
    parser.add_argument("--links", default=DEFAULT_LINKS, help="the link dir")
    parser.add_argument("--now", default="", help="the day the 60-day rule is measured from")
    parser.add_argument("--json", action="store_true", help="one JSON object, no prose")
    args = parser.parse_args(argv)
    try:
        if args.apply:
            code, message = apply(args.root, args.apply)
            print(message)
            return code
        data = evidence(args.root, args.runs, args.settings, args.links, args.now or None)
    except InputError as exc:
        print(f"prune: {exc}")
        return 2
    if args.json:
        print(json.dumps(data, indent=1, ensure_ascii=False))
    else:
        print_text(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
