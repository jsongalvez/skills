"""Tests for own/retrospective/scripts/digest*.py: protects spend/tool-time/redaction integrity."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import digest_logs as L  # noqa: E402
import digest_render as R  # noqa: E402
import digest_spend as S  # noqa: E402
import digest_value as V  # noqa: E402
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

    def _lake(self, tmp):
        """Run 20261121T041651Z-17dcac's shape: judge run failed on 11-21, resumed and accepted on 11-23."""
        rid = "20261121T041651Z-17dcac"
        rdir = os.path.join(tmp, "runs", rid, "events")
        os.makedirs(rdir)
        json.dump({"run_id": rid, "job": "014", "purpose": "judge", "started_utc": "2026-11-21T04:16:51Z"},
                  open(os.path.join(tmp, "runs", rid, "run.json"), "w"))
        for i, (kind, utc, extra) in enumerate([
                ("run_start", "2026-11-21T04:16:51Z", {}),
                ("run_failed", "2026-11-21T04:16:52Z", {}),
                ("run_resumed", "2026-11-23T00:20:54Z", {}),
                ("run_complete", "2026-11-23T00:23:07Z", {"accepted_words": 5680, "words": 6000})], 1):
            json.dump(dict(kind=kind, utc=utc, **extra), open(os.path.join(rdir, f"{i:06d}.json"), "w"))
        return rid

    def test_lake_credits_resumed_acceptance_on_its_completion_day_only(self):
        day = lambda d: (L.ts_of(f"2026-11-{d}T00:00:00Z"), L.ts_of(f"2026-11-{d + 1}T00:00:00Z"))
        with tempfile.TemporaryDirectory() as tmp:
            rid = self._lake(tmp)
            d1, d2, d3, d4 = (V.load_lake(tmp, *day(d)) for d in (21, 22, 23, 24))
        self.assertEqual([(it["id"], it["detail"], it["words"], it["started"]) for it in d1], [(rid, "failed", None, True)])
        self.assertEqual(d2, [])
        self.assertEqual([(it["detail"], it["words"], it["started"]) for it in d3], [("complete", 5680, False)])
        self.assertEqual(d3[0]["t"], L.ts_of("2026-11-23T00:23:07Z"))
        self.assertEqual(d3[0]["anchor"], L.ts_of("2026-11-23T00:20:54Z"))
        self.assertEqual(d4, [])
        self.assertEqual(sum(it["words"] or 0 for d in (d1, d2, d3, d4) for it in d), 5680)

    def test_attribute_prefers_call_window_and_leaves_pre_window_segments_unattributed(self):
        mk = lambda **kw: type("P", (), dict({"litmt": [], "bg_litmt": [], "mentions": {}}, **kw))()
        since = L.ts_of("2026-11-23T00:00:00Z")
        with tempfile.TemporaryDirectory() as tmp:
            self._lake(tmp)
            items = V.load_lake(tmp, since, L.ts_of("2026-11-24T00:00:00Z"))
        unrelated = mk(bg_litmt=[(L.ts_of("2026-11-23T00:10:00Z"), "litmt translate &")])
        resumer = mk(litmt=[(L.ts_of("2026-11-23T00:20:50Z"), L.ts_of("2026-11-23T00:20:56Z"), "litmt resume")])
        V.attribute(items, [unrelated, resumer], since)
        self.assertIs(items[0]["proc"], resumer)
        self.assertEqual(items[0]["how"], "inside its litmt call")
        # A run whose segment began before the window, with no call-window or run-id evidence: unattributed.
        late = [dict(items[0], anchor=L.ts_of("2026-11-22T23:00:00Z"))]
        V.attribute(late, [unrelated], since)
        self.assertIsNone(late[0]["proc"])
        self.assertEqual(late[0]["how"], "unattributed")
        # Background commands started after the segment began cannot claim it.
        after = mk(bg_litmt=[(L.ts_of("2026-11-23T00:21:30Z"), "litmt other &")])
        V.attribute(items, [after], since)
        self.assertIsNone(items[0]["proc"])

    # N25-6 (retrospectives/2026-11-25.md): child runs must keep identity, a disposition and an honest cost.
    def _pi_log(self, tmp, name, sid, entries):
        path = os.path.join(tmp, name)
        with open(path, "w") as fh:
            fh.write(json.dumps({"type": "session", "id": sid, "cwd": "/w", "timestamp": "2026-11-25T10:00:00Z"}) + "\n")
            for i, m in enumerate(entries):
                fh.write(json.dumps({"type": "message", "timestamp": f"2026-11-25T10:0{i + 1}:00Z", "message": m}) + "\n")
        return path

    def _procs(self, tmp, logs):
        since, until = L.ts_of("2026-11-25T09:00:00Z"), L.ts_of("2026-11-25T11:00:00Z")
        procs = [L.scan(self._pi_log(tmp, *a), since, until, set(), {}, [], []) for a in logs]
        for p in procs:
            p.kind = "session"
        return procs

    def _render(self, p, names):
        p.spend = S.spend(p)
        return R.proc_block(p, 1, 1000, lambda q: q.path, None, {}, None, names)

    def test_brief_only_child_is_stopped_no_outcome(self):
        with tempfile.TemporaryDirectory() as tmp:
            (p,) = self._procs(tmp, [("c.jsonl", "c1", [{"role": "user", "content": "Parse the file."}])])
            full, line = self._render(p, {id(p): "P1"})
        self.assertEqual(S.disposition(p), "stopped/no-outcome")
        self.assertIn("stopped/no-outcome", line)
        self.assertIn("stopped/no-outcome", full)
        self.assertIn("brief", full)  # forced to a full row so the brief shows

    def test_output_with_no_usage_is_unmetered_not_zero_dollars(self):
        with tempfile.TemporaryDirectory() as tmp:
            (p,) = self._procs(tmp, [("s.jsonl", "s1", [
                {"role": "user", "content": "Research X."},
                {"role": "assistant", "model": "gpt-6.2-sol", "content": [{"type": "text", "text": "Found 17 methods."}]}])])
            full, line = self._render(p, {id(p): "P1"})
        self.assertTrue(S.unmetered(p))
        self.assertIsNone(S.disposition(p))
        for text in (full, line):
            self.assertIn("unmetered", text)
            self.assertNotIn("$0.00", text)
            self.assertNotIn(" 0 tokens", text)

    def test_child_joins_parent_once_without_double_counting(self):
        with tempfile.TemporaryDirectory() as tmp:
            lead, child, orphan = self._procs(tmp, [
                ("l.jsonl", "lead-sid", [{"role": "user", "content": "Lead."},
                                         {"role": "assistant", "usage": {"totalTokens": 900, "cost": {"total": 0.9}},
                                          "content": [{"type": "text", "text": "done"}]}]),
                ("k.jsonl", "kid-sid", [{"role": "user", "content": "Child."},
                                        {"role": "assistant", "usage": {"totalTokens": 100, "cost": {"total": 0.1}},
                                         "content": [{"type": "text", "text": "ok"}]}]),
                ("o.jsonl", "orph-sid", [{"role": "user", "content": "Orphan."},
                                         {"role": "assistant", "usage": {"totalTokens": 5, "cost": {"total": 0.0}},
                                          "content": [{"type": "text", "text": "ok"}]}])])
        child.rec = {"id": "r1", "state": "completed", "parentSession": "lead-sid"}
        orphan.rec = {"id": "r2", "state": "completed", "parentSession": "gone-sid"}
        procs = [lead, child, orphan]
        for p in procs:
            p.spend = S.spend(p)
        S.link_children(procs)
        names = {id(lead): "P1", id(child): "P2", id(orphan): "P3"}
        self.assertIs(child.parent, lead)
        self.assertEqual(lead.children, [child])
        self.assertIsNone(orphan.parent)
        self.assertEqual(sum(p.spend[0] for p in procs), 1005)  # each process's tokens once
        self.assertIn("children P2", R.proc_block(lead, 1, 1005, lambda q: q.path, None, {}, None, names)[0])
        self.assertIn("child of P1", R.proc_block(child, 2, 1005, lambda q: q.path, None, {}, None, names)[0])
        self.assertIn("not in window", R.proc_block(orphan, 3, 1005, lambda q: q.path, None, {}, None, names)[0])
        self.assertIn("Child processes 2: 1 joined", " ".join(R.child_lines(procs, names)))

    def test_json_quoted_secrets_redacted(self):
        sample = '{"hub_token": "relay-secret-998877", "auth_key": "abc123xyz", "ok": "public"}'
        out = L.scrub(sample, 400)
        self.assertNotIn("relay-secret-998877", out)
        self.assertNotIn("abc123xyz", out)
        self.assertIn("[REDACTED]", out)
        self.assertIn('"ok": "public"', out)


if __name__ == "__main__":
    unittest.main()
