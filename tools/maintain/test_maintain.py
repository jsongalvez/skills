"""Tests for tools/maintain/{guard_diff,ratchet,rework,maintain}.py.

Protects the owner-confirmed pass bar (2026-11-21): catches safeguard weakenings,
ratchet regressions, rework attribution, and portable target-repo hook installation
without false alarms on clean commits or personal-path leaks.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS_ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import guard_diff  # noqa: E402
import maintain  # noqa: E402
import ratchet  # noqa: E402
import rework  # noqa: E402


def git(cwd: str, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", cwd, *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def init_repo(path: str) -> None:
    git(path, "init", "-q")
    git(path, "config", "user.email", "test@example.com")
    git(path, "config", "user.name", "Test")


class GuardDiffTests(unittest.TestCase):
    def test_catches_ceiling_raise_and_blanket_suppressions_and_silent_drops(self):
        diff = """--- a/src/test/kotlin/RouteQueryBudgetTest.kt
+++ b/src/test/kotlin/RouteQueryBudgetTest.kt
@@ -10,2 +10,2 @@
-    val ceiling = 4
+    val ceiling = 5
--- a/src/app.py
+++ b/src/app.py
@@ -1,0 +2,3 @@
+x = foo()  # noqa
+try: run()
+except Exception: pass
--- a/tests/test_app.py
+++ b/tests/test_app.py
@@ -5,3 +5,1 @@
-    assert a == 1
-    assert b == 2
+    @pytest.mark.skip
"""
        hits = guard_diff.inspect_diff(diff)
        joined = "\n".join(hits)
        self.assertIn("raised ceiling ceiling 4 -> 5", joined)
        self.assertIn("noqa", joined)
        self.assertIn("except Exception: pass", joined)
        self.assertIn("pytest.mark.skip", joined)
        self.assertIn("net deletion of 2 assertions/tests", joined)

    def test_allows_scoped_noqa_skipif_and_clean_changes(self):
        diff = """--- a/src/app.py
+++ b/src/app.py
@@ -1,1 +1,3 @@
 import sys
+import mod  # noqa: E402
+x = 1  # type: ignore[arg-type]
--- a/tests/test_app.py
+++ b/tests/test_app.py
@@ -1,0 +1,2 @@
+@pytest.mark.skipif(not HAS_DB, reason="optional integration test")
+def test_live(): assert True
--- a/docs/README.md
+++ b/docs/README.md
@@ -1,2 +1,0 @@
-assert something in prose
-assert another prose line
"""
        self.assertEqual(guard_diff.inspect_diff(diff), [])

    def test_justification_requires_concrete_reason(self):
        self.assertFalse(guard_diff.has_justification("fix stuff\n\nBypass: ok\n"))
        self.assertTrue(
            guard_diff.has_justification("prune tests\n\nCuts: removed 2 obsolete fixtures per owner 2026-11-21\n")
        )
        self.assertTrue(
            guard_diff.has_justification("raise ceiling\n\nBypass: owner approved +1 query for audit join\n")
        )


class RatchetTests(unittest.TestCase):
    def test_blocks_regression_and_tightens_on_update(self):
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            doc = os.path.join(td, "rules.md")
            cfg = os.path.join(td, ".maintain-ratchet.json")
            with open(doc, "w", encoding="utf-8") as fh:
                fh.write("- one two\n- three four\n")
            with open(cfg, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "metrics": {
                            "words": {"kind": "file_words", "path": "rules.md", "max": 6, "target": 4},
                            "bullets": {"kind": "file_bullets", "path": "rules.md", "max": 2, "target": 1},
                            "hacks": {"kind": "regex_count", "glob": "*.md", "pattern": "HACK", "max": 0},
                        }
                    },
                    fh,
                )
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "init")

            # Clean baseline passes
            self.assertEqual(ratchet.main(["--root", td]), 0)

            # Adding words + HACK regresses and blocks
            with open(doc, "w", encoding="utf-8") as fh:
                fh.write("- one two\n- three four\n- five HACK\n")
            git(td, "add", "rules.md")
            self.assertEqual(ratchet.main(["--root", td]), 1)

            # Trimming passes and --update tightens max downward
            with open(doc, "w", encoding="utf-8") as fh:
                fh.write("- one two\n")
            git(td, "add", "rules.md")
            self.assertEqual(ratchet.main(["--root", td, "--update"]), 0)
            with open(cfg, encoding="utf-8") as fh:
                updated = json.load(fh)
            self.assertEqual(updated["metrics"]["words"]["max"], 3)
            self.assertEqual(updated["metrics"]["bullets"]["max"], 1)

    def test_no_config_exits_zero(self):
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            with open(os.path.join(td, "a.py"), "w", encoding="utf-8") as fh:
                fh.write("x = 1\n")
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "init")
            self.assertEqual(ratchet.main(["--root", td]), 0)


class ReworkAndHooksTests(unittest.TestCase):
    def test_rework_attributes_origin_and_lists_bypass_trailer(self):
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            f = os.path.join(td, "app.py")
            with open(f, "w", encoding="utf-8") as fh:
                fh.write("a = 1\nb = 2\n")
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "initial app")
            orig = git(td, "rev-parse", "--short=7", "HEAD").strip()

            with open(f, "w", encoding="utf-8") as fh:
                fh.write("a = 1\nb = 3\n")
            git(td, "add", ".")
            git(
                td,
                "commit",
                "-q",
                "-m",
                "restore b after wrongly changing it\n\nBypass: temporary override approved for hotfix test",
            )

            data = rework.scan_repo(td, last=10)
            self.assertEqual(len(data["rework"]), 1)
            self.assertEqual(data["rework"][0]["origins"][0][0], orig)
            self.assertEqual(len(data["bypasses"]), 1)
            rendered = "\n".join(rework.render_section([td], last=10))
            self.assertIn(orig, rendered)
            self.assertIn("Bypass:", rendered)

            # End-to-end digest.py --repo integration
            log_file = os.path.join(td, "sess.jsonl")
            with open(log_file, "w", encoding="utf-8") as fh:
                fh.write("")
            out = subprocess.run(
                [
                    sys.executable,
                    os.path.join(SKILLS_ROOT, "own", "retrospective", "scripts", "digest.py"),
                    "--since", "2020-01-01T00:00:00Z",
                    "--until", "2099-01-01T00:00:00Z",
                    "--repo", td,
                    log_file,
                ],
                capture_output=True,
                text=True,
                check=True,
            ).stdout
            self.assertIn("## Rework & bypasses", out)
            self.assertIn(orig, out)

    def test_install_hooks_is_portable_non_destructive_and_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            os.makedirs(os.path.join(td, ".githooks"))
            pre = os.path.join(td, ".githooks", "pre-commit")
            with open(pre, "w", encoding="utf-8") as fh:
                fh.write("#!/usr/bin/env bash\necho existing-check\n")

            self.assertEqual(maintain.main(["install-hooks", td]), 0)
            # Re-running must be idempotent and keep existing hook content
            self.assertEqual(maintain.main(["install-hooks", td]), 0)

            with open(pre, encoding="utf-8") as fh:
                pre_txt = fh.read()
            with open(os.path.join(td, ".githooks", "commit-msg"), encoding="utf-8") as fh:
                msg_txt = fh.read()
            self.assertIn("echo existing-check", pre_txt)
            self.assertEqual(pre_txt.count(maintain.MARKER_START), 1)
            self.assertIn("command -v skills-maintain", pre_txt)
            self.assertIn("skills-maintain guard --msg-file", msg_txt)
            # Zero personal paths leaked into target repo hooks
            self.assertNotIn("/home/", pre_txt)
            self.assertNotIn("/home/", msg_txt)
            self.assertEqual(git(td, "config", "--get", "core.hooksPath").strip(), ".githooks")

    def test_install_hooks_preserves_existing_local_git_hooks(self):
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            local_pre = os.path.join(td, ".git", "hooks", "pre-commit")
            with open(local_pre, "w", encoding="utf-8") as fh:
                fh.write("#!/bin/sh\necho local-gitleaks\n")

            self.assertEqual(maintain.main(["install-hooks", td]), 0)
            with open(local_pre, encoding="utf-8") as fh:
                pre_txt = fh.read()
            self.assertIn("echo local-gitleaks", pre_txt)
            self.assertIn("skills-maintain ratchet", pre_txt)
            self.assertTrue(os.path.isfile(os.path.join(td, ".git", "hooks", "commit-msg")))
            # Must NOT shadow .git/hooks by setting core.hooksPath
            res = subprocess.run(["git", "-C", td, "config", "--get", "core.hooksPath"], capture_output=True)
            self.assertNotEqual(res.returncode, 0)


if __name__ == "__main__":
    unittest.main()
