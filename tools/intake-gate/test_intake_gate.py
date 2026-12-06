#!/usr/bin/env python3
"""Tests for intake_gate.py: states, transitions, tool classes, adapter stdout contracts."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, "intake_gate.py")
spec = importlib.util.spec_from_file_location("intake_gate", GATE)
ig = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ig)

I, A, P, T = ig.INTAKE, ig.AWAITING, ig.APPROVED, ig.TRIVIAL


class Env(unittest.TestCase):
    """Each test gets its own config, state dir and log; headless bypass vars cleared."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="intake-gate-test-")
        self.cfg = os.path.join(self.tmp, "config.json")
        self.log = os.path.join(self.tmp, "events.jsonl")
        self.saved = {k: os.environ.get(k) for k in
                      ("INTAKE_GATE_CONFIG", "INTAKE_GATE_STATE_DIR", "INTAKE_GATE_LOG",
                       "INTAKE_GATE_BYPASS", "WD_RUN_ID", "SKILLS_POLICY_CONFIG")}
        os.environ["INTAKE_GATE_CONFIG"] = self.cfg
        os.environ["INTAKE_GATE_STATE_DIR"] = os.path.join(self.tmp, "state")
        os.environ["INTAKE_GATE_LOG"] = self.log
        os.environ.pop("INTAKE_GATE_BYPASS", None)
        os.environ.pop("WD_RUN_ID", None)
        os.environ.pop("SKILLS_POLICY_CONFIG", None)
        self.mode("observe")

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    def mode(self, mode, mid="conservative", extra_ro=None):
        data = {"mode": mode, "mid_session": mid}
        if extra_ro is not None:
            data["extra_read_only_cmds"] = extra_ro
        with open(self.cfg, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def run_cli(self, sub, payload, env_extra=None):
        env = dict(os.environ)
        env.update(env_extra or {})
        data = payload if isinstance(payload, str) else json.dumps(payload)
        r = subprocess.run([sys.executable, GATE, sub], input=data, capture_output=True, text=True,
                           env=env, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def events(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]


SUBSTANTIVE = ("Build a retry and dead-letter queue for our webhook delivery service so failed "
               "posts are retried with backoff and parked after five attempts.")


class TestClassifyTurn(unittest.TestCase):
    def test_empty_keeps_prev(self):
        self.assertEqual(ig.classify_turn("   ", A)[0], A)
        self.assertEqual(ig.classify_turn("", None)[0], T)

    def test_lock_prefix_always_intake(self):
        for p in ("formulate: fix typo in x.py", "/formulate the plan", "FORMULATE: go", "frame: inspect"):
            for prev in (None, P, T, A):
                self.assertEqual(ig.classify_turn(p, prev)[0], I, (p, prev))

    def test_bypass_prefix(self):
        for p in ("! build the whole system", "quick: refactor the pipeline", "Just: do it"):
            self.assertEqual(ig.classify_turn(p, A)[0], T, p)

    def test_approval_from_locked_states(self):
        for p in ("go", "Go ahead.", "go with recommendations", "proceed!", "LGTM", "yes, proceed",
                  "ship it", "option 2", "1a", "ok go",
                  "Go ahead with recommendation 1 and update the timeout to 30s in config.py",
                  "yes and keep the old table around for a week",
                  "Go ahead with option 1 — should we also update the README?"):
            for prev in (I, A):
                self.assertEqual(ig.classify_turn(p, prev)[0], P, (p, prev))

    def test_approval_blockers(self):
        for p in ("go? or wait", "yes but wait for the review", "no", "proceed? not sure",
                  "yes but don't touch the schema", "go ahead but hold the deploy",
                  "yes, not yet"):
            self.assertNotEqual(ig.classify_turn(p, A)[0], P, p)

    def test_approval_needs_locked_prev(self):
        self.assertNotEqual(ig.classify_turn("go", None)[0], P)
        self.assertNotEqual(ig.classify_turn("go", T)[0], P)

    def test_approval_word_boundary(self):
        self.assertFalse(ig.is_approval("good morning, now design the new billing system for us"))

    def test_long_approval_prefix_not_approval(self):
        p = "yes " + "word " * 30
        self.assertFalse(ig.is_approval(p))

    def test_trivial_lookups_and_long_info_questions(self):
        for p in ("Check git status and tell me which branch we're on", "what is a vector clock",
                  "where is the config loaded?", "git status", "list the open ports",
                  "explain this error", "how do I rebase onto main", "Is the test green?",
                  "What is the difference between an advisory prose rule and a deterministic pre-commit hook when multiple agents work concurrently across branches?"):
            self.assertEqual(ig.classify_turn(p, None)[0], T, p)

    def test_question_mark_with_scope_verb_stays_intake_regression(self):
        for p in ("Can you refactor auth and migrate the database?",
                  "Could you build a retry queue for webhooks?",
                  "Should we architect a new billing pipeline?"):
            self.assertEqual(ig.classify_turn(p, None)[0], I, p)

    def test_trivial_one_line_fix(self):
        for p in ("Fix the typo in README.md", "rename `fooBar` to `foo_bar`",
                  "fix the off-by-one in paginate()", "bump the timeout in config.py to 30"):
            self.assertEqual(ig.classify_turn(p, None)[0], T, p)

    def test_scope_verbs_block_trivial(self):
        self.assertEqual(ig.classify_turn("refactor `parse` in parser.py", None)[0], I)
        self.assertEqual(ig.classify_turn("implement retries in client.py", None)[0], I)

    def test_trivial_keeps_approved(self):
        self.assertEqual(ig.classify_turn("what is in config.py?", P)[0], P)

    def test_substantive_start_is_intake(self):
        self.assertEqual(ig.classify_turn(SUBSTANTIVE, None)[0], I)
        self.assertEqual(ig.classify_turn("make the search better", None)[0], I)

    def test_locked_stays_intake_on_more_discussion(self):
        self.assertEqual(ig.classify_turn("I think the backoff should be longer though", A)[0], I)

    def test_mid_session_conservative(self):
        self.assertEqual(ig.classify_turn("also handle the empty list case", P)[0], P)
        self.assertEqual(ig.classify_turn("now add tests for the retry path", P)[0], P)
        self.assertEqual(ig.classify_turn("make the log line shorter", P)[0], P)
        self.assertEqual(ig.classify_turn(SUBSTANTIVE, P)[0], P)
        self.assertEqual(ig.classify_turn(SUBSTANTIVE + " Add a dashboard too.", P)[0], I)
        shift = "Next, build a metrics dashboard. Then design the alerting rules for it."
        self.assertEqual(ig.classify_turn(shift, P)[0], P)
        shift2 = "Different topic. Research vendors for a hosted queue and plan the migration."
        self.assertEqual(ig.classify_turn(shift2, P)[0], I)

    def test_mid_session_strict(self):
        self.assertEqual(ig.classify_turn("make the log line shorter", P, "strict")[0], I)
        self.assertEqual(ig.classify_turn("what is in config.py?", P, "strict")[0], P)


class TestClassifyTool(unittest.TestCase):
    def k(self, harness, name, inp=None, extra_cmds=None):
        return ig.classify_tool(harness, name, inp or {}, extra_cmds)[0]

    def test_allow_and_deny_lists(self):
        for h, names in ig.READ_ONLY_TOOLS.items():
            for n in names:
                self.assertEqual(self.k(h, n), "read_only", (h, n))
        for h, names in ig.MUTATING_TOOLS.items():
            for n in names:
                self.assertEqual(self.k(h, n), "mutating", (h, n))

    def test_unknown_tool_mutating(self):
        self.assertEqual(self.k("pi", "mystery_tool"), "mutating")
        self.assertEqual(self.k("claude", "read"), "mutating")

    def sh(self, cmd, extra_cmds=None):
        return ig.classify_shell(cmd, extra_cmds)[0]

    def test_read_only_shell_and_externalized_extra_cmds(self):
        for c in ("ls -la", "cat a.txt | grep foo | wc -l", "git status && git log --oneline -5",
                  "git diff HEAD~1 2>/dev/null", "rg pattern src >/dev/null 2>&1", "df -h; free -m",
                  "find . -name '*.py'", "git remote -v", "git -C /tmp/x branch", "echo 'a > b'",
                  "python3 -c 'print(1)'", "node -e 'console.log(2)'",
                  "worker-dispatch preflight", "worker-dispatch plan --stdin", "worker-dispatch --help",
                  "curl -s https://example.com", "curl -X GET https://x",
                  "sed -n 1,5p f.txt", "FOO=1 ls", "timeout 5 cat f", "cd sub && ls", ""):
            self.assertEqual(self.sh(c), "read_only", c)
        self.assertEqual(self.sh("mycli status"), "mutating")
        self.assertEqual(self.sh("mycli status", [["mycli", "status"]]), "read_only")

    def test_mutating_shell(self):
        for c in ("echo hi > f", "echo hi >> f", "ls 1> out", "ls 2> err.log", "cat a | tee b",
                  "sed -i s/a/b/ f", "rm -rf x", "mv a b", "cp a b", "mkdir d", "touch f",
                  "chmod +x f", "chown u f", "ln -s a b", "dd if=a of=b", "install a b",
                  "git commit -m x", "git push", "git add .", "git checkout main", "git reset --hard",
                  "git stash", "git clone u", "git branch -D x", "git branch newb",
                  "git remote add o u", "npm install", "npm ci", "npm run build", "pip install x",
                  "uv add x", "uv sync", "worker-dispatch run x", "worker-dispatch clean",
                  "curl -X POST https://x", "curl -d a=b https://x", "curl -o f https://x",
                  "curl -O https://x/f", "curl --data @f https://x",
                  "python3 -c 'open(\"f\",\"w\").write(\"x\")'",
                  "python3 -c 'import pathlib; pathlib.Path(\"f\").write_text(\"x\")'",
                  "node -e 'require(\"fs\").writeFileSync(\"f\",\"x\")'",
                  "python3 -c 'import os; os.unlink(\"f\")'", "python3 script.py",
                  "find . -delete", "find . -exec rm {} ;", "ls && rm x", "ls || rm x", "ls; rm x",
                  "xargs rm < list", "sudo ls", "make", "echo $(rm x)", "echo `rm x`", "ls | xargs"):
            self.assertEqual(self.sh(c), "mutating", c)

    def test_shell_tool_fields(self):
        self.assertEqual(self.k("agy", "run_command", {"CommandLine": "rm x"}), "mutating")
        self.assertEqual(self.k("agy", "run_command", {"CommandLine": "ls"}), "read_only")
        self.assertEqual(self.k("claude", "Bash", {"command": "git push"}), "mutating")
        self.assertEqual(self.k("pi", "bash", {"command": "git status"}), "read_only")

    def test_batch_checks(self):
        ok = {"commands": [{"command": "ls"}, {"command": "git diff"}]}
        bad = {"commands": [{"command": "ls"}, {"command": "rm x"}]}
        self.assertEqual(self.k("agy", ig.BATCH_TOOL, ok), "read_only")
        self.assertEqual(self.k("agy", ig.BATCH_TOOL, bad), "mutating")
        self.assertEqual(self.k("agy", ig.BATCH_TOOL, {}), "mutating")

    def test_codemode(self):
        cm = lambda code: self.k("pi", "codemode", {"code": code})
        self.assertEqual(cm('const a = await tools.read({path: "x"}); await tools.grep({pattern: "y"});'), "read_only")
        self.assertEqual(cm('await tools.bash({ command: "git status" })'), "read_only")
        self.assertEqual(cm("await tools.bash({command: 'ls -la'})"), "read_only")
        self.assertEqual(cm('await tools.write({path: "x", content: "y"})'), "mutating")
        self.assertEqual(cm('await tools.edit({path: "x"})'), "mutating")
        self.assertEqual(cm('await tools.spawn({task: "x"})'), "mutating")
        self.assertEqual(cm('await tools.swarm({})'), "mutating")
        self.assertEqual(cm('await tools.bash({command: "rm -rf x"})'), "mutating")
        self.assertEqual(cm('await tools.bash({command: cmd})'), "mutating")
        self.assertEqual(cm('await tools.bash({command: `ls ${d}`})'), "mutating")
        self.assertEqual(cm('await tools["write"]({path: "x"})'), "mutating")
        self.assertEqual(cm('await tools.grep({pattern: "tools.write", path: "src"})'), "read_only")
        self.assertEqual(cm('await tools.bash({command: "sort -u file.txt"})'), "read_only")
        self.assertEqual(cm('await tools.bash({command: "sort -o out.txt file.txt"})'), "mutating")
        self.assertEqual(cm('await tools.bash({command: "sort --output=out.txt file.txt"})'), "mutating")
        self.assertEqual(cm('await tools.bash({command: "sort -uo out.txt file.txt"})'), "mutating")
        self.assertEqual(cm('return 1 + 1'), "read_only")


class TestAdapters(Env):
    def lock(self, sub="claude-prompt", key="session_id", field="prompt", sid="s1"):
        self.run_cli(sub, {key: sid, field: SUBSTANTIVE})

    def test_claude_enforce_flow(self):
        self.mode("enforce")
        out = self.run_cli("claude-prompt", {"session_id": "s1", "prompt": SUBSTANTIVE})
        j = json.loads(out)
        self.assertEqual(j["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
        self.assertIn("[intake-gate]", j["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.run_cli("claude-pre-tool", {"session_id": "s1", "tool_name": "Read",
                                                          "tool_input": {}}), "")
        out = self.run_cli("claude-pre-tool", {"session_id": "s1", "tool_name": "Write", "tool_input": {}})
        j = json.loads(out)["hookSpecificOutput"]
        self.assertEqual((j["hookEventName"], j["permissionDecision"]), ("PreToolUse", "deny"))
        self.assertIn("state=INTAKE_READ_ONLY", j["permissionDecisionReason"])
        self.assertEqual(self.run_cli("claude-stop", {"session_id": "s1"}), "")
        self.assertEqual(ig.load_state("s1")["state"], A)
        out = self.run_cli("claude-pre-tool", {"session_id": "s1", "tool_name": "Bash",
                                               "tool_input": {"command": "rm x"}})
        self.assertIn("state=AWAITING_GO", out)
        self.assertEqual(self.run_cli("claude-prompt", {"session_id": "s1", "prompt": "go ahead"}), "")
        st = ig.load_state("s1")
        self.assertEqual(st["state"], P)
        self.assertTrue(st["approved_at"])
        self.assertEqual(st["turn_count"], 2)
        self.assertEqual(self.run_cli("claude-pre-tool", {"session_id": "s1", "tool_name": "Write",
                                                          "tool_input": {}}), "")

    def test_pi_adapter_wires_before_agent_start_cue(self):
        ts_path = os.path.join(HERE, "pi-intake-gate.ts")
        with open(ts_path, encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("before_agent_start", src)
        self.assertIn("res.context", src)

    def test_bad_config_defaults_observe(self):
        with open(self.cfg, "w", encoding="utf-8") as f:
            f.write("{not json")
        self.assertEqual(ig.load_config()["mode"], "observe")
        with open(self.cfg, "w", encoding="utf-8") as f:
            json.dump({"mode": "loud", "mid_session": "odd"}, f)
        self.assertEqual(ig.load_config()["mode"], "observe")
        os.remove(self.cfg)
        self.assertEqual(ig.load_config()["mode"], "observe")

    def test_summary_counts(self):
        self.mode("observe")
        self.run_cli("claude-prompt", {"session_id": "s1", "prompt": SUBSTANTIVE})
        self.run_cli("claude-pre-tool", {"session_id": "s1", "tool_name": "Write"})
        self.run_cli("claude-pre-tool", {"session_id": "s1", "tool_name": "Read"})
        r = subprocess.run([sys.executable, GATE, "summary", "--log", self.log], capture_output=True,
                           text=True, timeout=10)
        s = json.loads(r.stdout)
        self.assertEqual(s["total_turns"], 1)
        self.assertEqual(s["would_block"], 1)
        self.assertEqual(s["allow_read_only"], 1)


if __name__ == "__main__":
    unittest.main()
