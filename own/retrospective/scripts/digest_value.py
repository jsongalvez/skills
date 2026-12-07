"""Value records for digest.py: job events and value-lake runs, joined to processes.

Lake layout (read-only): records/jobs/<job>/<seq>-<event>.json with "utc" (open/close;
close has "disposition"), and runs/<run_id>/run.json ("job", "purpose", "started_utc")
with events/NNNNNN.json, each with "kind" and "utc"; "run_complete" carries "accepted_words"
for a judge run. Event time decides the day: a run's state is read only from events before
`until`, and its words count on the day its run_complete falls (a run failed on day 1 and
resumed and accepted on day 3 shows as failed on day 1 and complete, with its words, on day 3).

Join, mechanical, first rule that matches: (1) the record's time, or the start of the run
segment it closes, falls inside a matched value-CLI shell call of the process (call to result, +5 s);
(2) the process's commands or tool output mention the run id (earliest mention wins);
(3) the latest value-CLI background command started at or before that segment's start, when the
segment started inside the window (else it stays unattributed). Each line says which rule joined it.
"""
import datetime as dt
import glob
import json
import os

from digest_logs import ts_of

SLACK = dt.timedelta(seconds=5)


def load_lake(lake, since, until):
    if not lake or not os.path.isdir(lake):
        return None
    out = []
    for path in sorted(glob.glob(os.path.join(lake, "records/jobs/*/*-*.json"))):
        ev = path.rsplit("-", 1)[-1][:-5]
        if ev not in ("open", "close"):
            continue
        try:
            d = json.load(open(path))
        except (OSError, ValueError):
            continue
        t = ts_of(d.get("utc"))
        if t and since <= t < until:
            out.append({"t": t, "what": f"job {ev}", "id": d.get("job"), "job": d.get("job"),
                        "detail": d.get("disposition") or d.get("kind") or "", "words": None})
    for path in sorted(glob.glob(os.path.join(lake, "runs/*/run.json"))):
        it = run_item(path, since, until)
        if it:
            out.append(it)
    out.sort(key=lambda x: x["t"])
    return out


def run_item(path, since, until):
    """One item for a run active in [since, until), from its events before `until` only."""
    try:
        d = json.load(open(path))
    except (OSError, ValueError):
        return None
    t0 = ts_of(d.get("started_utc"))
    if not t0 or t0 >= until:
        return None
    seg, last, done = t0, None, None  # seg: start of the latest (resumed) segment
    for e in sorted(glob.glob(os.path.join(os.path.dirname(path), "events/*.json"))):
        try:
            ev = json.load(open(e))
        except (OSError, ValueError):
            continue
        t = ts_of(ev.get("utc"))
        if not t or t >= until:
            continue
        last = (t, ev)
        if ev.get("kind") == "run_resumed":
            seg = t
        if ev.get("kind") == "run_complete":
            done = (t, ev)
    started = since <= t0
    if done and done[0] < since:
        return None  # completed before this window: its day already counted it
    if not started and not done and not (last and last[0] >= since):
        return None  # no event in this window
    if done:
        state, reason = "complete", None
    else:
        ev = last[1] if last else {}
        kind = str(ev.get("kind") or "")
        raw_reason = str(ev.get("reason") or "").strip()
        if kind.endswith("failed"):
            state, reason = "failed", raw_reason or kind
        elif kind == "run_stopped":
            is_fail = any(w in raw_reason.lower() for w in ("fail", "error", "refus", "timeout", "empty", "crash"))
            state = "failed" if is_fail else "stopped"
            reason = raw_reason or "stopped (reason unknown)"
        else:
            state, reason = "unknown", "stop reason unknown (no terminal event)"
    end = done[1] if done else {}
    t = t0 if started else (done or last)[0]
    return {"t": t, "anchor": seg, "started": started, "what": f"run {d.get('purpose')}", "id": d.get("run_id"),
            "job": d.get("job"), "detail": state, "reason": reason, "words": end.get("accepted_words") if done else None,
            "all_words": end.get("words") if done else None}


def attribute(items, procs, since=None):
    for it in items:
        it["proc"], it["how"] = None, "unattributed"
        for p in procs:
            calls = getattr(p, "value_calls", ())
            if any(t0 - SLACK <= x <= t1 + SLACK for t0, t1, _ in calls for x in {it["t"], it.get("anchor", it["t"])}):
                it["proc"], it["how"] = p, "inside its value-cli call"
                break
        if it["proc"] is None:
            seen = [(p.mentions[it["id"]], i, p) for i, p in enumerate(procs) if it["id"] in p.mentions]
            if seen:
                it["proc"], it["how"] = min(seen, key=lambda x: (x[0] or it["t"], x[1]))[2], "mentions the run id"
        anchor = it.get("anchor", it["t"])
        if it["proc"] is None and (since is None or anchor >= since):
            bgs = [(t, i, p) for i, p in enumerate(procs) for t, _ in getattr(p, "bg_value_calls", ()) if t <= anchor + SLACK]
            if bgs:
                it["proc"], it["how"] = max(bgs, key=lambda x: (x[0], -x[1]))[2], "latest value-cli background cmd"
    return items


def summary(items):
    """One value phrase per process from its attributed items."""
    by = {}
    for it in items:
        if it["proc"] is None:
            continue
        s = by.setdefault(id(it["proc"]), {"opened": [], "closed": [], "runs": 0, "complete": 0,
                                           "failed": 0, "unknown": 0, "words": 0, "judged": 0})
        if it["what"] == "job open":
            s["opened"].append(it["job"])
        elif it["what"] == "job close":
            s["closed"].append(f"{it['job']} {it['detail']}")
        else:
            s["runs"] += 1
            if it["detail"] == "complete":
                s["complete"] += 1
            elif it["detail"] in ("failed", "stopped"):
                s["failed"] += 1
            else:
                s["unknown"] += 1
            if it["words"] is not None:
                s["judged"] += 1
                s["words"] += it["words"]
    return by
