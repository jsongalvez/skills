#!/usr/bin/env python3
"""Blind-spots census: derive a closed disposition for every run, line of inquiry and open item.

Read-only. Every disposition comes from an artefact that can be re-read now: run
manifests, session files, git history, files on disk, the work queue and the record
store. The lead's words and a report's own "done" are never evidence; a status
stored in a file is a copy and is printed as a disagreement when the artefact
says otherwise.

    python3 census.py --project litmt                 # census.md on stdout, writes census.jsonl
    python3 census.py --project litmt --json          # every line as JSONL on stdout
    python3 census.py --project litmt --summary       # counts by disposition
    python3 census.py --manifests ~/.optchat/profiles/x/runs   # a bare run history
    python3 census.py --project litmt --at 2026-11-16T05:30Z   # replay a past instant

Exit codes: 0 census written; 2 the config or the manifests are unreadable.
Every line carries: disposition (the closed set in dispositions.md), basis
(derived | decided | read), the evidence that produced it, and as_of.
UNKNOWN is printed with its reason; it is never silent.
"""
from __future__ import annotations

import argparse
import bisect
import contextlib
import glob
import hashlib
import json
import os
import re
import shlex
import shutil
import sqlite3
import stat as statmod
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

DISPOSITIONS = ("RUNNING", "DIED", "FAILED", "LANDED", "CONSUMED", "OPEN-FOLLOWUP",
                "HELD", "AWAITING-OWNER", "RELEASED-NOT-STARTED", "ABSORBED",
                "DROPPED", "UNKNOWN")
# A record status that ends the thing it describes.
TERMINAL = {"done", "killed", "dropped", "eliminated", "replaced", "contradicted",
            "answered", "cleared", "absorbed", "superseded"}
RUN_ID = re.compile(r"\b[0-9a-f]{8}\b")
TS_RE = re.compile(r'"timestamp":\s*"?([0-9T:.\-]+Z?)"?')
TS_BYTES = re.compile(rb'"timestamp":\s*"?([0-9T:.\-]+Z?)"?')
REC_ID = re.compile(r"\b(?:EXP-\d{3}|CL-\d{3}|D-\d{2}|FC-\d{3}|Q-\d{3}|GAP-\d{3}|"
                    r"IDEA-\d{3}|OW-\d{3}|TASK-\d{3}|STOP-\d{3}|FND-\d{4}|CATCH-\d{3}|"
                    r"PF-\d{3}|RV-\d{2}|A#\d+|OM-\d{3}|CW-\d{2})\b")
# Any 7-12 hex token is a candidate; resolve_commit against real history decides.
# (A shape filter requiring digit+letter dropped ~4% of real SHAs: all-digit prefixes.)
COMMIT = re.compile(r"\b[0-9a-f]{7,12}\b")
PATH_TOKEN = re.compile(r"(?:~|\.{0,2})?/?[\w.@+-]+(?:/[\w.@+-]+){1,6}")
EXT = ("py", "md", "ts", "tsx", "json", "jsonl", "html", "sh", "txt", "csv", "diff",
       "toml", "yaml", "yml", "ipynb", "sqlite", "db", "log")
FILE_TOKEN = re.compile(r"\b[\w.@+-]+\.(?:" + "|".join(EXT) + r")\b")
BACKTICK = re.compile(r"`([^`\n]{2,120})`")
PROMISE = re.compile(r"\b(next:|remains|needs?|pending|rerun|not done|not installed|open:|todo|"
                     r"waiting on|requires|owed|still|follow-?up|install line|belongs|"
                     r"not in|open for the lead|no implementation|worth wiring|"
                     r"unmeasured|never implemented|not carried)\b", re.I)
HOLD_WORD = re.compile(r"\b(HELD|HOLD|BLOCKED|WAITING|QUEUED|PENDING)\b")
PREREQ = re.compile(r"\b(waits?(?: on| for)?|waiting on|depends on|requires|needs|blocked on|"
                    r"after|until)\b", re.I)
OWNER_APPROVAL = re.compile(r"\b(OWNER APPROVAL|OWNER: OK|OWNER OK|OWNER: YES)\b")
STOPWORDS = set("""the a an and or of to in on for with from by at as is are was were be been
been this that these those it its not no yes all any each every new old now then than when
where which who what how why can could should would will must may might do does did done
make makes made use used using see seen say said only more most less least one two three
also into over under after before while both same other such very just still even
""".split())


# ----------------------------------------------------------------------------- read set

class ReadSet:
    """Every filesystem fact this derivation read, as keys a later run can re-check.

    The census reports its own read set (`--json` meta line, `inputs`): a file's size and
    mtime_ns (an absent file recorded as absent), a directory's mtime_ns (a name added,
    removed or renamed), a repo's HEAD and branch, and the sha256 of this census and of
    every program a check command names. A stored result may then be reused while every
    key is still equal -- the caller re-reads nothing but the stats.

    Recording happens in the helpers below, and every filesystem read in this module goes
    through them. `selftest.py --reuse-plants` fails when a direct read appears elsewhere,
    so a read added later cannot silently escape the set.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        self.files = {}      # path -> (size, mtime_ns); (None, None) means "absent"
        self.dirs = {}       # path -> mtime_ns, or None when it is not a directory
        self.repos = {}      # root -> (head, branch)
        self.code = {}       # path -> sha256 hex

    # -- recording ---------------------------------------------------------
    def stat(self, path):
        path = os.fspath(path)
        try:
            st = os.stat(path)
        except OSError:
            self.files[path] = (None, None)
            return None
        if statmod.S_ISDIR(st.st_mode):
            self.dirs[path] = st.st_mtime_ns
        else:
            self.files[path] = (st.st_size, st.st_mtime_ns)
        return st

    def presence(self, path):
        """Record that a path exists, and nothing about it: a marker like a repo's `.git`.

        A directory's mtime changes for reasons the census never reads (a lock file, a
        packed ref); a marker only says "this is a repo", so only its presence is a key.
        """
        path = os.fspath(path)
        try:
            st = os.stat(path)
        except OSError:
            st = None
        self.files[path] = (0, 0) if st is not None else (None, None)
        return st is not None

    def repo(self, root, head, branch):
        self.repos[os.fspath(root)] = (head or "", branch or "")

    def program(self, path):
        """Record a program file's sha256 (this census, a check command's script)."""
        path = os.path.abspath(os.fspath(path))
        if path in self.code:
            return self.code[path]
        try:
            with open(path, "rb") as fh:
                digest = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            digest = ""
        self.code[path] = digest
        return digest

    @contextlib.contextmanager
    def paused(self):
        """Run without recording: reading a stored result is not an input of a new one."""
        saved = (self.files, self.dirs, self.repos, self.code)
        self.files, self.dirs, self.repos, self.code = {}, {}, {}, {}
        try:
            yield
        finally:
            self.files, self.dirs, self.repos, self.code = saved

    def keys(self, own=()):
        """The set as JSON, sorted so two runs' keys compare directly.

        `own` are this census's own result files. A line may cite one (a queue line naming
        census.jsonl), but writing the result changes it, so as a key it would forbid every
        reuse; a result is never an input of itself, so its files leave the set here."""
        own = set(own)
        return {
            "files": [[p, s, m] for p, (s, m) in sorted(self.files.items()) if p not in own],
            "dirs": [[p, m] for p, m in sorted(self.dirs.items())],
            "repos": [[r, h, b] for r, (h, b) in sorted(self.repos.items())],
            "code": [[p, d] for p, d in sorted(self.code.items())],
        }


READS = ReadSet()


def read_stat(path):
    """os.stat, and remember the answer as an input key."""
    return READS.stat(path)


def read_present(path):
    """os.path.exists, remembered."""
    return READS.stat(path) is not None


def read_presence(path):
    """os.path.exists, remembered as presence only (no mtime): a marker path."""
    return READS.presence(path)


def read_isdir(path):
    st = READS.stat(path)
    return st is not None and statmod.S_ISDIR(st.st_mode)


def read_isfile(path):
    st = READS.stat(path)
    return st is not None and statmod.S_ISREG(st.st_mode)


def read_mtime_ms(path):
    st = READS.stat(path)
    return None if st is None else int(st.st_mtime * 1000)


def read_size(path):
    st = READS.stat(path)
    return None if st is None else st.st_size


def read_text(path, encoding="utf-8", errors=None):
    """A text file's content, or None when it cannot be read. Remembered."""
    read_stat(path)
    try:
        if errors:
            with open(path, encoding=encoding, errors=errors) as fh:
                return fh.read()
        with open(path, encoding=encoding) as fh:
            return fh.read()
    except (OSError, ValueError):
        return None


def read_bytes(path):
    read_stat(path)
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def read_bytes_tail(path, tail=0):
    """The last `tail` bytes (the whole file when tail is 0). Remembered as an input."""
    READS.stat(path)
    try:
        with open(path, "rb") as fh:
            if tail:
                fh.seek(0, 2)
                size = fh.tell()
                if size > tail:
                    fh.seek(size - tail)
                    fh.readline()        # drop the partial first line
                else:
                    fh.seek(0)           # the whole file is the tail
            return fh.read()
    except OSError:
        return None


def read_lines_tail(path, tail=0, encoding="utf-8", errors="replace"):
    blob = read_bytes_tail(path, tail)
    if blob is None:
        return []
    return blob.decode(encoding, errors).splitlines()


def read_glob(pattern, recursive=False):
    """glob.glob, with the directories the pattern can depend on recorded as inputs.

    A pattern's answer depends on the names in the directories glob lists. A `**` pattern
    lists every directory under its literal root, a plain one lists the root only, so that
    is what is recorded: a name added or removed anywhere under it changes that directory's
    mtime and no stored result is reused. The literal root itself is recorded even when it
    does not exist, so a directory that appears later is a change, not an empty answer.
    """
    pattern = expand(pattern)
    literal = re.split(r"[*?\[]", pattern)[0]
    root = os.path.dirname(literal.rstrip("/")) if not literal.endswith("/") \
        else literal.rstrip("/")
    if root:
        st = READS.stat(root)
        if st is not None and statmod.S_ISDIR(st.st_mode) and "**" in pattern:
            for dirpath, _dirnames, _names in os.walk(root):
                READS.dirs[dirpath] = _mtime_ns(dirpath)
    return sorted(glob.glob(pattern, recursive=recursive))


def _mtime_ns(path):
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return None


def read_walk(root):
    """os.walk that records every directory it lists (the caller may still prune)."""
    root = expand(root)
    READS.stat(root)          # absent now is a key too: the walk's answer could change
    for dirpath, dirnames, filenames in os.walk(root):
        READS.dirs[dirpath] = _mtime_ns(dirpath)
        yield dirpath, dirnames, filenames


def read_listdir(directory):
    """os.listdir, with the directory's mtime recorded."""
    read_stat(directory)
    return os.listdir(directory)


def note_programs(cmd, target=""):
    """Every existing file a check command names: its program files, as input keys."""
    out = []
    try:
        parts = shlex.split(cmd)
    except ValueError:
        parts = cmd.split()
    skip = os.path.abspath(target) if target else ""
    for part in parts:
        if not part or "{" in part:
            continue
        path = os.path.abspath(expand(part))
        if path == skip or not read_isfile(path):
            continue
        out.append(path)
    for path in out:
        READS.program(path)
    return sorted(set(out))


# ----------------------------------------------------------------------------- memo

MEMO_CAP = 40000          # entries kept; the oldest-used are dropped, never by age


class Memo:
    """Content-addressed cache for the parts of the census that are pure in content.

    Keys are content digests (a text for `path_tokens`, a check program + command + target
    bytes for a check result); no clock is in a key and nothing expires, so an entry can
    never be wrong -- only unused. A cache that cannot be opened or written is silent and
    costs time, never a result.
    """

    SCHEMA = ("CREATE TABLE IF NOT EXISTS memo ("
              "key TEXT PRIMARY KEY, value TEXT NOT NULL, used INTEGER NOT NULL DEFAULT 0)")

    def __init__(self, path="", enabled=False):
        self.configure(path, enabled)

    def configure(self, path="", enabled=False):
        self.path = path or ""
        self.enabled = bool(enabled and self.path)
        self.db = None
        self.pending, self.touched = [], []
        self.hits = self.misses = 0
        self.local = {}

    def _open(self):
        if self.db is not None or not self.enabled:
            return self.db
        try:
            directory = os.path.dirname(self.path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            self.db = sqlite3.connect(self.path, timeout=2.0)
            self.db.execute("PRAGMA journal_mode=WAL")
            self.db.execute("PRAGMA synchronous=OFF")
            self.db.executescript(self.SCHEMA)
            self.db.commit()
        except (sqlite3.Error, OSError):
            self.enabled, self.db = False, None
        return self.db

    def get(self, key):
        if not self.enabled:
            return None
        if key in self.local:
            self.hits += 1
            return self.local[key]
        db = self._open()
        if db is None:
            return None
        try:
            row = db.execute("SELECT value, rowid FROM memo WHERE key = ?", (key,)).fetchone()
        except sqlite3.Error:
            return None
        if row is None:
            self.misses += 1
            return None
        try:
            value = json.loads(row[0])
        except ValueError:
            return None
        self.hits += 1
        self.touched.append(row[1])
        self.local[key] = value
        return value

    def put(self, key, value):
        if not self.enabled:
            return
        self.local[key] = value
        self.pending.append((key, json.dumps(value, ensure_ascii=False)))

    def flush(self):
        pending, touched = self.pending, self.touched
        self.pending, self.touched = [], []
        if not pending or not self.enabled:
            return
        db = self._open()
        if db is None:
            return
        try:
            db.executemany("INSERT OR REPLACE INTO memo (key, value) VALUES (?, ?)", pending)
            db.executemany("UPDATE memo SET used = used + 1 WHERE rowid = ?",
                           [(rowid,) for rowid in touched])
            total = db.execute("SELECT COUNT(*) FROM memo").fetchone()[0]
            if total > MEMO_CAP:
                db.execute("DELETE FROM memo WHERE rowid IN "
                           "(SELECT rowid FROM memo ORDER BY used LIMIT ?)",
                           (total - MEMO_CAP // 2,))
            db.commit()
        except sqlite3.Error:
            self.enabled = False


MEMO = Memo()


def code_sha():
    """sha256 of this file: a change to the census retires every memo entry and result."""
    return READS.program(os.path.abspath(__file__))


def memo_cache_dir(args, project_cfg):
    """Where the content memo and the stored results live: the census's own cache dir."""
    if args.cache_dir:
        return expand(args.cache_dir)
    out = args.out or project_cfg.get("out") or ""
    if out:
        return os.path.dirname(expand(out)) or "."
    return os.path.join(os.path.expanduser("~/.cache/blind-spots"),
                        project_cfg.get("name") or "bare")


def memo_digest(value):
    return hashlib.sha256(value.encode("utf-8", "replace")).hexdigest()


# ----------------------------------------------------------------------------- time

def now_ms():
    return int(time.time() * 1000)


def parse_time(value):
    """ISO string or epoch ms (int/str) -> epoch ms, or None."""
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip()
    if re.fullmatch(r"\d{10,13}", text):
        n = int(text)
        return n if n > 10**11 else n * 1000
    text = text.replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return int(stamp.timestamp() * 1000)


def iso(ms):
    if ms is None:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def local(ms):
    return datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M")


def age(ms, at):
    if ms is None:
        return "-"
    secs = max(0, (at - ms) // 1000)
    if secs < 120:
        return f"{secs}s"
    if secs < 7200:
        return f"{secs // 60}m"
    if secs < 172800:
        return f"{secs // 3600}h{(secs % 3600) // 60:02d}m"
    return f"{secs // 86400}d{(secs % 86400) // 3600:02d}h"


def bound(ctx, ms, why):
    """Record that a time rule can change a line at epoch ms `ms` (see valid_until)."""
    if ms is None:
        return
    ms = int(ms)
    if ms <= ctx["at"]:
        return                     # that rule has already been applied at this instant
    ctx.setdefault("bounds", []).append((ms, why))


def unbounded(ctx, why):
    """A time rule whose next change instant cannot be computed: no result may be reused."""
    ctx.setdefault("unbounded", []).append(why)


def valid_until(ctx):
    """(ISO instant or None, why): the earliest instant any time rule changes a line.

    None means "no clock rule applies" (a replay of a fixed instant), so only the inputs
    decide. When a rule has no computable next instant the answer is `at` itself -- the
    result may not be reused -- and the rule is named.
    """
    at = ctx["at"]
    if ctx.get("replay"):
        return None, "replay of a fixed instant: no clock rule applies"
    if ctx.get("unbounded"):
        return iso(at), "a time rule has no computable bound: " + \
            "; ".join(sorted(set(ctx["unbounded"])))
    future = [(ms, why) for ms, why in ctx.get("bounds") or [] if ms > at]
    if not future:
        return iso(at), "no time rule recorded a future instant, so nothing is reused"
    ms, why = min(future, key=lambda item: (item[0], item[1]))
    return iso(ms), why


def expand(path, base=None):
    path = os.path.expanduser(os.path.expandvars(str(path)))
    if base and not os.path.isabs(path):
        path = os.path.join(base, path)
    return os.path.normpath(path)


# ----------------------------------------------------------------------------- text

def sentence_spans(text):
    """Yield sentences with their offsets: split on paragraph and '. ' boundaries."""
    start = 0
    for match in re.finditer(r"(?:[.!?](?=\s+[A-Z0-9`~/(])|\n{2,})", text):
        end = match.start() + (1 if match.group(0)[0] in ".!?" else 0)
        chunk = text[start:end]
        if chunk.strip():
            yield start, start + len(chunk), chunk.strip()
        start = match.end()
    tail = text[start:]
    if tail.strip():
        yield start, len(text), tail.strip()


def backticked(text):
    return [m.group(1).strip() for m in BACKTICK.finditer(text)]


def looks_like_path(token):
    token = token.strip("`'\"()[] ")
    token = token.rstrip(".,;:")
    if len(token) < 4 or token.startswith("http") or "://" in token or " " in token:
        return False
    if token.startswith("/"):
        if token.startswith(("/state/", "/read/", "/runs", "/api/")):
            return True
        return "." in token.rsplit("/", 1)[-1]
    base = token.rstrip("/").rsplit("/", 1)[-1]
    return "." in base and base.rsplit(".", 1)[-1].lower() in EXT


def path_tokens(text):
    """File-like tokens worth resolving: they carry an extension (or a page route).

    Pure in the text, so it is memoised: keyed on (sha256 of the census source, sha256 of
    the text) in the content memo. 2,600 calls a run made this the census's largest single
    cost (profile: 2.2 s of a 10.6 s run) and every one of them is repeatable.
    """
    key = f"tok:{code_sha()}:{memo_digest(text)}"
    cached = MEMO.get(key)
    if isinstance(cached, list):
        return cached
    out = []
    for token in backticked(text):
        if looks_like_path(token):
            out.append(token)
    for match in PATH_TOKEN.finditer(text):
        token = match.group(0)
        if looks_like_path(token):
            out.append(token)
    for match in FILE_TOKEN.finditer(text):
        token = match.group(0)
        if looks_like_path(token):
            out.append(token)
    seen, uniq = set(), []
    for token in out:
        token = token.strip("`'\"()[] ").rstrip(".,;:")
        if token in seen:
            continue
        seen.add(token)
        uniq.append(token)
    MEMO.put(key, uniq)
    return uniq


def content_tokens(text):
    words = re.findall(r"[A-Za-z][A-Za-z0-9-]{3,}", text)
    return {w.lower() for w in words if w.lower() not in STOPWORDS}


def overlap(a, b):
    return len(a & b)


# ----------------------------------------------------------------------------- config

DEFAULT_CONFIG = "~/.pi/agent/blind-spots.json"


def load_config(path, project):
    path = expand(path)
    text = read_text(path)
    data = json.loads(text) if text is not None else None
    projects = data.get("projects") if isinstance(data, dict) else None
    if not isinstance(projects, list) or not projects:
        raise ValueError(f"{path}: no projects list")
    if project:
        for block in projects:
            if str(block.get("name")) == project:
                return block
        raise ValueError(f"{path}: no project named {project!r}")
    if len(projects) == 1:
        return projects[0]
    raise ValueError(f"{path}: {len(projects)} projects, name one with --project")


# ----------------------------------------------------------------------------- git

class Repo:
    def __init__(self, root):
        self.root = expand(root)
        self.ok = read_presence(os.path.join(self.root, ".git"))
        self.head = ""
        self.branch = ""
        self.commits = []          # [(sha, epoch_s, subject, [files])]
        self.shas = set()
        self.by_path = defaultdict(list)   # path -> [(epoch_s, sha)]
        self.subjects = []         # [(epoch_s, sha, subject)]
        self.first_ms = None       # when HEAD's history starts (see _first_commit_ms)
        self._trees = {}           # at_s -> {"files", "dirs", "sha"} | None (see tree_at)
        self._contents = {}        # (sha, path) -> text | None (see content_at)
        self._bulk = {}            # (sha, paths) -> {path: text} (see contents_at)
        if not self.ok:
            READS.repo(self.root, "", "")
            return
        try:
            self.head = subprocess.run(
                ["git", "-C", self.root, "rev-parse", "HEAD"], capture_output=True,
                text=True, timeout=5).stdout.strip()
            self.branch = subprocess.run(
                ["git", "-C", self.root, "rev-parse", "--abbrev-ref", "HEAD"],
                capture_output=True, text=True, timeout=5).stdout.strip()
            log = subprocess.run(
                ["git", "-C", self.root, "log", "--format=%H%x1f%ct%x1f%s", "--name-only",
                 "-n", "4000"], capture_output=True, text=True, timeout=20).stdout
        except (OSError, subprocess.SubprocessError):
            self.ok = False
            READS.repo(self.root, "", "")
            return
        current = None
        for line in log.splitlines():
            if "\x1f" in line:
                sha, ct, subject = line.split("\x1f", 2)
                current = [sha, int(ct), subject, []]
                self.commits.append(current)
                self.shas.add(sha)
                self.subjects.append((int(ct), sha, subject))
            elif line.strip() and current is not None:
                path = line.strip()
                current[3].append(path)
                self.by_path[path].append((current[1], current[0]))
        self.first_ms = self._first_commit_ms()
        READS.repo(self.root, self.head, self.branch)

    def _first_commit_ms(self):
        """When HEAD's history starts, in epoch ms, or None (no commit, or git cannot say).

        Stage 1f: a file that is versioned now and was written after T has no state at T
        only because the history starts later; the report names that date instead of
        calling it an untracked file.
        """
        try:
            out = subprocess.run(
                ["git", "-C", self.root, "rev-list", "--max-parents=0", "--timestamp", "HEAD"],
                capture_output=True, text=True, timeout=10).stdout
        except (OSError, subprocess.SubprocessError):
            return None
        stamps = [int(line.split()[0]) for line in out.splitlines()
                  if line.split() and line.split()[0].isdigit()]
        return min(stamps) * 1000 if stamps else None

    def resolve_commit(self, prefix):
        for sha in self.shas:
            if sha.startswith(prefix):
                return sha
        return None

    def tree_at(self, at_ms):
        """{"files", "dirs", "sha"} for the commit tree at `at_ms`, or None.

        Class F-HELD (stage 1d): a replay must not see a file committed after the instant.
        git rev-list picks the last commit whose committer time is at or before `at` (+60 s
        of slack, the same tolerance the mtime rule uses), and ls-tree lists that tree. An
        untracked file never appears here; the caller falls back to its mtime. None means
        the history could not be read (not a git repo, git missing), never "empty tree".
        """
        at_s = int(at_ms // 1000) + 60
        cache = self._trees
        if at_s in cache:
            return cache[at_s]
        tree = None
        if self.ok:
            try:
                sha = subprocess.run(
                    ["git", "-C", self.root, "rev-list", "-1", f"--before=@{at_s}", "HEAD"],
                    capture_output=True, text=True, timeout=10).stdout.strip()
                listing = ""
                if sha:
                    listing = subprocess.run(
                        ["git", "-C", self.root, "ls-tree", "-r", "--name-only", sha],
                        capture_output=True, text=True, timeout=20).stdout
                files = {line.strip() for line in listing.splitlines() if line.strip()}
                dirs = set()
                for path in files:
                    parts = path.split("/")[:-1]
                    for i in range(1, len(parts) + 1):
                        dirs.add("/".join(parts[:i]))
                tree = {"files": files, "dirs": dirs, "sha": sha}
            except (OSError, subprocess.SubprocessError):
                tree = None
        cache[at_s] = tree
        return tree

    def content_at(self, path, at_ms):
        """A tracked file's content as it stood at `at_ms`, or None.

        Stage 1e: a replay must read the version committed at or before T, not the working
        copy (which may be newer than T). One `git show <sha>:<path>`; cached per (sha, path).
        """
        tree = self.tree_at(at_ms)
        sha = (tree or {}).get("sha") or ""
        if not sha or not path:
            return None
        key = (sha, path)
        cache = self._contents
        if key in cache:
            return cache[key]
        text = None
        try:
            proc = subprocess.run(["git", "-C", self.root, "show", f"{sha}:{path}"],
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=10)
            if proc.returncode == 0:
                text = proc.stdout
        except (OSError, subprocess.SubprocessError):
            text = None
        cache[key] = text
        return text

    def contents_at(self, paths, at_ms):
        """{path: text} for many tracked files at `at_ms`, from one `git cat-file --batch`.

        Stage 1f: the record store is a thousand small files, so a `git show` each would put
        a replay at tens of seconds; one batch read of the same commit tree costs the same
        as `tree_at` and never touches a working copy.
        """
        tree = self.tree_at(at_ms)
        sha = (tree or {}).get("sha") or ""
        wanted = [path for path in paths if path]
        if not sha or not wanted:
            return {}
        key = (sha, tuple(wanted))
        cache = self._bulk
        if key in cache:
            return cache[key]
        out = {}
        try:
            proc = subprocess.run(
                ["git", "-C", self.root, "cat-file", "--batch"],
                input="".join(f"{sha}:{path}\n" for path in wanted).encode("utf-8"),
                capture_output=True, timeout=120)
            blob = proc.stdout
        except (OSError, subprocess.SubprocessError):
            blob = b""
        pos = 0
        for path in wanted:
            end = blob.find(b"\n", pos)
            if end < 0:
                break
            header = blob[pos:end].split()
            pos = end + 1
            if len(header) < 3 or header[1] != b"blob":
                continue           # missing at T or not a blob: left out, the caller reports it
            size = int(header[2])
            out[path] = blob[pos:pos + size].decode("utf-8", "replace")
            pos += size + 1        # the content, then one newline
        cache[key] = out
        return out

    def commit_ms_at(self, path, at_ms):
        """The last commit at or before `at_ms` that touched `path`, in epoch ms, or None."""
        for epoch, _sha in self.by_path.get(path, ()):
            if epoch * 1000 <= at_ms + 60_000:
                return epoch * 1000
        return None

    def touched_after(self, path, after_s):
        for epoch, sha in self.by_path.get(path, ()):
            if epoch > after_s:
                return f"{sha[:7]} {iso(epoch * 1000)}"
        return None

    def subject_mentions(self, pattern, after_s, before_s=None):
        hits = []
        for epoch, sha, subject in self.subjects:
            if epoch <= after_s or (before_s and epoch > before_s):
                continue
            if pattern.search(subject):
                hits.append((sha[:7], epoch, subject))
        return hits


# ----------------------------------------------------------------------------- records

def load_records(directory, ctx=None):
    """The record store: as it stood at ctx["at"] under --at, as it is otherwise.

    Class F-HELD (stage 1f). Under `--at` the store is the records repo's tree at T: the
    names come from tree_at and the content from content_at, so a record first committed
    after T cannot appear at T and a record edited after T reads as it was. A .json on
    disk that is not in the tree at T is judged by mtime (path_state_at): written after T
    it is reported unknown through note_unknown_at and never read -- never a silent zero.
    Without `--at` this is the plain directory read it always was.
    """
    records, errors = {}, []
    if not directory:
        return records, errors
    directory = expand(directory)
    if not (ctx and ctx.get("replay")):
        if not read_isdir(directory):
            return records, [f"records dir missing: {directory}"]
        for name in sorted(read_listdir(directory)):
            if not name.endswith(".json"):
                continue
            path = os.path.join(directory, name)
            text = read_text(path)
            if text is None:
                errors.append(f"{name}: unreadable")
                continue
            try:
                rec = json.loads(text)
            except ValueError as exc:
                errors.append(f"{name}: {exc}")
                continue
            if isinstance(rec, dict) and rec.get("id"):
                rec["_path"] = path
                records[str(rec["id"])] = rec
        return records, errors
    names = list_dir_at(directory, ctx)
    if names is None:
        return records, [f"records dir missing: {directory}"]
    repo, rel = repo_relative(directory, ctx)
    tree = repo.tree_at(ctx["at"]) if repo is not None else None
    tracked, in_tree = {}, set()
    if tree is not None:
        wanted, rels = [], {}
        for name in names:
            if not name.endswith(".json"):
                continue
            rel_file = (rel.rstrip("/") + "/" + name) if rel not in ("", ".", None) else name
            if rel_file in tree["files"]:
                wanted.append(rel_file)
                rels[rel_file] = name
        tracked = repo.contents_at(wanted, ctx["at"]) if wanted else {}
        in_tree = set(rels)
        for rel_file, name in rels.items():
            if rel_file not in tracked:
                errors.append(f"replay: records/{name} is in the tree at T but its committed "
                              f"content could not be read; treated as unknown")
                note_unknown_at(ctx, os.path.join(directory, name), {
                    "why": "committed at or before T, but its content at T could not be read"})
    for name in names:
        if not name.endswith(".json"):
            continue
        path = os.path.join(directory, name)
        rel_file = (rel.rstrip("/") + "/" + name) if rel not in ("", ".", None) else name
        text = tracked.get(rel_file)
        if text is None and rel_file not in in_tree:
            # not in the tree at T: only a file whose own mtime says it was there is read
            state = path_state_at(path, ctx)
            if not state["exists"]:
                if not state["known"]:
                    note_unknown_at(ctx, path, state)
                continue
            text = read_text_at(path, ctx)
        if text is None:
            continue
        try:
            rec = json.loads(text)
        except ValueError as exc:
            errors.append(f"{name}: {exc}")
            continue
        if isinstance(rec, dict) and rec.get("id"):
            rec["_path"] = path
            records[str(rec["id"])] = rec
    return records, errors


def record_done(rec):
    return str(rec.get("status") or "").lower() in TERMINAL


# ----------------------------------------------------------------------------- conditions

def eval_condition(obj, ctx):
    """(met, why) for a structured release/requires/evidence condition. Unknown => not met."""
    if not isinstance(obj, dict):
        return False, "no condition"
    kind = obj.get("kind")
    if kind == "session-after":
        at = parse_time(obj.get("at"))
        if at is None:
            return False, "session-after needs at"
        bound(ctx, at + 1, f"a session-after condition passes at {iso(at)}")
        return ctx["at"] > at, f"now {iso(ctx['at'])} vs hold at {iso(at)}"
    if kind == "agent-report":
        run = ctx["runs"].get(str(obj.get("agent")))
        if not run:
            return False, f"run {obj.get('agent')} not found"
        done = run["state_at"] in ("completed", "interrupted") and bool(run.get("report"))
        return done, f"run {run['id']} is {run['state_at']}"
    if kind == "approval":
        item = ctx["approvals"].get(str(obj.get("id")))
        ok = bool(item) and str(item.get("status") or "").lower() not in ("", "open", "none")
        return ok, f"approval {obj.get('id')} is {item.get('status') if item else 'missing'}"
    if kind == "record-status":
        rec = ctx["records"].get(str(obj.get("record")))
        if not rec:
            return False, f"record {obj.get('record')} not found"
        wanted = obj.get("status") or []
        wanted = [wanted] if isinstance(wanted, str) else list(wanted)
        return rec.get("status") in wanted, f"{rec['id']} is {rec.get('status')}"
    if kind == "date":
        after = parse_time(obj.get("after"))
        if after is None:
            return False, "date needs after"
        bound(ctx, after, f"a release date passes at {iso(after)}")
        return ctx["at"] >= after, f"now {iso(ctx['at'])} vs {iso(after)}"
    if kind == "head":
        repo = ctx["repos"][0] if ctx["repos"] else None
        head = repo.head if repo else ""
        wanted = str(obj.get("sha") or "")
        return bool(head) and head != wanted, "HEAD moved"
    return False, f"unknown condition kind {kind!r}"


# ----------------------------------------------------------------------------- queue

QUEUE_ID = re.compile(r"(EXP-F?\d{0,3}|CL-\d{3}|D-\d{2}|FC-\d{3}|Q-\d{3}|GAP-\d{3}|"
                      r"IDEA-\d{3}|OW-\d{3}|TASK-\d{3}|STOP-\d{3})")


def load_queue(path, ctx=None):
    """The work queue's (line number, text) pairs as of ctx["at"], never after it.

    Class F-HELD (stage 1f). A queue inside a repo reads as the commit at T (the tries
    directory got a history on 2026-11-17: add_input_repos finds it from this path, so a
    queue line written after T cannot leak into a replay). A queue with no history of its
    own is judged by its mtime: a copy written after T is not read at all, it is reported
    through note_unknown_at, and ctx["queue_unknown"] is set so everything derived from it
    (owners, follow-ups) reads "unknown", never zero. No line-date heuristic: the commit
    at T, or the mtime, is the only fact there is.
    """
    if not path:
        return [], []
    path = expand(path)
    if not (ctx and ctx.get("replay")):
        text = read_text(path)
        if text is None:
            return [], [f"queue missing: {path}"]
        lines = text.splitlines()
        return [(i + 1, line) for i, line in enumerate(lines)], []
    state = path_state_at(path, ctx)
    if state["known"] and not state["exists"]:
        return [], [f"queue missing: {path}"]        # absent at T: the T answer is "no queue"
    text = read_text_at(path, ctx)
    if text is None:
        why = state.get("why") or "unreadable at T"
        ctx["queue_unknown"] = {"path": path, "why": why}
        if state["known"]:
            note_unknown_at(ctx, path, {"why": why})
        return [], []
    return [(i + 1, line) for i, line in enumerate(text.splitlines())], []


def split_requires(text):
    """[(before, condition)] split on each `requires:` / `requires ` phrase."""
    parts = re.split(r"\brequires:\s*", text, flags=re.I)
    if len(parts) == 1:
        return [("", "", "")]
    out = []
    for i, part in enumerate(parts[1:]):
        cond = part.split(" -> ")[0]
        cond = re.split(r"\.\s+(?=[A-Z-])", cond)[0]
        action = ""
        if " -> " in part:
            action = part.split(" -> ", 1)[1]
            action = re.split(r"\.\s+(?=[A-Z-])", action)[0]
        out.append((parts[0] if i == 0 else "", cond.strip(), action.strip()))
    return out


def date_from_line(text):
    m = re.search(r"(20\d{2}-\d{2}-\d{2})(?:T(\d{2}:\d{2}(?::\d{2})?Z?))?", text)
    if not m:
        return None
    day, clock = m.group(1), m.group(2)
    if clock:
        clock = clock.rstrip("Z")
        try:
            return parse_time(f"{day}T{clock}+00:00")
        except ValueError:
            return parse_time(day)
    return parse_time(day + "T23:59:59+00:00")


def eval_condition_text(text, ctx, line_date=None, lineno=None):
    """(met, why, facts) for a prose release condition. Unknown => not met."""
    facts = {"runs": [], "records": [], "dates": [], "owner": False, "paths": []}
    text = text.strip()
    if not text:
        return False, "no machine-readable condition", facts
    low = text.lower()
    reasons = []
    met = True
    if re.search(r"\bnothing external\b|\bnone\b|\bstop\b", low):
        return True, "no external condition", facts
    # run ids
    for rid in re.findall(r"\b[0-9a-f]{8}\b", text):
        if rid not in ctx["runs_by_manifest_id"]:
            continue
        run = ctx["runs"][rid]
        facts["runs"].append(rid)
        state = run["state_at"]
        ok = state in ("completed", "interrupted") and bool(run.get("report"))
        reasons.append(f"{rid} {state}")
        met = met and ok
    # record ids
    for mid in QUEUE_ID.findall(text):
        if mid.startswith("EXP-F") or mid not in ctx["records"]:
            continue
        rec = ctx["records"][mid]
        facts["records"].append(mid)
        ok = record_done(rec)
        reasons.append(f"{mid} {rec.get('status')}")
        met = met and ok
    # dates / clocks
    clock = re.search(r"(\d{2}):(\d{2})\s*UTC", text)
    if clock:
        base = line_date
        if base is None:
            base = date_from_line(text)
        if base:
            day = datetime.fromtimestamp(base / 1000, tz=timezone.utc).date()
            cand = int(datetime(day.year, day.month, day.day, int(clock.group(1)),
                                int(clock.group(2)), tzinfo=timezone.utc).timestamp() * 1000)
            if cand <= base:
                cand += 86400 * 1000
            facts["dates"].append(cand)
            bound(ctx, cand, f"a queue reset clock passes at {iso(cand)}")
            ok = ctx["at"] >= cand
            reasons.append(f"reset {iso(cand)}")
            met = met and ok
    day = re.search(r"(20\d{2}-\d{2}-\d{2})", text)
    if day and not clock:
        cand = parse_time(day.group(1) + "T00:00:00Z")
        facts["dates"].append(cand)
        bound(ctx, cand, f"a queue release date passes at {iso(cand)}")
        ok = ctx["at"] >= cand
        reasons.append(f"date {day.group(1)}")
        met = met and ok
    # owner conditions
    if re.search(r"\bowner\b|\baccount ui\b|\bapproval\b", low):
        facts["owner"] = True
        answered = False
        keys = content_tokens(text) - {"owner", "readback", "answer", "reply", "correction",
                                       "confirmed", "reading", "account"}
        if lineno:
            for later_no, later in ctx["queue"]:
                if later_no <= lineno:
                    continue
                l_low = later.lower()
                if "owner" not in l_low:
                    continue
                if not re.search(r"\byes\b|\bconfirmed\b|\b100%\b|\bowner: ok\b|\bsure\b|"
                                 r"\bapproved\b", l_low):
                    continue
                if keys and not any(k in l_low for k in keys):
                    continue
                answered = True
                facts["owner_line"] = later_no
                break
        for ow in ctx["owner_waits"]:
            if ow.get("status") == "cleared":
                answered = True
                break
        reasons.append("owner/account condition" +
                       (f" answered at queue.md:{facts.get('owner_line')}" if facts.get("owner_line") else ""))
        if not answered and not facts["runs"] and not facts["records"]:
            met = False
    for tok in path_tokens(text):
        facts["paths"].append(tok)
    if not reasons:
        return False, "prose condition with no checkable fact", facts
    return met, "; ".join(reasons), facts


# ----------------------------------------------------------------------------- sessions

CALL_MARGIN_S = 60        # slack past a call's own timeout; the same 60 s the rules use
TIMEOUT_CMD = re.compile(
    r"(?:^|[\s;&|(`])timeout\s+(?:-{1,2}[\w-]+(?:=\S+)?\s+)*(\d+(?:\.\d+)?)\s*([smhd]?)\b")
TIMEOUT_SCALE = {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}


def declared_timeout_s(block):
    """The longest timeout a tool call declares, in seconds; 0 when it declares none.

    Two places can declare one: the tool's own `timeout` argument (the harness stops the
    call there) and a `timeout N` in the command it runs (the command stops itself). The
    larger is the bound on how long the call may stay silent and still be alive. With
    neither, the call declares nothing and the observed-gap rule stands unchanged.
    """
    args = block.get("arguments")
    if args is None:
        args = block.get("args")
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = {}
    declared = 0.0
    if isinstance(args, dict):
        value = args.get("timeout")
        if isinstance(value, (int, float)) and value > 0:
            declared = float(value)
        command = args.get("command")
        if isinstance(command, str):
            for match in TIMEOUT_CMD.finditer(command):
                declared = max(declared, float(match.group(1)) *
                               TIMEOUT_SCALE.get(match.group(2) or "", 1))
    return int(declared)


def open_call(lines, at):
    """The newest tool call with no result at or before `at`, or None.

    One session line is one event. A `toolCall` block is answered by a later event whose
    `toolCallId` names it; one with no answer is still in flight, so what bounds the run's
    silence is that call's own declared timeout, never the observed gap alone. Scanned over
    the same window read_session already holds, with a byte prefilter so a long session
    costs one substring test per line.
    """
    calls, answered = {}, set()
    for raw in lines:
        if b"toolCall" not in raw and b"toolResult" not in raw and b"tool_call" not in raw:
            continue
        match = TS_BYTES.search(raw)
        if not match:
            continue
        ts = parse_time(match.group(1).decode("ascii", "replace"))
        if ts is None or (at is not None and ts > at):
            continue
        try:
            rec = json.loads(raw)
        except ValueError:
            continue
        msg = rec.get("message") or {}
        if not isinstance(msg, dict):
            continue
        role = msg.get("role")
        if role in ("toolResult", "tool"):
            cid = msg.get("toolCallId") or msg.get("tool_call_id") or ""
            if cid:
                answered.add(str(cid))
            continue
        if role != "assistant":
            continue
        for block in msg.get("content") or []:
            if isinstance(block, dict) and block.get("type") in ("toolCall", "tool_call"):
                cid = str(block.get("id") or "")
                if cid:
                    calls[cid] = block
    for cid in reversed(list(calls)):
        if cid not in answered:
            block = calls[cid]
            return {"id": cid, "name": str(block.get("name") or ""),
                    "declared_s": declared_timeout_s(block)}
    return None


def read_session(path, at=None, tail_bytes=65536):
    """(last_ts_ms, last_tool, events_read, open_call). Tail read unless --at needs a scan."""
    out = {"last_ts": None, "last_tool": None, "events": 0, "error": None,
           "open_call": None}
    if not path or not read_present(path):
        out["error"] = "no session file"
        return out
    size = read_size(path) or 0
    # a tail is enough when the file holds no event after the replay instant
    tail_only = at is None or (read_mtime_ms(path) or 0) <= at + 60_000
    data = read_bytes_tail(path, tail_bytes if (tail_only and size > tail_bytes) else 0)
    if data is None:
        out["error"] = "unreadable session"
        return out
    for data in _session_slices(path, data, at, tail_bytes, tail_only):
        lines = data.splitlines()
        out["events"] = len(TS_BYTES.findall(data))
        for raw in reversed(lines):
            match = TS_BYTES.search(raw)
            if not match:
                continue
            ts = parse_time(match.group(1).decode("ascii", "replace"))
            if ts is None or (at is not None and ts > at):
                continue
            out["last_ts"] = ts
            out["open_call"] = open_call(lines, at)
            try:                       # only the newest record is parsed as JSON
                rec = json.loads(raw)
            except ValueError:
                break
            msg = rec.get("message") or {}
            if isinstance(msg, dict) and msg.get("role") == "assistant":
                for block in msg.get("content") or []:
                    if isinstance(block, dict) and block.get("type") in ("toolCall", "tool_call"):
                        target = block.get("arguments") or block.get("args") or ""
                        if isinstance(target, dict):
                            target = target.get("command") or next(iter(target.values()), "")
                        out["last_tool"] = f"{block.get('name')}: {str(target)[:70]}"
            return out
    return out


def _session_slices(path, data, at, tail_bytes, tail_only):
    """The tail first; the whole file only when the tail holds no event before `at`."""
    yield data
    if at is not None and tail_only and len(data) >= tail_bytes:
        blob = read_bytes(path)
        if blob is not None:
            yield blob


GAP_TAIL_BYTES = 96_000


def gap_stats(session_paths):
    """p99 and max silence between consecutive session events, in ms."""
    gaps = []
    for path in session_paths:
        prev = None
        for line in read_lines_tail(path, GAP_TAIL_BYTES):
            match = TS_RE.search(line)
            if not match:
                continue
            ts = parse_time(match.group(1))
            if prev is not None and ts > prev:
                gaps.append(ts - prev)
            prev = ts
    gaps.sort()
    if not gaps:
        return 120_000, 1_080_000
    p99 = gaps[min(len(gaps) - 1, int(len(gaps) * 0.99))]
    return p99, gaps[-1]


# ----------------------------------------------------------------------------- project context

INDEX_MIN = 3          # a file must name this many runs before it can be an index
INDEX_RATIO = 0.20     # ... and this share of the runs that existed when it was written


def norm_token(token):
    """A path token without the punctuation a sentence wraps it in, keeping ../ intact."""
    token = token.strip("`'\"()[] ")
    token = token.rstrip(".,;:")
    token = re.sub(r":\d+(?:-\d+)?$", "", token)
    while token.startswith("./"):          # a leading ./ is noise; ../ is a real step
        token = token[2:]
    return token


def cite_path(token, base_dirs, exists=None):
    """The one absolute path a citation of `token` denotes when read from `base_dirs`.

    Stage 1c: a reference is use of file F only when it resolves to F's real path. Absolute
    and ~ paths are their own answer; a relative or bare name is resolved against the
    referencing document's directory (the run's cwd for a brief or report), first base that
    has the file winning. A bare name that lands on a different file, or on nothing, is not
    a citation of F -- a brief that names `out.md` talks about its own directory's `out.md`.
    `exists` is the existence test at the census instant (path_exists_at under `--at`), so a
    citation of a file that only appears later does not resolve in a replay.
    """
    exists = exists or read_present
    token = norm_token(token)
    if not token or token.startswith("http") or "://" in token:
        return None
    if token.startswith("~"):
        return os.path.normpath(os.path.expanduser(token))
    if os.path.isabs(token):
        return os.path.normpath(token)
    for base in base_dirs:
        if not base:
            continue
        cand = os.path.normpath(os.path.join(expand(base), token))
        if exists(cand):
            return cand
    return None


def token_keys(token):
    """The names a citation of this path can use: full path, last two segments, basename."""
    parts = [p for p in norm_token(token).split("/") if p and p not in ("~", ".", "..")]
    if not parts:
        return set()
    keys = {"/".join(parts), parts[-1]}
    if len(parts) >= 2:
        keys.add("/".join(parts[-2:]))
    return {k for k in keys if len(k) >= 4}


TAIL_BEFORE = re.compile(r"[\w.@+~/-]*$")
MAX_SCAN_TOKENS = 400


def scan_tokens(text):
    """Cheap path tokens for the corpus index: extension-bearing words with their dir prefix.

    One pass of FILE_TOKEN (a much cheaper regex than PATH_TOKEN over a whole document) plus
    the run of path characters immediately before each hit. Capped per file: a document that
    cites more than MAX_SCAN_TOKENS files is a listing anyway.
    """
    out = set()
    for match in FILE_TOKEN.finditer(text):
        tail = TAIL_BEFORE.search(text, max(0, match.start() - 90), match.start())
        out.add((tail.group(0) if tail else "") + match.group(0))
        if len(out) >= MAX_SCAN_TOKENS:
            break
    return out


def corpus_scan(paths, runs, targets=(), exists=None, read=None):
    """Role-aware mention index built from one pass over the text corpus.

    A file's role is derived, never a filename list: a file that names a large share of
    the run population (>= INDEX_RATIO of the runs that existed when it was written, and
    at least INDEX_MIN runs) is an `index` -- it lists runs, so naming one is not using
    it. Every other file is a `consumer`.

    `resolved` is the stage-1c index: a document's citation of a path, resolved against
    that document's own directory (cite_path), keyed by the absolute path it denotes. Only
    tokens whose basename some run's report names are resolved -- nothing else can be a
    run's output, so nothing else needs an index entry.

    Returns {ids: token -> [(mtime, path, role)], paths: name -> [...], resolved: abspath
    -> [...], role: path -> role, files: n, indexes: n}.
    """
    starts = sorted(r["started_ms"] for r in runs if r.get("started_ms"))
    wanted = set(targets)
    ids, names = defaultdict(list), defaultdict(list)
    resolved = defaultdict(list)
    roles = {}
    for path, mtime in paths:
        text = None
        size = read_size(path)
        if size is None or size > 4_000_000:
            continue
        # stage 1f: the reader is the T-view, so a corpus document is its content at T
        if read is not None:
            text = read(path)
        else:
            text = read_text(path, errors="replace")
        if text is None:
            continue
        if "from census.jsonl; do not edit" in text[:400]:
            continue
        found = set(RUN_ID.findall(text))
        existed = bisect.bisect_right(starts, mtime)
        role = ("index" if existed and len(found) >= INDEX_MIN and
                len(found) / existed >= INDEX_RATIO else "consumer")
        roles[path] = role
        for token in found:
            ids[token].append((mtime, path, role))
        if role == "index":
            continue        # a register's cells are list entries, not acts of use
        directory = os.path.dirname(path)
        for raw in scan_tokens(text):
            token = norm_token(raw)
            for key in token_keys(token):
                names[key].append((mtime, path, role))
            base = os.path.basename(token)
            if base in wanted:
                cand = cite_path(token, (directory,), exists=exists)
                if cand:
                    resolved[cand].append((mtime, path, role))
    return {"ids": dict(ids), "paths": dict(names), "resolved": dict(resolved),
            "role": roles, "files": len(roles),
            "indexes": sum(1 for r in roles.values() if r == "index")}


def reported_basenames(runs):
    """Basenames of every file a run's report names -- the only files that can be outputs."""
    out = set()
    for run in runs:
        for match in FILE_TOKEN.finditer(run.get("report") or ""):
            out.add(match.group(0))
    return out


def output_names(run, ctx):
    """Distinctive names for a run's output paths: cited by name, not shared boilerplate."""
    cache = ctx.setdefault("_names", {})
    if run["id"] in cache:
        return cache[run["id"]]
    scan, out = ctx.get("scan") or {}, []
    owners = name_owners(ctx)
    for token, _path in run_written(run, ctx):
        for key in token_keys(token):
            base = key.rsplit("/", 1)[-1]
            if "/" not in key and len(key) < 8:
                continue                      # too short to be a name of its own
            if owners.get(base, 0) > 2:
                continue                      # several runs write that name: ambiguous
            files = {p for (_m, p, _r) in scan.get("paths", {}).get(key, ())}
            if len(files) <= MAX_NAME_FILES and key not in out:
                out.append(key)
    cache[run["id"]] = out
    return out


MAX_NAME_FILES = 8


def name_owners(ctx):
    """How many runs' reports name each output basename (an ambiguity count, not a list)."""
    if "_name_owners" in ctx:
        return ctx["_name_owners"]
    owners = defaultdict(int)
    for run in ctx["runs"].values():
        for base in {os.path.basename(t.rstrip("/"))
                     for t in path_tokens(run.get("report") or "")}:
            owners[base] += 1
    ctx["_name_owners"] = owners
    return owners


def recent_files(globs, since_ms, limit=1200, max_bytes=12_000_000):
    out, seen, total = [], set(), 0
    for pattern in globs:
        for path in read_glob(pattern, recursive=True):
            if path in seen or not read_isfile(path):
                continue
            seen.add(path)
            mtime = read_mtime_ms(path)
            size = read_size(path)
            if mtime is None or size is None:
                continue
            if mtime >= since_ms:
                out.append((path, mtime, size))
    out.sort(key=lambda item: item[1], reverse=True)
    kept = []
    for path, mtime, size in out:
        if len(kept) >= limit or total + size > max_bytes:
            break
        kept.append((path, mtime))
        total += size
    return kept


# ----------------------------------------------------------------------------- runs

def silence_budget_ms(max_gap_ms, call):
    """How long a running agent may be silent before the census calls it dead.

    An open tool call is a run waiting on something that will not write to the session until
    it returns, so the bound is that call's own declared timeout plus a margin -- not the
    longest gap the session happened to show. With no open call, or a call that declares no
    timeout, the observed-gap rule stands unchanged.
    """
    budget = max_gap_ms
    declared = int((call or {}).get("declared_s") or 0)
    if declared:
        budget = max(budget, (declared + CALL_MARGIN_S) * 1000)
    return budget


def silence_why(quiet_s, max_gap_ms, call):
    """The one-line reason a silent run was called dead, naming the bound that decided it."""
    declared = int((call or {}).get("declared_s") or 0)
    if declared and (declared + CALL_MARGIN_S) * 1000 > max_gap_ms:
        return (f"silent {quiet_s}s > the open {(call or {}).get('name') or 'tool'} call's "
                f"declared timeout {declared}s + {CALL_MARGIN_S}s margin")
    return f"silent {quiet_s}s > max observed gap {max_gap_ms // 1000}s"


def derive_runs(ctx):
    at = ctx["at"]
    lines = []
    max_gap = ctx["max_gap_ms"]
    for run in ctx["runs"].values():
        started, ended = run["started_ms"], run["ended_ms"]
        if started is None or started > at:
            if started is not None:
                bound(ctx, started, f"run {run['id']} starts at {iso(started)}")
            continue
        if ctx["since"] and started < ctx["since"]:
            continue
        if ctx.get("window_len_ms"):
            bound(ctx, started + ctx["window_len_ms"] + 1,
                  f"run {run['id']} leaves the {ctx['window_len_ms'] // 3600_000} h window")
        state = run.get("state") or "unknown"
        state_at = state
        if state_at == "completed" and ended and ended > at:
            state_at = "running"      # at a past instant it had not finished
            bound(ctx, ended, f"run {run['id']} reaches its recorded end {iso(ended)}")
        run["state_at"] = state_at
        live = {"last_event": None, "last_tool": None, "gap_s": None, "quiet_s": None,
                "events": None, "open_call": None}
        session = read_session(run.get("sessionFile"), at=at)
        if session["error"]:
            live["error"] = session["error"]
        live["open_call"] = session.get("open_call")
        if session["last_ts"]:
            live["last_event"] = iso(session["last_ts"])
            live["last_tool"] = session["last_tool"]
            live["quiet_s"] = max(0, (at - session["last_ts"]) // 1000)
        live["events"] = session["events"]
        evidence = []
        disposition, basis = None, "derived"
        followups, needs_read = [], []
        if run.get("broken"):
            disposition, basis = "UNKNOWN", "read"
            evidence.append({"kind": "manifest", "ref": run["broken"], "why": "manifest unreadable"})
        elif state_at == "failed":
            disposition = "FAILED"
            evidence.append({"kind": "manifest", "ref": run["path"], "why": "state=failed"})
        elif state_at not in ("completed",):
            quiet = live.get("quiet_s")
            if quiet is None:
                disposition = "UNKNOWN"
                basis = "read"
                evidence.append({"kind": "session", "ref": run.get("sessionFile") or "-",
                                 "why": "running, no session event found"})
            elif quiet * 1000 > silence_budget_ms(max_gap, live.get("open_call")):
                disposition = "DIED"
                evidence.append({"kind": "session", "ref": run.get("sessionFile"),
                                 "why": silence_why(quiet, max_gap, live.get("open_call"))})
                followups.append("no stop record; decide stop or restart")
            else:
                disposition = "RUNNING"
                last_ts = parse_time(live.get("last_event")) or at
                budget_s = silence_budget_ms(max_gap, live.get("open_call")) // 1000
                dies = last_ts + (budget_s + 1) * 1000
                bound(ctx, dies, f"run {run['id']}: its silence passes the {budget_s} s "
                                 f"budget at {iso(dies)}")
                if quiet * 1000 > ctx["p99_gap_ms"]:
                    followups.append(f"quiet flag: {quiet}s > p99 {ctx['p99_gap_ms'] // 1000}s")
                else:
                    p99_s = ctx["p99_gap_ms"] // 1000
                    bound(ctx, last_ts + (p99_s + 1) * 1000,
                          f"run {run['id']}: the p99 quiet flag appears at {p99_s} s")
                why = f"last event {live['last_event']}, quiet {quiet}s"
                call = live.get("open_call") or {}
                if call.get("declared_s"):
                    why += (f"; the {call.get('name') or 'tool'} call it is waiting on is "
                            f"open with a declared timeout {call['declared_s']}s, so silence "
                            f"alone is not death")
                evidence.append({"kind": "session", "ref": run.get("sessionFile"), "why": why})
        else:
            if ended is None:
                unbounded(ctx, f"run {run['id']} is completed with no end time, so its "
                               f"evidence window grows with the clock")
            names = output_names(run, ctx)
            outputs = run_outputs(run, ctx)
            promise = run_promise(run, ctx)
            queue_owed = run_queue_followup(run, ctx)
            hold_owed = ctx.get("run_owed", {}).get(run["id"])
            if hold_owed and not queue_owed:
                queue_owed = {"evidence": hold_owed["evidence"] + [
                                  {"kind": "absence", "ref": "-",
                                   "why": "its release is met; no run or commit carries the work"}],
                              "needs_read": list(hold_owed.get("needs_read") or []),
                              "followups": [f"queue.md:{hold_owed['id'].split(':')[-1]} names "
                                            f"work this run owes; release met, nothing started"]}
            held = ctx.get("run_holds", {}).get(run["id"])
            if held:
                disposition = "HELD"
                basis = held["basis"]
                evidence.extend(held["evidence"])
                followups.extend(held["followups"])
            elif promise:
                disposition = "OPEN-FOLLOWUP"
                basis = promise["basis"]
                evidence.extend(promise["evidence"])
                needs_read.extend(promise["needs_read"])
                followups.extend(promise["followups"])
                landed, why = run_landed(run, ctx, names)
                if landed:
                    evidence.append({"kind": "commit", "ref": why[0]["ref"],
                                     "why": "code landed, but this promise is unmet"})
            elif queue_owed:
                disposition = "OPEN-FOLLOWUP"
                basis = "read"
                evidence.extend(queue_owed["evidence"])
                needs_read.extend(queue_owed["needs_read"])
                followups.extend(queue_owed["followups"])
                landed, why = run_landed(run, ctx, names)
                if landed:
                    evidence.append({"kind": "commit", "ref": why[0]["ref"],
                                     "why": "code landed, but the queue still names work owed"})
            elif (land := run_landed(run, ctx, names))[0]:
                disposition = "LANDED"
                evidence.extend(land[1])
            elif (cons := run_consumed(run, ctx, names))[0]:
                cwhy = cons[1]
                disposition = "CONSUMED"
                evidence.append({"kind": "citation", "ref": cwhy["ref"], "why": cwhy["why"]})
            elif outputs:
                disposition = "OPEN-FOLLOWUP"
                basis = "read"
                evidence.append({"kind": "path", "ref": outputs[0],
                                 "why": f"{len(outputs)} output file(s) exist; no later artefact "
                                        f"names them (an output existing is not an act of use)"})
                followups.append("nothing cites this output: use it or drop it")
            else:
                disposition = "OPEN-FOLLOWUP"
                evidence.append({"kind": "report", "ref": run["path"],
                                 "why": "completed; report names no landed commit or path, and no "
                                        "later artefact cites it"})
                followups.append("nothing cites this output: use it or drop it")
        lines.append({
            "kind": "run", "id": run["id"], "label": run.get("title") or run["id"],
            "started": iso(started), "ended": iso(ended), "state": state_at,
            "disposition": disposition, "basis": basis, "evidence": evidence,
            "live": live, "followups": followups, "needs_read": needs_read,
            "cwd": run.get("cwd"), "as_of": iso(at),
            "_sort": started or 0,
        })
    return lines


def report_commits(run, ctx):
    """[((repo, entry))] for every commit the report names that resolves inside the window.

    The window is the run's own life with 5 min of slack before it and 2 h after: a commit
    the report names almost always lands while the run is still writing.
    """
    report = run.get("report") or ""
    start_s = (run["started_ms"] or 0) // 1000 - 300
    end_s = (run["ended_ms"] or run["started_ms"] or ctx["at"]) // 1000 + 7200
    cache = ctx.setdefault("_commits", {})
    if run["id"] in cache:
        return cache[run["id"]]
    out = []
    for cand in sorted(set(COMMIT.findall(report))):
        for repo in ctx.get("repos") or []:
            sha = repo.resolve_commit(cand)
            if not sha:
                continue
            entry = next((c for c in repo.commits if c[0] == sha), None)
            if entry is None or not (start_s <= entry[1] <= end_s):
                continue
            out.append((repo, entry))
    cache[run["id"]] = out
    return out


def run_landed(run, ctx, names):
    """A commit the report names, in the window, that this run can own.

    Class F-LAND (stage 1b): the same-sentence verb rule is gone; any commit named in the
    report counts when it resolves in a configured repo and lies inside the window. It must
    also be attributable -- the commit touches a path the report names, or its subject names
    an id the report names. A SHA quoted only as a position ("repo read-only at 7aea52c",
    "settle gate 0ac15d9") belongs to another run and never lands this one.
    """
    report = run.get("report") or ""
    ids = set(REC_ID.findall(report))
    named = {norm_token(t) for t in path_tokens(report)}
    evidence = []
    for repo, entry in report_commits(run, ctx):
        sha, epoch, subject, changed = entry
        touched = sorted({c for c in changed
                          for n in named
                          if c == n or c.endswith("/" + n) or n.endswith("/" + c)})
        id_hit = next((i for i in sorted(ids) if i in subject), None)   # order: one answer
        if not touched and not id_hit:
            continue
        why = (f"report names {sha[:7]}; commit {iso(epoch * 1000)} touches "
               f"{', '.join(touched[:2])}" if touched else
               f"report names {sha[:7]}; commit {iso(epoch * 1000)} subject names {id_hit}")
        evidence.append({"kind": "commit", "ref": f"{repo.root}:{sha[:7]}", "why": why})
        return True, evidence
    return False, evidence


def build_file_index(roots, skip=(".git", "node_modules", "__pycache__", ".venv", "venv")):
    index = {}
    count = 0
    for root in roots:
        root = expand(root)
        if not read_isdir(root):
            continue
        for dirpath, dirnames, filenames in read_walk(root):
            dirnames[:] = [d for d in dirnames if d not in skip]
            for name in filenames:
                count += 1
                index.setdefault(name, []).append(os.path.join(dirpath, name))
            if count > 200000:
                return index
    return index


def git_root(path):
    """The root of the git repo holding `path` (its own directory when it is one), or "".

    Class F-HELD, stage 1f (F-HELD "replay-input"). A replay input can sit outside every
    configured repo: the queue and the workdir files lived in a directory that is not one
    of them, so `--at` could only report "unknown" about every hold and owner derived from
    them even after that directory got a history of its own (2026-11-17). The root is
    found by walking up from the input, never from a list, so a directory that becomes a
    repo is replayed at T without a config edit -- and a directory with no history still
    gets the mtime rule.
    """
    if not path:
        return ""
    here = os.path.abspath(expand(str(path)))
    if not read_isdir(here):
        here = os.path.dirname(here)
    while here:
        if read_presence(os.path.join(here, ".git")):
            return here
        parent = os.path.dirname(here)
        if parent == here:
            return ""
        here = parent


def input_paths(project):
    """The configured paths a replay reads content from, a glob reduced to its literal root."""
    out = []
    for key in ("queue", "records", "approvals"):
        if project.get(key):
            out.append(str(project[key]))
    for key in ("item_lists", "pages", "page_roots", "workdirs", "route_files"):
        out.extend(str(pattern) for pattern in project.get(key) or [])
    return out


def add_input_repos(repos, project):
    """Add the repo that holds each configured input, unless a configured repo owns it.

    Stage 1f, the queue/workdir half of F-HELD "replay-input": the T-view is a property of
    a path, not of a hand-written list of repos. Configured repos keep their order and
    answer first for their own paths (the record store and the skills repo); a discovered
    repo is appended, so no path that has a history today changes hands.
    """
    known = [r.root for r in repos]
    for pattern in input_paths(project):
        literal = re.split(r"[*?\[]", expand(pattern))[0]
        root = literal if read_isdir(literal) else os.path.dirname(literal.rstrip("/"))
        root = git_root(root)
        if not root or root in known:
            continue
        if any(k == root or k.startswith(root + os.sep) for k in known):
            continue                     # a configured repo already owns this path
        known.append(root)
        repos.append(Repo(root))


def repo_relative(path, ctx):
    """(repo, repo-relative posix path) when `path` lives inside a configured repo."""
    abs_path = os.path.abspath(path)
    for repo in ctx.get("repos") or []:
        if abs_path == repo.root or abs_path.startswith(repo.root + os.sep):
            return repo, os.path.relpath(abs_path, repo.root).replace(os.sep, "/")
    return None, None


def path_state_at(path, ctx):
    """One existence/content-at-T decision point: what this path was at ctx["at"].

    Class F-HELD, stages 1d-1e. `--at T` used to judge repo paths by today's tree (1d) and
    to read content, mtimes and plan docs as they are now (1e). Returns

        {"exists": bool,    # did it exist at T?  (1d rule, unchanged)
         "mtime": int|None, # last write at or before T, when that is known
         "present": bool,   # does it exist on disk now?
         "known": bool,     # is its state at T knowable at all?
         "why": str}        # when not known: why, in words fit for the report

    exists=True under `--at` means the repo's history at T carries it (a file or a
    directory prefix) or its mtime <= T; outside a repo the mtime rule is unchanged, and
    without `--at` a repo path exists if it exists now. `known` is False only for a file
    that is on disk today, was written after T, and sits outside every readable repo
    history: then its content at T is unknown, so no reader may use it as present and the
    unknown is reported (note_unknown_at).
    """
    cache = ctx.setdefault("_state_at", {})
    key = os.path.abspath(path)
    if key in cache:
        return cache[key]
    at = ctx["at"]
    replay = bool(ctx.get("replay"))
    disk = read_mtime_ms(path)
    present = disk is not None
    repo, rel = repo_relative(path, ctx) if replay else (None, None)
    fresh_after = present and disk is not None and disk > at + 60_000
    if replay and repo is not None:
        tree = repo.tree_at(at)
        if tree is None:
            note_replay_error(ctx, repo)
            disk_le = present and disk is not None and disk <= at + 60_000
            state = {"exists": bool(disk_le), "mtime": disk if disk_le else None,
                     "present": present, "known": True, "why": ""}
        elif rel in ("", ".") or rel in tree["dirs"]:
            state = {"exists": True, "mtime": disk, "present": present,
                     "known": True, "why": ""}
        elif rel in tree["files"]:
            if present and disk is not None and disk <= at + 60_000:
                state = {"exists": True, "mtime": disk, "present": True,
                         "known": True, "why": ""}
            else:
                committed = repo.commit_ms_at(rel, at)
                state = {"exists": True, "mtime": committed if committed is not None else at,
                         "present": present, "known": True, "why": ""}
        elif present and disk is not None and disk <= at + 60_000:
            state = {"exists": True, "mtime": disk, "present": True,
                     "known": True, "why": ""}
        elif not tree.get("sha") and repo.first_ms:
            # versioned now, but the repo's history starts after T (stage 1f)
            state = {"exists": False, "mtime": None, "present": present, "known": False,
                     "why": (f"{repo.root}: its history starts {iso(repo.first_ms)}, after T, "
                             f"so what this file held at T is unknown")}
        else:
            state = {"exists": False, "mtime": None, "present": present,
                     "known": not fresh_after,
                     "why": (f"written {iso(disk)}, after T; an untracked file has no history "
                             f"to say what it was at T" if fresh_after else "")}
    elif not present:
        state = {"exists": False, "mtime": None, "present": False, "known": True, "why": ""}
    elif not replay or disk <= at + 60_000:
        state = {"exists": True, "mtime": disk, "present": True, "known": True, "why": ""}
    else:
        state = {"exists": False, "mtime": None, "present": True, "known": False,
                 "why": f"written {iso(disk)}, after T; outside any repo history, so what it "
                        f"held at T is unknown"}
    cache[key] = state
    return state


def path_exists_at(path, ctx):
    """Does this path exist at ctx["at"]? (existence half of path_state_at)"""
    return path_state_at(path, ctx)["exists"]


def note_unknown_at(ctx, path, state):
    """One visible record per path the replay could not judge: never a silent present."""
    unknown = ctx.setdefault("replay_unknown", {})
    key = os.path.abspath(path)
    if key in unknown:
        return
    unknown[key] = state.get("why") or "state at T unknown"


def read_text_at(path, ctx):
    """The file's content as of ctx["at"], or None. Never content written after T.

    Outside a repo a file whose mtime is after T is not read at all and is reported as
    unknown (note_unknown_at); inside a repo the version committed at or before T is read
    from git, so a working copy edited after T cannot leak into a replay. Without `--at`
    this is an ordinary read.
    """
    cache = ctx.setdefault("_text_at", {})
    key = os.path.abspath(path)
    if key in cache:
        return cache[key]
    state = path_state_at(path, ctx)
    text = None
    if not state["known"]:
        note_unknown_at(ctx, path, state)
    elif state["exists"]:
        repo, rel = repo_relative(path, ctx) if ctx.get("replay") else (None, None)
        if repo is not None and rel not in ("", "."):
            tree = repo.tree_at(ctx["at"])
            # The commit is the T-view when the file is tracked at T: read it unless a copy
            # on disk is provably no newer than T (then the bytes are the same). A workdir
            # file deleted after T still reads as it was -- absent now says nothing about T.
            if tree is not None and rel in tree["files"]:
                disk = read_mtime_ms(path)
                if disk is None or disk > ctx["at"] + 60_000:
                    text = repo.content_at(rel, ctx["at"])
                    if text is None:
                        ctx.setdefault("errors", []).append(
                            f"replay: {path} is in history at T but its committed content could "
                            f"not be read; treated as unknown")
                    cache[key] = text
                    return text
        text = read_text(path, errors="replace")
    cache[key] = text
    return text


def list_dir_at(directory, ctx):
    """The entry names a directory holds at ctx["at"], or None when it is not there at T.

    Class F-HELD, stage 1f: the T-view for a *listing*. A loader that lists a directory to
    decide which inputs exist must list it as it was at T. Inside a repo the names are the
    commit tree's direct children at T plus any file on disk whose mtime says it was there
    (path_state_at); a file written after T is reported unknown and never listed. Without
    `--at` this is os.listdir().
    """
    cache = ctx.setdefault("_dir_at", {})
    key = os.path.abspath(directory)
    if key in cache:
        return cache[key]
    if not ctx.get("replay"):
        try:
            names = sorted(read_listdir(directory))
        except OSError:
            names = None
        cache[key] = names
        return names
    try:
        present = sorted(read_listdir(directory)) if read_isdir(directory) else []
    except OSError:
        present = []
    repo, rel = repo_relative(directory, ctx)
    tree = repo.tree_at(ctx["at"]) if repo is not None else None
    if repo is not None and tree is None:
        note_replay_error(ctx, repo)
    names = set()
    if tree is not None:
        prefix = "" if rel in ("", ".", None) else rel.rstrip("/") + "/"
        for path in tree["files"]:
            if not path.startswith(prefix):
                continue
            child = path[len(prefix):]
            if child and "/" not in child:
                names.add(child)
    for name in present:
        state = path_state_at(os.path.join(directory, name), ctx)
        if state["exists"]:
            names.add(name)
        elif not state["known"]:
            note_unknown_at(ctx, os.path.join(directory, name), state)
    if not names and not read_isdir(directory):
        cache[key] = None
        return None
    cache[key] = sorted(names)
    return cache[key]


def note_replay_error(ctx, repo):
    """A configured repo whose history cannot be read is a visible error, not a silent pass."""
    seen = ctx.setdefault("_replay_errors", set())
    root = repo.root
    if root in seen:
        return
    seen.add(root)
    ctx.setdefault("errors", []).append(
        f"replay: git history of {root} unreadable; paths under it judged by mtime alone")


def resolve_path(token, run, ctx):
    """(absolute path, guess relative to a repo) or None. Read-only existence check."""
    token = token.strip()
    if token.startswith("http") or "://" in token:
        return None
    if "/" not in token.rstrip("/") and token in ctx.get("file_index", {}):
        for cand in ctx["file_index"][token]:
            if not path_exists_at(cand, ctx):
                continue
            rel = None
            for repo in ctx["repos"]:
                if cand.startswith(repo.root + os.sep):
                    rel = os.path.relpath(cand, repo.root)
                    break
            return (cand, rel or token)
    # a repo-relative name may live under a sub-skill dir: own/pathfinder/templates/x.md
    if "/" in token:
        base = token.rstrip("/").split("/")[-1]
        for cand in ctx.get("file_index", {}).get(base, []):
            norm = cand.replace(os.sep, "/")
            if norm.endswith("/" + token.lstrip("./")) or norm.endswith("/" + token.lstrip("/")):
                if not path_exists_at(cand, ctx):
                    continue
                rel = None
                for repo in ctx["repos"]:
                    if cand.startswith(repo.root + os.sep):
                        rel = os.path.relpath(cand, repo.root)
                        break
                return (cand, rel or token)
    # a page route is implemented when the page app's source names it (at T, stage 1e)
    if token.startswith("/") and ctx.get("route_files"):
        for route_file in ctx["route_files"]:
            text = read_text_at(route_file, ctx)
            if text and token.strip("/") in text:
                return (route_file, None)
    cands = []
    if token.startswith("~"):
        cands.append(expand(token))
    elif os.path.isabs(token):
        cands.append(expand(token))
        for root in ctx["page_roots"]:
            cands.append(os.path.join(root, token.lstrip("/")))
    else:
        bases = []
        if ctx.get("profile_dir"):
            bases.append(ctx["profile_dir"])
        if run and run.get("cwd"):
            bases.append(run["cwd"])
        bases.extend(r.root for r in ctx["repos"])
        bases.extend(ctx.get("path_bases") or [])
        bases.append(expand("~"))
        for base in bases:
            if base:
                cands.append(os.path.join(base, token))
    for cand in cands:
        if not path_exists_at(cand, ctx):
            continue
        rel = None
        for repo in ctx["repos"]:
            if cand.startswith(repo.root + os.sep):
                rel = os.path.relpath(cand, repo.root)
                break
        return (cand, rel or token)
    return None


def output_paths(run, ctx):
    """[(token, absolute path)] for files the report names that exist now.

    A bare name ("out.md") exists in many workdirs; the run's own cwd wins, so a run is
    never credited with another agent's file of the same name.
    """
    out = []
    cwd = expand(run.get("cwd") or "") if run.get("cwd") else ""
    for token in path_tokens(run.get("report") or ""):
        cand = None
        if cwd:
            direct = os.path.join(cwd, token)
            if path_exists_at(direct, ctx):
                cand = direct
        if cand is None:
            resolved = resolve_path(token, run, ctx)
            if not resolved:
                continue
            cand = resolved[0]
            if cwd and not os.path.abspath(cand).startswith(os.path.abspath(cwd) + os.sep):
                for other in ctx.get("file_index", {}).get(os.path.basename(token), ()):
                    if os.path.abspath(other).startswith(os.path.abspath(cwd) + os.sep) and \
                            path_exists_at(other, ctx):
                        cand = other
                        break
        out.append((token, cand))
    return out


def run_written(run, ctx):
    """[(token, path)] for files the run itself wrote: named in the report and modified
    inside its own window. A report that merely mentions someone else's file does not make
    that file its output."""
    cache = ctx.setdefault("_written", {})
    if run["id"] in cache:
        return cache[run["id"]]
    start = run["started_ms"] or 0
    end = run["ended_ms"] or ctx["at"]
    out = []
    for token, path in output_paths(run, ctx):
        mtime = read_mtime_ms(path)
        if mtime is None:
            continue
        if start - 300_000 <= mtime <= end + 600_000:
            out.append((token, path))
    cache[run["id"]] = out
    return out


def run_outputs(run, ctx):
    """Existing files the run itself wrote and names as outputs."""
    return [token for token, _path in run_written(run, ctx)]


def near_directory(child, parent):
    return child == parent or child.startswith(parent + os.sep) or parent.startswith(child + os.sep)


def only_file_with_name(name, ctx):
    """The one file at `at` that carries this basename, or None when absent or ambiguous.

    A bare name is a citation of F only when the name can denote nothing else: exactly one
    file in the index carries it. Two files with the same basename (two runs' `out.md`) make
    the bare name ambiguous, so it stops counting as a citation of either.
    """
    cache = ctx.setdefault("_unique_names", {})
    if name in cache:
        return cache[name]
    hits = []
    for cand in ctx.get("file_index", {}).get(name, ()):
        if not path_exists_at(cand, ctx):
            continue
        hits.append(os.path.normpath(os.path.abspath(cand)))
        if len(hits) > 1:
            break
    cache[name] = hits[0] if len(hits) == 1 else None
    return cache[name]


def runs_by_cwd(ctx):
    """Run list per normalized working directory (cheap index, built once)."""
    if "_runs_by_cwd" not in ctx:
        index = defaultdict(list)
        for run in ctx["runs"].values():
            cwd = run.get("cwd")
            if cwd:
                index[os.path.normpath(os.path.abspath(cwd))].append(run)
        ctx["_runs_by_cwd"] = dict(index)
    return ctx["_runs_by_cwd"]


def brief_for_own_output(doc, base, doc_ms, ctx):
    """True when `doc` is the brief that told a run in its own directory to write `base`.

    A brief naming a file its own run writes is never use of an earlier run's file of that
    name: the name is the new output the brief asks for. The test is a run in the document's
    directory that started at or after the document was written and wrote that path.
    """
    directory = os.path.dirname(doc)
    for other in runs_by_cwd(ctx).get(directory, ()):
        if (other["started_ms"] or 0) < doc_ms:
            continue
        path = os.path.normpath(os.path.join(directory, base))
        if path in run_own_norms(other, ctx):
            return True
    return False


def consumer_cites(run, ctx, after):
    """A later *consumer* document that cites an output of this run, by its real path.

    Three ways count, all path-identity (stage 1c):
      - the document sits with the output (same, parent or child directory), so a bare
        `out.md` there denotes this file by construction -- dirs are per-run workdirs;
      - elsewhere, the document's citation resolves to the output's exact absolute path
        (corpus_scan's `resolved` index: relative against the document's directory, or
        absolute, or ~);
      - elsewhere, a bare name that is unambiguous in the corpus (only_file_with_name).
    A citation that resolves to a different file, or names a file the run itself wrote, is
    never use. An index never counts (corpus_scan). `after` is the run's end: a document
    written before or while the run ran cannot have used its output.
    """
    scan = ctx.get("scan") or {}
    written = run_written(run, ctx)
    own = {os.path.normpath(os.path.abspath(p)) for _t, p in written}
    hits = []
    for token, abs_path in written:
        target = os.path.normpath(os.path.abspath(abs_path))
        base = os.path.basename(target)
        out_dir = os.path.dirname(target)
        unique = only_file_with_name(base, ctx) == target
        named = sorted(scan.get("paths", {}).get(base, ()))
        for mtime, path, role in named:
            if role != "consumer" or mtime <= after:
                continue
            doc = os.path.normpath(os.path.abspath(path))
            if doc in own:
                continue                      # the run's own text is not a later reader
            if brief_for_own_output(doc, base, mtime, ctx):
                continue                      # a brief commissioning its own run's file
            if near_directory(os.path.dirname(doc), out_dir):
                hits.append((mtime, path, f"{os.path.basename(path)} ({iso(mtime)}) sits with "
                                           f"its output and names {base}"))
                break
            if unique:
                hits.append((mtime, path, f"{os.path.basename(path)} ({iso(mtime)}) names "
                                           f"{base}, the only file of that name"))
                break
        for mtime, path, role in sorted(scan.get("resolved", {}).get(target, ())):
            if role != "consumer" or mtime <= after:
                continue
            doc = os.path.normpath(os.path.abspath(path))
            if doc in own or brief_for_own_output(doc, base, mtime, ctx):
                continue
            hits.append((mtime, path, f"{os.path.basename(path)} ({iso(mtime)}) cites "
                                      f"{token} and the citation resolves there"))
            break
    return sorted(hits)


def run_brief_tokens(other, ctx):
    """The path tokens in a run's brief (task + title), keyed by basename, once per run."""
    cache = ctx.setdefault("_brief_tokens", {})
    if other["id"] not in cache:
        by_base = defaultdict(list)
        for token in path_tokens((other.get("task") or "") + "\n" +
                                 (other.get("title") or "")):
            by_base[os.path.basename(norm_token(token))].append(token)
        cache[other["id"]] = dict(by_base)
    return cache[other["id"]]


def run_own_norms(run, ctx):
    """Absolute paths of the run's own written files, normalized, once per run."""
    cache = ctx.setdefault("_own_norms", {})
    if run["id"] not in cache:
        cache[run["id"]] = {os.path.normpath(os.path.abspath(p))
                            for _t, p in run_written(run, ctx)}
    return cache[run["id"]]


def brief_targets(other, ctx, target_norms, target_bases):
    """The output paths in `target_norms` that `other`'s brief cites by a resolving path.

    Stage 1c: a brief citation counts only when it resolves to the output's real path --
    relative against the run's cwd or the brief file's own directory, or absolute, or ~.
    A brief naming a file its own run writes is never use of an earlier run's output of the
    same name: that name is the later run's output, not a citation of the old one.
    """
    by_base = run_brief_tokens(other, ctx)
    shared = target_bases & by_base.keys()      # empty for most pairs of runs
    if not shared:
        return []
    bases = [other.get("cwd")]
    own = run_own_norms(other, ctx)
    found = []
    for base in sorted(shared):
        for token in by_base[base]:
            if len(bases) == 1 and token.lower().endswith(".md"):
                brief = cite_path(token, bases, exists=lambda p: path_exists_at(p, ctx))
                if brief and brief not in target_norms:
                    bases.append(os.path.dirname(brief))
            cand = cite_path(token, bases, exists=lambda p: path_exists_at(p, ctx))
            if not cand or cand not in target_norms or cand in own or cand in found:
                continue
            found.append(cand)
    return found


def run_consumed(run, ctx, names):
    """A positive act of use after the run ended -- never a mere mention.

    Ranked evidence (class F-HELD, stage 1b; path identity added in stage 1c):
      1. a later run's brief or title cites this run, or cites one of its outputs by a path
         that resolves to that output (a bare same name in another directory is not);
      2. a commit subject names this run or one of its outputs;
      3. a decision/catch/task record names this run;
      4. a later *consumer* document cites one of its outputs by a resolving path.

    Naming a run id in a file is not an act of use: registers, logs and censuses list ids
    (role derived in corpus_scan), so id-only file mentions are excluded by construction.
    "The output file exists" is not use either; that case is OPEN-FOLLOWUP.
    """
    end = run["ended_ms"]
    if not end:
        return False, {}
    after = end + 90_000
    target_norms = run_own_norms(run, ctx)
    target_bases = {os.path.basename(t) for t in target_norms}
    acts = []
    for other in ctx["runs"].values():
        if other["id"] == run["id"]:
            continue
        if (other["started_ms"] or 0) <= after:
            continue
        text = (other.get("task") or "") + "\n" + (other.get("title") or "")
        if run["id"] in text:
            acts.append(("run", other["id"], f"later run {other['id']} was briefed with {run['id']}"))
            continue
        cited = brief_targets(other, ctx, target_norms, target_bases)
        if cited:
            acts.append(("run", other["id"],
                         f"later run {other['id']}'s brief cites a path that resolves to "
                         f"this output ({os.path.basename(cited[0])} in "
                         f"{os.path.dirname(cited[0])})"))
    for repo in ctx["repos"]:
        for sha, epoch, subject in repo.subject_mentions(
                re.compile(r"\b" + re.escape(run["id"]) + r"\b"), after // 1000):
            acts.append(("commit", f"{os.path.basename(repo.root)}:{sha[:7]}",
                         f"commit {sha[:7]} names {run['id']}: {subject[:60]}"))
        for name in names:
            for sha, epoch, subject in repo.subject_mentions(
                    re.compile(re.escape(name)), after // 1000):
                acts.append(("commit", f"{os.path.basename(repo.root)}:{sha[:7]}",
                             f"commit {sha[:7]} names {name}"))
                break
    for rec_id, blob in ctx.get("record_blob", {}).items():
        if run["id"] in blob:
            acts.append(("record", rec_id, f"record {rec_id} names {run['id']}"))
    for mtime, path, why in consumer_cites(run, ctx, run["ended_ms"]):
        acts.append(("file", os.path.basename(path), why))
    if not acts:
        return False, {}
    order = {"run": 0, "commit": 1, "record": 2, "file": 3}
    kind, ref, why = sorted(acts, key=lambda a: order[a[0]])[0]
    return True, {"kind": kind, "ref": ref, "why": why}


QUEUE_OWED = re.compile(
    r"\b(needs?|waits?(?: on| for)?|waiting on|pending|not started|never started|"
    r"remains?|still open|owed|todo|next:)\b", re.I)
QUEUE_SETTLED = re.compile(
    r"\b(applied|landed|pushed|merged|installed|built|closed|resolved|DONE|done:|green)\b")


def action_started(action, run_id, after_ms, ctx):
    """A later run carries this queue action: it names one of its paths, or most of its words.

    Stricter than started_in (used for holds): a queue follow-up is only settled by a run
    that was actually briefed with the thing the queue names, so fuzzy word overlap is not
    enough.
    """
    words = content_tokens(action)
    paths = {p for p in path_tokens(action)}
    if not words and not paths:
        return None
    for other in ctx["runs"].values():
        if other["id"] == run_id or (other["started_ms"] or 0) <= after_ms:
            continue
        text = ((other.get("task") or "") + " " + (other.get("title") or ""))
        low = text.lower()
        if any(p.lower() in low for p in paths):
            return other["id"]
        shared = {w for w in words if w in low}
        if words and len(shared) >= max(2, int(0.6 * len(words))):
            return other["id"]
    return None


def run_queue_followup(run, ctx):
    """Work the queue says this run still owes, and no later run or commit carried out.

    Only lines whose subject is this run count (the id sits in the line's opening), and a
    line that also records completion does not. Prerequisites named after "waits on" are
    other runs' work, never this one's.
    """
    owed = []
    for lineno, text in ctx.get("queue_by_run", {}).get(run["id"], ()):
        at = text.find(run["id"])
        if at < 0 or at > 80:
            continue
        tail = text[at + len(run["id"]):]
        marker = QUEUE_OWED.search(tail)
        if not marker:
            continue
        earlier = RUN_ID.findall(text[:at + len(run["id"])] + tail[:marker.start()])
        if earlier and earlier[-1] != run["id"]:
            continue        # the marker is about a later-named item, not this run
        if QUEUE_SETTLED.search(tail):
            continue
        line_date = date_from_line(text) or run["ended_ms"] or ctx["at"]
        action = tail[marker.end():marker.end() + 200]
        if action_started(action, run["id"], line_date, ctx):
            continue
        owed.append((lineno, text.strip(), marker.group(0)))
    if not owed:
        return None
    lineno, text, word = owed[0]
    return {
        "evidence": [{"kind": "queue", "ref": f"queue.md:{lineno}",
                      "why": "queue names it owed: " + text[:220]}],
        "needs_read": [text[:200]],
        "followups": [f"queue.md:{lineno} names work this run owes ({word})"],
    }


def run_promise(run, ctx):
    """A checkably unmet promise in the report: one line, with its quote."""
    report = run.get("report") or ""
    if not report:
        return None
    end_s = (run["ended_ms"] or ctx["at"]) // 1000
    best = None
    for _s, _e, sentence in sentence_spans(report):
        if not PROMISE.search(sentence):
            continue
        raw_tokens = path_tokens(sentence)
        tokens = [t for t in raw_tokens
                  if not any(c in t for c in "*{}<>$#")
                  and not re.search(r"(?:NN|###|\d{3}\b)", t)
                  and not any(o != t and o.endswith("/" + t) for o in raw_tokens)]
        content = [t.strip() for t in backticked(sentence)
                   if t.strip() and not looks_like_path(t) and len(t.strip()) <= 40
                   and "/" not in t.strip().rstrip("/")
                   and not any(c in t for c in "#~*{}<>") and " " not in t.strip()]
        checked, unmet, satisfied, docs = [], [], [], []
        for token in tokens:
            if REC_ID.fullmatch(token):
                rec = ctx["records"].get(token)
                if rec:
                    checked.append(token)
                    (satisfied if record_done(rec) else unmet).append(
                        f"{token} is {rec.get('status')}")
                continue
            resolved = resolve_path(token, run, ctx)
            if resolved is None:
                later = later_mentions(token, end_s, ctx)
                checked.append(token)
                if later:
                    satisfied.append(f"{token} appears in {later}")
                else:
                    unmet.append(f"{token} does not exist")
                continue
            abs_path, rel = resolved
            docs.append(abs_path)
            checked.append(token)
            touched = None
            since_s = (run["started_ms"] or 0) // 1000 - 60
            for repo in ctx["repos"]:
                if rel and abs_path.startswith(repo.root + os.sep):
                    touched = repo.touched_after(os.path.relpath(abs_path, repo.root), since_s)
            mtime = read_mtime_ms(abs_path) or 0
            changed = bool(touched) if rel else mtime > (run["ended_ms"] or 0) + 90_000
            if changed:
                satisfied.append(f"{token} changed after the report")
            else:
                unmet.append(f"{token} exists but no commit/mtime after the report")
        # a content token that a named document does not contain
        for doc in docs:
            if not (os.path.basename(doc) in ("AGENTS.md", "settings.json")
                    or doc.endswith((".json", ".toml", ".yaml", ".yml"))):
                continue
            text = read_text_at(doc, ctx)      # stage 1e: the T version, never a later edit
            if not text:
                continue
            for token in content:
                if token in text:
                    continue
                checked.append(token)
                unmet.append(f"{token} is not in {os.path.basename(doc)}")
        if checked and unmet and not satisfied:
            return {
                "basis": "derived",
                "evidence": [{"kind": "promise", "ref": run["path"],
                              "why": "quote: " + sentence[:240]}],
                "needs_read": unmet[:4],
                "followups": [f"promise unmet: {u}" for u in unmet[:2]],
            }
        if checked and unmet and satisfied and best is None:
            best = {
                "basis": "read",
                "evidence": [{"kind": "promise", "ref": run["path"],
                              "why": "partly met: " + sentence[:200]}],
                "needs_read": unmet[:3],
                "followups": [],
            }
    return best


def later_mentions(token, after_s, ctx):
    """A later consumer file that names this path (indexes never count)."""
    scan = ctx.get("scan") or {}
    best = None
    for key in token_keys(token):
        for mtime, path, role in scan.get("paths", {}).get(key, ()):
            if role != "consumer" or mtime // 1000 <= after_s:
                continue
            if best is None or mtime < best[0]:
                best = (mtime, path)
    if best:
        return f"a file written {iso(best[0])}"
    return None


# ----------------------------------------------------------------------------- lines of inquiry

STEP_ARTEFACTS = [
    (9, ("review.md", "REVIEW.md")),
    (8, ("design.md", "DESIGN.md")),
    (7, ("findings.jsonl", "step7")),
    (6, ("prior-art-out.md", "directions.md")),
    (5, ("first-principle.md",)),
    (4, ("analogy-out.md", "analogies.md")),
    (3, ("shapecheck-out.md", "SHAPECHECK.md", "shape-check.md")),
    (2, ("pathfinder.md",)),
]
NEXT_ACTION = {2: "readings (step 2)", 3: "shapes check (step 3)", 4: "analogy table (step 4)",
               5: "first principle (step 5)", 6: "directions (step 6)", 7: "findings (step 7)",
               8: "design (step 8)", 9: "review (step 9)"}


def workdir_step(directory, ctx):
    """Highest pathfinder step with an artefact that existed at ctx["at"] -> (step, name).

    Stage 1e: the artefacts are judged at T like every other input, so an `*-out.md` written
    after T cannot advance an inquiry's step in a replay of T.
    """
    hits = []
    for step, names in STEP_ARTEFACTS:
        for name in names:
            path = os.path.join(directory, name)
            if path_exists_at(path, ctx):
                hits.append((step, name))
    for pattern, step in (("*-findings.jsonl", 7), ("findings.jsonl", 7),
                          ("*-out.md", 6), ("*out.md", 6)):
        found = sorted(p for p in read_glob(os.path.join(directory, pattern))
                       if path_exists_at(p, ctx))
        if found:
            hits.append((step, os.path.basename(found[0])))
    if not hits:
        return 0, ""
    return max(hits, key=lambda h: h[0])


def doc_disagreement(directory, step, ctx):
    """A pathfinder.md that claims a step range as pending/future the artefacts contradict."""
    path = os.path.join(directory, "pathfinder.md")
    text = read_text_at(path, ctx)
    if not text:
        return None
    for i, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        if re.search(r"\bpending\b|\bnot started\b|\bnever started\b", low) and \
                re.search(r"\bstep|\d\s*[–-]\s*\d", low):
            return f"pathfinder.md:{i} says {line.strip()[:100]!r}; artefacts say step {step} done"
    return None


def derive_promises(ctx):
    """One line per checkably unmet promise in a report (own disposition, own closure)."""
    lines = []
    for run in ctx["runs"].values():
        if run.get("state_at") != "completed" or not run.get("ended_ms"):
            continue
        if run["started_ms"] is None or run["started_ms"] < ctx["since"]:
            continue
        promise = run_promise(run, ctx)
        if not promise:
            continue
        lines.append({
            "kind": "promise", "id": f"promise:{run['id']}", "label": (run.get("title") or run["id"]) + " — unmet next step",
            "started": iso(run["started_ms"]), "state": "completed",
            "disposition": "OPEN-FOLLOWUP", "basis": promise["basis"],
            "evidence": promise["evidence"], "live": {},
            "followups": promise["followups"], "needs_read": promise["needs_read"],
            "needs_closure": False, "as_of": iso(ctx["at"]), "_sort": run["started_ms"],
        })
    return lines


def derive_inquiries(ctx):
    lines = []
    for directory in ctx["inquiry_dirs"]:
        name = os.path.basename(directory.rstrip("/"))
        step, artefact = workdir_step(directory, ctx)
        docs = read_glob(os.path.join(directory, "*.md"))
        runs = [r for r in ctx["runs"].values()
                if r.get("cwd") and os.path.normpath(r["cwd"]) == os.path.normpath(directory)]
        live = [r for r in runs if r["id"] in ctx["live_run_ids"]]
        landed = [r for r in runs if r["id"] in ctx["landed_run_ids"]]
        evidence = [{"kind": "workdir", "ref": directory,
                     "why": f"highest artefact: {artefact or 'none'} (step {step})"}]
        if runs:
            evidence.append({"kind": "manifest", "ref": directory,
                             "why": f"{len(runs)} run(s) here; landed {len(landed)}, live {len(live)}"})
        disagreement = doc_disagreement(directory, step, ctx)
        next_step = step + 1 if step < 9 else None
        followups, needs_read = [], []
        if disagreement:
            needs_read.append(disagreement)
        closure = ctx["closures"].get(("inquiry", name))
        disposition, basis = None, "derived"
        if closure:
            disposition = closure["status"].upper()
            basis = "decided"
            evidence.append({"kind": "closure", "ref": closure["id"],
                             "why": f"{closure['status']} into {closure.get('into') or closure.get('why')}"})
        elif live:
            disposition = "RUNNING"
            live_run = live[0]
            followups.append(f"live run {live_run['id']}: {live_run.get('title') or ''}"[:120])
        elif next_step and step < 9:
            disposition = "OPEN-FOLLOWUP"
            followups.append(f"next: {NEXT_ACTION.get(next_step, next_step)}")
            if not path_exists_at(os.path.join(directory, "pathfinder.md"), ctx):
                needs_read.append("no pathfinder.md: step is inferred from the output files")
        else:
            disposition = "CONSUMED"
            evidence.append({"kind": "workdir", "ref": directory,
                             "why": "step 9 review present; line is complete"})
        # a queue hold that names this line overrides the step reading
        hold = ctx["inquiry_holds"].get(name)
        if hold and not closure:
            disposition = hold["disposition"]
            basis = hold["basis"]
            evidence.extend(hold["evidence"])
            followups.extend(hold["followups"])
            needs_read.extend(hold["needs_read"])
        lines.append({
            "kind": "inquiry", "id": name, "label": name, "started": None,
            "state": f"step {step}", "disposition": disposition, "basis": basis,
            "evidence": evidence, "live": {"runs": len(runs), "live": len(live)},
            "followups": followups, "needs_read": needs_read,
            "needs_closure": bool(ctx["paths_absorbed"].get(name)) and not closure,
            "as_of": iso(ctx["at"]), "_sort": min([r["started_ms"] for r in runs], default=ctx["at"]),
        })
    return lines


# ----------------------------------------------------------------------------- queue holds

def topic_overlap(text, run):
    """Does this prose mention the thing the run was about? (one shared content word)"""
    if not text:
        return False
    words = content_tokens(text)
    subject = " ".join(filter(None, [run.get("title") or "", run.get("task") or ""]))
    report = run.get("report") or ""
    if any(token in report or token in subject for token in path_tokens(text)):
        return True                      # the text names a file this run owns
    return bool(words & content_tokens(subject))


def subject_ids(text):
    """Run ids a line is about: those before its first prerequisite phrase."""
    head = PREREQ.split(text, maxsplit=1)[0]
    return set(RUN_ID.findall(head))


def hold_focus_ids(text, block_head=""):
    """The run ids a hold is about, never its prerequisites.

    A hold word focuses on the run id nearest before it ("that run told HOLD"), so a
    long owner note cannot hold every run it mentions. A `requires:` line has no subject of
    its own; its block heading carries it. "wait for 9b13bbb1", "requires: e4785ef9" name
    other runs' work and never attach.
    """
    marker = HOLD_WORD.search(text)
    if marker:
        near = re.findall(RUN_ID, text[:marker.start()][-90:])
        if near:
            return {near[-1]}
        tail = PREREQ.split(text[marker.end():marker.end() + 120], maxsplit=1)[0]
        after = set(RUN_ID.findall(tail))
        if after:
            return after
    focus = subject_ids(text)
    if not focus and block_head:
        focus = subject_ids(block_head)
    return focus


def derive_holds(ctx):
    """Holds and dependencies written in the queue, evaluated against artefacts."""
    lines = []
    last_date, last_text, block_head = None, "", ""
    for lineno, text in ctx["queue"]:
        stripped = text.strip()
        if not stripped:
            continue
        stamp = date_from_line(text)
        if stamp:
            last_date = stamp
        if stripped.startswith("<!--") or stripped.startswith("```"):
            continue
        block = (last_text + " " if text[:1].isspace() and not stamp else "") + stripped
        if stripped.startswith("##") or stripped.startswith("- "):
            block_head = stripped
        last_text = stripped
        if last_date is not None and last_date < ctx["since"]:
            continue
        if last_date is not None and ctx.get("window_len_ms"):
            bound(ctx, last_date + ctx["window_len_ms"] + 1,
                  "a queue line leaves the window")
        marker = bool(HOLD_WORD.search(text))
        pieces = split_requires(text)
        if not marker and pieces == [("", "", "")]:
            continue
        for idx, (before, cond, action) in enumerate(pieces):
            explicit = marker and idx == 0
            if not cond and not explicit:
                continue
            if cond:
                met, why, facts = eval_condition_text(cond, ctx, last_date, lineno)
            else:
                met, why, facts = False, "hold words with no condition", {}
            checkable = bool(facts.get("runs") or facts.get("records") or facts.get("dates")
                             or facts.get("owner_line"))
            fileish = any(looks_like_path(t) for t in path_tokens(cond + " " + action))
            if not explicit and not checkable and not fileish:
                continue
            subject = re.sub(r"^[\s>*+#-]+", "", before)[:220] or block[:220]
            ids = sorted(set(QUEUE_ID.findall(block)))
            focus = hold_focus_ids(before or stripped, block_head)
            evidence = [{"kind": "queue", "ref": f"queue.md:{lineno}",
                         "why": (cond[:160] or "hold words with no condition")}]
            if cond:
                evidence.append({"kind": "condition", "ref": "-", "why": why})
            disposition, basis, needs_closure = None, "derived", False
            if met:
                release_ms = ctx["at"]
                for rid in facts.get("runs", []):
                    run = ctx["runs"].get(rid)
                    if run and run.get("ended_ms"):
                        release_ms = min(release_ms, run["ended_ms"])
                for cand in facts.get("dates", []):
                    release_ms = min(release_ms, cand)
                started = started_in(action, [rid for rid in facts.get("runs", [])],
                                     release_ms, ctx)
                if started:
                    disposition = "CONSUMED"
                    evidence.append({"kind": "run", "ref": started,
                                     "why": "a run names the held work after the release"})
                else:
                    disposition = "RELEASED-NOT-STARTED"
                    evidence.append({"kind": "absence", "ref": "-",
                                     "why": "release met; no run or commit since it carries the item"})
                    needs_closure = True
            elif explicit and not cond:
                terminal = [i for i in ids if ctx["records"].get(i) and
                            record_done(ctx["records"][i])]
                if terminal:
                    disposition = "HELD"
                    needs_closure = True
                    evidence.append({"kind": "record", "ref": terminal[0],
                                     "why": "subject is terminal; the hold is moot, close it"})
                else:
                    disposition = "HELD"
                    basis = "read"
                    evidence.append({"kind": "condition", "ref": "-",
                                     "why": "prose hold with no machine-checkable release"})
            else:
                disposition = "HELD"
                if not checkable:
                    basis = "read"
                    evidence.append({"kind": "condition", "ref": "-",
                                     "why": "no machine-checkable release; held on prose"})
            lines.append({
                "kind": "hold", "id": f"queue:{lineno}", "label": subject[:140],
                "action": action[:300], "condition": cond[:300],
                "started": iso(last_date), "state": "held" if disposition == "HELD" else "released",
                "disposition": disposition, "basis": basis, "evidence": evidence,
                "live": {}, "followups": ([f"release: {cond[:100]}"] if disposition == "HELD" and cond else []),
                "needs_read": [], "needs_closure": needs_closure, "as_of": iso(ctx["at"]),
                "_sort": last_date or 0, "ids": ids[:6], "match": block.lower(),
                "focus_ids": sorted(focus),
                "tokens": sorted({t.lower() for t in re.findall(r"\b[A-Za-z][\w.-]{3,}\b", subject)})[:40],
            })
    return lines


def started_in(action, cond_runs, release_ms, ctx):
    """A run that carries the held work: strong tokens, or 3+ shared words in its action."""
    action = action.strip()
    if not action:
        return None
    strong = {i.lower() for i in QUEUE_ID.findall(action)} | {t.lower() for t in path_tokens(action)}
    tokens = content_tokens(action)

    def matches(run, need):
        hay = ((run.get("task") or "") + " " + (run.get("title") or "") + " " +
               (run.get("report") or "")[:4000]).lower()
        if strong and any(x in hay for x in strong if len(x) > 3):
            return True
        return sum(1 for t in tokens if t in hay) >= need

    for rid in cond_runs:
        run = ctx["runs"].get(rid)
        if run and matches(run, 2):
            return rid
    for run in ctx["runs"].values():
        started = run["started_ms"]
        if not started or started <= release_ms or started > ctx["at"]:
            continue
        if matches(run, 3):
            return run["id"]
    return None


# ----------------------------------------------------------------------------- tasks

def derive_tasks(ctx):
    lines = []
    queue_unknown = ctx.get("queue_unknown")
    for rec in ctx["records"].values():
        if rec.get("kind") != "task" or record_done(rec):
            continue
        rid = rec["id"]
        owners = []
        for lineno, text in ctx["queue"]:
            if rid in text:
                owners.append(f"queue.md:{lineno}")
        for run in ctx["runs"].values():
            hay = (run.get("task") or "") + " " + (run.get("title") or "")
            if rid in hay:
                owners.append(f"run {run['id']}")
        release = rec.get("release")
        if isinstance(release, dict):
            met, why = eval_condition(release, ctx)
        else:
            met, why = False, "no structured release"
        evidence = [{"kind": "record", "ref": rec.get("_path"), "why": f"{rid} is {rec.get('status')}"}]
        if rec.get("requires") and rec.get("requires") != "none":
            evidence.append({"kind": "requires", "ref": rid, "why": str(rec["requires"])})
        if isinstance(release, dict):
            evidence.append({"kind": "condition", "ref": "-", "why": why})
        disposition, basis, needs_closure = "OPEN-FOLLOWUP", "derived", False
        needs_read = []
        titled = REC_ID.search(rec.get("title") or "")
        if titled and ctx["records"].get(titled.group(0)) and \
                record_done(ctx["records"][titled.group(0)]):
            named = ctx["records"][titled.group(0)]
            disposition = "LANDED"
            evidence.append({"kind": "record", "ref": named.get("_path"),
                             "why": f"title names {named['id']}, which is {named.get('status')}"})
            needs_read.append(f"record says {rec.get('status')} but {named['id']} is "
                              f"{named.get('status')}: close the task")
        if len(owners) == 0 and queue_unknown:
            # stage 1f: the queue is the ownership store; with it unknown at T, "nobody" is
            # not a fact the replay can state (unknown is not zero)
            evidence.append({"kind": "ownership", "ref": queue_unknown["path"],
                             "why": f"ownership unknown at T: {queue_unknown['why']}"})
        elif len(owners) == 0:
            evidence.append({"kind": "ownership", "ref": "-",
                             "why": "unowned: 0 queue lines and 0 run tasks name it"})
        if met and disposition == "OPEN-FOLLOWUP":
            disposition = "RELEASED-NOT-STARTED"
            needs_closure = True
        if rec.get("requires") in ("gpu", "owner"):
            disposition = "HELD"
            basis = "read" if rec.get("requires") == "owner" else "derived"
            evidence.append({"kind": "requires", "ref": rid,
                             "why": f"requires {rec['requires']}; unavailable"})
        lines.append({
            "kind": "task", "id": rid, "label": rec.get("title") or rid,
            "started": rec.get("updated"), "state": rec.get("status"),
            "disposition": disposition, "basis": basis, "evidence": evidence,
            "live": {"owners": len(owners) if (owners or not queue_unknown) else None,
                     "owner_refs": owners[:4]},
            "followups": (["release met: decide start or close"] if met else []),
            "needs_read": needs_read, "needs_closure": needs_closure, "as_of": iso(ctx["at"]),
            "_sort": parse_time(rec.get("updated")) or 0,
        })
    return lines


# ----------------------------------------------------------------------------- named-but-absent paths

def derive_absent_paths(ctx):
    """A plan that names output files which resolve nowhere -> one line per directory group."""
    PLAN_DOCS = ("design.md", "DESIGN.md", "DESIGN-BRIEF.md", "BUILD-STAGE1-BRIEF.md",
                 "BRIEF.md", "pathfinder.md", "review.md", "REVIEW-BRIEF.md")
    groups = {}
    replay = bool(ctx.get("replay"))
    for label, directory in ctx["scan_dirs"]:
        files = []
        for name in read_glob(os.path.join(directory, "*.md")):
            if os.path.basename(name) not in PLAN_DOCS:
                continue
            state = path_state_at(name, ctx)
            if not state["exists"] or state["mtime"] is None:
                continue           # a plan doc written after T is not a plan doc at T
            mtime = state["mtime"]
            if replay:
                # stage 1e: selection is "written at or before T", not "inside the window"
                if mtime > ctx["at"] + 60_000:
                    continue
            elif mtime < ctx["since"]:
                continue
            elif ctx.get("window_len_ms"):
                bound(ctx, mtime + ctx["window_len_ms"] + 1,
                      f"plan doc {os.path.basename(name)} leaves the window")
            files.append((mtime, name))
        files.sort(reverse=True)
        for mtime, path in files[:2]:
            text = read_text_at(path, ctx)
            if text is None:
                continue
            for token in path_tokens(text):
                if token.startswith("http") or "://" in token or token.endswith("/"):
                    continue
                if any(c in token for c in "*{}<>$#") or "..." in token:
                    continue
                if re.search(r"(?:^|/)0?NN\.|###", token) or re.search(r"/\d+\.", token):
                    continue
                first = token.lstrip("./").split("/")[0]
                if "." in first and first not in ("..", "."):
                    continue
                if resolve_path(token, {"cwd": directory}, ctx):
                    continue
                # a page route is one thing, not a directory of files: key it by the route
                if token.startswith("/"):
                    key = token.rstrip("/") or "/"
                else:
                    key = token.rsplit("/", 1)[0] if "/" in token else token
                entry = groups.get(key)
                if entry is None:
                    groups[key] = {"tokens": [token], "doc": path, "mtime": mtime}
                elif path == entry["doc"]:
                    if token not in entry["tokens"]:
                        entry["tokens"].append(token)
    lines = []
    for key, entry in groups.items():
        names = entry["tokens"][:4]
        lines.append({
            "kind": "path", "id": f"path:{key}", "label": f"{key}/ — {len(entry['tokens'])} named file(s) absent",
            "started": iso(entry["mtime"]), "state": "absent", "disposition": "OPEN-FOLLOWUP",
            "basis": "derived",
            "evidence": [{"kind": "path", "ref": entry["doc"],
                          "why": f"named here and resolving nowhere: {', '.join(names)}"}],
            "live": {}, "followups": [f"build {key}/ or mark it dropped"],
            "needs_read": [], "needs_closure": False, "as_of": iso(ctx["at"]),
            "_sort": entry["mtime"],
        })
    return lines


# ----------------------------------------------------------------------------- pages

def derive_pages(ctx):
    lines = []
    if not ctx["pages"] or not ctx["newest_evidence_ms"]:
        return lines
    for pattern in ctx["pages"]:
        for path in read_glob(pattern):
            state = path_state_at(path, ctx)
            if not state["known"]:
                note_unknown_at(ctx, path, state)
                ctx.setdefault("errors", []).append(
                    f"replay: page {os.path.basename(path)} was written after T; its state at T "
                    f"is unknown, so it is not judged")
                continue
            mtime = state["mtime"]
            if not state["exists"] or mtime is None:
                continue
            if mtime >= ctx["newest_evidence_ms"]:
                continue
            lines.append({
                "kind": "page", "id": f"page:{os.path.basename(path)}",
                "label": f"{os.path.basename(path)} generated page",
                "started": iso(mtime), "state": "stale", "disposition": "OPEN-FOLLOWUP",
                "basis": "derived",
                "evidence": [{"kind": "mtime", "ref": path,
                              "why": f"page written {iso(mtime)}, older than the newest record/commit "
                                     f"{iso(ctx['newest_evidence_ms'])}"}],
                "live": {}, "followups": ["regenerate the page or retire it"],
                "needs_read": [], "needs_closure": False, "as_of": iso(ctx["at"]),
                "_sort": mtime,
            })
    return lines


# ----------------------------------------------------------------------------- item lists

def derive_item_lists(ctx):
    lines = []
    for path in ctx["item_lists"]:
        path = expand(path)
        state = path_state_at(path, ctx)
        if not state["known"]:
            note_unknown_at(ctx, path, state)
            lines.append({"kind": "items", "id": f"items:{os.path.basename(path)}",
                          "label": os.path.basename(path), "started": None, "state": "unknown",
                          "disposition": "UNKNOWN", "basis": "read",
                          "evidence": [{"kind": "file", "ref": path,
                                        "why": "written after T; its content at T is unknown"}],
                          "live": {}, "followups": [], "needs_read": [], "needs_closure": False,
                          "as_of": iso(ctx["at"]), "_sort": 0})
            continue
        if not state["exists"]:
            continue
        text = read_text_at(path, ctx)
        try:
            items = [json.loads(line) for line in (text or "").splitlines() if line.strip()]
        except ValueError as exc:
            lines.append({"kind": "items", "id": f"items:{os.path.basename(path)}",
                          "label": os.path.basename(path), "started": None, "state": "unreadable",
                          "disposition": "UNKNOWN", "basis": "read",
                          "evidence": [{"kind": "file", "ref": path, "why": str(exc)}],
                          "live": {}, "followups": [], "needs_read": [], "needs_closure": False,
                          "as_of": iso(ctx["at"]), "_sort": 0})
            continue
        with_status = [i for i in items if isinstance(i, dict) and i.get("status")]
        classes = Counter(str(i.get("class")) for i in items if isinstance(i, dict))
        mtime = state["mtime"] or 0
        lines.append({
            "kind": "items", "id": f"items:{os.path.basename(path)}",
            "label": f"{os.path.basename(path)}: {len(items)} items",
            "started": iso(mtime), "state": f"{len(with_status)}/{len(items)} with a status",
            "disposition": "OPEN-FOLLOWUP" if len(with_status) < len(items) else "CONSUMED",
            "basis": "read" if len(with_status) < len(items) else "derived",
            "evidence": [{"kind": "file", "ref": path,
                          "why": f"{len(items)} items ({dict(classes)}); {len(with_status)} carry a "
                                 f"status field, so the rest need a read"}],
            "live": {"items": len(items), "with_status": len(with_status)},
            "followups": [f"{len(items) - len(with_status)} items with no recorded status"],
            "needs_read": [f"{len(items)} item(s): no status field; count and closure need a read"],
            "needs_closure": False, "as_of": iso(ctx["at"]), "_sort": mtime,
        })
    return lines


# ----------------------------------------------------------------------------- checks

def _run_check(cmd, timeout, cwd):
    try:
        proc = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                              timeout=timeout, cwd=cwd)
        return proc.returncode, (proc.stdout + proc.stderr).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return 99, f"check could not run: {exc}"


def check_target_at(target, ctx, tmpdir):
    """What a check may read for `target` at ctx["at"]: (path to run on, skip reason).

    Stage 1e, same class as the rest: a check's answer depends on its target's content. At T
    the check reads the content committed at or before T (materialised for a tracked file
    whose working copy is newer, into a temp file that is deleted with `tmpdir`); an
    untracked target written after T is not run and says so; a target that did not exist at
    T is not checked at all. None means "no check at T".
    """
    if not ctx.get("replay"):
        return target, None
    state = path_state_at(target, ctx)
    if not state["known"]:
        note_unknown_at(ctx, target, state)
        return None, ("written after T; its content at T is unknown, so the check is not run "
                      "on present content")
    if not state["exists"]:
        return None, None
    repo, rel = repo_relative(target, ctx)
    if repo is not None and rel not in ("", "."):
        disk = read_mtime_ms(target)
        if disk is None or disk > ctx["at"] + 60_000:
            text = repo.content_at(rel, ctx["at"])
            if text is None:
                return None, "its committed content at T could not be read"
            if tmpdir[0] is None:
                tmpdir[0] = tempfile.mkdtemp(prefix="blind-spots-check-")
            # unique per repo path: two targets with the same basename must not share a file
            path = os.path.join(tmpdir[0], rel.replace("/", "_") or "target")
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            return path, None
    return target, None


def check_memo_key(cmd, target, cwd, programs):
    """A check's memo key: the command, its cwd, its program files, and the target bytes.

    A check is a function of those four things and nothing else: the census runs the
    command it is given, the command names its program (whose sha256 is in the key), and
    the target is read here. A key is content, never a clock, so a hit is never stale.
    """
    blob = read_bytes(target)
    if blob is None:
        return None
    return "chk:" + memo_digest("\0".join(
        [cwd, cmd.replace(target, "{target}"), *programs,
         hashlib.sha256(blob).hexdigest()]))


def derive_checks(ctx):
    lines = []
    jobs, skipped = [], []
    tmpdir = [None]
    try:
        for check in ctx["checks"]:
            if check.get("targets"):
                targets = read_glob(check["targets"], recursive=True)
            else:
                targets = [""]
            for target in targets:
                read_target, reason = check_target_at(target, ctx, tmpdir)
                if read_target is None:
                    if reason:
                        skipped.append(f"replay: check {check['name']} not run on {target}: {reason}")
                    continue
                cmd = check["cmd"].replace("{target}", read_target)
                cwd = expand(check.get("cwd", "~"))
                programs = note_programs(cmd, read_target)
                jobs.append((check, target, cmd, int(check.get("timeout", 25)), cwd,
                             check_memo_key(cmd, read_target, cwd, programs)))
        ctx.setdefault("errors", []).extend(skipped)
        results, pending = {}, []
        for i, job in enumerate(jobs):        # a content memo hit costs no subprocess
            cached = MEMO.get(job[5]) if job[5] else None
            if isinstance(cached, list) and len(cached) == 2:
                results[i] = (int(cached[0]), str(cached[1]))
            else:
                pending.append((i, job))
        if pending:               # independent subprocesses: run them together
            with ThreadPoolExecutor(max_workers=min(8, len(pending))) as pool:
                futures = {i: pool.submit(_run_check, job[2], job[3], job[4])
                           for i, job in pending}
                for i, future in futures.items():
                    results[i] = future.result()
        for i, job in enumerate(jobs):
            if job[5] and results.get(i) is not None:
                MEMO.put(job[5], [results[i][0], results[i][1]])
        for i, (check, target, _cmd, _timeout, _cwd, _key) in enumerate(jobs):
            code, out = results[i]
            if code == 0:
                continue
            lines.append({
                "kind": "check", "id": f"check:{check['name']}:{target or '-'}",
                "label": f"{check['name']} failed on {target or check.get('cwd', '')}",
                "started": iso(ctx["at"]), "state": f"exit {code}",
                "disposition": "OPEN-FOLLOWUP", "basis": "derived",
                "evidence": [{"kind": "check", "ref": target or check["name"],
                              "why": out.splitlines()[-1][:240] if out else f"exit {code}"}],
                "live": {}, "followups": [f"fix what {check['name']} names"],
                "needs_read": [], "needs_closure": False, "as_of": iso(ctx["at"]),
                "_sort": ctx["at"],
            })
    finally:
        if tmpdir[0]:
            shutil.rmtree(tmpdir[0], ignore_errors=True)
    return lines


# ----------------------------------------------------------------------------- decision gaps

def derive_decision_gaps(ctx):
    """An explicit owner approval with no decision record that names its subject."""
    lines, seen = [], set()
    CAPPED_STOP = {"DEAD", "TODO", "NOTE", "OWNER", "ONLY", "YES", "ALL", "ONE", "NOT",
                   "OK", "NEW", "NOW", "STOP", "HELD", "DONE", "FYI"}
    for lineno, text in ctx["queue"]:
        if not OWNER_APPROVAL.search(text):
            continue
        if any(m.startswith("D-") for m in REC_ID.findall(text)):
            continue
        candidates = set(re.findall(r"\b[A-Z][A-Z0-9]{2,}\b", text)) - CAPPED_STOP
        candidates |= {m.group(1) for m in
                       re.finditer(r"(?:usage of|approval for|collected on|trained on)\s+([A-Za-z][\w-]+)",
                                   text, re.I)}
        subject = None
        for token in sorted(candidates, key=len, reverse=True):
            low = token.lower()
            if low in STOPWORDS or low in seen or len(low) < 3:
                continue
            if not any(low in ((run.get("task") or "") + " " + (run.get("report") or "")).lower()
                       for run in ctx["runs"].values()):
                continue
            covered = any(low in ((rec.get("title") or "") + " " + (rec.get("statement") or "")).lower()
                          for rec in ctx["records"].values() if rec.get("kind") == "decision")
            if covered:
                continue
            subject = token
            break
        if not subject:
            continue
        low = subject.lower()
        seen.add(low)
        lines.append({
            "kind": "decision-gap", "id": f"decision:{low}",
            "label": f"{subject}: owner approval has no decision record",
            "started": iso(date_from_line(text)), "state": "approved",
            "disposition": "OPEN-FOLLOWUP", "basis": "derived",
            "evidence": [{"kind": "queue", "ref": f"queue.md:{lineno}",
                          "why": f"owner approval names {subject}; no decision record mentions it"}],
            "live": {}, "followups": [f"write D-## for the {subject} approval"],
            "needs_read": [], "needs_closure": False, "as_of": iso(ctx["at"]),
            "_sort": date_from_line(text) or 0,
        })
    return lines


# ----------------------------------------------------------------------------- build context

def build_context(args):
    cfg = {"name": "bare", "repos": [], "workdirs": [], "pages": [], "item_lists": [],
           "checks": [], "window_hours": 72}
    if args.config and not args.manifests:
        cfg.update(load_config(args.config, args.project))
    project = dict(cfg)
    root = expand(args.root or "~")
    manifests = args.manifests or project.get("manifests")
    if not manifests:
        profile = project.get("profile")
        if not profile:
            raise ValueError("no manifests: pass --manifests or set profile/manifests in the config")
        manifests = os.path.join(expand(profile), "runs")
    manifests = expand(manifests)
    at = parse_time(args.at) if args.at else now_ms()
    if at is None:
        raise ValueError(f"--at {args.at!r} is not a time")
    window_hours = int(float(args.window_hours or project.get("window_hours", 72)))
    window_ms = (parse_time(args.since) if args.since else at - window_hours * 3600_000)
    ctx = {
        "at": at, "since": window_ms, "root": root,
        # a window derived from `at` moves with the clock; an explicit --since does not
        "window_len_ms": 0 if args.since else at - window_ms,
        "replay": bool(args.at),      # --at given: judge repo paths by history (stage 1d)
        "repos": [Repo(p) for p in project.get("repos", [])],
        "records": {}, "approvals": {}, "runs": {}, "runs_by_manifest_id": {},
        "queue": [], "pages": project.get("pages", []),
        "item_lists": project.get("item_lists", []), "checks": project.get("checks", []),
        "page_roots": [expand(p) for p in project.get("page_roots", [])],
        "errors": [],
    }
    # A configured input's own repo is a T-view too (stage 1f, F-HELD replay-input): the
    # queue and the workdir files can live in a directory that is a repo of its own.
    add_input_repos(ctx["repos"], project)
    ctx["profile_dir"] = expand(project["profile"]) if project.get("profile") else ""
    workdir_globs = list(project.get("workdirs") or [])
    workdir_roots, bases = [], list(ctx["page_roots"])
    for pattern in workdir_globs:
        literal = re.split(r"[*?\[]", expand(pattern))[0]
        root = os.path.dirname(literal.rstrip("/")) if not literal.endswith("/") else literal
        if read_isdir(root):
            workdir_roots.append(root)
            bases.append(root)
    bases.extend(ctx["page_roots"])
    if ctx["profile_dir"]:
        bases.append(ctx["profile_dir"])
    if project.get("records"):
        bases.append(expand(project["records"]))
    ctx["path_bases"] = sorted(set(bases))
    index_roots = list(project.get("index_roots") or [])
    if not index_roots:
        index_roots = list(project.get("repos") or []) + workdir_roots
        if ctx["profile_dir"]:
            index_roots.append(ctx["profile_dir"])
        if project.get("records"):
            index_roots.append(project["records"])
    ctx["file_index"] = build_file_index(index_roots)
    ctx["route_files"] = [expand(p) for p in project.get("route_files", [])]
    ctx["records"], rec_errors = load_records(project.get("records"), ctx)
    ctx["errors"].extend(rec_errors)
    ctx["record_blob"] = {}
    for rec_id, rec in ctx["records"].items():
        try:
            ctx["record_blob"][rec_id] = json.dumps(rec, ensure_ascii=False)
        except (TypeError, ValueError):
            continue
    ctx["queue"], q_errors = load_queue(project.get("queue"), ctx)
    ctx["errors"].extend(q_errors)
    ctx["queue_by_run"] = defaultdict(list)
    for lineno, text in ctx["queue"]:
        for run_id in set(RUN_ID.findall(text)):
            ctx["queue_by_run"][run_id].append((lineno, text))
    ctx["owner_waits"] = [r for r in ctx["records"].values() if r.get("kind") == "owner-wait"]
    ctx["closures"] = {}
    for rec in ctx["records"].values():
        status = str(rec.get("status") or "").lower()
        if status not in ("absorbed", "dropped", "superseded"):
            continue
        for link in rec.get("links") or []:
            if isinstance(link, dict) and link.get("type") in ("closes", "closes-inquiry",
                                                               "closes-item") and link.get("to"):
                ctx["closures"][("inquiry", str(link["to"]))] = rec
    # an approvals page, when configured
    if project.get("approvals"):
        try:
            text = read_text(expand(project["approvals"]))
            data = json.loads(text) if text is not None else None
            items = data if isinstance(data, list) else data.get("items", [])
            ctx["approvals"] = {str(i["id"]): i for i in items
                                if isinstance(i, dict) and i.get("id")}
        except (OSError, ValueError) as exc:
            ctx["errors"].append(f"approvals unreadable: {exc}")
    # manifests
    broken, unreadable = 0, []
    for path in read_glob(os.path.join(manifests, "*.optchat.json")):
        try:
            text = read_text(path)
            if text is None:
                raise ValueError("unreadable manifest")
            rec = json.loads(text)
        except ValueError as exc:
            broken += 1
            unreadable.append(f"{os.path.basename(path)}: {exc}")
            continue
        if not isinstance(rec, dict) or not rec.get("id"):
            broken += 1
            unreadable.append(f"{os.path.basename(path)}: not a manifest")
            continue
        run = dict(rec)
        run["path"] = path
        run["started_ms"] = parse_time(rec.get("started"))
        run["ended_ms"] = parse_time(rec.get("ended"))
        run["broken"] = None
        run["state_at"] = rec.get("state") or "unknown"
        if run["state_at"] == "completed" and run["ended_ms"] and run["ended_ms"] > at:
            run["state_at"] = "running"
        ctx["runs"][str(rec["id"])] = run
        ctx["runs_by_manifest_id"][str(rec["id"])] = run
    ctx["errors"].extend(unreadable)
    ctx["unreadable"] = unreadable
    if not ctx["runs"]:
        raise ValueError(f"no manifests under {manifests}")
    # session silence statistics
    sessions = [r.get("sessionFile") for r in ctx["runs"].values()
                if r.get("sessionFile") and read_present(r["sessionFile"])]
    ctx["p99_gap_ms"], ctx["max_gap_ms"] = gap_stats(sessions)
    # mention corpus: now-visible files, keyed by their mtime
    corpus_globs = list(project.get("corpus") or [])
    if not corpus_globs:
        corpus_globs = []
        if project.get("queue"):
            corpus_globs.append(expand(project["queue"]))
        for pattern in workdir_globs:
            corpus_globs.append(os.path.join(expand(pattern), "**", "*.md"))

        for repo in project.get("repos", []):
            corpus_globs.extend([os.path.join(repo, "docs/**/*.md"),
                                 os.path.join(repo, "experiments/**/*.md"),
                                 os.path.join(repo, "research/**/*.md"),
                                 os.path.join(repo, "decisions/**/*.md")])
    files = recent_files(corpus_globs, window_ms - 6 * 3600_000)
    if ctx.get("window_len_ms"):
        span = ctx["window_len_ms"] + 6 * 3600_000
        for _path, mtime in files:
            bound(ctx, mtime + span + 1, "a corpus file leaves the corpus window")
            if mtime > at + 60_000:
                bound(ctx, mtime - 60_000 + 1, "a corpus file written in the future becomes "
                                               "visible at its mtime")
    # a replay must not see the future: only files that existed at `at` count
    files = [(path, mtime) for path, mtime in files if mtime <= at + 60_000]
    ctx["scan"] = corpus_scan(files, list(ctx["runs"].values()),
                                reported_basenames(ctx["runs"].values()),
                                exists=lambda p: path_exists_at(p, ctx),
                                read=lambda p: read_text_at(p, ctx))
    # workdirs: lines of inquiry
    dirs = []
    for pattern in project.get("workdirs", []):
        dirs.extend(d for d in read_glob(pattern) if read_isdir(d))
    inquiry = []
    for directory in sorted(set(dirs)):
        # stage 1e: which workdirs were lines of inquiry at T, not which are now
        if path_exists_at(os.path.join(directory, "pathfinder.md"), ctx) or \
                path_exists_at(os.path.join(directory, "DESIGN-BRIEF.md"), ctx):
            inquiry.append(directory)
            continue
        parent = os.path.dirname(directory.rstrip("/"))
        if path_exists_at(os.path.join(parent, "pathfinder.md"), ctx) and \
                path_exists_at(os.path.join(directory, "BRIEF.md"), ctx):
            inquiry.append(directory)
    ctx["inquiry_dirs"] = inquiry
    ctx["scan_dirs"] = [(os.path.basename(d.rstrip("/")), d) for d in inquiry]
    if project.get("scan_dirs"):
        ctx["scan_dirs"].extend((os.path.basename(d.rstrip("/")), expand(d))
                                for d in project["scan_dirs"] if read_isdir(expand(d)))
    # newest evidence for staleness
    newest = 0
    for rec in ctx["records"].values():
        newest = max(newest, parse_time(rec.get("updated")) or 0)
    if not newest:
        for run in ctx["runs"].values():
            newest = max(newest, run["ended_ms"] or 0)
    ctx["newest_evidence_ms"] = newest if newest <= at else at
    if newest > at:
        bound(ctx, newest, f"newest evidence is dated {iso(newest)}, in the future")
    return ctx


# ----------------------------------------------------------------------------- derivation

def walk_inquiry(directory):
    """Every file under an inquiry directory, skipping a nested git working tree.

    A clone under an inquiry directory is not inquiry content (stage 4, decisions.md
    9b): the kit's own stage builds left three full clones under the inquiries this
    census reads, so a `**` glob there multiplied the walk by the size of the kit and
    could link a queue hold through a file that only exists in a copy. The inquiry
    directory's own `.git` is not skipped -- the inquiry may be the repository itself.
    """
    for base, dirs, names in read_walk(directory):
        if base != directory and (".git" in dirs or ".git" in names):
            dirs[:] = []
            continue
        if base == directory and ".git" in dirs:
            dirs.remove(".git")
        for name in names:
            yield os.path.join(base, name)


def inquiry_files(directory):
    """(the file basenames a hold may link through, how many files the walk visited)."""
    names, count = set(), 0
    for path in walk_inquiry(directory):
        count += 1
        names.add(os.path.basename(path))
    return names, count


def derive(ctx):
    hold_lines = derive_holds(ctx)
    ctx["run_holds"], ctx["run_owed"] = {}, {}
    for hold in hold_lines:
        if hold["disposition"] == "HELD":
            # only the hold's subject is held; prerequisites ("waiting on X") never are.
            # A hold with no condition is attached by proximity alone; a conditional one
            # must also be about this run's own work (its action names a file the run owns
            # or shares its subject words), or every run mentioned near a hold would be held.
            action = hold.get("action") or ""
            focus = hold.get("focus_ids") or []
            for rid in focus:
                run = ctx["runs"].get(rid)
                if not run:
                    continue
                if action:
                    ok = topic_overlap(action, run)          # the hold's work is this run's
                else:
                    ok = not hold.get("condition") and len(focus) == 1   # proximity, unambiguous
                if ok:
                    ctx["run_holds"].setdefault(rid, hold)
        elif hold["disposition"] == "RELEASED-NOT-STARTED":
            # its release is met and nothing carries it: the subject run still owes the work,
            # but only when the hold's action is actually about that run's subject matter
            # the owed work may sit in the action ("-> rerun X") or, when the line has no
            # arrow, in the condition itself ("lead writes isolation steps 3-8")
            text = (hold.get("action") or "") + " " + (hold.get("condition") or "")
            for rid in hold.get("focus_ids") or []:
                run = ctx["runs"].get(rid)
                if run and text.strip() and topic_overlap(text, run):
                    ctx["run_owed"].setdefault(rid, hold)
    run_lines = derive_runs(ctx)
    ctx["live_run_ids"] = {l["id"] for l in run_lines if l["disposition"] in ("RUNNING",)}
    ctx["landed_run_ids"] = {l["id"] for l in run_lines if l["disposition"] == "LANDED"}
    # inquiry name -> its strongest hold line; its files are walked once, here
    ctx["inquiry_holds"] = {}
    ctx["inquiry_names"] = {}
    inquiry_tokens = {}
    walked = 0
    for directory in ctx["inquiry_dirs"]:
        name = os.path.basename(directory.rstrip("/")).lower()
        tokens = {name}
        for path in read_glob(os.path.join(directory, "*.md")):
            text = read_text_at(path, ctx)
            if text:
                tokens |= {t.lower() for t in
                           re.findall(r"\b[A-Za-z][\w.-]{3,}\b", text)[:4000]}
        inquiry_tokens[name] = tokens
        names, count = inquiry_files(directory)
        ctx["inquiry_names"][directory] = names
        walked += count
    ctx["files_walked"] = walked
    for hold in hold_lines:
        label = (hold["label"] + " " + " ".join(hold.get("ids", []))).lower()
        for directory in ctx["inquiry_dirs"]:
            name = os.path.basename(directory.rstrip("/")).lower()
            linked = bool(name and name in label)
            if not linked:
                for token in path_tokens(hold.get("label") or ""):
                    base = token.rstrip("/").rsplit("/", 1)[-1]
                    if base and base in ctx["inquiry_names"].get(directory, ()):
                        linked = True
                        break
            if linked:
                current = ctx["inquiry_holds"].get(name)
                rank = {"HELD": 3, "RELEASED-NOT-STARTED": 2, "OPEN-FOLLOWUP": 1}.get(
                    hold["disposition"], 0)
                if current is None or rank > {"HELD": 3, "RELEASED-NOT-STARTED": 2,
                                              "OPEN-FOLLOWUP": 1}.get(current["disposition"], 0):
                    ctx["inquiry_holds"][name] = hold
    # "absorbed" language in a line's docs, with no closure record
    ctx["paths_absorbed"] = {}
    for directory in ctx["inquiry_dirs"]:
        name = os.path.basename(directory.rstrip("/"))
        for path in read_glob(os.path.join(directory, "*.md")):
            text = read_text_at(path, ctx)
            if not text:
                continue
            text = text.lower()
            if re.search(r"absorbed (?:by|into)|folded into|superseded by", text):
                ctx["paths_absorbed"][name] = path
                break
    lines = []
    lines.extend(run_lines)
    for i, problem in enumerate(ctx.get("unreadable") or []):
        lines.append({
            "kind": "run", "id": f"unreadable:{i}", "label": f"unreadable manifest: {problem}",
            "started": None, "state": "unreadable", "disposition": "UNKNOWN", "basis": "read",
            "evidence": [{"kind": "manifest", "ref": problem, "why": "manifest unreadable"}],
            "live": {}, "followups": ["fix or remove the manifest"],
            "needs_read": [], "needs_closure": False, "as_of": iso(ctx["at"]), "_sort": ctx["at"],
        })
    lines.extend(derive_inquiries(ctx))
    lines.extend(hold_lines)
    lines.extend(derive_promises(ctx))
    lines.extend(derive_tasks(ctx))
    lines.extend(derive_absent_paths(ctx))
    lines.extend(derive_pages(ctx))
    lines.extend(derive_item_lists(ctx))
    lines.extend(derive_checks(ctx))
    lines.extend(derive_decision_gaps(ctx))
    lines.extend(derive_replay_inputs(ctx))
    inherit_open(ctx, lines)
    for i, line in enumerate(lines):
        line.setdefault("basis", "derived")
        line.setdefault("needs_closure", False)
        line["_i"] = i
    lines.sort(key=lambda r: (r.get("_sort") or 0, r["kind"], str(r.get("id"))))
    for line in lines:
        for key in ("_i", "_sort", "match", "tokens", "ids", "focus_ids", "action", "condition"):
            line.pop(key, None)
    return lines


OPEN_STATES = ("OPEN-FOLLOWUP", "HELD", "RELEASED-NOT-STARTED", "AWAITING-OWNER",
               "DIED", "FAILED", "UNKNOWN")


def derive_replay_inputs(ctx):
    """One line per input a replay could not judge: the unknown is visible, never a zero.

    Class F-HELD, stage 1f. Two inputs can be unknown at T: the queue (a file with no
    history to read, written after T, so its state at T is unknowable) and files written
    after T that the T-view refused to read. Both are printed as UNKNOWN with their
    reason, so a reader of a replay sees the hole instead of an empty list that looks like
    "nothing there".
    """
    if not ctx.get("replay"):
        return []
    lines = []
    queue = ctx.get("queue_unknown")
    if queue:
        lines.append({
            "kind": "input", "id": "input:queue.md",
            "label": "queue.md — what it held at T is unknown, so no hold, owner or follow-up "
                     "is read from it",
            "started": None, "state": "unknown", "disposition": "UNKNOWN", "basis": "read",
            "evidence": [{"kind": "queue", "ref": queue["path"], "why": queue["why"]}],
            "live": {"path": queue["path"]},
            "followups": ["read the queue as it stood at T from a copy that existed then"],
            "needs_read": [], "needs_closure": False, "as_of": iso(ctx["at"]),
            "_sort": ctx["at"],
        })
    unknown = ctx.get("replay_unknown") or {}
    if unknown:
        paths = sorted(unknown)
        lines.append({
            "kind": "input", "id": "input:unknown-at-T",
            "label": f"{len(paths)} input file(s) written after T were not read",
            "started": None, "state": "unknown", "disposition": "UNKNOWN", "basis": "read",
            "evidence": [{"kind": "path", "ref": f"{len(paths)} file(s)",
                          "why": "written after T and outside any repo history, so what each "
                                 "held at T is unknown; each file is listed below"}]
                        + [{"kind": "path", "ref": path, "why": unknown[path]}
                           for path in paths[:8]],
            "live": {"files": len(paths)},
            "followups": ["judge these from a copy that existed at T, or leave them out at T"],
            "needs_read": [], "needs_closure": False, "as_of": iso(ctx["at"]),
            "_sort": ctx["at"],
        })
    return lines


def inherit_open(ctx, lines):
    """A run cannot read LANDED/CONSUMED while an open line is about that run or its output.

    Level-triggered: the run's state follows the derived state of the things that depend on
    it. Only a line's *subject* counts -- a hold's focused run ids, or the artefacts a line
    cites -- never a run named in passing as a prerequisite, and never prose quotes, or every
    dependency edge would reopen finished work.
    """
    for line in [l for l in lines if l["kind"] == "run"]:
        if line["disposition"] not in ("LANDED", "CONSUMED"):
            continue
        run = ctx["runs"].get(line["id"]) or {}
        keys = {line["id"]}
        for _token, path in run_written(run, ctx):
            keys |= {k for k in token_keys(path) if "/" in k}    # never a bare basename
        topic = content_tokens((run.get("title") or "") + " " + (run.get("task") or ""))
        hits = []
        for other in lines:
            if other["kind"] == "run" or other["disposition"] not in OPEN_STATES:
                continue
            cited = set()
            for ev in other.get("evidence") or []:
                cited |= {k for k in token_keys(str(ev.get("ref") or "")) if "/" in k}
            if other["kind"] == "hold":
                # only a hold that actually attached to this run (same gated predicate)
                focused = (ctx.get("run_holds", {}).get(line["id"]) is other or
                           ctx.get("run_owed", {}).get(line["id"]) is other)
            else:
                focused = False
            if focused or (cited & keys):
                hits.append(other)
                continue
            if other["kind"] == "decision-gap":
                gap = str(other.get("id") or "").split(":", 1)[-1].lower()
                report = (run.get("report") or "").lower()
                for match in re.finditer(re.escape(gap), report) if gap else ():
                    near = report[max(0, match.start() - 40):match.start() + 40]
                    if re.search(r"approv\w*|decision|policy|d-\d{2}|decided", near):
                        hits.append(other)
                        break
        if hits:
            other = hits[0]
            line["disposition"] = "OPEN-FOLLOWUP"
            line["basis"] = "read"
            line["evidence"].append({"kind": "line", "ref": str(other["id"]),
                                     "why": f"open item {other['id']} is about this run's output"})
            line.setdefault("followups", []).append(f"still owed by {other['id']}")


# ----------------------------------------------------------------------------- render

def render_md(lines, ctx, meta):
    at = ctx["at"]
    counts = Counter(l["disposition"] for l in lines)
    kinds = Counter(l["kind"] for l in lines)
    out = [f"# Blind-spots census — {meta.get('title') or meta.get('name')}"]
    out.append("")
    out.append(f"generated {iso(at)} from census.jsonl; do not edit. "
               f"window {iso(ctx['since'])} → {iso(at)}. "
               f"{len(lines)} lines: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())) + ".")
    out.append("")
    out.append("Dispositions: " + "; ".join(f"{d} {counts.get(d, 0)}" for d in DISPOSITIONS) + ".")
    out.append("")
    out.append("CI: not checked (stage 1 is local-only; a configured `ci` source is not consulted "
               "and never printed as green).")
    unknown = [l for l in lines if l["disposition"] == "UNKNOWN"]
    if unknown:
        out.append("")
        out.append("UNKNOWN (each with its reason):")
        for line in unknown:
            why = "; ".join(e["why"] for e in line["evidence"][:2])
            out.append(f"- {line['id']} — {why}")
    out.append("")
    groups = [
        ("Live now", ("RUNNING", "DIED", "FAILED")),
        ("Open — nobody closed it", ("OPEN-FOLLOWUP", "RELEASED-NOT-STARTED")),
        ("Held / waiting", ("HELD", "AWAITING-OWNER")),
        ("Closed", ("LANDED", "CONSUMED", "ABSORBED", "DROPPED")),
    ]
    for title, wanted in groups:
        rows = [l for l in lines if l["disposition"] in wanted]
        if not rows:
            continue
        out.append(f"## {title} ({len(rows)})")
        out.append("")
        for line in rows:
            age_text = age(parse_time(line.get("started")), at) if line.get("started") else "-"
            head = f"- **{line['disposition']}** {line.get('label') or line['id']} "
            head += f"· {line['kind']} {line['id']} · age {age_text}"
            out.append(head)
            for ev in line.get("evidence", [])[:2]:
                out.append(f"  - {ev.get('why')} ({ev.get('ref')})")
            for nxt in line.get("followups", [])[:2]:
                out.append(f"  - next: {nxt}")
            for need in line.get("needs_read", [])[:2]:
                out.append(f"  - needs a read: {need}")
            if line.get("needs_closure"):
                out.append("  - needs a closure record (absorbed into … / dropped why …)")
        out.append("")
    if ctx.get("errors"):
        out.append("## Not checked / errors")
        out.append("")
        for err in ctx["errors"][:12]:
            out.append(f"- {err}")
        out.append("")
    unknown_now = ctx.get("replay_unknown") or {}
    if unknown_now:
        out.append("## Replay: files written after the instant (not read)")
        out.append("")
        out.append(f"{len(unknown_now)} file(s) exist now but were written after the replay "
                   f"instant and sit outside any repo history, so what they held at T is "
                   f"unknown. They were not read, and no line treats them as present at T.")
        out.append("")
        for path in sorted(unknown_now):
            out.append(f"- {path} — {unknown_now[path]}")
        out.append("")
    out.append("")
    out.append("Every line carries basis derived|decided|read; a stored status is printed as a "
               "disagreement when the artefact says otherwise. The lead's words are never evidence.")
    return "\n".join(out) + "\n"


def write_atomic(path, text):
    path = expand(path)
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


# ----------------------------------------------------------------------------- stored results

def splitext_meta(path):
    return os.path.splitext(path)[0] + ".meta.json"


def result_paths(args, project_cfg, name):
    """(jsonl, md, meta): where a result is written, from --out, the config, or the default."""
    out = args.out or project_cfg.get("out") or os.path.join(
        os.path.expanduser("~/.cache/blind-spots"), name, "census")
    out = expand(out)
    base, ext = os.path.splitext(out)
    jsonl_path = out if ext == ".jsonl" else out + ".jsonl"
    md_path = base + ".md" if ext == ".jsonl" else out + ".md"
    return jsonl_path, md_path, splitext_meta(jsonl_path)


def result_text(lines):
    return "".join(json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n" for line in lines)


def build_meta(args, ctx, lines, project_cfg):
    """The meta a stored result carries: its read set, its valid_until, and what it found."""
    until, why = valid_until(ctx)
    counts = Counter(line["disposition"] for line in lines)
    meta = {
        "kind": "census-meta", "meta": True,
        "name": project_cfg.get("name") or "bare", "title": project_cfg.get("title"),
        "as_of": iso(ctx["at"]), "since": iso(ctx["since"]),
        "valid_until": until, "valid_until_why": why,
        "inputs": READS.keys(own=result_paths(args, project_cfg, project_cfg.get("name") or "bare")),
        "args": args_key(args),
        "window_len_ms": ctx.get("window_len_ms") or 0,
        "lines": len(lines), "counts": dict(sorted(counts.items())),
        "files_walked": ctx.get("files_walked", 0), "runs": len(ctx.get("runs") or {}),
        "errors": list(ctx.get("errors") or [])[:40],
        "replay_unknown": dict(ctx.get("replay_unknown") or {}),
        "memo": {"hits": MEMO.hits, "misses": MEMO.misses,
                 "enabled": bool(MEMO.enabled)},
        "lines_sha": hashlib.sha256(result_text(lines).encode("utf-8")).hexdigest(),
    }
    return meta


def args_key(args):
    """The arguments a stored result is only good for: a different call is a different run."""
    return {"project": args.project or "",
            "config": expand(args.config) if args.config else "",
            "manifests": expand(args.manifests) if args.manifests else "",
            "at": args.at or "", "since": args.since or "",
            "window_hours": args.window_hours, "root": args.root or "~",
            "python": sys.version.split()[0],
            # the environment reaches a result twice: `~`/`$VAR` expansion is the caller's
            # HOME, and a check command's bare `python3` is the caller's PATH
            "home": os.environ.get("HOME", ""), "path": os.environ.get("PATH", "")}


def write_result(paths, lines, md, meta):
    jsonl_path, md_path, meta_path = paths
    write_atomic(jsonl_path, result_text(lines))
    write_atomic(md_path, md)
    write_atomic(meta_path, json.dumps(meta, ensure_ascii=False, sort_keys=True) + "\n")


def plain_stat(path):
    try:
        return os.stat(path)
    except OSError:
        return None


def plain_read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except (OSError, ValueError):
        return None


def repo_identity(root):
    """(HEAD, branch) now, or ("", "") when the repo cannot be read."""
    try:
        head = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"],
                              capture_output=True, text=True, timeout=5).stdout.strip()
        branch = subprocess.run(["git", "-C", root, "rev-parse", "--abbrev-ref", "HEAD"],
                                capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "", ""
    return head, branch


def inputs_changed(inputs):
    """The first input key that no longer matches, in words, or None when all are equal.

    The order is deliberate: the census's own source, then the check programs, then the
    repos' HEADs, then files, then directories -- so the reason a result was not reused
    names the most consequential change first.
    """
    for path, digest in inputs.get("code") or []:
        st = plain_stat(path)
        if st is None:
            return f"the census reads {path}, which is gone"
        try:
            with open(path, "rb") as fh:
                now = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            now = ""
        if now != digest:
            return f"{path} changed (sha256 {digest[:12]} -> {now[:12] or 'unreadable'})"
    for root, head, branch in inputs.get("repos") or []:
        now_head, now_branch = repo_identity(root)
        if (now_head, now_branch) != (head, branch):
            return (f"{root}: HEAD {head[:7] or '-'} -> {now_head[:7] or '-'}, "
                    f"branch {branch or '-'} -> {now_branch or '-'}")
    for path, size, mtime_ns in inputs.get("files") or []:
        st = plain_stat(path)
        if st is None:
            if size is not None:
                return f"{path} disappeared"
            continue
        if size is None:
            return f"{path} appeared"
        if (size, mtime_ns) == (0, 0):
            continue                  # a presence key: "it exists" is the whole key
        if statmod.S_ISDIR(st.st_mode):
            return f"{path} is now a directory"
        if (st.st_size, st.st_mtime_ns) != (size, mtime_ns):
            return (f"{path} changed (size {size} -> {st.st_size}, "
                    f"mtime_ns {mtime_ns} -> {st.st_mtime_ns})")
    for path, mtime_ns in inputs.get("dirs") or []:
        st = plain_stat(path)
        now = None if st is None else st.st_mtime_ns
        if now != mtime_ns:
            return f"{path}/ changed (a name was added, removed or renamed there)"
    return None


def load_previous(path):
    """(meta, lines, why) from a stored result: the meta sidecar, else a meta first line."""
    text = plain_read(path)
    if text is None:
        return None, None, f"{path}: unreadable"
    meta, lines = None, []
    side = splitext_meta(path)
    meta_text = plain_read(side)
    if meta_text is not None:
        try:
            meta = json.loads(meta_text)
        except ValueError:
            return None, None, f"{side}: not JSON"
    for raw in text.splitlines():
        if not raw.strip():
            continue
        try:
            rec = json.loads(raw)
        except ValueError:
            return None, None, f"{path}: not one JSON object per line"
        if isinstance(rec, dict) and rec.get("meta") is True:
            if meta is None:
                meta = rec
            continue
        lines.append(rec)
    if meta is None:
        return None, None, f"{path}: carries no census meta (a result from this census does)"
    if meta.get("lines_sha"):
        now = hashlib.sha256(result_text(lines).encode("utf-8")).hexdigest()
        if now != meta["lines_sha"]:
            return None, None, f"{path}: its lines no longer match its meta"
    return meta, lines, ""


def reuse_result(args):
    """(previous, why): the stored result when every input key is equal and now < valid_until.

    `previous` is {"path", "meta", "lines"} when a caller may serve it unchanged; None
    otherwise, and `why` names the one fact that forbade reuse. No timer, no age, no TTL:
    the answer comes from the input keys and from valid_until only.
    """
    if not args.reuse:
        return None, ""
    path = expand(args.reuse)
    with READS.paused():          # reading a stored result is not an input of this one
        meta, lines, why = load_previous(path)
        if meta is None:
            return None, why
        if meta.get("args") != args_key(args):
            return None, f"{path}: written for a different call ({meta.get('args')})"
        until = parse_time(meta.get("valid_until")) if meta.get("valid_until") else None
        now = now_ms()
        as_of = parse_time(meta.get("as_of"))
        if as_of is not None and now < as_of:
            return None, (f"the clock is {iso(now)}, earlier than the stored result's "
                          f"as_of {iso(as_of)}")
        if until is not None and now >= until:
            return None, (f"the clock is {iso(now)}, past valid_until {iso(until)} "
                          f"({meta.get('valid_until_why')})")
        changed = inputs_changed(meta.get("inputs") or {})
        if changed:
            return None, changed
        return {"path": path, "meta": meta, "lines": lines}, ""


def emit_previous(args, previous, started):
    """Print a stored result exactly as the run that produced it did (md re-rendered)."""
    meta, lines = previous["meta"], previous["lines"]
    ctx = {"at": parse_time(meta.get("as_of")) or now_ms(),
           "since": parse_time(meta.get("since")),
           "errors": meta.get("errors") or [],
           "replay_unknown": meta.get("replay_unknown") or {},
           "files_walked": meta.get("files_walked", 0), "runs": {}}
    title = {"name": meta.get("name"), "title": meta.get("title")}
    print(f"census: reused {previous['path']} as of {meta.get('as_of')} "
          f"(every input key is equal; valid until "
          f"{meta.get('valid_until') or 'no clock rule applies'})", file=sys.stderr)
    if args.json:
        print(json.dumps(meta, ensure_ascii=False, sort_keys=True))
        for line in lines:
            print(json.dumps(line, ensure_ascii=False, sort_keys=True))
        if args.stats:
            print(json.dumps({"stats": True, "lines": len(lines),
                              "files_walked": meta.get("files_walked", 0),
                              "inquiry_dirs": None, "runs": meta.get("runs", 0)}))
        return 0
    if args.summary:
        counts = Counter(line["disposition"] for line in lines)
        for disp in DISPOSITIONS:
            print(f"{disp:22s} {counts.get(disp, 0)}")
        print(f"{'files walked':22s} {meta.get('files_walked', 0)}")
        print(f"{'lines':22s} {len(lines)}  (reused in {time.time() - started:.2f}s)")
        return 0
    md = render_md(lines, ctx, title)
    if not args.no_write:
        jsonl_path, md_path, meta_path = result_paths(args, title, meta.get("name") or "bare")
        # the stored files already hold exactly this result: writing them again would
        # cost 5 MB and move three mtimes for nothing
        if jsonl_path != previous["path"]:
            write_result((jsonl_path, md_path, meta_path), lines, md, meta)
        print(md, end="")
        print(f"\n[written {jsonl_path} and {md_path} in {time.time() - started:.2f}s "
              f"(reused)]", file=sys.stderr)
    else:
        print(md, end="")
    return 0


# ----------------------------------------------------------------------------- main

def main(argv=None):
    parser = argparse.ArgumentParser(description="Blind-spots census")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--project", default="")
    parser.add_argument("--manifests", default="")
    parser.add_argument("--at", default="")
    parser.add_argument("--since", default="")
    parser.add_argument("--window-hours", type=float, default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--stats", action="store_true",
                        help="with --json: a last object counting the inquiry walk")
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--no-write", action="store_true")
    parser.add_argument("--out", default="")
    parser.add_argument("--root", default="~")
    parser.add_argument("--reuse", default="",
                        help="a stored result: print it, instead of a fresh census, when "
                             "every input key is equal and the clock is before valid_until")
    parser.add_argument("--cache-dir", default="",
                        help="where the content memo lives (default: beside the result)")
    parser.add_argument("--no-cache", action="store_true",
                        help="compute everything; read and write no content memo")
    args = parser.parse_args(argv)
    READS.reset()
    started = time.time()
    if args.reuse:
        previous, why = reuse_result(args)
        if previous is not None:
            return emit_previous(args, previous, started)
        print(f"census: recomputed: {why}", file=sys.stderr)
    project_cfg = {}
    try:
        if not args.manifests:
            project_cfg = load_config(args.config, args.project)
    except Exception:
        project_cfg = {}
    MEMO.configure(os.path.join(memo_cache_dir(args, project_cfg), "memo.sqlite3"),
                   enabled=not (args.no_cache or os.environ.get("CENSUS_MEMO") == "0"))
    try:
        try:
            ctx = build_context(args)
            lines = derive(ctx)
        except Exception as exc:  # a bad config is an exit, never a silent empty census
            print(f"census: {exc}", file=sys.stderr)
            return 2
    finally:
        MEMO.flush()
    elapsed = time.time() - started
    meta = {"name": project_cfg.get("name") or "bare", "title": project_cfg.get("title")}
    census_meta = build_meta(args, ctx, lines, project_cfg)
    if args.json:
        print(json.dumps(census_meta, ensure_ascii=False, sort_keys=True))
        for line in lines:
            print(json.dumps(line, ensure_ascii=False, sort_keys=True))
        if args.out and not args.no_write:      # --json picks stdout, --out stores the result
            write_result(result_paths(args, project_cfg, meta["name"]),
                         lines, render_md(lines, ctx, meta), census_meta)
        if args.stats:
            print(json.dumps({"stats": True, "lines": len(lines),
                              "files_walked": ctx.get("files_walked", 0),
                              "inquiry_dirs": len(ctx.get("inquiry_dirs") or []),
                              "runs": len(ctx.get("runs") or {})}))
        return 0
    if args.summary:
        counts = Counter(l["disposition"] for l in lines)
        for disp in DISPOSITIONS:
            print(f"{disp:22s} {counts.get(disp, 0)}")
        print(f"{'files walked':22s} {ctx.get('files_walked', 0)}")
        print(f"{'lines':22s} {len(lines)}  ({elapsed:.2f}s)")
        return 0
    md = render_md(lines, ctx, meta)
    if not args.no_write:
        paths = result_paths(args, project_cfg, meta["name"])
        jsonl_path, md_path, meta_path = paths
        write_result(paths, lines, md, census_meta)
        print(md, end="")
        print(f"\n[written {jsonl_path} and {md_path} in {elapsed:.2f}s]"
              + (f"\n[meta {meta_path}: valid until {census_meta['valid_until']}]"
                 if census_meta["valid_until"] != census_meta["as_of"] else ""),
              file=sys.stderr)
    else:
        print(md, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
