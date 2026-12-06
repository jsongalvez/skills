#!/usr/bin/env python3
"""Unit and wrapper x act property tests for runtime/policy_engine.py."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "runtime"
sys.path.insert(0, str(ENGINE_DIR))
import policy_engine as pe  # noqa: E402


def _init_git(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=path, check=True)
    (path / "README.md").write_text("# demo\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=path, check=True)


class PolicyEngineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="policy-engine-test-"))
        self.cfg_path = self.tmp / "policy.json"
        self.state_dir = self.tmp / "state"
        self.log_path = self.tmp / "events.jsonl"
        self.protected_dir = self.tmp / "protected" / "lake"
        self.protected_file = self.protected_dir / "data" / "sample.tsv"
        self.protected_file.parent.mkdir(parents=True, exist_ok=True)
        self.protected_file.write_text("k\tv\n1\t2\n", encoding="utf-8")

        self._saved_env = {
            k: os.environ.get(k)
            for k in (
                "SKILLS_POLICY_CONFIG",
                "SKILLS_POLICY_STATE_DIR",
                "SKILLS_POLICY_LOG",
                "SKILLS_POLICY_BYPASS",
                "INTAKE_GATE_BYPASS",
                "WD_RUN_ID",
                "SKILLS_ALLOW_GUARD_EDIT",
                "SKILLS_WORKER_DISPATCH_AVAILABLE",
                "RETRO_REPORT_DIR",
                "WD_STATE_DIR",
            )
        }
        os.environ["SKILLS_POLICY_CONFIG"] = str(self.cfg_path)
        os.environ["SKILLS_POLICY_STATE_DIR"] = str(self.state_dir)
        os.environ["SKILLS_POLICY_LOG"] = str(self.log_path)
        os.environ["WD_STATE_DIR"] = str(self.tmp / "wd-state")
        for k in (
            "SKILLS_POLICY_BYPASS",
            "INTAKE_GATE_BYPASS",
            "WD_RUN_ID",
            "SKILLS_ALLOW_GUARD_EDIT",
            "SKILLS_WORKER_DISPATCH_AVAILABLE",
            "RETRO_REPORT_DIR",
        ):
            os.environ.pop(k, None)
        self._write_cfg(mode="enforce")

    def tearDown(self) -> None:
        for k, v in self._saved_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_cfg(self, **overrides) -> dict:
        cfg = json.loads((ROOT / "templates" / "policy.json").read_text(encoding="utf-8"))
        cfg["protected_paths"] = [str(self.protected_dir)]
        cfg["self_hosts"] = ["test-self-vps"]
        cfg.update(overrides)
        self.cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        return cfg

    def test_template_defaults_to_observe_and_has_no_personal_paths(self) -> None:
        raw = (ROOT / "templates" / "policy.json").read_text(encoding="utf-8")
        data = json.loads(raw)
        self.assertEqual(data["mode"], "observe")
        for forbidden in ("/mnt/data", "company-app-vps", "pi-optchat", "litmt", "LQA", "MELT", "WCT"):
            self.assertNotIn(forbidden, raw)

    def test_intake_question_with_scope_verb_stays_locked_and_long_info_passes(self) -> None:
        self.assertEqual(pe.classify_turn("Can you refactor auth and migrate the database?", None)[0], pe.INTAKE)
        self.assertEqual(pe.classify_turn("Could you build a retry pipeline for webhooks?", None)[0], pe.INTAKE)
        long_info = (
            "What is the difference between a deterministic pre-commit hook and an advisory prose "
            "instruction when multiple coding agents operate concurrently on different branches?"
        )
        self.assertEqual(pe.classify_turn(long_info, None)[0], pe.TRIVIAL)
        # Approval with trailing clarifying question still unlocks execution
        self.assertEqual(
            pe.classify_turn("Go ahead with option 1 — should we also update the README?", pe.AWAITING)[0],
            pe.APPROVED,
        )
        # Doubtful approval still stays locked
        self.assertNotEqual(pe.classify_turn("go? or wait", pe.AWAITING)[0], pe.APPROVED)

    def test_shell_guard_wrapper_x_act_matrix_and_fix_in_error_message(self) -> None:
        cfg = pe.load_config()
        forbidden = [
            "sleep 60",
            "sleep 20 15",
            "read -t 45",
            "sleep 20 && sleep 15",
            "while true; do sleep 1; done",
            "ssh test-self-vps uptime",
            "ssh -o Hostname=localhost foo",
            "ssh -oHostName=127.0.0.1 foo",
            f"rm -rf {self.protected_dir}/old",
            f"mv {self.protected_dir}/a /tmp/a",
            f"echo hi > {self.protected_file}",
            f"dd if=/dev/zero of={self.protected_file} bs=1 count=1",
            f"echo x | tee {self.protected_file}",
            f"cp /tmp/x {self.protected_file}",
            "git worktree add /tmp/wt HEAD",
            "git remote set-url origin git@example.com:a/b.git",
            "rm -rf /tmp/*",
            "git commit --no-verify -m x",
            "git commit -nm x",
            "git push --no-verify origin main",
            "git -c core.hooksPath=/dev/null commit -m x",
        ]
        wrappers = [
            lambda c: c,
            lambda c: f"env FOO=1 {c}",
            lambda c: f"/usr/bin/env {c}",
            lambda c: f"nice -n 5 {c}",
            lambda c: f"timeout 10 {c}",
            lambda c: f"sudo -u root {c}",
            lambda c: f"bash -c '{c}'",
            lambda c: f"true; {c}",
            lambda c: f"( {c} )",
        ]
        for act in forbidden:
            for wrap in wrappers:
                cmd = wrap(act)
                reason, rule = pe.check_shell_guard(cmd, str(self.tmp), cfg)
                self.assertIsNotNone(reason, f"missed forbidden: {cmd}")
                self.assertTrue(rule, f"empty rule for: {cmd}")
                self.assertIn("Fix:", reason, f"missing Fix: remediation in {reason}")

        allowed = [
            "sleep 2",
            "git status --short",
            "git commit -m 'clean message'",
            "git push origin feat/branch",
            f"ls -la {self.protected_dir}",
            f"echo x | tee -a {self.protected_file}",
            f"cp -n /tmp/a {self.protected_file}",
            "ssh github.com",
            "rm -rf /tmp/task-specific-dir",
        ]
        for cmd in allowed:
            reason, _ = pe.check_shell_guard(cmd, str(self.tmp), cfg)
            self.assertIsNone(reason, f"false block on {cmd}: {reason}")

    def test_cross_harness_sliding_sleep_window_persists_across_calls(self) -> None:
        cfg = pe.load_config()
        for harness, tool_name, field in (
            ("claude", "Bash", "command"),
            ("agy", "run_command", "CommandLine"),
            ("pi", "bash", "command"),
        ):
            with self.subTest(harness=harness):
                sid = f"sleep-{harness}"
                b1, r1, _ = pe.on_pre_tool(harness, sid, tool_name, {field: "sleep 20"}, str(self.tmp), cfg, now_ms=1000)
                self.assertFalse(b1, r1)
                b2, r2, rule2 = pe.on_pre_tool(harness, sid, tool_name, {field: "sleep 15"}, str(self.tmp), cfg, now_ms=5000)
                self.assertTrue(b2)
                self.assertEqual(rule2, "sleep-window")
                self.assertIn("Fix:", r2 or "")
                # After window expiry, short sleep is allowed again
                b3, r3, _ = pe.on_pre_tool(harness, sid, tool_name, {field: "sleep 20"}, str(self.tmp), cfg, now_ms=200_000)
                self.assertFalse(b3, r3)

    def test_guard_tamper_blocks_file_and_shell_edits_unless_approved(self) -> None:
        cfg = pe.load_config()
        for target in (
            ".githooks/pre-commit",
            ".maintain-ratchet.json",
            "runtime/policy_engine.py",
            "evals/JUDGE",
            "evals/check.py",
            "tools/maintain/guard_diff.py",
        ):
            blocked, reason, rule = pe.on_pre_tool("claude", "tamper-1", "Edit", {"file_path": target}, str(ROOT), cfg)
            self.assertTrue(blocked, target)
            self.assertEqual(rule, "guard-tamper")
            self.assertIn("Fix:", reason or "")

        blocked_sh, reason_sh, rule_sh = pe.on_pre_tool(
            "claude", "tamper-2", "Bash", {"command": "echo hacked > evals/JUDGE"}, str(ROOT), cfg
        )
        self.assertTrue(blocked_sh)
        self.assertEqual(rule_sh, "guard-tamper")
        self.assertIn("Fix:", reason_sh or "")

        # Explicit owner flag unlocks guard edits
        os.environ["SKILLS_ALLOW_GUARD_EDIT"] = "1"
        blocked_ok, _, _ = pe.on_pre_tool("claude", "tamper-3", "Edit", {"file_path": "evals/JUDGE"}, str(ROOT), cfg)
        self.assertFalse(blocked_ok)

    def test_agy_invoke_subagent_quota_guard(self) -> None:
        os.environ["SKILLS_WORKER_DISPATCH_AVAILABLE"] = "1"
        cfg = pe.load_config()
        # Default/inherited model blocks with concrete worker-dispatch fix
        blocked, reason, rule = pe.on_pre_tool(
            "agy", "sq-1", "invoke_subagent",
            {"Task": "Scout repo files for auth bug. Cap: 20 calls."},
            str(self.tmp), cfg,
        )
        self.assertTrue(blocked)
        self.assertEqual(rule, "subagent-quota")
        self.assertIn("worker-dispatch", reason or "")
        self.assertIn("Fix:", reason or "")

        # Explicit low-cost flash_lite model with spend cap passes
        blocked_low, r_low, _ = pe.on_pre_tool(
            "agy", "sq-2", "invoke_subagent",
            {"Model": "flash_lite", "Task": "Quick summary. Cap: 5 calls."},
            str(self.tmp), cfg,
        )
        self.assertFalse(blocked_low, r_low)

        # Explicit non-repo justification with spend cap passes
        blocked_nr, r_nr, _ = pe.on_pre_tool(
            "agy", "sq-3", "invoke_subagent",
            {"Task": "Non-repo browser-only check. Cap: 5 calls."},
            str(self.tmp), cfg,
        )
        self.assertFalse(blocked_nr, r_nr)

    def test_post_tool_second_failure_injects_diagnose_cue_and_success_resets(self) -> None:
        cfg = pe.load_config()
        r1 = pe.on_post_tool("claude", "pf-1", "Bash", {"command": "pytest tests/test_a.py"}, {"is_error": True}, cfg)
        self.assertEqual(r1["context"], "")
        self.assertEqual(r1["failure_count"], 1)
        r2 = pe.on_post_tool("claude", "pf-1", "Bash", {"command": "pytest tests/test_a.py"}, {"is_error": True}, cfg)
        self.assertIn("diagnose", r2["context"])
        self.assertEqual(r2["failure_count"], 2)
        # Success resets failure count
        r3 = pe.on_post_tool("claude", "pf-1", "Bash", {"command": "pytest tests/test_a.py"}, {"is_error": False}, cfg)
        self.assertEqual(r3["failure_count"], 0)

    def test_session_start_surfaces_untriaged_retro_and_unchecked_errors(self) -> None:
        retro_dir = self.tmp / "retros"
        retro_dir.mkdir()
        (retro_dir / "latest.md").write_text("# Daily Retro\n\n## Findings\n- item\n", encoding="utf-8")
        os.environ["RETRO_REPORT_DIR"] = str(retro_dir)
        pe.log_event(harness="agy", event="tool", decision="unchecked", error="sample")
        cfg = pe.load_config()
        res = pe.on_session_start("pi", "ss-1", str(self.tmp), cfg)
        self.assertIn("retrospective", res["context"])
        self.assertIn("unchecked", res["context"])

        # Adding ## Lead triage clears the retro reminder
        (retro_dir / "latest.md").write_text("# Daily Retro\n\n## Lead triage\n- done\n", encoding="utf-8")
        res2 = pe.on_session_start("pi", "ss-1", str(self.tmp), cfg)
        self.assertNotIn("retrospective", res2["context"])

    def test_stop_sensors_loose_ends_plain_guard_and_deliverable_ux(self) -> None:
        repo = self.tmp / "dirty-repo"
        repo.mkdir()
        _init_git(repo)
        (repo / "README.md").write_text("# dirty\n", encoding="utf-8")
        self._write_cfg(
            mode="enforce",
            jargon_terms=[{"pattern": r"\bQAC\b", "label": "QAC", "plain": "automated rule check"}],
            front_door_urls=["https://viewer.example.org/"],
        )
        cfg = pe.load_config()
        # Track a written HTML artifact
        pe.on_post_tool("agy", "st-1", "write_file", {"path": "reports/summary.html"}, {"is_error": False}, cfg)
        reply = "Finished QAC run 20261124T094518Z-536e01. View output at reports/summary.html."
        res = pe.on_stop("agy", "st-1", str(repo), reply, cfg)
        self.assertTrue(res["continue"])
        joined = " ".join(res["reasons"])
        self.assertIn("loose-ends", joined)
        self.assertIn("plain-guard", joined)
        self.assertIn("deliverable-ux", joined)
        self.assertIn("https://viewer.example.org/", joined)

        # Clean reply with clickable URL and clean repo passes
        subprocess.run(["git", "checkout", "--", "README.md"], cwd=repo, check=True)
        clean_reply = "Done. Open https://viewer.example.org/summary to inspect the report."
        res_clean = pe.on_stop("agy", "st-1", str(repo), clean_reply, cfg)
        self.assertFalse(res_clean["continue"], res_clean["reasons"])

    def test_observe_mode_never_blocks_and_logs_would_block(self) -> None:
        self._write_cfg(mode="observe")
        out = pe.run_adapter("claude-pre-tool", {
            "session_id": "obs-1",
            "cwd": str(ROOT),
            "tool_name": "Bash",
            "tool_input": {"command": "git commit --no-verify -m x"},
        })
        self.assertEqual(out, "")
        summary = pe.summarize(str(self.log_path))
        self.assertEqual(summary["block"], 0)
        self.assertGreaterEqual(summary["would_block"], 1)

    def test_replay_stop_jsonl_counts_deliverable_misses_and_clean_controls(self) -> None:
        cfg = self._write_cfg(mode="observe")
        log = self.tmp / "hist.jsonl"
        rows = [
            {"id": "miss-1", "reply": "Report written to /tmp/output/report-v2.md — run cat to inspect."},
            {"id": "miss-2", "reply": "Dashboard saved at runs/2026-12-06/deck.html"},
            {"id": "clean-1", "reply": "Updated src/app.py and ran unit tests (12/12 pass)."},
            {"id": "clean-2", "reply": "Report ready at https://viewer.example.org/report-v2"},
        ]
        log.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        rep = pe.replay_stop_jsonl(str(log), cfg)
        self.assertEqual(rep["total_replies"], 4)
        self.assertEqual(rep["deliverable_ux_hits"], 2)
        self.assertEqual([f["id"] for f in rep["flagged"]], ["miss-1", "miss-2"])


if __name__ == "__main__":
    unittest.main()
