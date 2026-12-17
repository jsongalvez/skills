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

    def test_rendered_routing_chars_catches_single_long_token(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            os.makedirs(os.path.join(td, "own", "principles"))
            os.makedirs(os.path.join(td, "own", "a"))
            with open(os.path.join(td, "own", "principles", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: principles\ndescription: router\n---\n# Router\nShort.\n")
            with open(os.path.join(td, "own", "a", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: a\ndescription: short\n---\nBody.\n")
            cfg = os.path.join(td, ".maintain-ratchet.json")
            with open(cfg, "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "metrics": {
                            "routing_chars": {
                                "kind": "rendered_routing_chars",
                                "router_path": "own/principles/SKILL.md",
                                "glob": "own/*/SKILL.md",
                                "max": 200,
                                "target": 150,
                            }
                        }
                    },
                    fh,
                )
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "init")
            self.assertEqual(ratchet.main(["--root", td]), 0)
            # A 1-word 500-char description breaches rendered_routing_chars even though word count stays 1
            with open(os.path.join(td, "own", "a", "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write(f"---\nname: a\ndescription: {'x' * 500}\n---\nBody.\n")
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

    # ------------------------------------------------ Issue #20: evidence-derived closeout collector

    def _assert_actionable(self, items: list) -> None:
        for item in items:
            self.assertTrue(item.get("holder"), item)
            self.assertTrue(item.get("next_action"), item)
            self.assertIsInstance(item.get("provenance"), dict, item)
            self.assertNotIn("restart", item["next_action"].replace("do not restart", "").replace("no restart", ""))

    def test_loose_ends_unavailable_plan_is_unknown_never_clean(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            git(td, "commit", "-q", "--allow-empty", "-m", "init")
            res = loose_ends.scan_loose_ends(td, wd_state_dir=os.path.join(td, "no-wd"), plan_files=["gone-plan.md"])
            self.assertFalse(res["clean"])
            self.assertEqual([p["status"] for p in res["open_promises"]], ["UNKNOWN"])
            self._assert_actionable(res["unresolved"])
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = loose_ends.main([td, "--wd-state-dir", os.path.join(td, "no-wd"), "--plan", "gone-plan.md", "--fail-on-open"])
            self.assertEqual(rc, 1)
            self.assertIn("[UNKNOWN] plan_promise: gone-plan.md:0", buf.getvalue())

    def test_loose_ends_unrelated_stash_is_info_but_session_stash_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            init_repo(td)
            with open(os.path.join(td, "a.txt"), "w", encoding="utf-8") as fh:
                fh.write("1\n")
            git(td, "add", ".")
            git(td, "commit", "-q", "-m", "init")
            main_branch = git(td, "symbolic-ref", "--short", "HEAD").strip()
            git(td, "checkout", "-q", "-b", "other")
            with open(os.path.join(td, "a.txt"), "w", encoding="utf-8") as fh:
                fh.write("other work\n")
            git(td, "stash", "push", "-q", "-m", "unrelated experiment")
            git(td, "checkout", "-q", main_branch)
            with open(os.path.join(td, "plan.md"), "w", encoding="utf-8") as fh:
                fh.write("- [ ] Ship the session fix\n")
            git(td, "add", "plan.md")
            git(td, "commit", "-q", "-m", "plan")
            wd = os.path.join(td, "no-wd")

            bare = loose_ends.scan_loose_ends(td, wd_state_dir=wd)
            self.assertTrue(bare["clean"], bare["unresolved"])
            self.assertEqual(bare["stashes"], [])
            self.assertEqual(len(bare["unrelated_stashes"]), 1)
            self.assertEqual(bare["unrelated_stashes"][0]["branch"], "other")

            res = loose_ends.scan_loose_ends(td, wd_state_dir=wd, plan_files=["plan.md"])
            self.assertFalse(res["clean"])
            self.assertEqual([u["kind"] for u in res["unresolved"]], ["plan_promise"])
            self.assertIn("Ship the session fix", res["open_promises"][0]["text"])

            flagged = loose_ends.scan_loose_ends(td, wd_state_dir=wd, flagged_stashes=["unrelated experiment"])
            self.assertFalse(flagged["clean"])
            self.assertEqual(flagged["stashes"][0]["provenance"]["why_relevant"], ["flagged"])
            touched = loose_ends.scan_loose_ends(td, wd_state_dir=wd, session_paths=["a.txt"])
            self.assertEqual(touched["stashes"][0]["provenance"]["why_relevant"], ["touches session path"])

            with open(os.path.join(td, "a.txt"), "w", encoding="utf-8") as fh:
                fh.write("session work\n")
            git(td, "stash", "push", "-q", "-m", "session wip")
            mine = loose_ends.scan_loose_ends(td, wd_state_dir=wd)
            self.assertFalse(mine["clean"])
            self.assertEqual(len(mine["stashes"]), 1)
            self.assertEqual(mine["stashes"][0]["provenance"]["why_relevant"], ["current branch"])
            self.assertEqual(len(mine["unrelated_stashes"]), 1)
            self._assert_actionable(mine["unresolved"])

    def test_loose_ends_dead_worker_reconciled_against_terminal_receipts(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            wd = os.path.join(td, "wd")
            os.makedirs(os.path.join(wd, "active"))
            proc = subprocess.Popen([sys.executable, "-c", "pass"])
            proc.wait()
            dead_pid = proc.pid

            def lock(run_id: str, pid: int) -> None:
                with open(os.path.join(wd, "active", f"{run_id}.json"), "w", encoding="utf-8") as fh:
                    json.dump({"run_id": run_id, "pid": pid, "role": "engineer"}, fh)

            def receipt(run_id: str, status: str) -> None:
                os.makedirs(os.path.join(wd, "runs", run_id), exist_ok=True)
                with open(os.path.join(wd, "runs", run_id, "receipt.json"), "w", encoding="utf-8") as fh:
                    json.dump({"run_id": run_id, "status": status}, fh)

            lock("live-run", os.getpid())
            lock("done-receipt", dead_pid)
            receipt("done-receipt", "ok")
            lock("done-history", dead_pid)
            lock("detached-died", dead_pid)
            receipt("detached-died", "running_detached")
            lock("no-receipt", dead_pid)
            with open(os.path.join(wd, "history.jsonl"), "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"run_id": "done-history", "status": "running_detached"}) + "\n")
                fh.write(json.dumps({"run_id": "done-history", "status": "failed"}) + "\n")
                fh.write(json.dumps({"run_id": "detached-died", "status": "running_detached"}) + "\n")

            res = loose_ends.scan_loose_ends(os.path.join(td, "not-a-repo"), wd_state_dir=wd)
            self.assertFalse(res["clean"])
            self.assertEqual([r["run_id"] for r in res["active_runs"]], ["live-run"])
            self.assertEqual(res["active_runs"][0]["status"], "RUNNING")
            self.assertEqual([r["run_id"] for r in res["finished_workers"]], ["done-receipt"])
            self.assertEqual(res["finished_workers"][0]["outcome"], "success")
            self.assertEqual([r["run_id"] for r in res["failed_workers"]], ["done-history"])
            self.assertEqual(res["failed_workers"][0]["status"], "FAILED")
            self.assertEqual(res["failed_workers"][0]["outcome"], "failed")
            dead = {r["run_id"]: r for r in res["dead_workers"]}
            self.assertEqual(sorted(dead), ["detached-died", "no-receipt"])
            row = dead["no-receipt"]
            self.assertEqual(row["status"], "DIED")
            self.assertEqual(row["pid"], dead_pid)
            self.assertTrue(row["lock_file"].endswith(os.path.join("active", "no-receipt.json")))
            self.assertTrue(row["expected_receipt"].endswith(os.path.join("runs", "no-receipt", "receipt.json")))
            self.assertIn("do not restart", row["next_action"])
            self._assert_actionable(res["unresolved"])

            # Removing active lock MUST NOT make a dead running_detached receipt disappear!
            os.remove(os.path.join(wd, "active", "live-run.json"))
            os.remove(os.path.join(wd, "active", "no-receipt.json"))
            os.remove(os.path.join(wd, "active", "detached-died.json"))
            still_open = loose_ends.scan_loose_ends(os.path.join(td, "not-a-repo"), wd_state_dir=wd)
            self.assertFalse(still_open["clean"])
            self.assertEqual([r["run_id"] for r in still_open["dead_workers"]], ["detached-died"])
            self._assert_actionable(still_open["unresolved"])

            # Once detached-died records a genuine terminal outcome, closeout clears cleanly.
            receipt("detached-died", "stopped")
            finished_only = loose_ends.scan_loose_ends(os.path.join(td, "not-a-repo"), wd_state_dir=wd)
            self.assertTrue(finished_only["clean"], finished_only["unresolved"])
            self.assertEqual(len(finished_only["finished_workers"]), 1)
            self.assertEqual(sorted(r["run_id"] for r in finished_only["failed_workers"]), ["detached-died", "done-history"])

            # Real terminal failure statuses emitted by worker-dispatch are known failures, never DIED or FINISHED
            # (both with a stale lock and receipt-only).
            for st in ("timeout", "ownership_violation", "accept_cmd_failed"):
                rid = f"term-{st}"
                lock(rid, dead_pid)
                receipt(rid, st)
            receipt("receipt-only-timeout", "timeout")
            term = loose_ends.scan_loose_ends(os.path.join(td, "not-a-repo"), wd_state_dir=wd)
            self.assertTrue(term["clean"], term["unresolved"])
            self.assertEqual(term["dead_workers"], [])
            self.assertEqual([r["run_id"] for r in term["finished_workers"]], ["done-receipt"])
            failed_by_id = {r["run_id"]: r for r in term["failed_workers"]}
            for st in ("timeout", "ownership_violation", "accept_cmd_failed"):
                rec = failed_by_id[f"term-{st}"]
                self.assertEqual(rec["status"], "FAILED")
                self.assertEqual(rec["outcome"], "failed")
                self.assertEqual(rec["receipt"]["status"], st)
            self.assertEqual(failed_by_id["receipt-only-timeout"]["status"], "FAILED")

            # History-only unfinished running_detached run (no lock, no per-run receipt) still stays unresolved!
            with open(os.path.join(wd, "history.jsonl"), "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"run_id": "hist-only-detached", "pid": dead_pid, "status": "running_detached"}) + "\n")
            hist_scan = loose_ends.scan_loose_ends(os.path.join(td, "not-a-repo"), wd_state_dir=wd)
            self.assertFalse(hist_scan["clean"])
            self.assertEqual([r["run_id"] for r in hist_scan["dead_workers"]], ["hist-only-detached"])

    def test_loose_ends_elapsed_vs_unelapsed_holds(self) -> None:
        import datetime as dt

        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "handoff.md"), "w", encoding="utf-8") as fh:
                fh.write(
                    "- [ ] Wave 3 rerun — HELD until 2026-12-01 (holder: alice)\n"
                    "- Paid batch HELD (until 2026-12-10T12:00:00Z): quota window\n"
                    "- [ ] Deploy HOLD until 2026-12-09T08:00:00Z\n"
                    "- [ ] Docs — HELD: waiting on review\n"
                )
            now = dt.datetime(2026, 12, 9, 9, 0, tzinfo=dt.timezone.utc)
            res = loose_ends.scan_loose_ends(td, wd_state_dir=os.path.join(td, "no-wd"), plan_files=["handoff.md"], now=now)
            self.assertFalse(res["clean"])
            elapsed = [p for p in res["open_promises"] if p["status"] == "HOLD_ELAPSED"]
            self.assertEqual([p["line"] for p in elapsed], [1, 3])
            self.assertEqual(elapsed[0]["holder"], "alice")
            self.assertEqual(len(res["open_promises"]), 2)
            self.assertEqual([(h["line"], h["status"]) for h in res["active_holds"]], [(2, "HELD")])
            self._assert_actionable(res["unresolved"])

            early = dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc)
            calm = loose_ends.scan_loose_ends(td, wd_state_dir=os.path.join(td, "no-wd"), plan_files=["handoff.md"], now=early)
            self.assertTrue(calm["clean"], calm["unresolved"])
            self.assertEqual(len(calm["active_holds"]), 3)

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = loose_ends.main([td, "--wd-state-dir", os.path.join(td, "no-wd"), "--plan", "handoff.md",
                                      "--now", "2026-12-09T09:00:00Z", "--json"])
            self.assertEqual(rc, 0)
            data = json.loads(buf.getvalue())
            self.assertEqual(sorted(p["status"] for p in data["open_promises"]), ["HOLD_ELAPSED", "HOLD_ELAPSED"])

    def test_loose_ends_strict_receipt_and_hold_edge_cases(self) -> None:
        import datetime as dt

        with tempfile.TemporaryDirectory() as td:
            wd = os.path.join(td, "wd")
            os.makedirs(os.path.join(wd, "active"))
            proc = subprocess.Popen([sys.executable, "-c", "pass"])
            proc.wait()
            dead_pid = proc.pid

            def write_lock(run_id: str) -> None:
                with open(os.path.join(wd, "active", f"{run_id}.json"), "w", encoding="utf-8") as fh:
                    json.dump({"run_id": run_id, "pid": dead_pid, "role": "engineer"}, fh)

            def write_raw_receipt(run_id: str, payload: str) -> None:
                os.makedirs(os.path.join(wd, "runs", run_id), exist_ok=True)
                with open(os.path.join(wd, "runs", run_id, "receipt.json"), "w", encoding="utf-8") as fh:
                    fh.write(payload)

            write_lock("wrong-id")
            write_raw_receipt("wrong-id", json.dumps({"run_id": "other-run", "status": "ok"}))
            write_lock("typo-status")
            write_raw_receipt("typo-status", json.dumps({"run_id": "typo-status", "status": "runing"}))
            write_lock("numeric-status")
            write_raw_receipt("numeric-status", json.dumps({"run_id": "numeric-status", "status": 1}))
            write_lock("array-json")
            write_raw_receipt("array-json", "[1]")

            res = loose_ends.scan_loose_ends(os.path.join(td, "no-repo"), wd_state_dir=wd)
            self.assertEqual(
                sorted(r["run_id"] for r in res["dead_workers"]),
                ["array-json", "numeric-status", "typo-status", "wrong-id"],
            )
            self.assertEqual(res["finished_workers"], [])

            plan = os.path.join(td, "plan.md")
            with open(plan, "w", encoding="utf-8") as fh:
                fh.write(
                    "- [x] Shipped (was HELD until 2020-01-01)\n"
                    "- [ ] Done — LANDED: abc (was HELD until 2020-01-01)\n"
                    "- [ ] Bad date — HELD until 2030-01-01Tbad\n"
                )
            now = dt.datetime(2026, 12, 9, 9, 0, tzinfo=dt.timezone.utc)
            pres = loose_ends.scan_loose_ends(td, wd_state_dir=os.path.join(td, "no-wd"), plan_files=["plan.md"], now=now)
            self.assertEqual(len(pres["open_promises"]), 1)
            self.assertEqual(pres["open_promises"][0]["status"], "UNKNOWN")
            self.assertIn("malformed hold deadline", pres["open_promises"][0]["text"])
            self.assertEqual(pres["active_holds"], [])

    def test_experiment_check_validates_closed_verdicts_and_rule_out_n(self) -> None:
        v = experiment_check.validate_experiment
        exposure = {"items": ["doc-1", "doc-2"], "usd": 0.4, "calls": 10}
        base = {"isolates": "single", "exposure": exposure, "reopen_if": "new model release changes failure rate"}

        # Honest clean/underpowered n=1 stop_spend: no invented confound or ceiling, licenses nothing.
        for sub in ({}, {"sub_reason": "unresolved"}, {"sub_reason": "clean-sentinel"}, {"sub_reason": ""}):
            stop = {**base, "verdict": "stop_spend", "n": 1, **sub}
            self.assertEqual(v(stop), [], sub)
            self.assertEqual(experiment_check.licenses(stop), "none")
        self.assertTrue(any("Fix:" in e for e in v({**base, "verdict": "stop_spend", "sub_reason": "meh"})))

        # vehicle-ceiling needs model + repro.
        vc = {**base, "verdict": "stop_spend", "sub_reason": "vehicle-ceiling"}
        errs_vc = v(vc)
        self.assertTrue(any("'model'" in e for e in errs_vc))
        self.assertTrue(any("'repro'" in e for e in errs_vc))
        self.assertEqual(v({**vc, "model": "haiku-5.5", "repro": "evals/run.sh case-7"}), [])

        # Spend-only exposure never counts, on any verdict.
        complete_cd = {
            **base, "verdict": "change_default", "n": 2, "units": ["task-a", "task-b"],
            "evidence": {"holdout": "evals/holdout-2026-12.jsonl", "gauge": "gpt-x judge sha abc n=40",
                         "harm_gates": "receipts/harm-gates.json"},
        }
        complete_ro = {
            **base, "verdict": "rule_out", "n": 2, "units": ["unit-1", "unit-2"],
            "repeatability": "sd=0.02 over 3 reruns (receipts/aa.json)", "effect_bound": "+5pp (owner bar 2026-12-01)",
            "precision": "95% CI +/-1.5pp (receipts/ci.json)", "delivery_valid": "receipts/delivery-audit.md",
        }
        stop = {**base, "verdict": "stop_spend"}
        explo = {**base, "verdict": "exploratory"}
        for rec in (stop, complete_cd, complete_ro, explo):
            for spend in ({"usd": 1.2, "calls": 10, "tokens": 5000, "time_s": 40}, [{"usd": 1.2}], {}, None):
                errs = v({**rec, "exposure": spend})
                self.assertTrue(any("exposure" in e and "Fix:" in e for e in errs), (rec["verdict"], spend))
        self.assertEqual(v({**stop, "exposure": ["doc-1"]}), [])
        self.assertEqual(v({**stop, "exposure": {"ledger_ref": "ledgers/exposure.jsonl", "usd": 2}}), [])

        # change_default needs holdout, gauge, passed harm gates, and n >= 2.
        self.assertEqual(v(complete_cd), [])
        self.assertEqual(experiment_check.licenses(complete_cd), "promotion")
        for key in ("holdout", "gauge", "harm_gates"):
            ev = {k: x for k, x in complete_cd["evidence"].items() if k != key}
            errs = v({**complete_cd, "evidence": ev})
            self.assertTrue(any(f"'{key}'" in e and "Fix:" in e for e in errs), key)
        for failed in ("failed", False, {"passed": False, "receipt": "x"}):
            errs = v({**complete_cd, "evidence": {**complete_cd["evidence"], "harm_gates": failed}})
            self.assertTrue(any("'harm_gates'" in e for e in errs), failed)
        errs = v({**complete_cd, "n": 1, "units": ["task-a"]})
        self.assertTrue(any("n >= 2" in e for e in errs))

        # rule_out with n=2 still needs identifiable repeatability, effect_bound, precision, clean delivery audit ref.
        self.assertEqual(v(complete_ro), [])
        self.assertEqual(experiment_check.licenses(complete_ro), "exclusion")
        self.assertEqual(v({**complete_ro, "delivery_valid": {"passed": True, "receipt": "receipts/delivery-audit.md"}}), [])
        self.assertTrue(any("'delivery_valid'" in e for e in v({**complete_ro, "delivery_valid": True})))
        for key in ("repeatability", "effect_bound", "precision", "delivery_valid"):
            errs = v({k: x for k, x in complete_ro.items() if k != key})
            self.assertTrue(any(f"'{key}'" in e and "Fix:" in e for e in errs), key)
        for dirty in (False, "confounded"):
            self.assertTrue(any("'delivery_valid'" in e for e in v({**complete_ro, "delivery_valid": dirty})))

        # Bare attestations ({"passed": true}, {"status": "ok"}, "passed") never license promotion or exclusion.
        bare_cd = {**complete_cd, "evidence": {"holdout": {"passed": True}, "gauge": {"passed": True}, "harm_gates": {"passed": True}}}
        self.assertEqual(len(v(bare_cd)), 3)
        bare_ro = {**complete_ro, "repeatability": {"passed": True}, "effect_bound": {"passed": True},
                   "precision": {"passed": True}, "delivery_valid": {"passed": True}}
        self.assertEqual(len(v(bare_ro)), 4)
        self.assertTrue(any("'harm_gates'" in e for e in v({**complete_cd, "evidence": {**complete_cd["evidence"], "harm_gates": "passed"}})))
        self.assertTrue(any("'harm_gates'" in e for e in v({**complete_cd, "evidence": {**complete_cd["evidence"], "harm_gates": {"passed": True, "note": "passed all checks"}}})))
        # Monetary-only or unattributed exposure entries (e.g. amount+currency) are rejected; explicit item IDs pass.
        for money in ([{"amount": 0.25, "currency": "USD"}], {"items": [{"amount": 0.25, "currency": "USD"}]}, ["$0.25"]):
            errs = v({**complete_cd, "exposure": money})
            self.assertTrue(any("exposure" in e and "Fix:" in e for e in errs), money)
        self.assertEqual(v({**complete_cd, "exposure": [{"id": "doc-1", "amount": 0.25, "currency": "USD"}]}), [])

        bad = {"verdict": "rule_out", "n": 1, "isolates": "mixed", "exposure": {}, "reopen_if": ""}
        errs = v(bad)
        self.assertGreaterEqual(len(errs), 4)
        self.assertTrue(all("Fix:" in e for e in errs))

        # Historical exploratory records stay exploratory and are never upgraded.
        self.assertEqual(v({"verdict": "exploratory", "isolates": "package", "exposure": ["doc-9"]}), [])
        self.assertEqual(v({"status": "exploratory", "isolates": "package", "exposure": ["doc-9"]}), [])
        self.assertEqual(experiment_check.licenses(explo), "none")
        upgraded = {**complete_cd, "status": "exploratory"}
        self.assertTrue(any("exploratory" in e and "Fix:" in e for e in v(upgraded)))

        # Regression checks: list-wrapped failed evidence, invalid units, spend inside items, non-string types
        self.assertTrue(any("'harm_gates'" in e for e in v({**complete_cd, "evidence": {**complete_cd["evidence"], "harm_gates": [{"passed": False}]}})))
        self.assertTrue(any("'holdout'" in e for e in v({**complete_cd, "evidence": {**complete_cd["evidence"], "holdout": [{}]}})))
        self.assertTrue(any("'delivery_valid'" in e for e in v({**complete_ro, "delivery_valid": [{"status": "confounded"}]})))
        self.assertTrue(any("units" in e for e in v({**complete_cd, "units": [None, ""]})))
        self.assertTrue(any("exposure" in e for e in v({**stop, "exposure": {"items": [{"usd": 1.2}]}})))
        self.assertTrue(any("'model'" in e for e in v({**vc, "model": True, "repro": 1})))
        self.assertTrue(all("Fix:" in e for e in v({"verdict": ["change_default"], "isolates": ["single"], "exposure": ["doc-1"], "reopen_if": "later"})))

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

            kv_good = "Summary: 3/4 PASS (PASS=3, FAIL=1, total=4)."
            self.assertEqual(verify_report.verify_report_text(kv_good, c_stats, b_stats), [])

            kv_bad = "Summary: PASS=2, FAIL=1, total=5."
            kv_errs = verify_report.verify_report_text(kv_bad, c_stats, b_stats)
            self.assertTrue(any("internal count mismatch" in e for e in kv_errs), kv_errs)
            self.assertTrue(any("scope count mismatch" in e for e in kv_errs), kv_errs)

            # Self-check regressions: impossible ratio, case-insensitive, fractional/grouped, duplicate, pending+remaining.
            self_bad = "Handoff: PASS=19, FAIL=3, total=24."
            self_errs = verify_report.verify_report_text(self_bad, None)
            self.assertEqual(len(self_errs), 1, self_errs)
            self.assertIn("internal count mismatch", self_errs[0])

            self_good = "Handoff: PASS=19, SKIPPED=2, FAIL=3, total=24."
            self.assertEqual(verify_report.verify_report_text(self_good, None), [])

            self.assertTrue(any("numerator exceeds denominator" in e for e in verify_report.verify_report_text("5/4 PASS", None)))
            self.assertTrue(any("internal count mismatch" in e for e in verify_report.verify_report_text("pass=1, fail=2, total=4", None)))
            self.assertTrue(any("invalid count syntax" in e for e in verify_report.verify_report_text("PASS=1.5, FAIL=1, total=2", None)))
            self.assertEqual(verify_report.verify_report_text("PASS=1,000, FAIL=200, total=1,200", None), [])
            self.assertTrue(any("conflicting duplicate field" in e for e in verify_report.verify_report_text("PASS=3, PASS=4, FAIL=1, total=4", None)))
            self.assertTrue(any("ambiguous PENDING" in e for e in verify_report.verify_report_text("PASS=2, FAIL=1, PENDING=1, REMAINING=2, total=5", None)))

            # Cross-scope splicing & completed-vs-all-rows error tracking.
            splice_cand = os.path.join(td, "splice_cand.jsonl")
            splice_base = os.path.join(td, "splice_base.jsonl")
            with open(splice_cand, "w", encoding="utf-8") as fh:
                for sk, v in (("a", "PASS"), ("a", "PASS"), ("a", "PASS"), ("a", "PASS"), ("a", "FAIL"), ("b", "FAIL")):
                    fh.write(json.dumps({"case": "c", "skill": sk, "verdict": v}) + "\n")
            with open(splice_base, "w", encoding="utf-8") as fh:
                for v in ("PASS", "PASS", "PASS", "FAIL"):
                    fh.write(json.dumps({"case": "c", "skill": "a", "verdict": v}) + "\n")
            sc_stats = verify_report.summarize_jsonl([splice_cand])
            sb_stats = verify_report.summarize_jsonl([splice_base])
            splice_errs = verify_report.verify_report_text("PASS=3, FAIL=2, total=5", sc_stats, sb_stats)
            self.assertTrue(any("scope count mismatch" in e for e in splice_errs), splice_errs)

            err_cand = os.path.join(td, "err_cand.jsonl")
            with open(err_cand, "w", encoding="utf-8") as fh:
                for v in ("PASS", "PASS", "PASS", "FAIL", "ERROR", "ERROR"):
                    fh.write(json.dumps({"case": "c", "skill": "s", "verdict": v}) + "\n")
            e_stats = verify_report.summarize_jsonl([err_cand])
            self.assertEqual(verify_report.verify_report_text("3/4 PASS (PASS=3, FAIL=1, ERROR=2, total=6)", e_stats), [])
            relabel_errs = verify_report.verify_report_text("PASS=3, FAIL=1, SKIPPED=2, total=6", e_stats)
            self.assertTrue(any("scope count mismatch" in e for e in relabel_errs), relabel_errs)

            # CLI exit-code & mutual-exclusion tests.
            rep = os.path.join(td, "rep.md")
            with open(rep, "w", encoding="utf-8") as fh:
                fh.write("Handoff: PASS=19, SKIPPED=2, FAIL=3, total=24.\n")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(verify_report.main([rep, "--self-check"]), 0)
            with open(rep, "w", encoding="utf-8") as fh:
                fh.write("Handoff: PASS=19, FAIL=3, total=24.\n")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(verify_report.main([rep, "--self-check"]), 1)
            with self.assertRaises(SystemExit) as cm1:
                with contextlib.redirect_stderr(io.StringIO()):
                    verify_report.main([rep, "--self-check", "--baseline-jsonl", base])
            self.assertEqual(cm1.exception.code, 2)
            with self.assertRaises(SystemExit) as cm2:
                with contextlib.redirect_stderr(io.StringIO()):
                    verify_report.main([rep, "--baseline-jsonl", base])
            self.assertEqual(cm2.exception.code, 2)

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

    def test_verify_registry_spec_freeze_sha256_blocks_silent_spec_edits(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            spec_dir = os.path.join(td, "specs")
            os.makedirs(spec_dir)
            spec_file = os.path.join(spec_dir, "billing.tla")
            spec_body = "SPEC: total >= 0\n## Proof\nproof step 1\n"
            with open(spec_file, "w", encoding="utf-8") as fh:
                fh.write(spec_body)
            frozen_hash = verify_registry.compute_spec_sha256(spec_body, "## Proof")
            with open(os.path.join(td, ".maintain-verify.json"), "w", encoding="utf-8") as fh:
                json.dump(
                    {
                        "paths": [
                            {
                                "name": "billing",
                                "owner_files": ["src/billing/*.py"],
                                "spec": "specs/billing.tla",
                                "spec_sha256": frozen_hash,
                                "spec_end_marker": "## Proof",
                            }
                        ]
                    },
                    fh,
                )
            # Editing below ## Proof keeps frozen prefix intact -> PASS
            with open(spec_file, "w", encoding="utf-8") as fh:
                fh.write("SPEC: total >= 0\n## Proof\nproof step 1 + step 2\n")
            self.assertEqual(verify_registry.main(["--root", td, "--files", "README.md"]), 0)

            # Weakening the frozen spec prefix -> FAIL with spec-freeze-drift
            with open(spec_file, "w", encoding="utf-8") as fh:
                fh.write("SPEC: total >= -1\n## Proof\nproof step 1 + step 2\n")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = verify_registry.main(["--root", td, "--files", "README.md", "--json"])
            self.assertEqual(rc, 1)
            payload = json.loads(out.getvalue())
            self.assertEqual(payload["rule_id"], "spec-freeze-drift")

            # --freeze-spec prints exact digest
            out2 = io.StringIO()
            with contextlib.redirect_stdout(out2):
                rc2 = verify_registry.main(["--root", td, "--freeze-spec", "specs/billing.tla", "--spec-end-marker", "## Proof"])
            self.assertEqual(rc2, 0)
            self.assertEqual(out2.getvalue().strip(), verify_registry.compute_spec_sha256("SPEC: total >= -1\n## Proof\n", "## Proof"))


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
