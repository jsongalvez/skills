#!/usr/bin/env python3
"""Offline unit tests for tools/seed-intake/x_discover.py."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import seed_intake as si  # noqa: E402
import x_discover as xd  # noqa: E402


class TestXDiscover(unittest.TestCase):
    def test_extract_x_post_url_filters_non_posts_malformed_ports_and_normalizes_case(self):
        self.assertEqual(
            xd.extract_x_post_url("https://twitter.com/JudgmentLabs/status/2130403223974588421?s=20&utm_source=x"),
            "https://x.com/judgmentlabs/status/2130403223974588421",
        )
        self.assertEqual(
            xd.x_post_identity("https://x.com/Alice/status/123"),
            xd.x_post_identity("https://x.com/alice/status/123"),
        )
        self.assertEqual(
            xd.extract_x_post_url("https://x.com/lotte_verheyden/article/2127786615129206801"),
            "https://x.com/lotte_verheyden/article/2127786615129206801",
        )
        self.assertIsNone(xd.extract_x_post_url("https://x.com/AdiPolak"))
        self.assertIsNone(xd.extract_x_post_url("https://x.com/i/status/123456"))
        self.assertIsNone(xd.extract_x_post_url("https://example.com/alice/status/123456"))
        self.assertIsNone(xd.extract_x_post_url("https://x.com:99999/alice/status/123"))
        self.assertIsNone(xd.extract_x_post_url("https://x.com:badport/alice/status/123"))

    def test_metered_provider_requires_explicit_opt_in_and_api_key(self):
        with tempfile.TemporaryDirectory() as td:
            qpath = os.path.join(td, "queue.jsonl")
            cpath = os.path.join(td, "ckpt.json")
            # Metered provider without --allow-metered is blocked
            r0 = xd.run_discovery(
                provider="keenable",
                queries=["agent harness evals"],
                queue_path=qpath,
                checkpoint_path=cpath,
                api_key="dummy-key",
                allow_metered=False,
            )
            self.assertEqual(r0["status"], "auth_blocked")
            self.assertIn("--allow-metered", r0["error"])
            # Metered provider with --allow-metered but missing key is blocked
            r1 = xd.run_discovery(
                provider="keenable",
                queries=["agent harness evals"],
                queue_path=qpath,
                checkpoint_path=cpath,
                api_key="",
                allow_metered=True,
            )
            self.assertEqual(r1["status"], "auth_blocked")
            self.assertIn("KEENABLE_API_KEY", r1["error"])
            self.assertFalse(os.path.exists(qpath))
            with open(cpath, encoding="utf-8") as fh:
                ckpt = json.load(fh)
            self.assertEqual([r["status"] for r in ckpt["runs"]], ["auth_blocked", "auth_blocked"])

    def test_malformed_results_and_policy_errors_record_upstream_error_not_empty(self):
        with tempfile.TemporaryDirectory() as td:
            qpath = os.path.join(td, "queue.jsonl")
            cpath = os.path.join(td, "ckpt.json")
            for bad_payload in ({}, {"results": None}, {"results": False}, {"results": "oops"}):
                r = xd.run_discovery(
                    provider="keenable-public",
                    queries=["q"],
                    queue_path=qpath,
                    checkpoint_path=cpath,
                    transport=lambda *a, p=bad_payload, **kw: p,
                )
                self.assertEqual(r["status"], "upstream_error", bad_payload)
                self.assertIn("results", r["error"])

            # Policy rejection (BlockedURL) and ValueError must be caught into checkpoint
            def policy_block(*a, **kw):
                raise si.BlockedURL("blocked private IP")

            r_pol = xd.run_discovery(
                provider="keenable-public",
                queries=["q-pol"],
                queue_path=qpath,
                checkpoint_path=cpath,
                transport=policy_block,
            )
            self.assertEqual(r_pol["status"], "upstream_error")
            self.assertIn("blocked private IP", r_pol["error"])
            with open(cpath, encoding="utf-8") as fh:
                ckpt = json.load(fh)
            self.assertEqual(len(ckpt["runs"]), 5)
            self.assertTrue(all(r["status"] == "upstream_error" for r in ckpt["runs"]))

    def test_auth_upstream_empty_states_remain_distinct(self):
        def auth_fail(*args, **kwargs):
            raise xd.AccessBlocked("provider HTTP 403: forbidden")

        def net_fail(*args, **kwargs):
            raise xd.UpstreamError("provider HTTP 502: bad gateway")

        def empty_ok(*args, **kwargs):
            return {"results": []}

        with tempfile.TemporaryDirectory() as td:
            qpath = os.path.join(td, "queue.jsonl")
            cpath = os.path.join(td, "ckpt.json")

            r1 = xd.run_discovery(
                provider="keenable-public", queries=["q1"], queue_path=qpath, checkpoint_path=cpath,
                transport=auth_fail,
            )
            self.assertEqual(r1["status"], "auth_blocked")

            r2 = xd.run_discovery(
                provider="keenable-public", queries=["q2"], queue_path=qpath, checkpoint_path=cpath,
                transport=net_fail,
            )
            self.assertEqual(r2["status"], "upstream_error")

            r3 = xd.run_discovery(
                provider="keenable-public", queries=["q3"], queue_path=qpath, checkpoint_path=cpath,
                transport=empty_ok,
            )
            self.assertEqual(r3["status"], "ok_empty")
            self.assertEqual(r3["discovered_count"], 0)
            with open(cpath, encoding="utf-8") as fh:
                ckpt = json.load(fh)
            self.assertEqual([r["status"] for r in ckpt["runs"]], ["auth_blocked", "upstream_error", "ok_empty"])

    def test_case_variant_handles_dedupe_across_results_checkpoint_and_queue(self):
        # Pre-seed queue with capitalized handle (as if pasted by user or older run)
        with tempfile.TemporaryDirectory() as td:
            qpath = os.path.join(td, "queue.jsonl")
            cpath = os.path.join(td, "ckpt.json")
            si.add_records(qpath, [("https://x.com/Alice/status/123", "pre-seeded")], [])

            fake_resp = {
                "results": [
                    {"url": "https://x.com/alice/status/123?s=20", "title": "Already queued", "snippet": ""},
                    {"url": "https://x.com/Bob/status/456", "title": "Bob upper", "snippet": "Good post"},
                    {"url": "https://x.com/bob/status/456", "title": "Bob lower dup", "snippet": "Good post"},
                    {"url": "https://x.com:99999/bad/status/789", "title": "Bad port", "snippet": ""},
                    {"url": "https://x.com/Bob", "title": "Profile", "snippet": ""},
                ]
            }
            captured_headers = {}

            def fake_transport(url, payload, *, pinned_origin, auth_header, api_key, extra_headers=None):
                captured_headers.update(extra_headers or {})
                return fake_resp

            r1 = xd.run_discovery(
                provider="keenable-public",
                queries=["agent harness"],
                queue_path=qpath,
                checkpoint_path=cpath,
                tags=["pilot"],
                transport=fake_transport,
            )
            self.assertEqual(captured_headers.get("X-Keenable-Title"), "skills-x-discover")
            self.assertEqual(r1["status"], "ok_queued")
            self.assertEqual(r1["discovered_count"], 2)  # alice/123 + bob/456 (deduped Bob vs bob)
            self.assertEqual(r1["queued_count"], 1)  # only bob/456 added; alice/123 matched pre-seeded Alice/123
            self.assertEqual(r1["duplicate_count"], 1)
            self.assertEqual(len(si.load_queue(qpath)), 2)

            # Replay exact same scan: must NOT requeue
            r2 = xd.run_discovery(
                provider="keenable-public",
                queries=["agent harness"],
                queue_path=qpath,
                checkpoint_path=cpath,
                tags=["pilot"],
                transport=fake_transport,
            )
            self.assertEqual(r2["status"], "ok_deduped")
            self.assertEqual(r2["queued_count"], 0)
            self.assertEqual(r2["duplicate_count"], 2)
            self.assertEqual(len(si.load_queue(qpath)), 2)

    def test_parallel_provider_payload_when_metered_opted_in(self):
        captured = {}

        def fake_transport(url, payload, *, pinned_origin, auth_header, api_key, extra_headers=None):
            captured["url"] = url
            captured["payload"] = payload
            captured["auth_header"] = auth_header
            return {
                "results": [
                    {
                        "url": "https://x.com/Alice/status/999000111222",
                        "title": "Alice on evals",
                        "excerpts": ["Paired contrast checks prevent regressions."],
                    }
                ]
            }

        with tempfile.TemporaryDirectory() as td:
            qpath = os.path.join(td, "queue.jsonl")
            cpath1 = os.path.join(td, "ckpt1.json")
            cpath2 = os.path.join(td, "ckpt2.json")

            r1 = xd.run_discovery(
                provider="parallel",
                queries=["paired contrast checks"],
                queue_path=qpath,
                checkpoint_path=cpath1,
                api_key="dummy",
                allow_metered=True,
                transport=fake_transport,
            )
            self.assertEqual(r1["status"], "ok_queued")
            self.assertEqual(captured["auth_header"], "x-api-key")
            self.assertEqual(captured["payload"]["advanced_settings"]["source_policy"], {"include_domains": ["x.com"]})

            # Brand-new checkpoint still dedupes against queue by post_key
            r2 = xd.run_discovery(
                provider="parallel",
                queries=["paired contrast checks"],
                queue_path=qpath,
                checkpoint_path=cpath2,
                api_key="dummy",
                allow_metered=True,
                transport=fake_transport,
            )
            self.assertEqual(r2["status"], "ok_deduped")
            self.assertEqual(r2["queued_count"], 0)
            self.assertEqual(r2["duplicate_count"], 1)
            self.assertEqual(len(si.load_queue(qpath)), 1)


if __name__ == "__main__":
    unittest.main()
