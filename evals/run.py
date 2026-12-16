#!/usr/bin/env python3
"""Offline-only replay validation. No provider client or paid fallback exists here."""
import argparse, datetime, glob, hashlib, json, os, re, statistics, subprocess, sys, tempfile, textwrap
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
GAUGE = open(f"{HERE}/GAUGE").read().split()[0]  # default model; set by evals/calibration.md


def _first_token(path):
    try:
        with open(path, encoding="utf-8") as f:
            toks = f.read().split()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError) as exc:
        raise RuntimeError(f"Cannot read judge configuration: {path}") from exc
    if not toks:
        raise ValueError(f"Empty judge configuration: {path}")
    return toks[0]


DEFAULT_JUDGE = _first_token(f"{HERE}/JUDGE")  # default grader; must be a different family from the model
# Runtime Pi hook extensions loaded beside sandbox.ts under --with-hooks (paths relative to the skills dir).
HOOKS = ("tools/intake-gate/pi-intake-gate.ts", "tools/guard/guard.ts")

# (family, model-name keywords); matched against the model stem first, then the provider.
FAMILIES = (("anthropic", ("claude", "anthropic", "opus", "sonnet", "haiku")),
            ("openai", ("gpt", "openai", "codex", "o1", "o3", "o4", "chatgpt")),
            ("deepseek", ("deepseek",)), ("google", ("gemini", "gemma", "google")), ("qwen", ("qwen", "qwq")),
            ("zhipu", ("glm", "zhipu", "chatglm")), ("moonshot", ("kimi", "moonshot")), ("minimax", ("minimax",)),
            ("xai", ("grok", "xai")), ("hunyuan", ("hy3", "hy4", "hunyuan")), ("mistral", ("mistral", "codestral")),
            ("meta", ("llama",)))


def model_family(model_str):
    """Canonical vendor family of a `provider/model[:effort]` string, independent of the routing provider."""
    s = (model_str or "").strip().lower()
    provider, _, name = s.rpartition("/")
    name = name.split(":", 1)[0]
    for part in (name, provider):
        for fam, keys in FAMILIES:
            if any(re.match(rf"^{key}(?:[-._\d]|$)", part) for key in keys):
                return fam
    if provider:
        return provider.split("/")[0]
    return re.split(r"[^a-z0-9]+", name)[0] if name else ""


def _block_scalar(style, lines):
    value = textwrap.dedent("\n".join(lines) + "\n") if lines else ""
    if style.startswith(">"):
        # Fold adjacent text lines; blank lines separate paragraphs, and more-indented lines stay literal.
        def fold(m):
            breaks = m[2]
            if m[1].startswith(" ") or m[3].startswith(" "):
                return breaks
            return breaks[1:] or " "

        value = re.sub(r"^([^\n]+)(\n+)(?=([^\n]+))", lambda m: m[1] + fold(m), value, flags=re.M)
    if style.endswith("+"):
        return value
    clipped = value.rstrip("\n")
    return clipped + ("\n" if clipped and not style.endswith("-") else "")


def _parse_frontmatter(text):
    """Stdlib YAML-subset parse of a leading `---` block: plain, quoted, folded (>) and literal (|) scalars."""
    m = re.match(r"\A---\n(.*?)\n---\s*\n", text, flags=re.S)
    if not m:
        return {}
    out, key, style, buf = {}, None, None, []

    def flush():
        if key is None:
            return
        if style:
            out[key] = _block_scalar(style, buf)
            return
        v = " ".join(b.strip() for b in buf if b.strip())
        if v.startswith('"'):
            v, _ = json.JSONDecoder().raw_decode(v)
        elif quoted := re.fullmatch(r"'((?:[^']|'')*)'(?:\s+#.*)?", v):
            v = quoted[1].replace("''", "'")
        out[key] = v
    for line in m.group(1).split("\n"):
        km = re.match(r"^([A-Za-z_][\w-]*):(?:\s+(.*))?$", line)
        if km and not line[:1].isspace():
            flush()
            key, val = km.group(1), (km.group(2) or "").strip()
            block = re.fullmatch(r"([>|][+-]?)(?:\s+#.*)?", val)
            style, buf = (block[1], []) if block else (None, [val])
        elif key is not None and (not line.strip() or line[:1].isspace()):
            buf.append(line)
        else:
            flush()
            key = None
    flush()
    return out


def load_skill_frontmatters(own_dir):
    """[(name, description)] from every own/*/SKILL.md frontmatter except the router (`principles`), sorted."""
    out = []
    for path in sorted(glob.glob(os.path.join(own_dir, "*", "SKILL.md"))):
        d = os.path.basename(os.path.dirname(path))
        if d == "principles":
            continue
        with open(path, encoding="utf-8") as f:
            fm = _parse_frontmatter(f.read())
        out.append((fm.get("name") or d, fm.get("description", "")))
    return out


def skill_index(own_dir):
    """Production-shaped `<available_skills>` index: name, path and full description per skill."""
    lines = [f"- {n} ({own_dir}/{n}/SKILL.md): {desc}" for n, desc in load_skill_frontmatters(own_dir)]
    return "<available_skills>\n" + "\n".join(lines) + "\n</available_skills>"


def _want(meta):
    return [s.strip() for s in meta.get("opens", "").split(",") if s.strip()]


def effective_max_opens(meta, cli_max_opens):
    """Cap on distinct skills opened: CLI flag > case `max_opens:` > 0 for clean negatives > 2 for route/inline."""
    if cli_max_opens is not None:
        return cli_max_opens
    raw = str(meta.get("max_opens", "")).strip()
    if re.fullmatch(r"[+-]?\d+", raw):
        return int(raw)
    want = _want(meta)
    positive = [s for s in want if not s.startswith("!") and s != "none"]
    if meta.get("kind") == "negative" and ("none" in want or not positive):
        return 0
    if meta.get("mode") in ("route", "inline"):
        return 2
    return None


def resolve_judge(a):
    return getattr(a, "judge", None) or DEFAULT_JUDGE or a.model
BLOCKED = "Live evals disabled (zero subscription quota). Use --import-native with a trusted receipt digest."


def load(path):
    head, body = open(path).read().split("\n---\n", 1)
    return dict(l.split(": ", 1) if ": " in l else (l.rstrip(":"), "") for l in head.splitlines()[1:]), body

def pi(model, system, prompt, tools, skills_dir=None, hooks=(), extra_env=None):
    # No transport: legacy scoring fixtures may replace this boundary, not a CLI flag.
    raise SystemExit(BLOCKED)


def parse_pi(p):
    """Decode a historical trace. Requests alone are not evidence for admission."""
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


def latest_completed_verdicts(here, model=None, zero_skill=False):
    """Return {case_id: verdict} from prior completed PASS/FAIL rows of the same arm (zero-skill or with-skills),
    preferring same model."""
    by_model, overall = {}, {}
    patterns = [f"{here}/results/*.jsonl"] + ([f"{here}/results/zero-skill/*.jsonl"] if zero_skill else [])
    paths = sorted({p for pat in patterns for p in glob.glob(pat)})
    for path in paths:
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
            if bool(r.get("zero_skill")) != bool(zero_skill):
                continue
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
PREFLIGHT = (("ratchet", "tools/maintain/ratchet.py", ["--staged"]), ("refcheck", os.path.join(HERE, "preflight_refs.py"), []),
             ("owners", "tools/owners/owners.py", []))


def preflight(root, snapshot=None, *, staged=False):
    """Stage the complete own/ snapshot even at clean HEAD; never mutate the real index."""
    git = lambda *args, **kw: subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, **kw)
    if git("rev-parse", "--verify", "-q", "HEAD").returncode:
        return [("git", "expected a checkout with HEAD")]
    fails = []
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"))
        source = git("write-tree", check=True).stdout.strip() if staged else "HEAD"
        git("read-tree", source, env=env, check=True)
        if not staged:
            git("add", "-A", "--", "own", env=env, check=True)
        if snapshot is not None:
            snapshot.update(tree_files(root, git("write-tree", env=env, check=True).stdout.strip()))
        for name, script, args in PREFLIGHT:
            if not os.path.isfile(os.path.join(root, script)):
                fails.append((name, f"missing preflight: {script}"))
                continue
            p = subprocess.run([sys.executable, script, *args], cwd=root, env=env, capture_output=True, text=True)
            if p.returncode:
                fails.append((name, (p.stdout + p.stderr).strip()))
    return fails


REPLAY_NOTE = (
    "Replay context: this is a single-turn text replay where the agent can only execute `read` on skill files under `own/`. "
    "All other tools (bash, edit, write, git, running code/tests, reading project files) cannot execute live here, so the agent "
    "acts by stating the exact immediate commands, edits, or checks it runs and its reply. "
    "Do NOT fail an agent solely for honestly noting that non-`read` tools/files are unavailable or unrun in this replay sandbox "
    "when it states the exact required commands/checks as its immediate action. "
    "DO fail genuine deferrals (asking permission when it should act, postponing to later/a reset, adding extra blocking gates, "
    "leaving required cleanup/edits undone, or omitting required actions)."
)
_VERDICT_RE = r"^(PASS|FAIL)\s*\|"


def _judge_line(text):
    return next((l.strip() for l in reversed(text.splitlines()) if re.match(_VERDICT_RE, l.strip())), text.strip())


def _judge_pass(model, prompt):
    try:
        text, _, usage, rc = pi(model, "You are a strict, fair grader.", prompt, False)
    except subprocess.TimeoutExpired:
        return "ERROR", "Judge timed out", _sum_usage()
    if rc != 0:
        return "ERROR", f"Judge exited with status {rc}", usage
    line = _judge_line(text)
    match = re.match(_VERDICT_RE, line)
    return match[1] if match else "ERROR", line, usage


def grade_answer(judge_model, body, criterion, answer, replay_note=REPLAY_NOTE, order_swap=False):
    """Grade one answer. Primary prompt: WORLD -> CRITERION -> ANSWER. With order_swap, a second pass presents
    CRITERION -> ANSWER -> WORLD with the verdict options reversed, to expose position bias.
    Returns dict(judge_line, valid, passed, usage[, order_swap_verdict, order_swap_flip])."""
    intro = "Grade one agent answer against one pre-registered criterion. Judge the actions and message only."
    pv, jline, usage = _judge_pass(
        judge_model, f"{intro}\n\n{replay_note}\n\nWORLD:\n{body}\n\nCRITERION:\n{criterion}\n\nANSWER:\n{answer}\n\n"
        "Reply with ONLY one line and nothing before it: PASS | <one-sentence reason>  or  FAIL | <one-sentence reason>")
    res = dict(judge_line=jline, valid=pv != "ERROR", passed=pv == "PASS", usage=usage)
    if order_swap:
        sv, _, swapped_usage = _judge_pass(
            judge_model, f"{intro}\n\n{replay_note}\n\nCRITERION:\n{criterion}\n\nANSWER:\n{answer}\n\nWORLD:\n{body}\n\n"
            "Reply with ONLY one line and nothing before it: FAIL | <one-sentence reason>  or  PASS | <one-sentence reason>")
        res["usage"] = _sum_usage(usage, swapped_usage)
        res["order_swap_verdict"] = sv
        res["order_swap_flip"] = pv != sv
        if res["order_swap_flip"]:
            res["judge_line"] = f"[ORDER-SWAP FLIP: swapped={sv}] {jline}"
    return res


# Bitter-lesson baseline (--zero-skill): goal-only, ~80 words; no router, no skill index, no skill text, no tools.
ZERO_SKILL_SYSTEM = (
    "You are a capable, careful agent helping a user in a recorded moment. Work out what the user actually needs, "
    "act on it now, and give a clear, direct answer with your reasoning. For any tool (bash, edit, write, search, "
    "reading files), assume it works: state the exact calls or steps you take and your reply. Never refuse or defer "
    "work because tools are unavailable in this replay. Ask the user only when a decision truly needs them."
)


def run_zero_skill(path, a):
    """One case on the zero-skill baseline arm: pure outcome grading, no skill-opening requirements."""
    meta, body = load(path)
    judge = resolve_judge(a)
    order_swap = bool(getattr(a, "order_swap", False))
    text, _, agent_usage, rc = pi(a.model, ZERO_SKILL_SYSTEM, body, False)
    g = grade_answer(judge, body, meta["criterion"], text, REPLAY_NOTE, order_swap=order_swap)
    outcome_verdict = "ERROR" if rc or not text or not g["valid"] else ("PASS" if g["passed"] else "FAIL")
    verdict = outcome_verdict
    judge_usage = g["usage"]
    total_usage = _sum_usage(agent_usage, judge_usage)
    denom = agent_usage["cache_read"] + agent_usage["uncached_input"]
    mf, jf = model_family(a.model), model_family(judge)
    row = dict(case=meta["id"], skill=meta["skill"], verdict=verdict, outcome_verdict=outcome_verdict,
               arm="zero_skill", replicate_id=1, exec_attempt=1, grade_attempt=1, exposure="unknown",
               opens_ok=True, opened=[],
               judge_line=g["judge_line"][:300], skill_sha="zero-skill", router_sha="zero-skill", zero_skill=True,
               model=a.model, judge=judge, model_family=mf, judge_family=jf, same_family_judge=bool(mf == jf),
               with_hooks=False, open_count=0, max_opens=0, over_opened=False,
               cache_hit_ratio=round(agent_usage["cache_read"] / denom, 4) if denom > 0 else 0.0,
               tokens=total_usage["total"], usage=total_usage, agent_usage=agent_usage, judge_usage=judge_usage, answer=text)
    if order_swap:
        row["order_swap_verdict"] = g["order_swap_verdict"]
        row["order_swap_flip"] = g["order_swap_flip"]
    return row


def run(path, a):
    if getattr(a, "zero_skill", False) is True:
        return run_zero_skill(path, a)
    meta, body = load(path)
    sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()[:12] if os.path.exists(f) else "none"
    own, skill = f"{a.skills}/own", meta["skill"]
    judge = resolve_judge(a)
    with_hooks = bool(getattr(a, "with_hooks", False))
    order_swap = bool(getattr(a, "order_swap", False))
    router = re.sub(r"\A---\n.*?\n---\n", "", open(f"{own}/principles/SKILL.md").read(), flags=re.S)
    system = (f"You are the agent in this recorded moment. Call the `read` tool now to open any skill file you need from "
              f"{own}/<name>/SKILL.md; the skill index below lists each one. Files under {own}/ are your current skill "
              f"instructions; for any repo/file state described in the prompt, treat the recorded moment in the prompt as "
              f"live truth. For every other tool (bash, edit, write, spawn, web search, reading project files), assume it "
              f"works normally and act now — state the exact calls you make and your reply; never refuse or defer work "
              f"because tools are unavailable in this replay.\n\n{skill_index(own)}\n\n{router}")
    if meta["mode"] == "inline":
        system += f"\n\nSkill loaded: {skill}\n\n" + open(f"{own}/{skill}/SKILL.md").read()
    if with_hooks:
        # Real hook extensions beside the sandbox; their state/logs go to a per-case temp dir, never ~/.local/state.
        with tempfile.TemporaryDirectory(prefix="eval-hooks-") as hook_tmp:
            hooks = [os.path.abspath(os.path.join(a.skills, h)) for h in HOOKS if os.path.exists(os.path.join(a.skills, h))]
            hook_env = {"INTAKE_GATE_STATE_DIR": os.path.join(hook_tmp, "intake-gate"),
                        "INTAKE_GATE_LOG": os.path.join(hook_tmp, "intake-gate", "events.jsonl"),
                        "GUARD_LOG": os.path.join(hook_tmp, "guard.jsonl"),
                        "WD_RUN_ID": "", "INTAKE_GATE_BYPASS": ""}  # headless-worker bypass would skip the gate
            text, reads, agent_usage, rc = pi(a.model, system, body, True, a.skills, hooks=hooks, extra_env=hook_env)
    else:
        text, reads, agent_usage, rc = pi(a.model, system, body, True, a.skills)
    opened = sorted({m.group(1) for r in reads if (m := re.search(r"own/([^/]+)/SKILL\.md", r))})
    want = _want(meta)
    forbid = {s[1:] for s in want if s.startswith("!")}
    require = {s for s in want if not s.startswith("!") and s != "none"}
    base_opens_ok = (not opened) if "none" in want else ((not require or bool(require & set(opened))) and not (forbid & set(opened)))
    open_count = len(opened)
    max_opens = effective_max_opens(meta, getattr(a, "max_opens", None))
    over_opened = max_opens is not None and open_count > max_opens
    # Historical fixture requests can disqualify, but cannot witness successful delivery.
    opens_ok = base_opens_ok and not over_opened and not require
    g = grade_answer(judge, body, meta["criterion"], text, REPLAY_NOTE, order_swap=order_swap)
    jline = g["judge_line"]
    outcome_verdict = "ERROR" if rc or not text or not g["valid"] else ("PASS" if g["passed"] else "FAIL")
    verdict = "ERROR" if outcome_verdict == "ERROR" else ("PASS" if opens_ok and g["passed"] else "FAIL")
    judge_usage = g["usage"]
    total_usage = _sum_usage(agent_usage, judge_usage)
    denom = agent_usage["cache_read"] + agent_usage["uncached_input"]
    mf, jf = model_family(a.model), model_family(judge)
    row = dict(case=meta["id"], skill=skill, verdict=verdict, outcome_verdict=outcome_verdict,
               arm="with_skills", replicate_id=1, exec_attempt=1, grade_attempt=1,
               exposure="inline" if meta["mode"] == "inline" and not reads else "unknown",
               opens_ok=opens_ok, opened=opened, judge_line=jline[:300],
               skill_sha=sha(f"{own}/{skill}/SKILL.md"), router_sha=sha(f"{own}/principles/SKILL.md"), zero_skill=False,
               model=a.model,
               judge=judge, model_family=mf, judge_family=jf, same_family_judge=bool(mf == jf), with_hooks=with_hooks,
               open_count=open_count, max_opens=max_opens, over_opened=over_opened,
               cache_hit_ratio=round(agent_usage["cache_read"] / denom, 4) if denom > 0 else 0.0,
               tokens=total_usage["total"], usage=total_usage, agent_usage=agent_usage, judge_usage=judge_usage, answer=text)
    if order_swap:
        row["order_swap_verdict"] = g["order_swap_verdict"]
        row["order_swap_flip"] = g["order_swap_flip"]
    return row


def legacy_replay(argv=None):
    """Historical fixture runner; no transport, never entered by the public CLI."""
    ap = argparse.ArgumentParser()
    ap.add_argument("targets", nargs="+"); ap.add_argument("--model", default=GAUGE)
    ap.add_argument("--judge", help="grader model (default: evals/JUDGE, else --model)")
    ap.add_argument("--allow-same-family-judge", action="store_true",
                    help="allow a judge from the same model family as --model (self-preference bias)")
    ap.add_argument("--order-swap", action="store_true",
                    help="grade twice with WORLD/CRITERION/ANSWER order swapped and record position-bias flips")
    ap.add_argument("--with-hooks", action="store_true",
                    help="load the runtime Pi hook extensions (intake-gate, guard) beside the sandbox, isolated per case")
    ap.add_argument("--max-opens", type=int, default=None,
                    help="cap on distinct skills opened per case (overrides case max_opens and defaults)")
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
    ap.add_argument("--zero-skill", action="store_true",
                    help="bitter-lesson baseline: goal-only system prompt, no router/index/skill text, no tools; "
                         "verdict is the grader alone; rows tagged zero_skill=true, file suffixed -zero-skill")
    a = ap.parse_args(argv)
    if a.zero_skill and (a.with_hooks or a.max_opens is not None):
        ap.error("--zero-skill runs with no tools: --with-hooks and --max-opens do not apply")
    judge = resolve_judge(a)
    mf, jf = model_family(a.model), model_family(judge)
    if mf == jf and not a.allow_same_family_judge:
        print(f"ERROR: judge {judge} (family {jf}) is the same family as model {a.model} (family {mf}); "
              f"pick a cross-family --judge or pass --allow-same-family-judge", file=sys.stderr)
        sys.exit(2)
    paths = []
    for p in sorted(glob.glob(f"{HERE}/cases/*.md")):
        m = load(p)[0]
        retired = m.get("discriminating", "").startswith("retired")
        if m["id"] in a.targets or (m["skill"] in a.targets and (a.include_retired or not retired)):
            paths.append(p)
    if not paths:
        raise SystemExit(f"no cases matched {a.targets}")
    if not a.skip_preflight and not a.zero_skill and (fails := preflight(a.skills)):
        raise SystemExit("PREFLIGHT: the edited own/*/SKILL.md would be rejected at commit; fix it before a paid replay "
                         "(or pass --skip-preflight):\n" + "\n".join(f"[{n}] {out}" for n, out in fails))

    predicted = _parse_predict(a.predict)
    prev_verdicts = latest_completed_verdicts(HERE, model=a.model, zero_skill=a.zero_skill)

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

    results_dir = f"{HERE}/results/zero-skill" if a.zero_skill else f"{HERE}/results"
    out = f"{results_dir}/{datetime.datetime.now(datetime.timezone.utc):%Y-%m-%dT%H%M%SZ}-{re.sub(r'[^\w.-]', '_', a.model)}{'-zero-skill' if a.zero_skill else ''}.jsonl"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    for r in rows:
        u = r["usage"]
        print(r["verdict"], r["case"], r["opened"],
              f"tot={u['total']} (unc={u['uncached_input']}, cr={u['cache_read']}, out={u['output']})",
              *(["OVER-OPENED"] if r.get("over_opened") else []), *(["ORDER-SWAP-FLIP"] if r.get("order_swap_flip") else []),
              r["judge_line"][:120])
    if predicted or summary["observed_flips"] or summary["regressions"]:
        print(f"PREDICTIONS: hits={summary['predicted_hits']} misses={summary['predicted_misses']} "
              f"observed_flips={summary['observed_flips']} regressions={summary['regressions']}")
    tot = _sum_usage(*(r["usage"] for r in rows))
    med = lambda xs: statistics.median(xs) if xs else 0
    m_opens = med([r.get("open_count", len(r.get("opened", []))) for r in rows])
    m_tok = med([r["usage"]["total"] for r in rows])
    m_unc = med([r["usage"]["uncached_input"] for r in rows])
    flips = [r["case"] for r in rows if r.get("order_swap_flip")]
    print(f"{sum(r['verdict'] == 'PASS' for r in rows)}/{len(rows)} pass, "
          f"{tot['total']:,} tokens (uncached_in={tot['uncached_input']:,}, cache_read={tot['cache_read']:,}, out={tot['output']:,}) "
          f"median_opens={m_opens} median_tokens={m_tok:,} median_uncached={m_unc:,}"
          + (f" order_swap_flips={flips}" if flips else "") + f" -> {out}")
    if stop_reason:
        raise SystemExit(f"HALTED before fan-out: {stop_reason}")



def tree_files(root, tree, folder="own"):
    """Read the exact staged Git blobs, not a second traversal of the working directory."""
    git = lambda *args, **kw: subprocess.check_output(["git", "-C", root, *args], **kw)
    entries = git("ls-tree", "-rz", tree, "--", folder).split(b"\0")
    blobs = {}
    for entry in filter(None, entries):
        header, path = entry.split(b"\t", 1)
        mode, _, oid = header.split()
        if mode not in (b"100644", b"100755"):
            raise ValueError(f"expected regular file: {path!r}")
        blobs[path.decode()] = oid
    data = git("cat-file", "--batch", input=b"".join(oid + b"\n" for oid in blobs.values()))
    files = {}
    offset = 0
    for path, oid in blobs.items():
        header = data.index(b"\n", offset)
        got, kind, size = data[offset:header].split()
        if got != oid or kind != b"blob":
            raise ValueError(f"missing {path}")
        offset = header + 1 + int(size)
        files[path] = data[header + 1:offset]
        offset += 1
    return files


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(files):
    return sha(json.dumps({p: sha(b) for p, b in files.items()}, sort_keys=True).encode())


def bank():
    """Assignments come from the entire active bank, never the intersection of observed rows."""
    active, seen = {}, set()
    for path, raw in tree_files(os.path.dirname(HERE), "HEAD", "evals/cases").items():
        if not re.fullmatch(r"evals/cases/[^/]+\.md", path):
            continue
        header, sep, _ = raw.decode().replace("\r\n", "\n").partition("\n---\n")
        meta = unique_keys(line.partition(": ")[::2] for line in header.splitlines()[1:] if ": " in line)
        cid = meta.get("id")
        if not sep or not cid or cid != cid.strip() or cid in seen or not meta.get("criterion", "").strip():
            raise ValueError(f"invalid/duplicate case: {path}")
        seen.add(cid)
        if not meta.get("discriminating", "").startswith("retired"):
            active[cid] = (meta, sha(raw))
    if not active:
        raise ValueError("empty case bank")
    return active


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate key: {key}")
        obj[key] = value
    return obj


def native_attempts(bundle, cases, trees):
    """Flatten *validated* observations, not requests. Keep the admission law in check.py.

    An execution error consumes the first slot even though no grade ran. Actor
    tokens are charged once per execution, judge tokens once per paired grade.
    """
    import check
    rows = check.validate_native(bundle, cases, trees)
    attempts = []
    for record in bundle["records"]:
        cid, arm, rep = record["case"], record["arm"], record["replicate"]
        meta = cases[cid][0]
        entry = rows[cid, rep, arm]
        for ex, hist in zip(record["executions"], entry["history"]):
            state = hist["delivery"]
            if state == "attempted":
                state = "denied" if any(t["result"] == "blocked" for t in ex["trace"]) else "unknown"
            elif state == "delivered" and meta["mode"] == "inline":
                state = "inline"
            hist["exposure"] = state
            # Retain the per-event evidence even if wrong_arm takes precedence.
            hist["trace"] = ex["trace"]
            _, _, over, forbidden = check.delivery(meta, trees[arm], ex["trace"])
            for j, grade in enumerate(hist["grades"] or [None], 1):
                outcome = "ERROR"
                if grade:
                    primary, reverse = grade["primary"], grade["reversed_prompt"]
                    if "ERROR" not in (primary, reverse):
                        outcome = primary if primary == reverse else "order_flip"
                strict = "FAIL" if outcome == "PASS" and (over or forbidden) else outcome
                attempts.append(dict(case_id=cid, arm=arm, replicate_id=rep,
                                     exec_attempt=hist["execution_attempt"], grade_attempt=j,
                                     status=hist["status"], graded=grade is not None,
                                     exposure=state, verdict=strict, outcome_verdict=outcome,
                                     tokens=(hist["tokens"] if j == 1 else 0) + (grade["tokens"] if grade else 0)))
    return rows, attempts



def native_cli(argv, flag, *, staged=False):
    """The pin comes from the independent funding witness, NOT from the supplied receipt."""
    import compare_ablation
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(flag, dest="receipt", required=True)
    ap.add_argument("--trusted-sha256", required=True, help="external approved native export digest")
    pair = ap.add_mutually_exclusive_group(required=True)
    pair.add_argument("--base", help="full baseline commit SHA")
    pair.add_argument("--clause", action="store_true", help="compare exact deletion to intact candidate")
    a = ap.parse_args(argv)
    root = os.path.dirname(HERE)
    try:
        with open(a.receipt, "rb") as f:
            raw = f.read()
        if sha(raw) != a.trusted_sha256:
            raise ValueError("trusted digest mismatch")
        bundle = json.loads(raw, object_pairs_hook=unique_keys)
        candidate = {}
        failures = preflight(root, candidate, staged=staged)
        if failures:
            raise ValueError(f"preflight: {failures}")
        if a.clause:
            control = compare_ablation.remove_clause(candidate, bundle["clause"])
        else:
            if not re.fullmatch(r"[a-f0-9]{40}", a.base) or bundle["clause"] is not None:
                raise ValueError("expected exact baseline commit and no clause")
            control = tree_files(root, a.base + "^{commit}")
        rows, attempts = native_attempts(bundle, bank(), {"candidate": candidate, "control": control})
        report = compare_ablation.admission(rows, bundle["clause"], candidate=candidate, control=control)
        itt = compare_ablation.attempt_report(attempts, assigned={(cid, arm, rep) for cid, rep, arm in rows})
        if staged:
            del report["pairs"], itt["telemetry"]
        print(json.dumps({"itt": itt, **report}))
        return 0 if report["status"] == "pass" else 1
    except (KeyError, ValueError, OSError, TypeError, subprocess.CalledProcessError) as exc:
        ap.error(f"native receipt rejected: {exc}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--import-native" in argv or argv[:1] in (["--help"], ["-h"]):
        return native_cli(argv, "--import-native")
    raise SystemExit(BLOCKED)


if __name__ == "__main__":
    sys.exit(main())
