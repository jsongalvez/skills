"""Tests for 4-phase check_pathfind.py guards (phases 1-4, venue monoculture, coverage boundary,
first principle, executable handoff, --exit and fast-track short paths).
# Guards own/design/scripts/check_pathfind.py:check
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_pathfind as cp


BASE_HEADER = """# Design: test
Past runs searched: none.

## Frame
Goal and verbatim problem statement.

## Shapes
Shape A.

## Fields
| shape | family | field | concept | mechanism | condition | breaks here | source | verdict |
|---|---|---|---|---|---|---|---|---|
"""


def _row(shape, family, field, source, verdict="fit-with-change"):
    return f"| {shape} | {family} | {field} | term | steps | cond | limit | {source} | {verdict} |\n"


DIVERSE_FIELDS = (
    BASE_HEADER
    + _row("A", "medicine", "fda", "[FDA Guidance](https://vertexaisearch.cloud.google.com/grounding-api-redirect/aaa)", "best fit")
    + _row("A", "aerospace", "nasa", "[NASA TLYF](https://vertexaisearch.cloud.google.com/grounding-api-redirect/bbb)")
    + _row("A", "firefighting", "nwcg", "[nwcg.gov](https://vertexaisearch.cloud.google.com/grounding-api-redirect/ccc)")
    + _row("A", "law", "uspto", "https://www.uspto.gov/web/offices/pac/mpep/s904.html")
    + _row("A", "software", "sre", "https://sre.google/sre-book/handling-overload/")
    + "\nCoverage boundary: searched-hits medicine, aerospace, firefighting, law, SRE; searched-empty none; not-searched maritime; unindexed private X.\n"
)

FIRST_PRINCIPLE = """
## First Principle
Producers own the canonical record; views are derived.
- Watcher: passes; nobody polls the view, alerts derive from the stream.
- Falsifier: a view that disagrees with the stream after replay.
- Goal: serves the owner's no-babysitting goal directly.
"""

PHASE2 = DIVERSE_FIELDS + FIRST_PRINCIPLE
OPTIONS = "\n## Options\nBar: must pass tests (owner 2026-12-01); kill if >2x cost.\n- Status quo: keep current.\n- Option A: raw stream.\n"
OVERTURN = "\n## Overturn\nCheapest check: replay 3 real traces; confirmed.\n"
HANDOFF_BODY = """Decision: Option A, raw stream.
Constraints:
  - append-only JSONL keeps up with 50 events/s (measured, receipts/load.json)
  - disk growth per month untested
First build slice: producer writes events.jsonl.
Acceptance check: `python3 tools/replay.py --live` shows the alert on the running system.
"""
HANDOFF = "\n## Handoff\n" + HANDOFF_BODY
FULL = PHASE2 + OPTIONS + OVERTURN + HANDOFF


class TestCheckPathfindPhasesAndCoverage(unittest.TestCase):
    def test_phase_1_requires_frame_and_past_runs(self):
        doc = "# Design: test\nPast runs searched: none.\n\n## Frame\nGoal and problem.\n"
        self.assertEqual(cp.check(doc, min_rows=5, min_families=3, phase=1)[0], [])
        missing_past = "# Design: test\n\n## Frame\nGoal and problem.\n"
        self.assertTrue(any("Past runs searched" in p for p in cp.check(missing_past, 5, 3, phase=1)[0]))

    def test_catches_real_acl_arxiv_monoculture_and_missing_boundary(self):
        doc = BASE_HEADER
        doc += _row("A", "medicine", "epidemiology", "https://www.acpjournals.org/doi/10.7326/x", "best fit")
        doc += _row("A", "publishing", "editorial", "https://www.evercrestpublishing.com/blog/guide")
        doc += _row("A", "nlp", "mt-qe", "https://arxiv.org/html/2504.11582v3")
        doc += _row("A", "nlp", "mt-meta", "https://arxiv.org/abs/2610.33741")
        doc += _row("A", "nlp", "web-novel", "https://aclanthology.org/2026.emnlp-main.1959/")
        doc += _row("A", "linguistics", "lit-eval", "https://aclanthology.org/2025.emnlp-main.1482.pdf")
        problems, _ = cp.check(doc, min_rows=5, min_families=3, phase=2)
        joined = "\n".join(problems)
        self.assertIn("Coverage boundary", joined)
        self.assertIn("academic venue monoculture", joined)

    def test_catches_per_shape_monoculture_even_when_other_shape_is_diverse(self):
        doc = BASE_HEADER
        doc += _row("A", "nlp", "f1", "https://arxiv.org/abs/1", "best fit")
        doc += _row("A", "linguistics", "f2", "https://aclanthology.org/2")
        doc += _row("A", "media", "f3", "https://aclanthology.org/3")
        doc += _row("A", "medicine", "f4", "my inference")
        doc += _row("A", "law", "f5", "my inference")
        doc += _row("B", "medicine", "g1", "https://fda.gov/1", "best fit")
        doc += _row("B", "aerospace", "g2", "https://nasa.gov/2")
        doc += _row("B", "law", "g3", "https://uspto.gov/3")
        doc += _row("B", "firefighting", "g4", "https://nwcg.gov/4")
        doc += _row("B", "software", "g5", "https://sre.google/5")
        doc += "\nCoverage boundary: searched-hits diverse; unindexed X.\n"
        problems, _ = cp.check(doc, min_rows=5, min_families=3, phase=2)
        self.assertTrue(any('shape "A": academic venue monoculture' in p for p in problems), problems)

    def test_rejects_bare_placeholder_coverage_boundary(self):
        doc = BASE_HEADER
        doc += _row("A", "medicine", "f1", "https://fda.gov/a", "best fit")
        doc += _row("A", "aviation", "f2", "https://faa.gov/b")
        doc += _row("A", "law", "f3", "https://uspto.gov/c")
        doc += _row("A", "manufacturing", "f4", "https://nist.gov/d")
        doc += _row("A", "software", "f5", "https://sre.google/e")
        doc += "\nCoverage boundary: TBD\n"
        problems, _ = cp.check(doc, min_rows=5, min_families=3, phase=2)
        self.assertTrue(any("Coverage boundary" in p for p in problems), problems)

    def test_passes_diverse_sources_and_title_labeled_vertex_redirects(self):
        problems, _ = cp.check(PHASE2, min_rows=5, min_families=3, phase=2)
        self.assertEqual(problems, [])

    def test_phase_3_and_4_check_options_bar_status_quo_and_overturn(self):
        bad_opts = PHASE2 + "\n## Options\n- Option A: new thing\nBar: must be fast.\n"
        p3, _ = cp.check(bad_opts, min_rows=5, min_families=3, phase=3)
        self.assertTrue(any("below the first option" in p for p in p3), p3)
        self.assertTrue(any("status quo" in p for p in p3), p3)

        good_p3 = PHASE2 + OPTIONS
        self.assertEqual(cp.check(good_p3, min_rows=5, min_families=3, phase=3)[0], [])
        p4_missing, _ = cp.check(good_p3 + HANDOFF, min_rows=5, min_families=3, phase=4)
        self.assertTrue(any("overturn" in p for p in p4_missing), p4_missing)
        self.assertEqual(cp.check(FULL, min_rows=5, min_families=3, phase=4)[0], [])

    def test_first_principle_required_with_watcher_falsifier_goal(self):
        for phase, doc in ((2, DIVERSE_FIELDS), (4, DIVERSE_FIELDS + OPTIONS + OVERTURN + HANDOFF)):
            problems, _ = cp.check(doc, 5, 3, phase=phase)
            self.assertTrue(any("first principle section" in p for p in problems), (phase, problems))
        empty = DIVERSE_FIELDS + "\n## First Principle\n"
        self.assertTrue(any("first principle section is empty" in p for p in cp.check(empty, 5, 3, phase=2)[0]))
        for test in ("watcher", "falsifier", "goal"):
            lines = [ln for ln in FIRST_PRINCIPLE.splitlines() if not ln.lower().startswith(f"- {test}")]
            missing = DIVERSE_FIELDS + "\n".join(lines) + "\n"
            tbd = DIVERSE_FIELDS + FIRST_PRINCIPLE.replace(f"- {test.capitalize()}:", f"- {test.capitalize()}: TBD\n- was:")
            for doc in (missing, tbd):
                problems, _ = cp.check(doc, 5, 3, phase=2)
                self.assertTrue(any(f"no {test} test result" in p for p in problems), (test, problems))

    def test_phase_4_requires_executable_handoff_fields(self):
        base = PHASE2 + OPTIONS + OVERTURN
        self.assertTrue(any("no executable handoff" in p for p in cp.check(base, 5, 3, phase=4)[0]))
        self.assertEqual(cp.check(base, 5, 3, phase=3)[0], [])
        cases = {
            "Decision": HANDOFF_BODY.replace("Decision: Option A, raw stream.", "Notes: none."),
            "Constraints:": HANDOFF_BODY.replace("Constraints:", "Limits:"),
            "carry no evidence": HANDOFF_BODY.replace("(measured, receipts/load.json)", "")
                                             .replace("disk growth per month untested", "disk growth matters"),
            "First build slice": HANDOFF_BODY.replace("First build slice: producer writes events.jsonl.", ""),
            "Acceptance check": HANDOFF_BODY.replace("Acceptance check:", "Then:"),
            "not live": HANDOFF_BODY.replace("`python3 tools/replay.py --live` shows the alert on the running system",
                                             "looks fine"),
        }
        for needle, body in cases.items():
            problems, _ = cp.check(base + "\n## Build Handoff\n" + body, 5, 3, phase=4)
            self.assertTrue(any(needle in p for p in problems), (needle, problems))
            problems, _ = cp.check(base, 5, 3, phase=4, design_text="# Design\n" + body)
            self.assertTrue(any(needle in p and "design.md" in p for p in problems), (needle, problems))
        self.assertEqual(cp.check(base, 5, 3, phase=4, design_text="# Design\n" + HANDOFF_BODY)[0], [])
        self.assertTrue(any("design.md" in p and "empty" in p
                            for p in cp.check(FULL, 5, 3, phase=4, design_text="  \n")[0]))

    def test_exit_and_fast_track_keep_short_path(self):
        short = "# Restore: revert broken guard\nPast runs searched: none.\n"
        self.assertEqual(cp.check(short, 5, 3, phase=4, exit_=True)[0], [])
        ft = short + "Fast-track: restore settled by `python3 -m unittest tools/test_guard.py`\n"
        self.assertEqual(cp.check(ft, 5, 3, phase=4)[0], [])
        self.assertEqual(cp.check(ft, 5, 3, phase=4, fast_track=True)[0], [])
        self.assertTrue(any("Fast-track" in p for p in cp.check(short, 5, 3, phase=4, fast_track=True)[0]))
        self.assertTrue(any("design.md" in p for p in cp.check(short, 5, 3, exit_=True, design_text="")[0]))

    def test_cli_reads_sibling_design_md(self):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_pathfind.py")
        with tempfile.TemporaryDirectory() as td:
            with open(os.path.join(td, "pathfinder.md"), "w", encoding="utf-8") as fh:
                fh.write(PHASE2 + OPTIONS + OVERTURN)
            run = lambda: subprocess.run([sys.executable, script, td], capture_output=True, text=True)
            self.assertEqual(run().returncode, 1)
            with open(os.path.join(td, "design.md"), "w", encoding="utf-8") as fh:
                fh.write("")
            self.assertIn("empty", run().stdout)
            with open(os.path.join(td, "design.md"), "w", encoding="utf-8") as fh:
                fh.write("# Design\n" + HANDOFF_BODY)
            res = run()
            self.assertEqual(res.returncode, 0, res.stdout)

    def test_rejects_backtick_tbd_fake_labels_bare_pytest_and_unverified_fast_track(self):
        base = PHASE2 + OPTIONS + OVERTURN
        # Backticked TBD and non-result label 'Watcher notes:' fail First Principle
        bt = DIVERSE_FIELDS + "\n## First Principle\n- Watcher: `TBD`\n- Falsifier: fails on drop.\n- Goal: cuts lag.\n"
        self.assertTrue(any("no watcher test result" in p for p in cp.check(bt, 5, 3, phase=2)[0]))
        notes = DIVERSE_FIELDS + "\n## First Principle\n- Watcher notes: see chat\n- Falsifier: fails.\n- Goal: good.\n"
        self.assertTrue(any("no watcher test result" in p for p in cp.check(notes, 5, 3, phase=2)[0]))
        # Bare Fast-track: approved without a test/check fails
        short = "# Restore\nPast runs searched: none.\nFast-track: approved\n"
        self.assertTrue(any("fast-track" in p.lower() for p in cp.check(short, 5, 3, phase=4)[0]))
        # Fake handoff labels + bare unit-test runner fail
        fake_handoff = (
            "Owner decisions: none\n"
            "Constraints: evidence pending\n"
            "Next slices: ship later\n"
            "Acceptance check: `pytest`\n"
        )
        probs, _ = cp.check(base + "\n## Handoff\n" + fake_handoff, 5, 3, phase=4)
        self.assertTrue(any("Decision" in p for p in probs), probs)
        self.assertTrue(any("carry no evidence" in p for p in probs), probs)
        self.assertTrue(any("First build slice" in p for p in probs), probs)
        self.assertTrue(any("not live" in p for p in probs), probs)
        # Valid sibling design.md is not masked by an incomplete inline ## Handoff
        self.assertEqual(cp.check(base + "\n## Handoff\nNotes: see design.md\n", 5, 3, phase=4,
                                  design_text="# Design\n" + HANDOFF_BODY)[0], [])

    def test_rejects_missing_principle_mixed_constraints_and_echo_done_acceptance(self):
        base = PHASE2 + OPTIONS + OVERTURN
        # 1. Labels-only First Principle (missing the actual principle statement) fails
        labels_only = (
            DIVERSE_FIELDS
            + "\n## First Principle\n"
            + "- Watcher: passes; alerts derive from stream.\n"
            + "- Falsifier: view disagrees after replay.\n"
            + "- Goal: serves owner goal.\n"
            + OPTIONS + OVERTURN + HANDOFF
        )
        p1, _ = cp.check(labels_only, 5, 3, phase=4)
        self.assertTrue(any("no substantive principle" in p for p in p1), p1)
        # Explicit 'Principle: TBD' fails; concrete 'Principle:' passes
        tbd_label = labels_only.replace("## First Principle\n", "## First Principle\nPrinciple: TBD\n")
        self.assertTrue(any("no substantive principle" in p for p in cp.check(tbd_label, 5, 3, phase=4)[0]))
        with_label = labels_only.replace("## First Principle\n", "## First Principle\nPrinciple: Producers own state; views derive.\n")
        self.assertEqual(cp.check(with_label, 5, 3, phase=4)[0], [])

        # 2. Mixed constraints (separate bullet OR semicolon-joined in one bullet) fail
        mixed_constraints = HANDOFF_BODY.replace(
            "disk growth per month untested",
            "memory stays under 1 GB",
        )
        p2, _ = cp.check(base + "\n## Handoff\n" + mixed_constraints, 5, 3, phase=4)
        self.assertTrue(any("carry no evidence" in p and "memory stays under 1 GB" in p for p in p2), p2)
        semi_constraints = HANDOFF_BODY.replace(
            "  - append-only JSONL keeps up with 50 events/s (measured, receipts/load.json)\n  - disk growth per month untested",
            "  - p95 measured at 80 ms; memory under 1 GB",
        )
        p2b, _ = cp.check(base + "\n## Handoff\n" + semi_constraints, 5, 3, phase=4)
        self.assertTrue(any("carry no evidence" in p and "memory under 1 GB" in p for p in p2b), p2b)

        # 3. Trivial no-op acceptance (`echo done`, `command echo done`) or command without observable outcome fails
        for bad_accept in (
            "`echo done`",
            "`echo done` prints done on the running system",
            "`command echo done` prints done",
            "`/bin/echo done` prints done",
            "`python3 tools/replay.py --live`",
            "`pytest && echo done` passes on staging",
        ):
            bad_h = HANDOFF_BODY.replace(
                "`python3 tools/replay.py --live` shows the alert on the running system.",
                bad_accept,
            )
            p3, _ = cp.check(base + "\n## Handoff\n" + bad_h, 5, 3, phase=4)
            self.assertTrue(any("not live" in p for p in p3), (bad_accept, p3))

        # Full design, early exit, and verified fast-track controls remain distinct and green
        self.assertEqual(cp.check(FULL, 5, 3, phase=4)[0], [])
        self.assertEqual(cp.check("# Exit\nPast runs searched: none.\n", 5, 3, phase=4, exit_=True)[0], [])
        self.assertEqual(cp.check("# Restore\nPast runs searched: none.\nFast-track: `python3 -m unittest tests.py`\n", 5, 3, phase=4, fast_track=True)[0], [])

    def test_cli_default_has_no_min_rows_quota_but_keeps_min_families(self):
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_pathfind.py")
        three_families = (
            BASE_HEADER
            + _row("A", "medicine", "fda", "https://fda.gov/a", "best fit")
            + _row("A", "aerospace", "nasa", "https://nasa.gov/b")
            + _row("A", "software", "sre", "https://sre.google/c")
            + "\nCoverage boundary: searched-hits medicine, aerospace, SRE; unindexed none.\n"
        )
        two_families = (
            BASE_HEADER
            + _row("A", "medicine", "fda", "https://fda.gov/a", "best fit")
            + _row("A", "medicine", "cdc", "https://cdc.gov/b")
            + _row("A", "aerospace", "nasa", "https://nasa.gov/c")
            + "\nCoverage boundary: searched-hits medicine, aerospace; unindexed none.\n"
        )
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "pathfinder.md")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(three_families)
            ok = subprocess.run([sys.executable, script, p, "--phase", "2"], capture_output=True, text=True)
            self.assertEqual(ok.returncode, 1)  # missing First Principle, NOT min-rows
            self.assertNotIn("needs at least", ok.stdout)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(three_families + FIRST_PRINCIPLE)
            ok2 = subprocess.run([sys.executable, script, p, "--phase", "2"], capture_output=True, text=True)
            self.assertEqual(ok2.returncode, 0, ok2.stdout)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(two_families + FIRST_PRINCIPLE)
            bad = subprocess.run([sys.executable, script, p, "--phase", "2"], capture_output=True, text=True)
            self.assertEqual(bad.returncode, 1)
            self.assertIn("2 families, needs at least 3", bad.stdout)


if __name__ == "__main__":
    unittest.main()
