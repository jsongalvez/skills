#!/usr/bin/env python3
"""Derived bans for project names, ids and paths — never a hand list (design-v2 C5).

Usage: python3 kit/check_paths.py [--root DIR] [--json] [DIR]
Exit: 0 no hit; 1 hits; 2 the configuration is missing, empty or malformed.

`DIR` (or `--root DIR`) is the tree to scan; the registry is the nearest
`kit/config.json` at or above it, so `check_paths.py own/` scans one directory with the
kit's own ban set (design-v2.md's readback spelling) and a tree with no kit config above
it exits 2.

Why this exists (RV-013, DV-011, DV-012): kit text drifted into naming the kit's own
root and one project's ids and paths, so a sentence that was true on one machine was
false or misleading on the next. The ban set is derived on every run from the config
files and never typed:

  kit/config.json             {"roots": [...], "aliases": [...], "paths": [...]}
    roots    directories that may hold a `<project>/.kit/config.json`; the registry is
             read from them on every run (zero live projects is a valid state).
    aliases  spellings of this kit's own root; each occurrence in kit text is a hit.
    paths    machine locations kit text may name (a tool's config, a cache, a profile
             dir): a token equal to or under one of them is allowed even when it does
             not exist yet. A config with no roots and no aliases is an error, never a
             clean run.
  <root>/<project>/.kit/config.json   {"name": ..., "ids": ["<python regex>", ...]}
    ids are width-anchored regexes (`D-\\d{2}`, never a bare `D-`), matched over every
    scanned line; each match, the project's name as a whole word in any capitalisation,
    and its directory path under the root as a string, are banned tokens.
  <root>/retired.jsonl (one JSON object per line, append-only) keeps
    {"name": ..., "ids": [...]} banned after a project's directory is gone.

Kit text is every `*.md` and `*.py` under the scanned tree, minus any path with a
`.git`, `archive`, `vendor` or `.kit` component: archive/ is retired and vendor/ is
third-party. Bans read comments and docstrings too (DV-012's live hits were in .py).

A path token starts `~/`, `/home/` or `/mnt/` at a word start (the character before it
is whitespace, `(`, `"`, `'`, a backtick, `*`, `-`, `>`, `:`, `,`, `=` or the line
start — never a word character, `[`, `|` or `+`), and has a letter, digit, `.`, `_`,
`@` or `+` right after the prefix. A `~` inside a `[...]` character class follows `+`
and is therefore not a token. A token is allowed when it resolves inside the scanned
tree, or when it is equal to or under a `kit/config.json` `paths` entry; it is a hit
otherwise, so a machine fact has to be either inside the kit or allow-listed by config.

A relative markdown link is the third subject (C9's `check_refs`, folded in here by
decisions.md §4.7): a `](target)` whose target is not a URL, an anchor, an absolute path
or a `~/` token must resolve from the file's own directory, so a link to a moved file is
a hit rather than a dead end a reader finds.

Output: one `<relpath>:<line>: <token>` per hit, then `OK: 0 hit(s)` or `<n> hit(s)`.
`--json` prints one object per hit, `{"file": <relpath>, "line": <int>, "token": <str>,
"kind": "path"|"alias"|"id"|"name"|"link"}`, then a last object `{"summary": true,
"hits": <int>}`; the text form is unchanged, so a reader that needs the hits as data
(prune.py's hits column, decision 16) imports `hits()` instead of parsing either form.
Stdlib only, no network.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
SKIP = {".git", "archive", "vendor", ".kit"}
PREFIXES = ("~/", "/home/", "/mnt/")
# The character before a token has to be one of these (or the line start) to start a word.
PREV = set(" \t(\"'`*-:>,=")
# The character after the prefix has to be one of these, or the token is not a path.
FIRST = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._@+")
# Where a token ends in prose: whitespace, quoting, bracketing, list punctuation.
END = set(" \t\"'`),;]}>|")
TRAIL = ".,;:!?"
PREFIX = re.compile("|".join(re.escape(prefix) for prefix in PREFIXES))
LINK = re.compile(r"\]\(([^)\s]+)\)")


class ConfigError(Exception):
    """A registry or kit config that cannot be read: exit 2, naming the file."""


def text_files(root):
    """Every `*.md` and `*.py` under root, minus the skipped components."""
    root = Path(root)
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix not in (".md", ".py"):
            continue
        if SKIP & set(path.relative_to(root).parts):
            continue
        yield path


def read_json(path, what):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"{path}: cannot read the {what}: {exc}")
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{path}: not valid JSON ({exc})")
    return data


def config_path(root):
    """The nearest `kit/config.json` at or above the scanned tree.

    The registry belongs to the kit, not to whatever subdirectory a readback names
    (`check_paths.py own/` scans own/ with the kit's config), and a tree with no kit
    config anywhere above it is an error, not a clean run.
    """
    for base in [Path(root), *Path(root).parents]:
        candidate = base / "kit" / "config.json"
        if candidate.is_file():
            return candidate
    return Path(root) / "kit" / "config.json"


def kit_config(root):
    """The kit's own config, validated; a root-less, alias-less config is an error."""
    path = config_path(root)
    data = read_json(path, "kit config")
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: the kit config is not a JSON object")
    for key in ("roots", "aliases", "paths"):
        value = data.get(key, [])
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            raise ConfigError(f"{path}: {key!r} is not a list of strings")
    if not data.get("roots") and not data.get("aliases"):
        raise ConfigError(f"{path}: no roots and no aliases, so the ban set would be empty "
                          "and every run would pass trivially")
    return data


def check_ids(config_path, ids):
    """Hold a project's id patterns to a regex each, so a typo is an error not a silent pass."""
    for pattern in ids:
        if not isinstance(pattern, str) or not pattern:
            raise ConfigError(f"{config_path}: ids must be a list of non-empty regex strings")
        try:
            re.compile(pattern)
        except re.error as exc:
            raise ConfigError(f"{config_path}: id {pattern!r} is not a regex ({exc})")


def word(name):
    """A project's name as a whole word in any capitalisation, so a name inside a longer
    word is not a hit but a differently-cased spelling of the same name still is."""
    return re.compile(r"\b" + re.escape(name) + r"\b", re.IGNORECASE)


def registry(root, config):
    """(literal ban strings, [(regex, kind)]) for the tokens a line may not carry."""
    literals, patterns = [], []
    for alias in config.get("aliases", []):
        literals.append(alias)
    for entry in config.get("roots", []):
        base = Path(os.path.expanduser(entry))
        if base.is_dir():
            try:
                children = sorted(base.iterdir())
            except OSError as exc:
                raise ConfigError(f"{base}: cannot list the registry root: {exc}")
            for child in children:
                if not child.is_dir():
                    continue
                config_path = child / ".kit" / "config.json"
                if not config_path.is_file():
                    continue
                data = read_json(config_path, "project config")
                if not isinstance(data, dict):
                    raise ConfigError(f"{config_path}: the project config is not a JSON object")
                name = data.get("name")
                if not isinstance(name, str) or not name.strip():
                    raise ConfigError(f"{config_path}: 'name' is not a non-empty string")
                ids = data.get("ids", [])
                if not isinstance(ids, list):
                    raise ConfigError(f"{config_path}: 'ids' is not a list")
                check_ids(config_path, ids)
                literals += [str(child), f"{entry.rstrip('/')}/{child.name}"]
                patterns += [(word(name), "name")] + [(re.compile(pattern), "id")
                                                      for pattern in ids]
        retired = base / "retired.jsonl"
        if retired.is_file():
            try:
                lines = retired.read_text(encoding="utf-8").splitlines()
            except OSError as exc:
                raise ConfigError(f"{retired}: cannot read the retired records: {exc}")
            for number, line in enumerate(lines, 1):
                if not line.strip():
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ConfigError(f"{retired}:{number}: not valid JSON ({exc})")
                if not isinstance(data, dict):
                    raise ConfigError(f"{retired}:{number}: not a JSON object")
                name = data.get("name")
                ids = data.get("ids", [])
                if not isinstance(name, str) or not name.strip() or not isinstance(ids, list):
                    raise ConfigError(f"{retired}:{number}: needs a 'name' string and an 'ids' list")
                check_ids(retired, ids)
                patterns += [(word(name), "name")] + [(re.compile(pattern), "id")
                                                      for pattern in ids]
    return literals, patterns


def path_tokens(line):
    """Every path token of one line, by the word-start and after-prefix rules above."""
    found = []
    for match in PREFIX.finditer(line):
        start = match.start()
        if start and line[start - 1] not in PREV:
            continue
        if match.end() >= len(line) or line[match.end()] not in FIRST:
            continue
        end = match.end()
        while end < len(line) and line[end] not in END:
            end += 1
        token = line[start:end].rstrip(TRAIL)
        if token:
            found.append(token)
    return found


def link_targets(line):
    """Relative markdown link targets of one line: URLs, anchors and absolute paths out."""
    found = []
    for match in LINK.finditer(line):
        target = match.group(1)
        if target.startswith(("http://", "https://", "#", "mailto:", "/", "~")):
            continue
        found.append(target.split("#", 1)[0])
    return found


def under(path, base):
    return path == base or base in path.parents


def allowed(token, root, entries):
    """A token is allowed under a `paths` entry, or when it resolves inside the tree."""
    expanded = Path(os.path.abspath(os.path.expanduser(token)))
    if any(under(expanded, Path(os.path.abspath(os.path.expanduser(e)))) for e in entries):
        return True
    try:
        if not expanded.exists():
            return False
        resolved = expanded.resolve()
    except OSError:
        return False
    return under(resolved, root)


def hits(root):
    """Every hit in the tree under `root`: [(relpath, line, token, kind)], config first.

    One instrument for the text form, `--json` and prune.py's hits column (decision 16).
    Raises ConfigError (the caller's exit 2) when the registry cannot be read.
    """
    root = Path(root).expanduser().resolve()
    if not root.is_dir():
        raise ConfigError(f"{root}: not a directory")
    config = kit_config(root)
    literals, patterns = registry(root, config)
    entries = config.get("paths", [])
    out = []
    for path in text_files(root):
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), 1):
            stripped = line.strip()
            # A `> case:` line is the record's own words, quoted verbatim by a rendered
            # case file (SL-3, design.md §8.1 stage 3): it is exempt from the bans below
            # and from nothing else. The `#` form is the same line in a .py home, and the
            # exemption is scoped to the marker, so a project noun in the case's own
            # instruction text is still a hit.
            if stripped.startswith("> case:") or (path.suffix == ".py" and
                                                  stripped.startswith("# > case:")):
                continue
            seen = set()
            for literal in literals:
                if literal and literal in line and literal not in seen:
                    seen.add(literal)
                    out.append((rel, number, literal, "alias"))
            for pattern, kind in patterns:
                for match in pattern.finditer(line):
                    token = match.group(0)
                    if token and token not in seen:
                        seen.add(token)
                        out.append((rel, number, token, kind))
            for token in path_tokens(line):
                if token in seen or allowed(token, root, entries):
                    continue
                seen.add(token)
                out.append((rel, number, token, "path"))
            if path.suffix == ".md":
                for target in link_targets(line):
                    if not target or target in seen:
                        continue
                    if (path.parent / target).exists():
                        continue
                    seen.add(target)
                    out.append((rel, number, target, "link"))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="derived noun bans and path tokens for kit text")
    parser.add_argument("directory", nargs="?", default=None,
                        help="the tree to scan (same as --root)")
    parser.add_argument("--root", default=None,
                        help="the tree to scan; the nearest kit/config.json above it is the registry")
    parser.add_argument("--json", action="store_true",
                        help="one JSON object per hit, then a summary object")
    args = parser.parse_args(argv)
    try:
        found = hits(Path(args.directory or args.root or KIT))
    except ConfigError as exc:
        print(f"check_paths: {exc}")
        return 2
    if args.json:
        for rel, number, token, kind in found:
            print(json.dumps({"file": rel, "line": number, "token": token, "kind": kind}))
        print(json.dumps({"summary": True, "hits": len(found)}))
        return 1 if found else 0
    for rel, number, token, _kind in found:
        print(f"{rel}:{number}: {token}")
    print(f"{len(found)} hit(s)" if found else "OK: 0 hit(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
