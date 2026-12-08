#!/usr/bin/env python3
"""Bitter-lesson A/B: compare a zero-skill baseline run against a with-skills run, case by case.

usage: evals/compare_ablation.py ZERO_SKILL.jsonl WITH_SKILLS.jsonl [--json]

Both arms are scored symmetrically on outcome quality (`outcome_verdict`, i.e., pure rubric grade without
penalizing skill-opening rules), while routing compliance (`opens_ok`) and strict with-skills pass rate are
reported separately so routing misses are never miscounted as "skills hurt outcome".
Duplicate rows per case are surfaced; completed PASS/FAIL rows are not overwritten by later ERROR rows.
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


def by_case(rows):
    out, dups = {}, []
    for r in rows:
        if not (isinstance(r, dict) and r.get("case")):
            continue
        cid = r["case"]
        if cid in out:
            if cid not in dups:
                dups.append(cid)
            # Do not let a later ERROR erase an earlier completed PASS/FAIL result.
            if outcome_verdict(out[cid]) in DONE and outcome_verdict(r) not in DONE:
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


def compare(zero_rows, skill_rows):
    z, z_dups = by_case(zero_rows)
    s, s_dups = by_case(skill_rows)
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
    return dict(overall=overall, per_skill=per_skill)


def _fmt(v, pct=False):
    if v is None:
        return "-"
    return f"{100 * v:.1f}%" if pct else (f"{v:.2f}" if isinstance(v, float) else str(v))


def render(res):
    o = res["overall"]
    lines = [f"paired cases: {o['n']} (errored: {o['errored']}, only zero-skill: {len(o['only_zero_skill'])}, "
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("zero_skill_jsonl")
    ap.add_argument("with_skills_jsonl")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args(argv)
    res = compare(load_jsonl(a.zero_skill_jsonl), load_jsonl(a.with_skills_jsonl))
    print(json.dumps(res, indent=2) if a.json else render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
