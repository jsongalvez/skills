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
                "SKILLS_HANDOFF_DIR",
                "SKILLS_HANDOFF_BIN",
                "SKILLS_HANDOFF_DEPTH",
                "ANTIGRAVITY_LS_ADDRESS",
                "ANTIGRAVITY_CSRF_TOKEN",
                "ANTIGRAVITY_CONVERSATION_ID",
            )
        }
        os.environ["SKILLS_POLICY_CONFIG"] = str(self.cfg_path)
        os.environ["SKILLS_POLICY_STATE_DIR"] = str(self.state_dir)
        os.environ["SKILLS_POLICY_LOG"] = str(self.log_path)
        os.environ["WD_STATE_DIR"] = str(self.tmp / "wd-state")
        os.environ["SKILLS_HANDOFF_DIR"] = str(self.tmp / "handoffs")
        for k in (
            "SKILLS_POLICY_BYPASS",
            "INTAKE_GATE_BYPASS",
            "WD_RUN_ID",
            "SKILLS_ALLOW_GUARD_EDIT",
            "SKILLS_WORKER_DISPATCH_AVAILABLE",
            "RETRO_REPORT_DIR",
            "SKILLS_HANDOFF_BIN",
            "SKILLS_HANDOFF_DEPTH",
            "ANTIGRAVITY_LS_ADDRESS",
            "ANTIGRAVITY_CSRF_TOKEN",
            "ANTIGRAVITY_CONVERSATION_ID",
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

    def test_pretool_envelopes_and_safe_records(self):
        marker = "opaque-private-fixture"
        hosts = {"agy": ("write_file", "read_file"), "claude": ("Write", "Read"), "pi": ("write", "read")}
        for host, (edit, read) in hosts.items():
            def send(name, args, **metadata):
                sid = "env-" + host
                if host == "agy":
                    data = {"conversationId": sid, "toolCall": {"name": name, "args": args}}
                else:
                    data = {"session_id": sid, "tool_name": name, "tool_input": args}
                cmd = ([sys.executable, str(ENGINE_DIR / "policy_engine.py"), "pi-tool"] if host == "pi"
                       else [str(ENGINE_DIR / "adapters" / (host + "-policy")), "pre-tool"])
                proc = subprocess.run(cmd, input=json.dumps({**data, **metadata}), capture_output=True,
                                      text=True, check=True)
                self.assertNotIn(marker, proc.stdout + proc.stderr)
                return json.loads(proc.stdout or "{}")

            inp = {"path": "/private/" + marker, "content": "MagicMock()"}
            denied = send(edit, inp, untrusted=True)
            if host == "agy":
                self.assertEqual(denied["decision"], "deny")
            elif host == "claude":
                self.assertEqual(denied["hookSpecificOutput"]["permissionDecision"], "deny")
            else:
                self.assertIs(denied["block"], True)
            self.assertIn("untrusted-write", str(denied))
            self.assertEqual(send(read, {}, untrusted=True), {})
            self.assertEqual(send(edit, inp), {})
            self.assertEqual(send(None, {}), {})
            rows = [json.loads(x) for x in self.log_path.read_text().splitlines()]
            self.assertEqual(rows[-1]["decision"], "unchecked")
            records = [r for r in rows if r.get("rule_id") and r["harness"] == host]
            self.assertEqual([(r["rule_id"], r["action"]) for r in records],
                             [("untrusted-write", "block"), ("mock-signal", "warn")])
            for r in records:
                self.assertEqual(r["evidence_tier"], "static")
                self.assertTrue({"rule_rev", "policy_base_sha", "candidate_sha", "path", "severity",
                                 "expectation", "observed_safe_value", "fix_hint"} <= r.keys())
                self.assertNotIn(marker, json.dumps(r))

    def test_advisory_layer_does_not_end_independent_intake_checks(self):
        for mode in ("observe", "off"):
            self._write_cfg(mode="enforce", hooks={"untrusted_input": mode})
            sid = f"intake-{mode}"
            state = pe._default_state(sid)
            state["state"] = pe.INTAKE
            pe.save_state(state)
            raw = pe.run_adapter("claude-pre-tool", {
                "session_id": sid,
                "cwd": str(self.tmp),
                "untrusted": True,
                "tool_name": "Edit",
                "tool_input": {"file_path": "notes.txt", "new_string": "hello"},
            })
            decision = json.loads(raw)["hookSpecificOutput"]
            self.assertEqual(decision["permissionDecision"], "deny")
            self.assertIn("intake-gate", decision["permissionDecisionReason"])
            events = [json.loads(line) for line in self.log_path.read_text().splitlines()]
            rules = [(r["rule_id"], r["action"]) for r in events if "rule_id" in r]
            self.assertIn(("intake-gate", "block"), rules)
            self.assertEqual(("untrusted-write", "would_block") in rules, mode == "observe")
            self.log_path.unlink()

    def test_host_contract_denial_silence_and_advisory(self):
        """Assert exactly what the host receives, including the installed TS entrypoint."""
        reason = pe.format_deny("untrusted-write", "untrusted input has no write authority",
                                "Use a read-only tool; request trusted review.")
        os.environ["RETRO_REPORT_DIR"] = str(self.tmp)
        latest = self.tmp / "latest.md"
        latest.write_text("Needs triage")
        note = f"Untriaged retrospective at {latest}: open `retrospective` to add `## Lead triage`."
        for host in ("agy", "claude"):
            def send(event, **payload):
                cmd = [str(ENGINE_DIR / "adapters" / (host + "-policy")), event]
                raw = subprocess.check_output(cmd, input=json.dumps(payload), text=True)
                return json.loads(raw) if raw else None

            if host == "agy":
                def call(tool):
                    return send("pre-tool", conversationId=host, untrusted=True, toolCall=dict(name=tool, args={}))
                denied, silent = call("write_file"), call("read_file")
                hint = send("session-start", conversationId=host, cwd=str(self.tmp))
                self.assertEqual(denied, {"decision": "deny", "reason": reason})
                self.assertEqual(hint, {"injectSteps": [{"systemMessage": {"systemMessage": note}}]})
            else:
                def call(tool):
                    return send("pre-tool", session_id=host, untrusted=True, tool_name=tool, tool_input={})
                denied, silent = call("Write"), call("Read")
                hint = send("session-start", session_id=host, cwd=str(self.tmp))
                self.assertEqual(denied, {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                 "permissionDecision": "deny", "permissionDecisionReason": reason}})
                self.assertEqual(hint, {"hookSpecificOutput": {"hookEventName": "SessionStart",
                                 "additionalContext": note}})
            self.assertIsNone(silent)  # no decision, not enforcement
        # No Pi runtime or model. Drive the extension's real registered callbacks.
        js = """
            const {default: install} = await import(process.argv[1]);
            const hooks = {}, ctx = {cwd: process.argv[2], sessionManager: {getSessionId: () => 'pi'}};
            install({on: (name, cb) => hooks[name] = cb});
            const call = toolName => hooks.tool_call({toolName, input: {}, untrusted:true}, ctx);
            const cue = () => hooks.before_agent_start({messageType:'user'});
            const deny = call('write'), silent = call('read');
            await hooks.session_start({}, ctx);
            console.log(JSON.stringify([deny, silent === undefined, await cue(), (await cue()) === undefined]));
        """
        self.assertEqual(json.loads(subprocess.check_output(
            ["node", "--experimental-strip-types", "--input-type=module", "-e", js,
             str(ENGINE_DIR / "adapters/pi-policy.ts"), str(self.tmp)], text=True)), [
            {"block": True, "reason": reason}, True,
            {"message": {"customType": "skills-policy-cue", "content": note, "display": False}}, True])

    def test_context_envelopes_are_not_tool_permissions(self):
        for host, event, key in (("agy", "pre-invocation", "lastUserInput"),
                                 ("claude", "prompt", "prompt"), ("pi", "input", "prompt")):
            data = {"conversationId": host, "session_id": host, key: "Implement the billing subsystem."}
            raw = json.loads(pe.run_adapter(host + "-" + event, data))
            if host == "agy":
                cue = raw["injectSteps"][0]["systemMessage"]["systemMessage"]
            elif host == "claude":
                cue = raw["hookSpecificOutput"]["additionalContext"]
            else:
                cue = raw["context"]
            self.assertEqual(cue, pe.CUE_INTAKE)
            self.assertNotIn("permissionDecision", str(raw))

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

    def test_session_start_claims_unclaimed_handoff_once(self) -> None:
        repo = self.tmp / "handoff-repo"
        repo.mkdir()
        _init_git(repo)
        handoff = ROOT / "tools" / "handoff" / "handoff.py"
        made = subprocess.run(
            [sys.executable, str(handoff), "create", "--no-spawn", "--cwd", str(repo),
             "--title", "Resume auth work", "--state", "half done", "--actions", "finish tests"],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(made.returncode, 0, made.stderr)
        active = Path(made.stdout.splitlines()[0])
        self.assertTrue(active.is_file())
        cfg = pe.load_config()

        first = pe.on_session_start("claude", "ho-1", str(repo), cfg)
        pointers = [n for n in first["notes"] if n.startswith("[skills-handoff]")]
        self.assertEqual(len(pointers), 1, first["notes"])
        self.assertIn("Resume auth work", pointers[0])
        self.assertIn("Receiver Startup Check", pointers[0])
        self.assertNotIn("/compact", first["context"])
        self.assertEqual(len(pointers[0].splitlines()), 1)
        self.assertFalse(active.exists())
        archived = sorted((self.tmp / "handoffs" / "archive").glob("*.md"))
        self.assertEqual(len(archived), 1)
        self.assertIn("status: claimed", archived[0].read_text(encoding="utf-8"))
        self.assertIn(str(archived[0]), pointers[0])

        second = pe.on_session_start("claude", "ho-2", str(repo), cfg)
        self.assertNotIn("[skills-handoff]", second["context"])

        # SKILLS_HANDOFF_BIN wins; a failing binary is logged as unchecked, never raises
        bad = self.tmp / "bad-handoff"
        bad.write_text("#!/bin/sh\necho boom >&2\nexit 3\n", encoding="utf-8")
        bad.chmod(0o755)
        os.environ["SKILLS_HANDOFF_BIN"] = str(bad)
        third = pe.on_session_start("pi", "ho-3", str(repo), cfg)
        self.assertNotIn("[skills-handoff]", third["context"])
        rows = [json.loads(ln) for ln in self.log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        fails = [r for r in rows if r.get("event") == "handoff_pickup"]
        self.assertEqual([r["decision"] for r in fails], ["unchecked"])
        self.assertIn("boom", fails[0]["error"])
        # Non-directory cwd never runs pickup
        self.assertEqual(pe.pickup_handoff(str(self.tmp / "missing")), "")
        self.assertEqual(pe.pickup_handoff(None), "")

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

    # ------------------------------------------------------------ Issue #20: shared closeout collector

    def _le_reasons(self, res: dict) -> str:
        return " ".join(f["message"] for f in res.get("findings", []) if f["sensor"] == "loose-ends")

    def test_stop_and_cli_share_collector_plan_promise_with_unrelated_stash(self) -> None:
        repo = self.tmp / "stash-repo"
        repo.mkdir()
        _init_git(repo)
        main_branch = subprocess.run(["git", "symbolic-ref", "--short", "HEAD"], cwd=repo,
                                     capture_output=True, text=True, check=True).stdout.strip()
        subprocess.run(["git", "checkout", "-q", "-b", "side"], cwd=repo, check=True)
        (repo / "README.md").write_text("# side experiment\n", encoding="utf-8")
        subprocess.run(["git", "stash", "push", "-q", "-m", "side experiment"], cwd=repo, check=True)
        subprocess.run(["git", "checkout", "-q", main_branch], cwd=repo, check=True)
        (repo / "plan.md").write_text("# Plan\n- [x] done\n- [ ] Verify the client used the parser\n", encoding="utf-8")
        subprocess.run(["git", "add", "plan.md"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "plan"], cwd=repo, check=True)
        cfg = pe.load_config()

        # Without a session plan the unrelated stash alone never blocks
        clean = pe.on_stop("claude", "le-0", str(repo), "", cfg)
        self.assertFalse(clean["continue"], clean["reasons"])

        # Session writes the plan -> Stop picks it up from session state
        pe.on_post_tool("claude", "le-1", "Write", {"file_path": "plan.md"}, {"is_error": False}, cfg)
        self.assertEqual(pe.load_state("le-1")["plan_files"], ["plan.md"])
        res = pe.on_stop("claude", "le-1", str(repo), "", cfg)
        self.assertTrue(res["continue"])
        msg = self._le_reasons(res)
        self.assertIn("Verify the client used the parser", msg)
        self.assertNotIn("stash", msg)

        mod = pe._loose_ends_module()
        data = mod.scan_loose_ends(str(repo), plan_files=["plan.md"], session_paths=["plan.md"])
        self.assertEqual(len(data["unrelated_stashes"]), 1)
        self.assertEqual(data["stashes"], [])
        self.assertEqual(pe.check_loose_ends(str(repo), plan_files=["plan.md"], session_paths=["plan.md"]),
                         mod.format_findings(data, limit=8))
        cli = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "maintain" / "loose_ends.py"), str(repo), "--plan", "plan.md", "--json"],
            capture_output=True, text=True, timeout=30, env=dict(os.environ),
        )
        cli_data = json.loads(cli.stdout)
        self.assertFalse(cli_data["clean"])
        self.assertEqual([p["text"] for p in cli_data["open_promises"]], ["Verify the client used the parser"])
        for line in mod.format_findings(cli_data):
            self.assertIn(line, msg)

    def test_stop_unavailable_plan_from_config_is_never_clean(self) -> None:
        repo = self.tmp / "plan-missing"
        repo.mkdir()
        _init_git(repo)
        self._write_cfg(mode="enforce", plan_files=["missing-plan.md"])
        cfg = pe.load_config()
        res = pe.on_stop("agy", "le-2", str(repo), "", cfg)
        self.assertTrue(res["continue"])
        self.assertIn("[UNKNOWN] plan_promise: missing-plan.md", self._le_reasons(res))

    def test_stop_dead_worker_without_receipt_blocks_finished_worker_clears(self) -> None:
        repo = self.tmp / "wd-repo"
        repo.mkdir()
        _init_git(repo)
        wd = self.tmp / "wd-state"
        (wd / "active").mkdir(parents=True)
        proc = subprocess.Popen([sys.executable, "-c", "pass"])
        proc.wait()
        lock = wd / "active" / "run-a.json"
        lock.write_text(json.dumps({"run_id": "run-a", "pid": proc.pid, "role": "engineer"}), encoding="utf-8")
        cfg = pe.load_config()
        res = pe.on_stop("pi", "le-3", str(repo), "", cfg)
        self.assertTrue(res["continue"])
        msg = self._le_reasons(res)
        self.assertIn("[DIED] worker: worker run-a", msg)
        self.assertIn("holder: session agent", msg)

        (wd / "runs" / "run-a").mkdir(parents=True)
        (wd / "runs" / "run-a" / "receipt.json").write_text(json.dumps({"run_id": "run-a", "status": "passed"}),
                                                           encoding="utf-8")
        done = pe.on_stop("pi", "le-3", str(repo), "", cfg)
        self.assertFalse(done["continue"], done["reasons"])

    def test_stop_elapsed_hold_blocks_unelapsed_hold_does_not(self) -> None:
        repo = self.tmp / "hold-repo"
        repo.mkdir()
        _init_git(repo)
        (repo / "handoff.md").write_text("- [ ] Paid rerun — HELD until 2999-01-01\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "handoff"], cwd=repo, check=True)
        self._write_cfg(mode="enforce", plan_files=["handoff.md"])
        cfg = pe.load_config()
        self.assertFalse(pe.on_stop("agy", "le-4", str(repo), "", cfg)["continue"])
        (repo / "handoff.md").write_text("- [ ] Paid rerun — HELD (until 2000-01-01T00:00:00Z)\n", encoding="utf-8")
        subprocess.run(["git", "commit", "-qam", "elapsed"], cwd=repo, check=True)
        res = pe.on_stop("agy", "le-4", str(repo), "", cfg)
        self.assertTrue(res["continue"])
        self.assertIn("[HOLD_ELAPSED] plan_promise: handoff.md:1", self._le_reasons(res))

    # ------------------------------------------------------------ Issue #21: per-deliverable view binding

    def test_deliverable_ux_binds_each_deliverable_to_its_own_view(self) -> None:
        cfg = dict(pe.load_config())
        cfg["front_door_urls"] = ["https://viewer.example.org/"]
        # Raw report path + unrelated homepage / source link still flags
        hit = pe.check_deliverable_ux(
            "Report written to reports/eval-summary.md. Project home: https://viewer.example.org/ "
            "and source https://github.com/acme/tool/blob/main/src/app.py", [], cfg)
        self.assertIsNotNone(hit)
        self.assertEqual(hit["evidence"], ["reports/eval-summary.md"])
        self.assertIn("https://viewer.example.org/", hit["fix"])
        # Two promised, one bound -> only the unbound one is listed
        two = pe.check_deliverable_ux(
            "Done: [summary deck](https://viewer.example.org/runs/summary) and the appendix.",
            ["out/summary.html", "out/appendix.html"], cfg)
        self.assertEqual(two["evidence"], ["out/appendix.html"])
        self.assertIn("out/appendix.html", two["fix"])
        self.assertNotIn("summary.html", two["fix"])
        # Both bound (slug + file://) -> clear
        self.assertIsNone(pe.check_deliverable_ux(
            "Open https://viewer.example.org/runs/summary and file:///srv/out/appendix.html",
            ["out/summary.html", "out/appendix.html"], cfg))
        # Explicit exact artifact-to-view mapping clears an otherwise unnamed route
        mapped = dict(cfg, artifact_view_map={"out/appendix.html": "https://viewer.example.org/v/42"})
        self.assertIsNone(pe.check_deliverable_ux("Appendix: https://viewer.example.org/v/42", ["out/appendix.html"], mapped))
        self.assertIsNotNone(pe.check_deliverable_ux("Appendix: https://viewer.example.org/v/43", ["out/appendix.html"], mapped))
        # Wildcard viewer-family mapping must NOT clear opaque URLs or let one URL clear two PDFs
        routed = dict(cfg, front_door_routes={"*.pdf": "https://viewer.example.org/pdf/"})
        self.assertIsNotNone(pe.check_deliverable_ux("See https://viewer.example.org/pdf/7", ["paper.pdf"], routed))
        two_pdfs = pe.check_deliverable_ux("See https://viewer.example.org/pdf/7", ["a.pdf", "b.pdf"], routed)
        self.assertIsNotNone(two_pdfs)
        self.assertEqual(two_pdfs["evidence"], ["a.pdf", "b.pdf"])
        # Wildcard template or artifact-identifying URL binds only its specific PDF (1-to-1)
        templated = dict(cfg, front_door_routes={"*.pdf": "https://viewer.example.org/pdf/{stem}"})
        self.assertIsNone(pe.check_deliverable_ux("See https://viewer.example.org/pdf/paper", ["paper.pdf"], templated))
        one_of_two = pe.check_deliverable_ux("See https://viewer.example.org/pdf/a", ["a.pdf", "b.pdf"], templated)
        self.assertIsNotNone(one_of_two)
        self.assertEqual(one_of_two["evidence"], ["b.pdf"])
        # Source file with matching stem (src/q4.py) must NOT clear reports/q4.html
        self.assertIsNotNone(pe.check_deliverable_ux(
            "Built report at reports/q4.html from [src/q4.py](https://github.com/acme/repo/blob/main/src/q4.py).",
            ["reports/q4.html"], cfg))
        self.assertIsNotNone(pe.check_deliverable_ux(
            "Built report at reports/q4.html; helper at https://github.com/acme/repo/blob/main/q4/helper.py",
            ["reports/q4.html"], cfg))
        # Bare front-door homepage binds nothing
        self.assertIsNotNone(pe.check_deliverable_ux("See https://viewer.example.org/", ["paper.pdf"], cfg))
        # Agent self-excuse ("No web view has been published" / "CLI-only as agreed") does NOT clear without requester agreement
        self.assertIsNotNone(pe.check_deliverable_ux(
            "No web view has been published; report at reports/eval-summary.md", ["reports/eval-summary.md"], cfg))
        self.assertIsNotNone(pe.check_deliverable_ux(
            "CLI-only as agreed: report at reports/eval-summary.md", ["reports/eval-summary.md"], cfg))
        # Requester-agreed CLI-only clears (both direct arg and via on_prompt -> on_stop session state)
        self.assertIsNone(pe.check_deliverable_ux(
            "Report written to reports/eval-summary.md", ["reports/eval-summary.md"], cfg,
            requester_prompt="Run it CLI-only, no web view needed."))
        self.assertIsNone(pe.check_deliverable_ux(
            "Updated src/app.py, /mnt/work/src/app.py, and /data/lib/util.ts; tests pass.", [], cfg))
        # Distinct deliverables sharing a basename or same stem do not collapse into one URL
        dup = pe.check_deliverable_ux(
            "See file:///srv/a/report.html", ["a/report.html", "b/report.html"], cfg)
        self.assertIsNotNone(dup)
        self.assertEqual(dup["evidence"], ["b/report.html"])
        same_stem = pe.check_deliverable_ux(
            "See https://viewer.example.org/runs/q4", ["reports/q4.html", "reports/q4.pdf"], cfg)
        self.assertIsNotNone(same_stem)
        self.assertEqual(len(same_stem["evidence"]), 1)
        # URL inside fenced code block, bare homepage with matching label, or /v/420 for /v/42 do not bind
        self.assertIsNotNone(pe.check_deliverable_ux(
            "Report at reports/q4.html\n```\nhttps://viewer.example.org/q4\n```", ["reports/q4.html"], cfg))
        self.assertIsNotNone(pe.check_deliverable_ux(
            "See [Open report](https://viewer.example.org/)", ["out/report.html"], cfg))
        self.assertIsNotNone(pe.check_deliverable_ux(
            "Appendix: https://viewer.example.org/v/420", ["out/appendix.html"], mapped))
        # Session flow: requester asks CLI-only -> Stop clears; requester later asks for web view -> Stop flags again
        self._write_cfg(mode="enforce", hooks={"stop_loose_ends": "off", "stop_plain_guard": "off"})
        ecfg = pe.load_config()
        pe.on_prompt("claude", "cli-agree", "Generate reports/q4.html, terminal-only is fine.", ecfg)
        self.assertFalse(pe.on_stop("claude", "cli-agree", None, "Saved reports/q4.html", ecfg)["continue"])
        pe.on_prompt("claude", "cli-agree", "Actually give me a clickable link to the web view.", ecfg)
        self.assertTrue(pe.on_stop("claude", "cli-agree", None, "No web view has been published; reports/q4.html", ecfg)["continue"])
        # Negated CLI-only ("Do not deliver CLI-only; give me a web view") must NOT be read as CLI-only consent
        self.assertIsNotNone(pe.check_deliverable_ux(
            "Saved reports/q4.html.", ["reports/q4.html"], cfg,
            requester_prompt="Do not deliver CLI-only; give me a web view."))
        # Tracking query param (?utm_campaign=paper) on opaque wildcard URL must NOT bind paper.pdf
        self.assertIsNotNone(pe.check_deliverable_ux(
            "See https://viewer.example.org/pdf/7?utm_campaign=paper", ["paper.pdf"], routed))

    def test_deliverable_ux_observe_and_enforce_share_finding(self) -> None:
        reply = "Report ready at reports/q4-report.md; homepage https://viewer.example.org/"
        out = {}
        for mode in ("observe", "enforce"):
            self._write_cfg(mode=mode, front_door_urls=["https://viewer.example.org/"],
                            hooks={"stop_loose_ends": "off", "stop_plain_guard": "off"})
            cfg = pe.load_config()
            out[mode] = pe.on_stop("claude", f"ux-{mode}", None, reply, cfg)
        obs = [f["message"] for f in out["observe"]["findings"] if f["sensor"] == "deliverable-ux"]
        enf = [f["message"] for f in out["enforce"]["findings"] if f["sensor"] == "deliverable-ux"]
        self.assertEqual(len(obs), 1)
        self.assertEqual(obs, enf)
        self.assertFalse(out["observe"]["continue"])
        self.assertTrue(out["enforce"]["continue"])
        rows = [json.loads(ln) for ln in self.log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        decisions = [r["decision"] for r in rows if r.get("sensor") == "deliverable-ux"]
        self.assertEqual(decisions, ["would_continue", "continue"])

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

    # ------------------------------------------------------------ high-context sensor

    def _hc_events(self) -> list[dict]:
        if not self.log_path.exists():
            return []
        rows = [json.loads(line) for line in self.log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        return [r for r in rows if r.get("event") == "high_context"]

    def test_template_has_high_context_and_handoff_defaults(self) -> None:
        data = json.loads((ROOT / "templates" / "policy.json").read_text(encoding="utf-8"))
        self.assertEqual(data["high_context_tokens"], 180000)
        self.assertEqual(data["handoff"], {"default_model": "pro", "max_depth": 3, "archive_old": False})
        self.assertEqual(data["hooks"]["high_context"], "inherit")
        self._write_cfg(mode="observe")
        cfg = pe.load_config()
        self.assertEqual(cfg["high_context_tokens"], 180000)
        self.assertEqual(cfg["handoff"]["max_depth"], 3)
        self.assertEqual(pe.hook_mode(cfg, "high_context"), "observe")
        st = pe._default_state("hc-defaults")
        self.assertFalse(st["high_context_warned"])
        self.assertEqual(st["last_context_tokens"], 0)

    def test_extract_context_tokens_parses_agy_claude_and_pi(self) -> None:
        agy = self.tmp / "agy-transcript.jsonl"
        agy.write_text("\n".join(json.dumps(r) for r in (
            {"type": "PLANNER_RESPONSE", "step_index": 1, "usage": {"input_tokens": 1000, "cache_read_tokens": 500}},
            {"type": "PLANNER_RESPONSE", "step_index": 2, "usage": {"input_tokens": 150000, "cache_read_tokens": 40000}},
            {"type": "TOOL_RESULT", "step_index": 3, "content": "ok"},
            "not json at all",
        )) + "\nnot-json{\n", encoding="utf-8")
        self.assertEqual(pe.extract_context_tokens("agy", {"transcriptPath": str(agy)}), 190000)

        agy_camel = self.tmp / "agy-camel.jsonl"
        agy_camel.write_text(
            json.dumps({"type": "PLANNER_RESPONSE", "usage": {"inputTokens": 100000, "cacheReadTokens": 90000}}) + "\n",
            encoding="utf-8",
        )
        self.assertEqual(pe.extract_context_tokens("agy", {"transcriptPath": str(agy_camel)}), 190000)

        # Oversized trailing row (>128 KiB) still resolves newest usage instead of older row
        big_agy = self.tmp / "agy-big.jsonl"
        big_agy.write_text(
            json.dumps({"type": "PLANNER_RESPONSE", "usage": {"input_tokens": 5000, "cache_read_tokens": 1000}}) + "\n"
            + json.dumps({"type": "PLANNER_RESPONSE", "blob": "x" * 160000, "usage": {"input_tokens": 120000, "cache_read_tokens": 70000}}) + "\n",
            encoding="utf-8",
        )
        self.assertEqual(pe.extract_context_tokens("agy", {"transcriptPath": str(big_agy)}), 190000)

        claude = self.tmp / "claude.jsonl"
        claude.write_text("\n".join(json.dumps(r) for r in (
            {"type": "assistant", "message": {"usage": {"input_tokens": 10, "cache_creation_input_tokens": 20,
                                                         "cache_read_input_tokens": 30, "output_tokens": 99}}},
            {"type": "user", "message": {"content": "hi"}},
        )) + "\n", encoding="utf-8")
        self.assertEqual(pe.extract_context_tokens("claude", {"transcript_path": str(claude)}), 60)

        pi_file = self.tmp / "pi.jsonl"
        pi_file.write_text("\n".join(json.dumps(r) for r in (
            {"type": "message", "message": {"role": "assistant", "usage": {"input": 7, "cacheRead": 3, "output": 5}}},
            {"type": "usage", "kind": "cache_warm", "usage": {"input": 0, "cacheRead": 99999, "totalTokens": 99999}},
        )) + "\n", encoding="utf-8")
        self.assertEqual(pe.extract_context_tokens("pi", {"transcript_path": str(pi_file)}), 10)
        # Direct field wins over transcript
        self.assertEqual(pe.extract_context_tokens("pi", {"context_tokens": 200000, "transcript_path": str(pi_file)}), 200000)
        self.assertEqual(pe.extract_context_tokens("pi", {"contextTokens": 12.0}), 12)
        # Missing / bogus inputs degrade to 0
        self.assertEqual(pe.extract_context_tokens("pi", {"context_tokens": True}), 0)
        self.assertEqual(pe.extract_context_tokens("pi", {"transcript_path": str(self.tmp / "missing.jsonl")}), 0)
        self.assertEqual(pe.extract_context_tokens("pi", {"transcript_path": str(self.tmp)}), 0)
        self.assertEqual(pe.extract_context_tokens("pi", {}), 0)

    def test_high_context_observe_logs_would_warn_once_without_injection(self) -> None:
        self._write_cfg(mode="observe")
        cfg = pe.load_config()
        r1 = pe.on_post_tool("pi", "hc-obs", "bash", {"command": "ls"}, {"context_tokens": 185000}, cfg)
        self.assertEqual(r1["context"], "")
        st = pe.load_state("hc-obs")
        self.assertTrue(st["high_context_warned"])
        self.assertEqual(st["last_context_tokens"], 185000)
        r2 = pe.on_post_tool("pi", "hc-obs", "bash", {"command": "ls"}, {"context_tokens": 190000}, cfg)
        self.assertEqual(r2["context"], "")
        s = pe.on_stop("pi", "hc-obs", None, "", cfg, payload={"context_tokens": 195000})
        self.assertFalse(s["continue"])
        self.assertEqual(s["reasons"], [])
        events = self._hc_events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["decision"], "would_warn")
        self.assertEqual(pe.summarize(str(self.log_path))["would_warn"], 1)
        # Adapter path in observe mode emits nothing extra
        out = pe.run_adapter("pi-stop", {"session_id": "hc-obs-2", "context_tokens": 200000})
        self.assertFalse(json.loads(out)["continue"])
        self.assertEqual(len(self._hc_events()), 2)

    def test_high_context_enforce_cues_once_with_handoff_never_compact(self) -> None:
        self._write_cfg(mode="enforce")
        cfg = pe.load_config()
        r1 = pe.on_post_tool("pi", "hc-enf", "bash", {"command": "ls"}, {"context_tokens": 181000}, cfg)
        self.assertIn("skills-handoff create", r1["context"])
        self.assertIn("181,000", r1["context"])
        self.assertNotIn("/compact", r1["context"])
        self.assertTrue(pe.load_state("hc-enf")["high_context_warned"])
        r2 = pe.on_post_tool("pi", "hc-enf", "bash", {"command": "ls"}, {"context_tokens": 250000}, cfg)
        self.assertEqual(r2["context"], "")
        s = pe.on_stop("pi", "hc-enf", None, "", cfg, payload={"context_tokens": 260000})
        self.assertFalse(s["continue"], s["reasons"])
        self.assertEqual(pe.load_state("hc-enf")["last_context_tokens"], 260000)

        # Stop path fires once in a fresh session, then never again
        s1 = pe.on_stop("claude", "hc-stop", None, "", cfg, payload={"context_tokens": 180000})
        self.assertTrue(s1["continue"])
        self.assertTrue(any("skills-handoff create" in r for r in s1["reasons"]))
        self.assertFalse(any("/compact" in r for r in s1["reasons"]))
        self.assertEqual([f["sensor"] for f in s1["findings"]], ["high-context"])
        s2 = pe.on_stop("claude", "hc-stop", None, "", cfg, payload={"context_tokens": 300000})
        self.assertFalse(s2["continue"], s2["reasons"])

        events = self._hc_events()
        self.assertEqual([e["decision"] for e in events], ["warn", "warn"])
        self.assertEqual(pe.summarize(str(self.log_path))["warn"], 2)

        # Diagnose cue and high-context cue combine on one post-tool turn
        pe.on_post_tool("claude", "hc-mix", "Bash", {"command": "make"}, {"is_error": True}, cfg)
        mix = pe.on_post_tool("claude", "hc-mix", "Bash", {"command": "make"},
                              {"is_error": True, "context_tokens": 199000}, cfg)
        self.assertIn("diagnose", mix["context"])
        self.assertIn("skills-handoff create", mix["context"])

    def test_high_context_below_threshold_silent_and_off_mode_inert(self) -> None:
        self._write_cfg(mode="enforce")
        cfg = pe.load_config()
        r = pe.on_post_tool("pi", "hc-low", "bash", {"command": "ls"}, {"context_tokens": 179999}, cfg)
        self.assertEqual(r["context"], "")
        s = pe.on_stop("pi", "hc-low", None, "", cfg, payload={"context_tokens": 179999})
        self.assertFalse(s["continue"])
        st = pe.load_state("hc-low")
        self.assertFalse(st["high_context_warned"])
        self.assertEqual(st["last_context_tokens"], 179999)
        self.assertEqual(self._hc_events(), [])

        self._write_cfg(mode="enforce", hooks={"high_context": "off"})
        cfg_off = pe.load_config()
        self.assertEqual(pe.check_high_context("pi", pe._default_state("hc-off"), {"context_tokens": 900000}, cfg_off),
                         ("", 0, False))

        # Custom threshold via config is honoured
        self._write_cfg(mode="enforce", high_context_tokens=1000)
        cfg_low = pe.load_config()
        cue, tokens, fired = pe.check_high_context("pi", pe._default_state("hc-custom"), {"context_tokens": 1500}, cfg_low)
        self.assertTrue(fired)
        # Concurrent caller with stale in-memory state still suppressed by atomic marker
        cue2, _tok2, fired2 = pe.check_high_context("pi", pe._default_state("hc-custom"), {"context_tokens": 1600}, cfg_low)
        self.assertFalse(fired2)
        self.assertEqual(cue2, "")
        self.assertEqual(tokens, 1500)
        self.assertIn("threshold 1,000", cue)


if __name__ == "__main__":
    unittest.main()
