"""Tests for own/retrospective/scripts/digest*.py: protects spend/tool-time/redaction integrity."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import digest_logs as L  # noqa: E402
import digest_spend as S  # noqa: E402
import task_cost_trend as T  # noqa: E402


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

    def test_antigravity_transcript_dedupes_steps_extracts_skills_and_run_ids(self):
        entries = [
            {
                "step_index": 0,
                "source": "USER_EXPLICIT",
                "type": "USER_INPUT",
                "status": "DONE",
                "created_at": "2026-11-24T09:31:19Z",
                "content": "<USER_REQUEST>\nRun Stage 2 check.\n</USER_REQUEST>",
            },
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "created_at": "2026-11-24T09:31:20Z",
                "model": "gemini-4-neon-high",
                "input_tokens": 10000,
                "cache_read_tokens": 5000,
                "output_tokens": 500,
                "tool_calls": [
                    {"name": "read_file", "args": {"Path": "/home/ubuntu/Work/skills/own/safe-step/SKILL.md"}},
                    {"name": "run_command", "args": {"CommandLine": "uv run litmt status && git commit -m ok"}},
                ],
                "content": "Checking run 20261124T094518Z-536e01.",
            },
            # Duplicate mirror row with same (step_index, type) must not double count
            {
                "step_index": 1,
                "source": "MODEL",
                "type": "PLANNER_RESPONSE",
                "status": "DONE",
                "created_at": "2026-11-24T09:31:20Z",
                "model": "gemini-4-neon-high",
                "input_tokens": 10000,
                "cache_read_tokens": 5000,
                "output_tokens": 500,
                "content": "Checking run 20261124T094518Z-536e01.",
            },
            {
                "step_index": 2,
                "source": "MODEL",
                "type": "GENERIC",
                "status": "ERROR",
                "error": "No such file or directory",
                "created_at": "2026-11-24T09:31:25Z",
                "content": "ENOENT on 20261124T094749Z-ae3360",
            },
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tdir = os.path.join(tmp, "brain", "abc-123", ".system_generated", "logs")
            os.makedirs(tdir)
            path = os.path.join(tdir, "transcript_full.jsonl")
            with open(path, "w") as fh:
                for row in entries:
                    fh.write(json.dumps(row) + "\n")
            since, until = L.ts_of("2026-11-24T00:00:00Z"), L.ts_of("2026-11-25T00:00:00Z")
            users = []
            p = L.scan(path, since, until, set(), {}, [], users)
            self.assertIsNotNone(p)
            self.assertEqual(p.sid, "abc-123")
            self.assertEqual(p.turns, 1)
            self.assertEqual(p.tokens, 15500)
            self.assertEqual(p.cost, 0.0)
            self.assertEqual(p.commits, 1)
            self.assertEqual(p.errors, 1)
            self.assertEqual(len(p.skill_reads), 1)
            self.assertTrue(p.skill_reads[0][2].endswith("safe-step/SKILL.md"))
            self.assertIn("20261124T094518Z-536e01", p.mentions)
            self.assertIn("20261124T094749Z-ae3360", p.mentions)
            self.assertEqual(len(users), 1)
            self.assertEqual(users[0][3], "Run Stage 2 check.")

    def test_sliding_window_median_cost_per_task(self):
        tasks = [
            {"id": "r1", "kind": "subagent", "end_t": L.ts_of("2026-11-10T10:00:00Z"), "cost": 2.0},
            {"id": "r2", "kind": "subagent", "end_t": L.ts_of("2026-11-11T10:00:00Z"), "cost": 4.0},
            {"id": "r3", "kind": "subagent", "end_t": L.ts_of("2026-11-12T10:00:00Z"), "cost": 6.0},
            {"id": "r4", "kind": "subagent", "end_t": L.ts_of("2026-11-19T10:00:00Z"), "cost": 10.0},
            {"id": "r5", "kind": "subagent", "end_t": L.ts_of("2026-11-20T10:00:00Z"), "cost": 20.0},
        ]
        ser = T.sliding_window_series(tasks, L.ts_of("2026-11-21T00:00:00Z"), days=11, window_days=7, value_key="cost")
        by_day = {r["day"]: r for r in ser}
        self.assertAlmostEqual(by_day["2026-11-12"]["median"], 4.0)
        self.assertEqual(by_day["2026-11-12"]["n"], 3)
        self.assertAlmostEqual(by_day["2026-11-20"]["median"], 15.0)
        self.assertEqual(by_day["2026-11-20"]["n"], 2)
        self.assertTrue(len(T.sparkline([r["median"] for r in ser])) == 11)


if __name__ == "__main__":
    unittest.main()
