#!/usr/bin/env python3
"""7-day sliding window median cost/tokens per task across agent session stores.

Distilled from Kun Chen's maintainability-canary metric: total daily tokens swing with
volume, whereas rolling 7-day median cost per finished task exposes repo/harness drag
creeping up over time.

Separates metered $ stores (OptChat subagent tasks + Claude Code sessions with list $)
from token-only stores (Antigravity sessions) so uncalibrated tokens are never faked as $.

Usage:
    task_cost_trend.py [--until ISO] [--days 30] [--window 7]
                       [--usage GLOB]... [--agy-glob GLOB]... [--json]
"""
import argparse
import datetime as dt
import glob
import json
import os
import statistics
import sys

sys.dont_write_bytecode = True
from digest_logs import ts_of  # noqa: E402

SPARK = "▁▂▃▄▅▆▇█"


def _percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return float(sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac)


def sparkline(values):
    nums = [v for v in values if v is not None]
    if not nums:
        return ""
    lo, hi = min(nums), max(nums)
    out = []
    for v in values:
        if v is None:
            out.append("·")
        elif hi == lo:
            out.append(SPARK[len(SPARK) // 2])
        else:
            idx = int(round((v - lo) / (hi - lo) * (len(SPARK) - 1)))
            out.append(SPARK[max(0, min(len(SPARK) - 1, idx))])
    return "".join(out)


def load_metered_tasks(usage_globs, since, until):
    """Group metered usage.jsonl rows into discrete tasks (subagent runIds, plus main session-days).

    Excludes compactor-only rows so each point is an actual user/agent work unit.
    Returns list of dicts: {id, kind, end_t, cost, tokens, calls}.
    """
    tasks = {}
    for g in usage_globs:
        for path in sorted(glob.glob(os.path.expanduser(g), recursive=True)):
            try:
                fh = open(path, encoding="utf-8", errors="replace")
            except OSError:
                continue
            with fh:
                for raw in fh:
                    try:
                        d = json.loads(raw)
                    except ValueError:
                        continue
                    if not isinstance(d, dict):
                        continue
                    role = d.get("role")
                    if role == "compactor":
                        continue
                    t = ts_of(d.get("date"))
                    if not t or not (since <= t < until):
                        continue
                    u = d.get("usage") or {}
                    tok = int(u.get("totalTokens") or 0)
                    cost = float((u.get("cost") or {}).get("total") or 0)
                    if role == "subagent" and d.get("runId"):
                        key = ("subagent", str(d["runId"]))
                    elif role == "main" and d.get("session"):
                        key = ("main-day", f"{d['session']}:{t:%Y-%m-%d}")
                    else:
                        continue
                    rec = tasks.get(key)
                    if rec is None:
                        tasks[key] = {"id": key[1], "kind": key[0], "end_t": t, "cost": cost, "tokens": tok, "calls": 1}
                    else:
                        if t > rec["end_t"]:
                            rec["end_t"] = t
                        rec["cost"] += cost
                        rec["tokens"] += tok
                        rec["calls"] += 1
    return [r for r in tasks.values() if r["cost"] > 0]


def load_antigravity_tasks(agy_globs, since, until):
    """Read Antigravity transcript_full.jsonl sessions as discrete tasks (tokens only, no $)."""
    out = []
    for g in agy_globs:
        for path in sorted(glob.glob(os.path.expanduser(g), recursive=True)):
            try:
                if os.path.getmtime(path) < since.timestamp():
                    continue
                fh = open(path, encoding="utf-8", errors="replace")
            except OSError:
                continue
            end_t = None
            tok = uncached = cr = turns = 0
            seen = set()
            with fh:
                for raw in fh:
                    try:
                        d = json.loads(raw)
                    except ValueError:
                        continue
                    if not isinstance(d, dict) or d.get("type") != "PLANNER_RESPONSE":
                        continue
                    t = ts_of(d.get("created_at"))
                    if not t or not (since <= t < until):
                        continue
                    si = d.get("step_index")
                    if si is not None and si in seen:
                        continue
                    seen.add(si)
                    end_t = max(end_t or t, t)
                    i = int(d.get("input_tokens") or 0)
                    c = int(d.get("cache_read_tokens") or 0)
                    o = int(d.get("output_tokens") or 0)
                    tok += i + c + o
                    uncached += i
                    cr += c
                    turns += 1
            if turns > 0 and end_t is not None:
                out.append({"id": os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(path)))),
                            "kind": "antigravity", "end_t": end_t, "tokens": tok, "uncached": uncached,
                            "cache_read": cr, "calls": turns})
    return out


def sliding_window_series(tasks, end_day, days, window_days, value_key):
    """Return daily 7d-sliding-window median + IQR series ending at end_day (exclusive)."""
    series = []
    for offset in range(days - 1, -1, -1):
        day_end = end_day - dt.timedelta(days=offset)
        win_start = day_end - dt.timedelta(days=window_days)
        vals = sorted(r[value_key] for r in tasks if win_start <= r["end_t"] < day_end)
        label = (day_end - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        if vals:
            series.append({
                "day": label,
                "n": len(vals),
                "p25": _percentile(vals, 0.25),
                "median": statistics.median(vals),
                "p75": _percentile(vals, 0.75),
            })
        else:
            series.append({"day": label, "n": 0, "p25": None, "median": None, "p75": None})
    return series


def _pct_delta(start_v, end_v):
    if start_v is None or end_v is None or start_v == 0:
        return "n/a"
    pct = (end_v - start_v) / start_v * 100
    sign = "+" if pct >= 0 else ""
    return f"{sign}{pct:.0f}%"


def render_section(usage_globs, agy_globs, until, days=30, window_days=7):
    """Render compact Markdown section for digest.py."""
    end_day = dt.datetime(until.year, until.month, until.day, tzinfo=dt.timezone.utc)
    if until > end_day:
        end_day += dt.timedelta(days=1)
    lookback_since = end_day - dt.timedelta(days=days + window_days)

    out = [f"## {window_days}-day rolling median cost per task (past {days}d)", ""]
    metered = load_metered_tasks(usage_globs, lookback_since, end_day) if usage_globs else []
    subagents = [t for t in metered if t["kind"] == "subagent"]
    agy = load_antigravity_tasks(agy_globs, lookback_since, end_day) if agy_globs else []

    if not subagents and not metered and not agy:
        out.append("No completed metered tasks or Antigravity sessions in the lookback window.")
        return out

    if metered:
        # Prefer discrete subagent runs when present; include all metered tasks if subagents absent.
        pool = subagents if subagents else metered
        label = "Metered subagent tasks ($ list)" if subagents else "Metered tasks ($ list)"
        ser = sliding_window_series(pool, end_day, days, window_days, "cost")
        active = [r for r in ser if r["median"] is not None]
        if active:
            first, last = active[0], active[-1]
            spark = sparkline([r["median"] for r in ser])
            out.append(f"- **{label}:** now **${last['median']:.2f}** (IQR ${last['p25']:.2f}–${last['p75']:.2f}, "
                       f"n={last['n']} in last {window_days}d) vs start **${first['median']:.2f}** ({first['day']}) "
                       f"[{_pct_delta(first['median'], last['median'])}]; trend `{spark}`")

    if agy:
        interactive = [t for t in agy if t["calls"] >= 3]
        short_calls = len(agy) - len(interactive)
        pool = interactive if interactive else agy
        label = (f"Antigravity multi-step sessions (≥3 turns, tokens; {short_calls} 1–2 turn headless/eval calls excluded)"
                 if interactive else "Antigravity sessions (tokens)")
        ser_tok = sliding_window_series(pool, end_day, days, window_days, "tokens")
        ser_unc = sliding_window_series(pool, end_day, days, window_days, "uncached")
        act_t = [r for r in ser_tok if r["median"] is not None]
        act_u = [r for r in ser_unc if r["median"] is not None]
        if act_t:
            first, last = act_t[0], act_t[-1]
            spark = sparkline([r["median"] for r in ser_tok])
            u_note = f"; uncached median {act_u[-1]['median'] / 1e3:.0f}k" if act_u else ""
            out.append(f"- **{label}:** now **{last['median'] / 1e6:.2f}M** "
                       f"(IQR {last['p25'] / 1e6:.2f}M–{last['p75'] / 1e6:.2f}M, n={last['n']} in last {window_days}d) "
                       f"vs start **{first['median'] / 1e6:.2f}M** ({first['day']}) "
                       f"[{_pct_delta(first['median'], last['median'])}]{u_note}; trend `{spark}`")

    out.append("Rolling 7d median tracks per-task maintainability drag separately from daily volume; "
               "list $ is harness list price, not cash billed.")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--until", help="UTC ISO end timestamp (default: now)")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--window", type=int, default=7)
    ap.add_argument("--usage", action="append", default=[])
    ap.add_argument("--agy-glob", action="append", default=[])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    until = ts_of(a.until) if a.until else dt.datetime.now(dt.timezone.utc)
    usage_globs = a.usage or [os.path.expanduser("~/.optchat/profiles/*/usage.jsonl")]
    agy_globs = a.agy_glob or [os.path.expanduser("~/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript_full.jsonl")]
    if a.json:
        end_day = dt.datetime(until.year, until.month, until.day, tzinfo=dt.timezone.utc)
        if until > end_day:
            end_day += dt.timedelta(days=1)
        since = end_day - dt.timedelta(days=a.days + a.window)
        sub = [t for t in load_metered_tasks(usage_globs, since, end_day) if t["kind"] == "subagent"]
        agy = load_antigravity_tasks(agy_globs, since, end_day)
        print(json.dumps({
            "metered_subagents": sliding_window_series(sub, end_day, a.days, a.window, "cost"),
            "antigravity_tokens": sliding_window_series(agy, end_day, a.days, a.window, "tokens"),
        }, indent=2))
        return
    print("\n".join(render_section(usage_globs, agy_globs, until, days=a.days, window_days=a.window)))


if __name__ == "__main__":
    main()
