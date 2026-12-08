#!/usr/bin/env python3
"""Lossless message-level dedupe of multi-turn agent traces whose turns resend the cumulative history.

usage: evals/trace_dedupe.py INPUT.jsonl [--out DEDUPED.jsonl] [--stats]
       evals/trace_dedupe.py --reconstruct DEDUPED.jsonl [--out RECORDS.jsonl]

Each record's `messages` (else `conversation`) list is replaced, at the same key position, by `message_refs`:
ordered content-addressed ids into one table, plus `message_refs_key` naming the original key. Ids hash the
exact JSON text (key order, 1 vs 1.0 vs true kept apart), so a message repeated in one list stays repeated:
order and multiplicity are preserved, and genuine repeated identical actions are never merged.
Output line 1 is the table `{"__trace_dedupe_table__": {"version": 1, "messages": {id: message}}}`; a record
that is not an object or already uses a reserved key is stored verbatim as `{"__trace_dedupe_raw__": record}`.
reconstruct(dedupe(records)) == records, key order included.
"""
import argparse, hashlib, json, sys

TABLE, RAW = "__trace_dedupe_table__", "__trace_dedupe_raw__"
REFS, REFS_KEY = "message_refs", "message_refs_key"
LIST_KEYS = ("messages", "conversation")
RESERVED = {TABLE, RAW, REFS, REFS_KEY}
VERSION = 1


def _dump(obj):
    # Escape U+2028/U+2029 so JSONL lines never break on line-separator codepoints.
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def _intern(msg, table, by_text):
    text = _dump(msg)
    if text in by_text:
        return by_text[text]
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    for n in range(16, 65, 8):  # lengthen on a (vanishingly rare) prefix clash so ids stay unique
        mid = "m" + digest[:n]
        if mid not in table:
            break
    else:  # identical full digest with different text cannot happen with sha256 in practice
        raise ValueError("sha256 collision in message table")
    table[mid] = msg
    by_text[text] = mid
    return mid


def dedupe(records):
    """records: list of JSON values -> (table {id: message}, deduped records)."""
    table, by_text, out = {}, {}, []
    for rec in records:
        if not isinstance(rec, dict) or RESERVED & set(rec):
            out.append({RAW: rec})
            continue
        key = next((k for k in LIST_KEYS if isinstance(rec.get(k), list)), None)
        if key is None:
            out.append(rec)
            continue
        new = {}
        for k, v in rec.items():
            if k == key:
                new[REFS] = [_intern(m, table, by_text) for m in v]
            else:
                new[k] = v
        new[REFS_KEY] = key
        out.append(new)
    return table, out


def reconstruct(table, deduped):
    out = []
    for rec in deduped:
        if isinstance(rec, dict) and set(rec) == {RAW}:
            out.append(rec[RAW])
        elif isinstance(rec, dict) and REFS in rec:
            key = rec[REFS_KEY]
            out.append({(key if k == REFS else k): ([table[i] for i in v] if k == REFS else v)
                        for k, v in rec.items() if k != REFS_KEY})
        else:
            out.append(rec)
    return out


def to_lines(table, deduped):
    return [_dump({TABLE: {"version": VERSION, "messages": table}})] + [_dump(r) for r in deduped]


def from_lines(lines):
    rows = [json.loads(l) for l in lines if l.strip()]
    if not rows or not isinstance(rows[0], dict) or set(rows[0]) != {TABLE}:
        raise ValueError("not a trace_dedupe file: first line must be the message table")
    head = rows[0][TABLE]
    if head.get("version") != VERSION:
        raise ValueError(f"unsupported trace_dedupe version {head.get('version')!r}")
    return head["messages"], rows[1:]


def stats(records, table, deduped):
    raw = sum(len(_dump(r).encode("utf-8")) + 1 for r in records)
    small = sum(len(l.encode("utf-8")) + 1 for l in to_lines(table, deduped))
    refs = sum(len(r[REFS]) for r in deduped if isinstance(r, dict) and REFS in r)
    return dict(records=len(records), raw_bytes=raw, deduped_bytes=small,
                reduction_factor=round(raw / small, 4) if small else None, unique_messages=len(table),
                total_message_refs=refs, message_reduction_factor=round(refs / len(table), 4) if table else None)


def _read(path):
    # Split strictly on JSONL LF/CRLF delimiters (never str.splitlines, which splits on U+2028/U+2029/U+0085).
    with open(path, encoding="utf-8", newline="") as fh:
        return [line.rstrip("\r") for line in fh.read().split("\n")]


def _write(lines, path):
    data = "".join(l + "\n" for l in lines)
    if path:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(data)
    else:
        sys.stdout.write(data)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input", nargs="?", help="trace JSONL to dedupe")
    ap.add_argument("--reconstruct", metavar="DEDUPED", help="rebuild the original records from a deduped file")
    ap.add_argument("--out", help="output path (default: stdout)")
    ap.add_argument("--stats", action="store_true", help="print byte and message compression stats as JSON")
    a = ap.parse_args(argv)
    if bool(a.input) == bool(a.reconstruct):
        ap.error("give exactly one of INPUT or --reconstruct DEDUPED")
    if a.reconstruct:
        table, deduped = from_lines(_read(a.reconstruct))
        _write([_dump(r) for r in reconstruct(table, deduped)], a.out)
        return 0
    records = [json.loads(l) for l in _read(a.input) if l.strip()]
    table, deduped = dedupe(records)
    if reconstruct(table, deduped) != records:  # self-check: never write a lossy file
        raise SystemExit("trace_dedupe: round-trip mismatch; nothing written")
    _write(to_lines(table, deduped), a.out)
    if a.stats:
        print(json.dumps(stats(records, table, deduped)), file=sys.stdout if a.out else sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
