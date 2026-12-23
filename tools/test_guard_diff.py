"""Tests for tools/guard_diff.py (ratchet-free anti-bypass commit guard).
Run: python3 tools/test_guard_diff.py"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guard_diff  # noqa: E402


def _diff(path, old_lines=(), new_lines=()):
    header = f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"
    hunk = f"@@ -1,{len(old_lines)} +1,{len(new_lines)} @@\n"
    body = "".join(f"-{ln}\n" for ln in old_lines) + "".join(f"+{ln}\n" for ln in new_lines)
    return header + hunk + body


class GuardDiffTests(unittest.TestCase):
    def test_clean_diff_passes(self):
        d = _diff("tools/foo.py", ["x = 1"], ["x = 2", "assert x == 2"])
        self.assertEqual(guard_diff.inspect_diff(d), [])

    def test_unconditional_test_skips_flagged_but_conditional_allowed(self):
        bad_py = _diff("tools/test_a.py", [], ["@unittest.skip('flaky')", "def test_x(self): pass"])
        self.assertTrue(any("skipped test" in f for f in guard_diff.inspect_diff(bad_py)))
        bad_pytest = _diff("tools/test_a.py", [], ["@pytest.mark.skip(reason='later')", "def test_y(): pass"])
        self.assertTrue(any("skipped test" in f for f in guard_diff.inspect_diff(bad_pytest)))
        bad_pytest_call = _diff("tools/test_a.py", [], ["def test_y2():", "    " + "pytest." + "skip('later')"])
        self.assertTrue(any("skipped test" in f for f in guard_diff.inspect_diff(bad_pytest_call)))
        bad_js = _diff("tools/a.test.mjs", [], ["test.skip('broken', () => {})"])
        self.assertTrue(any("skipped test" in f for f in guard_diff.inspect_diff(bad_js)))
        good_cond = _diff("tools/test_a.py", [], ["@unittest.skipIf(os.name == 'nt', 'posix only')", "def test_z(self): pass"])
        self.assertEqual(guard_diff.inspect_diff(good_cond), [])

    def test_silent_except_pass_flagged_but_explicit_handling_allowed(self):
        bad = _diff("tools/a.py", [], ["try:", "    work()", "except Exception: pass"])
        self.assertTrue(any("silent exception" in f for f in guard_diff.inspect_diff(bad)))
        good = _diff("tools/a.py", [], ["try:", "    work()", "except OSError as exc:", "    log(exc)"])
        self.assertEqual(guard_diff.inspect_diff(good), [])

    def test_blanket_suppressions_flagged_but_scoped_codes_allowed(self):
        for line in ("x = 1  # no" + "qa", "x = 1  # type: ig" + "nore", "// " + "@ts-ignore", "// eslint-" + "disable-next-line"):
            with self.subTest(line=line):
                d = _diff("tools/a.py", [], [line])
                self.assertTrue(any("blanket suppression" in f for f in guard_diff.inspect_diff(d)))
        scoped = _diff("tools/a.py", [], ["import mod  # no" + "qa: E402", "x: int = y  # type: ig" + "nore[arg-type]"])
        self.assertEqual(guard_diff.inspect_diff(scoped), [])

    def test_net_assertion_deletion_flagged(self):
        d = _diff("tools/test_a.py", ["assert a == 1", "assert b == 2", "assert c == 3"], ["assert a == 1"])
        self.assertTrue(any("net deletion of 2" in f for f in guard_diff.inspect_diff(d)))

    def test_markdown_docs_and_numeric_changes_not_ratcheted(self):
        doc_d = _diff("README.md", [], ["except: pass", "@unittest.skip", "# noqa"])
        self.assertEqual(guard_diff.inspect_diff(doc_d), [])
        num_d = _diff("tools/test_budget.py", ["MAX_ITEMS = 10"], ["MAX_ITEMS = 20"])
        self.assertEqual(guard_diff.inspect_diff(num_d), [])

    def test_commit_msg_justification_gate(self):
        self.assertFalse(guard_diff.has_justification("fix: stuff\n"))
        self.assertFalse(guard_diff.has_justification("fix: stuff\nCuts: too short\n"))
        self.assertTrue(guard_diff.has_justification("chore: prune dead\nCuts: retired legacy shim tests removed cleanly\n"))
        self.assertTrue(guard_diff.has_justification("fix: edge\nBypass: upstream harness bug tracked in issue #99\n"))

    def test_cli_blocks_and_unlocks_on_real_git_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            git = lambda *a: subprocess.run(["git", "-C", tmp, *a], check=True, capture_output=True, env=env)
            git("init", "-q")
            git("config", "user.email", "t@example.com")
            git("config", "user.name", "T")
            with open(os.path.join(tmp, "a.py"), "w", encoding="utf-8") as fh:
                fh.write("x = 1\n")
            git("add", "a.py")
            git("commit", "-qm", "init")
            with open(os.path.join(tmp, "a.py"), "w", encoding="utf-8") as fh:
                fh.write("try:\n    x = 1\nexcept: pass\n")
            git("add", "a.py")
            msg_bad = os.path.join(tmp, "msg_bad.txt")
            msg_ok = os.path.join(tmp, "msg_ok.txt")
            with open(msg_bad, "w", encoding="utf-8") as fh:
                fh.write("fix: quiet error\n")
            with open(msg_ok, "w", encoding="utf-8") as fh:
                fh.write("fix: quiet error\nBypass: intentional sentinel test for commit-msg hook\n")
            script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard_diff.py")
            r_bad = subprocess.run([sys.executable, script, "--root", tmp, "--msg-file", msg_bad], capture_output=True, env=env)
            r_ok = subprocess.run([sys.executable, script, "--root", tmp, "--msg-file", msg_ok], capture_output=True, env=env)
            self.assertEqual(r_bad.returncode, 1)
            self.assertEqual(r_ok.returncode, 0)


if __name__ == "__main__":
    unittest.main()
