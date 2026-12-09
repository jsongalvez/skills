#!/usr/bin/env python3
"""x_discover: cookie-free upstream X discovery pilot feeding seed_intake.py.

Discovers relevant source-linked X posts via an explicit, permitted read-only search
provider (no cookies, no browser automation, no scraping bridges) and enqueues new
canonical URLs into an existing seed-intake JSONL queue while preserving a durable
checkpoint that distinguishes empty scans from auth/upstream access failures.

Providers (caller-selected):
  keenable-public  https://api.keenable.ai/v1/search/public (keyless; free $0; default)
  keenable         https://api.keenable.ai/v1/search (KEENABLE_API_KEY; metered; needs --allow-metered)
  parallel         https://api.parallel.ai/v1/search (PARALLEL_API_KEY; metered; needs --allow-metered)

Closed run statuses:
  ok_queued       HTTP 200; discovered >=1 matching X post and added >=1 new item to queue
  ok_deduped      HTTP 200; discovered >=1 matching X post, all already seen/queued
  ok_empty        HTTP 200; zero matching X posts for the searched queries
  auth_blocked    missing API key, metered opt-in missing, or HTTP 401/403 access refusal
  upstream_error  HTTP 429/5xx, network/URL/policy error, or malformed response

Stdlib only; Python 3.9+. Keeps tools/seed-intake/seed_intake.py unchanged.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import seed_intake as si  # noqa: E402

USER_AGENT = "x-discover/1 (stdlib; cookie-free)"
TIMEOUT = 20
API_MAX_BYTES = 1024 * 1024

PROVIDERS: dict[str, dict[str, Any]] = {
    "keenable-public": {
        "origin": "https://api.keenable.ai",
        "endpoint": "https://api.keenable.ai/v1/search/public",
        "env_var": "",
        "auth_header": "",
        "extra_headers": {"X-Keenable-Title": "skills-x-discover"},
        "metered": False,
        "cost_tier": "free_keyless_public_search",
        "scope": "read-only public web index restricted to site:x.com",
    },
    "keenable": {
        "origin": "https://api.keenable.ai",
        "endpoint": "https://api.keenable.ai/v1/search",
        "env_var": "KEENABLE_API_KEY",
        "auth_header": "X-API-Key",
        "extra_headers": {},
        "metered": True,
        "cost_tier": "metered_api_key_search",
        "scope": "read-only web index restricted to site:x.com",
    },
    "parallel": {
        "origin": "https://api.parallel.ai",
        "endpoint": "https://api.parallel.ai/v1/search",
        "env_var": "PARALLEL_API_KEY",
        "auth_header": "x-api-key",
        "extra_headers": {},
        "metered": True,
        "cost_tier": "credit_metered_search_api",
        "scope": "read-only web index restricted to include_domains:[x.com]",
    },
}

STATUSES = ("ok_queued", "ok_deduped", "ok_empty", "auth_blocked", "upstream_error")
X_POST_PATH_RE = re.compile(r"^/([A-Za-z0-9_]{1,32})/(status|article)/(\d+)$")


class AccessBlocked(RuntimeError):
    """Raised when credentials/opt-in are missing or the provider refuses auth (401/403)."""


class UpstreamError(RuntimeError):
    """Raised on non-auth provider failures (network, 429/5xx, policy block, invalid JSON)."""


def x_post_identity(raw_url: str) -> tuple[str, str] | None:
    """Return (canonical_url, post_key) for a specific x.com status/article post, else None.

    post_key is case-insensitive (`<kind>:<id>`) so `Alice/status/123` and `alice/status/123`
    deduplicate identically across provider results, checkpoint, and queue.
    """
    if not raw_url or not isinstance(raw_url, str):
        return None
    try:
        canonical = si.canonicalize_url(raw_url)
        parts = urllib.parse.urlsplit(canonical)
        _ = parts.port  # validate port cleanly inside try
    except ValueError:
        return None
    if parts.scheme != "https" or parts.hostname != "x.com":
        return None
    m = X_POST_PATH_RE.match(parts.path)
    if not m:
        return None
    handle, kind, post_id = m.group(1), m.group(2), m.group(3)
    if handle.lower() in ("i", "home", "explore", "search", "settings", "notifications"):
        return None
    norm_handle = handle.lower()
    return f"https://x.com/{norm_handle}/{kind}/{post_id}", f"{kind}:{post_id}"


def extract_x_post_url(raw_url: str) -> str | None:
    ident = x_post_identity(raw_url)
    return ident[0] if ident else None


def _guarded_post_json(
    url: str,
    payload: dict[str, Any],
    *,
    pinned_origin: str,
    auth_header: str,
    api_key: str,
    extra_headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    """POST JSON through seed_intake's SSRF-guarded, proxy-disabled, no-redirect transport."""
    try:
        si.assert_fetch_policy(url, allow_x_oembed=False, pinned_origin=pinned_origin)
    except (si.BlockedURL, ValueError) as exc:
        raise UpstreamError(f"{type(exc).__name__}: {exc}") from exc
    data = json.dumps(payload).encode("utf-8")
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)
    if auth_header and api_key:
        headers[auth_header] = api_key
    req = urllib.request.Request(url, data=data, method="POST", headers=headers)
    try:
        with si._opener(allow_x_oembed=False).open(req, timeout=TIMEOUT) as resp:
            body = resp.read(API_MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        code = exc.code
        detail = ""
        try:
            detail = exc.read(300).decode("utf-8", errors="replace").strip()
        except OSError:
            pass
        exc.close()
        if code in (401, 403):
            raise AccessBlocked(f"provider HTTP {code}: {detail or exc.reason}") from exc
        raise UpstreamError(f"provider HTTP {code}: {detail or exc.reason}") from exc
    except (si.BlockedURL, urllib.error.URLError, OSError, TimeoutError, ValueError) as exc:
        raise UpstreamError(f"{type(exc).__name__}: {exc}") from exc

    if len(body) > API_MAX_BYTES:
        raise UpstreamError(f"provider JSON response exceeded {API_MAX_BYTES} bytes")
    try:
        parsed = json.loads(body.decode("utf-8", errors="replace"))
    except ValueError as exc:
        raise UpstreamError(f"invalid JSON from provider: {exc}") from exc
    if not isinstance(parsed, dict):
        raise UpstreamError("provider returned non-object JSON payload")
    return parsed


def search_provider(
    provider: str,
    query: str,
    *,
    api_key: str = "",
    allow_metered: bool = False,
    max_results: int = 10,
    published_after: str | None = None,
    transport=_guarded_post_json,
) -> list[dict[str, str]]:
    """Query one permitted provider for X posts. Returns normalized candidate dicts."""
    if provider not in PROVIDERS:
        raise ValueError(f"unknown provider {provider!r}; expected one of {sorted(PROVIDERS)}")
    spec = PROVIDERS[provider]
    if spec["metered"]:
        if not allow_metered:
            raise AccessBlocked(
                f"provider {provider!r} is metered ({spec['cost_tier']}); "
                "pass --allow-metered only after explicit owner approval, or use default 'keenable-public'"
            )
        if not api_key:
            raise AccessBlocked(f"missing environment variable {spec['env_var']}")

    if provider in ("keenable-public", "keenable"):
        payload: dict[str, Any] = {
            "query": query,
            "site": "x.com",
            "max_results": max_results,
            "snippet_max_length": 400,
        }
        if published_after:
            payload["published_after"] = published_after
    else:
        payload = {
            "objective": f"Find source-linked X posts matching: {query}",
            "search_queries": [f"site:x.com {query}"],
            "advanced_settings": {
                "max_results": max_results,
                "source_policy": {"include_domains": ["x.com"]},
            },
        }

    try:
        raw = transport(
            spec["endpoint"],
            payload,
            pinned_origin=spec["origin"],
            auth_header=spec["auth_header"],
            api_key=api_key,
            extra_headers=spec["extra_headers"],
        )
    except (AccessBlocked, UpstreamError):
        raise
    except (si.BlockedURL, ValueError, OSError) as exc:
        raise UpstreamError(f"{type(exc).__name__}: {exc}") from exc

    if not isinstance(raw, dict) or "results" not in raw or not isinstance(raw["results"], list):
        raise UpstreamError("provider response missing list 'results' field")

    discovered: list[dict[str, str]] = []
    seen_keys: set[str] = set()
    for row in raw["results"]:
        if not isinstance(row, dict):
            continue
        ident = x_post_identity(str(row.get("url") or ""))
        if not ident:
            continue
        url, post_key = ident
        if post_key in seen_keys:
            continue
        seen_keys.add(post_key)
        title = str(row.get("title") or "").strip().replace("\n", " ")[:180]
        snippet = str(row.get("snippet") or "")
        if not snippet and isinstance(row.get("excerpts"), list):
            snippet = " ".join(str(x) for x in row["excerpts"] if x)
        snippet = re.sub(r"\s+", " ", snippet).strip()[:240]
        note = title or snippet or f"discovered via {provider}"
        if title and snippet and title.lower() not in snippet.lower():
            note = f"{title} — {snippet[:140]}"
        discovered.append({
            "canonical_url": url,
            "post_key": post_key,
            "title": title,
            "note": note,
            "published_at": str(row.get("published_at") or row.get("publish_date") or ""),
            "query": query,
        })
    return discovered


def load_checkpoint(path: str) -> dict[str, Any]:
    if not os.path.isfile(path):
        return {"version": 2, "seen_canonical_urls": [], "seen_post_keys": [], "runs": []}
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"checkpoint {path} is not a JSON object")
    data.setdefault("version", 2)
    data.setdefault("seen_canonical_urls", [])
    data.setdefault("seen_post_keys", [])
    data.setdefault("runs", [])
    return data


def save_checkpoint(path: str, data: dict[str, Any]) -> None:
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".x-discover.", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _queue_post_keys(queue_path: str) -> set[str]:
    keys: set[str] = set()
    for it in si.load_queue(queue_path):
        ident = x_post_identity(str(it.get("canonical_url") or it.get("url") or ""))
        if ident:
            keys.add(ident[1])
    return keys


def run_discovery(
    *,
    provider: str = "keenable-public",
    queries: list[str],
    queue_path: str,
    checkpoint_path: str,
    tags: list[str] | None = None,
    max_results: int = 10,
    published_after: str | None = None,
    api_key: str | None = None,
    allow_metered: bool = False,
    transport=_guarded_post_json,
) -> dict[str, Any]:
    """Execute one bounded discovery scan, enqueue unseen posts via seed_intake, and save checkpoint."""
    spec = PROVIDERS[provider]
    env_var = spec["env_var"]
    resolved_key = (os.environ.get(env_var, "") if env_var else "") if api_key is None else api_key
    ckpt = load_checkpoint(checkpoint_path)
    seen_urls = set(ckpt.get("seen_canonical_urls") or [])
    seen_keys = set(ckpt.get("seen_post_keys") or [])
    for u in seen_urls:
        ident = x_post_identity(u)
        if ident:
            seen_keys.add(ident[1])

    ts = si.now_iso()
    run_record: dict[str, Any] = {
        "ts": ts,
        "provider": provider,
        "auth_env": env_var or "(keyless)",
        "cost_tier": spec["cost_tier"],
        "scope": spec["scope"],
        "queries": list(queries),
        "max_results": max_results,
        "published_after": published_after or "",
        "status": "ok_empty",
        "discovered_count": 0,
        "queued_count": 0,
        "duplicate_count": 0,
        "discovered_urls": [],
        "queued_urls": [],
        "error": "",
    }

    all_hits: list[dict[str, str]] = []
    seen_this_run: set[str] = set()
    try:
        for q in queries:
            hits = search_provider(
                provider,
                q,
                api_key=resolved_key,
                allow_metered=allow_metered,
                max_results=max_results,
                published_after=published_after,
                transport=transport,
            )
            for h in hits:
                pk = h["post_key"]
                if pk not in seen_this_run:
                    seen_this_run.add(pk)
                    all_hits.append(h)
    except AccessBlocked as exc:
        run_record["status"] = "auth_blocked"
        run_record["error"] = str(exc)
        ckpt["last_run"] = run_record
        ckpt["runs"].append(run_record)
        save_checkpoint(checkpoint_path, ckpt)
        return run_record
    except (UpstreamError, si.BlockedURL, ValueError) as exc:
        run_record["status"] = "upstream_error"
        run_record["error"] = str(exc)
        ckpt["last_run"] = run_record
        ckpt["runs"].append(run_record)
        save_checkpoint(checkpoint_path, ckpt)
        return run_record

    run_record["discovered_count"] = len(all_hits)
    run_record["discovered_urls"] = [h["canonical_url"] for h in all_hits]

    if not all_hits:
        run_record["status"] = "ok_empty"
    else:
        existing_queue_keys = _queue_post_keys(queue_path)
        unseen_candidates: list[tuple[str, str]] = []
        prior_dupes = 0
        for h in all_hits:
            if h["post_key"] in seen_keys or h["post_key"] in existing_queue_keys or h["canonical_url"] in seen_urls:
                prior_dupes += 1
            else:
                unseen_candidates.append((h["canonical_url"], h["note"]))

        merged_tags = sorted(set(tags or []) | {"discovered", f"provider:{provider}"})
        new_recs, queue_dupes = si.add_records(
            queue_path,
            unseen_candidates,
            merged_tags,
            source=f"discover:{provider}",
        )
        for h in all_hits:
            seen_urls.add(h["canonical_url"])
            seen_keys.add(h["post_key"])
        run_record["queued_count"] = len(new_recs)
        run_record["duplicate_count"] = prior_dupes + queue_dupes
        run_record["queued_urls"] = [r["canonical_url"] for r in new_recs]
        run_record["status"] = "ok_queued" if new_recs else "ok_deduped"

    ckpt["seen_canonical_urls"] = sorted(seen_urls)
    ckpt["seen_post_keys"] = sorted(seen_keys)
    ckpt["last_run"] = run_record
    ckpt["runs"].append(run_record)
    save_checkpoint(checkpoint_path, ckpt)
    return run_record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Cookie-free upstream X discovery pilot feeding seed_intake.py."
    )
    ap.add_argument("--provider", choices=sorted(PROVIDERS), default="keenable-public",
                    help="permitted read-only search provider (default: keenable-public keyless free tier)")
    ap.add_argument("--allow-metered", action="store_true",
                    help="explicit opt-in required for metered API-key providers (keenable, parallel)")
    ap.add_argument("--query", action="append", required=True,
                    help="topic query to search on x.com (repeatable)")
    ap.add_argument("--queue", required=True, help="path to seed_intake JSONL queue")
    ap.add_argument("--checkpoint", required=True, help="path to discovery checkpoint JSON")
    ap.add_argument("--tag", action="append", default=[], help="extra queue tag (repeatable)")
    ap.add_argument("--max-results", type=int, default=10, help="max results per query (default: 10)")
    ap.add_argument("--published-after", help="optional ISO date/timestamp lower bound (keenable*)")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit JSON run receipt")
    args = ap.parse_args(argv)

    rec = run_discovery(
        provider=args.provider,
        queries=args.query,
        queue_path=args.queue,
        checkpoint_path=args.checkpoint,
        tags=args.tag,
        max_results=args.max_results,
        published_after=args.published_after,
        allow_metered=args.allow_metered,
    )
    if args.as_json:
        print(json.dumps(rec, indent=2, ensure_ascii=False))
    else:
        print(
            f"x-discover [{rec['status']}] provider={rec['provider']} ({rec['cost_tier']}) "
            f"queries={len(rec['queries'])} discovered={rec['discovered_count']} "
            f"queued={rec['queued_count']} duplicates={rec['duplicate_count']}"
        )
        for u in rec["queued_urls"]:
            print(f"  + {u}")
        if rec["error"]:
            print(f"  error: {rec['error']}", file=sys.stderr)
    return 0 if rec["status"] in ("ok_queued", "ok_deduped", "ok_empty") else 2


if __name__ == "__main__":
    sys.exit(main())
