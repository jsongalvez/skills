"""Spend for digest.py: usage ledgers joined to processes, and plan quota readings.

Usage ledger: JSONL, one row per model call: {"date", "role": main|subagent|compactor,
"session", "runId"?, "provider", "model", "usage": {"totalTokens", "cost": {"total"}}}.
Join: a subagent row's runId is the helper record id; a main row's session is the id in
the session log's header; a compactor row (or any row left over) becomes its own process.

Quota readings: JSONL {"kind": "reading", "service", "ts", "windows": {name: {"percent"}}}
(quota-ntfy). A process's quota points are its list $ on a provider over that provider's
day list $, times the rise of the service's weekly percent over the window.
"""
import collections
import glob
import json
import os

from digest_logs import Proc, short, ts_of

SERVICE = {"anthropic": "claude", "opencode-go": "go", "openai-codex": "plus"}


def load_usage(globs, since, until):
    rows, files = [], []
    for g in globs:
        for path in sorted(glob.glob(os.path.expanduser(g), recursive=True)):
            files.append(path)
            with open(path, encoding="utf-8", errors="replace") as fh:
                for raw in fh:
                    try:
                        d = json.loads(raw)
                    except ValueError:
                        continue
                    t = ts_of(d.get("date")) if isinstance(d, dict) else None
                    if not t or not since <= t < until:
                        continue
                    u = d.get("usage") or {}
                    rows.append({"t": t, "file": path, "role": d.get("role") or "?", "session": d.get("session"),
                                 "run": d.get("runId"), "key": f'{d.get("provider") or "-"}/{d.get("model") or "-"}',
                                 "provider": d.get("provider") or "-", "tokens": int(u.get("totalTokens") or 0),
                                 "cost": float((u.get("cost") or {}).get("total") or 0)})
    return rows, files


def row_key(r):
    if r["role"] == "subagent" and r["run"]:
        return ("run", r["run"])
    if r["role"] == "main":
        return ("main", r["session"])
    return (r["role"], r["session"])


def join(procs, rows, recs_by_id):
    """Attach rows to procs; return extra Procs for rows no log process claims."""
    groups = collections.defaultdict(list)
    for r in rows:
        groups[row_key(r)].append(r)
    for p in procs:
        key = ("run", p.rec.get("id")) if p.rec else ("main", p.sid)
        p.usage = groups.pop(key, [])
    lead = {p.sid: p for p in procs if p.sid and not p.rec}
    extra = []
    for (role, ident), rs in sorted(groups.items(), key=lambda kv: -sum(r["tokens"] for r in kv[1])):
        rec = recs_by_id.get(ident) if role == "run" else None
        if rec is None and role == "run":
            path = os.path.join(os.path.dirname(rs[0]["file"]), "runs", f"{ident}.optchat.json")
            try:
                rec = json.load(open(path))
            except (OSError, ValueError):
                rec = None
        owner = lead.get(ident)
        p = Proc(rs[0]["file"], f"compactor of session {str(ident)[:8]}" + (" (the lead)" if owner else "")
                 if role == "compactor" else f"usage only: {role} {ident} (no session log in window)")
        p.rec, p.usage = rec, rs
        if rec and rec.get("sessionFile"):
            p.path = rec["sessionFile"]
        if rec:
            p.kind = f"usage only: helper {ident} ({rec.get('state')}; log not scanned)"
            p.brief = (0, rec.get("task") or "")
            p.final = (0, rec.get("report") or "")
        for r in rs:
            p.first, p.last = min(p.first or r["t"], r["t"]), max(p.last or r["t"], r["t"])
        extra.append(p)
    return extra


def link_children(procs):
    """Join each child to the process that started it, from its helper record's parentSession.
    Metadata only: each row keeps its own usage rows, so no token or $ is counted twice."""
    by_sid = {p.sid: p for p in procs if p.sid}
    for p in procs:
        p.parent_sid = (p.rec or {}).get("parentSession") or p.parent_sid
        parent = by_sid.get(p.parent_sid)
        if parent is not None and parent is not p:
            p.parent = parent
            parent.children.append(p)


RESEND_S = 1800  # a near-identical brief sent this soon after an unanswered one is its replacement


def link_resends(procs):
    """An unanswered request often comes back as a near-identical brief in a new session (retro 2026-11-30
    N30-3: P3 had no answer, P2 answered the repost three minutes later). Link the two so the stop shows its
    replacement instead of the owner having to reconstruct it. The stop reason itself stays unknown."""
    import difflib
    norm = lambda p: " ".join(str(p.brief[1]).split()) if p.brief else ""
    def same_brief(a, b):
        if len(a) > 600 and len(b) > 600:
            return difflib.SequenceMatcher(None, a[-500:], b[-500:]).ratio() >= 0.9
        return difflib.SequenceMatcher(None, a[:500], b[:500]).ratio() >= 0.9
    claimed = set()
    for p in sorted(procs, key=lambda q: q.first or 0 if q.first else q.path):
        p.resent_as = None
        if not p.brief or not p.first or disposition(p) is None:
            continue
        np = norm(p)
        later = [q for q in procs if q is not p and id(q) not in claimed and q.brief and q.first
                 and disposition(q) is None and 0 <= (q.first - p.first).total_seconds() <= RESEND_S
                 and same_brief(np, norm(q))]
        if later:
            pick = min(later, key=lambda q: q.first)
            p.resent_as = pick
            claimed.add(id(pick))


def unmetered(p):
    """True when a process produced turns or an answer but no usage was recorded for it: its cost
    is unknown, not zero (N25-6: Sol and Antigravity child outputs printed as $0)."""
    return p.spend[0] == 0 and bool(p.turns or (p.final and str(p.final[1]).strip()))


def disposition(p):
    """'stopped/no-outcome' for a session or helper with a brief but no final answer, else None."""
    if p.cwd is None and not p.rec:
        return None  # usage-only ledger rows (compactor) have no brief to answer
    if (p.final and str(p.final[1]).strip()) or p.after or (p.rec or {}).get("state") == "running":
        return None  # answered, or still going past the window: no disposition yet
    return "stopped/no-outcome"


def spend(p):
    """(tokens, $, {provider/model: [tokens, $, calls]}, source) of one process."""
    if p.usage:
        by = collections.defaultdict(lambda: [0, 0.0, 0])
        for r in p.usage:
            s = by[r["key"]]
            s[0] += r["tokens"]; s[1] += r["cost"]; s[2] += 1
        return sum(r["tokens"] for r in p.usage), sum(r["cost"] for r in p.usage), dict(by), "usage"
    return p.tokens, p.cost, dict(p.log_spend), "session log (not in usage.jsonl)"


def load_quota(path, since, until):
    """service -> {start, end: (ts, windows), rise, drops, n} from the readings file."""
    by = collections.defaultdict(list)
    try:
        fh = open(os.path.expanduser(path), encoding="utf-8", errors="replace")
    except (OSError, TypeError):
        return None
    with fh:
        for raw in fh:
            try:
                d = json.loads(raw)
            except ValueError:
                continue
            t = ts_of(d.get("ts"))
            if d.get("kind") == "reading" and t and t < until:
                by[d.get("service")].append((t, d.get("windows") or {}))
    out = {}
    for svc, rs in by.items():
        rs.sort(key=lambda x: x[0])
        before = [r for r in rs if r[0] <= since]
        inside = [r for r in rs if r[0] > since]
        if not inside:
            continue
        seq = before[-1:] + inside
        rise = drops = 0.0
        for (_, a), (_, b) in zip(seq, seq[1:]):
            pa, pb = (a.get("weekly") or {}).get("percent"), (b.get("weekly") or {}).get("percent")
            if pa is None or pb is None:
                continue
            rise += max(pb - pa, 0)
            drops += pb < pa
        out[svc] = {"start": seq[0], "end": seq[-1], "rise": rise, "drops": int(drops), "n": len(inside)}
    return out


def quota_lines(quota, path, provider_cost):
    if quota is None:
        return [f"No quota readings file at `{short(path)}`: plan quota is not recorded for this window."]
    lines = []
    for prov, cost in sorted(provider_cost.items(), key=lambda kv: -kv[1]):
        svc = SERVICE.get(prov)
        q = quota.get(svc) if svc else None
        if not q:
            if prov == "antigravity" and cost == 0.0:
                lines.append("- antigravity: no plan quota or $ cost reconciled (reported tokens only).")
            else:
                lines.append(f"- {prov}: no readings in the window" + ("" if svc else " (no plan service mapped)")
                             + f"; list ${cost:.2f}.")
            continue
        (t0, w0), (t1, w1) = q["start"], q["end"]
        wins = ", ".join(f"{k} {(w0.get(k) or {}).get('percent', '?')}→{(w1.get(k) or {}).get('percent', '?')}%"
                         for k in sorted(set(w0) | set(w1)))
        per = f"${cost / q['rise']:.2f} list per weekly pt" if q["rise"] else "no weekly rise"
        lines.append(f"- {prov} ({svc}): {t0:%m-%d %H:%M} → {t1:%m-%d %H:%M} UTC: {wins}; weekly rise "
                     f"+{q['rise']:.0f} pts over {q['n']} readings ({q['drops']} drops/resets); list ${cost:.2f}, {per}.")
    lines.append("Readings cover the whole plan account (any harness, other profiles), not only these logs; "
                 "a process's quota pts = its list $ on that provider / the provider's day list $ × the weekly rise.")
    return lines


def quota_points(by_model, provider_cost, quota):
    """Estimated weekly quota points per service for one process's spend."""
    pts = collections.Counter()
    for key, (_, cost, _) in by_model.items():
        prov = key.split("/", 1)[0]
        q = (quota or {}).get(SERVICE.get(prov))
        if q and provider_cost.get(prov):
            pts[SERVICE[prov]] += cost / provider_cost[prov] * q["rise"]
    return pts
