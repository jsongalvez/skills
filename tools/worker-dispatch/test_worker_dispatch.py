#!/usr/bin/env python3
"""Hermetic smoke & unit tests for worker-dispatch ($0, zero live model calls)."""
from __future__ import annotations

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
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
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
        self.cfg = self.tmp / "config.json"
        _write_quota(self.quota)
        self.env = os.environ.copy()
        for k in ("WD_QUOTA_LEDGER", "WD_BUDGET_ID", "WD_WAVE_ID", "WD_RUN_ID", "WD_CONTROL_FILE"):
            self.env.pop(k, None)
        self.env.update({
            "WD_CONFIG": str(self.cfg),
            "WD_STATE_DIR": str(self.state),
            "WD_SCRATCH_ROOT": str(self.scratch),
            "WD_QUOTA_FILE": str(self.quota),
            "WD_NO_SYSTEMD": "1",
        })

    def tearDown(self) -> None:
        subprocess.run(["rm", "-rf", str(self.tmp)], check=False)

    def _run_cli(self, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            env=env or self.env,
            capture_output=True,
            text=True,
        )

    def _run_cli_stdin(self, payload: str, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            input=payload,
            capture_output=True,
            text=True,
            env=env or self.env,
            timeout=30,
        )

    def _run_permitted(self, *args, env):
        service = wd.DEFAULT_ROLES[args[args.index("--role") + 1]].service
        bid = "fixture-" + service
        if not (self.tmp / bid).exists():
            grant = self._run_cli("meter", "init", "--budget-id", bid, "--service", service, "--max-calls", "4")
            self.assertEqual(grant.returncode, 0, grant.stdout)
            (self.tmp / bid).touch()
        return self._run_cli(*args, "--budget-id", bid, env=env)

    def test_paid_permit_requires_known_quota_time(self):
        init = ("meter", "init", "--budget-id", "timed", "--max-calls", "2", "--service", "claude", "--json")
        self.assertEqual(self._run_cli(*init).returncode, 0)
        preflight = ("preflight", "--role", "engineer", "--min-data-gb", "0", "--min-root-gb", "0", "--json")
        consume = ("meter", "consume", "--budget-id", "timed", "--json")
        for stamp in (None, 5, "not-a-date", "2099-01-01T00:00:00Z", "2020-01-01"):
            row = {"kind": "reading", "service": "claude", "ts": stamp, "windows": {"five_hour": {"percent": 5}}}
            self.quota.write_text(json.dumps(row))
            pf = self._run_cli(*preflight, "--allow-stale-quota")
            self.assertEqual(pf.returncode, wd.EXIT_ADMISSION)
            self.assertIn("missing or invalid quota timestamp", pf.stdout)
            draw = self._run_cli(*consume)
            self.assertEqual(draw.returncode, wd.EXIT_ADMISSION)
            record = json.loads(draw.stdout)
            self.assertEqual((record["rule_id"], record["evidence_tier"]), ("dispatch-permit", "static"))
        _write_quota(self.quota, age_s=wd.MAX_QUOTA_AGE_S + 60)
        self.assertEqual(self._run_cli(*preflight).returncode, wd.EXIT_ADMISSION)
        self.assertEqual(self._run_cli(*preflight, "--allow-stale-quota").returncode, 0)
        self.assertEqual(self._run_cli(*consume).returncode, wd.EXIT_ADMISSION)
        with patch.dict(os.environ, self.env, clear=True):
            self.assertEqual(wd.meter_status("timed")["budget"]["used_calls"], 0)
            self.assertTrue(wd.meter_consume("timed", service="claude", allow_stale_quota=True)[0])
        _write_quota(self.quota)
        self.assertEqual(self._run_cli(*consume).returncode, 0)
        self.assertFalse(any(self.scratch.glob("wd-*")))

    def test_permit_before_dispatch(self):
        marker = self.tmp / "launch"
        fake = _make_exec(self.tmp / "fake-worker", f"#!/bin/sh\ntouch {marker}\n")
        env = {**self.env, "WD_OPENCODE_BIN": str(fake), "WD_PI_BIN": str(fake)}
        cmd = ("run", "--role", "grunt", "--repo", str(self.repo), "--own", "src/a.py",
               "--prompt", "edit", "--min-data-gb", "0", "--min-root-gb", "0", "--json")
        def denied(*args, child=False):
            scope = {**env, "WD_RUN_ID": "child", "WD_BUDGET_ID": "one"} if child else env
            r = self._run_cli(*args, env=scope)
            self.assertIn(r.returncode, (wd.EXIT_ADMISSION, wd.EXIT_RATE_LIMITED), r.stdout + r.stderr)
            record = json.loads(r.stdout)
            self.assertEqual((record["rule_id"], record["evidence_tier"]), ("dispatch-permit", "static"))
            self.assertFalse(marker.exists())

        init = ("meter", "init", "--budget-id", "one", "--max-calls", "1", "--service", "opencode-free", "--json")
        self.assertEqual(self._run_cli(*init).returncode, 0)
        denied(*cmd)
        denied(*cmd, "--budget-id", "absent")
        denied(*cmd, "--budget-id", "one", "--max-calls", "2")
        denied(*cmd, "--budget-id", "one", "--role", "grunt-openrouter")
        denied("meter", "consume", "--budget-id", "one", "--calls", "-1", "--json")
        denied("meter", "reset", "--json", child=True)
        denied(*init, "--budget-id", "other", child=True)
        r = self._run_cli(*cmd, "--budget-id", "one", env=env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(marker.exists())
        marker.unlink()
        denied(*init)
        denied(*cmd, "--budget-id", "one", "--max-calls", "1")
        stat = self._run_cli("meter", "status", "--budget-id", "one", "--json")
        self.assertEqual(json.loads(stat.stdout)["budget"]["used_calls"], 1)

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

        res = self._run_permitted(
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

        res2 = self._run_permitted(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "edit a", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res2.returncode, wd.EXIT_RATE_LIMITED)
        rec2 = json.loads(res2.stdout)
        self.assertEqual(rec2["status"], "rate_limited_429")
        self.assertFalse(rec2["rerouted_to_paid"])

    def test_openrouter_free_preset_is_explicit_and_isolated_from_opencode_cooldown(self) -> None:
        fake_oc = _make_exec(
            self.tmp / "fake-opencode",
            """#!/usr/bin/env python3
import json, sys
from pathlib import Path
model_arg = sys.argv[sys.argv.index("-m") + 1]
if "openrouter" in model_arg:
    Path("src/a.py").write_text("x = 99\\n")
    print(json.dumps({"type": "text", "part": {"text": "openrouter ok"}}))
    print(json.dumps({"type": "step_finish", "part": {"tokens": {"input": 80, "output": 20, "reasoning": 0, "cache": {"read": 20, "write": 0}}}}))
    sys.exit(0)
print(json.dumps({"type": "error", "error": {"statusCode": 429, "retryAfterSeconds": 120}}))
sys.exit(1)
""",
        )
        env = {**self.env, "WD_OPENCODE_BIN": str(fake_oc)}
        r_oc = self._run_permitted(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "edit a", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(r_oc.returncode, wd.EXIT_RATE_LIMITED)

        # Explicitly choosing grunt-openrouter works without silently rerouting grunt
        r_or = self._run_permitted(
            "run", "--role", "grunt-openrouter", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "edit a", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(r_or.returncode, wd.EXIT_OK, r_or.stdout + r_or.stderr)
        rec = json.loads(r_or.stdout)
        self.assertEqual(rec["service"], "openrouter-free")
        self.assertEqual(rec["cache_hit_ratio"], 0.2)

    def test_externalized_config_overrides_roles(self) -> None:
        self.cfg.write_text(
            json.dumps({
                "roles": {
                    "custom-free": {
                        "cli": "opencode",
                        "provider": "openrouter",
                        "model": "openrouter/test-model:free",
                        "effort": "low",
                        "tier": "free",
                        "service": "openrouter-free",
                        "read_only": True,
                        "web_access": False,
                        "max_concurrency": 1,
                        "default_timeout": 60,
                        "requires_own": False,
                        "requires_spec": False,
                        "needs_sol_review": False,
                    }
                }
            }),
            encoding="utf-8",
        )
        res = self._run_cli("status", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertIn("custom-free", data["roles"])
        self.assertIn("grunt-openrouter", data["roles"])

    def test_grunt_success_apply_and_clone_cleanup(self) -> None:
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
        res = self._run_permitted(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "set x=42", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        rec = json.loads(res.stdout)
        self.assertEqual(rec["status"], "ok")
        self.assertEqual(rec["changed_files"], ["src/a.py"])
        self.assertEqual(rec["tokens"]["input"], 100)
        self.assertEqual(rec["tokens"]["output"], 25)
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
            "#!/usr/bin/env python3\nfrom pathlib import Path\nPath('src/b.py').write_text('y = 999\\n')\n",
        )
        env = {**self.env, "WD_OPENCODE_BIN": str(fake_oc)}
        res = self._run_permitted(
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
print(json.dumps({"type": "message_end", "message": {"role": "assistant", "content": [{"type": "text", "text": "done"}], "usage": {"input": 200, "output": 50, "cacheRead": 20, "cacheWrite": 0, "reasoning": 15, "totalTokens": 270}}}))
""",
        )
        env = {**self.env, "WD_PI_BIN": str(fake_pi)}
        eng = self._run_permitted(
            "run", "--role", "engineer", "--repo", str(self.repo),
            "--spec", str(spec), "--own", "src/a.py", "--accept-cmd", "python3 -c 'import sys; sys.exit(0)'",
            "--prompt", "implement spec", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(eng.returncode, 0, eng.stderr)
        eng_rec = json.loads(eng.stdout)
        self.assertTrue(eng_rec["needs_sol_review"])
        self.assertEqual(eng_rec["tokens"]["total"], 270)

        blocked = self._run_cli("apply", eng_rec["run_id"], env=env)
        self.assertEqual(blocked.returncode, wd.EXIT_ADMISSION)

        rev = self._run_permitted(
            "run", "--role", "review", "--repo", str(self.repo),
            "--review-run", eng_rec["run_id"], "--prompt", "review patch",
            "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(rev.returncode, 0, rev.stderr)
        rev_rec = json.loads(rev.stdout)
        self.assertTrue(rev_rec["clone_cleaned"])
        self.assertFalse(Path(rev_rec["clone_dir"]).exists())

        ok = self._run_cli("apply", eng_rec["run_id"], "--reviewed-by", rev_rec["run_id"], "--json", env=env)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertFalse(Path(eng_rec["clone_dir"]).exists())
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
        res = self._run_permitted(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--timeout", "1", "--prompt", "hang",
            "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res.returncode, wd.EXIT_TIMEOUT)
        rec = json.loads(res.stdout)
        self.assertEqual(rec["status"], "timeout")
        self.assertTrue(rec["clone_cleaned"])
        self.assertFalse(Path(rec["clone_dir"]).exists())

    def test_disjoint_ownership_lock_blocks_overlapping_active_run(self) -> None:
        adir = self.state / "active"
        adir.mkdir(parents=True, exist_ok=True)
        (adir / "live-run.json").write_text(
            json.dumps({
                "run_id": "live-run",
                "pid": os.getpid(),
                "role": "grunt",
                "repo_root": str(self.repo.resolve()),
                "owned_paths": ["src/a.py"],
                "clone_dir": str(self.scratch / "wd-live"),
            }),
            encoding="utf-8",
        )
        res = self._run_cli(
            "preflight", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/*", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
        )
        self.assertEqual(res.returncode, wd.EXIT_ADMISSION)
        data = json.loads(res.stdout)
        self.assertTrue(any("ownership conflict" in e for e in data["errors"]))

    def test_grunt_concurrency_cap_three_blocks_fourth(self) -> None:
        adir = self.state / "active"
        adir.mkdir(parents=True, exist_ok=True)
        for i in range(3):
            (adir / f"g{i}.json").write_text(
                json.dumps({
                    "run_id": f"g{i}",
                    "pid": os.getpid(),
                    "role": "grunt",
                    "repo_root": str(self.repo.resolve()),
                    "owned_paths": [f"other/f{i}.py"],
                    "clone_dir": str(self.scratch / f"wd-g{i}"),
                }),
                encoding="utf-8",
            )
        res = self._run_cli(
            "preflight", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
        )
        self.assertEqual(res.returncode, wd.EXIT_ADMISSION)
        data = json.loads(res.stdout)
        self.assertTrue(any("concurrency 3 >= cap 3" in e for e in data["errors"]))

    def test_readonly_research_flags_unexpected_edit_and_cleans_clone(self) -> None:
        fake_pi = _make_exec(
            self.tmp / "bad-research-pi",
            """#!/usr/bin/env python3
import json
from pathlib import Path
Path("src/a.py").write_text("mutated\\n")
print(json.dumps({"type": "message_end", "message": {"role": "assistant", "content": [{"type": "text", "text": "oops"}]}}))
""",
        )
        env = {**self.env, "WD_PI_BIN": str(fake_pi)}
        res = self._run_permitted(
            "run", "--role", "research", "--repo", str(self.repo),
            "--prompt", "lookup docs", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res.returncode, wd.EXIT_OWNERSHIP)
        rec = json.loads(res.stdout)
        self.assertEqual(rec["status"], "ownership_violation")
        self.assertEqual(rec["out_of_scope_files"], ["src/a.py"])
        self.assertTrue(rec["clone_cleaned"])
        self.assertFalse(Path(rec["clone_dir"]).exists())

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

    def test_plan_batch_order_prefix_and_cache_ttl_warnings(self) -> None:
        plan = {
            "repo": str(self.repo),
            "waves": [
                {
                    "wave": 1,
                    "estimated_gap_s": 420,
                    "tasks": [
                        {"id": "t1", "role": "grunt", "own": ["src/a.py"], "cache_prefix": "b"},
                        {"id": "t2", "role": "research", "cache_prefix": "a"},
                        {"id": "t3", "role": "grunt", "own": ["src/b.py"], "cache_prefix": "a"},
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
        self.assertTrue(any("TTL gap" in w for w in data["warnings"]))
        self.assertTrue(any("interleaved model swaps" in w for w in data["warnings"]))
        ordered_ids = [t["id"] for t in data["waves"][0]["tasks"]]
        self.assertEqual(ordered_ids, ["t2", "t3", "t1"])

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

    def test_nested_meter_exhaustion_across_concurrent_workers(self) -> None:
        init_res = self._run_cli("meter", "init", "--budget-id", "wave-b1", "--max-calls", "3", "--json")
        self.assertEqual(init_res.returncode, 0, init_res.stderr)

        codes: list[int] = []
        lock = threading.Lock()

        def worker() -> None:
            r = self._run_cli("meter", "consume", "--budget-id", "wave-b1", "--json")
            with lock:
                codes.append(r.returncode)

        threads = [threading.Thread(target=worker) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(codes.count(wd.EXIT_OK), 3, codes)
        self.assertEqual(codes.count(wd.EXIT_RATE_LIMITED), 2, codes)

    def test_detached_with_deadline_and_stop_kills_setsid_grandchild(self) -> None:
        pid_file = self.tmp / "grandchild.pid"
        fake_oc = _make_exec(
            self.tmp / "detached-spawner",
            f"""#!/usr/bin/env python3
import subprocess, sys, time
from pathlib import Path
child = subprocess.Popen(
    [sys.executable, "-c", "import time; time.sleep(60)"],
    start_new_session=True,
)
Path({str(pid_file)!r}).write_text(str(child.pid), encoding="utf-8")
time.sleep(60)
""",
        )
        env = {**self.env, "WD_OPENCODE_BIN": str(fake_oc)}
        res = self._run_permitted(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--wave-id", "wave-stop-test",
            "--stop-scope", "detached-with-deadline", "--timeout", "120",
            "--prompt", "spawn detached", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
            env=env,
        )
        self.assertEqual(res.returncode, wd.EXIT_OK, res.stdout + res.stderr)
        rec = json.loads(res.stdout)
        self.assertEqual(rec["status"], "running_detached")
        self.assertEqual(rec["wave_id"], "wave-stop-test")

        # Wait up to 3s for detached setsid grandchild PID file to appear
        deadline = time.monotonic() + 3.0
        while not pid_file.exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertTrue(pid_file.exists(), "detached grandchild never wrote PID")
        grandchild_pid = int(pid_file.read_text(encoding="utf-8").strip())
        self.assertTrue(wd.pid_alive(grandchild_pid))

        stop_res = self._run_cli("stop", "wave-stop-test", "--json", env=env)
        self.assertEqual(stop_res.returncode, wd.EXIT_OK, stop_res.stderr)
        stop_data = json.loads(stop_res.stdout)
        self.assertIn(rec["run_id"], stop_data["stopped_runs"])
        self.assertFalse(Path(rec["clone_dir"]).exists())
        time.sleep(0.2)
        self.assertFalse(wd.pid_alive(grandchild_pid), "setsid grandchild survived worker-dispatch stop")

    def test_status_inspection_does_not_erase_unfinished_dead_worker_evidence(self) -> None:
        proc = subprocess.Popen([sys.executable, "-c", "pass"])
        proc.wait()
        dead_pid = proc.pid
        adir = self.state / "active"
        adir.mkdir(parents=True, exist_ok=True)
        rdir = self.state / "runs" / "dead-detached"
        rdir.mkdir(parents=True, exist_ok=True)
        lock_file = adir / "dead-detached.json"
        lock_file.write_text(json.dumps({"run_id": "dead-detached", "pid": dead_pid, "role": "grunt"}), encoding="utf-8")
        (rdir / "receipt.json").write_text(
            json.dumps({"run_id": "dead-detached", "pid": dead_pid, "role": "grunt", "status": "running_detached"}),
            encoding="utf-8",
        )
        res = self._run_cli("status", "--json")
        self.assertEqual(res.returncode, wd.EXIT_OK, res.stderr)
        self.assertTrue(lock_file.exists(), "worker-dispatch status must not delete stale active locks")

        # Even if active lock is pruned later via clean/preflight, durable receipt keeps unfinished work visible.
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "maintain"))
        import loose_ends as le  # noqa: E402
        self.assertEqual(self._run_cli("clean", "--json").returncode, wd.EXIT_OK)
        self.assertFalse(lock_file.exists())
        scan = le.scan_loose_ends(None, wd_state_dir=str(self.state))
        self.assertFalse(scan["clean"])
        self.assertEqual([r["run_id"] for r in scan["dead_workers"]], ["dead-detached"])

    def test_control_json_pause_resume_and_stop(self) -> None:
        self.assertEqual(self._run_cli("control", "--pause", "--note", "wait for check", "--json").returncode, 0)
        blocked = self._run_cli(
            "run", "--role", "grunt", "--repo", str(self.repo),
            "--own", "src/a.py", "--prompt", "edit", "--min-data-gb", "0", "--min-root-gb", "0", "--json",
        )
        self.assertEqual(blocked.returncode, wd.EXIT_ADMISSION)
        self.assertEqual(json.loads(blocked.stdout)["status"], "paused_by_control")

        self.assertEqual(self._run_cli("control", "--resume", "--json").returncode, 0)
        ctrl = json.loads(self._run_cli("control", "--json").stdout)
        self.assertFalse(ctrl["paused"])
        self.assertFalse(ctrl["stop"])

    def test_read_mem_available_gb_clamps_to_cgroup_headroom(self) -> None:
        meminfo = self.tmp / "meminfo"
        meminfo.write_text("MemTotal:       16777216 kB\nMemAvailable:   12582912 kB\n", encoding="utf-8")
        cg_v2 = self.tmp / "cg_v2"
        cg_v2.mkdir()
        (cg_v2 / "memory.max").write_text(str(4 * (1024 ** 3)) + "\n", encoding="utf-8")
        (cg_v2 / "memory.current").write_text(str(3 * (1024 ** 3)) + "\n", encoding="utf-8")
        # Host has 12 GiB free, cgroup v2 has 1.0 GiB headroom -> clamps to 1.0
        self.assertEqual(wd.read_mem_available_gb(meminfo, cg_v2), 1.0)
        # Uncapped cgroup ("max") uses host MemAvailable
        (cg_v2 / "memory.max").write_text("max\n", encoding="utf-8")
        self.assertEqual(wd.read_mem_available_gb(meminfo, cg_v2), 12.0)


if __name__ == "__main__":
    unittest.main()
