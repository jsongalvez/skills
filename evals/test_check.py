"""Tests for evals/check.py: only completed verdicts satisfy the gate; --status separates every state."""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402
import test_native  # noqa: E402

ACTIVE = {"c1": "verify", "c2": "verify", "c3": "verify", "c4": "verify", "c5": "verify"}


def row(case, verdict, skill_sha="aaa", router_sha="rrr", skill="verify"):
    return dict(case=case, skill=skill, verdict=verdict, skill_sha=skill_sha, router_sha=router_sha)


class BaselineTests(unittest.TestCase):
    def test_only_pinned_plan_is_historical(self):
        raw = (Path(check.HERE) / "baseline-7517cca.json").read_bytes()
        path = "evals/baseline-7517cca.json"
        plan = json.loads(raw)
        active, digest = {"catch-037"}, "pruned-bank"
        check.validate_baseline_cases(path, raw, plan, active, digest)
        for name, content in ((path, raw + b"\n"), ("evals/baseline-v2.json", raw)):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "baseline drift"):
                check.validate_baseline_cases(name, content, plan, active, digest)


class FundingTests(unittest.TestCase):
    def setUp(self):
        self.bundle = test_native.fixture()
        self.go = dict(self.bundle["actor"], model="deepseek-v4.1-flash", funding="opencode-go")

    def validate(self):
        trees = dict(candidate=test_native.CANDIDATE, control=test_native.CONTROL)
        return check.validate_native(self.bundle, test_native.CASES, trees)

    def test_funding_roles(self):
        for tag in ("dots", "duet-free"):
            route = dict(self.go, funding=tag)
            self.assertEqual(check.funding(route), "deepseek")
            self.assertEqual(check.funding(route, role="judge"), "deepseek")
            self.assertEqual(check.funding(route, role="actor"), "deepseek")
        self.assertEqual(check.funding(self.go, role="actor"), "deepseek")
        with self.assertRaisesRegex(ValueError, "unknown funding"):
            check.funding(self.go)
        with self.assertRaisesRegex(ValueError, "unknown funding"):
            check.funding(self.go, role="judge")
        with self.assertRaisesRegex(ValueError, "invalid funding role"):
            check.funding(self.bundle["actor"], role="other")

    def test_only_exact_go_model(self):
        for model in ("opencode-go/deepseek-v4.1-flash", "deepseek-v4.1-flash#low",
                      "deepseek-v4.1-flash:low", "deepseek-chat", "claude-opus-5-5"):
            with self.subTest(model=model), self.assertRaises(ValueError):
                check.funding(dict(self.go, model=model), role="actor")

    def test_closed_receipt_fields(self):
        for role in ("actor", "judge"):
            route = dict(self.bundle[role], family="deepseek")
            with self.subTest(role=role), self.assertRaisesRegex(ValueError, "expected fields"):
                check.funding(route, role=role)

    def test_native_funding_and_family(self):
        self.assertEqual(len(self.validate()), 2)
        self.bundle["judge"] = self.go
        with self.assertRaisesRegex(ValueError, "unknown funding"):
            self.validate()
        self.bundle["actor"] = self.go
        for tag in ("dots", "duet-free"):
            self.bundle["judge"] = dict(self.go, funding=tag, model="deepseek-chat")
            with self.subTest(tag=tag), self.assertRaisesRegex(ValueError, "same family"):
                self.validate()

    def test_native_go_combined_grade_cap(self):
        self.bundle["actor"] = self.go
        self.bundle["judge"].update(model="claude-opus-5-5", token_cap=32768, context_cap=65536)
        grade = self.bundle["records"][0]["executions"][0]["grades"][0]
        grade["tokens"] = 32768
        self.assertEqual(len(self.validate()), 2)
        grade["tokens"] += 1
        with self.assertRaisesRegex(ValueError, "judge cap"):
            self.validate()


class GateTests(unittest.TestCase):
    def gate(self, rows):
        err = io.StringIO()
        code = check.gate([("own/verify/SKILL.md", "aaa")], rows, ACTIVE, set(), err=err)
        return code, err.getvalue()

    def test_error_only_row_blocks(self):
        code, msg = self.gate([row("c1", "ERROR")])
        self.assertEqual(code, 1)
        self.assertIn("BLOCKED", msg)
        self.assertIn("only ERROR rows", msg)

    def test_real_fail_warns_and_passes(self):
        code, msg = self.gate([row("c1", "FAIL"), row("c2", "ERROR")])
        self.assertEqual(code, 0)
        self.assertIn("warning", msg)
        self.assertIn("c1=FAIL", msg)
        self.assertNotIn("BLOCKED", msg)

    def test_pass_is_silent_and_no_rows_blocks(self):
        self.assertEqual(self.gate([row("c1", "PASS")]), (0, ""))
        code, msg = self.gate([row("c1", "PASS", skill_sha="old")])
        self.assertEqual(code, 1)
        self.assertIn("no result for this text", msg)

    def test_retired_case_rows_do_not_count(self):
        err = io.StringIO()
        code = check.gate([("own/verify/SKILL.md", "aaa")], [row("c1", "PASS")], ACTIVE, {"c1"}, err=err)
        self.assertEqual(code, 1)


class StatusTests(unittest.TestCase):
    def test_case_states_separates_all_states(self):
        rows = [
            row("c1", "FAIL"), row("c1", "PASS"),          # latest completed wins -> CURRENT:PASS
            row("c2", "PASS"), row("c2", "FAIL"), row("c2", "ERROR"),  # ERROR after FAIL -> still CURRENT:FAIL
            row("c3", "ERROR"),                             # only ERROR at exact shas
            row("c4", "PASS", router_sha="oldrouter"),      # right skill text, old router -> STALE
        ]
        got = check.case_states(ACTIVE, rows, {"verify": "aaa"}, "rrr")
        self.assertEqual(got, {"c1": "CURRENT:PASS", "c2": "CURRENT:FAIL", "c3": "ERROR", "c4": "STALE", "c5": "UNRUN"})

    def test_status_reads_tree_and_excludes_retired(self):
        with tempfile.TemporaryDirectory() as tmp:
            here, root = f"{tmp}/evals", tmp
            for d in ("cases", "results"):
                os.makedirs(f"{here}/{d}")
            for sk, body in (("verify", b"le text\n"), ("principles", b"router\n")):
                os.makedirs(f"{root}/own/{sk}")
                open(f"{root}/own/{sk}/SKILL.md", "wb").write(body)
            for cid, disc in (("c1", "yes"), ("c9", "retired: answer changed")):
                open(f"{here}/cases/{cid}.md", "w").write(f"---\nid: {cid}\nskill: verify\ndiscriminating: {disc}\n---\nP\n")
            le, rt = check.sha12(b"le text\n"), check.sha12(b"router\n")
            with open(f"{here}/results/2026-11-26T000000Z-m.jsonl", "w") as fh:
                for r in (row("c1", "ERROR", le, rt), row("c9", "PASS", le, rt)):
                    fh.write(json.dumps(r) + "\n")
            out = io.StringIO()
            states = check.status(here=here, root=root, out=out)
            self.assertEqual(states, {"c1": "ERROR"})
            self.assertIn("ERROR: c1", out.getvalue())
            self.assertNotIn("c9", out.getvalue())




class PairedContrastTests(unittest.TestCase):
    def test_blocks_new_positive_without_negative_guard(self):
        err = io.StringIO()
        pos = "---\nid: x-P1\nskill: newskill\nkind: positive\n---\nPrompt\n"
        rc = check.paired_contrast_gate([("evals/cases/x-P1.md", pos)], {}, {}, err=err)
        self.assertEqual(rc, 1)
        self.assertIn("BLOCKED", err.getvalue())
        self.assertIn("negative", err.getvalue())

    def test_passes_when_paired_negative_exists_or_staged(self):
        err = io.StringIO()
        pos = "---\nid: x-P1\nskill: newskill\nkind: positive\n---\nPrompt\n"
        neg = "---\nid: x-N1\nskill: newskill\nkind: negative\n---\nPrompt\n"
        rc = check.paired_contrast_gate(
            [("evals/cases/x-P1.md", pos), ("evals/cases/x-N1.md", neg)], {}, {}, err=err
        )
        self.assertEqual(rc, 0)
        self.assertEqual(err.getvalue(), "")


class Phase1GateAndCriterionTests(unittest.TestCase):
    def test_router_sha_mismatch_blocks_non_principles_skill(self):
        err = io.StringIO()
        code = check.gate(
            [("own/verify/SKILL.md", "aaa")],
            [row("c1", "PASS", skill_sha="aaa", router_sha="oldrouter")],
            ACTIVE,
            set(),
            err=err,
            router_sha="newrouter",
        )
        self.assertEqual(code, 1)
        self.assertIn("stale router_sha", err.getvalue())

    def test_negative_guard_regression_blocks_even_if_later_run_failed(self):
        err = io.StringIO()
        kinds = {"c1": "negative", "c2": "positive"}
        # Chronological history: prior PASS -> staged FAIL -> later unrelated FAIL
        rows = [
            row("c1", "PASS", skill_sha="old", router_sha="rrr"),
            row("c1", "FAIL", skill_sha="new", router_sha="rrr"),
            row("c1", "FAIL", skill_sha="later", router_sha="rrr"),
        ]
        code = check.gate(
            [("own/verify/SKILL.md", "new")],
            rows,
            ACTIVE,
            set(),
            err=err,
            router_sha="rrr",
            kinds=kinds,
        )
        self.assertEqual(code, 1)
        self.assertIn("negative guard regressed PASS -> FAIL", err.getvalue())

    def test_criterion_lock_blocks_edit_delete_duplicate_and_multiline_bypass(self):
        old = "---\nid: x\nskill: s\ncriterion: original rule\n---\nP\n"
        edited = "---\nid: x\nskill: s\ncriterion: weakened rule\n---\nP\n"
        dup = "---\nid: x\nskill: s\ncriterion: original rule\ncriterion: extra rule\n---\nP\n"

        # New case is always allowed
        self.assertEqual(check.criterion_lock_gate([("evals/cases/new.md", None, edited)], commit_msg="", err=io.StringIO()), 0)
        # Modified existing case blocks without trailer
        err = io.StringIO()
        self.assertEqual(check.criterion_lock_gate([("evals/cases/x.md", old, edited)], commit_msg="fix", err=err), 1)
        self.assertIn("modifies locked criterion", err.getvalue())
        # Multiline trailer spoof fails
        self.assertEqual(
            check.criterion_lock_gate([("evals/cases/x.md", old, edited)], commit_msg="Criterion-Change:\nBypass: long enough reason here", err=io.StringIO()),
            1,
        )
        # Single-line Criterion-Change >=15 non-space chars unlocks
        self.assertEqual(
            check.criterion_lock_gate([("evals/cases/x.md", old, edited)], commit_msg="Criterion-Change: fix broken ambiguous rubric wording", err=io.StringIO()),
            0,
        )
        # Duplicate criterion key always blocks
        self.assertEqual(
            check.criterion_lock_gate([("evals/cases/x.md", old, dup)], commit_msg="Criterion-Change: fix broken ambiguous rubric wording", err=io.StringIO()),
            1,
        )


if __name__ == "__main__":
    unittest.main()
