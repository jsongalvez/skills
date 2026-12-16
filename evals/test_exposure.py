"""Use the same observations as the CLI; a declared path isn't proof of delivery."""
import unittest

import compare_ablation as ca
import run
from test_native import fixture, CASES, CONTROL, CANDIDATE, SKILL

TREES = dict(candidate=CANDIDATE, control=CONTROL)


class Exposure(unittest.TestCase):
    def test_read_result_and_itt(self):
        for status, digest, exposure in (("blocked", None, "denied"), ("error", None, "unknown"),
                                         ("unknown", None, "unknown"), ("ok", run.sha(CONTROL[SKILL]), "wrong_arm"),
                                         ("ok", run.sha(CANDIDATE[SKILL]), "delivered")):
            with self.subTest(status=status, exposure=exposure):
                bundle = fixture()
                bundle["records"][1]["executions"][0]["trace"][-1].update(result=status, sha256=digest)
                rows, attempts = run.native_attempts(bundle, CASES, TREES)
                report = ca.attempt_report(attempts)
                self.assertEqual(report["assigned"], 2)
                self.assertEqual(attempts[-1]["exposure"], exposure)
                credit = int(exposure == "delivered")
                self.assertEqual((report["delivery_credit"], report["first_try_pass"]), (1 + credit, credit))
                self.assertEqual(ca.admission(rows, **TREES)["wins"], credit)

    def test_inline_and_order_flip(self):
        cases = {"c1": (dict(mode="inline", skill="verify", opens=""), run.sha(b"world"))}
        bundle = fixture(cases)
        bundle["records"][1]["executions"][0]["grades"][0]["primary"] = "FAIL"
        rows, attempts = run.native_attempts(bundle, cases, TREES)
        report = ca.attempt_report(attempts)
        self.assertEqual(report["exposure"]["inline"], 2)
        self.assertEqual((report["order_flips"], report["first_try_pass"]), (1, 0))
        self.assertEqual(ca.admission(rows, **TREES)["ties"], 0)
        self.assertEqual(ca.compare(attempts[:1], attempts[1:])["overall"]["n"], 0)

    def test_explicit_legacy_order_flip_does_not_earn_pair_credit(self):
        zero = dict(case="c1", verdict="PASS", outcome_verdict="PASS", zero_skill=True)
        stable = dict(case="c1", verdict="PASS", outcome_verdict="PASS")
        for flag in ({"order_swap_flip": True}, {"order_flip": True}, {"outcome_verdict": "order_flip"}):
            broken = dict(stable, **flag, tokens=3)
            for rows in ([broken], [stable, broken], [broken, stable]):
                report = ca.compare([zero], rows)
                self.assertEqual(report["overall"]["errored_cases"], ["c1"])
                self.assertEqual((report["overall"]["n"], report["overall"]["both_pass"]), (0, 0))
                telemetry = report["itt"]["with_skills"]["telemetry"]
                self.assertIn("order_flip", [trial["verdict"] for trial in telemetry])
                self.assertEqual(report["itt"]["with_skills"]["tokens"]["known"], 3)
