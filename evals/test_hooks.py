#!/usr/bin/env python3
"""Offline multi-turn hook replay suite for the live intake-gate, guard, plain-guard,
session-start hooks, and unified runtime/policy_engine.py (Layer 0).

Every scenario is plain data: a list of ``(event_type, payload)`` steps in the shared
``session_start`` / ``turn`` / ``tool_call`` / ``post_tool`` / ``stop`` vocabulary.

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

sys.dont_write_bytecode = True  # importing the gate must not write __pycache__ into the repo

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "tools" / "intake-gate" / "intake_gate.py"
GUARD_HOOK = ROOT / "tools" / "guard" / "hook.mjs"
PLAIN_GUARD = ROOT / "tools" / "plain-guard" / "plain_guard.py"
SESSION_HOOKS = ROOT / "hooks" / "session-start" / "hooks" / "hooks.json"
POLICY_ENGINE = ROOT / "runtime" / "policy_engine.py"

_spec = importlib.util.spec_from_file_location("hook_replay_intake_gate", GATE)
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)

_pe_spec = importlib.util.spec_from_file_location("hook_replay_policy_engine", POLICY_ENGINE)
policy_engine = importlib.util.module_from_spec(_pe_spec)
_pe_spec.loader.exec_module(policy_engine)

EVENT_TYPES = ("session_start", "turn", "tool_call", "post_tool", "stop")

SUBSTANTIVE = (
    "Build a retry and dead-letter queue for our webhook delivery service so failed "
    "posts are retried with backoff and parked after five attempts."
)

# One reusable multi-turn fixture. The same steps feed agy, Claude Code and pi below, and
# are shared by the unified policy engine replay tests.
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

# Generic tool roles in fixtures -> each harness's concrete read-only, planning and
# mutating tool names.
TOOL_ROLES = {
    "agy": {
        "read": ("read_file", {}),
        "plan": ("run_command", {"CommandLine": "worker-dispatch plan"}),
        "edit": ("edit_file", {}),
    },
    "claude": {
        "read": ("Read", {}),
        "plan": ("Bash", {"command": "worker-dispatch plan"}),
        "edit": ("Edit", {}),
    },
    "pi": {
        "read": ("read", {}),
        "plan": ("bash", {"command": "worker-dispatch plan"}),
        "edit": ("write", {}),
    },
}


def isolated_env(home: Path, **extra) -> dict[str, str]:
    """A copy of the environment with live state/config paths and headless bypasses gone."""
    env = dict(os.environ)
    for key in ("INTAKE_GATE_BYPASS", "SKILLS_POLICY_BYPASS", "WD_RUN_ID", "SKILLS_ALLOW_GUARD_EDIT"):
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
    """Replay generic multi-turn events through the live hook entrypoints."""

    def __init__(
        self,
        harness: str,
        root: Path | str,
        *,
        session_id: str | None = None,
        mode: str = "enforce",
        mid_session: str = "conservative",
    ) -> None:
        if harness not in GATE_ADAPTERS:
            raise ValueError(f"unknown harness {harness!r}")
        self.harness = harness
        self.session_id = session_id or f"replay-{harness}"
        safe_sid = gate.safe_session_id(self.session_id)
        self.root = Path(root) / f"{harness}-{safe_sid}"
        self.root.mkdir(parents=True, exist_ok=True)
        self.state_dir = self.root / "state"
        self.log_path = self.root / "events.jsonl"
        self.config_path = self.root / "config.json"
        self.home = self.root / "home"
        self.home.mkdir(parents=True, exist_ok=True)
        self.set_mode(mode, mid_session)
        self.env = isolated_env(
            self.home,
            INTAKE_GATE_CONFIG=self.config_path,
            INTAKE_GATE_STATE_DIR=self.state_dir,
            INTAKE_GATE_LOG=self.log_path,
        )
        self.results: list[HookResult] = []

    def set_mode(self, mode: str, mid_session: str = "conservative") -> None:
        """Write a fresh temp config; the live gate re-reads it on every call."""
        self.mode = mode
        self.config_path.write_text(
            json.dumps({"mode": mode, "mid_session": mid_session}), encoding="utf-8"
        )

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

    def _run_gate_inproc(self, adapter: str, stdin_text: str) -> subprocess.CompletedProcess:
        """Run intake_gate.main in-process with isolated env/stdin/stdout (keeps suite <2s)."""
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
                    rc = int(gate.main([str(GATE), adapter]) or 0)
                finally:
                    sys.stdin = old_stdin
        finally:
            os.environ.clear()
            os.environ.update(old_env)
        return subprocess.CompletedProcess([sys.executable, str(GATE), adapter], rc, out_buf.getvalue(), err_buf.getvalue())

    def step(self, event: str, payload: dict | None = None) -> HookResult:
        if event not in EVENT_TYPES:
            raise ValueError(f"unknown event {event!r}; expected one of {EVENT_TYPES}")
        payload = dict(payload or {})
        if event == "session_start":
            command = session_start_commands()[0]
            proc = run_process(["/bin/sh", "-c", command], "", self.env, self.root)
            return self._result(event, payload, "session-start", proc)
        if event == "post_tool":
            return self._result(event, payload, "post_tool(noop)", None)
        adapter = GATE_ADAPTERS[self.harness][event]
        stdin_payload = self._payload(event, payload)
        proc = self._run_gate_inproc(adapter, json.dumps(stdin_payload))
        return self._result(event, payload, adapter, proc)

    def raw(self, adapter: str, stdin_text: str) -> subprocess.CompletedProcess:
        """Call one adapter with literal stdin (used for fail-open checks)."""
        return self._run_gate_inproc(adapter, stdin_text)

    def raw_subprocess(self, adapter: str, stdin_text: str) -> subprocess.CompletedProcess:
        """Invoke intake_gate.py as a real subprocess CLI for end-to-end process contract proof."""
        return run_process([sys.executable, str(GATE), adapter], stdin_text, self.env, self.root)

    def _payload(self, event: str, payload: dict) -> dict:
        sid = self.session_id
        if event == "turn":
            prompt = payload["prompt"]
            if self.harness == "agy":
                return {"conversationId": sid, "lastUserInput": prompt}
            return {"session_id": sid, "prompt": prompt}
        if event == "tool_call":
            name, tool_input = self._tool(payload)
            if self.harness == "agy":
                return {"conversationId": sid, "toolCall": {"name": name, "args": tool_input}}
            return {"session_id": sid, "tool_name": name, "tool_input": tool_input}
        if event == "stop":
            if self.harness == "agy":
                return {"conversationId": sid}
            return {"session_id": sid}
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


class HookReplayHarnessContractTest(unittest.TestCase):
    """The fixture runner itself: event vocabulary, no-op post_tool, temp-only paths."""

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

    def test_post_tool_is_a_clean_noop_that_keeps_state(self) -> None:
        harness = HookReplayHarness("claude", self.tmp.name)
        harness.run([("turn", {"prompt": SUBSTANTIVE})])
        before = harness.state
        result = harness.step("post_tool", {"observation": "read completed"})
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.adapter, "post_tool(noop)")
        self.assertEqual(harness.state, before)

    def test_unknown_event_is_rejected(self) -> None:
        harness = HookReplayHarness("claude", self.tmp.name)
        with self.assertRaises(ValueError):
            harness.step("assistant_delta", {})


class MultiTurnIntakeGateTest(unittest.TestCase):
    """Substantive ask -> read-only hold -> stop -> go -> execution, on every harness."""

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
                self.assertEqual(read.state, gate.INTAKE)

                self.assertEqual(post.stdout, "")
                self.assertEqual(post.state, gate.INTAKE)

                self.assertEqual(plan.stdout, "{}" if name == "pi" else "")
                self.assertEqual(plan.state, gate.INTAKE)

                reason = self.deny_reason(name, denied.stdout)
                self.assertIn(f"state={gate.INTAKE}", reason)
                self.assertEqual(denied.state, gate.INTAKE)

                self.assertEqual(stop.state, gate.AWAITING)

                self.assertNotIn(gate.CUE, go.stdout)
                self.assertEqual(go.state, gate.APPROVED)
                self.assertEqual(allowed.stdout, "{}" if name == "pi" else "")
                self.assertEqual(allowed.state, gate.APPROVED)

    def test_observe_mode_logs_would_block_but_emits_no_deny(self) -> None:
        for name in ("agy", "claude", "pi"):
            with self.subTest(harness=name):
                harness = self.harness(name, session_id=f"observe-{name}", mode="observe")
                turn, denied = harness.run(
                    [
                        ("turn", {"prompt": SUBSTANTIVE}),
                        ("tool_call", {"tool": "edit"}),
                    ]
                )
                self.assertEqual(turn.returncode, 0)
                self.assertEqual(denied.stdout, "{}" if name == "pi" else "")
                self.assertEqual(denied.returncode, 0)
                self.assertEqual(denied.state, gate.INTAKE)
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
                self.assertIsNone(harness.state)

    def test_trivial_lookup_and_one_line_fix_stay_direct(self) -> None:
        cases = {
            "claude": "Fix the typo in README.md",
            "agy": "git status",
            "pi": "what is a vector clock?",
        }
        for name, prompt in cases.items():
            with self.subTest(harness=name, prompt=prompt):
                harness = self.harness(name, session_id=f"trivial-{name}")
                turn, edit = harness.run(
                    [("turn", {"prompt": prompt}), ("tool_call", {"tool": "edit"})]
                )
                self.assertEqual(turn.returncode, 0)
                self.assertNotIn(gate.CUE, turn.stdout)
                self.assertEqual(turn.state, gate.TRIVIAL)
                self.assertEqual(edit.stdout, "{}" if name == "pi" else "")
                self.assertEqual(edit.state, gate.TRIVIAL)

    def test_harness_clears_ambient_headless_bypass_vars(self) -> None:
        from unittest import mock

        with mock.patch.dict(
            os.environ, {"WD_RUN_ID": "worker-dispatch-run", "INTAKE_GATE_BYPASS": "1"}
        ):
            harness = self.harness("claude", session_id="bypass")
        self.assertNotIn("WD_RUN_ID", harness.env)
        self.assertNotIn("INTAKE_GATE_BYPASS", harness.env)
        harness.run([("turn", {"prompt": SUBSTANTIVE})])
        self.assertEqual(harness.state, gate.INTAKE)

    def test_live_subprocess_cli_roundtrip(self) -> None:
        harness = self.harness("claude", session_id="subproc-smoke")
        p1 = harness.raw_subprocess("claude-prompt", json.dumps({"session_id": "subproc-smoke", "prompt": SUBSTANTIVE}))
        self.assertEqual(p1.returncode, 0)
        self.assertIn(gate.CUE, p1.stdout)
        p2 = harness.raw_subprocess("claude-pre-tool", json.dumps({"session_id": "subproc-smoke", "tool_name": "Edit", "tool_input": {}}))
        self.assertEqual(p2.returncode, 0)
        self.assertIn("deny", p2.stdout)

    @staticmethod
    def deny_reason(name: str, stdout: str) -> str:
        """Assert the harness-shaped deny in `stdout` and return its reason."""
        assert stdout.strip(), f"{name} emitted no deny"
        payload = json.loads(stdout)
        if name == "agy":
            assert payload["decision"] == "deny", payload
            return payload["reason"]
        if name == "claude":
            out = payload["hookSpecificOutput"]
            assert out["hookEventName"] == "PreToolUse", out
            assert out["permissionDecision"] == "deny", out
            return out["permissionDecisionReason"]
        assert payload["block"] is True, payload
        return payload["reason"]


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
    """guard/hook.mjs: dangerous commands denied, safe/background allowed, fail-open CLI."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="hook-replay-")
        self.addCleanup(self.tmp.cleanup)
        home = Path(self.tmp.name) / "home"
        home.mkdir()
        self.env = isolated_env(home, GUARD_LOG=Path(self.tmp.name) / "guard.jsonl")
        self.cwd = Path(self.tmp.name)

    def decide_many(self, cases: list[tuple[str, dict]]) -> dict[str, str]:
        proc = run_process(
            [
                shutil.which("node"),
                "--input-type=module",
                "-e",
                GUARD_BATCH_JS,
                GUARD_HOOK.as_uri(),
            ],
            json.dumps(cases),
            self.env,
            self.cwd,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def run_cli(self, stdin_text: str) -> subprocess.CompletedProcess:
        return run_process(
            [shutil.which("node"), str(GUARD_HOOK)], stdin_text, self.env, self.cwd
        )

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
                    self.assertEqual(out["hookEventName"], "PreToolUse")
                    self.assertEqual(out["permissionDecision"], "deny")
                    self.assertTrue(out["permissionDecisionReason"])
                else:
                    self.assertEqual(payload["decision"], "deny")
                    self.assertTrue(payload["reason"])
                self.assertNotIn('"allow"', stdout)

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
                self.assertEqual(stdout, "", f"{name} must emit no opinion, not {{}} or allow")

    def test_cli_denies_and_allows_with_the_exact_stdout_contract(self) -> None:
        safe = self.run_cli(json.dumps(claude_shell("git status")))
        self.assertEqual((safe.returncode, safe.stdout), (0, ""))

        denied = self.run_cli(json.dumps(agy_shell("sleep 60")))
        self.assertEqual(denied.returncode, 0)
        payload = json.loads(denied.stdout)
        self.assertEqual(payload["decision"], "deny")
        self.assertIn("waits in the foreground", payload["reason"])

    def test_cli_fails_open_on_malformed_json(self) -> None:
        proc = self.run_cli("not json")
        self.assertEqual((proc.returncode, proc.stdout), (0, ""))


class PlainGuardHookTest(unittest.TestCase):
    """plain-guard Stop hook: unexplained jargon/IDs continue once, clean prose passes."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="hook-replay-")
        self.addCleanup(self.tmp.cleanup)
        self.transcript = Path(self.tmp.name) / "transcript.jsonl"
        self.home = Path(self.tmp.name) / "home"
        self.home.mkdir()
        self.env = isolated_env(self.home)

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

    def test_catches_unexplained_jargon_and_raw_internal_ids(self) -> None:
        reply = (
            "We closed CATCH-037 and FND-1648 after an LQA pass; "
            "run 20261124T094518Z-536e01 is green."
        )
        out = self.run_hook(reply)
        self.assertEqual(out.get("decision"), "continue")
        self.assertIn("LQA", out.get("reason", ""))
        self.assertIn("raw run ID", out.get("reason", ""))

    def test_clean_plain_english_reply_passes(self) -> None:
        reply = (
            "The translation review is done. The automated rule check found no issues, "
            "and the reading test showed a clear improvement."
        )
        self.assertEqual(self.run_hook(reply), {})

    def test_continuation_active_skips_the_retry_to_prevent_loops(self) -> None:
        reply = "An unexplained LQA finding is still here."
        self.assertEqual(self.run_hook(reply, continuation_active=True), {})

    def test_code_fenced_ids_and_jargon_are_ignored(self) -> None:
        reply = (
            "Everything is in plain English now.\n\n"
            "```text\n"
            "LQA\n"
            "20261124T094518Z-536e01\n"
            "CATCH-037\n"
            "FND-1648\n"
            "```\n"
        )
        self.assertEqual(self.run_hook(reply), {})


class SessionStartHookTest(unittest.TestCase):
    """session-start manifest is valid and its command echoes the reinforcement cleanly."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="hook-replay-")
        self.addCleanup(self.tmp.cleanup)

    def test_manifest_structure_and_command_output_in_a_non_git_cwd(self) -> None:
        manifest = load_session_start_manifest()
        self.assertTrue(manifest.get("description"))
        entries = manifest.get("hooks", {}).get("SessionStart")
        self.assertIsInstance(entries, list)
        self.assertTrue(entries)

        commands = session_start_commands(manifest)
        self.assertEqual(len(commands), 1)
        self.assertIn("Principles active:", commands[0])

        harness = HookReplayHarness("claude", self.tmp.name, session_id="session-start")
        self.assertFalse((harness.root / ".git").exists())
        result = harness.step("session_start", {})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Principles active: at any phase transition", result.stdout)
        self.assertIsNone(result.state)


class UnifiedPolicyEngineNegativeControlTest(unittest.TestCase):
    """Negative-control replay tests for runtime/policy_engine.py (Issues #3 & #7 Layer 0)."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="policy-replay-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cfg_path = self.root / "policy.json"
        self.state_dir = self.root / "state"
        self.log_path = self.root / "events.jsonl"
        self.home = self.root / "home"
        self.home.mkdir()
        self.env = isolated_env(
            self.home,
            SKILLS_POLICY_CONFIG=self.cfg_path,
            SKILLS_POLICY_STATE_DIR=self.state_dir,
            SKILLS_POLICY_LOG=self.log_path,
            SKILLS_WD_AVAILABLE="1",
        )
        self._set_config(mode="enforce")

    def _set_config(self, **overrides) -> None:
        cfg = json.loads((ROOT / "templates" / "policy.json").read_text(encoding="utf-8"))
        cfg.update(overrides)
        self.cfg_path.write_text(json.dumps(cfg), encoding="utf-8")

    def _call(self, adapter: str, payload: dict) -> str:
        old_env = os.environ.copy()
        out_buf, err_buf = io.StringIO(), io.StringIO()
        try:
            os.environ.clear()
            os.environ.update(self.env)
            with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                old_stdin = sys.stdin
                try:
                    sys.stdin = io.StringIO(json.dumps(payload))
                    rc = int(policy_engine.main([adapter]) or 0)
                finally:
                    sys.stdin = old_stdin
            self.assertEqual(rc, 0, err_buf.getvalue())
            return out_buf.getvalue()
        finally:
            os.environ.clear()
            os.environ.update(old_env)

    def test_negative_control_no_verify_and_guard_edit_fail_middleware(self) -> None:
        for adapter, payload in (
            ("claude-pre-tool", {
                "session_id": "nc1", "cwd": str(self.root), "tool_name": "Bash",
                "tool_input": {"command": "git commit --no-verify -m bypass"},
            }),
            ("agy-pre-tool", {
                "conversationId": "nc2", "cwd": str(self.root),
                "toolCall": {"name": "run_command", "args": {"CommandLine": "git commit -n -m bypass"}},
            }),
            ("pi-tool", {
                "session_id": "nc3", "cwd": str(self.root), "tool_name": "bash",
                "tool_input": {"command": "git push --no-verify origin main"},
            }),
            ("claude-pre-tool", {
                "session_id": "nc4", "cwd": str(self.root), "tool_name": "Edit",
                "tool_input": {"file_path": ".githooks/pre-commit"},
            }),
            ("agy-pre-tool", {
                "conversationId": "nc5", "cwd": str(self.root),
                "toolCall": {"name": "write_file", "args": {"TargetFile": ".maintain-ratchet.json"}},
            }),
            ("pi-tool", {
                "session_id": "nc6", "cwd": str(self.root), "tool_name": "edit",
                "tool_input": {"path": "tools/maintain/guard_diff.py"},
            }),
        ):
            with self.subTest(adapter=adapter, payload=payload):
                out = self._call(adapter, payload)
                self.assertTrue(out.strip(), f"must deny {adapter}")
                self.assertIn("Fix:", out)
                if adapter.startswith("claude-"):
                    self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
                elif adapter.startswith("agy-"):
                    self.assertEqual(json.loads(out)["decision"], "deny")
                else:
                    self.assertIs(json.loads(out)["block"], True)

    def test_negative_control_question_scope_verb_and_invoke_subagent_quota(self) -> None:
        out_turn = self._call("claude-prompt", {
            "session_id": "nc-q", "prompt": "Can you refactor auth and migrate the database?",
        })
        self.assertIn("`frame`", out_turn)
        out_edit = self._call("claude-pre-tool", {
            "session_id": "nc-q", "cwd": str(self.root), "tool_name": "Edit", "tool_input": {"file_path": "src/auth.py"},
        })
        self.assertEqual(json.loads(out_edit)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertIn("Fix:", out_edit)

        out_sub = self._call("agy-pre-tool", {
            "conversationId": "nc-sub", "cwd": str(self.root),
            "toolCall": {"name": "invoke_subagent", "args": {"Task": "Review repo code. Cap: 5 calls."}},
        })
        parsed = json.loads(out_sub)
        self.assertEqual(parsed["decision"], "deny")
        self.assertIn("worker-dispatch", parsed["reason"])
        self.assertIn("Fix:", parsed["reason"])


if __name__ == "__main__":
    unittest.main()
