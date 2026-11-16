#!/usr/bin/env python3
"""The kit's single entry point: the caller that runs every check (design-v2.md §4.2, C0).

Usage:
  python3 kit/ci.py --profile commit|push [--root <repo>]
  python3 kit/ci.py --print-rev

A check that nothing runs is a template (F-NO-CALLER, local-minimum §3). `CHECKS`
below is the run list: the versioned hooks `kit/hooks/pre-commit` and
`kit/hooks/pre-push` call this script, and a check that is not in the list is an
audit failure (C2). Stage 1's list held the one check that proved it had no caller;
stage 2 adds the rule register (render, audit, claims). Both profiles still run every
check, because every check in the list is fast.

What it follows (design-v2 §4.2):
- The subject is the **staged index**, not the working tree: a dirty tree never
  blocks an unrelated commit (DV-004). A `designs` check reads each staged design
  file from the index (`git show :path`), so a partially staged file is judged by
  what will be committed. A `kit-index` check reads a materialised copy of the kit's
  whole index (`git checkout-index -a --prefix=<tmp>`), so a rule block edited and
  staged is caught before the commit — and a rule block edited in the worktree only
  is not (the index is the subject).
- It prints the kit sha and appends one JSON line
  `{ts, kit_sha, kit_dirty, checks[]}` to `<root>/.kit/runs.jsonl`, so a run
  records the revision it read (C3). The log is ignored by `.gitignore`, so a run
  never dirties a tree.
- A dirty kit is **unverifiable** (non-zero), not merely labelled — except when the
  kit is the repository being committed, where the staged index is the subject.
- A check that crashes is reported as `FAIL <check>` with rc 1, never as a traceback
  in the runner (BS1-008): every check runs in a subprocess, and a check that cannot
  even be asked its question (the ledger detector) is a failed check, not an import
  error that takes the whole commit down.
- Stdlib only, no network (design-v2 §4.1, constraint 13).

Exit codes: 0 every check passed; 1 a check failed; 3 the kit is dirty, so the run
cannot be pinned to a revision.
"""
import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
PROFILES = ("commit", "push")
# The run list (design-v2 §4.2): (check name, script under kit/, mode arguments, subject).
# `designs` = each staged design.md/pathfinder.md of the repository being committed;
# `kit-index` = the kit's own index, materialised. Every later stage adds its check
# here and nowhere else; a check that is not here is an audit failure (C2).
CHECKS = [
    ("design-ledger", "check_design.py", ["--constraints"], "designs"),
    ("design-tags", "check_design.py", [], "designs"),
    ("rules-render", "render_rules.py", ["--check"], "kit-index"),
    ("rules-audit", "check_rules.py", ["--audit"], "kit-index"),
    ("rules-claims", "check_claims.py", [], "kit-index"),
]
DESIGNS = ("design.md", "pathfinder.md")
TRACEBACK = "Traceback (most recent call last)"


def git(*args, root):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def kit_sha():
    return git("rev-parse", "--short", "HEAD", root=KIT).stdout.strip()


def kit_dirty():
    """True when the kit's worktree differs from its index.

    Untracked files do not count: they are not part of the revision, and a stray
    note in the kit must not block a project's commit — the defect that gets a hook
    hated and then bypassed (DV-004). `.kit/runs.jsonl` is ignored by `.gitignore`,
    so a run never dirties a tree.
    """
    out = git("status", "--porcelain", "--untracked-files=no", root=KIT).stdout
    return any(len(line) > 1 and line[1] != " " for line in out.splitlines())


def staged_paths(root):
    """Paths staged for the commit at root, deletions excluded, in index order."""
    out = git("diff", "--cached", "--name-only", "--diff-filter=d", "-z", root=root).stdout
    return [path for path in out.split("\0") if path]


def staged_text(root, rel):
    """The staged content of one path: what the commit will write, not the disk."""
    return git("show", ":" + rel, root=root).stdout


def materialise(root, rels, tmp):
    """Write each staged blob under tmp at the same path; return [(rel, path)]."""
    pairs = []
    for rel in rels:
        dest = Path(tmp, rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(staged_text(root, rel), encoding="utf-8")
        pairs.append((rel, dest))
    return pairs


def kit_index(tmp):
    """A materialised copy of the kit's index, or None when git refuses."""
    dest = Path(tmp, "kit-index")
    dest.mkdir(parents=True, exist_ok=True)
    proc = git("checkout-index", "-a", f"--prefix={dest}/", root=KIT)
    if proc.returncode:
        return None
    return dest


def unreadable(out):
    """True when a check died with a traceback rather than reporting a verdict."""
    return TRACEBACK in out


def run_check(script, modes, extra, path=None):
    """Run one check from the run list; (return code, output)."""
    cmd = [sys.executable, str(KIT / "kit" / script), *modes, *extra]
    if path is not None:
        cmd.append(str(path))
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return 1, f"timeout after 120s: {' '.join(cmd)}"
    return proc.returncode, proc.stdout + proc.stderr


def has_constraints(script, path):
    """True when the file keeps a ledger; asked from a subprocess (BS1-008)."""
    code, out = run_check(script, ["--has-constraints"], [], path)
    answer = out.strip().splitlines()[-1] if out.strip() else ""
    if code or answer not in ("yes", "no"):
        return None, out.strip()
    return answer == "yes", ""


def append_run(root, record):
    log = Path(root) / ".kit" / "runs.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def report(name, script, rel, out):
    """Print one failed check, keeping a crashed check to one line (BS1-008)."""
    print(f"FAIL {name} {rel}")
    lines = out.replace(str(KIT) + os.sep, "").rstrip().splitlines()
    if unreadable(out):
        print(f"  (the check crashed; run it directly: python3 kit/{script})")
        print("  " + (lines[-1][:200] if lines else "no output"))
        return
    for line in lines[:20]:
        print(f"  {line}")
    if len(lines) > 20:
        print(f"  … ({len(lines) - 20} more line(s); run the check directly)")


def main(argv=None):
    parser = argparse.ArgumentParser(description="the kit's check runner (design-v2 §4.2)")
    parser.add_argument("--profile", choices=PROFILES,
                        help="commit runs before the commit, push before the push")
    parser.add_argument("--root", help="the repository being committed or pushed (default: cwd)")
    parser.add_argument("--print-rev", action="store_true",
                        help="print the kit sha and exit")
    args = parser.parse_args(argv)
    if args.print_rev:
        print(kit_sha())
        return 0
    if not args.profile:
        parser.error("--profile is required (or --print-rev)")

    root = Path(args.root or os.getcwd()).resolve()
    sha, dirty = kit_sha(), kit_dirty()
    print(f"kit {sha}{' (dirty)' if dirty else ''} — profile {args.profile}, root {root}")
    if git("rev-parse", "--git-dir", root=root).returncode:
        print(f"FAIL root {root} is not a git repository")
        return 1

    tmp = Path(tempfile.mkdtemp(prefix="kit-ci-"))
    failed, unverifiable, results = False, False, []
    try:
        if dirty and root != KIT:
            print("UNVERIFIABLE: the kit has uncommitted changes, so this run is not "
                  f"pinned to a revision. Commit or stash them in {KIT}.")
            unverifiable = True
        else:
            designs = [p for p in staged_paths(root) if Path(p).name in DESIGNS]
            pairs = materialise(root, designs, tmp)
            index = kit_index(tmp)
            for name, script, modes, subject in CHECKS:
                if not (KIT / "kit" / script).is_file():
                    print(f"FAIL {name} kit/{script} (named in the run list, missing)")
                    results.append({"check": name, "files": [], "failed": [f"kit/{script}"]})
                    failed = True
                    continue
                files, bad = [], []
                if subject == "designs":
                    targets = pairs
                    if "--constraints" in modes:
                        kept = []
                        for rel, path in targets:
                            if path.name != "design.md":
                                continue
                            ledger, detail = has_constraints(script, path)
                            if ledger is None:
                                print(f"FAIL {name} {rel} (the ledger detector crashed)")
                                for line in detail.splitlines()[-1:]:
                                    print(f"  {line[:200]}")
                                bad.append(rel)
                                failed = True
                                continue
                            if ledger:
                                kept.append((rel, path))
                        targets = kept
                    for rel, path in targets:
                        code, out = run_check(script, modes, [], path)
                        files.append(rel)
                        if code:
                            bad.append(rel)
                            failed = True
                            report(name, script, rel, out)
                elif subject == "kit-index":
                    files = ["kit index"]
                    if index is None:
                        print(f"FAIL {name} (git could not materialise the kit index)")
                        bad.append("kit index")
                        failed = True
                    else:
                        code, out = run_check(script, modes, ["--root", str(index)])
                        if code:
                            bad.append("kit index")
                            failed = True
                            report(name, script, "kit index", out)
                else:
                    print(f"FAIL {name} subject {subject!r} is not designs|kit-index")
                    failed = True
                results.append({"check": name, "files": files, "failed": bad})
                print(f"{name}: {len(files)} subject(s), {len(bad)} failed")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    append_run(root, {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "kit_sha": sha,
        "kit_dirty": dirty,
        "checks": results,
    })
    return 3 if unverifiable else 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
