"""Tests for evals/check.py: only completed verdicts satisfy the gate; --status separates every state."""
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402

ACTIVE = {"c1": "loose-ends", "c2": "loose-ends", "c3": "loose-ends", "c4": "loose-ends", "c5": "loose-ends"}


def row(case, verdict, skill_sha="aaa", router_sha="rrr", skill="loose-ends"):
    return dict(case=case, skill=skill, verdict=verdict, skill_sha=skill_sha, router_sha=router_sha)


class GateTests(unittest.TestCase):
    def gate(self, rows):
        err = io.StringIO()
        code = check.gate([("own/loose-ends/SKILL.md", "aaa")], rows, ACTIVE, set(), err=err)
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
        code = check.gate([("own/loose-ends/SKILL.md", "aaa")], [row("c1", "PASS")], ACTIVE, {"c1"}, err=err)
        self.assertEqual(code, 1)


class StatusTests(unittest.TestCase):
    def test_case_states_separates_all_states(self):
        rows = [
            row("c1", "FAIL"), row("c1", "PASS"),          # latest completed wins -> CURRENT:PASS
            row("c2", "PASS"), row("c2", "FAIL"), row("c2", "ERROR"),  # ERROR after FAIL -> still CURRENT:FAIL
            row("c3", "ERROR"),                             # only ERROR at exact shas
            row("c4", "PASS", router_sha="oldrouter"),      # right skill text, old router -> STALE
        ]
        got = check.case_states(ACTIVE, rows, {"loose-ends": "aaa"}, "rrr")
        self.assertEqual(got, {"c1": "CURRENT:PASS", "c2": "CURRENT:FAIL", "c3": "ERROR", "c4": "STALE", "c5": "UNRUN"})

    def test_status_reads_tree_and_excludes_retired(self):
        with tempfile.TemporaryDirectory() as tmp:
            here, root = f"{tmp}/evals", tmp
            for d in ("cases", "results"):
                os.makedirs(f"{here}/{d}")
            for sk, body in (("loose-ends", b"le text\n"), ("principles", b"router\n")):
                os.makedirs(f"{root}/own/{sk}")
                open(f"{root}/own/{sk}/SKILL.md", "wb").write(body)
            for cid, disc in (("c1", "yes"), ("c9", "retired: answer changed")):
                open(f"{here}/cases/{cid}.md", "w").write(f"---\nid: {cid}\nskill: loose-ends\ndiscriminating: {disc}\n---\nP\n")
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


if __name__ == "__main__":
    unittest.main()
