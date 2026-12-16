#!/usr/bin/env python3
"""pre-commit gate: blocks a staged own/X/SKILL.md whose exact text has no completed eval-bank result;
warns (never blocks) if any completed result for that text is FAIL. An ERROR row (the run or grader broke)
is not a result: it never satisfies the gate, and is named in the block message.
A result counts when a row in evals/results/ tested skill X at this text (skill_sha), or, for
principles, any row run with this router text (router_sha); for other skills the row must also match the
current router text (router_sha), as --status does. A negative (preservation) case that regressed PASS -> FAIL
at the staged text blocks. A changed or deleted `criterion:` line in an existing evals/cases/*.md blocks
(author a new case ID instead) unless CRITERION_CHANGE=1 is set; the commit-msg hook (guard_diff.py)
then also requires a 'Criterion-Change: <reason >=15 chars>' trailer. Run: evals/run.py X (evals/README.md).

  check.py           gate the staged own/*/SKILL.md and evals/cases/*.md files (pre-commit; exit 1 blocks)
  check.py --msg-file FILE  same, but a 'Criterion-Change:' trailer in FILE unlocks criterion edits
  check.py --status  read-only: per-skill coverage of the working-tree text, one state per active case:
                     CURRENT:PASS / CURRENT:FAIL (latest completed row at the exact skill_sha + router_sha),
                     ERROR (only ERROR rows at those shas), STALE (rows only for other text), UNRUN (no rows)"""
import glob, hashlib, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
COMPLETED = ("PASS", "FAIL")
STATES = ("CURRENT:PASS", "CURRENT:FAIL", "ERROR", "STALE", "UNRUN")


def completed(row):
    return row.get("verdict") in COMPLETED


def skill_rows(rows):
    """Rows that tested skill text. `zero_skill: True` rows (run.py --zero-skill baseline) ran with no skill or
    router text, so they never count toward (skill_sha, router_sha) coverage, staleness, or regressions."""
    return [r for r in rows if not r.get("zero_skill")]


def load_rows(here=None):
    here = here or HERE
    return skill_rows(json.loads(l) for f in sorted(glob.glob(f"{here}/results/*.jsonl")) for l in open(f) if l.strip())


def load_cases(here=None):
    """-> ({case_id: skill} for active cases, set of retired case ids)"""
    active, retired, _ = load_cases_with_kinds(here)
    return active, retired


def load_cases_with_kinds(here=None):
    """-> ({case_id: skill}, set(retired), {case_id: kind})"""
    here = here or HERE
    return case_metadata(open(f).read() for f in sorted(glob.glob(f"{here}/cases/*.md")))


def frontmatter(txt):
    return (txt or "").replace("\r\n", "\n").replace("\r", "\n").partition("\n---\n")


def case_metadata(texts):
    active, retired, kinds = {}, set(), {}
    for txt in texts:
        txt = frontmatter(txt)[0]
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


CRITERION_JUSTIFIED = re.compile(r"^[ \t]*Criterion-Change:[ \t]*(.*)$", re.I)


def criteria_of(txt):
    head, separator, _ = frontmatter(txt)
    if not separator or not head.startswith("---\n"):
        return []
    # Match the grader's frontmatter key/value split, without losing duplicate keys.
    criteria = []
    for line in head.splitlines()[1:]:
        key, sep, value = line.partition(": ")
        if (key if sep else key.rstrip(":")) == "criterion":
            criteria.append(value)
    return criteria


def criterion_lock_gate(staged_case_pairs, commit_msg=None, err=sys.stderr):
    """staged_case_pairs: [(path, old_text_or_None, new_text)] for staged evals/cases/*.md.
    Blocks (1) when an existing case's criterion: line changed or was removed. Unlocked by a
    'Criterion-Change: <reason >=15 chars>' line in commit_msg, or, with no commit_msg (pre-commit runs
    before the message exists), by CRITERION_CHANGE=1; commit-msg (guard_diff.py) still requires the trailer."""
    allowed = os.environ.get("CRITERION_CHANGE") == "1" if commit_msg is None else any(
        sum(not c.isspace() for c in m[1]) >= 15
        for line in commit_msg.splitlines() if (m := CRITERION_JUSTIFIED.match(line))
    )
    blocked = 0
    for path, old, new in staged_case_pairs:
        after = criteria_of(new)
        if len(after) > 1:
            blocked += 1
            print(f"evals: BLOCKED: {path} has duplicate criterion: keys in frontmatter", file=err)
        elif old is not None and criteria_of(old) != after and not allowed:
            blocked += 1
            print(f"evals: BLOCKED: {path} modifies locked criterion: line. Author a new case ID instead, or if "
                  f"truly fixing a broken criterion, commit with CRITERION_CHANGE=1 AND a "
                  f"'Criterion-Change: <reason >=15 chars>' trailer in your commit message.", file=err)
    return 1 if blocked else 0


def sha12(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:12]


def gate(staged, rows, active, retired, err=sys.stderr, router_sha=None, kinds=None):
    """Legacy coverage diagnostic only. staged: [(path, sha12 of staged text)]. Returns the exit code (1 = some text lacks a completed result,
    or, when kinds is given, a negative guard regressed PASS -> FAIL). router_sha: sha12 of the router text the
    rows must also match for non-principles skills (None = any). kinds: {case_id: kind}."""
    rows = skill_rows(rows)
    skills = set(active.values())
    missing = 0
    for path, h in staged:
        m = re.fullmatch(r"own/([^/]+)/SKILL\.md", path)
        if not m:
            continue
        x = m.group(1)
        if router_sha is None:
            at_cur = lambda r: ((r.get("skill") == x and r.get("skill_sha") == h)
                                or (x == "principles" and r.get("router_sha") == h))
        elif x == "principles":
            at_cur = lambda r: r.get("router_sha") == h
        else:
            at_cur = lambda r: r.get("skill") == x and r.get("skill_sha") == h and r.get("router_sha") == router_sha
        hits = [(i, r) for i, r in enumerate(rows) if r.get("case") not in retired and at_cur(r)]
        done = [(i, r) for i, r in hits if completed(r)]
        if not done:
            missing += 1
            stale = router_sha is not None and x != "principles" and any(
                r.get("case") not in retired and completed(r) and r.get("skill") == x and r.get("skill_sha") == h
                for r in rows)
            if stale:
                why = f"stale router_sha (results only for an older router text); rerun: python3 evals/run.py {x}"
            elif hits:
                errs = ", ".join(sorted({r["case"] for _, r in hits}))
                why = f"only ERROR rows for this text ({errs}); rerun: python3 evals/run.py {x}"
            elif x not in skills and x != "principles":
                why = "the bank has no case for it yet (add one recorded before this edit)"
            else:
                why = f"no result for this text; run: python3 evals/run.py {x}"
            print(f"evals: BLOCKED: {path} is staged without a completed eval-bank result: {why}", file=err)
            continue
        latest_cur = {}
        for i, r in done:
            latest_cur[r["case"]] = (i, r)
        regressed = set()
        if kinds is not None:
            for cid, (cur_idx, cur_row) in latest_cur.items():
                if kinds.get(cid) != "negative" or cur_row.get("verdict") != "FAIL":
                    continue
                prior = next((r for r in reversed(rows[:cur_idx])
                              if r.get("case") == cid and completed(r) and not at_cur(r)), {})
                if prior.get("verdict") == "PASS" or cur_row.get("regression") is True:
                    regressed.add(cid)
                    print(f"evals: BLOCKED: {path}: {cid}: negative guard regressed PASS -> FAIL", file=err)
        if regressed:
            missing += 1
        warning_rows = done if kinds is None else latest_cur.values()
        fails = [r for _, r in warning_rows if r.get("verdict") == "FAIL" and r["case"] not in regressed]
        if fails:
            bad = ", ".join(sorted({f"{r['case']}=FAIL" for r in fails}))
            print(f"evals: warning: {path} ({len(warning_rows) - len(fails) - len(regressed)}/{len(warning_rows)} "
                  f"PASS for {h}; non-passing: {bad})", file=err)
    return 1 if missing else 0


def case_states(active, rows, skill_shas, router_sha):
    """-> {case_id: state}. rows in run order (latest last); skill_shas: {skill: sha12 of current text}."""
    out, rows = {}, skill_rows(rows)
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



def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def baseline_waves(plan):
    return {stem + suffix: wave for wave, stems in plan["pair_stems_by_primary_wave"].items()
            for stem in stems for suffix in plan["pair_suffixes"]}


def historical_baseline(path, raw):
    """Only this exact archive can be verified independently of the current bank."""
    return (path == "evals/baseline-7517cca.json" and hashlib.sha256(raw).hexdigest() ==
            "e6e7c64a110f191c1da7af3c509a378e9cd121896ca74074923928a389d655b2")


def validate_baseline_cases(plan, cases, digest):
    require(plan["active_cases_sha256"] == digest, "baseline drift")
    for cid in baseline_waves(plan):
        require(cid in cases, "missing baseline case: " + cid)


def fields(record, keys):
    require(isinstance(record, dict) and record.keys() == set(keys.split()), f"expected fields: {keys}")


def natural(n, minimum=1):
    require(type(n) is int and n >= minimum, "invalid count")
    return n


JUDGE_FUNDING = ("dots", "duet-free")
ACTOR_FUNDING = ("dots", "duet-free", "opencode-go")
OPENCODE_GO_MODELS = ("deepseek-v4.1-flash",)


def funding(route, *, role="judge"):
    import run
    require(role in ("actor", "judge"), "invalid funding role")
    fields(route, "funding witness model effort context_cap token_cap")
    allowed = ACTOR_FUNDING if role == "actor" else JUDGE_FUNDING
    require(route["funding"] in allowed, "subscription or unknown funding")
    for field in ("witness", "model", "effort"):
        require(isinstance(route[field], str) and route[field].strip(), f"missing {field}")
    model = route["model"]
    family = run.model_family(model)
    require(re.fullmatch(r"[\w.-]+", model) and family in dict(run.FAMILIES), "unknown model family")
    if route["funding"] == "opencode-go":
        require(model in OPENCODE_GO_MODELS, "unsupported opencode-go model")
    require(natural(route["token_cap"]) <= natural(route["context_cap"]), "invalid context cap")
    return family


def delivery(meta, files, trace):
    """Only correlated, successful file results count. A request is not a result."""
    import run
    require(isinstance(trace, list), "invalid trace")
    expected = {"own/principles/SKILL.md"}
    if meta["mode"] == "inline":
        expected.add(f"own/{meta['skill']}/SKILL.md")
    loaded, opened, ids, states = set(), set(), set(), set()
    for event in trace:
        fields(event, "id kind path result sha256")
        path, kind, status = event["path"], event["kind"], event["result"]
        require(isinstance(event["id"], str) and event["id"].strip() and event["id"] not in ids,
                "duplicate/missing trace ID")
        ids.add(event["id"])
        require(kind in ("inject", "read") and isinstance(path, str), "invalid trace event")
        if status != "ok":
            require(status in ("blocked", "unknown", "error") and event["sha256"] is None,
                    "invalid failed read")
            states.add("unknown" if status == "unknown" else "attempted")
        elif path not in files or run.sha(files[path]) != event["sha256"] or (kind == "inject" and path not in expected):
            states.add("wrong_arm")
        else:
            loaded.add(path)
            if kind == "inject":
                expected.remove(path)
            elif m := re.fullmatch(r"own/([^/]+)/SKILL\.md", path):
                opened.add(m[1])
    want = run._want(meta)
    positive = {s for s in want if not s.startswith("!") and s != "none"}
    if expected or positive and not positive.intersection(opened):
        states.add("unknown")
    over = len(opened) > run.effective_max_opens(meta, None)
    forbidden = sorted(s for s in opened if "none" in want or "!" + s in want)
    state = next((s for s in ("wrong_arm", "attempted", "unknown") if s in states), "delivered")
    return state, loaded, over, forbidden


def first_try(row, meta, files, actor, judge, expected_tree):
    """Retain and bill every retry; the assigned observation is always execution 1 / grade 1."""
    executions = row["executions"]
    require(isinstance(executions, list) and executions, "missing execution attempt")
    spend = {"actor": 0, "judge": 0}
    history = []
    for i, ex in enumerate(executions, 1):
        fields(ex, "execution_attempt tokens status trace grades tree_sha256")
        require(natural(ex["execution_attempt"]) == i, "execution attempts must be consecutive")
        require(natural(ex["tokens"], 0 if ex["status"] == "error" else 1) <= actor["token_cap"], "actor cap")
        spend["actor"] += ex["tokens"]
        state, loaded, over, forbidden = delivery(meta, files, ex["trace"])
        if ex["tree_sha256"] != expected_tree:
            state = "wrong_arm"
        grades = ex["grades"]
        require(isinstance(grades, list) and ex["status"] in ("ok", "error") and
                (ex["status"] == "ok") == bool(grades), "missing or unexpected grades")
        for j, grade in enumerate(grades, 1):
            fields(grade, "grading_attempt tokens primary reversed_prompt")
            require(natural(grade["grading_attempt"]) == j, "grading attempts must be consecutive")
            require(natural(grade["tokens"], 0 if grade["primary"] == "ERROR" else 1) <= judge["token_cap"], "judge cap")
            spend["judge"] += grade["tokens"]
            require(grade["primary"] in (*COMPLETED, "ERROR") and
                    grade["reversed_prompt"] in (*COMPLETED, "ERROR"), "invalid grade")
        history.append(dict(execution_attempt=i, status=ex["status"], tokens=ex["tokens"],
                            delivery=state, grades=grades))
        if i == 1:
            verdict = "ERROR"
            if grades:
                a, b = grades[0]["primary"], grades[0]["reversed_prompt"]
                if a in COMPLETED and b in COMPLETED:
                    verdict = a if a == b else "order_flip"
            first = dict(delivery=state, loaded=sorted(loaded), over_opened=over, outcome=verdict,
                         forbidden_opens=forbidden,
                         verdict="FAIL" if verdict == "PASS" and (over or forbidden) else verdict)
    return dict(**first, history=history, spend=spend)


def validate_native(bundle, cases, trees):
    """One externally attested bundle fixes both arms to one matched actor/judge regime."""
    import run
    fields(bundle, "schema actor judge replicates clause trees records")
    require(bundle["schema"] == "native-criterion-v1", "unsupported judge protocol")
    actor, judge = bundle["actor"], bundle["judge"]
    require(funding(actor, role="actor") != funding(judge, role="judge"), "same family")
    require(bundle["trees"] == {k: run.fingerprint(v) for k, v in trees.items()}, "tree mismatch")
    require(len(set(bundle["trees"].values())) == 2, "identical treatments")
    reps = natural(bundle["replicates"])
    records = bundle["records"]
    require(isinstance(records, list), "missing records")
    rows = {}
    for row in records:
        fields(row, "case case_sha256 arm replicate executions")
        cid, arm, rep = row["case"], row["arm"], natural(row["replicate"])
        key = cid, rep, arm
        require(cid in cases and rep <= reps and arm in trees, "unassigned record")
        require(key not in rows, "duplicate assignment")
        meta, digest = cases[cid]
        require(row["case_sha256"] == digest, f"case mismatch: {cid}")
        require(meta["mode"] in ("route", "inline"), "unknown mode")
        rows[key] = first_try(row, meta, trees[arm], actor, judge, bundle['trees'][arm])
    missing = len(cases) * reps * len(trees) - len(rows)
    require(not missing, f"missing {missing} assignments")
    return rows


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--admit" in argv:
        from run import native_cli
        return native_cli(argv, "--admit")
    if argv and argv != ["--status"] and not (len(argv) == 2 and argv[0] == "--msg-file"):
        raise SystemExit("expected --status, --msg-file FILE or --admit FILE (see evals/README.md)")
    if "--status" in argv:
        status()
        return 0
    commit_msg = None
    if "--msg-file" in argv:
        with open(argv[argv.index("--msg-file") + 1], encoding="utf-8", errors="replace") as fh:
            commit_msg = fh.read()
    show = lambda ref: subprocess.run(["git", "show", ref], capture_output=True)
    def git_fields(*args):
        raw = subprocess.check_output(["git", *args, "-z"])
        return os.fsdecode(raw[:-1]).split("\0") if raw else []

    changed = iter(git_fields("diff", "--cached", "--name-status", "--no-renames", "--diff-filter=AMDT"))
    changes = {p: st for st, p in zip(changed, changed)}
    names = [p for p, st in changes.items() if st != "D"]
    indexed_cases = {p: show(f":{p}").stdout.decode(errors="replace")
                     for p in git_fields("ls-files", "--cached") if re.fullmatch(r"evals/cases/[^/]+\.md", p)}
    staged_cases = [(p, indexed_cases[p]) for p in names if p in indexed_cases]
    case_pairs = []
    for p, st in changes.items():
        if re.fullmatch(r"evals/cases/[^/]+\.md", p):
            old = None if st == "A" else show(f"HEAD:{p}").stdout.decode(errors="replace")
            case_pairs.append((p, old, indexed_cases.get(p, "")))
    active, _, kinds = case_metadata(indexed_cases.values())
    rc1 = 0
    if any(re.fullmatch(r"own/[^/]+/(SKILL\.md|references/.*\.md)", p) for p in changes):
        from run import native_cli
        if "EVAL_RECEIPT" not in os.environ or "EVAL_TRUSTED_SHA256" not in os.environ:
            print("evals: BLOCKED: skill and reference edits require EVAL_RECEIPT and "
                  "EVAL_TRUSTED_SHA256 (see evals/README.md)", file=sys.stderr)
            rc1 = 1
        else:
            base = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
            rc1 = native_cli(["--admit", os.environ["EVAL_RECEIPT"], "--trusted-sha256",
                              os.environ["EVAL_TRUSTED_SHA256"], "--base", base], "--admit", staged=True)
    rc2 = paired_contrast_gate(staged_cases, active, kinds)
    rc3 = criterion_lock_gate(case_pairs, commit_msg=commit_msg)
    return 1 if (rc1 or rc2 or rc3) else 0

if __name__ == "__main__":
    sys.exit(main())
