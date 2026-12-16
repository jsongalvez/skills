"""First-try, spend and gauge invariants. Offline fixtures only."""
import copy
import unittest

import compare_ablation as ca
import run
from test_native import fixture, CASES, CONTROL, CANDIDATE


def row(arm, rep, verdict, **extra):
    return dict(case_id="a", arm=arm, replicate_id=rep, exec_attempt=1, grade_attempt=1,
                exposure="delivered", verdict=verdict, **extra)


class Attempts(unittest.TestCase):
    def test_execution_error_then_grade_retry(self):
        bundle = fixture()
        executions = bundle["records"][1]["executions"]
        second = copy.deepcopy(executions[0])
        second["execution_attempt"] = 2
        second["grades"].insert(0, dict(second["grades"][0], primary="ERROR"))
        second["grades"][1]["grading_attempt"] = 2
        executions[0].update(status="error", grades=[], tokens=3)
        executions.append(second)
        rows, attempts = run.native_attempts(bundle, CASES, dict(candidate=CANDIDATE, control=CONTROL))
        report = ca.attempt_report(attempts)
        self.assertEqual((report["first_try_pass"], report["pass_at_observed_k"]), (0, 1))
        self.assertEqual(report["tokens"], {"known": 27, "unknown_attempts": 0})
        self.assertEqual([x["tokens"] for x in report["telemetry"] if x["arm"] == "candidate"], [3, 10, 4])
        self.assertEqual(rows["c1", 1, "candidate"]["history"][0]["status"], "error")

    def test_replicate_not_retry_or_latest(self):
        control = [row("control", i, "FAIL") for i in (1, 2, 3)]
        first = row("candidate", 1, "FAIL", cost_normalized_usd=2)
        retry = dict(first, grade_attempt=2, verdict="PASS", cost_normalized_usd=3)
        other = row("candidate", 2, "PASS")
        for rows in ([retry, first, other], [first, other, retry]):
            result = ca.compare(control, rows)
            itt = result["itt"]["with_skills"]
            self.assertEqual((itt["assigned"], itt["missing"], itt["first_try_pass"]), (3, 1, 1))
            self.assertEqual(itt["cost_normalized_usd"], {"known": 5, "unknown_attempts": 1})
            self.assertEqual((result["overall"]["skill_wins"], result["overall"]["both_fail"]), (1, 1))
            self.assertTrue(ca.render(result).startswith("ITT"))
        for bad in (first, dict(first, grade_attempt=True), dict(first, exec_attempt=0)):
            with self.assertRaises(ValueError):
                ca.compare(control, [first, bad])

    def test_gauge_rescores_frozen_outputs_only(self):
        old = [row(arm, i, v, answer=f"{arm}/{i}") for arm, grades in (
            ("a", ("PASS", "PASS", "FAIL", "FAIL", "PASS")),
            ("b", ("FAIL", "FAIL", "FAIL", "FAIL", "FAIL"))) for i, v in enumerate(grades, 1)]
        saved = copy.deepcopy(old)
        new = [dict(r, verdict=v) for r, v in zip(old, (
            "PASS", "FAIL", "PASS", "FAIL", "ERROR", "PASS", "PASS", "PASS", "PASS", "PASS"))]
        r = ca.gauge_bridge(old, reversed(new))
        self.assertEqual(old, saved)
        self.assertEqual(r["transitions"]["a"], {
            "PASS->PASS": 1, "PASS->FAIL": 1, "FAIL->PASS": 1, "FAIL->FAIL": 1, "ERROR": 1})
        self.assertEqual((r["old_rank"], r["new_rank"]), ([["a"], ["b"]], [["b"], ["a"]]))
        self.assertEqual(r["margins"], [dict(arms=["a", "b"], old=.6, new=-.6, delta=-1.2)])
        self.assertEqual(r["grades"][4]["old"], "PASS")
        with self.assertRaises(ValueError):
            ca.gauge_bridge(old, new[:-1])
        new[0]["answer"] += " "
        with self.assertRaises(ValueError):
            ca.gauge_bridge(old, new)

    def test_bridge_preserves_instability_and_tied_ranks(self):
        old = [row(arm, 1, "PASS", answer="frozen") for arm in ("a", "b")]
        result = ca.gauge_bridge(old, [dict(old[0], order_swap_flip=True), old[1]])
        self.assertEqual((result["old_rank"], result["new_rank"]), ([["a", "b"]], [["b"], ["a"]]))
        self.assertEqual(result["grades"][0]["new"], "order_flip")
        self.assertEqual(result["transitions"]["a"]["ERROR"], 1)

    def test_bridge_reports_rubric_change_hidden_by_unchanged_route_failure(self):
        before = row("a", 1, "FAIL", answer="frozen", outcome_verdict="PASS", opens_ok=False)
        control = row("b", 1, "FAIL", answer="control", outcome_verdict="FAIL")
        result = ca.gauge_bridge([before, control], [dict(before, outcome_verdict="FAIL"), control])
        self.assertEqual(result["grades"][0]["old"], "PASS")
        self.assertEqual(result["transitions"]["a"]["PASS->FAIL"], 1)
        self.assertEqual((result["old_rank"], result["new_rank"]), ([["a"], ["b"]], [["a", "b"]]))
        self.assertEqual(result["margins"], [dict(arms=["a", "b"], old=1.0, new=0.0, delta=-1.0)])
        self.assertEqual(ca.attempt_report([before])["first_try_pass"], 0)
        for invalid in (dict(before, status="error"), dict(before, verdict="ERROR")):
            invalid_report = ca.gauge_bridge([invalid, control], [before, control])
            self.assertEqual(invalid_report["grades"][0]["old"], "ERROR")
