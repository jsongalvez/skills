"""Files that machines already load by path must keep working after the feature behind them is gone.

A missing hook script is not harmless: `python3 <missing file>` exits 2, and Claude Code treats that as
"block this prompt". Each retired path stays as a no-op until nobody names it; then delete the shim and
its row here. Run: python3 tests/test_shims.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Hook scripts: path -> the exact stdout the host reads as "no opinion".
HOOKS = {"tools/intake-gate/intake_gate.py": b"", "tools/plain-guard/plain_guard.py": b"{}"}
EVENTS = (["claude-prompt"], ["claude-pre-tool"], ["claude-stop"], [])
INPUTS = (b'{"session_id": "s", "prompt": "hi"}', b"", b"not json \xff\xfe", b"x" * 2_000_000)

# Commands that git hooks and crontabs call.
COMMANDS = {
    "tools/maintain/maintain.py": (["ratchet"], ["guard", "--msg-file", "MSG"], ["install-hooks", "--check"], []),
    "tools/vendor-watch/vendor_watch.py": (["check"], ["line"], []),
}

PI_EXTENSIONS = (
    "tools/intake-gate/pi-intake-gate.ts",
    "tools/plain-guard/pi-egress.ts",
    "hooks/session-start/pi-bootstrap.ts",
)


def run(argv, **kw):
    return subprocess.run(argv, capture_output=True, timeout=30, **kw)


class ShimTests(unittest.TestCase):
    def test_hook_scripts_read_everything_and_never_block(self):
        for path, want in HOOKS.items():
            for args in EVENTS:
                for data in INPUTS:
                    with self.subTest(path=path, args=args, size=len(data)):
                        p = run([sys.executable, os.path.join(ROOT, path), *args], input=data)
                        self.assertEqual((p.returncode, p.stdout, p.stderr), (0, want, b""))

    def test_hook_scripts_survive_a_closed_stdin(self):
        for path, want in HOOKS.items():
            with self.subTest(path=path):
                p = run(["sh", "-c", '"$0" "$1" <&-', sys.executable, os.path.join(ROOT, path)])
                self.assertEqual((p.returncode, p.stdout), (0, want))

    def test_commands_exit_zero_but_say_they_checked_nothing(self):
        for path, calls in COMMANDS.items():
            for args in calls:
                with self.subTest(path=path, args=args):
                    p = run([sys.executable, os.path.join(ROOT, path), *args], stdin=subprocess.DEVNULL)
                    self.assertEqual((p.returncode, p.stdout), (0, b""))
                    self.assertIn(b"checked nothing", p.stderr)

    def test_skills_maintain_runs_through_a_bin_link(self):
        """Git hooks run `"$SM" ratchet` through ~/.local/bin, so the target must be executable."""
        with tempfile.TemporaryDirectory() as tmp:
            link = os.path.join(tmp, "skills-maintain")
            os.symlink(os.path.join(ROOT, "tools/maintain/maintain.py"), link)
            self.assertEqual(run([link, "ratchet"], cwd=tmp).returncode, 0)

    def test_pi_extensions_load_and_register_nothing(self):
        for path in PI_EXTENSIONS:
            with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
                src = fh.read()
            with self.subTest(path=path):
                self.assertNotRegex(src, r"\b(import|require)\b")  # nothing it needs can go missing
                if not shutil.which("node"):
                    self.skipTest("node not installed")
                js = ("const m = await import('data:text/javascript,' + encodeURIComponent(process.argv[1]));"
                      "m.default(new Proxy({}, {get(_, k) { throw new Error('registered ' + String(k)); }}));")
                p = run(["node", "--input-type=module", "-e", js, src])
                self.assertEqual(p.returncode, 0, p.stderr.decode())


if __name__ == "__main__":
    unittest.main()
