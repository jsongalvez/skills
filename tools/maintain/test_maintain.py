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


if __name__ == "__main__":
    unittest.main()
