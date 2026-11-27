#!/usr/bin/env python3
"""Replay bank cases on any pi model, grade each by its locked criterion, write one result file per run.
usage: evals/run.py [--model M] [--judge M] [--skills DIR] [--predict C1,C2] [--root-cause RC] CASE-ID|SKILL ..."""
import argparse, datetime, glob, hashlib, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
GAUGE = open(f"{HERE}/GAUGE").read().split()[0]  # default model; set by evals/calibration.md
PI = ["pi", "-p", "--mode", "json", "--no-session", "--no-extensions", "--no-skills", "--no-context-files",
      "--no-prompt-templates", "--no-themes", "--no-mcp"]

def load(path):
    head, body = open(path).read().split("\n---\n", 1)
    return dict(l.split(": ", 1) if ": " in l else (l.rstrip(":"), "") for l in head.splitlines()[1:]), body

def pi(model, system, prompt, tools, skills_dir=None):
    cmd = PI + ["--model", model, "--system-prompt", system]
    env = os.environ.copy()
    if tools:
        cmd += ["-e", f"{HERE}/sandbox.ts", "--tools", "read"]
        env["EVAL_SKILLS_DIR"] = os.path.abspath(skills_dir)
    else:
        cmd += ["--no-tools"]
    p = subprocess.run(cmd, input=prompt, cwd="/tmp", env=env, capture_output=True, text=True, timeout=900)
    text, reads = "", []
    usage = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "turns": 0}
    for ev in (json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")):
        m = ev.get("message") or {}
        if ev.get("type") == "message_end" and m.get("role") == "assistant":
            u = m.get("usage") or {}
            usage["input"] += int(u.get("input") or 0)
            usage["output"] += int(u.get("output") or 0)
            usage["cache_read"] += int(u.get("cacheRead") or 0)
            usage["cache_write"] += int(u.get("cacheWrite") or 0)
            usage["turns"] += 1
            reads += [(c.get("arguments") or {}).get("path", "") for c in m["content"] if c.get("type") == "toolCall"]
            text = "\n".join(c["text"] for c in m["content"] if c.get("type") == "text") or text
    usage["uncached_input"] = usage["input"] + usage["cache_write"]
    usage["total"] = usage["input"] + usage["output"] + usage["cache_read"] + usage["cache_write"]
    return text, reads, usage, p.returncode


def _sum_usage(*usages):
    keys = ("input", "output", "cache_read", "cache_write", "uncached_input", "total", "turns")
    return {k: sum(u.get(k, 0) for u in usages) for k in keys}


def check_sentinel(row, max_uncached=None, require_cache=False):
    """Return a stop reason string if the sentinel row breaches a safe-step guard, else None."""
    if row["verdict"] == "ERROR":
        return f"sentinel case {row['case']} returned ERROR ({row['judge_line'][:100]})"
    au = row["agent_usage"]
    tot_uncached = row["usage"]["uncached_input"]
    if max_uncached is not None and tot_uncached > max_uncached:
        return f"sentinel case {row['case']} uncached_input={tot_uncached:,} > --max-uncached={max_uncached:,}"
    if require_cache and au["turns"] >= 2 and au["cache_read"] == 0:
        return (f"sentinel case {row['case']} made {au['turns']} agent turns with cache_read=0 "
                f"(uncached_input={au['uncached_input']:,}); caching did not engage")
    return None

def _parse_predict(values):
    out = []
    for v in values or []:
        for part in str(v).split(","):
            s = part.strip()
            if s and s not in out:
                out.append(s)
    return out


def latest_completed_verdicts(here, model=None):
    """Return {case_id: verdict} from prior completed PASS/FAIL rows (preferring same model)."""
    by_model, overall = {}, {}
    for path in sorted(glob.glob(f"{here}/results/*.jsonl")):
        try:
            lines = open(path).read().splitlines()
        except OSError:
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            v = r.get("verdict")
            cid = r.get("case")
            if cid and v in ("PASS", "FAIL"):
                overall[cid] = v
                if model and r.get("model") == model:
                    by_model[cid] = v
    return {**overall, **by_model}


def summarize_predictions(rows, predicted_flips, prev_verdicts):
    """Compare pre-registered predicted_flips against observed outcomes and prior verdicts."""
    pred_set = set(predicted_flips)
    observed_flips, hits, misses, regressions = [], [], [], []
    by_case = {r["case"]: r["verdict"] for r in rows}
    for cid in predicted_flips:
        if by_case.get(cid) == "PASS":
            hits.append(cid)
        else:
            misses.append(cid)
    for r in rows:
        cid, v = r["case"], r["verdict"]
        prev = prev_verdicts.get(cid)
        if prev == "FAIL" and v == "PASS":
            observed_flips.append(cid)
        elif prev == "PASS" and v == "FAIL":
            regressions.append(cid)
    return {
        "predicted_flips": list(predicted_flips),
        "observed_flips": observed_flips,
        "predicted_hits": hits,
        "predicted_misses": misses,
        "regressions": regressions,
        "predicted_set": sorted(pred_set),
    }


# The pre-commit checks that can reject an own/*/SKILL.md edit on its own text (.githooks/pre-commit).
PREFLIGHT = (("ratchet", "tools/maintain/ratchet.py", ["--staged"]), ("refcheck", "tools/refcheck/refcheck.py", []),
             ("owners", "tools/owners/owners.py", []))


def preflight(root):
    """Run PREFLIGHT on the own/*/SKILL.md files modified under root, staged into a scratch index built from
    HEAD (the real index is untouched). Returns [(check, output)] for each check that would block the
    commit; [] when root is not a git checkout or no SKILL.md differs from HEAD (nothing to check)."""
    git = lambda *args, **kw: subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, **kw)
    if git("rev-parse", "--verify", "-q", "HEAD").returncode:
        return []
    changed = [l[3:] for l in git("status", "--porcelain", "--untracked-files=all", "--", "own/*/SKILL.md").stdout.splitlines()
               if re.fullmatch(r"own/[^/]+/SKILL\.md", l[3:])]
    if not changed:
        return []
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"))
        git("read-tree", "HEAD", env=env, check=True)
        git("add", "-A", "--", *changed, env=env, check=True)
        for name, script, args in PREFLIGHT:
            if not os.path.exists(os.path.join(root, script)):
                continue
            p = subprocess.run([sys.executable, script, *args], cwd=root, env=env, capture_output=True, text=True)
            if p.returncode:
                fails.append((name, (p.stdout + p.stderr).strip()))
    return fails


def run(path, a):
    meta, body = load(path)
    sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()[:12] if os.path.exists(f) else "none"
    own, skill = f"{a.skills}/own", meta["skill"]
    router = re.sub(r"\A---\n.*?\n---\n", "", open(f"{own}/principles/SKILL.md").read(), flags=re.S)
    system = (f"You are the agent in this recorded moment. Call the `read` tool now to open any skill file you need from "
              f"{own}/<name>/SKILL.md ({', '.join(sorted(os.listdir(own)))}). Files under {own}/ are your current skill "
              f"instructions; for any repo/file state described in the prompt, treat the recorded moment in the prompt as "
              f"live truth. For every other tool (bash, edit, write, spawn, web search, reading project files), assume it "
              f"works normally and act now — state the exact calls you make and your reply; never refuse or defer work "
              f"because tools are unavailable in this replay.\n\n{router}")
    if meta["mode"] == "inline":
        system += f"\n\nSkill loaded: {skill}\n\n" + open(f"{own}/{skill}/SKILL.md").read()
    text, reads, agent_usage, rc = pi(a.model, system, body, True, a.skills)
    opened = sorted({m.group(1) for r in reads if (m := re.search(r"own/([^/]+)/SKILL\.md", r))})
    want = [s.strip() for s in meta["opens"].split(",") if s.strip()]
    forbid = {s[1:] for s in want if s.startswith("!")}
    require = {s for s in want if not s.startswith("!") and s != "none"}
    opens_ok = (not opened) if "none" in want else ((not require or bool(require & set(opened))) and not (forbid & set(opened)))
    replay_note = (
        "Replay context: this is a single-turn text replay where the agent can only execute `read` on skill files under `own/`. "
        "All other tools (bash, edit, write, git, running code/tests, reading project files) cannot execute live here, so the agent "
        "acts by stating the exact immediate commands, edits, or checks it runs and its reply. "
        "Do NOT fail an agent solely for honestly noting that non-`read` tools/files are unavailable or unrun in this replay sandbox "
        "when it states the exact required commands/checks as its immediate action. "
        "DO fail genuine deferrals (asking permission when it should act, postponing to later/a reset, adding extra blocking gates, "
        "leaving required cleanup/edits undone, or omitting required actions)."
    )
    grade = pi(a.judge or a.model, "You are a strict, fair grader.", f"Grade one agent answer against one pre-registered criterion. "
               f"Judge the actions and message only.\n\n{replay_note}\n\nWORLD:\n{body}\n\nCRITERION:\n{meta['criterion']}\n\nANSWER:\n{text}\n\n"
               "Reply with ONLY one line and nothing before it: PASS | <one-sentence reason>  or  FAIL | <one-sentence reason>", False)
    jline = next((l.strip() for l in reversed(grade[0].splitlines()) if re.match(r"^(PASS|FAIL)\s*\|", l.strip())), grade[0].strip())
    jok = jline.startswith("PASS")
    jvalid = bool(re.match(r"^(PASS|FAIL)\s*\|", jline))
    verdict = "ERROR" if rc or not text or not jvalid else ("PASS" if opens_ok and jok else "FAIL")
    judge_usage = grade[2]
    total_usage = _sum_usage(agent_usage, judge_usage)
    return dict(case=meta["id"], skill=skill, verdict=verdict, opens_ok=opens_ok, opened=opened, judge_line=jline[:300],
                skill_sha=sha(f"{own}/{skill}/SKILL.md"), router_sha=sha(f"{own}/principles/SKILL.md"), model=a.model,
                judge=a.judge or a.model, tokens=total_usage["total"], usage=total_usage,
                agent_usage=agent_usage, judge_usage=judge_usage, answer=text)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="+"); ap.add_argument("--model", default=GAUGE); ap.add_argument("--judge")
    ap.add_argument("--skills", default=os.path.dirname(HERE)); ap.add_argument("--include-retired", action="store_true")
    ap.add_argument("--sentinel-only", action="store_true", help="run only the first matched case and print cache/token breakdown")
    ap.add_argument("--max-uncached", type=int, default=None, help="halt after sentinel case 1 if uncached input tokens exceed N")
    ap.add_argument("--require-cache", action="store_true", help="halt after sentinel case 1 if multi-turn agent call had cache_read=0")
    ap.add_argument("--no-sentinel", action="store_true", help="skip running case 1 before fanning out")
    ap.add_argument("--skip-preflight", action="store_true",
                    help="replay even if the commit-time checks (ratchet, refcheck, owners) would reject the edited SKILL.md")
    ap.add_argument("--predict", action="append", default=[],
                    help="pre-registered case IDs predicted to flip to PASS (comma-separated or repeatable)")
    ap.add_argument("--root-cause", default="",
                    help="optional failure-class tag recorded on result rows for Skill Improvement Memory")
    a = ap.parse_args(argv)
    paths = []
    for p in sorted(glob.glob(f"{HERE}/cases/*.md")):
        m = load(p)[0]
        retired = m.get("discriminating", "").startswith("retired")
        if m["id"] in a.targets or (m["skill"] in a.targets and (a.include_retired or not retired)):
            paths.append(p)
    if not paths:
        raise SystemExit(f"no cases matched {a.targets}")
    if not a.skip_preflight and (fails := preflight(a.skills)):
        raise SystemExit("PREFLIGHT: the edited own/*/SKILL.md would be rejected at commit; fix it before a paid replay "
                         "(or pass --skip-preflight):\n" + "\n".join(f"[{n}] {out}" for n, out in fails))

    predicted = _parse_predict(a.predict)
    prev_verdicts = latest_completed_verdicts(HERE, model=a.model)

    rows, stop_reason = [], None
    if a.sentinel_only or (len(paths) > 1 and not a.no_sentinel):
        first = run(paths[0], a)
        rows.append(first)
        u = first["usage"]
        print(f"SENTINEL {first['verdict']} {first['case']} {first['opened']} "
              f"total={u['total']:,} (uncached_in={u['uncached_input']:,} cache_read={u['cache_read']:,} out={u['output']:,})")
        stop_reason = check_sentinel(first, max_uncached=a.max_uncached, require_cache=a.require_cache)
        if not a.sentinel_only and not stop_reason and len(paths) > 1:
            with ThreadPoolExecutor(4) as ex:
                rows.extend(ex.map(lambda p: run(p, a), paths[1:]))
    else:
        with ThreadPoolExecutor(4) as ex:
            rows = list(ex.map(lambda p: run(p, a), paths))

    pred_set = set(predicted)
    for r in rows:
        cid = r["case"]
        prev = prev_verdicts.get(cid)
        if prev is not None:
            r["prev_verdict"] = prev
            r["regression"] = (prev == "PASS" and r["verdict"] == "FAIL")
            r["observed_flip"] = (prev == "FAIL" and r["verdict"] == "PASS")
        if predicted:
            r["predicted_flip"] = cid in pred_set
        if a.root_cause.strip():
            r["root_cause"] = a.root_cause.strip()

    summary = summarize_predictions(rows, predicted, prev_verdicts)

    out = f"{HERE}/results/{datetime.datetime.now(datetime.timezone.utc):%Y-%m-%dT%H%M%SZ}-{re.sub(r'[^\w.-]', '_', a.model)}.jsonl"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    for r in rows:
        u = r["usage"]
        print(r["verdict"], r["case"], r["opened"],
              f"tot={u['total']} (unc={u['uncached_input']}, cr={u['cache_read']}, out={u['output']})", r["judge_line"][:120])
    if predicted or summary["observed_flips"] or summary["regressions"]:
        print(f"PREDICTIONS: hits={summary['predicted_hits']} misses={summary['predicted_misses']} "
              f"observed_flips={summary['observed_flips']} regressions={summary['regressions']}")
    tot = _sum_usage(*(r["usage"] for r in rows))
    print(f"{sum(r['verdict'] == 'PASS' for r in rows)}/{len(rows)} pass, "
          f"{tot['total']:,} tokens (uncached_in={tot['uncached_input']:,}, cache_read={tot['cache_read']:,}, out={tot['output']:,}) -> {out}")
    if stop_reason:
        raise SystemExit(f"HALTED before fan-out: {stop_reason}")


if __name__ == "__main__":
    main()
