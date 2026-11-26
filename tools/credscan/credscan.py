#!/usr/bin/env python3
"""Find live credentials copied out of their home, whoever copied them.

Why: recorded misses where a key left its home and nothing saw it.
  - 2026-11-17 SL-2 (`accept/sl2.py --observe`) copied the live ~/.pi/agent/auth.json into a
    scratch agent dir; a call there rotated the single-use OAuth refresh token and the live
    Anthropic login died (~/Work/tries/queue.md:542).
  - 2026-11-17 1aa9fb94: the same script copied the opencode-go key into scratch (queue.md:579).
  - 941b4c1: an NVIDIA key committed in ~/Work/tries (that repo's pre-commit now runs gitleaks).
Both copies were made by Python scripts, so a guard on `cp` in bash commands would have seen
neither. The sensor here is the copy itself: any file under ROOTS whose bytes contain a live
secret value (strongest-layer: sense the error, not the act that might cause it).

Live values are read at run time from HOMES and kept in memory only; output names the key
(`auth.json:anthropic.refresh`, `keys.env:NVIDIA_API_KEY`), never its value.

  credscan.py scan    walk files changed since the last scan (all files on the first run),
                      recheck old hits, write STATE. Cron, every 10 minutes.
  credscan.py line    one status token for plan_line.py `checks_show`, empty when clean.
  credscan.py         full list of hits.
  credscan.py patterns [PATH...]
                      a second sensor for keys that never had a home (2026-11-25 N25-2: a Google
                      `AIza...` key pasted into Antigravity chat; the value pass above cannot see a
                      value it was never given). Matches well-known key prefixes under PATH (default
                      PATTERN_ROOTS, the chat and log stores) and prints `pattern<TAB>file:line`
                      only, never the match. Exit 1 when anything matched. On demand, not in cron:
                      a prefix hit cannot tell a revoked key from a live one, so it would never clear.

A hit clears when its file is deleted or no longer holds the value. Rotated keys drop out by
themselves: a stale copy of a dead key is not live, so it is not a hit. Stdlib only.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time

H = os.path.expanduser("~")
HOMES = {f"{H}/.pi/agent/auth.json": "auth.json", f"{H}/.config/litmt/keys.env": "keys.env"}
# Files a tool keeps its own copy in by design (huggingface-cli login writes the HF token here).
TOOL_HOMES = {f"{H}/.cache/huggingface/token", f"{H}/.cache/huggingface/stored_tokens"}
# Identifiers, not secrets: a name ending so is not scanned (baseline 2026-11-21: 102 of 108 hits
# were COLAB_QUOTA_PROJECT). Any other name stays scanned, so a new secret is caught by default.
NOT_SECRET = re.compile(r"(_PROJECT|_ACCOUNT_ID|_ID|_USER|_USERNAME|_EMAIL|_URL|_HOST|_REGION|_BUCKET|_ENDPOINT)$")
ROOTS = ["/tmp", "/mnt/data", f"{H}/Work", f"{H}/Projects", f"{H}/.cache",
         f"{H}/.pi/agent/sessions", f"{H}/.claude/projects"]
SKIP_DIRS = {".git", "node_modules", ".venv", "restic", "uv", "pip", "lost+found"}
MAX_BYTES = 20_000_000
MIN_LEN = 20          # shorter strings in auth.json are types and ids, not secrets
STATE = f"{H}/.local/state/credscan.json"
# Where pasted text lands: agent transcripts, chat memory, retro logs.
PATTERN_ROOTS = [f"{H}/.gemini/antigravity-cli", f"{H}/.optchat/profiles", f"{H}/.local/state/retrospective/logs",
                 f"{H}/.claude/projects", f"{H}/.pi/agent/sessions", f"{H}/.t3/userdata/providers"]
_B = rb"(?<![A-Za-z0-9_-])"   # the prefix starts a token
PATTERNS = {name: re.compile(_B + rx) for name, rx in {
    "google_api_key": rb"AIza[0-9A-Za-z_-]{35}",
    "anthropic_key": rb"sk-ant-[A-Za-z0-9_-]{20,}",
    "openai_project_key": rb"sk-proj-[A-Za-z0-9_-]{20,}",
    "openai_key": rb"sk-(?!ant-|proj-)[A-Za-z0-9_-]{32,}",
    "github_token": rb"gh[pousr]_[A-Za-z0-9]{36}",
    "github_fine_pat": rb"github_pat_[A-Za-z0-9_]{60,}",
    "slack_token": rb"xox[baprs]-[A-Za-z0-9-]{10,}",
    "aws_access_key": rb"(?:AKIA|ASIA)[0-9A-Z]{16}",
    "huggingface_token": rb"hf_[A-Za-z0-9]{34,}",
    "nvidia_key": rb"nvapi-[A-Za-z0-9_-]{40,}",
    "private_key": rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----",
}.items()}
os.makedirs(os.path.dirname(STATE), exist_ok=True)


def live_values() -> dict[str, str]:
    """value -> key name, from the homes. Missing homes give nothing."""
    out: dict[str, str] = {}

    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, f"{path}.{k}" if path else k)
        elif isinstance(o, str) and len(o) >= MIN_LEN and not o.startswith(("http", "/")):
            out[o] = f"auth.json:{path}"
    try:
        walk(json.load(open(f"{H}/.pi/agent/auth.json")), "")
    except (OSError, ValueError):
        pass
    try:
        for line in open(f"{H}/.config/litmt/keys.env"):
            m = re.match(r"\s*(?:export\s+)?(\w+)=[\"']?([^\"'\s#]+)", line)
            if m and len(m.group(2)) >= MIN_LEN and not NOT_SECRET.search(m.group(1)):
                out[m.group(2)] = f"keys.env:{m.group(1)}"
    except OSError:
        pass
    return out


def hits_in(path: str, values: dict[str, str]) -> list[str]:
    try:
        if os.path.realpath(path) in HOMES or path in TOOL_HOMES or os.path.getsize(path) > MAX_BYTES:
            return []
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return []
    return sorted({name for v, name in values.items() if v.encode() in data})


def files_since(since: float, roots: list[str] = ROOTS):
    for root in roots:
        for d, dirs, files in os.walk(root):
            dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
            for f in files:
                p = os.path.join(d, f)
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                if st.st_mtime >= since and os.path.isfile(p) and not os.path.islink(p):
                    yield p


def pattern_hits(path: str) -> list[tuple[str, int]]:
    """(pattern name, line number) for each prefix match in path; the matched bytes are dropped here."""
    out = []
    try:
        with open(path, "rb") as f:
            for n, line in enumerate(f, 1):
                out += [(name, n) for name, rx in PATTERNS.items() if rx.search(line)]
    except OSError:
        pass
    return out


def patterns(paths: list[str]) -> int:
    found = 0
    files = [p for p in paths if os.path.isfile(p)]
    for p in [*files, *files_since(0, [p for p in paths or PATTERN_ROOTS if p not in files])]:
        for name, n in pattern_hits(p):
            print(f"{name}\t{p}:{n}")
            found += 1
    return 1 if found else 0


def load() -> dict:
    try:
        return json.load(open(STATE))
    except (OSError, ValueError):
        return {"last": 0, "hits": {}}


def scan() -> dict:
    import fcntl
    lock = open(STATE + ".lock", "w")
    try:                                     # a long first scan must not be joined by cron's next one
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("credscan: another scan holds the lock; showing its last saved state", file=sys.stderr)
        return load()
    state, values = load(), live_values()
    start = time.time()
    hits = {}
    for p in state.get("hits", {}):          # old hits: still there, still live?
        h = hits_in(p, values)
        if h:
            hits[p] = h
    for p in files_since(state.get("last", 0) - 60):
        h = hits_in(p, values)
        if h:
            hits[p] = h
    state = {"last": start, "scanned_at": time.strftime("%FT%TZ", time.gmtime(start)),
             "keys": len(values), "hits": hits}
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, STATE)
    return state


def main(argv: list[str]) -> int:
    mode = argv[1] if len(argv) > 1 else ""
    if mode == "patterns":
        return patterns(argv[2:])
    state = scan() if mode == "scan" else load()
    hits = state.get("hits", {})
    if mode == "line":
        if not state.get("last"):
            print("credscan: never ran (cron */10 credscan.py scan)")
        elif time.time() - state["last"] > 3600:
            print(f"credscan: stale, last scan {state.get('scanned_at')}")
        elif hits:
            first = next(iter(hits))
            print(f"LIVE KEYS OUTSIDE HOME: {len(hits)} files, e.g. {first} ({', '.join(hits[first])})"
                  " - delete the copy or rotate (python3 ~/Work/skills/tools/credscan/credscan.py)")
        return 0
    if mode != "scan":
        print(f"last scan {state.get('scanned_at')}, {state.get('keys')} live values")
        for p, names in hits.items():
            print(f"{p}\t{', '.join(names)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
