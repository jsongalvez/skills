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
import deps_graph  # noqa: E402
import guard_diff  # noqa: E402
import maintain  # noqa: E402
import ratchet  # noqa: E402
import rework  # noqa: E402


def setUpModule() -> None:
    # The hook blocks dispatch to an installed CLI; pin it so --check verdicts do not depend on this host.
    maintain.find_cli = lambda: "/bin/true"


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

    def test_criterion_lock_blocks_existing_edits_spoofed_headers_and_wrong_trailers(self):
        new_case = """--- /dev/null
+++ b/evals/cases/brand-new.md
@@ -0,0 +1,2 @@
+id: brand-new
+criterion: brand new rule
"""
        self.assertEqual(guard_diff.inspect_criterion(new_case), [])

        edited = """--- a/evals/cases/x.md
+++ b/evals/cases/x.md
@@ -4,1 +4,1 @@
-criterion: old strict rule
+criterion: weaker rule
"""
        self.assertEqual(len(guard_diff.inspect_criterion(edited)), 1)

        spoofed = """--- a/evals/cases/x.md
+++ b/evals/cases/x.md
@@ -1,2 +1,3 @@
+++ b/README.md
-criterion: old strict rule
+criterion: weaker rule
"""
        self.assertEqual(len(guard_diff.inspect_criterion(spoofed)), 1)

        self.assertFalse(guard_diff.has_criterion_justification("Bypass: long enough code bypass reason"))
        self.assertFalse(guard_diff.has_criterion_justification("Criterion-Change:\nBypass: long enough reason here"))
        self.assertTrue(guard_diff.has_criterion_justification("Criterion-Change: fix broken rubric condition"))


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
            self.assertIn('"$SM" guard --msg-file', msg_txt)
            # Zero personal paths leaked into target repo hooks
            self.assertNotIn("/home/", pre_txt)
            self.assertNotIn("/home/", msg_txt)
            self.assertEqual(git(td, "config", "--get", "core.hooksPath").strip(), ".githooks")

    def test_install_hooks_default_is_zero_footprint_local_in_dot_git(self):
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            pkg = os.path.join(td, "src", "demo")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "__init__.py"), "w", encoding="utf-8") as fh:
                fh.write("")
            with open(os.path.join(pkg, "a.py"), "w", encoding="utf-8") as fh:
                fh.write("X = 1\n")
            with open(os.path.join(pkg, "b.py"), "w", encoding="utf-8") as fh:
                fh.write("from demo import a\n")
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "clean init")

            self.assertEqual(maintain.main(["install-hooks", "--check", td]), 1)
            self.assertEqual(maintain.main(["install-hooks", td]), 0)
            # Zero files added to the working tree (safe for third-party/OSS repos!)
            self.assertEqual(git(td, "status", "--porcelain").strip(), "")
            self.assertTrue(os.path.isfile(os.path.join(td, ".git", "skills-maintain-ratchet.json")))
            self.assertFalse(os.path.exists(os.path.join(td, ".maintain-ratchet.json")))
            self.assertFalse(os.path.exists(os.path.join(td, ".githooks")))
            self.assertEqual(maintain.main(["install-hooks", "--check", td]), 0)
            self.assertEqual(ratchet.main(["--root", td]), 0)

            # Introducing a cycle blocks even in zero-footprint local mode
            with open(os.path.join(pkg, "a.py"), "w", encoding="utf-8") as fh:
                fh.write("from demo import b\n")
            git(td, "add", "src/demo/a.py")
            self.assertEqual(ratchet.main(["--root", td]), 1)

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
            self.assertIn('"$SM" ratchet', pre_txt)
            self.assertTrue(os.path.isfile(os.path.join(td, ".git", "hooks", "commit-msg")))
            # Must NOT shadow .git/hooks by setting core.hooksPath
            res = subprocess.run(["git", "-C", td, "config", "--get", "core.hooksPath"], capture_output=True)
            self.assertNotEqual(res.returncode, 0)


class SetupCheckTests(unittest.TestCase):
    """Retro 2026-11-30 N30-2: setup was reported as enforcement after a wrapper dropped --check's status."""

    def _wired(self, td: str) -> None:
        init_repo(td)
        self.assertEqual(maintain.main(["install-hooks", "--no-ratchet", td]), 0)

    def test_success_line_says_setup_only(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as td:
            self._wired(td)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(maintain.main(["install-hooks", "--check", "--no-ratchet", td]), 0)
            self.assertIn("setup only, no refused commit observed", out.getvalue())

    def test_non_executable_hook_or_missing_cli_is_incomplete(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as td:
            self._wired(td)
            hook = os.path.join(td, ".git", "hooks", "pre-commit")
            os.chmod(hook, 0o644)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(maintain.main(["install-hooks", "--check", "--no-ratchet", td]), 1)
            self.assertIn("pre-commit (not executable", out.getvalue())
            os.chmod(hook, 0o755)
            saved, maintain.find_cli = maintain.find_cli, lambda: ""
            try:
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(maintain.main(["install-hooks", "--check", "--no-ratchet", td]), 1)
            finally:
                maintain.find_cli = saved
            self.assertIn("setup INCOMPLETE", out.getvalue())
            self.assertIn("skills-maintain not on PATH", out.getvalue())


class DepsGraphTests(unittest.TestCase):
    def test_python_diagonal_lower_triangular_and_coupled_with_type_checking(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = os.path.join(td, "src", "app")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "__init__.py"), "w", encoding="utf-8") as fh:
                fh.write("")
            with open(os.path.join(pkg, "a.py"), "w", encoding="utf-8") as fh:
                fh.write("x = 1\n")
            with open(os.path.join(pkg, "b.py"), "w", encoding="utf-8") as fh:
                fh.write("y = 2\n")
            src = deps_graph.DirFileSource(td)

            diag = deps_graph.analyze(src, subpath="src/app")
            self.assertEqual(diag["verdict"], "DIAGONAL")
            self.assertEqual(diag["sccs"], [])

            # Make lower-triangular DAG with TYPE_CHECKING back-ref (ignored by default)
            with open(os.path.join(pkg, "a.py"), "w", encoding="utf-8") as fh:
                fh.write("from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from app import b\n")
            with open(os.path.join(pkg, "b.py"), "w", encoding="utf-8") as fh:
                fh.write("from app import a\n")
            lt = deps_graph.analyze(deps_graph.DirFileSource(td), subpath="src/app")
            self.assertEqual(lt["verdict"], "LOWER-TRIANGULAR")
            self.assertEqual(lt["sccs"], [])
            self.assertGreaterEqual(len(lt["layers"]), 2)

            # Including TYPE_CHECKING surfaces the cycle
            tc = deps_graph.analyze(deps_graph.DirFileSource(td), subpath="src/app", include_type_checking=True)
            self.assertEqual(tc["verdict"], "COUPLED")
            self.assertEqual(tc["sccs"], [["app.a", "app.b"]])

            # Lazy runtime cycle: caught by default, skipped by top_level_only
            with open(os.path.join(pkg, "a.py"), "w", encoding="utf-8") as fh:
                fh.write("def run():\n    from app import b\n    return b\n")
            lazy = deps_graph.analyze(deps_graph.DirFileSource(td), subpath="src/app")
            self.assertEqual(lazy["verdict"], "COUPLED")
            self.assertEqual(len(lazy["cycle_edges"]), 2)
            top = deps_graph.analyze(deps_graph.DirFileSource(td), subpath="src/app", top_level_only=True)
            self.assertEqual(top["verdict"], "LOWER-TRIANGULAR")

    def test_js_kotlin_go_ignore_comments_and_catch_real_cycles(self):
        with tempfile.TemporaryDirectory() as td:
            # JS/TS/Svelte
            web = os.path.join(td, "web")
            os.makedirs(web)
            with open(os.path.join(web, "a.ts"), "w", encoding="utf-8") as fh:
                fh.write("// import { b } from './b'\nexport const a = 1;\n")
            with open(os.path.join(web, "b.ts"), "w", encoding="utf-8") as fh:
                fh.write("import { a } from './a';\nexport const b = a;\n")
            r_clean = deps_graph.analyze(deps_graph.DirFileSource(td), subpath="web")
            self.assertEqual(r_clean["verdict"], "LOWER-TRIANGULAR")
            with open(os.path.join(web, "a.ts"), "w", encoding="utf-8") as fh:
                fh.write("import { b } from './b';\nexport const a = b;\n")
            r_cyc = deps_graph.analyze(deps_graph.DirFileSource(td), subpath="web")
            self.assertEqual(r_cyc["verdict"], "COUPLED")
            self.assertEqual(r_cyc["sccs"], [["a.ts", "b.ts"]])

            # Kotlin with composition-root exclude
            kt = os.path.join(td, "kt")
            os.makedirs(kt)
            with open(os.path.join(kt, "A.kt"), "w", encoding="utf-8") as fh:
                fh.write("package com.acme.core\nimport com.acme.api.Handler\nclass A\n")
            with open(os.path.join(kt, "B.kt"), "w", encoding="utf-8") as fh:
                fh.write("package com.acme.api\nimport com.acme.core.A\nclass Handler\n")
            with open(os.path.join(kt, "Main.kt"), "w", encoding="utf-8") as fh:
                fh.write("package com.acme.app\nimport com.acme.api.Handler\nimport com.acme.core.A\n")
            r_kt = deps_graph.analyze(deps_graph.DirFileSource(td), subpath="kt", excludes=["app"])
            self.assertEqual(r_kt["verdict"], "COUPLED")
            self.assertEqual(r_kt["sccs"], [["api", "core"]])

            # Go internal package cycle
            go_root = os.path.join(td, "goapp")
            os.makedirs(os.path.join(go_root, "p1"))
            os.makedirs(os.path.join(go_root, "p2"))
            with open(os.path.join(go_root, "go.mod"), "w", encoding="utf-8") as fh:
                fh.write("module example.com/demo\n\ngo 1.22\n")
            with open(os.path.join(go_root, "p1", "p1.go"), "w", encoding="utf-8") as fh:
                fh.write('package p1\nimport "example.com/demo/p2"\n')
            with open(os.path.join(go_root, "p2", "p2.go"), "w", encoding="utf-8") as fh:
                fh.write('package p2\nimport (\n\t"fmt"\n\t"example.com/demo/p1"\n)\n')
            r_go = deps_graph.analyze(deps_graph.DirFileSource(go_root))
            self.assertEqual(r_go["verdict"], "COUPLED")
            self.assertEqual(r_go["sccs"], [["p1", "p2"]])

    def test_ratchet_import_cycles_and_forbidden_imports_and_cli(self):
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            pkg = os.path.join(td, "pkg")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "__init__.py"), "w", encoding="utf-8") as fh:
                fh.write("")
            with open(os.path.join(pkg, "domain.py"), "w", encoding="utf-8") as fh:
                fh.write("VAL = 1\n")
            with open(os.path.join(pkg, "api.py"), "w", encoding="utf-8") as fh:
                fh.write("from pkg import domain\n")
            cfg = os.path.join(td, ".maintain-ratchet.json")
            with open(cfg, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "metrics": {
                            "cycles": {
                                "kind": "import_cycles",
                                "subpath": "pkg",
                                "count_by": "edges",
                                "max": 0,
                                "target": 0,
                            },
                            "layer_rules": {
                                "kind": "forbidden_imports",
                                "subpath": "pkg",
                                "forbid": [["pkg.domain*", "pkg.api*"]],
                                "max": 0,
                                "target": 0,
                            },
                        }
                    },
                    fh,
                )
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "clean dag")
            self.assertEqual(ratchet.main(["--root", td]), 0)
            self.assertEqual(maintain.main(["graph", td, "--subpath", "pkg", "--fail-on-cycles"]), 0)

            # Introduce cycle + forbidden domain -> api back-edge in staged index
            with open(os.path.join(pkg, "domain.py"), "w", encoding="utf-8") as fh:
                fh.write("from pkg import api\n")
            git(td, "add", "pkg/domain.py")
            self.assertEqual(ratchet.main(["--root", td]), 1)
            self.assertEqual(
                maintain.main(["graph", td, "--subpath", "pkg", "--fail-on-cycles", "--forbid", "pkg.domain*:pkg.api*", "--fail-on-forbidden"]),
                1,
            )

            # Ratchet downward tightening test when starting from existing debt
            with open(cfg, "w", encoding="utf-8") as fh:
                json.dump(
                    {"metrics": {"cycles": {"kind": "import_cycles", "subpath": "pkg", "count_by": "edges", "max": 2, "target": 0}}},
                    fh,
                )
            git(td, "add", ".maintain-ratchet.json")
            self.assertEqual(ratchet.main(["--root", td]), 0)
            with open(os.path.join(pkg, "domain.py"), "w", encoding="utf-8") as fh:
                fh.write("VAL = 1\n")
            git(td, "add", "pkg/domain.py")
            self.assertEqual(ratchet.main(["--root", td, "--update"]), 0)
            with open(cfg, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["metrics"]["cycles"]["max"], 0)

    def test_install_hooks_auto_seeds_ratchet_and_never_clobbers_existing(self):
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            pkg = os.path.join(td, "src", "demo")
            os.makedirs(pkg)
            with open(os.path.join(pkg, "__init__.py"), "w", encoding="utf-8") as fh:
                fh.write("")
            with open(os.path.join(pkg, "a.py"), "w", encoding="utf-8") as fh:
                fh.write("X = 1\n")
            with open(os.path.join(pkg, "b.py"), "w", encoding="utf-8") as fh:
                fh.write("from demo import a\n")
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "clean init")

            # --no-ratchet skips creating .maintain-ratchet.json; --check flags missing ratchet
            self.assertEqual(maintain.main(["install-hooks", "--check", td]), 1)
            self.assertEqual(maintain.main(["install-hooks", "--tracked", "--no-ratchet", td]), 0)
            cfg_path = os.path.join(td, ".maintain-ratchet.json")
            self.assertFalse(os.path.exists(cfg_path))
            self.assertEqual(maintain.main(["install-hooks", "--check", td]), 1)
            self.assertEqual(maintain.main(["install-hooks", "--check", "--no-ratchet", td]), 0)

            # --tracked auto-seeds tracked .maintain-ratchet.json at max=0; --check now passes
            self.assertEqual(maintain.main(["install-hooks", "--tracked", td]), 0)
            self.assertEqual(maintain.main(["install-hooks", "--check", td]), 0)
            self.assertTrue(os.path.exists(cfg_path))
            with open(cfg_path, encoding="utf-8") as fh:
                cfg = json.load(fh)
            self.assertEqual(cfg["metrics"]["src_demo_cycles"]["max"], 0)
            self.assertEqual(ratchet.main(["--root", td]), 0)

            # Introducing a cycle now blocks immediately
            with open(os.path.join(pkg, "a.py"), "w", encoding="utf-8") as fh:
                fh.write("from demo import b\n")
            git(td, "add", "src/demo/a.py")
            self.assertEqual(ratchet.main(["--root", td]), 1)

            # Existing .maintain-ratchet.json is never overwritten on rerun
            with open(cfg_path, "w", encoding="utf-8") as fh:
                json.dump({"metrics": {"custom": {"kind": "file_words", "path": "src/demo/b.py", "max": 99}}}, fh)
            self.assertEqual(maintain.main(["install-hooks", td]), 0)
            with open(cfg_path, encoding="utf-8") as fh:
                self.assertIn("custom", json.load(fh)["metrics"])


if __name__ == "__main__":
    unittest.main()
