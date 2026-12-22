#!/usr/bin/env python3
"""Generate every second copy of the skill list, so nobody keeps one by hand.

  derive.py all --write        rewrite the README skill table and the plugin manifests from own/*/SKILL.md
  derive.py all --check        exit 1 if the staged copies are out of date (pre-commit)
  derive.py pi-settings FILE   sync the entries in a pi settings.json that point into this repo (install.sh)
"""
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABLE = re.compile(r"(<!-- derive:skills:start -->\n).*?(<!-- derive:skills:end -->)", re.S)


def on_disk(path):
    full = os.path.join(ROOT, path)
    if not os.path.isfile(full):
        return None
    with open(full, encoding="utf-8") as fh:
        return fh.read()


def staged(path):
    r = subprocess.run(["git", "-C", ROOT, "show", f":{path}"], capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def skills():
    return sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(ROOT, "own", "*", "SKILL.md")))


def staged_skills():
    names = subprocess.run(["git", "-C", ROOT, "ls-files", "own"], capture_output=True, text=True, check=True).stdout
    return sorted(re.findall(r"^own/([^/]+)/SKILL\.md$", names, re.M))


def table(names, read):
    rows = ["| Skill | What it is for |", "|---|---|"]
    for n in names:
        desc = re.search(r"^description: *(.*?) *$", read(f"own/{n}/SKILL.md") or "", re.M)
        rows.append(f"| [{n}](own/{n}/SKILL.md) | {(desc.group(1) if desc else '').strip(chr(34)).replace('|', chr(92) + '|')} |")
    return "\n".join(rows) + "\n"


def manifests(names):
    about = f"{len(names)} agent skills that work in any project: {', '.join(names)}."
    plugin = {"name": "skills", "description": about, "license": "MIT", "author": {"name": "jsongalvez"}}
    return {
        # No "version" for Claude Code: it would pin installs to today's skills until someone bumps it by hand.
        ".claude-plugin/plugin.json": {**plugin, "skills": "./own"},
        ".codex-plugin/plugin.json": {**plugin, "version": "0.2.0", "skills": "./own/"},
        ".claude-plugin/marketplace.json": {
            "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
            "name": "jsongalvez-skills",
            "description": "Agent skills that work in any project.",
            "owner": {"name": "jsongalvez"},
            "plugins": [{"name": "skills", "description": about, "source": "./", "category": "productivity"}],
        },
        ".agents/plugins/marketplace.json": {
            "name": "jsongalvez-skills",
            "interface": {"displayName": "Skills"},
            "plugins": [{
                "name": "skills",
                "source": {"source": "local", "path": "./"},
                "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                "category": "Productivity",
            }],
        },
    }


def wanted(names, read):
    out = {path: json.dumps(data, indent=2) + "\n" for path, data in manifests(names).items()}
    readme = read("README.md") or ""
    if not TABLE.search(readme):
        sys.exit("derive: README.md has lost its <!-- derive:skills:start --> / <!-- derive:skills:end --> markers")
    out["README.md"] = TABLE.sub(lambda m: m.group(1) + table(names, read) + m.group(2), readme)
    return out


def write_all():
    for path, text in wanted(skills(), on_disk).items():
        if on_disk(path) != text:
            os.makedirs(os.path.dirname(os.path.join(ROOT, path)), exist_ok=True)
            with open(os.path.join(ROOT, path), "w", encoding="utf-8") as fh:
                fh.write(text)
            print(f"derive: wrote {path}")
    return 0


def check_all():
    stale = [path for path, text in wanted(staged_skills(), staged).items() if staged(path) != text]
    if stale:
        print(f"derive: out of date: {', '.join(stale)}. Run `python3 tools/derive/derive.py all --write` "
              "and stage the result.", file=sys.stderr)
    return 1 if stale else 0


def pi_settings(path):
    """Own only what points into this repo: drop what no longer exists, add what is missing, touch nothing else."""
    path = os.path.expanduser(path)
    if not os.path.isfile(path):
        return 0
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    home = os.path.expanduser("~")
    short = lambda p: "~" + p[len(home):] if p.startswith(home + "/") else p
    full = lambda e: os.path.normpath(os.path.expanduser(e))
    leads_to_skill = lambda p: os.path.isfile(p) or glob.glob(p + "/SKILL.md") or glob.glob(p + "/*/SKILL.md")

    old = data.get("skills", [])
    new = [e for e in old if not full(e).startswith(ROOT + "/") or leads_to_skill(full(e))]
    have = {full(e) for e in new}
    new += [short(p) for p in (os.path.join(ROOT, "own", n) for n in skills()) if p not in have]

    # pi also loads everything in the shared ~/.agents/skills folder, where install.sh links the same
    # skills for other agents. One generated "!dir/{a,b}" entry hides our links there; a user's own "!dir/x" stays.
    shared = os.path.expanduser(os.environ.get("AGENTS_SKILLS_DIR") or "~/.agents/skills")
    links = sorted(n for n in (os.listdir(shared) if os.path.isdir(shared) else [])
                   if os.path.islink(os.path.join(shared, n))
                   and os.path.realpath(os.path.join(shared, n)).startswith(os.path.realpath(ROOT) + "/"))
    hide = "!" + short(shared) + "/{"
    new = [e for e in new if not e.startswith(hide)]
    if len(links) > 1:
        new.append(hide + ",".join(links) + "}")

    # Earlier versions of install.sh added this extension, which is now an empty shim.
    exts = data.get("extensions", [])
    kept = [e for e in exts if full(e) != os.path.join(ROOT, "hooks", "session-start", "pi-bootstrap.ts")]

    if new == old and kept == exts:
        return 0
    data["skills"] = new
    if kept != exts:
        data["extensions"] = kept
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    gone = sorted(set(old + exts) - set(new + kept))
    print(f"pi settings -> {path}: +{sorted(set(new) - set(old))} -{gone} (run /reload in pi)")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["all", "--write"]:
        sys.exit(write_all())
    if args == ["all", "--check"]:
        sys.exit(check_all())
    if len(args) == 2 and args[0] == "pi-settings":
        sys.exit(pi_settings(args[1]))
    print(__doc__, file=sys.stderr)
    sys.exit(2)
