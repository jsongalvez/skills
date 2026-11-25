"""Tests for evals/run.py: guards split cached/uncached token accounting and 1-case sentinel halt."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as eval_run  # noqa: E402


def _pi_stdout(events):
    return "\n".join(json.dumps(e) for e in events) + "\n"


def _assistant_event(text="", tool_path=None, inp=0, out=0, cr=0, cw=0):
    content = []
    if tool_path:
        content.append({"type": "toolCall", "name": "read", "arguments": {"path": tool_path}})
    if text:
        content.append({"type": "text", "text": text})
    return {
        "type": "message_end",
        "message": {
            "role": "assistant",
            "usage": {"input": inp, "output": out, "cacheRead": cr, "cacheWrite": cw},
            "content": content,
        },
    }


class EvalRunTests(unittest.TestCase):
    def test_pi_splits_cached_and_uncached_tokens(self):
        fake = mock.Mock(
            returncode=0,
            stdout=_pi_stdout([
                _assistant_event(tool_path="/repo/own/safe-step/SKILL.md", inp=1200, out=40, cr=0, cw=8000),
                _assistant_event(text="Running sentinel first.", inp=50, out=120, cr=8000, cw=0),
            ]),
        )
        with mock.patch.object(eval_run.subprocess, "run", return_value=fake):
            text, reads, usage, rc = eval_run.pi("test/model", "sys", "prompt", True, "/repo")
        self.assertEqual(rc, 0)
        self.assertEqual(text, "Running sentinel first.")
        self.assertEqual(reads, ["/repo/own/safe-step/SKILL.md"])
        self.assertEqual(usage["input"], 1250)
        self.assertEqual(usage["cache_write"], 8000)
        self.assertEqual(usage["uncached_input"], 9250)
        self.assertEqual(usage["cache_read"], 8000)
        self.assertEqual(usage["output"], 160)
        self.assertEqual(usage["turns"], 2)
        self.assertEqual(usage["total"], 17410)

    def test_check_sentinel_blocks_error_uncached_cap_and_missing_cache(self):
        base = {
            "case": "c01",
            "verdict": "PASS",
            "judge_line": "PASS | ok",
            "agent_usage": {"input": 5000, "cache_write": 0, "uncached_input": 5000, "cache_read": 0, "output": 100, "turns": 2},
            "usage": {"input": 6000, "cache_write": 0, "uncached_input": 6000, "cache_read": 0, "output": 120, "turns": 3},
        }
        self.assertIsNone(eval_run.check_sentinel(base))
        self.assertIn("max-uncached", eval_run.check_sentinel(base, max_uncached=4000))
        self.assertIn("cache_read=0", eval_run.check_sentinel(base, require_cache=True))
        err = dict(base, verdict="ERROR", judge_line="bad")
        self.assertIn("ERROR", eval_run.check_sentinel(err))

    def test_main_halts_before_fanout_when_sentinel_breaches_uncached_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(f"{tmp}/cases")
            os.makedirs(f"{tmp}/results")
            for cid in ("t01", "t02", "t03"):
                with open(f"{tmp}/cases/{cid}.md", "w") as fh:
                    fh.write(f"---\nid: {cid}\nskill: safe-step\nmode: route\nopens: safe-step\ncriterion: ok\n---\nPrompt {cid}\n")
            seen_cases = []

            def fake_run(path, args):
                cid = eval_run.load(path)[0]["id"]
                seen_cases.append(cid)
                u = {"input": 50000, "output": 100, "cache_read": 0, "cache_write": 0,
                     "uncached_input": 50000, "total": 50100, "turns": 2}
                return dict(case=cid, skill="safe-step", verdict="PASS", opens_ok=True, opened=["safe-step"],
                            judge_line="PASS | ok", skill_sha="a", router_sha="b", model=args.model, judge=args.model,
                            tokens=u["total"], usage=u, agent_usage=u, judge_usage=u, answer="ok")

            with mock.patch.object(eval_run, "HERE", tmp), mock.patch.object(eval_run, "run", side_effect=fake_run):
                with self.assertRaises(SystemExit) as cm:
                    eval_run.main(["safe-step", "--max-uncached", "10000"])
            self.assertIn("HALTED before fan-out", str(cm.exception))
            self.assertEqual(seen_cases, ["t01"])


if __name__ == "__main__":
    unittest.main()
