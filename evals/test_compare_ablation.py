"""Tests for evals/compare_ablation.py: case matching, paired counts, token ratios, per-skill trim flags."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compare_ablation as ca  # noqa: E402


def r(case, verdict, skill="verify", tokens=100, zero=False):
    return dict(case=case, skill=skill, verdict=verdict, tokens=tokens, zero_skill=zero)


ZERO = [r("a1", "PASS", "alpha", 100, True), r("a2", "FAIL", "alpha", 100, True), r("a3", "FAIL", "alpha", 200, True),
        r("b1", "PASS", "beta", 100, True), r("b2", "FAIL", "beta", 100, True),
        r("c1", "PASS", "gamma", 100, True), r("e1", "ERROR", "gamma", 50, True), r("z1", "PASS", "gamma", 10, True)]
SKILL = [r("a1", "PASS", "alpha", 300), r("a2", "PASS", "alpha", 200), r("a3", "PASS", "alpha", 400),
         r("b1", "FAIL", "beta", 300), r("b2", "FAIL", "beta", 300),
         r("c1", "PASS", "gamma", 100), r("e1", "PASS", "gamma", 50), r("w1", "PASS", "gamma", 10)]


class CompareTests(unittest.TestCase):
    def test_overall_paired_counts_pass_rates_and_token_ratios(self):
        o = ca.compare(ZERO, SKILL)["overall"]
        self.assertEqual(o["n"], 6)
        self.assertEqual((o["both_pass"], o["both_fail"], o["skill_wins"], o["zero_skill_wins"]), (2, 1, 2, 1))
        self.assertAlmostEqual(o["zero_skill_pass_rate"], 0.5)
        self.assertAlmostEqual(o["with_skills_pass_rate"], round(4 / 6, 4))
        self.assertAlmostEqual(o["delta_pp"], 16.67, places=2)
        # per-case ratios: 3, 2, 2, 3, 3, 1 -> median 2.5; totals 1600 / 700
        self.assertAlmostEqual(o["median_token_ratio"], 2.5)
        self.assertAlmostEqual(o["total_token_ratio"], round(1600 / 700, 4))
        self.assertEqual((o["errored"], o["errored_cases"]), (1, ["e1"]))
        self.assertEqual((o["only_zero_skill"], o["only_with_skills"]), (["z1"], ["w1"]))
        self.assertEqual((o["zero_skill_file_untagged"], o["with_skills_file_tagged_zero"]), (0, 0))

    def test_per_skill_flags_hurting_and_zero_win_skills(self):
        ps = ca.compare(ZERO, SKILL)["per_skill"]
        self.assertEqual(ps["alpha"]["skill_wins"], 2)
        self.assertEqual(ps["alpha"]["flag"], "")
        self.assertEqual(ps["beta"]["zero_skill_wins"], 1)
        self.assertEqual(ps["beta"]["flag"], ca.FLAG)              # skills hurt
        self.assertEqual(ps["beta"]["zero_skill_win_cases"], ["b1"])
        self.assertEqual(ps["gamma"]["flag"], ca.FLAG)             # skill_wins == 0 (ties only)
        self.assertEqual(ps["gamma"]["n"], 1)                      # errored e1 excluded

    def test_last_row_per_case_wins_and_usage_total_fallback(self):
        z = [r("x", "FAIL", zero=True), dict(case="x", skill="s", verdict="PASS", usage={"total": 40}, zero_skill=True)]
        s = [dict(case="x", skill="s", verdict="PASS", usage={"total": 80})]
        o = ca.compare(z, s)["overall"]
        self.assertEqual(o["both_pass"], 1)
        self.assertEqual(o["duplicate_cases_zero_skill"], ["x"])
        self.assertAlmostEqual(o["median_token_ratio"], 2.0)

    def test_symmetric_outcome_verdict_and_error_does_not_overwrite_pass(self):
        z = [dict(case="r1", skill="alpha", verdict="PASS", outcome_verdict="PASS", tokens=100, zero_skill=True),
             dict(case="r1", skill="alpha", verdict="ERROR", outcome_verdict="ERROR", tokens=10, zero_skill=True),
             dict(case="r2", skill="alpha", verdict="PASS", tokens=100, zero_skill=True)]
        # r1: explicit outcome_verdict=PASS despite opens_ok=False; r2: legacy row with order-swap prefix & spacing.
        s = [dict(case="r1", skill="alpha", verdict="FAIL", outcome_verdict="PASS", opens_ok=False, tokens=200),
             dict(case="r2", skill="alpha", verdict="FAIL", opens_ok=False,
                  judge_line="[ORDER-SWAP FLIP: swapped=FAIL] PASS| good answer", tokens=200)]
        res = ca.compare(z, s)
        o = res["overall"]
        self.assertEqual((o["both_pass"], o["zero_skill_wins"]), (2, 0))
        self.assertAlmostEqual(o["routing_compliance_rate"], 0.0)
        self.assertAlmostEqual(o["with_skills_strict_pass_rate"], 0.0)
        self.assertEqual(o["duplicate_cases_zero_skill"], ["r1"])

    def test_empty_and_swapped_arguments_warn(self):
        o = ca.compare([], [])["overall"]
        self.assertEqual(o["n"], 0)
        self.assertIsNone(o["delta_pp"])
        self.assertIn("0", ca.render(ca.compare([], [])))
        swapped = ca.compare(SKILL, ZERO)
        self.assertGreater(swapped["overall"]["zero_skill_file_untagged"], 0)
        self.assertIn("WARNING", ca.render(swapped))

    def test_cli_text_and_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            zp, sp = os.path.join(tmp, "z.jsonl"), os.path.join(tmp, "s.jsonl")
            for p, rows in ((zp, ZERO), (sp, SKILL)):
                with open(p, "w") as fh:
                    fh.write("\n".join(json.dumps(x) for x in rows) + "\n\n")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(ca.main([zp, sp]), 0)
            out = buf.getvalue()
            self.assertIn("zero_skill_wins=1", out)
            self.assertIn(ca.FLAG, out)
            self.assertIn("skills hurt: b1", out)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                ca.main([zp, sp, "--json"])
            data = json.loads(buf.getvalue())
            self.assertEqual(data["overall"]["skill_wins"], 2)
            self.assertEqual(data["per_skill"]["beta"]["flag"], ca.FLAG)
            with open(zp, "w") as fh:
                fh.write("{bad\n")
            with self.assertRaises(SystemExit):
                ca.main([zp, sp])


if __name__ == "__main__":
    unittest.main()
