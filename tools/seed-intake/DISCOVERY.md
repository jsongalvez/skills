# Upstream X Seed Discovery Pilot (`x_discover.py`)

`tools/seed-intake/seed_intake.py` is intentionally a cookie-free intake queue for supplied URLs and feeds. `tools/seed-intake/x_discover.py` sits **upstream** of it: it discovers relevant, source-linked X posts the owner did not paste, writes a durable checkpoint, and enqueues unseen canonical URLs through `seed_intake.add_records()` without modifying `seed_intake.py`.

## Permitted source, auth, cost, and scope

| Provider | Endpoint | Auth | Cost / tier | Scope |
|---|---|---|---|---|
| `keenable-public` *(default)* | `https://api.keenable.ai/v1/search/public` | Keyless (`X-Keenable-Title` header) | Free (`$0`) | Read-only public web index restricted to `site: "x.com"` |
| `keenable` *(opt-in `--allow-metered`)* | `https://api.keenable.ai/v1/search` | `KEENABLE_API_KEY` | Metered API key | Read-only web index restricted to `site: "x.com"` |
| `parallel` *(opt-in `--allow-metered`)* | `https://api.parallel.ai/v1/search` | `PARALLEL_API_KEY` | Credit-metered API | Read-only web index restricted to `include_domains: ["x.com"]` |

**Explicit boundaries (G42 / #17):**
- **No cookies, no browser automation, no scraping proxies, no GemBridge, no Agent-Reach.**
- Every request uses `seed_intake.py`'s SSRF-guarded, proxy-disabled, origin-pinned, no-redirect transport.
- Only canonical individual post URLs (`https://x.com/<handle>/status/<id>` or `https://x.com/<handle>/article/<id>`) enter the queue; deduplication is case-insensitive by `(kind, post_id)` across provider results, checkpoint, and queue.
- Metered providers (`keenable`, `parallel`) are refused unless `--allow-metered` is passed explicitly after owner approval.

## Closed run statuses & checkpoint

Every run writes a structured checkpoint (`--checkpoint <path>`) recording `ts`, `provider`, `auth_env`, `cost_tier`, `scope`, exact `queries`, `seen_post_keys`, `seen_canonical_urls`, and one closed status so empty runs never masquerade as access failures:

- `ok_queued` (exit `0`): HTTP 200; discovered >=1 matching post and added >=1 unseen post to the queue.
- `ok_deduped` (exit `0`): HTTP 200; discovered >=1 matching post, all already in the checkpoint or queue (0 requeued).
- `ok_empty` (exit `0`): HTTP 200 with valid list `results: []`; searched cleanly, 0 matching X posts found.
- `auth_blocked` (exit `2`): missing `--allow-metered` opt-in, missing API key env var, or HTTP 401/403 refusal.
- `upstream_error` (exit `2`): HTTP 429/5xx, network failure, SSRF/origin block, malformed URL, or missing/non-list `results`.

## Usage

```bash
# 1. Discover and queue unseen X posts using the keyless free default
python3 tools/seed-intake/x_discover.py \
  --query "agent harness skills evals" \
  --queue /tmp/seeds-queue.jsonl \
  --checkpoint /tmp/seeds-discover-ckpt.json

# 2. Replay the exact same scan (must report ok_deduped, queued=0)
python3 tools/seed-intake/x_discover.py \
  --query "agent harness skills evals" \
  --queue /tmp/seeds-queue.jsonl \
  --checkpoint /tmp/seeds-discover-ckpt.json

# 3. Inspect queued items with the unchanged intake CLI
python3 tools/seed-intake/seed_intake.py list --queue /tmp/seeds-queue.jsonl
```
