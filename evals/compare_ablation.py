#!/usr/bin/env python3
"""Bitter-lesson A/B: compare a zero-skill baseline run against a with-skills run, case by case.

usage: evals/compare_ablation.py ZERO_SKILL.jsonl WITH_SKILLS.jsonl [--json]

Both arms are scored symmetrically on outcome quality (`outcome_verdict`, i.e., pure rubric grade without
penalizing skill-opening rules), while routing compliance (`opens_ok`) and strict with-skills pass rate are
reported separately so routing misses are never miscounted as "skills hurt outcome".
ID-bearing reports use first attempts. Unkeyed historical diagnostics retain completed PASS/FAIL over
later ERROR rows, except that explicit order-flip telemetry prevents a completed comparison.
Shared cases where either arm lacks a completed PASS/FAIL are counted as `errored`; unmatched cases are
listed separately under `only_zero_skill` and `only_with_skills`.
"""
import argparse, json, re, statistics, sys

FLAG = "CANDIDATE_FOR_DELETION_OR_TRIM"
DONE = ("PASS", "FAIL")


def load_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if line.strip():
                try:
                    rows.append(json.loads(line))
                except ValueError as exc:
                    raise SystemExit(f"{path}:{n}: not JSON ({exc})")
    return rows


def outcome_verdict(row):
    """Pure rubric verdict across both arms (symmetric: excludes skill-opening gates)."""
    if explicit_order_flip(row):
        return "order_flip"
    ov = row.get("outcome_verdict")
    if ov in ("PASS", "FAIL", "ERROR"):
        return ov
    v = row.get("verdict")
    if v in ("PASS", "ERROR"):
        return v
    if v == "FAIL":
        # Legacy rows before outcome_verdict existed: recover grader outcome when failure was opens_ok-only.
        jline = re.sub(r"^\[ORDER-SWAP FLIP:[^\]]*\]\s*", "", str(row.get("judge_line") or "").strip())
        if row.get("opens_ok") is False and re.match(r"^PASS\s*\|", jline):
            return "PASS"
        return "FAIL"
    return v


def _legacy_by_case(rows):
    out, dups = {}, []
    for r in rows:
        if not (isinstance(r, dict) and r.get("case")):
            continue
        cid = r["case"]
        if cid in out:
            if cid not in dups:
                dups.append(cid)
            # Without attempt IDs an explicit flip is unresolved, regardless of row order.
            if explicit_order_flip(out[cid]):
                continue
            # Other later errors do not erase an earlier completed result.
            if (not explicit_order_flip(r) and outcome_verdict(out[cid]) in DONE
                    and outcome_verdict(r) not in DONE):
                continue
        out[cid] = r
    return out, sorted(dups)


def tokens(row):
    t = row.get("tokens")
    if t is None:
        t = (row.get("usage") or {}).get("total")
    return t if isinstance(t, (int, float)) else None


def _ratio(num, den):
    return round(num / den, 4) if den else None


def _tally(pairs):
    """pairs: [(zero_row, skill_row)] completed on both arms."""
    c = dict(n=len(pairs), both_pass=0, both_fail=0, skill_wins=0, zero_skill_wins=0)
    routing_ok = 0
    strict_pass = 0
    for z, s in pairs:
        zp, sp = outcome_verdict(z) == "PASS", outcome_verdict(s) == "PASS"
        key = "both_pass" if zp and sp else "both_fail" if not (zp or sp) else "skill_wins" if sp else "zero_skill_wins"
        c[key] += 1
        if s.get("opens_ok") is True:
            routing_ok += 1
        if s.get("verdict") == "PASS":
            strict_pass += 1
    n = c["n"]
    c["zero_skill_pass_rate"] = _ratio(c["both_pass"] + c["zero_skill_wins"], n)
    c["with_skills_pass_rate"] = _ratio(c["both_pass"] + c["skill_wins"], n)
    c["with_skills_strict_pass_rate"] = _ratio(strict_pass, n)
    c["routing_compliance_rate"] = _ratio(routing_ok, n)
    c["delta_pp"] = (round(100 * (c["with_skills_pass_rate"] - c["zero_skill_pass_rate"]), 2) if n else None)
    tok = [(tokens(z), tokens(s)) for z, s in pairs]
    tok = [(zt, st) for zt, st in tok if zt is not None and st is not None]
    per_case = [st / zt for zt, st in tok if zt > 0]
    c["median_token_ratio"] = round(statistics.median(per_case), 4) if per_case else None
    c["total_token_ratio"] = _ratio(sum(st for _, st in tok), sum(zt for zt, _ in tok))
    return c


EXPOSURES = ("delivered", "denied", "wrong_arm", "inline", "unknown")
IDS = ("case_id", "arm", "replicate_id", "exec_attempt", "grade_attempt")


def indexed(rows):
    """Never let a later attempt, a duplicate key or a missing ID replace an observation."""
    out = {}
    for row in rows:
        key = tuple(row.get(k, row.get("case") if k == "case_id" else None) for k in IDS)
        if (not all(isinstance(x, str) and x.strip() for x in key[:2])
                or not all(type(x) is int and x > 0 for x in key[2:])
                or row.get("case", key[0]) != key[0] or key in out):
            raise ValueError(f"invalid or duplicate attempt: {key}")
        out[key] = row
    return out


def exposure(row):
    state = row.get("exposure", row.get("delivery", "unknown"))
    return state if state in EXPOSURES else "denied" if state == "blocked" else "unknown"


def explicit_order_flip(row):
    return (row.get("order_swap_flip") or row.get("order_flip") or
            "order_flip" in (row.get("verdict"), row.get("outcome_verdict")))


def score(row, *, rubric=False):
    if explicit_order_flip(row) or str(row.get("judge_line", "")).startswith("[ORDER-SWAP FLIP:"):
        return "order_flip"
    if row.get("status") == "error" or row.get("verdict") not in DONE:
        return "ERROR"
    return outcome_verdict(row) if rubric else row["verdict"]


def attempt_report(rows, *, assigned=None):
    """One ITT unit per (case, arm, replicate). pass@k here is descriptive
    any-success through the recorded attempts, never an admission criterion.
    Supply the frozen grid to include units with no records at all.
    """
    attempts = indexed(rows)
    seen = {key[:3] for key in attempts}
    grid = seen if assigned is None else set(assigned)
    if not seen <= grid:
        raise ValueError("attempt not assigned")
    states = {s: 0 for s in EXPOSURES}
    wins, flips, successful = 0, 0, set()
    for unit in grid:
        first = attempts.get((*unit, 1, 1), {})
        state = exposure(first)
        states[state] += 1
        wins += state in ("delivered", "inline") and score(first) == "PASS"
        flips += score(first) == "order_flip"
    for key, row in attempts.items():
        if exposure(row) in ("delivered", "inline") and score(row) == "PASS":
            successful.add(key[:3])

    def total(get):
        values = [get(row) for row in attempts.values()]
        known = [v for v in values if type(v) in (int, float) and 0 <= v < float("inf")]
        return {"known": sum(known), "unknown_attempts": len(values) - len(known)}

    return dict(assigned=len(grid), missing=len(grid - seen), first_try_pass=wins,
                first_try_rate=_ratio(wins, len(grid)), order_flips=flips, exposure=states,
                delivery_credit=states["delivered"] + states["inline"],
                pass_at_observed_k=len(successful), attempts=len(attempts),
                tokens=total(tokens), cost_normalized_usd=total(lambda r: r.get("cost_normalized_usd")),
                telemetry=[{**dict(zip(IDS, key)), "exposure": exposure(r), "tokens": tokens(r),
                            "cost_normalized_usd": r.get("cost_normalized_usd"), "verdict": score(r),
                            "status": r.get("status"), "graded": r.get("graded")}
                           for key, r in sorted(attempts.items())])


def gauge_bridge(old, new):
    """Rescore identical frozen answers. Rank by first-try rubric PASS / assigned;
    ties share a rank. Errors (including flips) stay in both denominators.
    """
    from itertools import combinations
    old, new = indexed(old), indexed(new)
    if not old or old.keys() != new.keys():
        raise ValueError("grading grids must match exactly")
    units = {(cid, rep) for cid, _, rep, _, _ in old}
    arms = sorted({key[1] for key in old})
    if len(arms) < 2 or len(old) != len(arms) * len(units):
        raise ValueError("expected matched arms")
    labels = [a + "->" + b for a in DONE for b in DONE] + ["ERROR"]
    transitions = {arm: dict.fromkeys(labels, 0) for arm in arms}
    counts = [{arm: 0 for arm in arms} for _ in range(2)]
    details = []
    for key, before in sorted(old.items()):
        after, arm = new[key], key[1]
        answer = before.get("answer")
        if key[3:] != (1, 1) or not isinstance(answer, str) or answer != after.get("answer"):
            raise ValueError("expected identical frozen first outputs")
        a, b = score(before, rubric=True), score(after, rubric=True)
        transitions[arm][a + "->" + b if a in DONE and b in DONE else "ERROR"] += 1
        for totals, grade in zip(counts, (a, b)):
            totals[arm] += grade == "PASS"
        details.append(dict(zip(IDS, key), old=a, new=b))

    def rank(passes):
        return [sorted(arm for arm in arms if passes[arm] == n)
                for n in sorted(set(passes.values()), reverse=True)]

    margins = []
    for left, right in combinations(arms, 2):
        a, b = [t[left] - t[right] for t in counts]
        margins.append(dict(arms=[left, right], old=a / len(units), new=b / len(units),
                            delta=(b - a) / len(units)))
    return dict(assigned_per_arm=len(units), transitions=transitions, old_rank=rank(counts[0]),
                new_rank=rank(counts[1]), margins=margins, grades=details)



def _first(rows):
    """Pair only first tries with verified exposure, never retry grades."""
    selected = {}
    for (cid, _, rep, execution, grade), row in indexed(rows).items():
        label = f"{cid}#{rep}"
        if execution == grade == 1:
            outcome = outcome_verdict(row)
            if exposure(row) not in ("delivered", "inline") or score(row) not in DONE:
                outcome = "ERROR"
            selected[label] = dict(row, case=label, outcome_verdict=outcome)
        else:
            selected.setdefault(label, dict(case=label, verdict="ERROR"))
    return selected, []


def _comparison(zero_rows, skill_rows):
    groups = (zero_rows, skill_rows)
    if any(any(k in row for k in (*IDS, "exposure", "delivery")) for rows in groups for row in rows):
        groups = tuple([dict({"arm": arm}, **r) for r in rows] for rows, arm in
                       zip(groups, ("zero_skill", "with_skills")))
        zero_rows, skill_rows = groups
        arms = [{r["arm"] for r in rows} for rows in groups]
        if any(len(x) > 1 for x in arms) or arms[0] & arms[1]:
            raise ValueError("need one distinct arm per file")
        units = {(cid, rep) for rows in groups for cid, _, rep, _, _ in indexed(rows)}
        reports = [attempt_report(rows, assigned={(cid, next(iter(arm), default), rep) for cid, rep in units})
                   for rows, arm, default in zip(groups, arms, ("zero_skill", "with_skills"))]
        return _first(zero_rows), _first(skill_rows), reports

    # Unkeyed history predates read receipts. Preserve its last-completed
    # diagnostic only; no first-try or delivered claims from such history.
    def legacy(rows, arm):
        sequence = {}
        for row in rows:
            cid = row["case"]
            sequence[cid] = sequence.get(cid, 0) + 1
            yield dict(row, arm=arm, replicate_id=1, exec_attempt=sequence[cid], grade_attempt=1,
                       exposure="unknown")

    cids = {r["case"] for rows in groups for r in rows}
    reports = [attempt_report(legacy(rows, arm), assigned={(cid, arm, 1) for cid in cids})
               for rows, arm in zip(groups, ("zero_skill", "with_skills"))]
    return _legacy_by_case(zero_rows), _legacy_by_case(skill_rows), reports



def compare(zero_rows, skill_rows):
    (z, z_dups), (s, s_dups), reports = _comparison(zero_rows, skill_rows)
    shared = sorted(set(z) & set(s))
    pairs = [(z[c], s[c]) for c in shared if outcome_verdict(z[c]) in DONE and outcome_verdict(s[c]) in DONE]
    errored = sorted(c for c in shared if not (outcome_verdict(z[c]) in DONE and outcome_verdict(s[c]) in DONE))
    overall = _tally(pairs)
    overall.update(errored=len(errored), errored_cases=errored, only_zero_skill=sorted(set(z) - set(s)),
                   only_with_skills=sorted(set(s) - set(z)),
                   duplicate_cases_zero_skill=z_dups, duplicate_cases_with_skills=s_dups,
                   zero_skill_file_untagged=sum(1 for r in z.values() if r.get("zero_skill") is not True),
                   with_skills_file_tagged_zero=sum(1 for r in s.values() if r.get("zero_skill") is True))
    skills = {}
    for zr, sr in pairs:
        skills.setdefault(sr.get("skill") or zr.get("skill") or "?", []).append((zr, sr))
    per_skill = {}
    for sk in sorted(skills):
        t = _tally(skills[sk])
        t["flag"] = FLAG if t["zero_skill_wins"] > t["skill_wins"] or t["skill_wins"] == 0 else ""
        t["zero_skill_win_cases"] = sorted(sr["case"] for zr, sr in skills[sk]
                                           if outcome_verdict(zr) == "PASS" and outcome_verdict(sr) == "FAIL")
        per_skill[sk] = t
    return dict(itt=dict(zip(("zero_skill", "with_skills"), reports)), overall=overall, per_skill=per_skill)


def _fmt(v, pct=False):
    if v is None:
        return "-"
    return f"{100 * v:.1f}%" if pct else (f"{v:.2f}" if isinstance(v, float) else str(v))


def render(res):
    o = res["overall"]
    lines = [f"ITT {arm}: assigned={r['assigned']} first_try_pass={r['first_try_pass']} "
             f"order_flips={r['order_flips']} exposure={r['exposure']} all_attempt_tokens={r['tokens']}"
             for arm, r in res["itt"].items()]
    lines += [f"paired cases: {o['n']} (errored: {o['errored']}, only zero-skill: {len(o['only_zero_skill'])}, "
             f"only with-skills: {len(o['only_with_skills'])})",
             f"outcome pass rate: zero-skill {_fmt(o['zero_skill_pass_rate'], True)} vs with-skills "
             f"{_fmt(o['with_skills_pass_rate'], True)} (delta {_fmt(o['delta_pp'])} pp)",
             f"with-skills routing compliance: {_fmt(o['routing_compliance_rate'], True)} "
             f"(strict pass: {_fmt(o['with_skills_strict_pass_rate'], True)})",
             f"both_pass={o['both_pass']} both_fail={o['both_fail']} skill_wins={o['skill_wins']} "
             f"zero_skill_wins={o['zero_skill_wins']} (skills hurt outcome)",
             f"token ratio with/zero: median {_fmt(o['median_token_ratio'])}x total {_fmt(o['total_token_ratio'])}x"]
    if o["duplicate_cases_zero_skill"]:
        lines.append(f"WARNING: duplicate cases in zero-skill file: {', '.join(o['duplicate_cases_zero_skill'])}")
    if o["duplicate_cases_with_skills"]:
        lines.append(f"WARNING: duplicate cases in with-skills file: {', '.join(o['duplicate_cases_with_skills'])}")
    if o["zero_skill_file_untagged"]:
        lines.append(f"WARNING: {o['zero_skill_file_untagged']} rows in the first file lack zero_skill=true "
                     f"(argument order is ZERO_SKILL WITH_SKILLS)")
    if o["with_skills_file_tagged_zero"]:
        lines.append(f"WARNING: {o['with_skills_file_tagged_zero']} rows in the second file are zero_skill=true")
    hdr = f"{'skill':24} {'n':>3} {'zero%':>7} {'skill%':>7} {'route%':>7} {'dpp':>7} {'s_win':>5} {'z_win':>5} {'tok_x':>6}  flag"
    lines += ["", hdr]
    for sk, t in res["per_skill"].items():
        lines.append(f"{sk:24} {t['n']:>3} {_fmt(t['zero_skill_pass_rate'], True):>7} "
                     f"{_fmt(t['with_skills_pass_rate'], True):>7} {_fmt(t['routing_compliance_rate'], True):>7} "
                     f"{_fmt(t['delta_pp']):>7} {t['skill_wins']:>5} "
                     f"{t['zero_skill_wins']:>5} {_fmt(t['median_token_ratio']):>6}  {t['flag']}"
                     + (f" (skills hurt: {', '.join(t['zero_skill_win_cases'])})" if t["zero_skill_win_cases"] else ""))
    return "\n".join(lines)



def remove_clause(candidate, clause):
    """Derive the only permitted control, without writing to the checkout."""
    from check import fields, require
    fields(clause, "path text target")
    path, text = clause["path"], clause["text"]
    require(re.fullmatch(r"own/[^/]+/(SKILL\.md|references/[^/]+\.md)", path)
            and isinstance(text, str) and text.strip(), "invalid clause")
    content, block = candidate[path], text.encode()
    require(content.count(block) == 1 and content.strip() != block.strip(), "require one unique rule block")
    start = content.index(block)
    end = start + len(block)
    before, after = content[:start], content[end:]
    header = re.match(rb"\A---[ \t]*\r?\n.*?\r?\n(?:---|\.\.\.)[ \t]*(?:\r?\n|$)", content, re.S)
    require(not content.startswith((b"---\n", b"---\r\n")) or header is not None, "unclosed frontmatter")
    body_start = header.end() if header else 0
    # A clause is whole, blank-separated body prose or a whole list block,
    # not a header, fenced example, paragraph fragment, or metadata.
    def blank_end(prefix):
        return not prefix or bool(re.search(rb"\n[ \t\r]*\n\Z", prefix))

    def outside_fence(prefix):
        fence = None
        for line in prefix.splitlines():
            match = re.match(rb"^ {0,3}([~\x60]{3,})", line)
            if match and len(set(match[1])) == 1:
                marker = match[1]
                if fence is None:
                    fence = marker
                elif marker.startswith(fence) and not line[match.end():].strip():
                    fence = None
        return fence is None

    require(start >= body_start and blank_end(before[body_start:]) and
            (not after or block.endswith(b"\n") and re.match(rb"[ \t]*\r?\n", after)) and
            outside_fence(before[body_start:]) and outside_fence(block) and
            any(re.match(rb"^[ \t]*(?:[-*+] |[0-9]+[.)] )?[A-Za-z]", line) for line in block.splitlines()) and
            not any(re.match(rb"^( {0,3}[#>~\x60]| {4}|\t)", line) for line in block.splitlines()),
            "require a complete body prose/list block, outside frontmatter and fences")
    return {**candidate, path: content.replace(block, b"", 1)}


def admission(rows, clause=None, *, candidate, control):
    """Zero regression veto over all assigned pairs, including pairs outside the clause target."""
    from collections import Counter
    pairs = []
    counts = Counter()
    target = clause["target"] if clause is not None else None
    changed = {path for path in candidate.keys() | control.keys()
               if candidate.get(path) != control.get(path) and
               re.fullmatch(r"own/[^/]+/(SKILL\.md|references/.*\.md)", path)}
    witnessed = set()
    for (cid, rep, arm), cand in sorted(rows.items()):
        if arm != "candidate":
            continue
        ctrl = rows[cid, rep, "control"]
        pair = (ctrl, cand)
        for entry in pair:
            counts[entry["delivery"]] += 1
            counts["actor_tokens"] += entry["spend"]["actor"]
            counts["judge_tokens"] += entry["spend"]["judge"]
            counts["order_flips"] += entry["outcome"] == "order_flip"
        delivered = all(e["delivery"] == "delivered" for e in pair)
        exposed = {path for path in changed if delivered and
                   (path not in control or path in ctrl["loaded"]) and
                   (path not in candidate or path in cand["loaded"])}
        witnessed.update(exposed)
        new_route_break = (
            (cand["over_opened"] and not ctrl["over_opened"]) or
            (set(cand["forbidden_opens"]) - set(ctrl["forbidden_opens"]))
        )
        if delivered and new_route_break:
            result = "loss"
        elif not delivered or any(e["verdict"] not in DONE for e in pair):
            result = "unresolved"
        elif clause is not None and cid == target and any(clause["path"] not in e["loaded"] for e in pair):
            result = "unresolved"
        elif any(ctrl[k] == "PASS" and cand[k] == "FAIL" for k in ("outcome", "verdict")):
            result = "loss"
        elif ctrl["verdict"] == "FAIL" and cand["verdict"] == "PASS":
            result = "win"
        else:
            result = "tie"
        counts[result] += 1
        counts["exposed_wins"] += result == "win" and bool(exposed)
        pairs.append(dict(case=cid, replicate=rep, control=ctrl, candidate=cand, result=result, exposed=sorted(exposed)))
    wins, losses, ties = counts["win"], counts["loss"], counts["tie"]
    resolved = wins + losses + ties
    # Clause claims require a *rubric* win on the named case, not just a routing change.
    target_win = clause is None or any(
        p["case"] == target and p["result"] == "win" and p["control"]["outcome"] == "FAIL" for p in pairs)
    unexposed = sorted(changed - witnessed)
    if losses:
        status = "fail"
    elif not resolved or counts["unresolved"] or unexposed:
        status = "unresolved"
    elif wins > losses and counts["exposed_wins"] and target_win:
        status = "pass"
    else:
        status = "fail"
    return dict(status=status, cases=len({p["case"] for p in pairs}), assigned=len(rows),
                delivery={s: counts[s] for s in ("attempted", "delivered", "wrong_arm", "unknown")},
                actor_tokens=counts["actor_tokens"], judge_tokens=counts["judge_tokens"],
                wins=wins, exposed_wins=counts["exposed_wins"], losses=losses, ties=ties, score=_ratio(wins + .5 * ties, resolved),
                unresolved=counts["unresolved"], order_flips=counts["order_flips"],
                competitor_swaps=None, unexposed=unexposed, pairs=pairs)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--admit" in argv:
        from run import native_cli
        return native_cli(argv, "--admit")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("zero_skill_jsonl")
    ap.add_argument("with_skills_jsonl")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args(argv)
    res = compare(load_jsonl(a.zero_skill_jsonl), load_jsonl(a.with_skills_jsonl))
    res["admission"] = "diagnostic_only"
    print(json.dumps(res, indent=2) if a.json else "Diagnostic only; for admission use --admit.\n" + render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
