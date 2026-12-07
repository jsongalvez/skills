#!/usr/bin/env python3
"""Show which upstream skill packs moved, and which skills are new or changed.

`upstreams.tsv` pins name, repo, sha, subdir, skills_glob, and paths (zero vendored copies).
`check` asks GitHub (network) what changed between pinned SHA and upstream HEAD and caches it;
`line` reads only the cache, so turn-start checks stay offline and fast. Distill what moved,
then `vendor_watch.py bump <name> <sha>` advances the pin in `upstreams.tsv`.

  vendor_watch.py check              query upstreams, write the cache (daily cron)
  vendor_watch.py line               one status token, empty when every upstream is current
  vendor_watch.py bump <name> <sha>  update pinned SHA for <name> in upstreams.tsv
  vendor_watch.py                    full report from the cache
"""
from __future__ import annotations

import datetime
import fnmatch
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
UPSTREAMS = os.path.join(ROOT, "upstreams.tsv")
CACHE = os.path.expanduser("~/.cache/skills-vendor-watch.json")
STALE_DAYS = 3


def read_upstreams_tsv(path: str = UPSTREAMS) -> list[dict]:
    out = []
    if not os.path.isfile(path):
        return out
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\r\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        cols = line.split("\t")
        while len(cols) < 6:
            cols.append("")
        name, repo, sha, subdir, skills_glob, paths = [c.strip() for c in cols[:6]]
        if name:
            out.append({
                "name": name,
                "REPO": repo,
                "SHA": sha,
                "SUBDIR": subdir,
                "SKILLS": skills_glob or "*",
                "PATHS": paths,
            })
    return out


def bump_upstream(name: str, new_sha: str, path: str = UPSTREAMS) -> bool:
    if not re.fullmatch(r"[0-9a-fA-F]{7,40}", new_sha):
        raise ValueError(f"invalid git sha: {new_sha!r}")
    lines = open(path, encoding="utf-8").read().splitlines(keepends=True)
    found = False
    out = []
    for raw in lines:
        stripped = raw.rstrip("\r\n")
        if not stripped.strip() or stripped.lstrip().startswith("#"):
            out.append(raw)
            continue
        cols = stripped.split("\t")
        if cols and cols[0].strip() == name:
            while len(cols) < 6:
                cols.append("")
            cols[2] = new_sha
            out.append("\t".join(cols[:6]) + "\n")
            found = True
        else:
            out.append(raw)
    if found:
        with open(path, "w", encoding="utf-8") as fh:
            fh.writelines(out)
    return found


def skill_changes(files: list[dict], subdir: str, skills_glob: str, paths: str = "") -> tuple[list[str], list[str]]:
    """Map GitHub compare files to (new skills, changed skills) under the vendor's SKILLS glob.

    Only paths the vendor copies (PATHS; empty = all) count, so deliberately skipped upstream
    folders stay quiet."""
    depth = len(skills_glob.strip("/").split("/"))
    prefix = subdir.strip("/") + "/" if subdir.strip("/") else ""
    copied = [p.strip("/") for p in paths.split()]
    new, changed = set(), set()
    for f in files:
        name = f.get("filename", "")
        if not name.startswith(prefix):
            continue
        rel = name[len(prefix):]
        if copied and not any(rel == p or rel.startswith(p + "/") for p in copied):
            continue
        parts = rel.split("/")
        if len(parts) <= depth:
            continue
        d = "/".join(parts[:depth])
        if not fnmatch.fnmatch(d, skills_glob):
            continue
        if parts[depth:] == ["SKILL.md"] and f.get("status") == "added":
            new.add(d)
        else:
            changed.add(d)
    return sorted(new), sorted(changed - new)


def github(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def check(upstreams_path: str = UPSTREAMS, cache_path: str = CACHE) -> dict:
    vendors = {}
    for u in read_upstreams_tsv(upstreams_path):
        name = u["name"]
        m = re.match(r"https://github.com/([^/]+/[^/.]+)", u.get("REPO", ""))
        if not m:
            vendors[name] = {"error": "REPO is not a GitHub URL"}
            continue
        try:
            c = github(f"https://api.github.com/repos/{m.group(1)}/compare/{u['SHA']}...HEAD")
            files = c.get("files", [])
            new, changed = skill_changes(files, u.get("SUBDIR", ""), u.get("SKILLS", "*"), u.get("PATHS", ""))
            # GitHub's compare lists at most 300 files; past that the skill lists may be partial.
            vendors[name] = {"ahead_by": c.get("ahead_by", 0), "new": new, "changed": changed,
                             "partial": len(files) >= 300}
        except Exception as e:  # one bad upstream must not hide the others
            vendors[name] = {"error": f"{type(e).__name__}: {e}"[:200]}
    data = {"checked": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "vendors": vendors}
    os.makedirs(os.path.dirname(cache_path), exist_ok=True)
    with open(cache_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    return data


def format_line(data: dict | None, now: datetime.datetime) -> str:
    if data is None:
        return "vendor watch never run (python3 tools/vendor-watch/vendor_watch.py check)"
    toks = []
    age = now - datetime.datetime.fromisoformat(data["checked"])
    if age.days >= STALE_DAYS:
        toks.append(f"vendor watch stale {age.days}d")
    for name, v in sorted(data["vendors"].items()):
        if v.get("error"):
            toks.append(f"{name} unread")
        elif v.get("new") or v.get("changed"):
            bits = [f"new {' '.join(v['new'])}"] if v["new"] else []
            bits += [f"{len(v['changed'])} changed"] if v["changed"] else []
            bits += ["list partial"] if v.get("partial") else []
            toks.append(f"{name}: {', '.join(bits)}")
    if not toks:
        return ""
    return "vendor skills to distill: " + "; ".join(toks) + " (python3 tools/vendor-watch/vendor_watch.py)"


def load() -> dict | None:
    try:
        return json.load(open(CACHE, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def main(argv: list[str]) -> int:
    if argv[:1] == ["bump"]:
        if len(argv) != 3:
            print("usage: vendor_watch.py bump <name> <sha>", file=sys.stderr)
            return 2
        try:
            ok = bump_upstream(argv[1], argv[2])
        except ValueError as e:
            print(f"vendor_watch: {e}", file=sys.stderr)
            return 2
        if not ok:
            print(f"vendor_watch: unknown upstream {argv[1]!r} in {UPSTREAMS}", file=sys.stderr)
            return 1
        print(f"bumped {argv[1]} -> {argv[2]}")
        return 0
    if argv[:1] == ["check"]:
        data = check()
    else:
        data = load()
    if argv[:1] == ["line"]:
        line = format_line(data, datetime.datetime.now(datetime.timezone.utc))
        if line:
            print(line)
        return 0
    if data is None:
        print("no cache; run: vendor_watch.py check")
        return 0
    print(f"checked {data['checked']}")
    for name, v in sorted(data["vendors"].items()):
        if v.get("error"):
            print(f"{name}: unread ({v['error']})")
        else:
            print(f"{name}: {v['ahead_by']} commits behind; new: {' '.join(v['new']) or 'none'}; "
                  f"changed: {' '.join(v['changed']) or 'none'}" + ("; list may be partial" if v.get("partial") else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
