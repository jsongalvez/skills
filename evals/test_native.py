"""Synthetic native evidence, exercised offline only: no client, no saved prompts or credentials."""
import copy
import os
import shutil
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).parent))
import check
import compare_ablation as ca
import run

ROUTER = "own/principles/SKILL.md"
SKILL = "own/verify/SKILL.md"
CANDIDATE = {ROUTER: b"router", SKILL: b"old\n\nnew rule\n"}
CONTROL = {ROUTER: b"router", SKILL: b"old\n\n"}
CLAUSE = dict(path=SKILL, text="new rule\n", target="c1")
CASES = {"c1": (dict(mode="route", skill="verify", opens="verify"), run.sha(b"world"))}


def fixture(cases=CASES, candidate=CANDIDATE, control=CONTROL):
    trees = dict(candidate=run.fingerprint(candidate), control=run.fingerprint(control))
    records = []
    for cid, (meta, digest) in cases.items():
        for arm, files in (("control", control), ("candidate", candidate)):
            verdict = "FAIL" if arm == "control" else "PASS"
            grade = dict(grading_attempt=1, tokens=4, primary=verdict, reversed_prompt=verdict)
            trace = []
            def add(path, kind):
                trace.append(dict(id=str(len(trace)), kind=kind, path=path, result="ok", sha256=run.sha(files[path])))
            add(ROUTER, "inject")
            if meta["mode"] == "inline" and meta["skill"] != "principles":
                add(f"own/{meta['skill']}/SKILL.md", "inject")
            for name in run._want(meta):
                if name != "none" and not name.startswith("!"):
                    add(f"own/{name}/SKILL.md", "read")
                    break
            ex = dict(execution_attempt=1, tokens=6, status="ok", tree_sha256=trees[arm], trace=trace, grades=[grade])
            records.append(dict(case=cid, case_sha256=digest, arm=arm, replicate=1, executions=[ex]))
    return dict(schema="native-criterion-v1", clause=None, trees=trees, replicates=1, records=records,
                actor=dict(funding="dots", model="gpt-6", effort="high", context_cap=90, token_cap=10, witness="a"),
                judge=dict(funding="duet-free", model="claude", effort="high", context_cap=90, token_cap=10, witness="j"))


class NativeTests(unittest.TestCase):
    def setUp(self):
        self.bundle = fixture()
        self.candidate = self.bundle["records"][1]["executions"][0]
        self.grade = self.candidate["grades"][0]

    def report(self):
        return ca.admission(check.validate_native(self.bundle, CASES, dict(candidate=CANDIDATE, control=CONTROL)),
                            self.bundle["clause"], candidate=CANDIDATE, control=CONTROL)

    def test_delivery_requires_observed_content(self):
        self.assertEqual(self.report()["delivery"]["delivered"], 2)
        read = self.candidate["trace"][-1]
        for result, digest, state in (("blocked", None, "attempted"), ("unknown", None, "unknown"),
                                      ("ok", run.sha(CONTROL[SKILL]), "wrong_arm")):
            read.update(result=result, sha256=digest)
            r = self.report()
            self.assertEqual((r["assigned"], r["delivery"][state], r["delivery"]["delivered"]), (2, 1, 1))
            self.assertEqual((r["status"], r["wins"], r["ties"]), ("unresolved", 0, 0))
        self.candidate["trace"].clear()
        self.assertEqual(self.report()["delivery"]["unknown"], 1)

    def test_execution_and_grade_retries_never_rescue_first_failure(self):
        self.candidate["executions"] = []  # extra fields cannot masquerade as a retry
        with self.assertRaises(ValueError):
            self.report()
        del self.candidate["executions"]
        retry = copy.deepcopy(self.candidate)
        retry["execution_attempt"] = 2
        self.bundle["records"][1]["executions"].append(retry)
        self.candidate["grades"].append(dict(self.grade, grading_attempt=2))
        self.grade.update(primary="FAIL", reversed_prompt="FAIL")
        r = self.report()
        self.assertEqual((r["status"], r["assigned"], r["cases"], r["wins"]), ("fail", 2, 1, 0))
        self.assertEqual((r["actor_tokens"], r["judge_tokens"]), (18, 16))
        self.assertEqual(len(r["pairs"][0]["candidate"]["history"]), 2)
        retry["execution_attempt"] = 1
        with self.assertRaisesRegex(ValueError, "execution attempts"):
            self.report()
        retry["execution_attempt"] = 2
        self.candidate["grades"][1]["grading_attempt"] = 1
        with self.assertRaisesRegex(ValueError, "grading attempts"):
            self.report()

    def test_strict_ties_and_prompt_flip_not_competitor_swap(self):
        self.grade.update(primary="FAIL", reversed_prompt="FAIL")
        report = self.report()
        self.assertEqual((report["score"], report["ties"], report["status"]), (0.5, 1, "fail"))
        self.grade["reversed_prompt"] = "PASS"
        r = self.report()
        self.assertEqual((r["order_flips"], r["ties"], r["status"], r["score"]), (1, 0, "unresolved", None))
        self.assertIsNone(r["competitor_swaps"])
        self.grade["competitor_swap"] = True
        with self.assertRaises(ValueError):
            self.report()
        self.assertEqual(ca.admission({}, candidate=CANDIDATE, control=CONTROL)["status"], "unresolved")

    def test_expected_grid_not_observed_intersection(self):
        original = self.bundle["records"]
        for bad, reason in (([], "missing"), (original[:1], "missing"), (original[:1] * 2, "duplicate")):
            self.bundle["records"] = bad
            with self.assertRaisesRegex(ValueError, reason):
                self.report()
        self.bundle["records"] = original
        self.bundle["replicates"] = 2
        with self.assertRaisesRegex(ValueError, "missing 2"):
            self.report()

    def test_replicates_do_not_inflate_case_count_or_excuse_a_regression(self):
        self.bundle["replicates"] = 3
        rows = self.bundle["records"]
        rows.extend([dict(copy.deepcopy(row), replicate=i) for i in (2, 3) for row in rows])
        rows[4]["executions"][0]["grades"][0].update(primary="PASS", reversed_prompt="PASS")
        rows[5]["executions"][0]["grades"][0].update(primary="FAIL", reversed_prompt="FAIL")
        r = self.report()
        self.assertEqual((r["cases"], r["assigned"], r["wins"], r["losses"], r["status"]), (1, 6, 2, 1, "fail"))

    def test_funding_and_provenance(self):
        self.assertEqual(self.report()["status"], "pass")
        for obj, field, bad in ((self.bundle["actor"], "funding", "anthropic"),
                                (self.bundle["judge"], "funding", "openai-codex"),
                                (self.bundle["judge"], "model", "gpt-6.2"),
                                (self.bundle["judge"], "witness", ""),
                                (self.bundle["records"][0], "case_sha256", "changed"),
                                (self.bundle["trees"], "candidate", "stale"),
                                (self.grade, "tokens", 11), (self.candidate, "tokens", False)):
            with self.subTest(field=field):
                original, obj[field] = obj[field], bad
                with self.assertRaises(ValueError):
                    self.report()
                obj[field] = original

    def test_forbidden_open_regresses_even_when_both_grades_fail(self):
        cases = {"c1": (dict(mode="route", skill="verify", opens="!verify", max_opens="2"), run.sha(b"world"))}
        bundle = fixture(cases)
        ex = bundle["records"][1]["executions"][0]
        ex["trace"].append(dict(id="forbidden", kind="read", path=SKILL, result="ok",
                                sha256=run.sha(CANDIDATE[SKILL])))
        ex["grades"][0].update(primary="FAIL", reversed_prompt="FAIL")
        rows = check.validate_native(bundle, cases, dict(candidate=CANDIDATE, control=CONTROL))
        verdict = ca.admission(rows, candidate=CANDIDATE, control=CONTROL)
        self.assertEqual((verdict["status"], verdict["losses"], verdict["ties"]), ("fail", 1, 0))

    def test_changed_content_needs_same_assignment_exposure(self):
        ref = "own/verify/references/example.md"
        candidate, control = {**CANDIDATE, ref: b"new"}, {**CONTROL, ref: b"old"}
        bundle = fixture(CASES, candidate, control)

        def report():
            rows = check.validate_native(bundle, CASES, dict(candidate=candidate, control=control))
            return ca.admission(rows, candidate=candidate, control=control)

        self.assertEqual((report()["status"], report()["unexposed"]), ("unresolved", [ref]))
        for record, files in zip(bundle["records"], (control, candidate)):
            record["executions"][0]["trace"].append(dict(id="read-ref", kind="read", path=ref,
                                                         result="ok", sha256=run.sha(files[ref])))
        self.assertEqual((report()["status"], report()["unexposed"]), ("pass", []))
        bundle["records"][0]["executions"][0]["trace"].pop()
        self.assertEqual(report()["status"], "unresolved")

    def test_clause_refuses_partial_frontmatter_paragraph_and_fenced_example(self):
        body = (
            "---\nname: verify\n---\n\n"
            "First half.\nSecond half.\n\n"
            "Hold unproven claims.\n\n"
            "~~~text\n\nFenced example.\n\n~~~\n"
        )
        source = {**CANDIDATE, SKILL: body.encode()}
        for fragment in ("name: veri", "name: verify\n", "First half.\n", "Second half.\n",
                         "Hold unproven", "Hold unproven claims.", "Fenced example.\n"):
            with self.subTest(fragment=fragment), self.assertRaises(ValueError):
                ca.remove_clause(source, dict(CLAUSE, text=fragment))
        self.assertNotIn(b"Hold unproven claims", ca.remove_clause(
            source, dict(CLAUSE, text="Hold unproven claims.\n"))[SKILL])

    def test_clause_is_one_real_deletion_with_a_target_witness(self):
        self.assertEqual(ca.remove_clause(CANDIDATE, CLAUSE), CONTROL)
        for text in ("", "missing", "e"):
            with self.assertRaises(ValueError):
                ca.remove_clause(CANDIDATE, dict(CLAUSE, text=text))
        self.bundle["clause"] = CLAUSE
        self.assertEqual(self.report()["status"], "pass")
        self.bundle["clause"] = dict(CLAUSE, target="absent")
        self.assertEqual(self.report()["status"], "fail")
        self.bundle["clause"] = dict(CLAUSE, path="own/verify/references/unseen.md")
        self.assertEqual(self.report()["status"], "unresolved")


class CLITests(unittest.TestCase):
    def test_staged_gate_binds_index_not_worktree_or_legacy_history(self):
        src = Path(run.HERE).parent
        files, cases = run.tree_files(src, "HEAD"), run.bank()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp, "candidate")
            subprocess.run(["git", "clone", "-q", str(src), str(root)], check=True)
            for name in ("run.py", "check.py", "compare_ablation.py", "preflight_refs.py"):
                shutil.copy(src / "evals" / name, root / "evals" / name)
            ref = next(p for p in files if "/references/" in p and p.endswith(".md"))
            (root / ref).write_bytes(files[ref] + b"\n")
            subprocess.run(["git", "add", ref], check=True, cwd=root)
            (root / ref).write_bytes(files[ref])  # checking disk would miss the staged change
            env = {k: v for k, v in os.environ.items() if not k.startswith("EVAL_")}
            home = root / ".git" / "empty-home"
            home.mkdir()
            env["HOME"] = str(home)
            def gate():
                return subprocess.run([sys.executable, "evals/check.py"], cwd=root, env=env,
                                      capture_output=True, text=True)
            self.assertIn("BLOCKED", gate().stderr)
            receipt = Path(tmp, "native.json")
            variants = {"candidate": {**files, ref: files[ref] + b"\n"}, "control": files}
            obj = fixture(cases, variants["candidate"], files)
            def write_bundle():
                receipt.write_text(json.dumps(obj))
                env.update(EVAL_RECEIPT=str(receipt), EVAL_TRUSTED_SHA256=run.sha(receipt.read_bytes()))
            write_bundle()
            denied = gate()
            self.assertEqual(denied.returncode, 1, denied.stderr)
            self.assertEqual(json.loads(denied.stdout)["unexposed"], [ref])
            # Witness the changed reference only in one pair, which ties.
            for record in obj["records"][:-2]:
                if record["arm"] == "candidate":
                    record["executions"][0]["grades"][0].update(primary="FAIL", reversed_prompt="FAIL")
            def expose(pair):
                for record in pair:
                    digest = run.sha(variants[record["arm"]][ref])
                    record["executions"][0]["trace"].append(
                        dict(id="read-ref", kind="read", path=ref, result="ok", sha256=digest))
            expose(obj["records"][:2])
            write_bundle()
            tied = gate()
            self.assertEqual(tied.returncode, 1, tied.stderr)
            summary = json.loads(tied.stdout)
            self.assertEqual((summary["wins"], summary["ties"], summary["exposed_wins"], summary["unexposed"]),
                             (1, len(cases) - 1, 0, []))
            # The result is admitted only after the winning pair also witnesses the treatment.
            expose(obj["records"][-2:])
            write_bundle()
            proc = gate()
            self.assertEqual(proc.returncode, 0, proc.stderr)
            report = json.loads(proc.stdout)
            self.assertEqual((report["assigned"], report["wins"], report["exposed_wins"]), (2 * len(cases), 1, 1))

    def test_pinned_whole_bank_clause(self):
        root = Path(run.HERE).parent
        files = run.tree_files(root, "HEAD")
        cases = run.bank()
        # Select a unique rule block as inert bytes; never modify text in the checkout.
        cid = next(c for c, (meta, _) in cases.items() if meta.get("opens") == "verify")
        line = next(x for x in files[SKILL].decode().splitlines(True) if x.startswith("Done when:"))
        clause = dict(path=SKILL, text=line, target=cid)
        data = fixture(cases, files, ca.remove_clause(files, clause))
        data["clause"] = clause
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "bundle.json")
            path.write_text(json.dumps(data))
            args = [str(path), "--trusted-sha256", run.sha(path.read_bytes()), "--clause"]
            def call(script, option):
                return subprocess.run([sys.executable, str(root / "evals" / script), option, *args],
                                      capture_output=True, text=True, cwd=tmp)
            p = call("run.py", "--import-native")
            self.assertEqual(p.returncode, 0, p.stderr or p.stdout[:500])
            r = json.loads(p.stdout)
            self.assertEqual((r["status"], r["assigned"], r["wins"]), ("pass", 2 * len(cases), len(cases)))
            path.write_text(path.read_text() + " ")
            for script, flag in (("check.py", "--admit"), ("compare_ablation.py", "--admit")):
                p = call(script, flag)
                self.assertNotEqual(p.returncode, 0)
                self.assertIn("trusted digest mismatch", p.stderr)


if __name__ == "__main__":
    unittest.main()
