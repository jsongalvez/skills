#!/usr/bin/env python3
"""Build the copy-paste bundle of everything a pi session here loads as context.

Reads the live sources each time (pi settings skill list, machine and repo
AGENTS.md files), so nobody maintains the bundle. Cron reruns it.
Usage: build.py OUT_FILE
"""
import json, pathlib, sys, datetime, subprocess

HOME = pathlib.Path.home()
SKILLS_REPO = HOME / "Work/skills"
CONTEXT = [  # files pi injects, in load order
    ("machine rules (every session)", HOME / ".pi/agent/AGENTS.md"),
    ("skills repo AGENTS.md", SKILLS_REPO / "AGENTS.md"),
    ("literary-mt AGENTS.md", HOME / "Work/literary-mt/AGENTS.md"),
    ("literary-mt README.md", HOME / "Work/literary-mt/README.md"),
]
SKIP_REFS = {"sources.md", "evidence.md"}  # long logs, not instructions
FIRST = ["principles", "pathfinder"]


def skill_dirs():
    settings = json.loads((HOME / ".pi/agent/settings.json").read_text())
    dirs = [pathlib.Path(p.replace("~", str(HOME), 1)) for p in settings.get("skills", [])]
    dirs = [d for d in dirs if (d / "SKILL.md").is_file()]
    return sorted(dirs, key=lambda d: (FIRST.index(d.name) if d.name in FIRST else 99, d.name))


def section(title, path):
    return f"\n\n==================== {title}: {path} ====================\n\n{path.read_text()}"


def main(out):
    sha = subprocess.run(["git", "-C", str(SKILLS_REPO), "rev-parse", "--short", "HEAD"],
                         capture_output=True, text=True).stdout.strip()
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    parts = [f"""CONTEXT BUNDLE (owner's agent setup, built {now}, skills {sha})

What this is: everything my coding agents load as instructions, in one file to paste into an assistant
that cannot read my machine. Part 1 is the context files loaded every session (machine rules, repo
AGENTS.md, the translation project README). Part 2 is every installed skill: "principles" is the
always-on router naming which skill to load at each moment; "pathfinder" turns a vague problem into an
approved design before any build; the rest are the skills the router points to.

Reading notes: paths like /home/ubuntu/..., scripts, "pi", "pstack", EXP-/CATCH- ids are my own setup
and records; you can't open them. Treat them as examples. Not included: my chat memory, scripts, hooks,
long source/evidence logs. This file is rebuilt automatically from the live files."""]
    parts.append("\n\n########## PART 1: CONTEXT FILES ##########")
    for title, p in CONTEXT:
        if p.is_file():
            parts.append(section(title, p))
    parts.append("\n\n########## PART 2: SKILLS ##########")
    for d in skill_dirs():
        parts.append(section("SKILL", d / "SKILL.md"))
        refs = d / "references"
        if refs.is_dir():
            for r in sorted(refs.glob("*.md")):
                if r.name not in SKIP_REFS:
                    parts.append(section("REFERENCE", r))
    out = pathlib.Path(out)
    tmp = out.with_suffix(".tmp")
    tmp.write_text("".join(parts))
    tmp.replace(out)


if __name__ == "__main__":
    main(sys.argv[1])
