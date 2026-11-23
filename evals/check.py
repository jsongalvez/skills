#!/usr/bin/env python3
"""pre-commit gate: blocks a staged own/X/SKILL.md whose exact text has no eval-bank result;
warns (never blocks) if any result for that text is FAIL or ERROR.
A result counts when a row in evals/results/ tested skill X at this text (skill_sha), or, for
principles, any row run with this router text (router_sha). Run: evals/run.py X (evals/README.md)."""
import glob, hashlib, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
staged = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=AM"], capture_output=True, text=True).stdout.split()
rows = [json.loads(l) for f in sorted(glob.glob(f"{HERE}/results/*.jsonl")) for l in open(f) if l.strip()]
skills, retired = set(), set()
for f in glob.glob(f"{HERE}/cases/*.md"):
    txt = open(f).read()
    cid = re.search(r"^id: (.+)$", txt, re.M).group(1).strip()
    sk = re.search(r"^skill: (.+)$", txt, re.M).group(1).strip()
    disc = m.group(1).strip() if (m := re.search(r"^discriminating: (.*)$", txt, re.M)) else ""
    if disc.startswith("retired"):
        retired.add(cid)
    else:
        skills.add(sk)
missing = 0
for path in staged:
    m = re.fullmatch(r"own/([^/]+)/SKILL\.md", path)
    if not m:
        continue
    x = m.group(1)
    h = hashlib.sha256(subprocess.run(["git", "show", f":{path}"], capture_output=True).stdout).hexdigest()[:12]
    hits = [r for r in rows if r.get("case") not in retired and ((r["skill"] == x and r["skill_sha"] == h) or (x == "principles" and r["router_sha"] == h))]
    if not hits:
        missing += 1
        why = "the bank has no case for it yet (add one recorded before this edit)" if x not in skills and x != "principles" \
            else f"no result for this text; run: python3 evals/run.py {x}"
        print(f"evals: BLOCKED: {path} is staged without an eval-bank result: {why}", file=sys.stderr)
        continue
    fails = [r for r in hits if r.get("verdict") != "PASS"]
    if fails:
        bad = ", ".join(sorted({f"{r['case']}={r.get('verdict')}" for r in fails}))
        print(f"evals: warning: {path} ({len(hits) - len(fails)}/{len(hits)} PASS for {h}; non-passing: {bad})", file=sys.stderr)
sys.exit(1 if missing else 0)
