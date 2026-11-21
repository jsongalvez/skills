"""Tests for tools/refcheck/refcheck.py: protects pre-commit dead-pointer enforcement."""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refcheck  # noqa: E402


def _git(cwd: str, *args: str) -> None:
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True, text=True)


def _init_repo(root: str) -> None:
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test")


class RefcheckTests(unittest.TestCase):
    def test_path_tokens_filters_urls_globs_and_placeholders(self):
        line = "Read `own/orient/SKILL.md:10` and [doc](docs/guide.md#s1) not `https://a/b` or `own/*/SKILL.md` or `own/X/SKILL.md`"
        self.assertEqual(refcheck.path_tokens(line), ["own/orient/SKILL.md", "docs/guide.md"])

    def test_detects_missing_path_and_removed_skill_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            _init_repo(tmp)
            os.makedirs(os.path.join(tmp, "own/alpha"))
            os.makedirs(os.path.join(tmp, "own/beta"))
            with open(os.path.join(tmp, "own/alpha/SKILL.md"), "w") as f:
                f.write("---\nname: alpha\ndescription: A.\n---\n## 1. First\nCalls `beta`.\n")
            with open(os.path.join(tmp, "own/beta/SKILL.md"), "w") as f:
                f.write("---\nname: beta\ndescription: B.\n---\nSee `alpha` step 1.\n")
            _git(tmp, "add", ".")
            _git(tmp, "commit", "-qm", "init")

            # Add a dead path pointer -> must exit 1
            with open(os.path.join(tmp, "own/beta/SKILL.md"), "a") as f:
                f.write("Broken `own/missing/SKILL.md`.\n")
            _git(tmp, "add", "own/beta/SKILL.md")
            self.assertEqual(refcheck.main(["--root", tmp]), 1)

            # Fix dead path -> must exit 0
            with open(os.path.join(tmp, "own/beta/SKILL.md"), "w") as f:
                f.write("---\nname: beta\ndescription: B.\n---\nSee `alpha` step 1.\n")
            _git(tmp, "add", "own/beta/SKILL.md")
            self.assertEqual(refcheck.main(["--root", tmp]), 0)

    def test_step_findings_catches_missing_step_and_stale_backpointer(self):
        with tempfile.TemporaryDirectory() as tmp:
            _init_repo(tmp)
            os.makedirs(os.path.join(tmp, "own/alpha"))
            os.makedirs(os.path.join(tmp, "own/beta"))
            with open(os.path.join(tmp, "own/alpha/SKILL.md"), "w") as f:
                f.write("---\nname: alpha\ndescription: A.\n---\n## 1. First\nNo mention here.\n")
            with open(os.path.join(tmp, "own/beta/SKILL.md"), "w") as f:
                f.write("---\nname: beta\ndescription: B.\n---\nSee `alpha` step 1 and `alpha` step 9.\n")
            _git(tmp, "add", ".")
            repo = refcheck.Repo(tmp, None)
            findings = refcheck.step_findings(repo, repo.files())
            msgs = [m for _, _, m in findings]
            self.assertTrue(any("does not name `beta`" in m for m in msgs), msgs)
            self.assertTrue(any("has no step 9" in m for m in msgs), msgs)


if __name__ == "__main__":
    unittest.main()
