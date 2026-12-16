#!/usr/bin/env python3
"""Tests for tools/handoff/handoff.py (skills-handoff). Stdlib unittest only.

Run: python3 tools/handoff/test_handoff.py -v
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "handoff.py")
BANNED_CUE = "/" + "compact"  # rejected manual cue; spelled split so repo greps stay at zero
sys.path.insert(0, HERE)
import handoff


def read_text(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class MockService:
    """ConversationService stand-in recording every request."""

    def __init__(self, old_tags=None, fail_create=False):
        self.requests: list[dict] = []
        self.old_tags = list(old_tags or [])
        self.fail_create = fail_create
        svc = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"{}")
                method = self.path.rsplit("/", 1)[-1]
                svc.requests.append({"path": self.path, "method": method,
                                     "headers": dict(self.headers.items()), "body": body})
                if method == "CreateConversation":
                    if svc.fail_create:
                        self._send(500, {"error": "boom"})
                    else:
                        self._send(200, {"conversation": {"id": getattr(svc, "child_id", "child-123")}})
                elif method == "GetConversation":
                    self._send(200, {"conversation": {"id": body.get("conversationId"),
                                                      "annotations": {"tags": svc.old_tags}}})
                elif method == "UpdateConversation":
                    self._send(200, {})
                else:
                    self._send(404, {})

            def _send(self, code, obj):
                data = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *a):
                return

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def address(self) -> str:
        return f"127.0.0.1:{self.server.server_address[1]}"

    def by_method(self, name):
        return [r for r in self.requests if r["method"] == name]

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class HandoffTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="handoff-test-")
        self.home = os.path.join(self.tmp, "home")
        self.state = os.path.join(self.tmp, "state")
        self.repo = os.path.join(self.tmp, "proj")
        os.makedirs(self.home)
        os.makedirs(self.repo)
        subprocess.run(["git", "init", "-q", self.repo], check=True)
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("ANTIGRAVITY_", "SKILLS_", "XDG_", "CLAUDE"))}
        self.env.update({
            "HOME": self.home,
            "SKILLS_HANDOFF_DIR": self.state,
            "SKILLS_POLICY_CONFIG": os.path.join(self.tmp, "no-policy.json"),
        })
        self.mock: MockService | None = None

    def tearDown(self):
        if self.mock:
            self.mock.close()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def start_mock(self, **kw) -> MockService:
        self.mock = MockService(**kw)
        self.env.update({
            "ANTIGRAVITY_LS_ADDRESS": self.mock.address,
            "ANTIGRAVITY_CSRF_TOKEN": "secret-token",
            "ANTIGRAVITY_PROJECT_ID": "proj-9",
        })
        return self.mock

    def run_cli(self, *args, input_text=None):
        return subprocess.run([sys.executable, SCRIPT, *args], cwd=self.repo, env=self.env,
                              capture_output=True, text=True, input=input_text)

    def create(self, *extra):
        return self.run_cli("create", "--cwd", self.repo, "--title", "Fix parser",
                            "--state", "parser half done", "--actions", "- finish tokenizer",
                            "--traps", "flaky test_x", "--startup-check", "run make test", *extra)

    def all_files(self):
        out = []
        for base in (self.state, os.path.join(self.repo, ".agent")):
            for dp, _, fns in os.walk(base):
                out += [os.path.join(dp, f) for f in fns]
        return sorted(out)

    def key(self):
        return handoff.repo_key(os.path.realpath(self.repo))

    def meta(self, path):
        return handoff.parse(read_text(path))[0]


class TestFileMode(HandoffTestBase):
    def test_cold_artifact_locator_and_resume_recheck(self):
        artifact = os.path.join(self.repo, "task.json")
        args = ("create", "--no-spawn", "--from-json", "-")
        body = json.dumps({"artifacts": [{"path": "task.json", "status": "ready"}]})
        self.assertNotEqual(self.run_cli(*args, input_text=body).returncode, 0)
        write_text(artifact, '{"status":"closed"}')
        self.assertNotEqual(self.run_cli(*args, input_text=body).returncode, 0)
        self.assertEqual(self.all_files(), [])
        write_text(artifact, '{"status":"ready"}')
        made = self.run_cli(*args, input_text=body)
        self.assertEqual(made.returncode, 0, made.stderr)
        active = made.stdout.splitlines()[0]
        sub = os.path.join(self.repo, "nested")
        os.mkdir(sub)
        write_text(os.path.join(sub, "task.json"), '{"status":"ready"}')
        os.unlink(artifact)
        for mode in (("--peek",), ()):
            failed = self.run_cli("pickup", "--cwd", sub, *mode)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("task.json", failed.stderr)
            self.assertEqual(self.all_files(), [active])
        write_text(artifact, '{"status":"closed"}')
        self.assertIn("artifact changed", self.run_cli("pickup", "--cwd", sub).stderr)
        self.assertEqual(self.meta(active)["status"], "unclaimed")
        write_text(artifact, '{"status":"ready"}')
        claimed = self.run_cli("pickup", "--cwd", sub, "--json")
        self.assertTrue(json.loads(claimed.stdout)["claimed"], claimed.stderr)

    def test_missing_links_stop_before_publish_or_spawn(self):
        mock = self.start_mock()
        for argv in (("--artifact", "missing"), ("--state", "[proof](missing)"),
                     ("--artifact", self.repo), ("--artifact", "../unresolved")):
            with self.subTest(argv=argv):
                failed = self.create(*argv)
                self.assertNotEqual(failed.returncode, 0)
                self.assertIn("artifact", failed.stderr)
                self.assertEqual(self.all_files(), [])
                self.assertEqual(mock.requests, [])
        write_text(os.path.join(self.repo, "proof.md"), "verified")
        created = self.create("--local", "--no-spawn", "--state", "[proof](proof.md)")
        self.assertEqual(created.returncode, 0, created.stderr)
        os.unlink(os.path.join(self.repo, "proof.md"))
        self.assertNotEqual(self.run_cli("pickup").returncode, 0)

    def test_local_reference_link_is_pinned_and_rechecked(self):
        state = '[Proof][evidence]\n\n[evidence]: <proof note.md#result> "review proof"'
        artifact = os.path.join(self.repo, "proof note.md")
        failed = self.create("--no-spawn", "--state", state)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("proof note.md", failed.stderr)
        self.assertEqual(self.all_files(), [])

        write_text(artifact, "verified")
        created = self.create("--no-spawn", "--state", state)
        self.assertEqual(created.returncode, 0, created.stderr)
        active = created.stdout.splitlines()[0]
        self.assertEqual(set(json.loads(self.meta(active)["artifacts"])), {"proof note.md"})
        os.unlink(artifact)
        failed = self.run_cli("pickup", "--json")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("proof note.md", failed.stderr)
        self.assertEqual(self.meta(active)["status"], "unclaimed")
        write_text(artifact, "verified")
        claimed = self.run_cli("pickup", "--json")
        self.assertTrue(json.loads(claimed.stdout)["claimed"], claimed.stderr)

    def test_unsupported_reference_destination_fails_closed(self):
        failed = self.create("--no-spawn", "--state", "[Proof][e]\n\n[e]:\n    proof.md")
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("artifact", failed.stderr)
        self.assertEqual(self.all_files(), [])

    def test_no_spawn_writes_xdg_checkpoint_and_keeps_git_clean(self):
        r = self.create("--no-spawn")
        self.assertEqual(r.returncode, 0, r.stderr)
        path = os.path.join(self.state, f"{self.key()}.md")
        self.assertTrue(os.path.isfile(path))
        text = read_text(path)
        meta = self.meta(path)
        self.assertEqual(meta["status"], "unclaimed")
        self.assertEqual(meta["schema_version"], 1)
        self.assertEqual(meta["depth"], 1)
        self.assertEqual(meta["max_depth"], 3)
        self.assertEqual(meta["title"], "Fix parser")
        self.assertEqual(meta["repo_root"], os.path.realpath(self.repo))
        self.assertRegex(meta["handoff_id"], r"^\d{8}T\d{6}Z-[0-9a-f]{8}$")
        for heading in ("## State", "## Action List", "## Traps & Contingencies", "## Receiver Startup Check"):
            self.assertIn(heading, text)
        self.assertIn("parser half done", text)
        git = subprocess.run(["git", "-C", self.repo, "status", "--porcelain"], capture_output=True, text=True)
        self.assertEqual(git.stdout, "")

    def test_xdg_state_home_default(self):
        del self.env["SKILLS_HANDOFF_DIR"]
        self.env["XDG_STATE_HOME"] = os.path.join(self.tmp, "xdg")
        r = self.create("--no-spawn")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "xdg", "skills", "handoffs", f"{self.key()}.md")))

    def test_local_no_spawn(self):
        r = self.create("--local", "--no-spawn")
        self.assertEqual(r.returncode, 0, r.stderr)
        path = os.path.join(self.repo, ".agent", "handoff", "latest.md")
        self.assertTrue(os.path.isfile(path))
        self.assertEqual(self.meta(path)["status"], "unclaimed")
        self.assertFalse(os.path.exists(os.path.join(self.state, f"{self.key()}.md")))

    def test_from_json_stdin_and_roundtrip_special_title(self):
        payload = {"title": 'Ship "v2": part 1', "state": "s", "actions": "a", "traps": "t", "startup_check": "c"}
        r = self.run_cli("create", "--cwd", self.repo, "--no-spawn", "--from-json", "-", "--json",
                         input_text=json.dumps(payload))
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(self.meta(out["checkpoint_path"])["title"], 'Ship "v2": part 1')

    def test_repo_key_shape(self):
        k = handoff.repo_key("/x/My Repo!")
        self.assertRegex(k, r"^my-repo--[0-9a-f]{12}$")
        self.assertRegex(handoff.repo_key("/"), r"^dir-[0-9a-f]{12}$")

    def test_policy_defaults(self):
        with open(self.env["SKILLS_POLICY_CONFIG"], "w") as fh:
            json.dump({"handoff": {"max_depth": 1, "default_model": "flash"}}, fh)
        r = self.create("--no-spawn", "--depth", "2")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Fix:", r.stderr)


class TestDryRun(HandoffTestBase):
    def test_dry_run_spawn_writes_and_calls_nothing(self):
        mock = self.start_mock()
        self.env["ANTIGRAVITY_CONVERSATION_ID"] = "old-1"
        r = self.create("--dry-run", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        plan = json.loads(r.stdout)
        self.assertEqual(self.all_files(), [])
        self.assertEqual(mock.requests, [])
        self.assertEqual(plan["mode"], "spawn")
        req = plan["request"]
        self.assertTrue(req["url"].endswith("/product.v1.ConversationService/CreateConversation"))
        self.assertEqual(req["headers"]["x-antigravity-csrf-token"], "<redacted>")
        self.assertNotIn("secret-token", r.stdout)
        self.assertEqual(req["payload"]["model"], "pro")
        self.assertIn(plan["checkpoint_path"], req["payload"]["prompt"][0]["text"])

    def test_dry_run_file_mode(self):
        r = self.create("--dry-run", "--no-spawn")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("dry run", r.stdout)
        self.assertEqual(self.all_files(), [])


class TestSpawn(HandoffTestBase):
    def test_native_spawn(self):
        mock = self.start_mock(old_tags=["keep-me", "handoff"])
        self.env["ANTIGRAVITY_CONVERSATION_ID"] = "old-1"
        r = self.create("--json", "--tag", "extra", "--tag", "handoff")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["conversation_uri"], "conversation://child-123")
        self.assertEqual(out["warnings"], [])

        create = mock.by_method("CreateConversation")
        self.assertEqual(len(create), 1)
        hdrs = {k.lower(): v for k, v in create[0]["headers"].items()}
        self.assertEqual(hdrs["connect-protocol-version"], "1")
        self.assertEqual(hdrs["x-antigravity-csrf-token"], "secret-token")
        self.assertEqual(hdrs["content-type"], "application/json")
        body = create[0]["body"]
        self.assertEqual(body["projectId"], "proj-9")
        self.assertEqual(body["model"], "pro")
        self.assertEqual(body["title"], "Fix parser")
        self.assertEqual(body["tags"], ["handoff", "handoff-depth:1", "extra"])
        prompt = body["prompt"][0]["text"]
        path = out["checkpoint_path"]
        self.assertIn(path, prompt)
        self.assertIn("Receiver Startup Check", prompt)
        self.assertIn("Handoff depth: 1/3", prompt)
        self.assertNotIn(BANNED_CUE, prompt)

        self.assertEqual(os.path.dirname(path), os.path.join(self.state, "archive"))
        meta = self.meta(path)
        self.assertEqual(meta["status"], "spawned")
        self.assertEqual(meta["child_conversation_id"], "child-123")
        self.assertEqual(meta["parent_conversation_id"], "old-1")
        self.assertFalse(os.path.exists(os.path.join(self.state, f"{self.key()}.md")))

        get = mock.by_method("GetConversation")
        self.assertEqual(get[0]["body"], {"conversationId": "old-1"})
        upd = mock.by_method("UpdateConversation")
        self.assertEqual(len(upd), 1)
        self.assertEqual(upd[0]["body"]["annotations"]["tags"], ["keep-me", "handoff", "handed-off"])
        self.assertNotIn("archived", upd[0]["body"])

        # SessionStart in the new conversation must not re-inject the spawned checkpoint.
        p = self.run_cli("pickup", "--cwd", self.repo)
        self.assertEqual((p.returncode, p.stdout), (0, ""))
        self.assertEqual(self.meta(path)["status"], "spawned")

    def test_archive_old(self):
        mock = self.start_mock()
        self.env["ANTIGRAVITY_CONVERSATION_ID"] = "old-1"
        r = self.create("--archive-old")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.startswith("conversation://child-123"))
        upd = mock.by_method("UpdateConversation")
        self.assertIs(upd[0]["body"]["annotations"]["archived"], True)
        self.assertNotIn("archived", upd[0]["body"])
        self.assertEqual(upd[0]["body"]["annotations"]["tags"], ["handed-off"])

    def test_no_spawn_flag_skips_http(self):
        mock = self.start_mock()
        r = self.create("--no-spawn")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(mock.requests, [])
        self.assertTrue(os.path.isfile(os.path.join(self.state, f"{self.key()}.md")))

    def test_create_failure_cleans_up_on_definite_rejection_and_keeps_on_uncertain(self):
        self.start_mock(fail_create=True)
        r = self.create()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Fix:", r.stderr)
        self.assertEqual(self.all_files(), [])

        # Missing conversation.id after 200 OK is an uncertain outcome: keep checkpoint intact.
        self.mock.child_id = ""
        self.mock.fail_create = False
        r2 = self.create()
        self.assertNotEqual(r2.returncode, 0)
        self.assertIn("Kept checkpoint at", r2.stderr)
        self.assertEqual(len(os.listdir(os.path.join(self.state, "archive"))), 1)


class TestDepthGuard(HandoffTestBase):
    def test_explicit_depths(self):
        for d in (1, 2, 3):
            r = self.create("--no-spawn", "--depth", str(d))
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(self.meta(os.path.join(self.state, f"{self.key()}.md"))["depth"], d)
        shutil.rmtree(self.state)
        mock = self.start_mock()
        r = self.create("--depth", "4")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Fix:", r.stderr)
        self.assertIn("depth 4 > max_depth 3", r.stderr)
        self.assertEqual(self.all_files(), [])
        self.assertEqual(mock.requests, [])
        r = self.create("--depth", "4", "--dry-run")
        self.assertEqual(r.returncode, 2)

    def test_env_depth(self):
        self.env["SKILLS_HANDOFF_DEPTH"] = "3"
        r = self.create("--no-spawn")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(self.all_files(), [])
        r = self.create("--no-spawn", "--max-depth", "5")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.meta(os.path.join(self.state, f"{self.key()}.md"))["depth"], 4)

    def test_infers_depth_from_archive(self):
        self.start_mock()
        self.env["ANTIGRAVITY_CONVERSATION_ID"] = "conv-a"
        r = self.create("--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["depth"], 1)
        # The successor (child-123) hands off again: depth 2, then pretend chain at 3.
        self.env["ANTIGRAVITY_CONVERSATION_ID"] = "child-123"
        r = self.create("--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["depth"], 2)
        status = json.loads(self.run_cli("status", "--cwd", self.repo, "--json").stdout)
        self.assertEqual(status["current_depth"], 2)
        archived = [os.path.join(self.state, "archive", f) for f in os.listdir(os.path.join(self.state, "archive"))]
        for p in archived:
            if self.meta(p)["depth"] == 2:
                handoff_text = read_text(p).replace("depth: 2", "depth: 3")
                write_text(p, handoff_text)
        before = sorted(os.listdir(os.path.join(self.state, "archive")))
        n_req = len(self.mock.requests)
        r = self.create()
        self.assertEqual(r.returncode, 2)
        self.assertIn("Fix:", r.stderr)
        self.assertEqual(sorted(os.listdir(os.path.join(self.state, "archive"))), before)
        self.assertEqual(len(self.mock.requests), n_req)

    def test_file_mode_chain_tracks_depth_across_pickups(self):
        for expected in (1, 2, 3):
            r = self.create("--no-spawn", "--json")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout)["depth"], expected)
            p = self.run_cli("pickup", "--cwd", self.repo)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn(f"depth {expected}/3", p.stdout)
        blocked = self.create("--no-spawn")
        self.assertEqual(blocked.returncode, 2)
        self.assertIn("depth 4 > max_depth 3", blocked.stderr)
        # Explicit --depth 1 resets the chain cleanly.
        reset = self.create("--no-spawn", "--depth", "1", "--json")
        self.assertEqual(reset.returncode, 0, reset.stderr)
        self.assertEqual(json.loads(reset.stdout)["depth"], 1)


class TestPickup(HandoffTestBase):
    def test_pickup_claims_once(self):
        self.assertEqual(self.create("--no-spawn").returncode, 0)
        active = os.path.join(self.state, f"{self.key()}.md")

        peek = self.run_cli("pickup", "--cwd", self.repo, "--peek")
        self.assertEqual(peek.returncode, 0, peek.stderr)
        self.assertIn("Unclaimed handoff", peek.stdout)
        self.assertTrue(os.path.isfile(active))
        self.assertEqual(self.meta(active)["status"], "unclaimed")

        r = self.run_cli("pickup", "--cwd", self.repo)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('[skills-handoff] Unclaimed handoff (depth 1/3): "Fix parser"', r.stdout)
        self.assertIn("Receiver Startup Check", r.stdout)
        self.assertNotIn(BANNED_CUE, r.stdout)
        self.assertFalse(os.path.exists(active))
        archived = os.listdir(os.path.join(self.state, "archive"))
        self.assertEqual(len(archived), 1)
        self.assertTrue(archived[0].endswith(f"-{self.key()}.md"))
        meta = self.meta(os.path.join(self.state, "archive", archived[0]))
        self.assertEqual(meta["status"], "claimed")
        self.assertRegex(meta["claimed_at"], r"^\d{4}-\d\d-\d\dT")
        self.assertIn(archived[0], r.stdout)

        again = self.run_cli("pickup", "--cwd", self.repo)
        self.assertEqual((again.returncode, again.stdout, again.stderr), (0, "", ""))
        j = self.run_cli("pickup", "--cwd", self.repo, "--json")
        self.assertEqual(j.stdout.strip(), "{}")

    def test_local_wins_and_json(self):
        self.assertEqual(self.create("--no-spawn", "--local").returncode, 0)
        r = self.run_cli("pickup", "--cwd", self.repo, "--json")
        out = json.loads(r.stdout)
        self.assertTrue(out["claimed"])
        self.assertEqual(out["status"], "claimed")
        self.assertFalse(os.path.exists(os.path.join(self.repo, ".agent", "handoff", "latest.md")))

    def test_concurrent_pickup_single_winner(self):
        self.assertEqual(self.create("--no-spawn").returncode, 0)
        procs = [subprocess.Popen([sys.executable, SCRIPT, "pickup", "--cwd", self.repo], env=self.env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                 for _ in range(6)]
        results = [p.communicate() + (p.returncode,) for p in procs]
        self.assertTrue(all(rc == 0 for _, _, rc in results), results)
        winners = [out for out, _, _ in results if "Unclaimed handoff" in out]
        self.assertEqual(len(winners), 1, results)
        self.assertEqual(len(os.listdir(os.path.join(self.state, "archive"))), 1)

    def test_claim_rollback_on_archive_write_error(self):
        self.assertEqual(self.create("--no-spawn").returncode, 0)
        src = os.path.join(self.state, f"{self.key()}.md")
        real_write = handoff.atomic_write

        def boom(*_args, **_kwargs):
            raise OSError("disk full")

        handoff.atomic_write = boom
        try:
            with self.assertRaises(OSError):
                handoff.claim_unclaimed(src, self.key())
        finally:
            handoff.atomic_write = real_write
        self.assertTrue(os.path.isfile(src))
        self.assertEqual([n for n in os.listdir(self.state) if ".claiming-" in n], [])

    def test_unique_archive_path_never_overwrites_existing(self):
        self.assertEqual(self.create("--no-spawn").returncode, 0)
        src = os.path.join(self.state, f"{self.key()}.md")
        meta = self.meta(src)
        existing = handoff.archive_path(meta["handoff_id"], self.key())
        os.makedirs(os.path.dirname(existing), exist_ok=True)
        write_text(existing, "sentinel-archive")
        res = handoff.claim_unclaimed(src, self.key())
        self.assertIsNotNone(res)
        dst, claimed_meta = res
        self.assertNotEqual(dst, existing)
        self.assertEqual(claimed_meta["status"], "claimed")
        self.assertEqual(read_text(existing), "sentinel-archive")

    def test_status(self):
        self.assertEqual(self.create("--no-spawn").returncode, 0)
        s = json.loads(self.run_cli("status", "--cwd", self.repo, "--json").stdout)
        self.assertEqual(s["repo_key"], self.key())
        self.assertTrue(s["unclaimed_path"].endswith(f"{self.key()}.md"))
        self.assertIsNone(s["latest_archived"])
        self.assertFalse(s["antigravity_available"])
        self.run_cli("pickup", "--cwd", self.repo)
        s = json.loads(self.run_cli("status", "--cwd", self.repo, "--json").stdout)
        self.assertIsNone(s["unclaimed_path"])
        self.assertIsNotNone(s["latest_archived"])

    def test_help_runs(self):
        r = self.run_cli("--help")
        self.assertEqual(r.returncode, 0)
        self.assertNotIn(BANNED_CUE, r.stdout)


class TestHygiene(unittest.TestCase):
    def test_no_excuse_words_or_compact(self):
        text = read_text(SCRIPT)
        self.assertEqual(re.findall(r"\b(fallback|temporary|hack|workaround)\b", text, re.I), [])
        self.assertNotIn(BANNED_CUE, text)
        self.assertTrue(os.access(SCRIPT, os.X_OK))

    def test_stdlib_only(self):
        text = read_text(SCRIPT)
        mods = set(re.findall(r"^(?:import|from)\s+([A-Za-z_][\w]*)", text, re.M))
        stdlib = sys.stdlib_module_names
        self.assertEqual(sorted(m for m in mods if m not in stdlib and m != "__future__"), [])


if __name__ == "__main__":
    unittest.main()
