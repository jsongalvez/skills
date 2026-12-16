#!/usr/bin/env python3
"""decision-adapter: budget-guarded yes/no triage through Gemini Decision 1.

Model: `gemini-decision-1` via the Decisions API
(https://ai.google.dev/gemini-api/docs/models/gemini-decision-1). One POST per item to
<endpoint> with {"model", "input", "questions": {key: {"type": "noul", "instructions"}}};
each answer returns a calibrated yes-probability (`noul`, 0.01..0.99) and `confidence`.

Two stages, in order:
  1. Deterministic local checks (free, no network): empty/too-short text -> NO,
     duplicate text -> NO, --reject-regex -> NO, --accept-regex -> YES.
  2. Narrow yes/no model questions for the items left over.

Budget guard ($0 by default):
  - Dry run is the default. It prints the exact request payloads plus the estimated input
    tokens and makes no network call. Pass --live to send.
  - --live needs GEMINI_API_KEY and refuses to start if the estimate exceeds
    --max-input-tokens (default 50000) or the model question count exceeds
    --max-questions (default 50; API max 1000 per request). During a live run it also
    stops once reported usage reaches the token cap; unsent items get NOT_RUN_BUDGET.
  - Caps bound spend; they do not prove the key's project is on the free tier.

Verdicts: YES (p > band high), NO (p < band low), ESCALATE_FRONTIER (p inside
--abstain-band, default 0.35..0.65: hand to a frontier model or a person instead of
trusting a noisy score), ERROR, NOT_RUN_BUDGET.

Input: JSONL (file or -). Text comes from --text-field (default `text`); when absent it is
built from title/note/excerpt/url, so a seed_intake.py queue works directly.
Output: one JSON line per item to stdout or --out. Stdlib only; Python 3.9+.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

MODEL = "gemini-decision-1"
ALLOWED_ORIGIN = "https://generativelanguage.googleapis.com"
ENDPOINT = f"{ALLOWED_ORIGIN}/v1beta/decisions"
API_MAX_QUESTIONS = 1000
API_MAX_INPUT_TOKENS = 262144
# Verified conservative upper bound: every BPE token consumes >= 1 UTF-8 byte of serialized JSON
# plus fixed protocol/template framing overhead.
REQUEST_OVERHEAD_TOKENS = 64
TIMEOUT = 60


class BudgetError(RuntimeError):
    pass


def parse_band(spec: str) -> tuple[float, float]:
    m = re.fullmatch(r"\s*([0-9]*\.?[0-9]+)\s*(?:\.\.|,|-)\s*([0-9]*\.?[0-9]+)\s*", spec or "")
    if not m:
        raise argparse.ArgumentTypeError(f"abstain band must look like 0.35..0.65, got {spec!r}")
    lo, hi = float(m.group(1)), float(m.group(2))
    if not (0.0 <= lo <= hi <= 1.0):
        raise argparse.ArgumentTypeError(f"abstain band needs 0 <= low <= high <= 1, got {spec!r}")
    return lo, hi


def estimate_tokens(text: str) -> int:
    """Conservative upper bound: 1 UTF-8 byte <= 1 token."""
    return len(text.encode("utf-8"))


def item_text(item: dict, field: str = "text") -> str:
    val = item.get(field)
    if isinstance(val, str):
        return val
    parts = [item.get(k) for k in ("title", "note", "excerpt", "url")]
    return "\n".join(p for p in parts if isinstance(p, str) and p.strip())


def item_key(item: dict, n: int) -> str:
    return str(item.get("id") or n)


def verdict_for(p: float, band: tuple[float, float]) -> str:
    lo, hi = band
    if p > hi:
        return "YES"
    if p < lo:
        return "NO"
    return "ESCALATE_FRONTIER"


def local_check(text: str, seen: set, min_chars: int, reject: re.Pattern | None,
                accept: re.Pattern | None) -> tuple[str, str] | None:
    """Deterministic decision (verdict, reason) or None when the model must decide."""
    stripped = text.strip()
    if len(stripped) < min_chars:
        return "NO", f"text shorter than {min_chars} char(s)"
    digest = hashlib.sha256(re.sub(r"\s+", " ", stripped).lower().encode("utf-8")).hexdigest()
    if digest in seen:
        return "NO", "duplicate text"
    seen.add(digest)
    if reject is not None and reject.search(text):
        return "NO", f"matched --reject-regex {reject.pattern!r}"
    if accept is not None and accept.search(text):
        return "YES", f"matched --accept-regex {accept.pattern!r}"
    return None


def build_payload(text: str, questions: dict[str, str], model: str = MODEL) -> dict:
    return {"model": model, "input": text,
            "questions": {k: {"type": "noul", "instructions": v} for k, v in questions.items()}}


def serialize_payload(payload: dict) -> bytes:
    """Canonical compact UTF-8 JSON bytes shared by token bounding and HTTP POST."""
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def estimate_payload_tokens(payload: dict) -> int:
    """Pre-send conservative upper bound: exact sent UTF-8 payload bytes + fixed framing allowance."""
    return REQUEST_OVERHEAD_TOKENS + len(serialize_payload(payload))


def plan(items: list[dict], questions: dict[str, str], *, text_field: str = "text",
         min_chars: int = 1, reject: str | None = None, accept: str | None = None,
         model: str = MODEL) -> dict:
    """Run local checks and build model requests. Pure; no network."""
    rej = re.compile(reject, re.I) if reject else None
    acc = re.compile(accept, re.I) if accept else None
    seen: set = set()
    local, requests = [], []
    for n, it in enumerate(items, 1):
        text = item_text(it, text_field)
        key = item_key(it, n)
        hit = local_check(text, seen, min_chars, rej, acc)
        if hit:
            verdict, reason = hit
            local.append({"id": key, "stage": "local",
                          "decisions": {q: {"verdict": verdict, "reason": reason} for q in questions}})
            continue
        payload = build_payload(text, questions, model)
        requests.append({"id": key, "payload": payload,
                         "estimated_input_tokens": estimate_payload_tokens(payload)})
    return {"local": local, "requests": requests,
            "estimated_input_tokens": sum(r["estimated_input_tokens"] for r in requests),
            "model_questions": len(requests) * len(questions)}


def check_caps(p: dict, n_questions: int, max_input_tokens: int, max_questions: int) -> list[str]:
    problems = []
    if n_questions > API_MAX_QUESTIONS:
        problems.append(f"{n_questions} questions per request exceeds API max {API_MAX_QUESTIONS}")
    if max_questions > API_MAX_QUESTIONS:
        problems.append(f"--max-questions {max_questions} exceeds API max {API_MAX_QUESTIONS}")
    if p["model_questions"] > max_questions:
        problems.append(f"{p['model_questions']} model questions exceed --max-questions {max_questions}")
    if p["estimated_input_tokens"] > max_input_tokens:
        problems.append(f"estimated {p['estimated_input_tokens']} input tokens exceed "
                        f"--max-input-tokens {max_input_tokens}")
    for r in p["requests"]:
        if r["estimated_input_tokens"] > API_MAX_INPUT_TOKENS:
            problems.append(f"item {r['id']} estimated {r['estimated_input_tokens']} tokens exceeds "
                            f"API input limit {API_MAX_INPUT_TOKENS}")
    return problems


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse redirects on authenticated requests so credentials never cross origins."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError(f"redirects disabled for authenticated endpoint (HTTP {code})")


def assert_official_endpoint(url: str) -> None:
    parts = urllib.parse.urlsplit(url)
    host = (parts.hostname or "").lower()
    port = parts.port
    if parts.scheme.lower() != "https" or host != "generativelanguage.googleapis.com" or port not in (None, 443):
        raise ValueError(f"live credentials are pinned to {ALLOWED_ORIGIN}; refused {url!r}")
    if parts.username or parts.password:
        raise ValueError("endpoint must not carry embedded credentials")


def post_json(url: str, payload: dict, api_key: str) -> dict:
    assert_official_endpoint(url)
    req = urllib.request.Request(url, data=serialize_payload(payload), method="POST",
                                 headers={"Content-Type": "application/json",
                                          "x-goog-api-key": api_key})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirectHandler)
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read(4 * 1024 * 1024).decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read(2000).decode("utf-8", errors="replace")
        e.close()
        raise RuntimeError(f"HTTP {e.code}: {detail}") from e


def run_live(p: dict, questions: dict[str, str], band: tuple[float, float], api_key: str,
             max_input_tokens: int, endpoint: str = ENDPOINT, sender=None) -> tuple[list[dict], int]:
    """Send planned requests. Returns (results, actual input tokens used)."""
    sender = sender or post_json
    used = 0
    results = []
    for r in p["requests"]:
        if used + r["estimated_input_tokens"] > max_input_tokens:
            results.append({"id": r["id"], "stage": "model", "decisions": {
                q: {"verdict": "NOT_RUN_BUDGET",
                    "reason": f"used {used} of {max_input_tokens} input tokens"} for q in questions}})
            continue
        try:
            resp = sender(endpoint, r["payload"], api_key)
            usage = resp.get("usage") or {}
            used += int(usage.get("total_input_tokens") or r["estimated_input_tokens"])
            answers = resp.get("answers") or {}
            decisions = {}
            for q in questions:
                ans = answers.get(q)
                if not isinstance(ans, dict) or not isinstance(ans.get("noul"), (int, float)):
                    decisions[q] = {"verdict": "ERROR", "reason": f"no noul answer for {q!r}"}
                    continue
                pr = float(ans["noul"])
                decisions[q] = {"verdict": verdict_for(pr, band), "p": pr,
                                "confidence": ans.get("confidence")}
            results.append({"id": r["id"], "stage": "model", "decisions": decisions})
        except Exception as e:  # one failed request never hides the others
            used += r["estimated_input_tokens"]  # count it: the API may have billed it
            results.append({"id": r["id"], "stage": "model", "decisions": {
                q: {"verdict": "ERROR", "reason": f"{type(e).__name__}: {e}"[:400]} for q in questions}})
    return results, used


def load_items(src: str) -> list[dict]:
    fh = sys.stdin if src == "-" else open(src, encoding="utf-8")
    try:
        items = []
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise SystemExit(f"decision-adapter: {src}:{n}: invalid JSON: {e}")
            items.append(obj if isinstance(obj, dict) else {"text": str(obj)})
        return items
    finally:
        if fh is not sys.stdin:
            fh.close()


def load_questions(pairs: list[str] | None, path: str | None) -> dict[str, str]:
    qs: dict[str, str] = {}
    if path:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise SystemExit("decision-adapter: --questions-file must be a JSON object {key: instructions}")
        for k, v in data.items():
            qs[str(k)] = v if isinstance(v, str) else str((v or {}).get("instructions", ""))
    for pair in pairs or []:
        if "=" not in pair:
            raise SystemExit(f"decision-adapter: --question needs key=instructions, got {pair!r}")
        k, v = pair.split("=", 1)
        qs[k.strip()] = v.strip()
    bad = [k for k, v in qs.items() if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k) or not v]
    if bad:
        raise SystemExit(f"decision-adapter: bad question key or empty instructions: {bad}")
    if not qs:
        raise SystemExit("decision-adapter: give at least one --question key=instructions")
    return qs


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="decision_adapter.py", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--input", required=True, help="items JSONL path, or - for stdin")
    p.add_argument("--question", action="append", metavar="KEY=INSTRUCTIONS",
                   help="yes/no question (repeatable)")
    p.add_argument("--questions-file", help="JSON object {key: instructions}")
    p.add_argument("--text-field", default="text")
    p.add_argument("--min-chars", type=int, default=1, help="shorter text -> local NO")
    p.add_argument("--reject-regex", help="local NO when text matches (case-insensitive)")
    p.add_argument("--accept-regex", help="local YES when text matches (case-insensitive)")
    p.add_argument("--abstain-band", type=parse_band, default=(0.35, 0.65),
                   help="LOW..HIGH: p inside -> ESCALATE_FRONTIER (default 0.35..0.65)")
    p.add_argument("--max-input-tokens", type=int, default=50000)
    p.add_argument("--max-questions", type=int, default=50,
                   help=f"total model questions this run (default 50; API max {API_MAX_QUESTIONS})")
    p.add_argument("--live", action="store_true", help="actually call the API (default: dry run)")
    p.add_argument("--dry-run", action="store_true", help="explicit dry run (the default)")
    p.add_argument("--model", default=MODEL)
    p.add_argument("--endpoint", default=ENDPOINT)
    p.add_argument("--out", help="write result JSONL here instead of stdout")
    return p


def _emit(lines: list[dict], out: str | None) -> None:
    text = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in lines)
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


def main(argv: list[str] | None = None, sender=None) -> int:
    a = build_parser().parse_args(argv)
    if a.live and a.dry_run:
        print(json.dumps({"rule_id": "offline-no-client", "evidence_tier": "static",
                          "action": "block", "reason": "--live and --dry-run conflict"}), file=sys.stderr)
        return 2
    if a.max_input_tokens <= 0 or a.max_questions <= 0:
        print("decision-adapter: caps must be positive", file=sys.stderr)
        return 2
    questions = load_questions(a.question, a.questions_file)
    items = load_items(a.input)
    p = plan(items, questions, text_field=a.text_field, min_chars=a.min_chars,
             reject=a.reject_regex, accept=a.accept_regex, model=a.model)
    problems = check_caps(p, len(questions), a.max_input_tokens, a.max_questions)
    summary = (f"{len(items)} item(s): {len(p['local'])} decided locally, "
               f"{len(p['requests'])} need the model ({p['model_questions']} question(s), "
               f"~{p['estimated_input_tokens']} input tokens est.; caps "
               f"{a.max_input_tokens} tokens / {a.max_questions} questions)")

    if not a.live:
        report = {"mode": "dry-run", "network": "none", "endpoint": a.endpoint, "model": a.model,
                  "abstain_band": list(a.abstain_band),
                  "caps": {"max_input_tokens": a.max_input_tokens, "max_questions": a.max_questions},
                  "estimated_input_tokens": p["estimated_input_tokens"],
                  "model_questions": p["model_questions"], "within_caps": not problems,
                  "cap_problems": problems, "local_decisions": p["local"],
                  "requests": p["requests"]}
        text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f:
                f.write(text)
        else:
            sys.stdout.write(text)
        print(f"decision-adapter: DRY RUN, no network. {summary}", file=sys.stderr)
        for prob in problems:
            print(f"decision-adapter: a live run would refuse: {prob}", file=sys.stderr)
        return 0

    if problems:
        for prob in problems:
            print(f"decision-adapter: refused: {prob}", file=sys.stderr)
        return 2
    try:
        assert_official_endpoint(a.endpoint)
    except ValueError as e:
        print(f"decision-adapter: refused: {e}", file=sys.stderr)
        return 2
    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        print("decision-adapter: --live needs GEMINI_API_KEY in the environment", file=sys.stderr)
        return 2
    results, used = run_live(p, questions, a.abstain_band, api_key, a.max_input_tokens,
                             a.endpoint, sender)
    _emit(p["local"] + results, a.out)
    counts: dict[str, int] = {}
    for row in p["local"] + results:
        for d in row["decisions"].values():
            counts[d["verdict"]] = counts.get(d["verdict"], 0) + 1
    print(f"decision-adapter: LIVE. {summary}. Used {used} input tokens. Verdicts: "
          + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), file=sys.stderr)
    return 1 if counts.get("ERROR") else 0


if __name__ == "__main__":
    sys.exit(main())
