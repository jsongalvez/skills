#!/usr/bin/env python3
"""Run every `lookup:<key>` the kit's markdown names — derived keys, never a hand list.

Usage: python3 kit/check_lookups.py [--root DIR]
Exit: 0 every key is live; 1 unknown, orphan, empty output, an unresolvable path or a
dead command; 2 the registry is missing or unreadable.

Why this exists (design-v2 C5, RV-012, RV-025, DV-007): kit text used to state machine
facts — a version, a path that exists on one machine — and every one of them went stale
silently. A fact the text needs is now a named key: the text says `lookup:<key>` and
`kit/lookups.json` holds the one command that answers it. Both directions fail:

  unknown key      the text names a key the registry has no command for;
  orphan key       the registry has a command no text names (an entry nothing reads);
  empty output     the command succeeds and says nothing, which is not an answer;
  unresolvable path  the command names a `~/` token that does not resolve here;
  dead command     the command exits non-zero.

A key is [a-z0-9][a-z0-9-]*. Every key's command runs under `sh -c` and counts as live
only when it exits 0 and prints a non-empty first line. A run that derives zero keys
exits 1 with the sentence `no keys derived`: a check that has never failed cannot be
distinguished from one that never ran.

Output: `<key> @ <file>:<line> -> rc=<n> out=<first line>` per key, then
`<N> key(s) derived`. Stdlib only, no network.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
SKIP = {".git", "archive", "vendor", ".kit"}
KEY = re.compile(r"lookup:([a-z0-9][a-z0-9-]*)")
KEY_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
PATH_TOKEN = re.compile(r"~/[A-Za-z0-9._@+]")
FAIL_WORDS = ("unknown key", "orphan key", "empty output", "unresolvable path")


class RegistryError(Exception):
    """A registry file that cannot be read: exit 2, naming the file."""


def markdown_files(root):
    root = Path(root)
    for path in sorted(root.rglob("*.md")):
        if SKIP & set(path.relative_to(root).parts):
            continue
        yield path


def sites(root):
    """{key: ["file:line", ...]} for every `lookup:<key>` in the kit's markdown."""
    found = {}
    for path in markdown_files(root):
        rel = path.relative_to(root).as_posix()
        for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for key in KEY.findall(line):
                found.setdefault(key, []).append(f"{rel}:{number}")
    return found


def registry(root):
    """({key: command}, {key: line number}) from the kit's lookups.json."""
    path = Path(root) / "kit" / "lookups.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise RegistryError(f"{path}: cannot read the lookup registry: {exc}")
    except json.JSONDecodeError as exc:
        raise RegistryError(f"{path}: not valid JSON ({exc})")
    if not isinstance(data, dict):
        raise RegistryError(f"{path}: the lookup registry is not a JSON object")
    lines, command_of = {}, {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        found = re.match(r'\s*"([a-z0-9][a-z0-9-]*)":', line)
        if found:
            lines.setdefault(found.group(1), number)
    for key, command in data.items():
        if not isinstance(key, str) or not KEY_NAME.fullmatch(key):
            raise RegistryError(f"{path}:{lines.get(key, 1)}: {key!r} is not a lookup key "
                               "([a-z0-9][a-z0-9-]*)")
        if not isinstance(command, str) or not command.strip():
            raise RegistryError(f"{path}:{lines.get(key, 1)}: {key!r} has no command string")
        command_of[key] = command
    return command_of, lines


def unresolvable(command):
    """The first `~/` token of a command that does not resolve here, or ''."""
    for match in PATH_TOKEN.finditer(command):
        start = match.start()
        end = start
        while end < len(command) and command[end] not in " \t\"'`),;]}>|":
            end += 1
        token = command[start:end].rstrip(".,;:!?")
        if not Path(os.path.expanduser(token)).exists():
            return token
    return ""


def run(command):
    try:
        proc = subprocess.run(["sh", "-c", command], capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        return 124, "", "timeout after 60s"
    return proc.returncode, proc.stdout, proc.stderr


def main(argv=None):
    parser = argparse.ArgumentParser(description="run the kit's derived lookup keys")
    parser.add_argument("--root", default=str(KIT), help="the kit tree (default: this kit)")
    args = parser.parse_args(argv)
    root = Path(args.root).expanduser().resolve()
    try:
        command_of, lines = registry(root)
    except RegistryError as exc:
        print(f"check_lookups: {exc}")
        return 2
    found = sites(root)
    derived = sorted(set(found) | set(command_of))
    problems = []
    for key in derived:
        where = found.get(key, [])
        if not command_of.get(key):
            problems.append(("unknown key", key))
            print(f"{key} @ {where[0]} -> no entry in kit/lookups.json")
            continue
        if not where:
            problems.append(("orphan key", key))
            print(f"{key} @ kit/lookups.json:{lines.get(key, 1)} -> no kit text names it")
            continue
        command = command_of[key]
        bad = unresolvable(command)
        if bad:
            problems.append(("unresolvable path", key))
            print(f"{key} @ {where[0]} -> unresolvable path: {bad}")
            continue
        code, stdout, stderr = run(command)
        first = (stdout.strip().splitlines() or [""])[0]
        print(f"{key} @ {where[0]} -> rc={code} out={first}")
        if code != 0:
            problems.append(("dead command", key))
            detail = (stderr.strip().splitlines() or [""])[-1]
            print(f"dead command: {key} exited {code} {detail}".rstrip())
        elif not first:
            problems.append(("empty output", key))
            print(f"empty output: {key} printed nothing")
    print(f"{len(derived)} key(s) derived")
    if not derived:
        print("no keys derived")
        return 1
    for word, key in problems:
        if word not in ("unknown key", "orphan key", "unresolvable path", "empty output"):
            continue
        print(f"FAIL: {word}: {key}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
