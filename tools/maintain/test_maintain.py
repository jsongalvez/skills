"""Tests for tools/maintain/{guard_diff,ratchet,compare,loose_ends,experiment_check,verify_report,verify_registry,rework,maintain}.py."""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS_ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import compare  # noqa: E402
import deps_graph  # noqa: E402
import experiment_check  # noqa: E402
import guard_diff  # noqa: E402
import loose_ends  # noqa: E402
import maintain  # noqa: E402
import ratchet  # noqa: E402
import rework  # noqa: E402
import verify_registry  # noqa: E402
import verify_report  # noqa: E402


def setUpModule() -> None:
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
    def test_catches_ceiling_raise_and_blanket_suppressions_and_silent_drops(self) -> None:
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
        for h in hits:
            self.assertIn("Fix:", h)

    def test_negative_controls_anti_skip_oxlint_and_protected_path_suppression(self) -> None:
        skip_diff = """--- a/tests/test_billing.py
+++ b/tests/test_billing.py
@@ -1,0 +2,4 @@
+@unittest.skip("flaky")
+def test_a(): pass
+it.skip("broken", () => {})
+xit("also skipped", () => {})
"""
        skip_hits = guard_diff.inspect_code(skip_diff)
        self.assertEqual(len(skip_hits), 3, skip_hits)
        for h in skip_hits:
            self.assertIn("Fix:", h)

        # oxlint-disable without reason or with filler reason fails; concrete reason passes outside protected paths
        bad_ox = """--- a/src/ui.ts
+++ b/src/ui.ts
@@ -1,0 +2,2 @@
+// oxlint-disable-next-line no-explicit-any
+// oxlint-disable-next-line no-explicit-any -- todo
"""
        ox_hits = guard_diff.inspect_code(bad_ox)
        self.assertEqual(len(ox_hits), 2, ox_hits)
        for h in ox_hits:
            self.assertIn("Fix:", h)

        ok_ox = """--- a/src/ui.ts
+++ b/src/ui.ts
@@ -1,0 +2,1 @@
+// oxlint-disable-next-line no-explicit-any -- external SDK callback lacks strict type
"""
        self.assertEqual(guard_diff.inspect_code(ok_ox), [])

        # Even a reasoned or scoped suppression is hard-blocked on a protected/golden path
        prot_diff = """--- a/src/billing/charge.py
+++ b/src/billing/charge.py
@@ -1,0 +2,2 @@
+x = raw()  # type: ignore[arg-type]
+// oxlint-disable-next-line no-explicit-any -- external SDK callback lacks strict type
"""
        prot_hits = guard_diff.inspect_code(prot_diff, protected_patterns=["src/billing/*"])
        self.assertEqual(len(prot_hits), 2, prot_hits)
        self.assertTrue(all("protected/golden path" in h and "Fix:" in h for h in prot_hits))

    def test_allows_scoped_noqa_skipif_and_clean_changes(self) -> None:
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

    def test_justification_and_criterion_lock(self) -> None:
        self.assertFalse(guard_diff.has_justification("fix stuff\n\nBypass: ok\n"))
        self.assertTrue(guard_diff.has_justification("prune\n\nCuts: removed 2 obsolete fixtures per owner\n"))
        edited = """--- a/evals/cases/x.md
+++ b/evals/cases/x.md
@@ -4,1 +4,1 @@
-criterion: old strict rule
+criterion: weaker rule
"""
        hits = guard_diff.inspect_criterion(edited)
        self.assertEqual(len(hits), 1)
        self.assertIn("Fix:", hits[0])
        self.assertFalse(guard_diff.has_criterion_justification("Bypass: long enough code bypass reason"))
        self.assertTrue(guard_diff.has_criterion_justification("Criterion-Change: fix broken rubric condition"))


class RatchetTests(unittest.TestCase):
    def test_corpus_ratchets_metric_command_and_compact_gap_ranking(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            os.makedirs(os.path.join(td, "own", "a"))
            os.makedirs(os.path.join(td, "own", "b"))
            with open(os.path.join(td, "own", "a", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("one two three four five\n")
            with open(os.path.join(td, "own", "b", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("six seven eight\n")
            cfg = os.path.join(td, ".maintain-ratchet.json")
            with open(cfg, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "metrics": {
                            "total_own_skills": {"kind": "dir_count", "glob": "own/*/SKILL.md", "max": 2, "target": 1},
                            "total_own_words": {"kind": "glob_words", "glob": "own/*/SKILL.md", "max": 10, "target": 4},
                            "custom_latency": {
                                "kind": "metric_command",
                                "command": [sys.executable, "-c", 'print("latency api 12 target 5 note \\"p50 ms\\"")'],
                                "metric": "latency",
                                "max": 15,
                                "target": 5,
                            },
                        }
                    },
                    fh,
                )
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "init")

            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = ratchet.main(["--root", td, "--compact"])
            self.assertEqual(rc, 0)
            lines = out.getvalue().strip().splitlines()
            self.assertIn("baseline", lines[0])
            self.assertIn("target", lines[0])
            # Largest gap-to-target (custom_latency: +7) ranks before total_own_words (+4) and total_own_skills (+1)
            self.assertTrue(lines[1].startswith("custom_latency"))
            self.assertTrue(lines[2].startswith("total_own_words"))
            self.assertTrue(lines[3].startswith("total_own_skills"))

            # Exceeding corpus skill ceiling blocks
            os.makedirs(os.path.join(td, "own", "c"))
            with open(os.path.join(td, "own", "c", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("nine\n")
            git(td, "add", "own/c/SKILL.md")
            self.assertEqual(ratchet.main(["--root", td]), 1)

    def test_max_file_words_and_frontmatter_words(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            os.makedirs(os.path.join(td, "own", "a"))
            os.makedirs(os.path.join(td, "own", "b"))
            with open(os.path.join(td, "own", "a", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: a\ndescription: alpha beta\n  gamma\n---\nbody words here\n")
            with open(os.path.join(td, "own", "b", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: b\ndescription: >+\n  delta\n  ---\n  epsilon\n---\nonly one\n")
            cfg = os.path.join(td, ".maintain-ratchet.json")
            with open(cfg, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "metrics": {
                            "max_skill_words": {"kind": "max_file_words", "glob": "own/*/SKILL.md", "max": 14, "target": 10},
                            "catalog_desc": {"kind": "frontmatter_words", "glob": "own/*/SKILL.md", "key": "description", "max": 6, "target": 6},
                        }
                    },
                    fh,
                )
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "init")
            self.assertEqual(ratchet.main(["--root", td]), 0)
            # Multiline plain scalar growth breaches catalog_desc even if workdir config is relaxed unstaged
            with open(os.path.join(td, "own", "a", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: a\ndescription: alpha beta\n  gamma extra\n---\nbody words here\n")
            git(td, "add", "own/a/SKILL.md")
            with open(cfg, "w", encoding="utf-8") as fh:
                json.dump({"metrics": {"catalog_desc": {"kind": "frontmatter_words", "glob": "own/*/SKILL.md", "key": "description", "max": 999}}}, fh)
            self.assertEqual(ratchet.main(["--root", td]), 1)
            # Restoring description and exceeding max_skill_words blocks
            with open(os.path.join(td, "own", "a", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: a\ndescription: alpha beta\n  gamma\n---\n" + "word " * 20 + "\n")
            git(td, "add", "own/a/SKILL.md")
            self.assertEqual(ratchet.main(["--root", td]), 1)


class CompareAndCLIsTests(unittest.TestCase):
    def test_compare_head_aa_and_cleans_tmp_on_success_and_crash(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            bench = os.path.join(td, "bench.py")
            with open(bench, "w", encoding="utf-8") as fh:
                fh.write('print("score main 100")\n')
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "init")

            res = compare.run_compare(td, "HEAD", f"{sys.executable} bench.py", pairs=4, metric="score")
            self.assertEqual(res["delta_median"], 0.0)
            self.assertFalse(res["significant"])
            self.assertFalse(os.path.exists(res["clone_dir"]))
            self.assertEqual([r["order"] for r in res["pair_results"]], ["base_first", "cand_first", "base_first", "cand_first"])

            # Watch warning when measurement script changes
            with open(bench, "w", encoding="utf-8") as fh:
                fh.write('print("score main 90")\n')
            res2 = compare.run_compare(td, "HEAD", f"{sys.executable} bench.py", pairs=2, metric="score", watch=["bench.py"])
            self.assertTrue(any("bench.py" in w for w in res2["warnings"]))
            self.assertFalse(os.path.exists(res2["clone_dir"]))

            # Cleanup even when command crashes
            before = set(os.listdir("/tmp"))
            with self.assertRaises(RuntimeError):
                compare.run_compare(td, "HEAD", f"{sys.executable} -c 'import sys; sys.exit(2)'", pairs=2)
            after = set(os.listdir("/tmp"))
            leaked = [x for x in (after - before) if x.startswith("skills-compare-")]
            self.assertEqual(leaked, [])

    def test_loose_ends_detects_dirty_files_and_clean_repo(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            f = os.path.join(td, "a.py")
            with open(f, "w", encoding="utf-8") as fh:
                fh.write("x = 1\n")
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "init")
            clean = loose_ends.scan_loose_ends(td, wd_state_dir=os.path.join(td, "no-wd"))
            self.assertTrue(clean["clean"])
            with open(f, "w", encoding="utf-8") as fh:
                fh.write("x = 2\n")
            dirty = loose_ends.scan_loose_ends(td, wd_state_dir=os.path.join(td, "no-wd"))
            self.assertFalse(dirty["clean"])
            self.assertEqual(len(dirty["dirty_files"]), 1)

    def test_loose_ends_plan_promise_audit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            plan = os.path.join(td, "plan.md")
            with open(plan, "w", encoding="utf-8") as fh:
                fh.write(
                    "# Plan\n"
                    "- [x] Wave 1 complete\n"
                    "- [ ] Verify the client used the new parser\n"
                    "1. [ ] Verify the parser\n"
                    "- [ ] Wave 4 — DROPPED: superseded\n"
                    "OPEN: audit research skill\n"
                    "NEXT: push — LANDED: abc123\n"
                )
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "init")
            res = loose_ends.scan_loose_ends(td, wd_state_dir=os.path.join(td, "no-wd"), plan_files=["plan.md"])
            self.assertFalse(res["clean"])
            self.assertEqual(len(res["open_promises"]), 3)
            self.assertIn("used the new parser", res["open_promises"][0]["text"])
            self.assertIn("Verify the parser", res["open_promises"][1]["text"])
            self.assertIn("audit research skill", res["open_promises"][2]["text"])

    def test_experiment_check_validates_closed_verdicts_and_rule_out_n(self) -> None:
        ok = {
            "verdict": "rule_out",
            "n": 2,
            "units": ["unit-1", "unit-2"],
            "isolates": "single",
            "exposure": {"calls": 10, "usd": 0.0},
            "reopen_if": "new model release changes failure rate",
        }
        self.assertEqual(experiment_check.validate_experiment(ok), [])

        bad = {
            "verdict": "rule_out",
            "n": 1,
            "isolates": "mixed",
            "exposure": {},
            "reopen_if": "",
        }
        errs = experiment_check.validate_experiment(bad)
        self.assertGreaterEqual(len(errs), 4)
        self.assertTrue(all("Fix:" in e for e in errs))

        bad_vc = {
            "verdict": "stop_spend",
            "sub_reason": "vehicle-ceiling",
            "isolates": "single",
            "exposure": {"calls": 4},
            "reopen_if": "model upgrades",
        }
        errs_vc = experiment_check.validate_experiment(bad_vc)
        self.assertTrue(any("model" in e for e in errs_vc))
        self.assertTrue(any("repro" in e for e in errs_vc))

    def test_verify_report_catches_misquoted_numbers_and_passes_truth(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = os.path.join(td, "base.jsonl")
            cand = os.path.join(td, "cand.jsonl")
            with open(base, "w", encoding="utf-8") as fh:
                for v in ("PASS", "FAIL", "FAIL", "FAIL"):
                    fh.write(json.dumps({"case": "c", "skill": "s", "verdict": v}) + "\n")
            with open(cand, "w", encoding="utf-8") as fh:
                for v in ("PASS", "PASS", "PASS", "FAIL"):
                    fh.write(json.dumps({"case": "c", "skill": "s", "verdict": v}) + "\n")

            b_stats = verify_report.summarize_jsonl([base])
            c_stats = verify_report.summarize_jsonl([cand])
            good_md = "Result: 3/4 PASS (75.0% PASS), +2 PASS (+50.0 pp) vs baseline 1/4 PASS."
            self.assertEqual(verify_report.verify_report_text(good_md, c_stats, b_stats), [])

            bad_md = "Result: 4/4 PASS (100.0% PASS), +3 PASS (+75.0 pp)."
            errs = verify_report.verify_report_text(bad_md, c_stats, b_stats)
            self.assertEqual(len(errs), 4, errs)
            self.assertTrue(all("Fix:" in e for e in errs))

    def test_verify_registry_maps_owner_files_and_runs_e2e_cmd(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            manifest_path = os.path.join(td, ".maintain-verify.json")
            with open(manifest_path, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "protected_paths": ["src/auth/*"],
                        "paths": [
                            {
                                "name": "billing",
                                "owner_files": ["src/billing/*.py"],
                                "spec": "specs/billing.tla",
                                "e2e_cmd": f"{sys.executable} -c 'import sys; sys.exit(0)'",
                            }
                        ],
                    },
                    fh,
                )
            manifest = verify_registry.load_manifest(td)
            self.assertEqual(verify_registry.match_changed_paths(["README.md"], manifest), [])
            matched = verify_registry.match_changed_paths(["src/billing/invoice.py"], manifest)
            self.assertEqual(len(matched), 1)
            self.assertEqual(matched[0]["name"], "billing")
            self.assertEqual(
                maintain.main(["verify-paths", "--root", td, "--files", "src/billing/invoice.py", "--run"]),
                0,
            )


class ReworkAndHooksTests(unittest.TestCase):
    def test_rework_attributes_origin_and_lists_bypass_trailer(self) -> None:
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
                "restore b after wrongly changing it\n\nBypass: override approved for hotfix test",
            )
            data = rework.scan_repo(td, last=10)
            self.assertEqual(len(data["rework"]), 1)
            self.assertEqual(data["rework"][0]["origins"][0][0], orig)
            self.assertEqual(len(data["bypasses"]), 1)

    def test_install_hooks_default_is_zero_footprint_local_in_dot_git(self) -> None:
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
            self.assertEqual(git(td, "status", "--porcelain").strip(), "")
            self.assertEqual(maintain.main(["install-hooks", "--check", td]), 0)
            self.assertEqual(ratchet.main(["--root", td]), 0)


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
