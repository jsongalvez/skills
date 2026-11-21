"""Tests for tools/drift/drift.py: protects decompose-staleness and unlanded-GO tracking."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drift  # noqa: E402


def _git(cwd: str, *args: str) -> str:
    return subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True, text=True).stdout.strip()


class DriftTests(unittest.TestCase):
    def test_unlanded_flags_open_go_and_ignores_closed_or_committed(self):
        with tempfile.TemporaryDirectory() as work:
            repo = os.path.join(work, "skills")
            tries = os.path.join(work, "tries", "sample")
            os.makedirs(repo)
            os.makedirs(tries)
            _git(repo, "init", "-q")
            _git(repo, "config", "user.email", "t@example.com")
            _git(repo, "config", "user.name", "T")
            with open(os.path.join(repo, "README.md"), "w") as f:
                f.write("hi\n")
            _git(repo, "add", ".")
            _git(repo, "commit", "-qm", "init")
            sha = _git(repo, "rev-parse", "--short=7", "HEAD")

            pf = os.path.join(tries, "pathfinder.md")
            with open(pf, "w") as f:
                f.write(
                    f"- O1 open option: GO\n"
                    f"- O2 parked option: GO\n"
                    f"- O3 shipped option: GO\n"
                    f"O2 parked after test.\n"
                    f"O3 landed in {sha}.\n"
                )
            with mock.patch.object(drift, "WORK", work):
                items = drift.unlanded()
            self.assertEqual(len(items), 1)
            self.assertIn("O1", items[0])

    def test_stale_counts_word_diff_and_added_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            _git(tmp, "init", "-q")
            _git(tmp, "config", "user.email", "t@example.com")
            _git(tmp, "config", "user.name", "T")
            os.makedirs(os.path.join(tmp, "own/a"))
            with open(os.path.join(tmp, "own/a/SKILL.md"), "w") as f:
                f.write("one two three\n")
            _git(tmp, "add", ".")
            _git(tmp, "commit", "-qm", "c1")
            sha = _git(tmp, "rev-parse", "--short=7", "HEAD")

            os.makedirs(os.path.join(tmp, "own/b"))
            with open(os.path.join(tmp, "own/b/SKILL.md"), "w") as f:
                f.write("four five six seven\n")
            _git(tmp, "add", ".")
            _git(tmp, "commit", "-qm", "c2")

            rep = os.path.join(tmp, "report.md")
            with open(rep, "w") as f:
                f.write(f"Covered: skills {sha}\n")
            with mock.patch.object(drift, "SKILLS", tmp), mock.patch.object(drift, "REPORT", rep):
                got_sha, words, moved = drift.stale()
            self.assertEqual(got_sha, sha)
            self.assertGreaterEqual(words, 4)
            self.assertEqual(moved, ["+b"])


if __name__ == "__main__":
    unittest.main()
