#!/usr/bin/env python3
"""pre-commit warn (never blocks): a staged own/X/SKILL.md whose exact text has no eval-bank result.
A result counts when a row in evals/results/ tested skill X at this text (skill_sha), or, for
principles, any row run with this router text (router_sha). Run: evals/run.py X (evals/README.md)."""
import glob, hashlib, json, os, re, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
staged = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=AM"], capture_output=True, text=True).stdout.split()
rows = [json.loads(l) for f in glob.glob(f"{HERE}/results/*.jsonl") for l in open(f) if l.strip()]
skills = {re.search(r"^skill: (.+)$", open(f).read(), re.M).group(1) for f in glob.glob(f"{HERE}/cases/*.md")}
for path in staged:
    m = re.fullmatch(r"own/([^/]+)/SKILL\.md", path)
    if not m:
        continue
    x = m.group(1)
    h = hashlib.sha256(subprocess.run(["git", "show", f":{path}"], capture_output=True).stdout).hexdigest()[:12]
    if any((r["skill"] == x and r["skill_sha"] == h) or (x == "principles" and r["router_sha"] == h) for r in rows):
        continue
    why = "the bank has no case for it yet (add one recorded before this edit)" if x not in skills and x != "principles" \
        else f"no result for this text; run: python3 evals/run.py {x}"
    print(f"evals: warning: {path} is staged without an eval-bank result: {why}")
