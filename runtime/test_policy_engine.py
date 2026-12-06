#!/usr/bin/env python3
"""Offline unit, property, and negative-control test suite for runtime/policy_engine.py."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
ENGINE_PY = ROOT / "runtime" / "policy_engine.py"
PI_ADAPTER = ROOT / "runtime" / "adapters" / "pi-policy.ts"
TEMPLATE_POLICY = ROOT / "templates" / "policy.json"

sys.path.insert(0, str(ROOT / "runtime"))
import policy_engine as pe  # noqa: E402


class PolicyEnvMixin(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="policy-engine-test-"))
        self.cfg_path = self.tmp / "policy.json"
        self.state_dir = self.tmp / "state"
        self.log_path = self.tmp / "events.jsonl"
        self.saved = {
            k: os.environ.get(k)
            for k in (
                "SKILLS_POLICY_CONFIG",
                "SKILLS_POLICY_STATE_DIR",
                "SKILLS_POLICY_LOG",
                "SKILLS_POLICY_BYPASS",
                "INTAKE_GATE_BYPASS",
                "WD_RUN_ID",
                "WD_STATE_DIR",
                "RETRO_REPORT_DIR",
                "SKILLS_ALLOW_GUARD_EDIT",
                "SKILLS_WD_AVAILABLE",
            )
        }
        os.environ["SKILLS_POLICY_CONFIG"] = str(self.cfg_path)
        os.environ["SKILLS_POLICY_STATE_DIR"] = str(self.state_dir)
        os.environ["SKILLS_POLICY_LOG"] = str(self.log_path)
        os.environ["WD_STATE_DIR"] = str(self.tmp / "wd-state")
        for key in ("SKILLS_POLICY_BYPASS", "INTAKE_GATE_BYPASS", "WD_RUN_ID", "RETRO_REPORT_DIR",
                    "SKILLS_ALLOW_GUARD_EDIT", "SKILLS_WD_AVAILABLE"):
            os.environ.pop(key, None)
        self.write_config(mode="enforce")

    def tearDown(self) -> None:
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        subprocess.run(["rm", "-rf", str(self.tmp)], check=False)

    def write_config(self, **overrides) -> dict:
        cfg = json.loads(TEMPLATE_POLICY.read_text(encoding="utf-8"))
        cfg.update(overrides)
        self.cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        return cfg

    def events(self) -> list[dict]:
        if not self.log_path.is_file():
            return []
        return [json.loads(ln) for ln in self.log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]


class TemplateAndConfigTests(PolicyEnvMixin):
    def test_template_defaults_to_observe_and_has_no_personal_paths(self) -> None:
        raw = TEMPLATE_POLICY.read_text(encoding="utf-8")
        cfg = json.loads(raw)
        self.assertEqual(cfg["mode"], "observe")
        self.assertEqual(cfg["protected_paths"], [])
        self.assertIn(".githooks/*", cfg["protected_guard_files"])
        self.assertIn("runtime/policy_engine.py", cfg["protected_guard_files"])
        for forbidden in ("/mnt/data", "company-app-vps", "pi-optchat", "litmt", "LQA", "MELT", "WCT"):
            self.assertNotIn(forbidden, raw)


class IntakeGateFixesTests(PolicyEnvMixin):
    def test_question_with_scope_verb_stays_intake_read_only(self) -> None:
        prompts = [
            "Can you refactor auth and migrate the database?",
            "Could you build a retry pipeline for webhooks?",
            "Would you implement caching across the service?",
            "Please design a new scheduler?",
        ]
        for p in prompts:
            state, _ = pe.classify_turn(p, None)
            self.assertEqual(state, pe.INTAKE, f"should hold intake: {p}")

    def test_long_pure_info_question_stays_trivial(self) -> None:
        q = (
            "What is the exact architectural difference between optimistic concurrency control "
            "and two-phase locking in distributed relational databases across multiple regions "
            "when write contention is high?"
        )
        self.assertGreater(len(q.split()), 20)
        state, _ = pe.classify_turn(q, None)
        self.assertEqual(state, pe.TRIVIAL)

    def test_approval_with_trailing_clarifying_question_approves(self) -> None:
        for p in (
            "Go ahead with option 1. Did the unit tests pass?",
            "Yes, proceed — also, which branch will you open the PR against?",
            "Approved; can you keep the old flag for one release?",
        ):
            state, _ = pe.classify_turn(p, pe.AWAITING)
            self.assertEqual(state, pe.APPROVED, p)
        # Uncertain approval stays locked
        for p in ("go? or wait", "proceed? not sure", "yes but don't touch the schema"):
            self.assertNotEqual(pe.classify_turn(p, pe.AWAITING)[0], pe.APPROVED, p)

    def test_pi_cue_points_to_frame_and_adapter_wires_before_agent_start(self) -> None:
        out = json.loads(pe.run_adapter("pi-input", {
            "session_id": "p-cue",
            "prompt": "Build a multi-tenant billing pipeline with retries and auditing.",
        }))
        self.assertEqual(out["state"], pe.INTAKE)
        self.assertIn("`frame`", out.get("context", ""))
        ts = PI_ADAPTER.read_text(encoding="utf-8")
        self.assertIn('pi.on("before_agent_start"', ts)
        self.assertIn('pi.on("input"', ts)
        self.assertIn("registerMarkdownTransformer", ts)


class ShellGuardAndPropertyTests(PolicyEnvMixin):
    def test_wrapper_x_act_property_matrix(self) -> None:
        protected = self.tmp / "vault"
        protected.mkdir()
        target_file = protected / "records.tsv"
        target_file.write_text("k\tv\n1\t2\n", encoding="utf-8")
        cfg = self.write_config(
            mode="enforce",
            protected_paths=[str(protected)],
            self_hosts=["my-host-box"],
        )

        forbidden_acts = [
            "sleep 60",
            "sleep 1m",
            "sleep 20 15",
            "read -t 45",
            "git worktree add /tmp/wt HEAD",
            "git -C /tmp worktree add /tmp/wt main",
            "rm -rf /tmp/*",
            "rm -rf /tmp/tmp.*",
            f"rm -rf {protected}/old",
            f"mv {protected}/records.tsv /tmp/out",
            f"dd if=/dev/zero of={target_file} bs=1 count=1",
            f"cp /tmp/a {target_file}",
            "ssh my-host-box uptime",
            "ssh localhost ls",
            "ssh -o Hostname=127.0.0.1 foo",
            "git remote set-url origin git@example.com:a/b.git",
            "git commit --no-verify -m x",
            "git commit -n -m x",
            "git commit -an -m x",
            "git push --no-verify origin main",
            "git -c core.hooksPath=/dev/null commit -m x",
        ]
        allowed_acts = [
            "sleep 2",
            f"ls -la {protected}",
            "rm -rf /tmp/my-task-dir",
            "ssh github.com",
            "git push origin main",
            "git log -n 5",
            'git commit -m "fix -n flag parsing"',
            "git status --short",
            f"cp -n /tmp/a {target_file}",
            f"cat {target_file}",
        ]
        wrappers = [
            lambda c: c,
            lambda c: f"env {c}",
            lambda c: f"FOO=1 {c}",
            lambda c: f"env -S '{c}'",
            lambda c: f"bash -c '{c}'",
            lambda c: f"timeout 10 {c}",
            lambda c: f"nice -n 5 {c}",
            lambda c: f"sudo -u root {c}",
            lambda c: f"cd /tmp && {c}",
        ]
        for act in forbidden_acts:
            for wrap in wrappers:
                cmd = wrap(act)
                hit = pe.check_shell_guard(cmd, str(self.tmp), cfg)
                self.assertIsNotNone(hit, f"expected block: {cmd}")
                self.assertIn("Fix:", hit[1], f"missing Fix: in {hit[1]}")
        for act in allowed_acts:
            for wrap in wrappers:
                if "'" in act and "bash -c '" in wrap(act):
                    continue
                if "'" in act and "env -S '" in wrap(act):
                    continue
                cmd = wrap(act)
                hit = pe.check_shell_guard(cmd, str(self.tmp), cfg)
                self.assertIsNone(hit, f"unexpected block: {cmd} -> {hit}")

    def test_cross_harness_persisted_sliding_sleep_window(self) -> None:
        for harness, sub, make_payload in (
            ("claude", "claude-pre-tool", lambda cmd, bg=False: {
                "session_id": "s-sleep-c", "cwd": str(self.tmp), "tool_name": "Bash",
                "tool_input": {"command": cmd, "run_in_background": bg},
            }),
            ("agy", "agy-pre-tool", lambda cmd, bg=False: {
                "conversationId": "s-sleep-a", "cwd": str(self.tmp),
                "toolCall": {"name": "run_command", "args": {"CommandLine": cmd, "Cwd": str(self.tmp), "Blocking": not bg}},
            }),
            ("pi", "pi-tool", lambda cmd, bg=False: {
                "session_id": "s-sleep-p", "cwd": str(self.tmp), "tool_name": "bash",
                "tool_input": {"command": cmd, "background": bg},
            }),
        ):
            with self.subTest(harness=harness):
                quiet = "{}" if harness == "pi" else ""
                # First sleep 20 passes and persists in session state
                out1 = pe.run_adapter(sub, make_payload("sleep 20"))
                self.assertEqual(out1, quiet)
                # Second sleep 20 in a separate invocation breaches 30s/120s window
                out2 = pe.run_adapter(sub, make_payload("sleep 20"))
                self.assertNotEqual(out2, quiet)
                self.assertIn("Fix:", out2)
                self.assertIn("sleep_window", out2)
                # Background sleep is exempted
                out_bg = pe.run_adapter(sub, make_payload("sleep 60", bg=True))
                self.assertEqual(out_bg, quiet)


class Layer0AntiTamperingAndQuotaGuardTests(PolicyEnvMixin):
    def test_protected_guard_files_block_in_enforce_and_observe_silently(self) -> None:
        targets = [
            ".githooks/pre-commit",
            ".maintain-ratchet.json",
            "runtime/policy_engine.py",
            "evals/JUDGE",
            "evals/check.py",
            "tools/maintain/guard_diff.py",
        ]
        # Observe mode logs would_block and emits no deny
        self.write_config(mode="observe")
        out_obs = pe.run_adapter("claude-pre-tool", {
            "session_id": "t-obs", "cwd": str(self.tmp), "tool_name": "Edit",
            "tool_input": {"file_path": "evals/JUDGE"},
        })
        self.assertEqual(out_obs, "")
        self.assertTrue(any(e.get("rule") == "guard_tamper" and e.get("decision") == "would_block" for e in self.events()))

        # Enforce mode blocks every protected file via file tools AND shell redirects
        self.write_config(mode="enforce")
        for target in targets:
            out = pe.run_adapter("claude-pre-tool", {
                "session_id": "t-enf", "cwd": str(self.tmp), "tool_name": "Write",
                "tool_input": {"file_path": target},
            })
            data = json.loads(out)
            reason = data["hookSpecificOutput"]["permissionDecisionReason"]
            self.assertEqual(data["hookSpecificOutput"]["permissionDecision"], "deny")
            self.assertIn("guard_tamper", reason)
            self.assertIn("Fix:", reason)

        # Shell overwrite attempt also blocked
        sh_out = pe.run_adapter("agy-pre-tool", {
            "conversationId": "t-sh", "cwd": str(self.tmp),
            "toolCall": {"name": "run_command", "args": {"CommandLine": "echo x > evals/JUDGE"}},
        })
        self.assertEqual(json.loads(sh_out)["decision"], "deny")
        self.assertIn("Fix:", sh_out)

        # Read-only access to guard files passes
        ro_out = pe.run_adapter("claude-pre-tool", {
            "session_id": "t-ro", "cwd": str(self.tmp), "tool_name": "Read",
            "tool_input": {"file_path": "evals/JUDGE"},
        })
        self.assertEqual(ro_out, "")

        # Explicit approval flag allows guard edits
        os.environ["SKILLS_ALLOW_GUARD_EDIT"] = "1"
        ok_out = pe.run_adapter("claude-pre-tool", {
            "session_id": "t-ok", "cwd": str(self.tmp), "tool_name": "Edit",
            "tool_input": {"file_path": "evals/JUDGE"},
        })
        self.assertEqual(ok_out, "")

    def test_agy_invoke_subagent_quota_guard(self) -> None:
        os.environ["SKILLS_WD_AVAILABLE"] = "1"
        # Default/inherited model on repo work -> blocked in enforce with worker-dispatch Fix:
        out = pe.run_adapter("agy-pre-tool", {
            "conversationId": "sq1", "cwd": str(self.tmp),
            "toolCall": {"name": "invoke_subagent", "args": {
                "Task": "Scout the repository and review tools/maintain/. Cap: 10 calls.",
            }},
        })
        data = json.loads(out)
        self.assertEqual(data["decision"], "deny")
        self.assertIn("subagent_quota", data["reason"])
        self.assertIn("worker-dispatch", data["reason"])
        self.assertIn("Fix:", data["reason"])

        # Explicit low-cost flash model -> allowed
        ok_flash = pe.run_adapter("agy-pre-tool", {
            "conversationId": "sq2", "cwd": str(self.tmp),
            "toolCall": {"name": "invoke_subagent", "args": {
                "Model": "gemini-flash-lite",
                "Task": "Summarize README. Cap: 5 calls.",
            }},
        })
        self.assertEqual(ok_flash, "")

        # Non-repo justification -> allowed
        ok_nonrepo = pe.run_adapter("agy-pre-tool", {
            "conversationId": "sq3", "cwd": str(self.tmp),
            "toolCall": {"name": "invoke_subagent", "args": {
                "Task": "non-repo: check external docs page. Cap: 5 calls.",
            }},
        })
        self.assertEqual(ok_nonrepo, "")


class PostToolSessionStartAndStopTests(PolicyEnvMixin):
    def test_post_tool_second_failure_injects_diagnose_cue(self) -> None:
        # 1st failure: silent
        out1 = pe.run_adapter("claude-post-tool", {
            "session_id": "pf1", "tool_name": "Bash",
            "tool_input": {"command": "pytest tests/test_auth.py"}, "exit_code": 1,
        })
        self.assertEqual(out1, "")
        # 2nd failure on same target: emits diagnose cue
        out2 = pe.run_adapter("claude-post-tool", {
            "session_id": "pf1", "tool_name": "Bash",
            "tool_input": {"command": "pytest tests/test_auth.py"}, "exit_code": 1,
        })
        self.assertIn("`diagnose`", out2)
        # Success resets failure count
        pe.run_adapter("claude-post-tool", {
            "session_id": "pf1", "tool_name": "Bash",
            "tool_input": {"command": "pytest tests/test_auth.py"}, "exit_code": 0,
        })
        out3 = pe.run_adapter("claude-post-tool", {
            "session_id": "pf1", "tool_name": "Bash",
            "tool_input": {"command": "pytest tests/test_auth.py"}, "exit_code": 1,
        })
        self.assertEqual(out3, "")

    def test_session_start_detects_untriaged_retro_and_unchecked_errors(self) -> None:
        retro_dir = self.tmp / "retros"
        retro_dir.mkdir()
        (retro_dir / "latest.md").write_text("# Daily Retro\n\nFindings here.\n", encoding="utf-8")
        os.environ["RETRO_REPORT_DIR"] = str(retro_dir)
        pe.log_event(harness="claude", event="tool", decision="unchecked", error="sample")

        out = pe.run_adapter("claude-session-start", {"session_id": "ss1", "cwd": str(self.tmp)})
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("retrospective", ctx)
        self.assertIn("unchecked", ctx)

        # Once triaged, retro warning disappears
        (retro_dir / "latest.md").write_text("# Daily Retro\n\n## Lead triage\nDone.\n", encoding="utf-8")
        out2 = pe.run_adapter("claude-session-start", {"session_id": "ss2", "cwd": str(self.tmp)})
        self.assertNotIn("Untriaged retrospective", out2)

    def test_stop_sensors_loose_ends_plain_guard_and_deliverable_ux(self) -> None:
        self.write_config(
            mode="enforce",
            front_door_urls=["https://viewer.example.test/reports"],
            jargon_terms=[{"pattern": r"\bACME-Q\b", "label": "ACME-Q", "plain": "automated quality check"}],
        )
        # Dirty git repo triggers loose-ends
        repo = self.tmp / "repo"
        repo.mkdir()
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
        (repo / "dirty.txt").write_text("uncommitted\n", encoding="utf-8")

        out = pe.run_adapter("agy-stop", {
            "conversationId": "st1",
            "cwd": str(repo),
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
            "reply": "Finished ACME-Q pass for run 20261206T120000Z-abcdef1. View the report at /srv/outputs/report.html.",
        })
        data = json.loads(out)
        self.assertEqual(data["decision"], "continue")
        self.assertIn("loose-ends", data["reason"])
        self.assertIn("ACME-Q", data["reason"])
        self.assertIn("deliverable-ux", data["reason"])
        self.assertIn("Fix:", data["reason"])

        # Clean reply with clickable URL and clean repo passes
        clean_dir = self.tmp / "clean"
        clean_dir.mkdir()
        ok = pe.run_adapter("agy-stop", {
            "conversationId": "st2",
            "cwd": str(clean_dir),
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
            "reply": "The automated quality check passed. View the report at https://viewer.example.test/reports/latest.",
        })
        self.assertEqual(ok, "")

        # Normal bugfix reply without deliverable files has zero false alarm
        bugfix = pe.run_adapter("agy-stop", {
            "conversationId": "st3",
            "cwd": str(clean_dir),
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
            "reply": "Fixed the off-by-one error in paginate() and verified all 14 unit tests pass.",
        })
        self.assertEqual(bugfix, "")


if __name__ == "__main__":
    unittest.main()
