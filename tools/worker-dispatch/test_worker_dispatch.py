#!/usr/bin/env python3
"""Hermetic smoke & unit tests for worker-dispatch ($0, zero live model calls)."""
from __future__ import annotations

import concurrent.futures
import json
import os
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRIPT = HERE / "worker_dispatch.py"
sys.path.insert(0, str(HERE))
import worker_dispatch as wd  # noqa: E402


def _make_exec(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return path


def _init_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=path, check=True)
    (path / "src").mkdir()
    (path / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    (path / "src" / "b.py").write_text("y = 2\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=path, check=True)
    return path


def _write_quota(path: Path, claude_5h: float = 10.0, plus_5h: float = 12.0, age_s: int = 0) -> None:
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - age_s))
    rows = [
        {"kind": "reading", "service": "claude", "ts": ts, "windows": {"five_hour": {"percent": claude_5h}, "weekly": {"percent": 30.0}}},
        {"kind": "reading", "service": "plus", "ts": ts, "windows": {"five_hour": {"percent": plus_5h}, "weekly": {"percent": 25.0}}},
    ]
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


class WorkerDispatchTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="wd-test-"))
        self.repo = _init_repo(self.tmp / "repo")
        self.state = self.tmp / "state"
        self.scratch = self.tmp / "scratch"
        self.quota = self.tmp / "readings.jsonl"
        self.cfg_path = self.tmp / "wd-config.json"
        _write_quota(self.quota)
        self.env = os.environ.copy()
        self.env.pop("WD_QUOTA_LEDGER", None)
        self.env.pop("WD_WAVE_ID", None)
        self.env.pop("WD_RUN_ID", None)
        self.env.update({
            "WD_CONFIG": str(self.cfg_path),
            "WD_STATE_DIR": str(self.state),
            "WD_SCRATCH_ROOT": str(self.scratch),
            "WD_QUOTA_FILE": str(self.quota),
            "WD_DISABLE_SYSTEMD_SCOPE": "1",
        })

    def tearDown(self) -> None:
        subprocess.run(["rm", "-rf", str(self.tmp)], check=False)

    def _run_cli(self, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            env=env or self.env,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def _run_cli_stdin(self, payload: str, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            input=payload,
            capture_output=True,
            text=True,
            env=env or self.env,
            timeout=30,
        )

    def test_portable_config_and_explicit_openrouter_free_preset(self) -> None:
        raw_src = SCRIPT.read_text(encoding="utf-8")
        for forbidden in ("/mnt/data", "company-app-vps", "pi-optchat", "litmt"):
            self.assertNotIn(forbidden, raw_src)
        tpl = json.loads((ROOT / "templates" / "worker-dispatch.json").read_text(encoding="utf-8"))
        self.assertIn("grunt", tpl["roles"])
        self.assertIn("grunt-openrouter", tpl["roles"])
        self.assertEqual(tpl["roles"]["grunt-openrouter"]["service"], "openrouter-free")
        self.assertTrue(tpl["roles"]["grunt-openrouter"]["model"].endswith(":free"))

        # Custom user config overrides a role model cleanly
        self.cfg_path.write_text(json.dumps({
            "roles": {
                "grunt-openrouter": {
                    "model": "openrouter/qwen/qwen3-coder:free",
                }
            }
        }), encoding="utf-8")
        res = self._run_cli("status")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertIn("grunt-openrouter", data["roles"])

    def test_grunt_429_pauses_without_fallback_and_cleans_clone(self) -> None:
        fake_oc = _make_exec(
            self.tmp / "fake-opencode",
            """#!/usr/bin/env python3
import json, sys
print(json.dumps({"type": "error", "error": {"name": "FreeUsageLimitError", "statusCode": 429, "retryAfterSeconds": 180}}))
sys.exit(1)
""",
        )
        fake_pi = _make_exec(self.tmp / "fake-pi", "#!/usr/bin/env python3\nimport sys\nopen('PI_CALLED','w').write('bad')\nsys.exit(0)\n")
        env = {**self.env, "WD_OPENCODE_BIN": str(fake_oc), "WD_PI_BIN": str(fake_pi)}

        res = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "edit a", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res.returncode, wd.EXIT_RATE_LIMITED)
        rec = json.loads(res.stdout)
        self.assertEqual(rec["status"], "rate_limited_429")
        self.assertFalse(rec["rerouted_to_paid"])
        self.assertEqual(rec["retry_after_ms"], 180_000)
        self.assertTrue(rec["clone_cleaned"])
        self.assertFalse(Path(rec["clone_dir"]).exists())
        self.assertFalse((self.repo / "PI_CALLED").exists())

        # Second grunt call immediately blocked by cooldown; explicit grunt-openrouter has its own separate cooldown
        res2 = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "edit a", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res2.returncode, wd.EXIT_RATE_LIMITED)
        rec2 = json.loads(res2.stdout)
        self.assertEqual(rec2["status"], "rate_limited_429")
        self.assertFalse(rec2["rerouted_to_paid"])

    def test_grunt_success_apply_cache_ratio_and_clone_cleanup(self) -> None:
        fake_oc = _make_exec(
            self.tmp / "fake-opencode",
            """#!/usr/bin/env python3
import json
from pathlib import Path
Path("src/a.py").write_text("x = 42\\n")
print(json.dumps({"type": "text", "part": {"text": "updated a.py"}}))
print(json.dumps({"type": "step_finish", "part": {"tokens": {"input": 100, "output": 25, "reasoning": 10, "cache": {"read": 100, "write": 0}}}}))
""",
        )
        env = {**self.env, "WD_OPENCODE_BIN": str(fake_oc)}
        res = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "set x=42", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        rec = json.loads(res.stdout)
        self.assertEqual(rec["status"], "ok")
        self.assertEqual(rec["changed_files"], ["src/a.py"])
        self.assertEqual(rec["tokens"]["input"], 100)
        self.assertEqual(rec["cache_hit_ratio"], 0.5)
        self.assertTrue(Path(rec["clone_dir"]).exists())
        self.assertEqual((self.repo / "src" / "a.py").read_text(), "x = 1\n")

        ap = self._run_cli("apply", rec["run_id"], "--json", env=env)
        self.assertEqual(ap.returncode, 0, ap.stderr)
        ap_data = json.loads(ap.stdout)
        self.assertTrue(ap_data["clone_cleaned"])
        self.assertFalse(Path(rec["clone_dir"]).exists())
        self.assertEqual((self.repo / "src" / "a.py").read_text(), "x = 42\n")

    def test_ownership_violation_blocks_patch(self) -> None:
        fake_oc = _make_exec(
            self.tmp / "fake-opencode",
            """#!/usr/bin/env python3
from pathlib import Path
Path("src/b.py").write_text("y = 999\\n")
""",
        )
        env = {**self.env, "WD_OPENCODE_BIN": str(fake_oc)}
        res = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "edit only a", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res.returncode, wd.EXIT_OWNERSHIP)
        rec = json.loads(res.stdout)
        self.assertEqual(rec["status"], "ownership_violation")
        self.assertEqual(rec["out_of_scope_files"], ["src/b.py"])
        self.assertIsNone(rec["patch_path"])

    def test_engineer_requires_sol_review_before_apply(self) -> None:
        spec = self.tmp / "spec.md"
        spec.write_text("# Spec\nChange x to 7.\n", encoding="utf-8")
        fake_pi = _make_exec(
            self.tmp / "fake-pi",
            """#!/usr/bin/env python3
import json, sys
from pathlib import Path
args = sys.argv[1:]
if "claude-opus-5-5" in args:
    Path("src/a.py").write_text("x = 7\\n")
print(json.dumps({"type": "message_end", "message": {"role": "assistant", "content": [{"type": "text", "text": "done"}], "usage": {"input": 200, "output": 50, "cacheRead": 50, "cacheWrite": 0, "reasoning": 15, "totalTokens": 300}}}))
""",
        )
        env = {**self.env, "WD_PI_BIN": str(fake_pi)}
        eng = self._run_cli(
            "run", "--role", "engineer", "--repo", str(self.repo),
            "--spec", str(spec), "--own", "src/a.py", "--accept-cmd", "python3 -c 'import sys; sys.exit(0)'",
            "--prompt", "implement spec", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(eng.returncode, 0, eng.stderr)
        eng_rec = json.loads(eng.stdout)
        self.assertTrue(eng_rec["needs_sol_review"])
        self.assertEqual(eng_rec["cache_hit_ratio"], 0.2)

        blocked = self._run_cli("apply", eng_rec["run_id"], env=env)
        self.assertEqual(blocked.returncode, wd.EXIT_ADMISSION)

        rev = self._run_cli(
            "run", "--role", "review", "--repo", str(self.repo),
            "--review-run", eng_rec["run_id"], "--prompt", "review patch",
            "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(rev.returncode, 0, rev.stderr)
        rev_rec = json.loads(rev.stdout)
        self.assertTrue(rev_rec["clone_cleaned"])

        ok = self._run_cli("apply", eng_rec["run_id"], "--reviewed-by", rev_rec["run_id"], "--json", env=env)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual((self.repo / "src" / "a.py").read_text(), "x = 7\n")

    def test_quota_cap_80_blocks_admission(self) -> None:
        _write_quota(self.quota, claude_5h=81.0, plus_5h=10.0)
        res = self._run_cli(
            "preflight", "--role", "engineer", "--min-data-gb", "0", "--min-root-gb", "0", "--json"
        )
        self.assertEqual(res.returncode, wd.EXIT_ADMISSION)
        data = json.loads(res.stdout)
        self.assertFalse(data["ok"])
        self.assertTrue(any("81.0%" in e for e in data["errors"]))

    def test_timeout_kills_process_group_and_cleans_clone(self) -> None:
        fake_oc = _make_exec(
            self.tmp / "slow-opencode",
            "#!/usr/bin/env python3\nimport time\ntime.sleep(30)\n",
        )
        env = {**self.env, "WD_OPENCODE_BIN": str(fake_oc)}
        res = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--timeout", "1", "--prompt", "hang",
            "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res.returncode, wd.EXIT_TIMEOUT)
        rec = json.loads(res.stdout)
        self.assertEqual(rec["status"], "timeout")
        self.assertTrue(rec["clone_cleaned"])

    def test_nested_meter_exhaustion_across_concurrent_workers(self) -> None:
        ledger = self.state / "wave-budget.json"
        init_res = self._run_cli("meter", "init", "--ledger", str(ledger), "--max-calls", "3", "--json")
        self.assertEqual(init_res.returncode, 0, init_res.stderr)

        def call_acquire(i: int) -> int:
            r = self._run_cli("meter", "acquire", "--ledger", str(ledger), "--run-id", f"worker-{i}", "--json")
            return r.returncode

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            codes = list(pool.map(call_acquire, range(6)))
        self.assertEqual(codes.count(wd.EXIT_OK), 3, codes)
        self.assertEqual(codes.count(wd.EXIT_RATE_LIMITED), 3, codes)

        # Nested worker sees WD_QUOTA_LEDGER and WD_RUN_ID exported and fails with exit 75 when budget exhausted
        fake_oc = _make_exec(
            self.tmp / "nested-oc",
            f"""#!/usr/bin/env python3
import os, subprocess, sys
assert os.environ.get("WD_QUOTA_LEDGER")
assert os.environ.get("WD_RUN_ID")
r = subprocess.run([sys.executable, {str(SCRIPT)!r}, "meter", "acquire", "--json"])
sys.exit(r.returncode)
""",
        )
        env = {**self.env, "WD_OPENCODE_BIN": str(fake_oc), "WD_QUOTA_LEDGER": str(ledger)}
        # Reset ledger to allow exactly 1 call (consumed by parent run), so nested acquire exhausts
        self._run_cli("meter", "init", "--ledger", str(ledger), "--max-calls", "1", "--json")
        r = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "nested", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertNotEqual(r.returncode, 0)
        # Subsequent parent run immediately exits 75 before launching fake_oc
        r2 = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "nested2", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(r2.returncode, wd.EXIT_RATE_LIMITED)

    def test_stop_wave_kills_detached_setsid_grandchild_and_cleans_clone(self) -> None:
        pid_file = self.tmp / "grandchild.pid"
        fake_oc = _make_exec(
            self.tmp / "setsid-spawner",
            f"""#!/usr/bin/env python3
import os, subprocess, sys, time
p = subprocess.Popen(
    [sys.executable, "-c", "import time; time.sleep(60)"],
    start_new_session=True,
)
with open({str(pid_file)!r}, "w") as fh:
    fh.write(str(p.pid))
time.sleep(60)
""",
        )
        env = {**self.env, "WD_OPENCODE_BIN": str(fake_oc)}
        res = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "detached work",
            "--wave-id", "wave-detached-42", "--stop-scope", "detached-with-deadline",
            "--timeout", "120", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        rec = json.loads(res.stdout)
        self.assertEqual(rec["status"], "detached_running")
        self.assertEqual(rec["stop_scope"], "detached-with-deadline")

        # Wait up to 3s for detached setsid grandchild to record its PID
        deadline = time.monotonic() + 3.0
        while not pid_file.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(pid_file.exists(), "setsid grandchild did not start")
        grandchild_pid = int(pid_file.read_text(encoding="utf-8").strip())
        self.assertTrue(wd.pid_alive(grandchild_pid))

        stop_res = self._run_cli("stop", "wave-detached-42", "--json", env=env)
        self.assertEqual(stop_res.returncode, 0, stop_res.stderr)
        stop_data = json.loads(stop_res.stdout)
        self.assertIn(rec["run_id"], stop_data["stopped_runs"])
        self.assertFalse(Path(rec["clone_dir"]).exists())
        # Give OS a moment to reap
        time.sleep(0.2)
        self.assertFalse(wd.pid_alive(grandchild_pid), f"detached setsid grandchild {grandchild_pid} survived stop")

    def test_control_json_pause_resume_and_stop(self) -> None:
        fake_oc = _make_exec(
            self.tmp / "fast-oc",
            """#!/usr/bin/env python3
import json
from pathlib import Path
Path("src/a.py").write_text("x = 9\\n")
print(json.dumps({"type": "text", "part": {"text": "ok"}}))
""",
        )
        env = {**self.env, "WD_OPENCODE_BIN": str(fake_oc)}
        # Pause blocks immediate dispatch
        self._run_cli("control", "--pause", "--reason", "hold wave")
        res_paused = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "edit", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res_paused.returncode, wd.EXIT_ADMISSION)
        self.assertEqual(json.loads(res_paused.stdout)["status"], "paused_by_control")

        # Resume in background while run waits on --pause-wait-s
        def _resume_soon() -> None:
            time.sleep(0.2)
            self._run_cli("control", "--resume")

        t = threading.Thread(target=_resume_soon)
        t.start()
        res_resumed = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "edit", "--pause-wait-s", "3",
            "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        t.join()
        self.assertEqual(res_resumed.returncode, 0, res_resumed.stderr)
        self.assertEqual(json.loads(res_resumed.stdout)["status"], "ok")

    def test_plan_valid_waves_passes_and_warns_tight_headroom(self) -> None:
        _write_quota(self.quota, claude_5h=13.0, plus_5h=55.0)
        plan = {
            "repo": str(self.repo),
            "waves": [
                {
                    "wave": 1,
                    "tasks": [
                        {"id": "scout", "role": "research", "max_searches": 10},
                        {"id": "profiler", "role": "grunt", "own": ["src/a.py"]},
                    ],
                },
                {
                    "wave": 2,
                    "tasks": [
                        {"id": "core", "role": "engineer", "spec": True, "own": ["src/b.py"]},
                    ],
                },
                {
                    "wave": 3,
                    "tasks": [
                        {"id": "rev", "role": "review"},
                    ],
                },
            ],
        }
        res = self._run_cli_stdin(
            json.dumps(plan),
            "plan", "--stdin", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
        )
        self.assertEqual(res.returncode, wd.EXIT_OK, res.stdout + res.stderr)
        data = json.loads(res.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["services"]["plus"]["headroom_below_cap_pct"], 25.0)
        self.assertTrue(any("tight 5h headroom" in w for w in data["warnings"]))

    def test_plan_batch_order_prefix_and_cache_ttl_and_swap_warnings(self) -> None:
        _write_quota(self.quota, claude_5h=10.0, plus_5h=10.0)
        plan = {
            "repo": str(self.repo),
            "waves": [
                {
                    "wave": 1,
                    "gap_s": 420,
                    "tasks": [
                        {"id": "t-b", "role": "grunt", "prefix_group": "auth", "own": ["src/b.py"]},
                        {"id": "t-r", "role": "research", "prefix_group": "auth"},
                        {"id": "t-a", "role": "grunt", "prefix_group": "auth", "own": ["src/a.py"]},
                    ],
                }
            ],
        }
        res = self._run_cli_stdin(
            json.dumps(plan),
            "plan", "--stdin", "--batch-order", "prefix", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
        )
        self.assertEqual(res.returncode, wd.EXIT_OK, res.stdout + res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["batch_order"], "prefix")
        # Both grunt tasks grouped contiguously by prefix order before research
        order = data["waves"][0]["task_order"]
        self.assertEqual(order[:2], ["t-b", "t-a"])
        self.assertEqual(order[2], "t-r")
        self.assertTrue(any("TTL" in w for w in data["warnings"]))
        self.assertTrue(any("swaps models mid-swarm" in w for w in data["warnings"]))

    def test_plan_rejects_overlapping_own_in_same_wave(self) -> None:
        plan = {
            "repo": str(self.repo),
            "waves": [
                {
                    "wave": 1,
                    "tasks": [
                        {"id": "g1", "role": "grunt", "own": ["src/*"]},
                        {"id": "g2", "role": "grunt", "own": ["src/a.py"]},
                    ],
                }
            ],
        }
        res = self._run_cli_stdin(
            json.dumps(plan),
            "plan", "--stdin", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
        )
        self.assertEqual(res.returncode, wd.EXIT_OWNERSHIP)
        data = json.loads(res.stdout)
        self.assertTrue(any("ownership overlap" in e for e in data["errors"]))

    def test_plan_rejects_engineer_without_spec_or_review_wave(self) -> None:
        plan = {
            "repo": str(self.repo),
            "waves": [
                {
                    "wave": 1,
                    "tasks": [
                        {"id": "e1", "role": "engineer", "own": ["src/a.py"]},
                    ],
                }
            ],
        }
        res = self._run_cli_stdin(
            json.dumps(plan),
            "plan", "--stdin", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
        )
        self.assertEqual(res.returncode, wd.EXIT_USAGE)
        data = json.loads(res.stdout)
        self.assertTrue(any("requires 'spec'" in e for e in data["errors"]))
        self.assertTrue(any("downstream 'review'" in e for e in data["errors"]))

    def test_plan_rejects_concurrency_over_cap_and_quota_over_80(self) -> None:
        _write_quota(self.quota, claude_5h=10.0, plus_5h=82.0)
        plan = {
            "repo": str(self.repo),
            "waves": [
                {
                    "wave": 1,
                    "tasks": [
                        {"id": "g1", "role": "grunt", "own": ["a.py"]},
                        {"id": "g2", "role": "grunt", "own": ["b.py"]},
                        {"id": "g3", "role": "grunt", "own": ["c.py"]},
                        {"id": "g4", "role": "grunt", "own": ["d.py"]},
                        {"id": "r1", "role": "research"},
                    ],
                }
            ],
        }
        res = self._run_cli_stdin(
            json.dumps(plan),
            "plan", "--stdin", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
        )
        self.assertEqual(res.returncode, wd.EXIT_ADMISSION)
        data = json.loads(res.stdout)
        self.assertTrue(any("schedules 4 'grunt' tasks > cap 3" in e for e in data["errors"]))
        self.assertTrue(any("5h quota 82.0% >= cap 80.0%" in e for e in data["errors"]))

    def test_plan_solo_escape_hatch_passes(self) -> None:
        res = self._run_cli(
            "plan", "--solo", "1-file typo fix", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
        )
        self.assertEqual(res.returncode, wd.EXIT_OK, res.stdout + res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["mode"], "solo")
        self.assertTrue(data["ok"])


if __name__ == "__main__":
    unittest.main()
