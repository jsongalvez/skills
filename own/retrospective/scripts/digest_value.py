"""Value records for digest.py: litmt job events and lake runs, joined to processes.

Lake layout (read-only): records/jobs/<job>/<seq>-<event>.json with "utc" (open/close;
close has "disposition"), and runs/<run_id>/run.json ("job", "purpose", "started_utc")
with events/NNNNNN.json, the last one "run_complete" with "accepted_words" for a judge run.

Join, mechanical, first rule that matches: (1) the record's time falls inside a litmt
shell call of the process (call to result, +5 s); (2) the process's commands or tool
output mention the run id (earliest mention wins); (3) the latest litmt background
command started before it. Each line says which rule joined it.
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
        try:
            d = json.load(open(path))
        except (OSError, ValueError):
            continue
        t = ts_of(d.get("started_utc"))
        if not t or not since <= t < until:
            continue
        evs = sorted(glob.glob(os.path.join(os.path.dirname(path), "events/*.json")))
        end = {}
        if evs:
            try:
                end = json.load(open(evs[-1]))
            except (OSError, ValueError):
                end = {}
        done = end.get("kind") == "run_complete"
        out.append({"t": t, "what": f"run {d.get('purpose')}", "id": d.get("run_id"), "job": d.get("job"),
                    "detail": "complete" if done else "incomplete", "words": end.get("accepted_words") if done else None,
                    "all_words": end.get("words") if done else None})
    out.sort(key=lambda x: x["t"])
    return out


def attribute(items, procs):
    for it in items:
        it["proc"], it["how"] = None, "unattributed"
        for p in procs:
            if any(t0 - SLACK <= it["t"] <= t1 + SLACK for t0, t1, _ in p.litmt):
                it["proc"], it["how"] = p, "inside its litmt call"
                break
        if it["proc"] is None:
            seen = [(p.mentions[it["id"]], i, p) for i, p in enumerate(procs) if it["id"] in p.mentions]
            if seen:
                it["proc"], it["how"] = min(seen, key=lambda x: (x[0] or it["t"], x[1]))[2], "mentions the run id"
        if it["proc"] is None:
            bgs = [(t, i, p) for i, p in enumerate(procs) for t, _ in p.bg_litmt if t <= it["t"]]
            if bgs:
                it["proc"], it["how"] = max(bgs, key=lambda x: (x[0], -x[1]))[2], "latest litmt background cmd"
    return items


def summary(items):
    """One value phrase per process from its attributed items."""
    by = {}
    for it in items:
        if it["proc"] is None:
            continue
        s = by.setdefault(id(it["proc"]), {"opened": [], "closed": [], "runs": 0, "words": 0, "judged": 0})
        if it["what"] == "job open":
            s["opened"].append(it["job"])
        elif it["what"] == "job close":
            s["closed"].append(f"{it['job']} {it['detail']}")
        else:
            s["runs"] += 1
            if it["words"] is not None:
                s["judged"] += 1
                s["words"] += it["words"]
    return by
