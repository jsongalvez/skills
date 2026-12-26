#!/usr/bin/env python3
"""Reduce a window of agent session logs to one redacted row per process.

install.sh links this file as `skills-digest`. Logs are only read, never changed.

Usage:
    skills-digest                      the last 24 hours of Claude Code, pi and Antigravity sessions
    skills-digest --days 7             a longer window (or --since ISO --until ISO)
    skills-digest [options] LOG_GLOB...    other log locations
    skills-digest --scrub < report.md      copy stdin to stdout with secret-looking strings redacted

A process is a session, a helper run, a compactor, or a background command a session
started. The digest counts what a script can count without judgement; the reviewing
model judges. Sections: spend (usage ledgers reconciled with their sum, by role and
provider/model), plan quota readings, value records, errors by kind, SKILL.md opens per
skill, background commands by harness, the user's messages (Pi session
store sessions bound to OptChat, chat logs and Antigravity; helper logs and agents' probes excluded;
mirrors listed once; fan-out
briefs folded into batches, bounded, last so bulk text never crowds out the rest), then one row per process (spend, quota points, value, repeats, waits, errors, how
it ended, brief and final words), each with `path:line`. Logs are read in place,
read-only. Modules: digest_logs (scan), digest_spend (usage, quota), digest_value (lake),
digest_render (rows), digest_skills (SKILL.md opens). Shapes understood: Claude Code logs (type user/assistant, converted by from_claude); message logs ({"type": "message", "message":
{"role", "content", "usage"}}), chat logs ({"kind", "text", "date"?, "i"?}; they give
the user's messages only), helper records (JSON with "task" and "state").
Python 3.8+, stdlib only.
"""
import argparse
import collections
import datetime as dt
import glob
import html
import json
import os
import sys

sys.dont_write_bytecode = True  # no __pycache__ beside the skill
import digest_render as R  # noqa: E402
import digest_skills as K  # noqa: E402
import digest_spend as S  # noqa: E402
import digest_value as V  # noqa: E402
import task_cost_trend as T  # noqa: E402
from digest_logs import SECRET, dedupe_users, join_bg_exits, owner_store, reconcile, scan, short, ts_of

LOGS = ["~/.claude/projects/**/*.jsonl", "~/.pi/agent/sessions/**/*.jsonl",
        "~/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript_full.jsonl"]


WORKER_HISTORY = "~/.local/state/worker-dispatch/history.jsonl"


def _worker_token_total(tokens):
    if not isinstance(tokens, dict):
        return None
    total = tokens.get("total")
    if type(total) is int and total >= 0:
        return total
    components = (tokens.get(key) for key in ("input", "output", "reasoning", "cache_read", "cache_write"))
    measured = [count for count in components if type(count) is int and count >= 0]
    return sum(measured) if measured else None


def worker_history_section(path, since, until, budget):
    """Report worker receipts separately: their usage may already be in session logs."""
    heading = ["### Worker-dispatch history", ""]
    runs, invalid = {}, 0

    def read_time(value):
        t = ts_of(value) if isinstance(value, str) else None
        return t.replace(tzinfo=t.tzinfo or dt.timezone.utc) if t is not None else None

    try:
        with open(os.path.expanduser(path), "rb") as history:
            for line, raw in enumerate(history, 1):
                if not raw.strip():
                    continue
                try:
                    row = json.loads(raw)
                except (ValueError, RecursionError):
                    row = None
                if not isinstance(row, dict):
                    invalid += 1
                    continue
                start = read_time(row.get("started_at"))
                finish = read_time(row.get("finished_at"))
                observed = read_time(row.get("observed_closed_at"))
                when = finish or observed or start
                if when is None:
                    invalid += 1
                    continue
                if since <= when < until:
                    run_id = row.get("run_id")
                    key = run_id if isinstance(run_id, str) and run_id else line
                    # A later in-window receipt supersedes the same run's launch receipt.
                    runs[key] = (when, line, start, finish, observed, row, _worker_token_total(row.get("tokens")))
    except FileNotFoundError:
        return heading + ["History file not found."]
    except OSError:
        return heading + ["History file could not be read."]

    if invalid:
        heading += [f"{invalid:,} malformed or undated history rows ignored.", ""]
    if not runs:
        return heading + ["No worker-dispatch runs in this window."]

    counts = [r[-1] for r in runs.values() if r[-1] is not None]
    n, missing = len(runs), len(runs) - len(counts)
    usage = (f"{sum(counts):,} reported tokens from {len(counts):,} run{'s' if len(counts) != 1 else ''}"
             if counts else "no token totals reported")
    heading += [f"{n:,} run{'s' if n != 1 else ''}; {usage}; "
                f"{missing:,} token total{'s' if missing != 1 else ''} unavailable.",
                "Cost not recorded. Separate from session/ledger totals, which may overlap.", "",
                "| provider/model | effort | service | reported tokens | exit code | started (UTC) | finished (UTC) | line |",
                "|---|---|---|---:|---:|---|---|---:|"]

    escapes = str.maketrans({"|": "&#124;", "[": "&#91;", "]": "&#93;", "`": "&#96;", "\\": "&#92;"})

    def cell(value):
        if not isinstance(value, str) or not value.strip():
            return "—"
        return html.escape(R.scrub(value, len(value)), quote=False).translate(escapes)

    def date(t):
        return t.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z") if t else "—"

    remaining = budget
    for i, (_, line, start, finish, observed, row, count) in enumerate(
            sorted(runs.values(), key=lambda r: r[:2], reverse=True)):
        reported = "unavailable" if count is None else f"{count:,}"
        if count is not None and row.get("usage_coverage") == "partial":
            reported += " (partial)"
        rc = row.get("exit_code")
        exit_code = str(rc) if type(rc) is int else "unavailable"
        if row.get("status") in ("running_detached", "running_orca_tab", "launching_orca_tab"):
            exit_code += " (launch only)"
        end = f"{date(observed)} (closure observed)" if not finish and observed else date(finish)
        text = (f"| {cell(row.get('provider'))}/{cell(row.get('model'))} | {cell(row.get('effort'))} | "
                f"{cell(row.get('service'))} | {reported} | {exit_code} | {date(start)} | {end} | {line} |")
        remaining -= len(text) + 1
        if remaining < 0:
            heading += ["", f"… {n - i:,} worker-dispatch rows cut to fit the digest; totals above include them."]
            break
        heading.append(text)
    return heading


def load_records(globs, since):
    recs = {}
    for g in globs:
        for path in glob.glob(os.path.expanduser(g), recursive=True):
            try:
                if os.path.getmtime(path) < since.timestamp():
                    continue
                d = json.load(open(path))
            except (OSError, ValueError):
                continue
            if isinstance(d, dict) and "task" in d and "state" in d:
                # A running helper names its log only under window.session (sessionFile comes at the end).
                win = d.get("window") if isinstance(d.get("window"), dict) else {}
                sf = os.path.realpath(os.path.expanduser(str(d.get("sessionFile") or win.get("session") or path)))
                recs[sf] = d
                recs[os.path.basename(sf)] = d  # a log moved hosts keeps its name, not its path
    return recs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--scrub", action="store_true", help="copy stdin to stdout with secrets redacted")
    ap.add_argument("--days", type=float, default=1, help="window length when --since is omitted (default 1)")
    ap.add_argument("--since", help="ISO time; default: --days before --until")
    ap.add_argument("--until", help="ISO time; default: now")
    ap.add_argument("--records", action="append", default=[], help="glob of helper-run JSON records")
    ap.add_argument("--usage", action="append", default=[], help="glob of usage ledgers (one row per model call)")
    ap.add_argument("--worker-history", default=os.environ.get("RETRO_WORKER_HISTORY", WORKER_HISTORY),
                    help=f"worker-dispatch history JSONL (default: {WORKER_HISTORY}; env: RETRO_WORKER_HISTORY)")
    ap.add_argument("--quota", help="plan quota readings JSONL (quota-ntfy)")
    ap.add_argument("--lake", help="optional value lake dir (records/jobs, runs) for value records")
    ap.add_argument("--value-cmd", default=os.environ.get("RETRO_VALUE_CMD", ""),
                    help="optional shell command token used to attribute value-lake runs")
    ap.add_argument("--settings", help="pi settings.json whose 'skills' list to count opens for (default: this library)")
    ap.add_argument("--repo", action="append", default=[], help="git repo whose history confirms commits and pushes that printed nothing (repeatable)")
    ap.add_argument("--max-chars", type=int, default=60000, help="cap on digest size (the model's input budget)")
    ap.add_argument("--links", help="dir for short P<n>.jsonl symlinks the digest cites instead of long log paths")
    ap.add_argument("globs", nargs="*", metavar="LOG_GLOB", help="default: " + " ".join(LOGS))
    a = ap.parse_args()
    if a.scrub:
        for line in sys.stdin:
            sys.stdout.write(SECRET.sub("[REDACTED]", line))
        return
    a.globs = a.globs or LOGS
    utc = lambda t: t.replace(tzinfo=dt.timezone.utc) if t and t.tzinfo is None else t  # "2026-01-31" means UTC
    until = utc(ts_of(a.until)) if a.until else dt.datetime.now(dt.timezone.utc)
    since = utc(ts_of(a.since)) if a.since else until and until - dt.timedelta(days=a.days)
    if not (since and until and since < until):
        ap.error("--since and --until must be ISO times, oldest first")
    a.since, a.until = (f"{t.astimezone(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}" for t in (since, until))
    paths = sorted({p for g in a.globs for p in glob.glob(os.path.expanduser(g), recursive=True)
                    if os.path.isfile(p) and os.path.getmtime(p) >= since.timestamp()},
                   key=lambda p: ("/tree/" in p, p))
    recs = load_records(a.records, since)
    seen_ids, ranges, bg, procs, users = set(), {}, [], [], []
    for path in paths:
        p = scan(path, since, until, seen_ids, ranges, bg, users, value_cmd=a.value_cmd)
        if p is None or p.cwd is None:  # chat logs: only their user messages are kept
            continue
        p.rec = recs.get(os.path.realpath(path)) or recs.get(os.path.basename(path))
        p.kind = f"helper {p.rec.get('id')} ({p.rec.get('state')})" if p.rec else "session"
        procs.append(p)
        if owner_store(p):  # Pi keeps the user's own turns in the session store
            users += p.owner_msgs
    users = dedupe_users(users)
    reconcile(procs, since, until, a.repo)  # quiet commits: landed only if git history has them
    bg_dirs = {os.path.join(os.path.dirname(os.path.expanduser(g)), "background")
               for g in a.records if "/runs/" in g}
    bg_dirs |= {os.path.join(os.path.dirname(p), "background") for p in paths if os.path.basename(os.path.dirname(p)) == "runs"}
    bg = join_bg_exits(bg, procs, bg_dirs, since, until)
    rows, ufiles = S.load_usage(a.usage, since, until)
    procs += S.join(procs, rows, {r.get("id"): r for r in recs.values()})
    for p in procs:
        p.spend = S.spend(p)
    S.link_children(procs)
    S.link_resends(procs)
    procs.sort(key=lambda p: -p.spend[0])  # truncation drops the smallest spenders
    quota = S.load_quota(a.quota, since, until) if a.quota else None
    prov_cost = collections.Counter()
    for p in procs:
        for key, (_, cost, _) in p.spend[2].items():
            prov_cost[key.split("/", 1)[0]] += cost
    items = V.load_lake(a.lake, since, until)
    if items is not None:
        V.attribute(items, procs, since)
    value = V.summary(items or [])

    # Long uuid paths get mistyped by the reviewing model (ENOENT on 11-18 and 11-19 runs),
    # so each process is cited by a short symlink when --links is given.
    show = {}
    if a.links:
        os.makedirs(a.links, exist_ok=True)
        for old in glob.glob(os.path.join(a.links, "P*.jsonl")):
            os.remove(old)
        for i, p in enumerate(procs, 1):
            if p.cwd is not None:  # a session log; usage-only rows cite their record or ledger
                link = os.path.join(a.links, f"P{i}.jsonl")
                os.symlink(os.path.realpath(p.path), link)
                show[id(p)] = link
    cite = lambda p: short(show.get(id(p)) or p.path)
    names = {id(p): f"P{i}" for i, p in enumerate(procs, 1)}

    total = sum(p.spend[0] for p in procs)
    harness_n = collections.Counter(r.get("harness", "other") for r in bg)
    head = [f"# Process digest {a.since} → {a.until}", "",
            f"{len(procs)} processes from {len(paths)} log files and {len(ufiles)} usage ledgers, "
            f"{len(bg)} background commands, {total:,} tokens in all. (Background commands by harness: "
            f"{', '.join(f'{h} {n}' for h, n in harness_n.most_common()) or 'none'}; OptChat exits come from "
            ".exit files, Antigravity exits from task finish messages; Claude Code background shells are not "
            "tabulated.) Tokens include cache reads; "
            "$ is the list price the harness recorded (a fixed plan bills quota, not $). Processes are listed by "
            "tokens, largest first; under 0.5% of the window and finished cleanly = one line. Joins and counts "
            "are mechanical; judge them.", ""]
    head += R.spend_section(procs, rows, ufiles, names) + R.child_lines(procs, names) + [""]
    head += worker_history_section(a.worker_history, since, until, a.max_chars // 6) + [""]
    agy_globs = [g for g in a.globs if "transcript_full.jsonl" in g or "antigravity" in g]
    if a.usage or agy_globs:
        head += T.render_section(a.usage, agy_globs, until) + [""]
    head += ["## Quota", ""] + S.quota_lines(quota, a.quota, prov_cost) + [""]
    head += R.value_section(items, a.lake, names, cite) + [""]
    head += R.errors_section(procs, names) + [""]
    head += K.section(procs, names, a.settings) + [""]
    if bg:
        # Non-zero and unknown exits first, all of them up to 40; then clean exits up to 20.
        odd = [r for r in bg if str(r["exit"]) != "0"]
        shown = sorted(odd[:40] + [r for r in bg if str(r["exit"]) == "0"][:20], key=lambda r: r["t"] or since)
        bg_lines = [
            f"- `{cite(r['proc'])}:{r['line']}` {r['t']:%H:%M} {r.get('harness', '')} [exit {r['exit'] if r['exit'] is not None else 'unknown'}] {R.scrub(r['what'], 120)}"
            if r["proc"] else
            f"- `{short(r['log'] or '-')}` {r['t']:%H:%M} {r.get('harness', '')} [exit {r['exit'] if r['exit'] is not None else 'unknown'}] {R.scrub(r['what'], 120)}"
            for r in shown
        ]
        if len(bg) > len(shown):
            bg_lines.append(f"- … {len(bg) - len(shown)} more background commands, all exit 0 "
                            f"(plus {len(odd) - min(len(odd), 40)} non-zero/unknown not listed)")
        head += ["## Background commands", ""] + bg_lines + [""]
    # Bulk text last and bounded, so spend, stops, outcomes and skills survive the cap.
    head += R.users_section(users, a.max_chars // 6) + [""]
    blocks = [R.proc_block(p, i, total, cite, quota, prov_cost, value.get(id(p)), names)
              for i, p in enumerate(procs, 1)]
    sys.stdout.write(R.fit("\n".join(head), blocks, "", a.max_chars))


if __name__ == "__main__":
    main()
