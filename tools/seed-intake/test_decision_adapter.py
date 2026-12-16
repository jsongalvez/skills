"""Offline tests for decision_adapter.py: no real network, sender is always mocked."""
import argparse
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import decision_adapter as da  # noqa: E402


def no_network(*a, **k):
    raise AssertionError("unexpected network call")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        guard = mock.patch.object(da.urllib.request.OpenerDirector, "open", side_effect=no_network)
        guard.start()
        self.addCleanup(guard.stop)

    def write_items(self, items):
        p = os.path.join(self.tmp.name, "items.jsonl")
        with open(p, "w") as f:
            for it in items:
                f.write(json.dumps(it) + "\n")
        return p

    @staticmethod
    def read(path):
        with open(path) as f:
            return f.read().splitlines()

    def run_cli(self, argv, sender=None, env=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                mock.patch.dict(os.environ, env or {}, clear=False):
            if env is None:
                os.environ.pop("GEMINI_API_KEY", None)
            rc = da.main(argv, sender=sender)
        return rc, out.getvalue(), err.getvalue()


class Band(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(da.parse_band("0.35..0.65"), (0.35, 0.65))
        self.assertEqual(da.parse_band("0.2,0.8"), (0.2, 0.8))
        for bad in ("0.7..0.3", "x", "0.1..1.5"):
            with self.assertRaises(argparse.ArgumentTypeError):
                da.parse_band(bad)

    def test_verdicts(self):
        band = (0.35, 0.65)
        self.assertEqual(da.verdict_for(0.99, band), "YES")
        self.assertEqual(da.verdict_for(0.01, band), "NO")
        for p in (0.35, 0.5, 0.65):
            self.assertEqual(da.verdict_for(p, band), "ESCALATE_FRONTIER")


class LocalStage(unittest.TestCase):
    def test_local_checks_run_before_model(self):
        items = [{"id": "a", "text": ""}, {"id": "b", "text": "Agent eval repo"},
                 {"id": "c", "text": "agent  EVAL repo"}, {"id": "d", "text": "crypto giveaway"},
                 {"id": "e", "text": "MUST READ skill pack"}, {"id": "f", "text": "something else"}]
        p = da.plan(items, {"relevant": "Is this about AI agents?"},
                    reject="giveaway", accept="must read")
        local = {r["id"]: r["decisions"]["relevant"] for r in p["local"]}
        self.assertEqual(local["a"]["verdict"], "NO")
        self.assertEqual(local["c"]["reason"], "duplicate text")
        self.assertEqual(local["d"]["verdict"], "NO")
        self.assertEqual(local["e"]["verdict"], "YES")
        self.assertEqual([r["id"] for r in p["requests"]], ["b", "f"])
        self.assertEqual(p["model_questions"], 2)

    def test_payload_shape_matches_decisions_api(self):
        p = da.plan([{"id": "x", "text": "hello"}], {"q1": "Yes?"})
        self.assertEqual(p["requests"][0]["payload"],
                         {"model": "gemini-decision-1", "input": "hello",
                          "questions": {"q1": {"type": "noul", "instructions": "Yes?"}}})

    def test_seed_queue_records_supply_text(self):
        rec = {"id": "s1", "title": "T", "note": "N", "excerpt": "E", "url": "https://a.io"}
        self.assertEqual(da.item_text(rec), "T\nN\nE\nhttps://a.io")


class DryRun(Base):
    def test_default_is_dry_run_no_network(self):
        items = self.write_items([{"id": "1", "text": "hello world"}])
        sender = mock.Mock(side_effect=AssertionError("sent"))
        rc, out, err = self.run_cli(["--input", items, "--question", "q=Is it a greeting?"],
                                    sender=sender, env={"GEMINI_API_KEY": "SECRET-KEY-123"})
        self.assertEqual(rc, 0)
        sender.assert_not_called()
        rep = json.loads(out)
        self.assertEqual(rep["mode"], "dry-run")
        self.assertEqual(rep["requests"][0]["payload"]["input"], "hello world")
        self.assertGreater(rep["estimated_input_tokens"], 0)
        self.assertNotIn("SECRET-KEY-123", out + err)
        self.assertIn("DRY RUN", err)

    def test_offline_stops_before_real_client_construction(self):
        cmd = ["--input", self.write_items([{"text": "hello world"}]), "--question", "q=Relevant?"]
        with mock.patch.object(da.urllib.request, "build_opener", side_effect=no_network) as build:
            for flags in ([], ["--dry-run"], ["--dry-run", "--live"]):
                rc, out, err = self.run_cli(cmd + flags, env={"GEMINI_API_KEY": "fixture-only"})
                build.assert_not_called()
                if "--live" in flags:
                    self.assertEqual(rc, 2)
                    self.assertEqual(json.loads(err)["rule_id"], "offline-no-client")
                    self.assertEqual(json.loads(err)["evidence_tier"], "static")
                else:
                    self.assertEqual(rc, 0, err)
                    self.assertEqual(len(json.loads(out)["requests"]), 1)
            # Positive reachability control, intercepted before network construction.
            with self.assertRaises(AssertionError):
                da.post_json(da.ENDPOINT, {}, "fixture-only")
            build.assert_called_once()

    def test_dry_run_reports_cap_breach(self):
        items = self.write_items([{"id": str(i), "text": f"item {i}"} for i in range(10)])
        rc, out, err = self.run_cli(["--input", items, "--question", "q=x", "--max-questions", "3"])
        self.assertEqual(rc, 0)
        self.assertFalse(json.loads(out)["within_caps"])
        self.assertIn("would refuse", err)


class Live(Base):
    def items(self, n=2, text="short text"):
        return self.write_items([{"id": str(i), "text": f"{text} {i}"} for i in range(n)])

    def test_live_requires_api_key(self):
        rc, _, err = self.run_cli(["--input", self.items(), "--question", "q=x", "--live"],
                                  sender=mock.Mock(side_effect=AssertionError("sent")))
        self.assertEqual(rc, 2)
        self.assertIn("GEMINI_API_KEY", err)

    def test_token_cap_refuses_before_any_call(self):
        sender = mock.Mock(side_effect=AssertionError("sent"))
        rc, _, err = self.run_cli(["--input", self.items(3, "x" * 3000), "--question", "q=x", "--live",
                                   "--max-input-tokens", "500"], sender=sender, env={"GEMINI_API_KEY": "k"})
        self.assertEqual(rc, 2)
        self.assertIn("exceed --max-input-tokens", err)
        sender.assert_not_called()

    def test_question_cap_and_api_max(self):
        sender = mock.Mock(side_effect=AssertionError("sent"))
        rc, _, err = self.run_cli(["--input", self.items(5), "--question", "a=x", "--question", "b=y",
                                   "--live", "--max-questions", "4"], sender=sender,
                                  env={"GEMINI_API_KEY": "k"})
        self.assertEqual(rc, 2)
        self.assertIn("exceed --max-questions", err)
        rc, _, err = self.run_cli(["--input", self.items(1), "--question", "a=x", "--live",
                                   "--max-questions", "1001"], sender=sender, env={"GEMINI_API_KEY": "k"})
        self.assertEqual(rc, 2)
        self.assertIn("API max", err)
        sender.assert_not_called()

    def test_abstain_band_escalates(self):
        probs = iter([0.97, 0.5, 0.05])

        def sender(url, payload, key):
            self.assertEqual(url, da.ENDPOINT)
            self.assertEqual(key, "k")
            return {"answers": {"q": {"type": "noul", "noul": next(probs), "confidence": 0.9}},
                    "usage": {"total_input_tokens": 10}}
        out_path = os.path.join(self.tmp.name, "out.jsonl")
        rc, _, err = self.run_cli(["--input", self.items(3), "--question", "q=Relevant?", "--live",
                                   "--abstain-band", "0.35..0.65", "--out", out_path],
                                  sender=sender, env={"GEMINI_API_KEY": "k"})
        self.assertEqual(rc, 0, err)
        rows = [json.loads(ln) for ln in self.read(out_path)]
        self.assertEqual([r["decisions"]["q"]["verdict"] for r in rows],
                         ["YES", "ESCALATE_FRONTIER", "NO"])
        self.assertIn("Used 30 input tokens", err)

    def test_runtime_usage_cap_stops_further_calls(self):
        calls = []

        def sender(url, payload, key):
            calls.append(payload)
            return {"answers": {"q": {"noul": 0.9}}, "usage": {"total_input_tokens": 420}}
        out_path = os.path.join(self.tmp.name, "out.jsonl")
        rc, _, err = self.run_cli(["--input", self.items(3), "--question", "q=x", "--live",
                                   "--max-input-tokens", "550", "--out", out_path],
                                  sender=sender, env={"GEMINI_API_KEY": "k"})
        self.assertEqual(rc, 0, err)
        rows = [json.loads(ln) for ln in self.read(out_path)]
        self.assertEqual(len(calls), 1)
        self.assertEqual([r["decisions"]["q"]["verdict"] for r in rows],
                         ["YES", "NOT_RUN_BUDGET", "NOT_RUN_BUDGET"])

    def test_request_error_is_explicit_not_silent(self):
        def sender(url, payload, key):
            if payload["input"].endswith("0"):
                raise RuntimeError("HTTP 429: quota")
            return {"answers": {"q": {"noul": 0.2}}, "usage": {"total_input_tokens": 5}}
        out_path = os.path.join(self.tmp.name, "out.jsonl")
        rc, _, _ = self.run_cli(["--input", self.items(2), "--question", "q=x", "--live", "--out", out_path],
                                sender=sender, env={"GEMINI_API_KEY": "k"})
        self.assertEqual(rc, 1)
        rows = [json.loads(ln) for ln in self.read(out_path)]
        self.assertEqual(rows[0]["decisions"]["q"]["verdict"], "ERROR")
        self.assertIn("429", rows[0]["decisions"]["q"]["reason"])
        self.assertEqual(rows[1]["decisions"]["q"]["verdict"], "NO")

    def test_post_json_pins_official_origin_and_blocks_redirects(self):
        for bad in ("http://generativelanguage.googleapis.com/v1beta/decisions",
                    "https://evil.example/v1beta/decisions",
                    "https://user:pw@generativelanguage.googleapis.com/v1beta/decisions"):
            with self.assertRaises(ValueError):
                da.post_json(bad, {}, "k")
        rc, _, err = self.run_cli(["--input", self.items(1), "--question", "q=x", "--live",
                                   "--endpoint", "https://evil.example/v1beta/decisions"],
                                  sender=mock.Mock(side_effect=AssertionError("sent")),
                                  env={"GEMINI_API_KEY": "k"})
        self.assertEqual(rc, 2)
        self.assertIn("pinned to", err)
        h = da._NoRedirectHandler()
        with self.assertRaises(ValueError):
            h.redirect_request(None, None, 302, "Found", {}, "https://evil.example/")

    def test_token_upper_bound_covers_serialized_payload_bytes(self):
        p = da.build_payload("hi", {"long_question_key_name": "instructions"})
        raw_bytes = len(json.dumps(p, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        self.assertGreaterEqual(da.estimate_payload_tokens(p), raw_bytes)


if __name__ == "__main__":
    unittest.main()
