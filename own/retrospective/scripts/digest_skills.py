"""Skill opens for digest.py: counts only.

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

from digest_logs import short


def braces(s):
    """Shell-style brace expansion: 'a/{b,c}' -> ['a/b', 'a/c'] (nested braces too)."""
    m = re.search(r"\{([^{}]*,[^{}]*)\}", s)
    if not m:
        return [s]
    return [x for alt in m.group(1).split(",") for x in braces(s[:m.start()] + alt + s[m.end():])]


def installed(settings):
    """Skill dirs from a pi settings.json 'skills' list, or None if it cannot be read. Entries are paths or
    globs with brace expressions; a '!' entry excludes what it matches (seen: a literal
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


def library():
    """The skills shipped beside this one, so a skill nobody opened still gets a row saying 0."""
    own = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
    return [os.path.dirname(p) for p in sorted(glob.glob(os.path.join(own, "*", "SKILL.md")))]


def skill_name(path):
    return os.path.basename(os.path.dirname(os.path.normpath(path))) or path


def section(procs, names, settings):
    dirs = installed(settings) if settings else library()
    opens = collections.defaultdict(list)  # skill name -> ["P3:120", ...]
    for p in procs:
        for n, _, path, how in p.skill_reads:
            opens[skill_name(path)].append((f"{names[id(p)]}:{n}" + ("" if how == "read" else f" ({how})"), counted(how)))
    out = ["## Skills: SKILL.md opens (counts only; judge moment, use and steps from the logs)", ""]
    if dirs is None:
        out.append(f"No skills list read from `{settings}`; only opened skills are listed.")
        dirs = []
    else:
        out.append(f"Installed ({len(dirs)}, from `{short(settings or 'this library')}`); an open is a read of its SKILL.md "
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
    return out
