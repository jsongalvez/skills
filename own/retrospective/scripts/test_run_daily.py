"""Tests for run-daily.sh: catch-up runs oldest first; a quota refusal leaves one log row and one pending record.
No model is called: `pi` on PATH is a stub that fails the test if reached."""
import datetime as dt
import json
import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "run-daily.sh")


class RunDailyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = self.tmp.name
        self.reports, self.state = f"{t}/reports", f"{t}/state"
        os.makedirs(f"{t}/bin")
        with open(f"{t}/bin/pi", "w") as fh:
            fh.write(f"#!/bin/sh\ntouch {t}/PI_CALLED; exit 99\n")
        os.chmod(f"{t}/bin/pi", 0o755)
        self.day = lambda i: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=i)).strftime("%Y-%m-%d")
        os.makedirs(self.reports)
        open(f"{self.reports}/{self.day(3)}.md", "w").write("# done\n")  # one day already reviewed

    def tearDown(self):
        self.assertFalse(os.path.exists(f"{self.tmp.name}/PI_CALLED"), "a model call was made")
        self.tmp.cleanup()

    def run_daily(self, *args, quota_cmd=""):
        cfg = f"{self.tmp.name}/config.sh"
        with open(cfg, "w") as fh:
            fh.write(f"RETRO_REPORT_DIR={self.reports}\nRETRO_STATE_DIR={self.state}\nRETRO_CATCHUP_DAYS=5\n"
                     f"RETRO_LOG_GLOBS=({self.tmp.name}/none/*.jsonl)\nRETRO_QUOTA_CMD='{quota_cmd}'\n"
                     "RETRO_USAGE_GLOBS=()\nRETRO_QUOTA_READINGS=\nRETRO_VALUE_LAKE=\nRETRO_SKILLS_SETTINGS=\nRETRO_CUE_LOG=\n")
        env = dict(os.environ, RETRO_CONFIG=cfg, PATH=f"{self.tmp.name}/bin:{os.environ['PATH']}")
        return subprocess.run(["bash", SCRIPT, *args], env=env, capture_output=True, text=True, check=True).stdout

    def test_dry_run_lists_missed_days_oldest_first(self):
        out = self.run_daily("--dry-run")
        days = [l.split()[2] for l in out.splitlines() if l.startswith("would review")]
        self.assertEqual(days, [self.day(i) for i in (5, 4, 2, 1)])

    def test_repeated_quota_refusal_logs_once_and_keeps_one_pending_record(self):
        for _ in range(3):
            out = self.run_daily(quota_cmd="echo quota at 99%; exit 1")
        self.assertIn(f"pending {self.day(5)} (attempt 3): quota at 99%", out)
        log = open(f"{self.reports}/log.md").read()
        self.assertEqual(log.count("pending: quota at 99%"), 1)
        rec = json.load(open(f"{self.state}/pending.json"))
        self.assertEqual((rec["day"], rec["attempts"]), (self.day(5), 3))
        self.assertEqual(rec["backlog"], [self.day(i) for i in (5, 4, 2, 1)])
        self.assertFalse(any(f.endswith(".md") and f != "log.md" and f != f"{self.day(3)}.md" for f in os.listdir(self.reports)))


    def test_reviewed_day_clears_pending_record(self):
        self.run_daily(quota_cmd="echo quota at 99%; exit 1")
        self.assertTrue(os.path.exists(f"{self.state}/pending.json"))
        self.run_daily()  # gate open, no sessions: each day gets an empty report, no model call
        self.assertFalse(os.path.exists(f"{self.state}/pending.json"))
        rows = [l.split(" | ")[1:3] for l in open(f"{self.reports}/log.md") if l.startswith("| 20")]
        self.assertEqual(rows, [[self.day(5), "pending: quota at 99% (retried by later runs)"]]
                         + [[self.day(i), "empty"] for i in (5, 4, 2, 1)])

    def test_systemd_run_sandbox_wraps_pi_with_ro_flags(self):
        t = self.tmp.name
        # Stub sudo to record the exact systemd-run argv and output a valid report without calling real pi.
        argv_log = f"{t}/sudo_argv.txt"
        with open(f"{t}/bin/sudo", "w") as fh:
            fh.write(f"#!/bin/sh\nprintf '%s\\n' \"$@\" > {argv_log}\necho '# sandboxed report'\n")
        os.chmod(f"{t}/bin/sudo", 0o755)
        day = self.day(1)
        log_dir = f"{t}/logs"
        os.makedirs(log_dir)
        with open(f"{log_dir}/s.jsonl", "w") as fh:
            fh.write(json.dumps({"type": "session", "id": "s1", "cwd": t, "timestamp": f"{day}T10:00:00Z"}) + "\n")
            fh.write(json.dumps({"type": "message", "timestamp": f"{day}T10:01:00Z", "message": {
                "role": "assistant", "usage": {"totalTokens": 100}, "content": [{"type": "text", "text": "ok"}]}}) + "\n")
        cfg = f"{t}/config_sbx.sh"
        with open(cfg, "w") as fh:
            fh.write(f"RETRO_REPORT_DIR={self.reports}\nRETRO_STATE_DIR={self.state}\n"
                     f"RETRO_LOG_GLOBS=({log_dir}/*.jsonl)\nRETRO_USAGE_GLOBS=()\n"
                     f"RETRO_QUOTA_READINGS=\nRETRO_VALUE_LAKE=\nRETRO_SKILLS_SETTINGS=\nRETRO_CUE_LOG=\n"
                     f"RETRO_SANDBOX=systemd-run\nRETRO_SANDBOX_RW=({t}/auth)\n")
        env = dict(os.environ, RETRO_CONFIG=cfg, PATH=f"{t}/bin:{os.environ['PATH']}")
        subprocess.run(["bash", SCRIPT, "--day", day], env=env, capture_output=True, text=True, check=True)
        argv = open(argv_log).read().splitlines()
        self.assertEqual(argv[0], "systemd-run")
        self.assertIn("ProtectSystem=strict", argv)
        self.assertIn("ProtectHome=read-only", argv)
        self.assertIn("PrivateTmp=yes", argv)
        self.assertIn(f"ReadWritePaths={self.state}/sessions", argv)
        self.assertIn(f"ReadWritePaths={self.state}/pi-agent", argv)
        self.assertIn(f"ReadWritePaths={t}/auth", argv)
        self.assertIn(f"--setenv=PI_CODING_AGENT_DIR={self.state}/pi-agent", argv)
        self.assertTrue(any(os.path.basename(a) == "pi" for a in argv))


if __name__ == "__main__":
    unittest.main()
