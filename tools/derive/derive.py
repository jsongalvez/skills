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
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABLE = re.compile(r"(<!-- derive:skills:start -->\n).*?(<!-- derive:skills:end -->)", re.S)
RETIRED_PI_EXTENSIONS = (
    "hooks/session-start/pi-bootstrap.ts",
    "runtime/adapters/pi-policy.ts",
    "tools/intake-gate/pi-intake-gate.ts",
    "tools/plain-guard/pi-egress.ts",
)


def atomic_write(path, text):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(path)), prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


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


def extract_description(text):
    """Extract description strictly from YAML frontmatter (single-line, quoted, or multi-line block)."""
    front = re.match(r"---\n(.*?)\n---\n", text or "", re.S)
    if not front:
        return ""
    lines = front.group(1).splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^description:(?:\s*(.*))?$", line)
        if not m:
            continue
        raw = (m.group(1) or "").rstrip()
        if raw in (">", ">-", ">+", "|", "|-", "|+") or raw == "":
            block = []
            j = i + 1
            while j < len(lines) and (lines[j].startswith((" ", "\t")) or not lines[j].strip()):
                block.append(lines[j].strip())
                j += 1
            val = " ".join(s for s in block if s)
        else:
            parts = [raw]
            j = i + 1
            while j < len(lines) and lines[j].startswith((" ", "\t")):
                parts.append(lines[j].strip())
                j += 1
            val = " ".join(parts)
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        return val.replace("|", "\\|")
    return ""


def table(names, read):
    rows = ["| Skill | What it is for |", "|---|---|"]
    for n in names:
        desc = extract_description(read(f"own/{n}/SKILL.md") or "")
        rows.append(f"| [{n}](own/{n}/SKILL.md) | {desc} |")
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
            atomic_write(os.path.join(ROOT, path), text)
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
    repo_root = os.path.realpath(ROOT)
    root_prefixes = {os.path.normpath(ROOT) + "/", repo_root + "/"}
    short = lambda p: "~" + p[len(home):] if p.startswith(home + "/") else p
    norm = lambda e: os.path.normpath(os.path.expanduser(e))
    real = lambda e: os.path.realpath(os.path.expanduser(e))
    in_repo = lambda e: any(cand.startswith(pref) for cand in (norm(e), real(e)) for pref in root_prefixes)
    leads_to_skill = lambda p: os.path.isfile(p) or glob.glob(p + "/SKILL.md") or glob.glob(p + "/*/SKILL.md")

    cur_skills = skills()
    old = data.get("skills", [])
    new = [e for e in old if not in_repo(e) or leads_to_skill(real(e))]
    have = {real(e) for e in new}
    new += [short(p) for p in (os.path.join(repo_root, "own", n) for n in cur_skills) if os.path.realpath(p) not in have]

    # pi also loads everything in the shared ~/.agents/skills folder, where install.sh links the same
    # skills for other agents. One generated "!dir/{a,b}" (or "!dir/a") entry hides our links there;
    # a user's own "!dir/mine" stays untouched.
    shared = os.path.expanduser(os.environ.get("AGENTS_SKILLS_DIR") or "~/.agents/skills")
    links = sorted(n for n in (os.listdir(shared) if os.path.isdir(shared) else [])
                   if os.path.islink(os.path.join(shared, n))
                   and os.path.realpath(os.path.join(shared, n)).startswith(repo_root + "/"))
    shared_prefix = "!" + short(shared) + "/"
    ours_set = set(links) | set(cur_skills)
    def is_our_hide(entry):
        if not entry.startswith(shared_prefix):
            return False
        rest = entry[len(shared_prefix):]
        return rest.startswith("{") or rest in ours_set
    new = [e for e in new if not is_our_hide(e)]
    if len(links) == 1:
        new.append(shared_prefix + links[0])
    elif len(links) > 1:
        new.append(shared_prefix + "{" + ",".join(links) + "}")

    # Prune all retired pi extensions previously registered by older versions of install.sh.
    retired_paths = {
        os.path.normpath(os.path.join(base, rel))
        for base in (os.path.normpath(ROOT), repo_root)
        for rel in RETIRED_PI_EXTENSIONS
    }
    exts = data.get("extensions", [])
    kept = [e for e in exts if norm(e) not in retired_paths and real(e) not in retired_paths]

    if new == old and kept == exts:
        return 0
    data["skills"] = new
    if kept != exts:
        data["extensions"] = kept
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    atomic_write(path, text)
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
