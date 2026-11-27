#!/usr/bin/env python3
"""pre-commit gate: blocks a staged own/X/SKILL.md whose exact text has no completed eval-bank result;
warns (never blocks) if any completed result for that text is FAIL. An ERROR row (the run or grader broke)
is not a result: it never satisfies the gate, and is named in the block message.
A result counts when a row in evals/results/ tested skill X at this text (skill_sha), or, for
principles, any row run with this router text (router_sha). Run: evals/run.py X (evals/README.md).

  check.py           gate the staged own/*/SKILL.md files (pre-commit; exit 1 blocks)
  check.py --status  read-only: per-skill coverage of the working-tree text, one state per active case:
                     CURRENT:PASS / CURRENT:FAIL (latest completed row at the exact skill_sha + router_sha),
                     ERROR (only ERROR rows at those shas), STALE (rows only for other text), UNRUN (no rows)"""
import glob, hashlib, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
COMPLETED = ("PASS", "FAIL")
STATES = ("CURRENT:PASS", "CURRENT:FAIL", "ERROR", "STALE", "UNRUN")


def completed(row):
    return row.get("verdict") in COMPLETED


def load_rows(here=None):
    here = here or HERE
    return [json.loads(l) for f in sorted(glob.glob(f"{here}/results/*.jsonl")) for l in open(f) if l.strip()]


def load_cases(here=None):
    """-> ({case_id: skill} for active cases, set of retired case ids)"""
    active, retired, _ = load_cases_with_kinds(here)
    return active, retired


def load_cases_with_kinds(here=None):
    """-> ({case_id: skill}, set(retired), {case_id: kind})"""
    here = here or HERE
    active, retired, kinds = {}, set(), {}
    for f in sorted(glob.glob(f"{here}/cases/*.md")):
        txt = open(f).read()
        cid = re.search(r"^id: (.+)$", txt, re.M).group(1).strip()
        sk = re.search(r"^skill: (.+)$", txt, re.M).group(1).strip()
        kind = m.group(1).strip() if (m := re.search(r"^kind: (.*)$", txt, re.M)) else ""
        disc = m.group(1).strip() if (m := re.search(r"^discriminating: (.*)$", txt, re.M)) else ""
        if disc.startswith("retired"):
            retired.add(cid)
        else:
            active[cid] = sk
            kinds[cid] = kind
    return active, retired, kinds


def paired_contrast_gate(staged_case_texts, active, kinds, err=sys.stderr):
    """Block adding a new positive failure case for a skill lacking any active negative preservation guard.

    Prevents defect-driven over-correction (XSTest / exaggerated safety): fixing an error with a new
    positive test requires at least one paired negative contrast guard for that skill.
    """
    all_active = dict(active)
    all_kinds = dict(kinds)
    added_positives = []
    for path, txt in staged_case_texts:
        cid_m = re.search(r"^id: (.+)$", txt, re.M)
        sk_m = re.search(r"^skill: (.+)$", txt, re.M)
        kind_m = re.search(r"^kind: (.+)$", txt, re.M)
        disc_m = re.search(r"^discriminating: (.*)$", txt, re.M)
        if not (cid_m and sk_m):
            continue
        cid, sk = cid_m.group(1).strip(), sk_m.group(1).strip()
        kind = kind_m.group(1).strip() if kind_m else ""
        if disc_m and disc_m.group(1).strip().startswith("retired"):
            continue
        all_active[cid] = sk
        all_kinds[cid] = kind
        if kind == "positive":
            added_positives.append((cid, sk, path))

    blocked = 0
    for cid, sk, path in added_positives:
        has_neg = any(s == sk and all_kinds.get(c) == "negative" for c, s in all_active.items())
        if not has_neg:
            blocked += 1
            print(
                f"evals: BLOCKED: {path} adds positive case '{cid}' for '{sk}' with NO paired "
                f"'kind: negative' preservation/contrast guard for '{sk}' (add one to prevent over-correction)",
                file=err,
            )
    return 1 if blocked else 0


def sha12(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def gate(staged, rows, active, retired, err=sys.stderr):
    """staged: [(path, sha12 of staged text)]. Returns the exit code (1 = some text lacks a completed result)."""
    skills = set(active.values())
    missing = 0
    for path, h in staged:
        m = re.fullmatch(r"own/([^/]+)/SKILL\.md", path)
        if not m:
            continue
        x = m.group(1)
        hits = [r for r in rows if r.get("case") not in retired and
                ((r.get("skill") == x and r.get("skill_sha") == h) or (x == "principles" and r.get("router_sha") == h))]
        done = [r for r in hits if completed(r)]
        if not done:
            missing += 1
            if hits:
                errs = ", ".join(sorted({r["case"] for r in hits}))
                why = f"only ERROR rows for this text ({errs}); rerun: python3 evals/run.py {x}"
            elif x not in skills and x != "principles":
                why = "the bank has no case for it yet (add one recorded before this edit)"
            else:
                why = f"no result for this text; run: python3 evals/run.py {x}"
            print(f"evals: BLOCKED: {path} is staged without a completed eval-bank result: {why}", file=err)
            continue
        fails = [r for r in done if r.get("verdict") == "FAIL"]
        if fails:
            bad = ", ".join(sorted({f"{r['case']}=FAIL" for r in fails}))
            print(f"evals: warning: {path} ({len(done) - len(fails)}/{len(done)} PASS for {h}; non-passing: {bad})", file=err)
    return 1 if missing else 0


def case_states(active, rows, skill_shas, router_sha):
    """-> {case_id: state}. rows in run order (latest last); skill_shas: {skill: sha12 of current text}."""
    out = {}
    for cid, sk in active.items():
        mine = [r for r in rows if r.get("case") == cid]
        exact = [r for r in mine if r.get("skill_sha") == skill_shas.get(sk) and r.get("router_sha") == router_sha]
        done = [r for r in exact if completed(r)]
        if done:
            out[cid] = f"CURRENT:{done[-1]['verdict']}"
        elif exact:
            out[cid] = "ERROR"
        elif mine:
            out[cid] = "STALE"
        else:
            out[cid] = "UNRUN"
    return out


def status(here=None, root=None, out=sys.stdout):
    here = here or HERE
    root = root or os.path.dirname(here)
    active, _ = load_cases(here)
    read = lambda sk: open(p, "rb").read() if os.path.exists(p := f"{root}/own/{sk}/SKILL.md") else b""
    skill_shas = {sk: sha12(read(sk)) for sk in set(active.values()) | {"principles"}}
    states = case_states(active, load_rows(here), skill_shas, skill_shas["principles"])
    print(f"eval coverage at router_sha {skill_shas['principles']} (active cases only; retired excluded)", file=out)
    print(f"{'skill':24} {'sha':12} " + " ".join(f"{s:>12}" for s in STATES), file=out)
    for sk in sorted(set(active.values())):
        mine = {c: s for c, s in states.items() if active[c] == sk}
        print(f"{sk:24} {skill_shas[sk]:12} " + " ".join(f"{sum(v == s for v in mine.values()):>12}" for s in STATES), file=out)
        for s in STATES[1:]:
            ids = sorted(c for c, v in mine.items() if v == s)
            if ids:
                print(f"  {s}: {', '.join(ids)}", file=out)
    print("total".ljust(37) + " ".join(f"{sum(v == s for v in states.values()):>12}" for s in STATES), file=out)
    return states


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--status" in argv:
        status()
        return 0
    names = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=AM"],
                           capture_output=True, text=True).stdout.split()
    staged = [(p, sha12(subprocess.run(["git", "show", f":{p}"], capture_output=True).stdout))
              for p in names if re.fullmatch(r"own/[^/]+/SKILL\.md", p)]
    staged_cases = [(p, subprocess.run(["git", "show", f":{p}"], capture_output=True, text=True).stdout)
                    for p in names if re.fullmatch(r"evals/cases/[^/]+\.md", p)]
    active, retired, kinds = load_cases_with_kinds()
    rc1 = gate(staged, load_rows(), active, retired)
    rc2 = paired_contrast_gate(staged_cases, active, kinds)
    return 1 if (rc1 or rc2) else 0


if __name__ == "__main__":
    sys.exit(main())
