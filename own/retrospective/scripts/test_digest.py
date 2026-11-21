"""Tests for own/retrospective/scripts/digest*.py: protects spend/tool-time/redaction integrity."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import digest_logs as L  # noqa: E402
import digest_spend as S  # noqa: E402


class DigestTests(unittest.TestCase):
    def test_claude_code_log_reads_cost_state_tool_duration_and_dedupes_id(self):
        entries = [
            {
                "type": "user",
                "sessionId": "sess-1",
                "cwd": "/tmp/proj",
                "timestamp": "2026-11-21T10:00:00Z",
                "message": {"role": "user", "content": "Fix the test."},
            },
            {
                "type": "assistant",
                "sessionId": "sess-1",
                "cwd": "/tmp/proj",
                "timestamp": "2026-11-21T10:00:05Z",
                "message": {
                    "id": "msg_1",
                    "model": "claude-sonnet",
                    "usage": {"input_tokens": 100, "output_tokens": 50},
                    "content": [{"type": "tool_use", "id": "tu_1", "name": "Bash", "input": {"command": "pytest"}}],
                },
            },
            # Split chunk sharing msg_1 must not double-count tokens or turns
            {
                "type": "assistant",
                "sessionId": "sess-1",
                "cwd": "/tmp/proj",
                "timestamp": "2026-11-21T10:00:06Z",
                "message": {
                    "id": "msg_1",
                    "model": "claude-sonnet",
                    "usage": {"input_tokens": 100, "output_tokens": 50},
                    "content": [{"type": "text", "text": "Running tests."}],
                },
            },
            {
                "type": "user",
                "sessionId": "sess-1",
                "cwd": "/tmp/proj",
                "timestamp": "2026-11-21T10:01:05Z",
                "message": {
                    "role": "user",
                    "content": [{"type": "tool_result", "tool_use_id": "tu_1", "content": "ok", "is_error": False}],
                },
            },
            {"type": "cost-state", "totalCostUSD": 1.25},
            {"type": "cost-state", "totalCostUSD": 2.74},
        ]
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as fh:
            for row in entries:
                fh.write(json.dumps(row) + "\n")
            path = fh.name
        try:
            since, until = L.ts_of("2026-11-21T09:00:00Z"), L.ts_of("2026-11-21T11:00:00Z")
            p = L.scan(path, since, until, set(), {}, [], [])
            self.assertIsNotNone(p)
            self.assertEqual(p.turns, 1)
            self.assertEqual(p.tokens, 150)
            self.assertAlmostEqual(p.cost, 2.74)
            self.assertEqual(p.blocked_ms, 60000)
            self.assertEqual(p.longest[0], 60000)
            tok, cost, by_model, src = S.spend(p)
            self.assertEqual(tok, 150)
            self.assertAlmostEqual(cost, 2.74)
            self.assertAlmostEqual(by_model["anthropic/claude-sonnet"][1], 2.74)
            self.assertIn("session log", src)
        finally:
            os.unlink(path)

    def test_scrub_redacts_secrets(self):
        fake_key = "sk-" + "a1b2c3d4e5f6g7h8"
        out = L.scrub(f"token={fake_key} ok", 200)
        self.assertNotIn(fake_key, out)
        self.assertIn("[REDACTED]", out)


if __name__ == "__main__":
    unittest.main()
