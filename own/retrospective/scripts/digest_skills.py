"""Skill opens and pathfinder cues for digest.py: counts only.

Whether a skill's moment came up and whether its steps were followed is the reviewer's
judgement (SKILL.md, skills health); this only lists who opened which SKILL.md, and where.
An open is a read tool call on a SKILL.md path (direct or inside a codemode script, kept
only when its result shows it), pi's /skill:<name> expansion, or Claude
Code's Skill tool. A skill is keyed by its directory's name, as in the settings list.
"""
import collections
import fnmatch
import glob
import json
import os
import re

from digest_logs import short, ts_of


def braces(s):
    """Shell-style brace expansion: 'a/{b,c}' -> ['a/b', 'a/c'] (nested braces too)."""
    m = re.search(r"\{([^{}]*,[^{}]*)\}", s)
    if not m:
        return [s]
    return [x for alt in m.group(1).split(",") for x in braces(s[:m.start()] + alt + s[m.end():])]


def installed(settings):
    """Skill dirs from a pi settings.json 'skills' list, or None if it cannot be read. Entries are paths or
    globs with brace expressions; a '!' entry excludes what it matches (retro 2026-12-05 AM-4: a literal
    '{charter,climb,...}' row was listed as a skill)."""
    try:
        d = json.load(open(os.path.expanduser(settings)))
    except (OSError, ValueError):
        return None
    keep, drop = [], []
    for s in d.get("skills") or []:
        if not isinstance(s, str) or not s.strip("!"):
            continue
        for pat in braces(os.path.expanduser(s.lstrip("!"))):
            pat = os.path.normpath(pat)
            if s.startswith("!"):
                drop.append(pat)
            elif glob.has_magic(pat):
                keep += sorted(p for p in glob.glob(pat) if os.path.isdir(p))
            else:
                keep.append(pat)
    out = []
    for p in keep:
        if p not in out and not any(fnmatch.fnmatchcase(p, x) for x in drop):
            out.append(p)
    return out


def counted(how):
    """An open the log shows the model received; 'unseen' reads are listed, not counted."""
    return not how.endswith("unseen")


def cue_firings(path, since, until):
    """Times the pi-cue hook logged a firing in the window, or None if no log."""
    try:
        fh = open(os.path.expanduser(path))
    except OSError:
        return None
    out = []
    with fh:
        for raw in fh:
            try:
                t = ts_of(json.loads(raw).get("at"))
            except (ValueError, AttributeError):
                continue
            if t and since <= t < until:
                out.append(t)
    return out


def skill_name(path):
    return os.path.basename(os.path.dirname(os.path.normpath(path))) or path


def section(procs, names, settings, cue_log, since, until):
    dirs = installed(settings) if settings else None
    opens = collections.defaultdict(list)  # skill name -> ["P3:120", ...]
    for p in procs:
        for n, _, path, how in p.skill_reads:
            opens[skill_name(path)].append((f"{names[id(p)]}:{n}" + ("" if how == "read" else f" ({how})"), counted(how)))
    out = ["## Skills: SKILL.md opens (counts only; judge moment, use and steps from the logs)", ""]
    if dirs is None:
        out.append(f"No skills list read from `{settings}`; only opened skills are listed.")
        dirs = []
    else:
        out.append(f"Installed ({len(dirs)}, from `{short(settings)}`); an open is a read of its SKILL.md "
                   "(tagged: bash = maybe partial; partial = offset/limit; codemode = a tools.read in a codemode "
                   "script, confirmed by its output), a /skill: expansion or a Skill tool call. 'unseen' reads "
                   "(failed, no result, or output never returned to the model) are listed but not counted.")
    out += ["", "| skill | opens | processes | where |", "|---|---|---|---|"]
    rows = [(skill_name(os.path.join(d, "SKILL.md")), True) for d in dirs]
    rows += [(k, False) for k in sorted(opens) if k not in {r[0] for r in rows}]
    for name, inst in rows:
        hits = opens.get(name, [])
        ok = [h for h, c in hits if c]
        procs_n = len({h.split(":")[0] for h in ok})
        where = ", ".join(h for h, _ in hits[:20]) + (" …" if len(hits) > 20 else "")
        out.append(f"| {name}{'' if inst else ' (not installed)'} | {len(ok)} | {procs_n} | {where or '-'} |")

    fired = cue_firings(cue_log, since, until) if cue_log else None
    out += ["", "Pathfinder cue (pi-cue hook): " + (f"no log at `{cue_log}`" if fired is None else
                                                    f"{len(fired)} firings in `{short(cue_log)}`") + "."]
    for p in procs:
        if not p.cues:
            continue
        marks = [c for c, _ in p.cues] + [float("inf")]
        reads = [n for n, _, path, how in p.skill_reads if skill_name(path) == "pathfinder" and counted(how)]
        followed = sum(any(a < r < b for r in reads) for a, b in zip(marks, marks[1:]))
        out.append(f"- {names[id(p)]}: {len(p.cues)} cues in the log, {followed} followed by a pathfinder open "
                   f"before the next cue (cue lines {', '.join(str(c) for c, _ in p.cues[:10])})")
    return out
