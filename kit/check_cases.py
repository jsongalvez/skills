#!/usr/bin/env python3
"""The case gate: a travelling rule carries the case that taught it, pinned to a record.

Usage: python3 kit/check_cases.py [--root DIR] [--records ROOT ...]
Exit: 0 every case checks out; 1 a fault, named `<rule>: <field>`; 2 the configuration
cannot be read.

Why this exists (design.md §4.1 R2-D, §8.1 stage 3; review.md §1.2 C-CASE, RV-CL-007/008/
009/031/051): a lesson that travels as a rule line without the case that taught it is a
rule a future lead cannot judge — it cannot tell why the rule exists or when it stopped
applying. `kit/rules.json` carries the case (seven content fields and the trace under
them), `kit/render_rules.py` renders it to `kit/cases/<id>.md` and the pointer on every
rule line, and this check holds the rendered copy and the trace to the register:

  (a) every travelling rule (a `home` that is a path in this repo, not `kit/rules.json`,
      not under `archive/`) carries a case object with all eleven fields non-empty;
  (b) `case: "unearned"` fails: a rule with no earning record is reconciled or retired,
      never shipped with a placeholder (the design's AM-3 passed it; the review reversed
      that, and the review wins);
  (c) the `record` resolves under `cases.roots` (kit/config.json; `--records` adds a
      root), is tracked by git in its clone, its worktree copy is the index copy the
      check read (a record the same commit adds or updates is committed by that commit;
      a worktree-only edit is not), and is not one of the rule's own home files — the
      record is the raw trace underneath the case, not a second copy of the rule;
  (d) `origin` is the record's own id: a JSON record's `id`, or a label that appears in
      any other versioned file;
  (e) `sha` is sha256 of the record's bytes and `quote` is a verbatim single-line
      substring of its text — a record that changes under a case is a red build, so a
      corrected record cannot leave a stale case behind;
  (f) the rendered `kit/cases/<id>.md` is present and each home carries its
      `> case: kit/cases/<id>.md` pointer (in a `.py` home, `# > case: …`);
  (g) the unearned set CD-206 counted at 6f0bb08 (17 live kit rules) has, for each id,
      either a case with a record or a retirement (every home under `archive/` and `ARCH`
      in `placement`) — the register is the gate's pin, so a rule cannot leave the set by
      being forgotten;
  (h) a file under `kit/cases/` names a rule that is in the register;
  (i) a record is a frozen kind: a `records/*.json`, a `tests/fixtures/` file, or a
      `kit/origins/` file. A case pinned to living code is a `record-kind` fault: the
      record under a case is read as immutable, and source that is expected to change
      turns every fix to it into a red gate — that is how ee8bba8 and ffc735f landed
      with `--no-verify` — so the finding is frozen as a dated origin note, a fixture or
      a record, and the case pins that (F-PIN, FC-021).

A record's `record` path is relative to a `cases.roots` entry (`..` in this project:
the kit sits beside its project clones). Where a root does not exist beside the subject
(`--root` is a materialised index, which has no siblings), the root is taken from this
script's own checkout; a record that resolves under neither is a FAIL naming the rule —
a pin that cannot be reached is red, never green. A record the subject itself holds (the
`.` root) is versioned against this checkout for the same reason: a materialised index is
not a clone, and its versioning state is the clone's.

Stdlib only, no network.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from gitenv import git_env

KIT = Path(__file__).resolve().parent.parent
CASE_DIR = "kit/cases"
FIELDS = ("situation", "done", "why", "rejected", "failed", "verdict", "scope")
TRACE = ("origin", "record", "sha", "quote")
CASE_KEYS = FIELDS + TRACE
SHA = re.compile(r"^[0-9a-f]{64}$")
# The only places a case may pin: a frozen record cannot change under it. Living code
# changes by design, so a case pinned to it is a gate every fix trips (F-PIN, FC-021).
FROZEN_JSON_DIR = "records"
FROZEN_DIRS = (("tests", "fixtures"), ("kit", "origins"))
MARKER = "> case: "
PY_MARKER = "# > case: "
# CD-206's snapshot (accept/sl3.py pins the same commit): the unearned set is derived
# there, not typed here, so a register edit cannot quietly shrink it.
BASE = "6f0bb08"
RULE_BULLET = r"\s*- \*\*{id}\*\*(?:\s|$)"


def git(*args, root):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=git_env(root))


def load(root, name):
    path = Path(root) / name
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"FAIL: {path}: cannot read it ({exc})")


def entries_of(data):
    rules = data.get("rules", []) if isinstance(data, dict) else data
    if not isinstance(rules, list):
        raise SystemExit("FAIL: kit/rules.json holds no list of rules")
    return rules


def split_one(home):
    """(scope, project, path, block) — the same parse render_rules.py uses."""
    home = str(home).strip()
    if not home:
        return ("none", "", "", "")
    if home == "kit/rules.json":
        return ("author", "", home, "")
    if ":" in home:
        project, rest = home.split(":", 1)
        path, _, block = rest.partition("#")
        return ("project", project, path, block)
    path, _, block = home.partition("#")
    return ("kit", "", path, block)


def home_strings(entry):
    home = entry.get("home", "")
    return [str(h) for h in home] if isinstance(home, list) else [str(home)]


def homes(entry):
    return [split_one(h) for h in home_strings(entry)]


def is_travelling(entry):
    return any(scope == "kit" and path and not path.startswith("archive/")
               for scope, _p, path, _b in homes(entry))


def is_retired(entry):
    """Archived, not deleted: every home under archive/ and ARCH in `placement`."""
    got = homes(entry)
    return (bool(got) and all(scope == "kit" and path.startswith("archive/")
                              for scope, _p, path, _b in got)
            and "ARCH" in str(entry.get("placement", "")))


def unearned(entry):
    return bool(re.search(r"no earning record", json.dumps(entry, ensure_ascii=False), re.I))


def live_kit_rule(entry):
    got = [scope for scope, *_ in homes(entry)]
    return is_travelling(entry) or (bool(got) and set(got) == {"author"})


def pinned_unearned():
    """The 17 CD-206 counted at 6f0bb08, derived from that commit's register."""
    shown = git("show", f"{BASE}:kit/rules.json", root=KIT)
    if shown.returncode:
        return None, f"{KIT} has no {BASE} (the unearned set cannot be derived)"
    try:
        rules = entries_of(json.loads(shown.stdout))
    except json.JSONDecodeError as exc:
        return None, f"{BASE}:kit/rules.json does not parse ({exc})"
    return [str(e.get("id")) for e in rules if unearned(e) and live_kit_rule(e)], ""


def roots_of(root, config, extra):
    """Absolute case roots: the config's, resolved against the subject then this checkout."""
    found = []
    for entry in list(config.get("roots") or []) + list(extra):
        raw = os.path.expanduser(str(entry))
        candidates = [Path(raw)] if Path(raw).is_absolute() else [Path(root) / raw,
                                                                 KIT / raw]
        chosen = next((c for c in candidates if c.is_dir()), candidates[0])
        found.append((chosen.resolve(), str(entry)))
    return found


def resolve(record, roots):
    """The record file for one `record` path, or None.

    A path is relative to a root (`<root>/<record>`). An MT clone that is named
    differently in a build than in the live layout (`litmt` beside `skills`, where the
    record says `Literary-MT-Research/...`) resolves by the rest of the path under a
    sibling of the kit root: the sha in the case pins which file was read, so a wrong
    sibling cannot pass silently.
    """
    record = str(record or "")
    if not record:
        return None
    for base, _raw in roots:
        candidate = base / record
        if candidate.is_file():
            return candidate.resolve()
    _head, _, tail = record.partition("/")
    if tail:
        for sibling in sorted((KIT.parent).iterdir()) if KIT.parent.is_dir() else []:
            candidate = sibling / tail
            if sibling.is_dir() and candidate.is_file():
                return candidate.resolve()
    return None


def clone_of(path):
    """(clone root, path inside it) for the git repository that holds `path`."""
    path = Path(path).resolve()
    for base in [path.parent, *path.parents]:
        if (base / ".git").exists():
            return base, path.relative_to(base).as_posix()
    return None, ""


def versioned(path, subject=None):
    """("", "") when the record is tracked and unmodified, else (why, clone name).

    `--root` may be a materialised copy of the kit's index (ci.py's `kit-index`
    subject). The copy has no `.git`, and its versioning state is this checkout's, so a
    record that lands under it is read back from the kit's own tree at the same path —
    the rule `roots_of` already applies to a root with no sibling beside the subject.
    """
    path = Path(path)
    if subject is not None and clone_of(path)[0] is None:
        try:
            rel_to_subject = path.resolve().relative_to(Path(subject).resolve())
        except ValueError:
            rel_to_subject = None
        if rel_to_subject is not None and (KIT / rel_to_subject).is_file():
            path = KIT / rel_to_subject
    root, rel = clone_of(path)
    if not root:
        return f"{path} is not inside a git clone", ""
    if git("rev-parse", "--git-dir", root=root).returncode:
        return f"{root.name} is not a git repository", root.name
    if git("ls-files", "--error-unmatch", "--", rel, root=root).returncode:
        return f"{root.name}/{rel} is not tracked by git", root.name
    # The index is the subject: a record staged by the commit being checked is the bytes
    # that commit freezes (its `sha` pins them), while a worktree-only edit is a record
    # the case did not read. `git status` would call both dirty and so refused every
    # commit that added a record under its own case (ee8bba8, ffc735f: --no-verify).
    if git("diff", "--quiet", "--", rel, root=root).returncode:
        return f"{root.name}/{rel} is modified in its worktree", root.name
    return "", root.name


def frozen_kind(record):
    """True when a `record` path names a frozen kind (the only kinds a case may pin).

    `records/*.json`, a file under `tests/fixtures/`, or a file under `kit/origins/`.
    The test is on the path, not on the bytes: immutability is a property of where the
    record lives, so it holds before the file is read and for a record the same commit
    adds.
    """
    parts = [part for part in str(record or "").replace("\\", "/").split("/") if part]
    if not parts:
        return False
    if parts[-1].endswith(".json") and len(parts) > 1 and parts[-2] == FROZEN_JSON_DIR:
        return True
    return any(tuple(parts[at:at + 2]) in FROZEN_DIRS for at in range(len(parts) - 1))


def block_body(text, block):
    begin = re.search(rf"<!-- kit:rules:begin id={re.escape(block)} -->", text)
    if not begin:
        return None
    end = text.find("<!-- kit:rules:end -->", begin.end())
    return text[begin.end():len(text) if end < 0 else end]


def pointer(rule_id, py_file=False):
    return (PY_MARKER if py_file else MARKER) + f"{CASE_DIR}/{rule_id}.md"


def project_file(project, path, block, roots):
    """The file behind a `<project>:<path>` home, found under a case root.

    The kit does not know where a project's clone lives, so the clone is derived from
    the artefact: a directory under a configured root that holds `path`, and the block
    the home names when it names one. A directory whose own name matches the project
    wins; one candidate otherwise. None means the home cannot be reached from this
    checkout, which the caller prints rather than passing silently.
    """
    candidates = []
    for base, _raw in roots:
        if not base.is_dir():
            continue
        for child in sorted(base.iterdir()):
            target = child / path
            if not child.is_dir() or not target.is_file():
                continue
            if block and f'id={block} ' not in target.read_text(encoding="utf-8",
                                                                errors="replace"):
                continue
            candidates.append((child, target))
    if not candidates:
        return None
    named = str(project).lower()
    for child, target in candidates:
        stem = child.name.lower().replace("-", "").replace("_", "")
        if stem == named.replace("-", "").replace("_", "") or named.startswith(stem):
            return target
    return candidates[0][1] if len({c[1] for c in candidates}) == 1 else None


def pointer_problems(entry, root, roots, unchecked):
    """Every home of one rule that does not carry its rendered pointer line."""
    rule_id = str(entry["id"])
    problems = []
    for scope, project, path, block in homes(entry):
        if scope == "kit" and path.startswith("archive/"):
            continue
        if scope not in ("kit", "project"):
            continue
        if scope == "kit":
            target = Path(root) / path
            if not target.is_file():
                problems.append((rule_id, f"home {path} does not exist"))
                continue
        else:
            found = project_file(project, path, block, roots)
            if found is None:
                unchecked.append(f"{project}:{path}#{block or ''}".rstrip("#"))
                continue
            target = found
        want = pointer(rule_id, py_file=target.suffix == ".py")
        text = target.read_text(encoding="utf-8", errors="replace")
        if not block:
            if not any(line.strip() == want for line in text.splitlines()):
                problems.append((rule_id, f"pointer ({path} has no '{want}' line)"))
            continue
        body = block_body(text, block)
        if body is None:
            problems.append((rule_id, f"pointer ({path}#{block} names no block)"))
            continue
        lines = body.splitlines()
        hit = False
        pattern = re.compile(RULE_BULLET.format(id=re.escape(rule_id)))
        for number, line in enumerate(lines):
            if not pattern.match(line):
                continue
            if want in line:
                hit = True
                break
            tail = []
            for nxt in lines[number + 1:]:
                if nxt.strip() and not nxt.startswith("  "):
                    break
                if nxt.strip():
                    tail.append(nxt.strip())
            if tail and tail[-1] == want:
                hit = True
                break
        if not hit:
            problems.append((rule_id, f"pointer ({path}#{block} bullet ends without "
                                      f"'{want}')"))
    return problems


def check_case(entry, root, roots, unchecked=None):
    """Every (rule id, fault) for one entry's case, in the contract's order."""
    unchecked = [] if unchecked is None else unchecked
    rule_id = str(entry.get("id"))
    value = entry.get("case")
    if not isinstance(value, dict):
        what = "unearned" if value == "unearned" else f"case is {type(value).__name__}"
        return [(rule_id, what)]
    out = [(rule_id, f"{key}") for key in CASE_KEYS
           if not isinstance(value.get(key), str) or not value.get(key, "").strip()]
    if out:
        return out
    if "\n" in value["quote"]:
        out.append((rule_id, "quote (not one line)"))
    if not SHA.match(value["sha"]):
        out.append((rule_id, "sha (not 64 hex characters)"))
    if not frozen_kind(value["record"]):
        out.append((rule_id, f"record-kind ({value['record']} is living code; a record is "
                             "a records/*.json, a tests/fixtures/ file or a kit/origins/ "
                             "file)"))
    record = resolve(value["record"], roots)
    if record is None:
        return out + [(rule_id, f"record ({value['record']} is not under any cases.roots)")]
    text = record.read_text(encoding="utf-8", errors="replace")
    declared = ""
    try:
        data = json.loads(text)
        declared = str(data.get("id", "")) if isinstance(data, dict) else ""
    except json.JSONDecodeError:
        declared = ""
    if declared:
        if value["origin"] != declared:
            out.append((rule_id, f"origin ({value['origin']} is not the record's id "
                                 f"{declared})"))
    elif value["origin"] not in text:
        out.append((rule_id, f"origin ({value['origin']} does not appear in "
                             f"{value['record']})"))
    got = hashlib.sha256(record.read_bytes()).hexdigest()
    if SHA.match(value["sha"]) and got != value["sha"]:
        out.append((rule_id, f"sha (the record hashes to {got[:12]}, not "
                             f"{value['sha'][:12]})"))
    if value["quote"] not in text:
        out.append((rule_id, f"quote (not a verbatim substring of {value['record']})"))
    why, clone = versioned(record, root)
    if why:
        out.append((rule_id, f"record ({why})"))
    own = set()
    for scope, _project, path, _block in homes(entry):
        if scope in ("kit", "project") and path:
            own.add(path)
    head, _, tail = str(value["record"]).partition("/")
    for candidate in {str(value["record"]), tail, f"{head}/{tail}"}:
        if candidate and candidate in own:
            out.append((rule_id, f"record (the case quotes one of the rule's own home "
                                 f"files: {candidate})"))
    case_file = Path(root) / CASE_DIR / f"{rule_id}.md"
    if not case_file.is_file():
        out.append((rule_id, f"file ({CASE_DIR}/{rule_id}.md is missing)"))
    else:
        body = case_file.read_text(encoding="utf-8", errors="replace")
        if MARKER + value["quote"] not in body:
            out.append((rule_id, "file (the rendered file does not carry its quote line)"))
    out += pointer_problems(entry, root, roots, unchecked)
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="the case gate (SL-3)")
    parser.add_argument("--root", default=str(KIT),
                        help="the kit tree to check (default: this checkout)")
    parser.add_argument("--records", action="append", default=[], metavar="ROOT",
                        help="add a cases.roots entry (repeatable)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    rules = entries_of(load(root, "kit/rules.json"))
    config = load(root, "kit/config.json")
    cases = config.get("cases") if isinstance(config, dict) else None
    if not isinstance(cases, dict) or not isinstance(cases.get("roots"), list):
        print("FAIL: kit/config.json has no cases.roots list: the pins cannot be checked, "
              "and a check that cannot check is red, not green")
        return 2
    roots = roots_of(root, cases, args.records)
    if not roots:
        print("FAIL: cases.roots is empty: the records cannot be reached")
        return 2
    print("cases: roots " + ", ".join(f"{raw}" for _path, raw in roots))

    faults, unchecked = [], []
    for entry in rules:
        if is_travelling(entry):
            faults += check_case(entry, root, roots, unchecked)
    for entry in rules:
        if entry.get("case") == "unearned" and not is_travelling(entry):
            faults.append((str(entry.get("id")), "unearned"))

    pinned, why = pinned_unearned()
    if pinned is None:
        faults.append(("-", f"pinned ({why})"))
    else:
        by_id = {str(e.get("id")): e for e in rules}
        for rule_id in pinned:
            entry = by_id.get(rule_id)
            if entry is None:
                faults.append((rule_id, "pinned (deleted from the register; retirement "
                                        "is archived, not deleted)"))
            elif is_retired(entry):
                continue
            elif not isinstance(entry.get("case"), dict):
                faults.append((rule_id, "pinned (neither a case nor a retirement)"))
            else:
                faults += check_case(entry, root, roots, unchecked)
        print(f"cases: {len(pinned)} unearned at {BASE} checked for a case or a retirement")

    case_dir = root / CASE_DIR
    known = {str(e.get("id")) for e in rules}
    if case_dir.is_dir():
        for path in sorted(case_dir.glob("*.md")):
            if path.name != "INDEX.md" and path.stem not in known:
                faults.append((path.stem, f"file ({CASE_DIR}/{path.name} names no rule "
                                          "in the register)"))
    travelled = [e for e in rules if is_travelling(e)]
    with_case = [e for e in travelled if isinstance(e.get("case"), dict)]
    print(f"cases: {len(with_case)}/{len(travelled)} travelling rules carry a case, "
          f"{len(travelled) - len(with_case)} without")
    if unchecked:
        print(f"cases: {len(unchecked)} project home(s) not reachable from this checkout "
              f"(render with --project to check them): {', '.join(sorted(set(unchecked)))}")
    if faults:
        seen = []
        for rule_id, what in faults:
            line = f"{rule_id}: {what}"
            if line not in seen:
                seen.append(line)
        for line in seen:
            print(f"FAIL {line}")
        print(f"{len(seen)} case fault(s)")
        return 1
    print(f"OK: {len(with_case)} case(s) pinned to their records")
    return 0


if __name__ == "__main__":
    sys.exit(main())
