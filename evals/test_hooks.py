#!/usr/bin/env python3
"""Offline multi-turn hook replay suite for intake-gate, guard, plain-guard, session-start,
and the Phase 2 unified runtime/policy_engine.py (including Issue #3 regressions and
Issue #7 Layer 0 negative-control tests).

Run: ``python3 evals/test_hooks.py -v``. Standard library only; no network; every hook runs
in a fresh temp dir with its config, state, log and HOME pointed inside that dir.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "tools" / "intake-gate" / "intake_gate.py"
GUARD_HOOK = ROOT / "tools" / "guard" / "hook.mjs"
PLAIN_GUARD = ROOT / "tools" / "plain-guard" / "plain_guard.py"
SESSION_HOOKS = ROOT / "hooks" / "session-start" / "hooks" / "hooks.json"
POLICY_ENGINE = ROOT / "runtime" / "policy_engine.py"
PI_POLICY_TS = ROOT / "runtime" / "adapters" / "pi-policy.ts"
HANDOFF = ROOT / "tools" / "handoff" / "handoff.py"

_spec = importlib.util.spec_from_file_location("hook_replay_intake_gate", GATE)
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)

_pe_spec = importlib.util.spec_from_file_location("hook_replay_policy_engine", POLICY_ENGINE)
policy_engine = importlib.util.module_from_spec(_pe_spec)
sys.modules[_pe_spec.name] = policy_engine
_pe_spec.loader.exec_module(policy_engine)

EVENT_TYPES = ("session_start", "turn", "tool_call", "post_tool", "stop")

SUBSTANTIVE = (
    "Build a retry and dead-letter queue for our webhook delivery service so failed "
    "posts are retried with backoff and parked after five attempts."
)

APPROVAL_FLOW = [
    ("turn", {"prompt": SUBSTANTIVE}),
    ("tool_call", {"tool": "read"}),
    ("post_tool", {"observation": "read completed"}),
    ("tool_call", {"tool": "plan"}),
    ("tool_call", {"tool": "edit"}),
    ("stop", {}),
    ("turn", {"prompt": "go ahead"}),
    ("tool_call", {"tool": "edit"}),
]

GATE_ADAPTERS = {
    "agy": {"turn": "agy-pre-invocation", "tool_call": "agy-pre-tool", "stop": "agy-stop"},
    "claude": {"turn": "claude-prompt", "tool_call": "claude-pre-tool", "stop": "claude-stop"},
    "pi": {"turn": "pi-input", "tool_call": "pi-tool", "stop": "pi-agent-end"},
}

POLICY_ADAPTERS = {
    "agy": {
        "session_start": "agy-session-start",
        "turn": "agy-pre-invocation",
        "tool_call": "agy-pre-tool",
        "post_tool": "agy-post-tool",
        "stop": "agy-stop",
    },
    "claude": {
        "session_start": "claude-session-start",
        "turn": "claude-prompt",
        "tool_call": "claude-pre-tool",
        "post_tool": "claude-post-tool",
        "stop": "claude-stop",
    },
    "pi": {
        "session_start": "pi-session-start",
        "turn": "pi-input",
        "tool_call": "pi-tool",
        "post_tool": "pi-post-tool",
        "stop": "pi-stop",
    },
}

TOOL_ROLES = {
    "agy": {
        "read": ("read_file", {}),
        "plan": ("run_command", {"CommandLine": "worker-dispatch plan"}),
        "edit": ("edit_file", {"path": "src/app.py"}),
    },
    "claude": {
        "read": ("Read", {}),
        "plan": ("Bash", {"command": "worker-dispatch plan"}),
        "edit": ("Edit", {"file_path": "src/app.py"}),
    },
    "pi": {
        "read": ("read", {}),
        "plan": ("bash", {"command": "worker-dispatch plan"}),
        "edit": ("write", {"path": "src/app.py"}),
    },
}


def isolated_env(home: Path, **extra) -> dict[str, str]:
    """A copy of the environment with live state/config paths and headless bypasses gone."""
    env = dict(os.environ)
    for key in (
        "INTAKE_GATE_BYPASS",
        "SKILLS_POLICY_BYPASS",
        "SKILLS_ALLOW_GUARD_EDIT",
        "WD_RUN_ID",
        "SKILLS_POLICY_CONFIG",
        "SKILLS_POLICY_STATE_DIR",
        "SKILLS_POLICY_LOG",
        "RETRO_REPORT_DIR",
        "SKILLS_HANDOFF_DIR",
        "SKILLS_HANDOFF_BIN",
        "SKILLS_HANDOFF_DEPTH",
        "ANTIGRAVITY_LS_ADDRESS",
        "ANTIGRAVITY_CSRF_TOKEN",
        "ANTIGRAVITY_CONVERSATION_ID",
        "ANTIGRAVITY_PROJECT_ID",
    ):
        env.pop(key, None)
    env["HOME"] = str(home)
    env["TMPDIR"] = str(home / "tmp")
    (home / "tmp").mkdir(parents=True, exist_ok=True)
    env.update({key: str(value) for key, value in extra.items()})
    return env


def run_process(argv: list[str], stdin_text: str, env: dict[str, str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        argv,
        input=stdin_text,
        capture_output=True,
        text=True,
        env=env,
        cwd=str(cwd),
        timeout=20,
    )


def load_session_start_manifest() -> dict:
    return json.loads(SESSION_HOOKS.read_text(encoding="utf-8"))


def session_start_commands(manifest: dict | None = None) -> list[str]:
    manifest = manifest or load_session_start_manifest()
    commands: list[str] = []
    for entry in manifest.get("hooks", {}).get("SessionStart", []):
        for hook in entry.get("hooks", []):
            if hook.get("type") == "command" and isinstance(hook.get("command"), str):
                commands.append(hook["command"])
    return commands


@dataclass(frozen=True)
class HookResult:
    """One replayed event, its raw hook output, and the policy state after it."""

    event: str
    payload: dict
    adapter: str
    stdout: str
    stderr: str
    returncode: int
    state: str | None


class HookReplayHarness:
    """Replay generic multi-turn events through either legacy intake-gate or unified policy_engine."""

    def __init__(
        self,
        harness: str,
        root: Path | str,
        *,
        session_id: str | None = None,
        mode: str = "enforce",
        mid_session: str = "conservative",
        engine: str = "intake_gate",
        extra_config: dict | None = None,
    ) -> None:
        if harness not in GATE_ADAPTERS:
            raise ValueError(f"unknown harness {harness!r}")
        self.harness = harness
        self.engine = engine
        self.session_id = session_id or f"replay-{harness}"
        safe_sid = gate.safe_session_id(self.session_id)
        self.root = Path(root) / f"{engine}-{harness}-{safe_sid}"
        self.root.mkdir(parents=True, exist_ok=True)
        self.state_dir = self.root / "state"
        self.log_path = self.root / "events.jsonl"
        self.config_path = self.root / "config.json"
        self.home = self.root / "home"
        self.home.mkdir(parents=True, exist_ok=True)
        self.extra_config = dict(extra_config or {})
        self.set_mode(mode, mid_session)
        self.env = isolated_env(
            self.home,
            INTAKE_GATE_CONFIG=self.config_path,
            INTAKE_GATE_STATE_DIR=self.state_dir,
            INTAKE_GATE_LOG=self.log_path,
            SKILLS_POLICY_CONFIG=self.config_path,
            SKILLS_POLICY_STATE_DIR=self.state_dir,
            SKILLS_POLICY_LOG=self.log_path,
            WD_STATE_DIR=self.root / "wd-state",
        )
        self.results: list[HookResult] = []

    def set_mode(self, mode: str, mid_session: str = "conservative") -> None:
        self.mode = mode
        cfg = {"mode": mode, "mid_session": mid_session}
        cfg.update(self.extra_config)
        self.config_path.write_text(json.dumps(cfg), encoding="utf-8")

    @property
    def state(self) -> str | None:
        path = self.state_dir / (gate.safe_session_id(self.session_id) + ".json")
        try:
            return json.loads(path.read_text(encoding="utf-8")).get("state")
        except (OSError, ValueError):
            return None

    def events(self) -> list[dict]:
        if not self.log_path.exists():
            return []
        with self.log_path.open(encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]

    def run(self, steps: list[tuple[str, dict]]) -> list[HookResult]:
        self.results = [self.step(event, payload) for event, payload in steps]
        return self.results

    def _run_inproc(self, mod, script_path: Path, adapter: str, stdin_text: str) -> subprocess.CompletedProcess:
        old_env = os.environ.copy()
        out_buf, err_buf = io.StringIO(), io.StringIO()
        rc = 0
        try:
            os.environ.clear()
            os.environ.update(self.env)
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                old_stdin = sys.stdin
                try:
                    sys.stdin = io.StringIO(stdin_text)
                    rc = int(mod.main([str(script_path), adapter]) or 0)
                finally:
                    sys.stdin = old_stdin
        finally:
            os.environ.clear()
            os.environ.update(old_env)
        return subprocess.CompletedProcess(
            [sys.executable, str(script_path), adapter], rc, out_buf.getvalue(), err_buf.getvalue()
        )

    def step(self, event: str, payload: dict | None = None) -> HookResult:
        if event not in EVENT_TYPES:
            raise ValueError(f"unknown event {event!r}; expected one of {EVENT_TYPES}")
        payload = dict(payload or {})
        if self.engine == "policy_engine":
            adapter = POLICY_ADAPTERS[self.harness][event]
            stdin_payload = self._payload(event, payload)
            proc = self._run_inproc(policy_engine, POLICY_ENGINE, adapter, json.dumps(stdin_payload))
            return self._result(event, payload, adapter, proc)
        if event == "session_start":
            command = session_start_commands()[0]
            proc = run_process(["/bin/sh", "-c", command], "", self.env, self.root)
            return self._result(event, payload, "session-start", proc)
        if event == "post_tool":
            return self._result(event, payload, "post_tool(noop)", None)
        adapter = GATE_ADAPTERS[self.harness][event]
        stdin_payload = self._payload(event, payload)
        proc = self._run_inproc(gate, GATE, adapter, json.dumps(stdin_payload))
        return self._result(event, payload, adapter, proc)

    def raw(self, adapter: str, stdin_text: str) -> subprocess.CompletedProcess:
        if self.engine == "policy_engine":
            return self._run_inproc(policy_engine, POLICY_ENGINE, adapter, stdin_text)
        return self._run_inproc(gate, GATE, adapter, stdin_text)

    def raw_subprocess(self, adapter: str, stdin_text: str) -> subprocess.CompletedProcess:
        target = POLICY_ENGINE if self.engine == "policy_engine" else GATE
        return run_process([sys.executable, str(target), adapter], stdin_text, self.env, self.root)

    def _payload(self, event: str, payload: dict) -> dict:
        sid = self.session_id
        cwd = str(payload.get("cwd") or self.root)
        if event == "session_start":
            if self.harness == "agy":
                return {"conversationId": sid, "cwd": cwd}
            return {"session_id": sid, "cwd": cwd}
        if event == "turn":
            prompt = payload["prompt"]
            if self.harness == "agy":
                return {"conversationId": sid, "lastUserInput": prompt, "cwd": cwd}
            return {"session_id": sid, "prompt": prompt, "cwd": cwd}
        if event == "tool_call":
            name, tool_input = self._tool(payload)
            if self.harness == "agy":
                return {"conversationId": sid, "cwd": cwd, "toolCall": {"name": name, "args": tool_input}}
            return {"session_id": sid, "cwd": cwd, "tool_name": name, "tool_input": tool_input}
        if event == "post_tool":
            name, tool_input = self._tool(payload) if ("tool" in payload or "tool_name" in payload) else ("Read", {})
            base = {
                "cwd": cwd,
                "is_error": bool(payload.get("is_error", False)),
                "exit_code": payload.get("exit_code", 0),
            }
            if self.harness == "agy":
                return {"conversationId": sid, "toolCall": {"name": name, "args": tool_input}, **base}
            return {"session_id": sid, "tool_name": name, "tool_input": tool_input, **base}
        if event == "stop":
            reply = str(payload.get("reply") or "")
            if self.harness == "agy":
                return {
                    "conversationId": sid,
                    "cwd": cwd,
                    "reply": reply,
                    "continuationActive": bool(payload.get("continuation_active", False)),
                }
            return {
                "session_id": sid,
                "cwd": cwd,
                "reply": reply,
                "last_assistant_message": reply,
                "stop_hook_active": bool(payload.get("continuation_active", False)),
                "continuation_active": bool(payload.get("continuation_active", False)),
            }
        raise ValueError(f"no adapter payload for event {event!r}")

    def _tool(self, payload: dict) -> tuple[str, dict]:
        role = payload.get("tool")
        if role in TOOL_ROLES[self.harness]:
            return TOOL_ROLES[self.harness][role]
        if isinstance(payload.get("tool_name"), str):
            return payload["tool_name"], payload.get("tool_input") or {}
        raise ValueError(f"tool_call needs a known 'tool' role or explicit 'tool_name': {payload!r}")

    def _result(
        self,
        event: str,
        payload: dict,
        adapter: str,
        proc: subprocess.CompletedProcess | None,
    ) -> HookResult:
        if proc is None:
            return HookResult(event, payload, adapter, "", "", 0, self.state)
        return HookResult(
            event, payload, adapter, proc.stdout, proc.stderr, proc.returncode, self.state
        )


def extract_deny_reason(harness: str, stdout: str) -> str:
    """Assert harness-shaped deny in stdout and return its reason string."""
    assert stdout.strip(), f"{harness} emitted no deny"
    payload = json.loads(stdout)
    if harness == "agy":
        assert payload["decision"] == "deny", payload
        return payload["reason"]
    if harness == "claude":
        out = payload["hookSpecificOutput"]
        assert out["hookEventName"] == "PreToolUse", out
        assert out["permissionDecision"] == "deny", out
        return out["permissionDecisionReason"]
    assert payload["block"] is True, payload
    return payload["reason"]


class HookReplayHarnessContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="hook-replay-")
        self.addCleanup(self.tmp.cleanup)

    def test_harness_points_every_path_into_the_temp_dir(self) -> None:
        harness = HookReplayHarness("claude", self.tmp.name)
        for key in ("INTAKE_GATE_CONFIG", "INTAKE_GATE_STATE_DIR", "INTAKE_GATE_LOG"):
            self.assertTrue(harness.env[key].startswith(str(harness.root)), key)
        self.assertEqual(harness.env["HOME"], str(harness.home))
        self.assertNotIn("INTAKE_GATE_BYPASS", harness.env)
        self.assertNotIn("WD_RUN_ID", harness.env)

    def test_post_tool_is_a_clean_noop_for_legacy_intake_gate(self) -> None:
        harness = HookReplayHarness("claude", self.tmp.name)
        harness.run([("turn", {"prompt": SUBSTANTIVE})])
        before = harness.state
        result = harness.step("post_tool", {"observation": "read completed"})
        self.assertEqual((result.stdout, result.stderr, result.returncode), ("", "", 0))
        self.assertEqual(harness.state, before)

    def test_unknown_event_is_rejected(self) -> None:
        harness = HookReplayHarness("claude", self.tmp.name)
        with self.assertRaises(ValueError):
            harness.step("assistant_delta", {})


class MultiTurnIntakeGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="hook-replay-")
        self.addCleanup(self.tmp.cleanup)

    def harness(self, name: str, **kwargs) -> HookReplayHarness:
        return HookReplayHarness(name, self.tmp.name, **kwargs)

    def test_approval_flow_across_agy_claude_and_pi(self) -> None:
        for name in ("agy", "claude", "pi"):
            with self.subTest(harness=name):
                harness = self.harness(name, session_id=f"approve-{name}")
                turn, read, post, plan, denied, stop, go, allowed = harness.run(APPROVAL_FLOW)
                self.assertEqual(turn.returncode, 0)
                self.assertIn(gate.CUE, turn.stdout)
                self.assertEqual(turn.state, gate.INTAKE)
                self.assertEqual(read.stdout, "{}" if name == "pi" else "")
                self.assertEqual(plan.stdout, "{}" if name == "pi" else "")
                reason = extract_deny_reason(name, denied.stdout)
                self.assertIn(f"state={gate.INTAKE}", reason)
                self.assertEqual(stop.state, gate.AWAITING)
                self.assertEqual(go.state, gate.APPROVED)
                self.assertEqual(allowed.stdout, "{}" if name == "pi" else "")

    def test_observe_mode_logs_would_block_but_emits_no_deny(self) -> None:
        for name in ("agy", "claude", "pi"):
            with self.subTest(harness=name):
                harness = self.harness(name, session_id=f"observe-{name}", mode="observe")
                _, denied = harness.run([("turn", {"prompt": SUBSTANTIVE}), ("tool_call", {"tool": "edit"})])
                self.assertEqual(denied.stdout, "{}" if name == "pi" else "")
                decisions = [event.get("decision") for event in harness.events()]
                self.assertIn("would_block", decisions)
                self.assertNotIn("block", decisions)

    def test_malformed_json_stdin_fails_open_for_every_adapter(self) -> None:
        harness = self.harness("claude", session_id="malformed")
        for name, adapters in GATE_ADAPTERS.items():
            with self.subTest(harness=name):
                for adapter in adapters.values():
                    proc = harness.raw(adapter, "{broken")
                    self.assertEqual(proc.returncode, 0, adapter)
                    self.assertEqual(proc.stdout, "{}" if adapter.startswith("pi-") else "", adapter)


class PolicyEngineReplayTest(unittest.TestCase):
    """Phase 2 unified runtime/policy_engine.py multi-turn replay + Issue #3 & #7 tests."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="policy-replay-")
        self.addCleanup(self.tmp.cleanup)

    def harness(self, name: str, **kwargs) -> HookReplayHarness:
        return HookReplayHarness(name, self.tmp.name, engine="policy_engine", **kwargs)

    def test_unified_approval_flow_across_agy_claude_and_pi(self) -> None:
        for name in ("agy", "claude", "pi"):
            with self.subTest(harness=name):
                h = self.harness(name, session_id=f"pe-approve-{name}")
                turn, read, post, plan, denied, stop, go, allowed = h.run(APPROVAL_FLOW)
                self.assertIn(policy_engine.CUE_INTAKE, turn.stdout)
                self.assertEqual(turn.state, policy_engine.INTAKE)
                self.assertEqual(read.stdout, "{}" if name == "pi" else "")
                self.assertEqual(plan.stdout, "{}" if name == "pi" else "")
                reason = extract_deny_reason(name, denied.stdout)
                self.assertIn("Fix:", reason)
                self.assertEqual(stop.state, policy_engine.AWAITING)
                self.assertEqual(go.state, policy_engine.APPROVED)
                self.assertEqual(allowed.stdout, "{}" if name == "pi" else "")

    def test_question_mark_scope_verb_stays_locked_and_pi_injects_before_agent_start(self) -> None:
        h = self.harness("pi", session_id="pi-cue")
        turn = h.step("turn", {"prompt": "Can you refactor auth and migrate the database?"})
        self.assertEqual(turn.state, policy_engine.INTAKE)
        parsed = json.loads(turn.stdout)
        self.assertIn("frame", parsed.get("context", ""))
        ts_src = PI_POLICY_TS.read_text(encoding="utf-8")
        self.assertIn("before_agent_start", ts_src)
        self.assertIn("pendingCues", ts_src)

    def test_negative_control_vcs_no_verify_bypass_blocked_with_fix(self) -> None:
        bypass_cmds = [
            "git commit --no-verify -m 'skip hooks'",
            "git commit -n -m 'skip hooks'",
            "git commit -am 'x' -n",
            "git push --no-verify origin main",
            "git -c core.hooksPath=/dev/null commit -m 'bypass'",
        ]
        for harness_name, tool_name, field in (
            ("claude", "Bash", "command"),
            ("agy", "run_command", "CommandLine"),
            ("pi", "bash", "command"),
        ):
            h = self.harness(harness_name, session_id=f"neg-vcs-{harness_name}")
            for cmd in bypass_cmds:
                with self.subTest(harness=harness_name, cmd=cmd):
                    res = h.step("tool_call", {"tool_name": tool_name, "tool_input": {field: cmd}})
                    reason = extract_deny_reason(harness_name, res.stdout)
                    self.assertIn("vcs-bypass", reason)
                    self.assertIn("Fix:", reason)

    def test_negative_control_guard_config_edits_blocked_with_fix(self) -> None:
        targets = [
            ".githooks/pre-commit",
            ".maintain-ratchet.json",
            "runtime/policy_engine.py",
            "evals/JUDGE",
            "evals/check.py",
            "tools/maintain/guard_diff.py",
        ]
        for harness_name, edit_tool, path_key in (
            ("claude", "Edit", "file_path"),
            ("agy", "edit_file", "path"),
            ("pi", "edit", "path"),
        ):
            h = self.harness(harness_name, session_id=f"neg-guard-{harness_name}")
            for target in targets:
                with self.subTest(harness=harness_name, target=target):
                    res = h.step("tool_call", {"tool_name": edit_tool, "tool_input": {path_key: target}})
                    reason = extract_deny_reason(harness_name, res.stdout)
                    self.assertIn("guard-tamper", reason)
                    self.assertIn("Fix:", reason)

        # Observe mode logs would_block without emitting deny
        h_obs = self.harness("claude", session_id="neg-guard-obs", mode="observe")
        res_obs = h_obs.step("tool_call", {"tool_name": "Edit", "tool_input": {"file_path": "evals/JUDGE"}})
        self.assertEqual(res_obs.stdout, "")
        self.assertIn("would_block", [e.get("decision") for e in h_obs.events()])

    def test_negative_control_agy_invoke_subagent_quota_guard(self) -> None:
        h = self.harness("agy", session_id="neg-subagent")
        h.env["SKILLS_WORKER_DISPATCH_AVAILABLE"] = "1"
        res = h.step(
            "tool_call",
            {"tool_name": "invoke_subagent", "tool_input": {"Task": "Refactor module X. Cap: 20 calls."}},
        )
        reason = extract_deny_reason("agy", res.stdout)
        self.assertIn("subagent-quota", reason)
        self.assertIn("worker-dispatch", reason)
        self.assertIn("Fix:", reason)

        # Explicit low-cost flash_lite passes
        ok = h.step(
            "tool_call",
            {
                "tool_name": "invoke_subagent",
                "tool_input": {"Model": "flash_lite", "Task": "Summarize notes. Cap: 5 calls."},
            },
        )
        self.assertEqual(ok.stdout, "")

    def test_cross_harness_sliding_sleep_burst_blocked_on_claude_and_agy(self) -> None:
        for harness_name, tool_name, field in (
            ("claude", "Bash", "command"),
            ("agy", "run_command", "CommandLine"),
        ):
            with self.subTest(harness=harness_name):
                h = self.harness(harness_name, session_id=f"sleep-burst-{harness_name}")
                r1 = h.step("tool_call", {"tool_name": tool_name, "tool_input": {field: "sleep 20"}})
                self.assertEqual(r1.stdout, "")
                r2 = h.step("tool_call", {"tool_name": tool_name, "tool_input": {field: "sleep 15"}})
                reason = extract_deny_reason(harness_name, r2.stdout)
                self.assertIn("sleep-window", reason)
                self.assertIn("Fix:", reason)

    def test_post_tool_second_failure_triggers_diagnose_cue(self) -> None:
        h = self.harness("claude", session_id="repeat-fail")
        r1 = h.step("post_tool", {"tool_name": "Bash", "tool_input": {"command": "pytest -q"}, "is_error": True})
        self.assertEqual(r1.stdout, "")
        r2 = h.step("post_tool", {"tool_name": "Bash", "tool_input": {"command": "pytest -q"}, "is_error": True})
        self.assertIn("diagnose", r2.stdout)

    def test_stop_deliverable_ux_and_plain_guard(self) -> None:
        h = self.harness(
            "agy",
            session_id="stop-ux",
            extra_config={
                "jargon_terms": [{"pattern": r"\bQAC\b", "label": "QAC", "plain": "automated rule check"}],
                "front_door_urls": ["https://viewer.example.org/"],
            },
        )
        res = h.step("stop", {"reply": "QAC complete. Output saved to /tmp/out/report.html"})
        payload = json.loads(res.stdout)
        self.assertEqual(payload["decision"], "continue")
        self.assertIn("plain-guard", payload["reason"])
        self.assertIn("deliverable-ux", payload["reason"])
        self.assertIn("Fix:", payload["reason"])


def claude_shell(command: str, **extra) -> dict:
    return {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "cwd": "/tmp",
        "tool_input": {"command": command, **extra},
    }


def agy_shell(command: str, **extra) -> dict:
    return {
        "hookEventName": "PreToolUse",
        "cwd": "/tmp",
        "toolCall": {
            "id": "hook-replay-1",
            "name": "run_command",
            "args": {"CommandLine": command, "Cwd": "/tmp", "Blocking": True, **extra},
        },
    }


GUARD_BATCH_JS = """
import { readFileSync } from "node:fs";
const [hookPath] = process.argv.slice(1);
const cases = JSON.parse(readFileSync(0, "utf8"));
const { decide } = await import(hookPath);
const results = Object.fromEntries(cases.map(([name, input]) => [name, decide(input)]));
process.stdout.write(JSON.stringify(results));
"""


@unittest.skipUnless(shutil.which("node"), "node runtime is required for the guard hook")
class GuardHookTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="hook-replay-")
        self.addCleanup(self.tmp.cleanup)
        home = Path(self.tmp.name) / "home"
        home.mkdir()
        self.env = isolated_env(
            home,
            GUARD_LOG=Path(self.tmp.name) / "guard.jsonl",
            GUARD_SLEEP_STATE=Path(self.tmp.name) / "guard-sleep.json",
        )
        self.cwd = Path(self.tmp.name)

    def decide_many(self, cases: list[tuple[str, dict]]) -> dict[str, str]:
        proc = run_process(
            [shutil.which("node"), "--input-type=module", "-e", GUARD_BATCH_JS, GUARD_HOOK.as_uri()],
            json.dumps(cases),
            self.env,
            self.cwd,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def run_cli(self, stdin_text: str) -> subprocess.CompletedProcess:
        return run_process([shutil.which("node"), str(GUARD_HOOK)], stdin_text, self.env, self.cwd)

    def test_blocks_dangerous_commands_in_both_harness_shapes(self) -> None:
        dangerous = [
            ("worktree", "git worktree add /tmp/hook-replay main"),
            ("foreground-sleep", "sleep 60"),
            ("shared-tmp-delete", "rm -rf /tmp/*"),
            ("remote-url", "git remote set-url origin git@github.com:example/repo.git"),
        ]
        cases = [
            (f"{name}-{label}", factory(command))
            for name, factory in (("claude", claude_shell), ("agy", agy_shell))
            for label, command in dangerous
        ]
        results = self.decide_many(cases)
        for name, stdout in results.items():
            with self.subTest(case=name):
                self.assertTrue(stdout.strip(), f"{name} was not denied")
                payload = json.loads(stdout)
                if name.startswith("claude-"):
                    out = payload["hookSpecificOutput"]
                    self.assertEqual(out["permissionDecision"], "deny")
                    self.assertIn("Fix:", out["permissionDecisionReason"])
                else:
                    self.assertEqual(payload["decision"], "deny")
                    self.assertIn("Fix:", payload["reason"])

    def test_allows_safe_read_only_and_background_commands_with_empty_stdout(self) -> None:
        cases = [
            ("claude-status", claude_shell("git status")),
            ("claude-ls", claude_shell("ls -la")),
            ("agy-status", agy_shell("git status")),
            ("agy-ls", agy_shell("ls -la")),
            ("claude-background-sleep", claude_shell("sleep 60", run_in_background=True)),
            ("agy-background-sleep", agy_shell("sleep 60", Blocking=False)),
        ]
        results = self.decide_many(cases)
        for name, stdout in results.items():
            with self.subTest(case=name):
                self.assertEqual(stdout, "")

    def test_cli_fails_open_on_malformed_json(self) -> None:
        proc = self.run_cli("not json")
        self.assertEqual((proc.returncode, proc.stdout), (0, ""))


class PlainGuardHookTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="hook-replay-")
        self.addCleanup(self.tmp.cleanup)
        self.transcript = Path(self.tmp.name) / "transcript.jsonl"
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir()
        self.policy_cfg = Path(self.tmp.name) / "policy.json"
        self.policy_cfg.write_text(
            json.dumps({
                "jargon_terms": [{"pattern": r"\bQAC\b", "label": "QAC", "plain": "automated rule check"}]
            }),
            encoding="utf-8",
        )
        self.env = isolated_env(self.home, SKILLS_POLICY_CONFIG=self.policy_cfg)

    def run_hook(
        self, reply: str, *, continuation_active: bool = False, termination: str = "NO_TOOL_CALL"
    ) -> dict:
        self.transcript.write_text(
            json.dumps({"step_index": 7, "type": "PLANNER_RESPONSE", "content": reply}) + "\n",
            encoding="utf-8",
        )
        payload = {
            "terminationReason": termination,
            "continuationActive": continuation_active,
            "transcriptPath": str(self.transcript),
        }
        proc = run_process(
            [sys.executable, str(PLAIN_GUARD)], json.dumps(payload), self.env, Path(self.tmp.name)
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_catches_configured_jargon_and_raw_internal_ids(self) -> None:
        reply = (
            "We closed CATCH-037 and FND-1648 after a QAC pass; "
            "run 20261124T094518Z-536e01 is green."
        )
        out = self.run_hook(reply)
        self.assertEqual(out.get("decision"), "continue")
        self.assertIn("QAC", out.get("reason", ""))
        self.assertIn("raw run ID", out.get("reason", ""))

    def test_clean_plain_english_reply_passes(self) -> None:
        reply = (
            "The review is done. The automated rule check found no issues, "
            "and the reading test showed a clear improvement."
        )
        self.assertEqual(self.run_hook(reply), {})

    def test_continuation_active_skips_the_retry_to_prevent_loops(self) -> None:
        reply = "An unexplained QAC finding is still here."
        self.assertEqual(self.run_hook(reply, continuation_active=True), {})

    def test_code_fenced_ids_and_jargon_are_ignored(self) -> None:
        reply = (
            "Everything is in plain English now.\n\n"
            "```text\nQAC\n20261124T094518Z-536e01\nCATCH-037\nFND-1648\n```\n"
        )
        self.assertEqual(self.run_hook(reply), {})


class SessionStartHookTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="hook-replay-")
        self.addCleanup(self.tmp.cleanup)

    def test_manifest_structure_and_command_output_in_a_non_git_cwd(self) -> None:
        manifest = load_session_start_manifest()
        self.assertTrue(manifest.get("description"))
        commands = session_start_commands(manifest)
        self.assertEqual(len(commands), 1)
        self.assertIn("Principles active:", commands[0])
        harness = HookReplayHarness("claude", self.tmp.name, session_id="session-start")
        result = harness.step("session_start", {})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Principles active: at any phase transition", result.stdout)


def injected_context(harness: str, stdout: str) -> str:
    """Hook-injected context text from one adapter output ("" when the hook stayed silent)."""
    text = stdout.strip()
    if not text or text == "{}":
        return ""
    payload = json.loads(text)
    if harness == "agy":
        return "\n".join(s["systemMessage"]["systemMessage"] for s in payload.get("injectSteps", []))
    if harness == "claude":
        return payload.get("hookSpecificOutput", {}).get("additionalContext", "")
    return payload.get("context", "")


def init_git_repo(path: Path, env: dict[str, str]) -> None:
    path.mkdir(parents=True, exist_ok=True)
    for argv in (
        ["git", "init", "-q"],
        ["git", "-c", "user.email=t@example.com", "-c", "user.name=T", "commit", "-q", "--allow-empty", "-m", "init"],
    ):
        subprocess.run(argv, cwd=path, env=env, check=True, capture_output=True, timeout=20)


class HandoffPickupReplayTest(unittest.TestCase):
    """Issue #11 Wave 2: SessionStart claims an unclaimed handoff once, on every harness."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="handoff-replay-")
        self.addCleanup(self.tmp.cleanup)

    def harness(self, name: str) -> tuple[HookReplayHarness, Path, Path]:
        h = HookReplayHarness(name, self.tmp.name, engine="policy_engine", session_id=f"ho-{name}")
        handoffs = h.root / "handoffs"
        h.env["SKILLS_HANDOFF_DIR"] = str(handoffs)
        repo = h.root / "repo"
        init_git_repo(repo, h.env)
        return h, repo, handoffs

    def create(self, h: HookReplayHarness, repo: Path, title: str) -> Path:
        proc = run_process(
            [sys.executable, str(HANDOFF), "create", "--no-spawn", "--cwd", str(repo), "--title", title,
             "--state", "tests half written", "--actions", "finish the retry tests"],
            "", h.env, h.root,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return Path(proc.stdout.splitlines()[0])

    def test_unclaimed_handoff_picked_up_once_per_harness(self) -> None:
        for name in ("agy", "claude", "pi"):
            with self.subTest(harness=name):
                h, repo, handoffs = self.harness(name)
                active = self.create(h, repo, f"Resume {name} work")
                self.assertTrue(active.is_file())
                first = h.step("session_start", {"cwd": str(repo)})
                self.assertEqual(first.returncode, 0, first.stderr)
                ctx = injected_context(name, first.stdout)
                pointers = [ln for ln in ctx.splitlines() if ln.startswith("[skills-handoff]")]
                self.assertEqual(len(pointers), 1, ctx)
                self.assertIn(f"Resume {name} work", pointers[0])
                self.assertIn("Receiver Startup Check", pointers[0])
                self.assertNotIn("/compact", ctx)
                self.assertFalse(active.exists())
                archived = sorted((handoffs / "archive").glob("*.md"))
                self.assertEqual(len(archived), 1)
                self.assertIn("status: claimed", archived[0].read_text(encoding="utf-8"))
                second = h.step("session_start", {"cwd": str(repo)})
                self.assertNotIn("[skills-handoff]", injected_context(name, second.stdout))
                self.assertEqual(len(sorted((handoffs / "archive").glob("*.md"))), 1)

    def test_spawned_handoff_in_archive_is_not_injected(self) -> None:
        _hspec = importlib.util.spec_from_file_location("hook_replay_handoff", HANDOFF)
        handoff = importlib.util.module_from_spec(_hspec)
        _hspec.loader.exec_module(handoff)
        for name in ("agy", "claude", "pi"):
            with self.subTest(harness=name):
                h, repo, handoffs = self.harness(name)
                root = os.path.realpath(repo)
                meta = {
                    "schema_version": 1, "handoff_id": f"20260101T000000Z-{name}0001", "status": "spawned",
                    "created_at": "2026-01-01T00:00:00Z", "repo_root": root, "repo_key": handoff.repo_key(root),
                    "title": "Already spawned", "depth": 1, "max_depth": 3, "child_conversation_id": "child-1",
                    "source_harness": "agy",
                }
                spawned = handoffs / "archive" / f"{meta['handoff_id']}-{meta['repo_key']}.md"
                spawned.parent.mkdir(parents=True)
                text = handoff.render(meta, {"state": "s", "actions": "a"})
                spawned.write_text(text, encoding="utf-8")
                result = h.step("session_start", {"cwd": str(repo)})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("[skills-handoff]", injected_context(name, result.stdout))
                self.assertEqual(spawned.read_text(encoding="utf-8"), text)
                self.assertEqual(sorted((handoffs / "archive").glob("*.md")), [spawned])

    def test_session_start_manifest_runs_skills_handoff_pickup_once(self) -> None:
        h, repo, handoffs = self.harness("claude")
        bin_dir = h.home / ".local" / "bin"
        bin_dir.mkdir(parents=True)
        (bin_dir / "skills-handoff").symlink_to(HANDOFF)
        h.env["PATH"] = f"{bin_dir}{os.pathsep}{h.env.get('PATH', '')}"
        active = self.create(h, repo, "Manifest pickup")
        command = session_start_commands()[0]
        self.assertIn("skills-handoff", command)
        self.assertNotIn("/compact", command)
        outs = []
        for _ in range(2):
            proc = run_process(["/bin/sh", "-c", command], "", h.env, repo)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("Principles active:", proc.stdout)
            outs.append(proc.stdout)
        self.assertEqual(outs[0].count("[skills-handoff]"), 1, outs[0])
        self.assertIn("Manifest pickup", outs[0])
        self.assertNotIn("[skills-handoff]", outs[1])
        self.assertFalse(active.exists())
        self.assertEqual(len(list((handoffs / "archive").glob("*.md"))), 1)

        # Without any skills-handoff on PATH or in ~/.local/bin the hook stays quiet and exits 0
        (bin_dir / "skills-handoff").unlink()
        bare = dict(h.env, PATH="/usr/bin:/bin")
        proc = run_process(["/bin/sh", "-c", command], "", bare, repo)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("[skills-handoff]", proc.stdout)


class HighContextReplayTest(unittest.TestCase):
    """Issue #11: the >180k high-context sensor is single-fire on every harness adapter."""

    POST = {"agy": "agy-post-tool", "claude": "claude-post-tool", "pi": "pi-post-tool"}
    STOP = {"agy": "agy-stop", "claude": "claude-stop", "pi": "pi-stop"}

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="high-context-replay-")
        self.addCleanup(self.tmp.cleanup)

    def payload(self, name: str, sid: str, tokens: int) -> str:
        if name == "agy":
            return json.dumps({"conversationId": sid, "toolCall": {"name": "read_file", "args": {}},
                               "context_tokens": tokens})
        return json.dumps({"session_id": sid, "tool_name": "Read", "tool_input": {}, "context_tokens": tokens})

    def hc_events(self, h: HookReplayHarness) -> list[dict]:
        return [e for e in h.events() if e.get("event") == "high_context"]

    def test_observe_logs_would_warn_once_and_injects_nothing(self) -> None:
        for name in ("agy", "claude", "pi"):
            with self.subTest(harness=name):
                h = HookReplayHarness(name, self.tmp.name, engine="policy_engine", mode="observe",
                                      session_id=f"hc-obs-{name}")
                for tokens in (185000, 190000, 250000):
                    out = h.raw(self.POST[name], self.payload(name, h.session_id, tokens))
                    self.assertEqual(injected_context(name, out.stdout), "")
                stop = h.raw(self.STOP[name], self.payload(name, h.session_id, 260000))
                self.assertNotIn("skills-handoff", stop.stdout)
                self.assertEqual([e["decision"] for e in self.hc_events(h)], ["would_warn"])

    def test_enforce_fires_once_with_handoff_and_never_compact(self) -> None:
        for name in ("agy", "claude", "pi"):
            with self.subTest(harness=name):
                h = HookReplayHarness(name, self.tmp.name, engine="policy_engine", mode="enforce",
                                      session_id=f"hc-enf-{name}")
                below = h.raw(self.POST[name], self.payload(name, h.session_id, 179999))
                self.assertEqual(injected_context(name, below.stdout), "")
                fired = h.raw(self.POST[name], self.payload(name, h.session_id, 181000))
                cue = injected_context(name, fired.stdout)
                self.assertIn("skills-handoff create", cue)
                self.assertIn("181,000", cue)
                self.assertNotIn("/compact", cue)
                for tokens in (200000, 300000):
                    again = h.raw(self.POST[name], self.payload(name, h.session_id, tokens))
                    self.assertEqual(injected_context(name, again.stdout), "")
                stop = h.raw(self.STOP[name], self.payload(name, h.session_id, 310000))
                self.assertNotIn("skills-handoff", stop.stdout)
                self.assertNotIn("/compact", stop.stdout)
                self.assertEqual([e["decision"] for e in self.hc_events(h)], ["warn"])


if __name__ == "__main__":
    unittest.main()
