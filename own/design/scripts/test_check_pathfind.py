"""Tests for 4-phase check_pathfind.py guards (phases 1-4, venue monoculture, coverage boundary).
# Guards own/design/scripts/check_pathfind.py:check
"""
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
        problems, _ = cp.check(DIVERSE_FIELDS, min_rows=5, min_families=3, phase=2)
        self.assertEqual(problems, [])

    def test_phase_3_and_4_check_options_bar_status_quo_and_overturn(self):
        bad_opts = DIVERSE_FIELDS + "\n## Options\n- Option A: new thing\nBar: must be fast.\n"
        p3, _ = cp.check(bad_opts, min_rows=5, min_families=3, phase=3)
        self.assertTrue(any("below the first option" in p for p in p3), p3)
        self.assertTrue(any("status quo" in p for p in p3), p3)

        good_p3 = DIVERSE_FIELDS + "\n## Options\nBar: must pass tests (owner 2026-12-01); kill if >2x cost.\n- Status quo: keep current.\n- Option A: raw stream.\n"
        self.assertEqual(cp.check(good_p3, min_rows=5, min_families=3, phase=3)[0], [])
        p4_missing, _ = cp.check(good_p3, min_rows=5, min_families=3, phase=4)
        self.assertTrue(any("overturn" in p for p in p4_missing), p4_missing)

        good_p4 = good_p3 + "\n## Overturn\nCheapest check: replay 3 real traces; confirmed.\n"
        self.assertEqual(cp.check(good_p4, min_rows=5, min_families=3, phase=4)[0], [])


if __name__ == "__main__":
    unittest.main()
