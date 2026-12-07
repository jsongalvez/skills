"""Markdown sections and process rows for digest.py; counts only, no judgement."""
import collections
import statistics

from digest_logs import scrub, short
from digest_spend import disposition, quota_points, unmetered

MSG_CHARS = 1200  # per user message; longer ones are cut with …


def spend_section(procs, rows, ufiles, names):
    led_t, led_c = sum(r["tokens"] for r in rows), sum(r["cost"] for r in rows)
    joined = sum(sum(r["tokens"] for r in p.usage) for p in procs if p.cwd is not None)
    own = sum(sum(r["tokens"] for r in p.usage) for p in procs if p.cwd is None)
    logonly = [p for p in procs if not p.usage]
    lo_t, lo_c = sum(p.spend[0] for p in logonly), sum(p.spend[1] for p in logonly)
    out = ["## Spend", "",
           f"Usage ledgers ({', '.join(short(f) for f in ufiles) or 'none'}): {len(rows):,} calls in the window, "
           f"{led_t:,} tokens, ${led_c:.2f} list.",
           f"Digest: {joined:,} joined to session logs + {own:,} on their own rows (compactor, no log) = "
           f"{joined + own:,} (ledger sum minus digest: {led_t - joined - own:,}); plus {lo_t:,} tokens, "
           f"${lo_c:.2f} from {len(logonly)} session logs absent from the ledgers = {joined + own + lo_t:,} total.", ""]
    role = collections.defaultdict(lambda: [0, 0.0, 0])
    model = collections.defaultdict(lambda: [0, 0.0, 0, set()])
    for r in rows:
        s = role[r["role"]]; s[0] += r["tokens"]; s[1] += r["cost"]; s[2] += 1
        m = model[r["key"]]; m[0] += r["tokens"]; m[1] += r["cost"]; m[2] += 1; m[3].add(r["role"])
    for p in logonly:
        for key, (t, c, n) in p.spend[2].items():
            m = model[key]; m[0] += t; m[1] += c; m[2] += n; m[3].add("unmetered" if unmetered(p) else "log-only")
    out.append("By role (ledger): " + "; ".join(f"{k} {v[0]:,} tokens ${v[1]:.2f} {v[2]:,} calls"
                                                for k, v in sorted(role.items(), key=lambda kv: -kv[1][0])))
    out += ["", "| provider/model | roles | calls | tokens | list $ |", "|---|---|---|---|---|"]
    for k, v in sorted(model.items(), key=lambda kv: -kv[1][0]):
        out.append(f"| {k} | {'/'.join(sorted(v[3]))} | {v[2]:,} | {v[0]:,} | {v[1]:.2f} |")
    return out


def child_lines(procs, names):
    """Unmetered and no-outcome processes, named once so a zero is never read as free or done."""
    um = [names[id(p)] for p in procs if unmetered(p)]
    no = [names[id(p)] for p in procs if disposition(p)]
    kids = [p for p in procs if p.parent_sid]
    out = []
    if um:
        out.append(f"Unmetered (turns or an answer, no usage recorded; cost unknown, not $0): {', '.join(um)}.")
    if no:
        out.append(f"Stopped/no-outcome (brief, no final answer): {', '.join(no)}.")
    if kids:
        joined = sum(p.parent is not None for p in kids)
        out.append(f"Child processes {len(kids)}: {joined} joined to their parent's row, {len(kids) - joined} "
                   "with a parent outside the window; each child's spend is on its own row only.")
    return ([""] + out) if out else []


def joins(p, names):
    bits = []
    if p.parent is not None:
        bits.append(f"child of {names[id(p.parent)]}")
    elif p.parent_sid:
        bits.append(f"child of session {str(p.parent_sid)[:8]} (not in window)")
    if getattr(p, "resent_as", None) is not None:
        bits.append(f"brief re-sent as {names.get(id(p.resent_as), '?')} (stop reason unknown)")
    if p.children:
        bits.append("children " + ", ".join(names[id(c)] for c in p.children) + " (spend on their rows)")
    return bits


BATCH_MIN = 3  # the same opening in this many logs = one batch of briefs, not human turns
BRIEF_CHARS = 400  # only messages this long can be batch briefs; short replies ("yes", "continue") stay turns


def users_section(users, budget=None):
    """Human turns one per line; briefs sent with the same opening to BATCH_MIN+ logs (evaluator or
    helper fan-outs) one line per batch (retro 2026-12-03 D03-4: 60 judge briefs pushed spend,
    outcomes and skills past the cap). Over budget chars: shorter messages, then the newest are cut."""
    users = sorted(users, key=lambda u: u[0])
    groups = collections.defaultdict(list)
    for u in users:
        if len(u[3]) >= BRIEF_CHARS:
            groups[" ".join(u[3].split())[:80]].append(u)
    batches = [g for g in groups.values() if len(g) >= BATCH_MIN and len({u[1] for u in g}) >= BATCH_MIN]
    in_batch = {id(u) for g in batches for u in g}
    human = [u for u in users if id(u) not in in_batch]
    head = [f"## The user's messages ({len(human)} turns, verbatim, redacted; plus {sum(map(len, batches))} "
            f"briefs in {len(batches)} batches sent to {BATCH_MIN}+ logs with the same opening)", ""]
    blines = [f"- {g[0][0]:%H:%M}–{g[-1][0]:%H:%M} batch: {len(g)} briefs in {len({u[1] for u in g})} logs "
              f"(fan-out, not human turns), first `{short(g[0][1])}:{g[0][2]}`: {scrub(g[0][3], 300)}" for g in batches]
    if not users:
        return head + ["None in the chat logs for this window."]
    for chars in (MSG_CHARS, 400, 160):
        lines = [f"- {t:%H:%M} `{short(path)}:{n}`: {scrub(text, chars)}" for t, path, n, text in human]
        if budget is None or sum(len(x) + 1 for x in head + blines + lines) <= budget:
            return head + blines + lines
    kept = []
    for x in lines:
        if sum(len(y) + 1 for y in head + blines + kept + [x]) > budget - 80:
            break
        kept.append(x)
    return head + blines + kept + [f"- … {len(lines) - len(kept)} later turns cut to fit the digest; read the chat logs"]


def value_section(items, lake, names, cite):
    if items is None:
        return ["## Value records", "", f"No value lake at `{lake}`: jobs and accepted words not recorded."]
    words = sum(it["words"] or 0 for it in items)
    closed = [f"{it['job']} {it['detail']}" for it in items if it["what"] == "job close"]
    runs = [it for it in items if it["what"].startswith("run")]
    n_ok = sum(it["detail"] == "complete" for it in runs)
    n_fail = sum(it["detail"] in ("failed", "stopped") for it in runs)
    n_unk = sum(it["detail"] not in ("complete", "failed", "stopped") for it in runs)
    out = ["## Value records (lake)", "",
           f"Jobs opened {sum(it['what'] == 'job open' for it in items)}, closed {len(closed)}"
           f"{' (' + ', '.join(closed) + ')' if closed else ''}; runs started {sum(it.get('started', True) for it in runs)}, "
           f"complete {n_ok}, failed/stopped {n_fail}, unknown {n_unk} (by completion time; "
           f"{sum(it['detail'] == 'complete' and not it.get('started', True) for it in runs)} started before the window); "
           f"accepted English words {words:,} (sum over judge runs completed in the window; a re-judged chapter counts again).", ""]
    groups = {}
    for it in items:
        who = f"{names[id(it['proc'])]} ({it['how']})" if it["proc"] else "no process (unattributed)"
        if it["what"].startswith("job"):
            out.append(f"- {it['t']:%H:%M} {it['what']} {it['id']} {it['detail']} → {who}")
            continue
        g = groups.setdefault((it["what"], it["job"], who), [it["t"], it["t"], 0, 0, 0, 0, 0, 0, it["id"], []])
        g[1] = it["t"]; g[2] += 1
        if it["detail"] == "complete":
            g[3] += 1
        elif it["detail"] in ("failed", "stopped"):
            g[4] += 1
            g[9].append(f"{it['id']} {it['detail']}: {scrub(it.get('reason') or 'unknown', 80)}")
        else:
            g[5] += 1
            g[9].append(f"{it['id']} unknown: {scrub(it.get('reason') or 'stop reason unknown', 80)}")
        g[6] += it["words"] or 0; g[7] += it.get("all_words") or 0 if it["words"] is not None else 0
    for (what, job, who), (t0, t1, n, ok, fail, unk, acc, judged, rid, non_ok) in sorted(groups.items(), key=lambda kv: kv[1][0]):
        words = f", accepted {acc:,}/{judged:,} judged words" if judged else ""
        extra = (f", {fail} failed/stopped" if fail else "") + (f", {unk} unknown" if unk else "")
        notes = f" [non-complete: {'; '.join(non_ok[:4])}{' …' if len(non_ok) > 4 else ''}]" if non_ok else ""
        out.append(f"- {t0:%H:%M}–{t1:%H:%M} {what} ×{n} ({ok} complete{extra}{words}) [{job or '-'}], first {rid} → {who}{notes}")
    return out


def errors_section(procs, names):
    kinds = collections.defaultdict(list)
    for p in procs:
        for t, n, kind, _ in p.errs:
            kinds[kind].append(f"{names[id(p)]}:{n} {t:%H:%M}")
    out = ["## Errors by kind (failed tool results)", ""]
    for kind, hits in sorted(kinds.items(), key=lambda kv: -len(kv[1])):
        out.append(f"- {kind} ×{len(hits)}: {', '.join(hits[:12])}{' …' if len(hits) > 12 else ''}")
    return out if kinds else out + ["None."]


def repeats(p):
    out = []
    for cmd, hits in sorted(p.cmds.items(), key=lambda kv: -len(kv[1]))[:3]:
        if len(hits) < 3:
            break
        steps = [(b[0] - a[0]).total_seconds() for a, b in zip(hits, hits[1:]) if a[0] and b[0]]
        every = f", median {statistics.median(steps):.0f} s apart" if steps else ""
        out.append(f"×{len(hits)}{every} from `:{hits[0][1]}`: {scrub(cmd, 90)}")
    return out


def ending(p):
    rec = p.rec or {}
    guide = [g.get("text", "") for g in rec.get("guidance") or []]
    if p.cwd is None and not rec:
        return f"usage rows run {p.first:%H:%M}–{p.last:%H:%M}"
    bits = [f"record state {rec['state']}" if rec else ("continues past the window" if p.after else "log ends in window")]
    restarts = sum("restarted" in g for g in guide)
    if restarts:
        bits.append(f"restarted and resumed ×{restarts}")
    if guide:
        bits.append(f"guidance messages {len(guide)}")
    stops = [g for g in guide if g.lower().startswith(("cancel", "stop"))]
    if stops:
        bits.append(f"{len(stops)} begin with stop/cancel (first: {scrub(stops[0], 70)})")
    last = f"; last line `:{p.lastline[0]}`: {scrub(p.lastline[1], 160)}" if p.lastline else ""
    return ", ".join(bits) + (f", last entry {p.last:%H:%M}" if p.last else "") + last


def proc_block(p, i, total, cite, quota, prov_cost, val, names=None):
    tokens, cost, by, src = p.spend
    flags = (["unmetered"] if unmetered(p) else []) + ([disposition(p)] if disposition(p) else [])
    flags += joins(p, names or {})
    tag = f" [{'; '.join(flags)}]" if flags else ""
    money = "unmetered (no usage recorded; cost unknown)" if unmetered(p) else f"{tokens:,} tokens ({src}), ${cost:.2f}"
    pts = quota_points(by, prov_cost, quota)
    qp = "; ".join(f"≈{v:.1f} {k} weekly pts" for k, v in pts.items()) or "no quota estimate"
    state = (p.rec or {}).get("state")
    wall = (p.last - p.first).total_seconds() / 60 if p.first else 0
    model = ", ".join(by) or "-"
    if p.thinking:
        model += " (" + "/".join(sorted(p.thinking)) + ")"
    v = val or {}
    run_bits = ""
    if val:
        st_parts = []
        if v.get("failed"):
            st_parts.append(f"{v['failed']} failed")
        if v.get("unknown"):
            st_parts.append(f"{v['unknown']} unknown")
        st_str = (f", {v.get('complete', 0)} complete, " + ", ".join(st_parts)) if st_parts else ""
        run_bits = (f"; lake: opened {', '.join(v['opened']) or '-'}; closed {', '.join(v['closed']) or '-'}; "
                    f"runs {v['runs']}{st_str} (judged {v['judged']}, accepted words {v['words']:,})")
    lake_bits = run_bits
    files = len({w for _, w in p.writes})
    span = f"{p.first:%H:%M}–{p.last:%H:%M}" if p.first else "no timestamps"
    line = (f"- P{i} {p.kind}{tag} `{cite(p)}` {span}, {wall:.0f} min, {money}, {qp}, {model}; commits {p.commits}, pushed {p.pushes}"
            f"{f' ({len(p.unlanded)} attempts no landing seen)' if p.unlanded else ''}, files {files}{lake_bits}; "
            f"errors {len(p.errs)}; "
            f"ended: {ending(p)}")
    if tokens < total / 200 and state in (None, "completed") and not p.errs and not p.unlanded and not flags:
        return line, line
    ms, ln, tool = p.longest
    when = f"{p.first:%m-%d %H:%M}–{p.last:%H:%M} UTC" if p.first else "no timestamps"
    spent = ("unmetered: turns or an answer but no usage recorded, cost unknown (not $0)" if unmetered(p) else
             f"{tokens:,} tokens ({100 * tokens / (total or 1):.1f}%), ${cost:.2f} list")
    out = [f"## P{i} {p.kind}{tag}: `{cite(p)}`",
           f"{when}, {wall:.0f} min; cwd {short(p.cwd or '-')}; {model}",
           f"spend ({src}): {spent}; {qp}; by model: "
           + "; ".join(f"{k} {n} calls" if unmetered(p) else f"{k} {t:,} tok ${c:.2f} {n} calls"
                       for k, (t, c, n) in by.items())
           + (f"; session log itself says {p.tokens:,} tokens" if p.usage and p.cwd and p.tokens != tokens else "")]
    if p.cwd is not None:
        tools = ", ".join(f"{k} {n}" for k, n in p.tools.most_common(6)) or "none"
        out.append(f"turns {p.turns}; tool calls: {tools}; blocked in tools {p.blocked_ms / 60000:.0f} min "
                   f"(longest {ms / 1000:.0f} s, {tool} `:{ln}`); messages after the brief {p.human}")
    writes = ", ".join(f"`{short(w)}`:{n}" for n, w in p.writes[:4])
    miss = ", ".join(f"{a[1]} `:{a[0]}`" for a in p.unlanded[:4]) + (" …" if len(p.unlanded) > 4 else "")
    out.append(f"value: commits {p.commits}, pushed {p.pushes} (landed per git output or history)"
               + (f"; attempts with no landing seen (refused, masked or quiet): {miss}" if p.unlanded else "")
               + f"; files written {files}"
               + (f" ({writes}{' …' if len(p.writes) > 4 else ''})" if writes else "") + lake_bits)
    rep = repeats(p)
    if rep or p.sleeps or p.gaps:
        big = max(p.gaps) if p.gaps else None
        out.append("repeats: " + ("; ".join(rep) or "none ×3+") + f"; sleeps {len(p.sleeps)} totalling "
                   f"{sum(p.sleeps):.0f} s; waits ≥2 min {len(p.gaps)}, {sum(g for g, _ in p.gaps) / 60:.0f} min"
                   + (f", longest {big[0] / 60:.0f} min before `:{big[1]}`" if big else ""))
    if p.errs:
        kinds = collections.defaultdict(list)
        for t, n, k, _ in p.errs:
            kinds[k].append(f"{t:%H:%M} `:{n}`")
        out.append("errors: " + "; ".join(f"{k} ×{len(h)} ({', '.join(h[:4])}{' …' if len(h) > 4 else ''})"
                                         for k, h in kinds.items()))
    out.append("ended: " + ending(p))
    rep_text = (p.rec or {}).get("report") or ""
    if rep_text and p.cwd is not None and not (p.final and scrub(p.final[1], 150) == scrub(rep_text, 150)):
        out.append(f"record report: {scrub(p.rec['report'], 200)}")
    if p.brief:
        out.append(f"brief `:{p.brief[0]}`: {scrub(p.brief[1], 220)}")
    if p.final:
        out.append(f"final `:{p.final[0]}`: {scrub(p.final[1], 260)}")
    return "\n".join(out) + "\n", line


KEEP_FULL = 10  # the largest spenders keep their full rows until every smaller row is gone (D03-4)


def fit(head, blocks, tail, cap):
    """Head always; process rows by spend. Over the cap: shorten lowest-spend full rows to one-liners
    (the KEEP_FULL largest last), drop the background list, then drop lowest-spend one-liners."""
    body = [b[0] for b in blocks]
    text = lambda: "\n".join([head] + body + ([tail] if tail else [])) + "\n"
    over = lambda: len(text()) > cap - 120
    cut = []
    short_n = dropped = 0
    for k in range(len(body) - 1, KEEP_FULL - 1, -1):
        if not over():
            break
        if body[k] != blocks[k][1]:
            body[k] = blocks[k][1]
            short_n += 1
    if tail and over():
        tail = ""
        cut.append("background command list")
    while len(body) > KEEP_FULL and over():
        body.pop()
        dropped += 1
    for k in range(len(body) - 1, -1, -1):
        if not over():
            break
        if body[k] != blocks[k][1]:
            body[k] = blocks[k][1]
            short_n += 1
    while body and over():
        body.pop()
        dropped += 1
    if short_n:
        cut.insert(0, f"{short_n} lowest-spend rows shortened to one line")
    if dropped:
        cut.append(f"{dropped} lowest-spend rows dropped")
    out = text() + (f"\n… cut at --max-chars: {', '.join(cut)}\n" if cut else "")
    return out if len(out) <= cap else out[: cap - 40].rsplit("\n", 1)[0] + "\n… truncated at --max-chars\n"
