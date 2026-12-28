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
                    {"name": "read_file", "args": {"Path": "/home/user/skills/own/safe-step/SKILL.md"}},
                    {"name": "run_command", "args": {"CommandLine": "uv run job-cli status && git commit -m ok"}},
                ],
                "content": "Checking run 20261124T094518Z-aaaa01.",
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
                "content": "Checking run 20261124T094518Z-aaaa01.",
            },
            {
                "step_index": 2,
                "source": "MODEL",
                "type": "GENERIC",
                "status": "ERROR",
                "error": "No such file or directory",
                "created_at": "2026-11-24T09:31:25Z",
                "content": "ENOENT on 20261124T094749Z-aaaa02",
            },
            {
                "step_index": 3,
                "source": "MODEL",
                "type": "GENERIC",
                "status": "DONE",
                "created_at": "2026-11-24T09:31:26Z",
                "content": "Command exited with code 0.\n\nCommand output:\n[main abc1234] ok\n 1 file changed",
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
            self.assertIn("20261124T094518Z-aaaa01", p.mentions)
            self.assertIn("20261124T094749Z-aaaa02", p.mentions)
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
        """Run 20261121T041651Z-aaaa03's shape: judge run failed on 11-21, resumed and accepted on 11-23."""
        rid = "20261121T041651Z-aaaa03"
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
        mk = lambda **kw: type("P", (), dict({"value_calls": [], "bg_value_calls": [], "mentions": {}}, **kw))()
        since = L.ts_of("2026-11-23T00:00:00Z")
        with tempfile.TemporaryDirectory() as tmp:
            self._lake(tmp)
            items = V.load_lake(tmp, since, L.ts_of("2026-11-24T00:00:00Z"))
        unrelated = mk(bg_value_calls=[(L.ts_of("2026-11-23T00:10:00Z"), "job-cli run &")])
        resumer = mk(value_calls=[(L.ts_of("2026-11-23T00:20:50Z"), L.ts_of("2026-11-23T00:20:56Z"), "job-cli resume")])
        V.attribute(items, [unrelated, resumer], since)
        self.assertIs(items[0]["proc"], resumer)
        self.assertEqual(items[0]["how"], "inside its value-cli call")
        # A run whose segment began before the window, with no call-window or run-id evidence: unattributed.
        late = [dict(items[0], anchor=L.ts_of("2026-11-22T23:00:00Z"))]
        V.attribute(late, [unrelated], since)
        self.assertIsNone(late[0]["proc"])
        self.assertEqual(late[0]["how"], "unattributed")
        # Background commands started after the segment began cannot claim it.
        after = mk(bg_value_calls=[(L.ts_of("2026-11-23T00:21:30Z"), "job-cli other &")])
        V.attribute(items, [after], since)
        self.assertIsNone(items[0]["proc"])

    # Child runs must keep identity, a disposition and an honest cost.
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

    def _agy(self, rows, bg=None):
        with tempfile.TemporaryDirectory() as tmp:
            tdir = os.path.join(tmp, "brain", "s-1", ".system_generated", "logs")
            os.makedirs(tdir)
            path = os.path.join(tdir, "transcript_full.jsonl")
            with open(path, "w") as fh:
                for i, (tp, extra) in enumerate(rows):
                    fh.write(json.dumps({"step_index": i, "type": tp, "status": "DONE",
                                         "created_at": f"2026-12-01T13:06:{i:02d}Z", **extra}) + "\n")
            since, until = L.ts_of("2026-12-01T00:00:00Z"), L.ts_of("2026-12-02T00:00:00Z")
            return L.scan(path, since, until, set(), {}, [] if bg is None else bg, [])

    def test_antigravity_background_tasks_keep_their_exit_and_unfinished_stay_unknown(self):
        """The digest once said 0 background commands while Antigravity tasks exited 1."""
        plan = lambda cmd: ("PLANNER_RESPONSE", {"model": "m", "tool_calls": [{"name": "run_command", "args": {"CommandLine": cmd}}]})
        run = lambda k: ("GENERIC", {"content": f"Tool is running as a background task with task id: s-1/task-{k}", "status": "RUNNING"})
        bg = []
        p = self._agy([
            ("USER_INPUT", {"content": "<USER_REQUEST>go</USER_REQUEST>"}),
            plan("make a"), run(2), plan("make b"), run(4),
            ("SYSTEM_MESSAGE", {"content": 'Task id "s-1/task-2" finished with result:\nCommand exited with code 1.\n'}),
        ], bg)
        t0, t1 = L.ts_of("2026-12-01T00:00:00Z"), L.ts_of("2026-12-02T00:00:00Z")
        rows = L.join_bg_exits(bg, [p], [], t0, t1)
        self.assertEqual([(r["id"], r["exit"], r["harness"]) for r in rows],
                         [("s-1/task-2", "1", "antigravity"), ("s-1/task-4", None, "antigravity")])  # None renders unknown

    def test_landed_git_writes_counted_from_git_output_not_command_words(self):
        """Seen: a commit run inside a check runner and `gh repo create --push` from a
        background task counted zero; a hook-refused commit masked by `|| echo` counted one."""
        plan = lambda *calls: ("PLANNER_RESPONSE", {"model": "m", "tool_calls": list(calls)})
        res = lambda text, **kw: ("GENERIC", dict(content=text, **kw))
        p = self._agy([
            ("USER_INPUT", {"content": "<USER_REQUEST>publish</USER_REQUEST>"}),
            plan({"name": "mcp_agy-fast_fast_run_checks",
                  "args": {"commands": [{"name": "c", "command": "cd /x && git add . && git commit -m init"}]}}),
            res("## [PASS] c\n[main (root-commit) 010e9ce] init\n 3 files changed"),
            plan({"name": "run_command", "args": {"CommandLine": "cd /x\ngh repo create o/x \\\n  --private \\\n  --push"}}),
            res("Tool is running as a background task with task id: s-1/task-4", status="RUNNING"),
            ("SYSTEM_MESSAGE", {"content": 'Task id "s-1/task-4" finished with result:\nCommand exited with code 0.\n'
                                           "To https://github.com/o/x.git\n * [new branch]      HEAD -> main\n"}),
            plan({"name": "run_command", "args": {"CommandLine": 'git commit -m again && git push || echo "tmp clean"'}}),
            res("Command exited with code 0.\n\nCommand output:\nrefcheck: pointers that do not resolve\ntmp clean"),
            plan({"name": "run_command", "args": {"CommandLine": "git push --dry-run origin main"}}),
            res("Command exited with code 0.\n\nCommand output:\nTo https://github.com/o/y.git\n   1111111..2222222  main -> main"),
        ])
        self.assertEqual((p.commits, p.pushes), (1, 1))
        self.assertEqual([a[1] for a in p.unlanded], ["commit", "push"])  # the masked attempt, shown not counted
        p.spend = S.spend(p)
        self.assertIn("attempts with no landing seen", R.proc_block(p, 1, 1, lambda q: q.path, None, {}, None, {})[0])

    def test_antigravity_nonzero_exit_is_an_error_and_hook_label_needs_a_git_write(self):
        """`git log` plus a path named ...reminder-hook was once labelled a hook rejection."""
        plan = lambda cmd: ("PLANNER_RESPONSE", {"model": "m", "tool_calls": [{"name": "run_command", "args": {"CommandLine": cmd}}]})
        res = lambda text: ("GENERIC", {"content": text})
        p = self._agy([
            ("USER_INPUT", {"content": "<USER_REQUEST>check</USER_REQUEST>"}),
            plan("git log --oneline -3; python3 check_plan.py ~/plans/*/plan.md"),
            res("Command exited with code 1.\n\nCommand output:\nb1fda82 sources\n~/plans/reminder-hook: # Plan: a reminder hook"),
            plan("git add a && git commit -m x"),
            res("Command exited with code 1.\n\nCommand output:\npre-commit: gitleaks found a secret in the staged diff"),
            plan("git add a && git commit -m x"),
            res("Command exited with code 1.\n\nCommand output:\nrefcheck: pointers that do not resolve"),
        ])
        self.assertEqual([k for _, _, k, _ in p.errs], ["exit 1", "hook rejected", "commit refused"])
        self.assertEqual(L.error_kind("No such file or directory: reminder-hook", "for r in a b; do git -C $r log; done"), "ENOENT")

    def test_git_write_attribution_on_paired_diagnostics(self):
        card_exit = (
            "usage: card [-h]\n"
            "card: error: merged requires a verified merge SHA and remote reference\n"
            "Command exited with code 2"
        )
        fixtures = (
            ('card event merged --note "git commit pending"', card_exit, ("exit 2", [], 0)),
            ('git commit -m "message"', "fatal: index update failed\nCommand exited with code 128",
             ("commit refused", ["commit"], 0)),
            ('card event merged --note "pending"', card_exit, ("exit 2", [], 0)),
            ("card event --help && git commit -qm next",
             "usage: card [-h]\nCommand exited with code 0", (None, ["commit"], 0)),
            ("other-cli run && git commit -m later",
             "usage: other-cli [-h]\nother-cli: error: expected an item\nCommand exited with code 2", ("exit 2", [], 0)),
            ("other-cli run && git commit -m later",
             "other-cli: error: expected an item\nCommand exited with code 2", ("exit 2", [], 0)),
            ("git commit -m note", "refcheck: error: missing target\nCommand exited with code 1",
             ("commit refused", ["commit"], 0)),
            ("git -C demo commit -m reviewed",
             "pre-commit: error: expected a note\nfixture-lint: error: note required\nCommand exited with code 1",
             ("hook rejected", ["commit"], 0)),
            ("git -C demo commit -m reviewed",
             "check_public.py: error: private term found\nCommand exited with code 1",
             ("commit refused", ["commit"], 0)),
            ("(cd demo && env MODE=check git -C . commit -m reviewed)",
             "[main 681cadc] reviewed\nCommand exited with code 0", (None, [], 1)),
            ("{ git commit -m reviewed; }",
             "[main 681cadc] reviewed\nCommand exited with code 0", (None, [], 1)),
            ("(cd demo && git commit -m reviewed) 2>&1",
             "fixture-lint: error: note required\nCommand exited with code 1",
             ("commit refused", ["commit"], 0)),
            ("pytest && git commit -m ok",
             "pre-commit: error: expected a note\nfixture-lint: error: note required\nCommand exited with code 1",
             ("hook rejected", ["commit"], 0)),
            ("card event merged && git commit -m later",
             "card: error: hook flag invalid\nCommand exited with code 2", ("exit 2", [], 0)),
            ("card event merged && git commit -m later && git push", card_exit, ("exit 2", [], 0)),
            ("git commit -m first && card event merged", "[main 123abcd] first\n" + card_exit, ("exit 2", [], 1)),
        )
        for cmd, result, expected in fixtures:
            with self.subTest(cmd=cmd):
                p = self._agy([
                    ("USER_INPUT", {"content": "<USER_REQUEST>check</USER_REQUEST>"}),
                    ("PLANNER_RESPONSE", {"tool_calls": [
                        {"name": "run_command", "args": {"CommandLine": cmd}},
                    ]}),
                    ("GENERIC", {"status": "DONE", "content": result}),
                ])
                self.assertEqual(([kind for _, _, kind, _ in p.errs],
                                  [kind for _, kind, *_ in p.unlanded], p.commits),
                                 ([expected[0]] if expected[0] else [], expected[1], expected[2]))

    def test_shell_write_detection_keeps_arguments_and_operators_distinct(self):
        fixtures = (
            ("cd /example && env WORK_MODE=check git -C '/example repo' commit -m message", ["commit"]),
            ("(cd demo && env MODE=check git -C . commit -m reviewed)", ["commit"]),
            ("{ git commit -m reviewed; }", ["commit"]),
            ("cd /example || git commit -m fallback; printf done | git push\n", ["commit", "push"]),
            ("git push \\\n --dry-run origin main", []),
            ("env -- WORK_MODE=check git commit -m '--dry-run'", ["commit"]),
            ("git push -o '--dry-run' origin main", ["push"]),
            ('repo=$(pwd); git -C "$repo" commit -qm note', ["commit"]),
            ("arr=(git commit)", []),
            ("echo $(git commit -m x)", []),
            ("echo $( (cd demo && git commit -m x) )", []),
            ("(( git_commit = 1 ))", []),
            ("printf '%s' >& git commit", []),
            ("printf '%s' >| git commit", []),
            ("printf '%s' '&&' git commit", []),
            (r"printf '%s' \; git push", []),
            ("printf '%s' 'git commit && git push'; # git commit\nprintf done", []),
            ("cat <<'END'\ngit commit -m note\nEND\ngit push", ["push"]),
        )
        for cmd, expected in fixtures:
            with self.subTest(cmd=cmd):
                p = L.Proc("example.jsonl", "log")
                L.tool_result(p, 1, cmd, "No landing output")
                self.assertEqual([kind for _, kind, *_ in p.unlanded], expected)
        p = L.Proc("example.jsonl", "log")
        L.tool_result(p, 1, "(cd demo && git push origin main)",
                      "To https://example.com/r.git\n   1111111..2222222  main -> main\n")
        self.assertEqual((p.pushes, p.unlanded), (1, []))

    def test_quiet_commit_and_push_landed_only_when_git_history_has_them(self):
        t0, t1 = L.ts_of("2026-11-26T10:00:00Z"), L.ts_of("2026-11-26T10:00:05Z")
        p = L.Proc("x.jsonl", "log")
        p.cwd = "/repo"
        L.tool_result(p, 7, "git commit -qm a && git push -q && git log --oneline -1", "bea50b6 a\n", t0, t1)
        L.tool_result(p, 9, "git commit -qm b && git log --oneline -5", "dead999 old\n", t0, t1)
        self.assertEqual((p.commits, p.pushes, len(p.unlanded)), (0, 0, 3))
        at = int(t0.timestamp()) + 2
        fake = {"rev-parse": "/repo\n", "log": f"bea50b6f00 {at}\ndead999f00 {at - 86000}\n",
                "for-each-ref": "refs/remotes/origin/main\n",
                "reflog": f"origin/main@{{{at + 1}}}|update by push\norigin/main@{{{at - 9000}}}|update by push\n"}
        run = lambda argv: next(v for k, v in fake.items() if k in argv)
        orig = os.path.isdir
        os.path.isdir = lambda d: d == "/repo" or orig(d)
        try:
            L.reconcile([p], t0, t1, run=run)
        finally:
            os.path.isdir = orig
        self.assertEqual((p.commits, p.pushes), (1, 1))  # dead999 is in history but not from this call
        self.assertEqual([(a[0], a[1]) for a in p.unlanded], [(9, "commit")])

    def test_unanswered_brief_links_to_its_near_identical_resend(self):
        """One process had no answer; another answered the same request three minutes later."""
        def proc(brief, at, final):
            p = L.Proc(f"{at}.jsonl", "log")
            p.cwd, p.brief, p.first = "/w", (1, brief), L.ts_of(at)
            p.last = p.first
            p.final = (5, "answer") if final else None
            p.spend = (0, 0.0, {}, "x")
            return p
        stop = proc("Is ratchet worth adding to my repos? https://example.com/ratchet", "2026-11-30T05:00:00Z", False)
        redo = proc("Is ratchet worth adding to my repos?  https://example.com/ratchet ", "2026-11-30T05:03:00Z", True)
        other = proc("Unrelated question about subtitles", "2026-11-30T05:01:00Z", True)
        S.link_resends([stop, redo, other])
        self.assertIs(stop.resent_as, redo)
        self.assertIsNone(redo.resent_as)
        names = {id(stop): "P3", id(redo): "P2", id(other): "P1"}
        self.assertIn("brief re-sent as P2", R.proc_block(stop, 3, 1, lambda q: q.path, None, {}, None, names)[0])

    def test_json_quoted_secrets_redacted(self):
        sample = '{"hub_token": "relay-secret-998877", "auth_key": "abc123xyz", "ok": "public"}'
        out = L.scrub(sample, 400)
        self.assertNotIn("relay-secret-998877", out)
        self.assertNotIn("abc123xyz", out)
        self.assertIn("[REDACTED]", out)
        self.assertIn('"ok": "public"', out)

    def test_codemode_git_writes_bg_exits_and_lake_terminal_states(self):
        """Codemode commits/pushes, background .exit files, and lake failed/unknown runs."""
        with tempfile.TemporaryDirectory() as tmp:
            bg_dir = os.path.join(tmp, "runs", "background")
            os.makedirs(bg_dir)
            open(os.path.join(bg_dir, "bg-aa11bb22.exit"), "w").write("0\n")
            open(os.path.join(bg_dir, "bg-aa11bb22.log"), "w").write("tests passed\n")
            open(os.path.join(bg_dir, "bg-cc33dd44.exit"), "w").write("1\n")
            open(os.path.join(bg_dir, "bg-cc33dd44.log"), "w").write("orphan failed\n")
            t0 = L.ts_of("2026-12-02T19:00:00Z")
            t1 = L.ts_of("2026-12-02T20:00:00Z")
            os.utime(os.path.join(bg_dir, "bg-aa11bb22.exit"), (t0.timestamp() + 60, t0.timestamp() + 60))
            os.utime(os.path.join(bg_dir, "bg-cc33dd44.exit"), (t0.timestamp() + 90, t0.timestamp() + 90))
            log_path = os.path.join(tmp, "p14.jsonl")
            entries = [
                {"type": "session", "id": "s14", "cwd": "/repo", "timestamp": "2026-12-02T19:15:00Z"},
                {"type": "message", "timestamp": "2026-12-02T19:15:01Z", "message": {"role": "user", "content": "Ship stage 1."}},
                {"type": "message", "timestamp": "2026-12-02T19:23:27Z", "message": {"role": "assistant", "content": [
                    {"type": "toolCall", "id": "c1", "name": "codemode", "arguments": {"code": "await tools.bash({command:`cd /repo && git commit -q -m fail`})"}}
                ]}},
                {"type": "message", "timestamp": "2026-12-02T19:23:29Z", "message": {"role": "toolResult", "toolCallId": "c1", "content": "pre-commit: refused"}},
                {"type": "message", "timestamp": "2026-12-02T19:23:43Z", "message": {"role": "assistant", "content": [
                    {"type": "toolCall", "id": "c2", "name": "codemode", "arguments": {"code": "await tools.bash({command:`cd /repo && git commit -q -m a && git push -q origin main`})"}}
                ]}},
                {"type": "message", "timestamp": "2026-12-02T19:23:50Z", "message": {"role": "toolResult", "toolCallId": "c2", "content": "a6f87b1 ok"}},
                {"type": "message", "timestamp": "2026-12-02T19:24:00Z", "message": {"role": "assistant", "content": [
                    {"type": "toolCall", "id": "c3", "name": "codemode", "arguments": {"code": "await tools.background({command:`npm test`})"}}
                ]}},
                {"type": "message", "timestamp": "2026-12-02T19:24:01Z", "message": {"role": "toolResult", "toolCallId": "c3", "content": f"Started bg-aa11bb22 (pid 99, log {bg_dir}/bg-aa11bb22.log)."}},
            ]
            with open(log_path, "w") as fh:
                for row in entries:
                    fh.write(json.dumps(row) + "\n")
            bg = []
            p = L.scan(log_path, t0, t1, set(), {}, bg, [])
            at = int(L.ts_of("2026-12-02T19:23:45Z").timestamp())
            fake = {"rev-parse": "/repo\n", "log": f"a6f87b1000 {at}\n",
                    "for-each-ref": "refs/remotes/origin/main\n", "reflog": f"origin/main@{{{at + 1}}}|update by push\n"}
            orig = os.path.isdir
            os.path.isdir = lambda d: d == "/repo" or orig(d)
            try:
                L.reconcile([p], t0, t1, run=lambda argv: next(v for k, v in fake.items() if k in argv))
            finally:
                os.path.isdir = orig
            self.assertEqual((p.commits, p.pushes), (1, 1))
            self.assertEqual([(a[1]) for a in p.unlanded], ["commit"])  # refused c1 stays unlanded
            joined = L.join_bg_exits(bg, [p], [bg_dir], t0, t1)
            by_id = {r["id"]: r for r in joined}
            self.assertEqual(by_id["bg-aa11bb22"]["exit"], "0")
            self.assertIs(by_id["bg-aa11bb22"]["proc"], p)
            self.assertEqual(by_id["bg-cc33dd44"]["exit"], "1")
            self.assertIsNone(by_id["bg-cc33dd44"]["proc"])

            # Lake terminal states: run_stopped w/ error -> failed; call_intent only -> unknown (reason preserved)
            lake = os.path.join(tmp, "lake")
            for rid, evs in [
                ("20261202T190100Z-aaaaaa", [("call_intent", "2026-12-02T19:01:01Z", {})]),
                ("20261202T190200Z-bbbbbb", [("run_stopped", "2026-12-02T19:02:05Z", {"reason": "repair call failed: empty"})]),
            ]:
                ed = os.path.join(lake, "runs", rid, "events")
                os.makedirs(ed)
                with open(os.path.join(lake, "runs", rid, "run.json"), "w") as fh:
                    json.dump({"run_id": rid, "job": "039", "purpose": "stage2", "started_utc": evs[0][1]}, fh)
                for idx, (k, u, ex) in enumerate(evs, 1):
                    with open(os.path.join(ed, f"{idx:06d}.json"), "w") as fh:
                        json.dump({"kind": k, "utc": u, **ex}, fh)
            items = {it["id"]: it for it in V.load_lake(lake, t0, t1)}
            self.assertEqual(items["20261202T190100Z-aaaaaa"]["detail"], "unknown")
            self.assertIn("unknown", items["20261202T190100Z-aaaaaa"]["reason"])
            self.assertEqual(items["20261202T190200Z-bbbbbb"]["detail"], "failed")
            self.assertIn("empty", items["20261202T190200Z-bbbbbb"]["reason"])

    def test_runs_through_a_link_from_another_project(self):
        """install.sh links digest.py into ~/.local/bin, so it may lean on nothing outside its own folder."""
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            log = self._pi_log(tmp, "s.jsonl", "s1", [
                {"role": "user", "content": "Hello."},
                {"role": "assistant", "usage": {"totalTokens": 7}, "content": [{"type": "text", "text": "ok"}]}])
            link, project = os.path.join(tmp, "skills-digest"), os.path.join(tmp, "project")
            os.symlink(os.path.join(os.path.dirname(os.path.abspath(__file__)), "digest.py"), link)
            subprocess.run(["git", "init", "-q", project], check=True)
            p = subprocess.run([sys.executable, link, "--since", "2026-11-25T09:00:00Z", "--until",
                                "2026-11-25T11:00:00Z", "--repo", project, log],
                               cwd=project, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("7 tokens in all", p.stdout)

    def test_no_arguments_means_the_last_day_of_the_usual_logs_and_this_librarys_skills(self):
        import datetime as dt
        import subprocess
        now = dt.datetime.now(dt.timezone.utc)
        at = lambda hours: (now - dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
        ask = lambda sid, hours, tokens: [
            {"type": "user", "sessionId": sid, "cwd": "/w", "timestamp": at(hours), "message": {"role": "user", "content": "Go."}},
            {"type": "assistant", "sessionId": sid, "cwd": "/w", "timestamp": at(hours - 0.5), "message": {
                "id": sid, "model": "m", "usage": {"input_tokens": tokens, "output_tokens": 0},
                "content": [{"type": "tool_use", "id": "t", "name": "Skill", "input": {"skill": "verify"}}]}}]
        with tempfile.TemporaryDirectory() as home:
            folder = os.path.join(home, ".claude", "projects", "w")
            os.makedirs(folder)
            for sid, hours, tokens in (("new", 2, 100), ("old", 100, 5000)):
                with open(os.path.join(folder, sid + ".jsonl"), "w") as fh:
                    fh.writelines(json.dumps(row) + "\n" for row in ask(sid, hours, tokens))
            script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "digest.py")
            run = lambda *args: subprocess.run([sys.executable, script, *args], env=dict(os.environ, HOME=home), cwd=home,
                                               capture_output=True, text=True, check=True).stdout
            day, week, dated = run(), run("--days", "7"), run("--since", (now - dt.timedelta(days=9)).strftime("%Y-%m-%d"))
        self.assertIn("100 tokens in all", day)
        self.assertIn("5,100 tokens in all", week)
        self.assertIn("5,100 tokens in all", dated)
        self.assertIn("| principles | 0 | 0 | - |", day)  # never opened still shows, as zero



class WorkerHistoryTests(unittest.TestCase):
    def setUp(self):
        from pathlib import Path
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.bin = self.home / "skills-digest"
        self.bin.symlink_to(Path(__file__).resolve().with_name("digest.py"))
        self.history = self.home / ".local/state/worker-dispatch/history.jsonl"
        self.history.parent.mkdir(parents=True)

    def render(self, *args):
        import subprocess
        env = dict(os.environ, HOME=str(self.home))
        env.pop("RETRO_WORKER_HISTORY", None)
        return subprocess.run([sys.executable, str(self.bin), "--since", "2026-12-25T00:00:00Z",
                               "--until", "2026-12-27T00:00:00Z", *args], cwd=self.home,
                              env=env, capture_output=True, text=True, check=True).stdout

    def write_rows(self, *rows):
        self.history.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")

    def test_worker_history_reports_exact_totals_and_uses_the_digest_window(self):
        run = {"provider": "deepseek", "model": "deepseek-v4.1-flash", "effort": "high",
               "service": "deepseek-free", "started_at": "2026-12-25T10:00:00Z", "exit_code": 0}
        self.write_rows(
            dict(run, run_id="a", status="running_detached", tokens=None, finished_at=None),
            dict(run, run_id="a", status="orca_exited", tokens={"input": 2_000_000, "cache_read": 14_000_000,
                 "output": 1_000_000, "total": 17_000_000}, finished_at="2026-12-25T10:30:00Z"),
            dict(run, run_id="b", tokens={"total": 720_000}, exit_code=7, finished_at="2026-12-26T01:00:00Z"),
            dict(run, run_id="early", tokens={"total": 123}, finished_at="2026-12-24T23:59:59Z"),
            dict(run, run_id="late", tokens={"total": 456}, finished_at="2026-12-27T00:00:00Z"))
        out = self.render()
        self.assertIn("2 runs; 17,720,000 reported tokens from 2 runs; 0 token totals unavailable.", out)
        self.assertIn("| deepseek/deepseek-v4.1-flash | high | deepseek-free | 17,000,000 | 0 | "
                      "2026-12-25T10:00:00Z | 2026-12-25T10:30:00Z | 2 |", out)
        self.assertIn("| 720,000 | 7 | 2026-12-25T10:00:00Z | 2026-12-26T01:00:00Z | 3 |", out)
        self.assertNotIn("2026-12-24T23:59:59Z", out)

    def test_worker_history_missing_or_empty_is_distinct_from_usage(self):
        alternate = self.home / "alternate.jsonl"
        self.assertIn("History file not found.", self.render("--worker-history", str(alternate)))
        alternate.touch()
        self.assertIn("No worker-dispatch runs in this window.", self.render("--worker-history", str(alternate)))

    def test_worker_history_null_is_unavailable_not_zero(self):
        run = {"started_at": "2026-12-25T09:00:00Z", "provider": "offline", "model": "fixture"}
        self.write_rows(dict(run, run_id="legacy", tokens=None))
        out = self.render()
        self.assertIn("1 run; no token totals reported; 1 token total unavailable.", out)
        self.assertIn("| offline/fixture | — | — | unavailable | unavailable |", out)
        self.write_rows(dict(run, run_id="legacy", tokens=None),
                        dict(run, run_id="zero", tokens={"total": 0}, exit_code=0))
        self.assertIn("2 runs; 0 reported tokens from 1 run; 1 token total unavailable.", self.render())


    def test_worker_history_falls_back_to_valid_token_components(self):
        run = {"started_at": "2026-12-25T09:00:00Z", "provider": "offline"}
        cases = (
            ("components", {"input": 11, "output": 13, "reasoning": 17, "cache_read": 19, "cache_write": 23},
             "complete", "83"),
            ("partial", {"total": None, "input": True, "output": 7, "reasoning": -4,
                         "cache_read": "5", "cache_write": 4.5}, "partial", "7 (partial)"),
            ("invalid-total", {"total": False, "input": 2}, "complete", "2"),
            ("explicit-total", {"total": 3, "input": 100}, "complete", "3"),
            ("explicit-zero", {"total": 0, "input": 100}, "complete", "0"),
            ("component-zero", {"input": 0}, "complete", "0"),
            ("empty", {}, "complete", "unavailable"),
            ("missing", None, "complete", "unavailable"),
            ("invalid", {"total": -1, "output": False, "input": "9", "reasoning": -1, "other": 4},
             "complete", "unavailable"),
        )
        self.write_rows(*(dict(run, run_id=name, model=name, tokens=tokens, usage_coverage=coverage)
                          for name, tokens, coverage, _ in cases))
        out = self.render()
        for name, _, _, expected in cases:
            with self.subTest(case=name):
                self.assertIn(f"| offline/{name} | — | — | {expected} |", out)
        self.assertIn("9 runs; 95 reported tokens from 6 runs; 3 token totals unavailable.", out)

    def test_worker_history_distinguishes_launch_exit_from_worker_exit(self):
        run = {"started_at": "2026-12-25T09:00:00Z", "provider": "offline", "exit_code": 0}
        active = ("running_detached", "running_orca_tab", "launching_orca_tab")
        self.write_rows(*(dict(run, run_id=status, model=status, status=status, finished_at=None)
                          for status in active),
                        dict(run, run_id="done", model="done", status="orca_exited",
                             finished_at="2026-12-25T10:00:00Z"))
        out = self.render()
        for status in active:
            with self.subTest(status=status):
                self.assertIn(f"| offline/{status} | — | — | unavailable | 0 (launch only) |", out)
        self.assertIn("| offline/done | — | — | unavailable | 0 |", out)


class OwnerTurnsAndSkillReadsTests(unittest.TestCase):
    """Protects review-record completeness: one digest listed 1 of 68 owner turns, no codemode SKILL.md
    reads, and a phantom '{charter,...}' skill. testdata/am4 keeps that window's shape with every text
    replaced (owner text -> 'owner turn N', code -> its tools.read calls, results -> front-matter name
    lines), plus a forked mirror, a chat-log mirror, a relay, a probe and failed/unseen reads."""

    def test_saved_sample_counts_each_owner_turn_once_and_confirmed_skill_reads(self):
        import shutil
        import subprocess
        here = os.path.dirname(os.path.abspath(__file__))
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "am4")
            shutil.copytree(os.path.join(here, "testdata", "am4"), root)
            fake_key = "sk-" + "a1b2c3d4e5f6g7h8i9"
            s6 = os.path.join(root, "home/.pi/agent/sessions/--home--/2026-12-05T05-24-03Z_s6.jsonl")
            with open(s6, "a") as fh:
                fh.write(json.dumps({"type": "message", "timestamp": "2026-12-05T08:14:00Z", "message": {
                    "role": "user", "content": [{"type": "text", "text": f"owner turn 68 key={fake_key}"}]}}) + "\n")
            h = os.path.join(root, "home")
            out = subprocess.run(
                [sys.executable, os.path.join(here, "digest.py"), "--since", "2026-12-05T00:00:00Z",
                 "--until", "2026-12-05T08:15:00Z", "--max-chars", "400000",
                 "--settings", os.path.join(root, "settings.json"),
                 "--records", f"{h}/.optchat/profiles/*/runs/*.optchat.json",
                 f"{h}/.pi/agent/sessions/**/*.jsonl", f"{h}/.optchat/profiles/*/runs/*.jsonl",
                 f"{h}/.optchat/profiles/*/main/*.jsonl",
                 f"{h}/.gemini/antigravity-cli/brain/*/.system_generated/logs/transcript_full.jsonl"],
                capture_output=True, text=True, check=True).stdout
        users = out.split("## The user's messages", 1)[1].split("\n## ", 1)[0]
        turns = [ln for ln in users.splitlines() if ln.startswith("- ")]
        self.assertIn("(69 turns,", users)  # 67 Pi + the added one + 1 Antigravity
        said = [ln.rsplit("\x60: ", 1)[1] for ln in turns]
        pi = [s for s in said if s.startswith("owner turn ")]
        self.assertEqual(len(pi), 68)
        self.assertEqual(len(set(pi)), 68)  # mirrors (fork copy, chat-log copy) listed once
        self.assertEqual(said.count("antigravity owner turn"), 1)
        for gone in ("_fork.jsonl", "/main/", "/runs/", "probe", "helper brief", "T3 Code", "Reply with exactly"):
            self.assertNotIn(gone, users)
        self.assertNotIn(fake_key, out)
        self.assertIn("[REDACTED]", users)
        skills = out.split("## Skills:", 1)[1].split("\n## ", 1)[0]
        rows = {ln.split(" | ")[0][2:]: ln for ln in skills.splitlines() if ln.startswith("| ") and "---" not in ln}
        self.assertEqual([k for k in rows if "not installed" not in k][1:], ["pathfinder", "climb", "orient"])
        self.assertFalse(any("{" in k for k in rows))  # brace rows expanded, '!' rows excluded
        self.assertIn("| pathfinder | 3 | 2 |", rows["pathfinder"])  # codemode reads, confirmed by front matter
        self.assertIn("| climb | 1 | 1 | P5:7 (codemode partial) |", rows["climb"])
        self.assertIn("(read partial)", rows["gauge (not installed)"])
        self.assertIn("| 0 | 0 | P5:7 (codemode unseen) |", rows["locate (not installed)"])
        self.assertFalse(any(k.startswith(("missing", "optimize")) for k in rows))  # failed read; a brief's words


if __name__ == "__main__":
    unittest.main()
