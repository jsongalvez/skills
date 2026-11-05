#!/usr/bin/env python3
"""List the places where code keeps state by hand: flags, status strings,
timers, retries and cache drops. Each file with two or more of them is a
candidate implicit state machine. Usage: scan.py <dir> [--min N] [--json]"""
import json, os, re, sys

EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".svelte", ".vue", ".kt", ".java", ".go", ".py", ".swift", ".dart")
SKIP = {"node_modules", "dist", "build", ".git", "vendor", ".svelte-kit", "target", "__pycache__", "generated"}
WORDS = r"(?:loading|saving|busy|pending|sending|syncing|refreshing|fetching|submitting|open|ready|done|dirty|stale|error|failed|offline|online|retry|attempt|status|state|phase|mode|step|stage)"
KINDS = {
    # a variable whose name says it tracks a phase
    "flag": re.compile(r"\b(?:let|var|val|const|private var|var)\s+((?:is|has|show|can)?\w*" + WORDS + r"\w*)\s*(?::[^=]+)?=\s*(?:\$state\()?\s*(true|false|null|['\"]\w+['\"]|\w+\.\w+)", re.I),
    # a string or enum compared as a phase
    "status": re.compile(r"\b(\w*(?:status|state|phase|mode|step|stage|kind))\s*(?:===?|!==?|==)\s*['\"](\w+)['\"]", re.I),
    "timer": re.compile(r"\b(setTimeout|setInterval|clearTimeout|delay\(|Timer\(|time\.After|time\.NewTimer)"),
    "retry": re.compile(r"\b(retry|retries|attempts?|backoff)\b", re.I),
    "cache": re.compile(r"\b(forget|invalidate|evict|clearCache|\.delete\(|localStorage\.removeItem|cache\.clear)\b"),
    "await": re.compile(r"^\s*(?:const|let|val|var)?\s*\w*\s*=?\s*await\s"),
}

def scan(root):
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP and not x.startswith(".")]
        for f in files:
            if not f.endswith(EXT) or ".test." in f or ".spec." in f or f.endswith("Test.kt"):
                continue
            p = os.path.join(d, f)
            try:
                lines = open(p, encoding="utf-8", errors="replace").read().splitlines()
            except OSError:
                continue
            hits = {}
            for i, line in enumerate(lines, 1):
                for k, rx in KINDS.items():
                    m = rx.search(line)
                    if m:
                        hits.setdefault(k, []).append((i, m.group(1) if m.groups() else m.group(0)))
            # a run of awaits on consecutive statements is a waterfall candidate
            aw = [i for i, _ in hits.pop("await", [])]
            runs = [a for a, b in zip(aw, aw[1:]) if b - a <= 2]
            if runs:
                hits["await-run"] = [(i, "await then await") for i in runs]
            flags = {n for _, n in hits.get("flag", [])}
            statuses = {n.lower() for _, n in hits.get("status", [])}
            score = len(flags) + len(statuses) + (1 if "timer" in hits else 0) + (1 if "retry" in hits else 0) + (1 if "cache" in hits else 0)
            if hits:
                out.append({"file": os.path.relpath(p, root), "score": score, "flags": sorted(flags),
                            "statuses": sorted(statuses), "hits": {k: v[:12] for k, v in hits.items()}})
    return sorted(out, key=lambda r: -r["score"])

def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    mn = int(a[a.index("--min") + 1]) if "--min" in a else 2
    rows = [r for r in scan(a[0]) if r["score"] >= mn]
    if "--json" in a:
        print(json.dumps(rows, indent=1)); return
    for r in rows:
        print(f"{r['score']:3}  {r['file']}")
        if r["flags"]: print("       flags:    " + ", ".join(r["flags"]))
        if r["statuses"]: print("       statuses: " + ", ".join(r["statuses"]))
        for k in ("timer", "retry", "cache", "await-run"):
            if k in r["hits"]:
                print(f"       {k}: lines " + ", ".join(str(i) for i, _ in r["hits"][k]))
    print(f"{len(rows)} candidate files (score >= {mn})")

if __name__ == "__main__":
    main()
