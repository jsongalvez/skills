"""Tests for check_pathfind.py venue-monoculture and coverage-boundary guards.
# Guards own/pathfinder/scripts/check_pathfind.py:check
"""
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_pathfind as cp


BASE_HEADER = """# Pathfind: test
Past runs searched: none.

## Goal
Goal text.

## Problem
Problem text.

## Shapes
Shape A.

## Fields
| shape | family | field | concept | mechanism | condition | breaks here | source | verdict |
|---|---|---|---|---|---|---|---|---|
"""


def _row(shape, family, field, source, verdict="fit-with-change"):
    return f"| {shape} | {family} | {field} | term | steps | cond | limit | {source} | {verdict} |\n"


class TestCheckPathfindCoverage(unittest.TestCase):
    def test_catches_real_acl_arxiv_monoculture_and_missing_boundary(self):
        # Mirrors fieldmap-P1 (4/6 = 66.7% ACL/arXiv) and missing Coverage boundary.
        doc = BASE_HEADER
        doc += _row("A", "medicine", "epidemiology", "https://www.acpjournals.org/doi/10.7326/x", "best fit")
        doc += _row("A", "publishing", "editorial", "https://www.evercrestpublishing.com/blog/guide")
        doc += _row("A", "nlp", "mt-qe", "https://arxiv.org/html/2504.11582v3")
        doc += _row("A", "nlp", "mt-meta", "https://arxiv.org/abs/2610.33741")
        doc += _row("A", "nlp", "web-novel", "https://aclanthology.org/2026.emnlp-main.1959/")
        doc += _row("A", "linguistics", "lit-eval", "https://aclanthology.org/2025.emnlp-main.1482.pdf")
        problems, _ = cp.check(doc, min_rows=5, min_families=3, step=4)
        joined = "\n".join(problems)
        self.assertIn("Coverage boundary", joined)
        self.assertIn("academic venue monoculture", joined)

    def test_catches_per_shape_monoculture_even_when_other_shape_is_diverse(self):
        # Shape A is 3/3 ACL/arXiv + 2 'my inference'; Shape B is 5/5 diverse hosts.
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
        problems, _ = cp.check(doc, min_rows=5, min_families=3, step=4)
        self.assertTrue(any('shape "A": academic venue monoculture' in p for p in problems), problems)

    def test_rejects_bare_placeholder_coverage_boundary(self):
        doc = BASE_HEADER
        doc += _row("A", "medicine", "f1", "https://fda.gov/a", "best fit")
        doc += _row("A", "aviation", "f2", "https://faa.gov/b")
        doc += _row("A", "law", "f3", "https://uspto.gov/c")
        doc += _row("A", "manufacturing", "f4", "https://nist.gov/d")
        doc += _row("A", "software", "f5", "https://sre.google/e")
        doc += "\nCoverage boundary: TBD\n"
        problems, _ = cp.check(doc, min_rows=5, min_families=3, step=4)
        self.assertTrue(any("Coverage boundary" in p for p in problems), problems)

    def test_passes_diverse_sources_and_title_labeled_vertex_redirects(self):
        doc = BASE_HEADER
        doc += _row("A", "medicine", "fda", "[FDA Guidance](https://vertexaisearch.cloud.google.com/grounding-api-redirect/aaa)", "best fit")
        doc += _row("A", "aerospace", "nasa", "[NASA TLYF](https://vertexaisearch.cloud.google.com/grounding-api-redirect/bbb)")
        doc += _row("A", "firefighting", "nwcg", "[nwcg.gov](https://vertexaisearch.cloud.google.com/grounding-api-redirect/ccc)")
        doc += _row("A", "law", "uspto", "https://www.uspto.gov/web/offices/pac/mpep/s904.html")
        doc += _row("A", "software", "sre", "https://sre.google/sre-book/handling-overload/")
        doc += "\nCoverage boundary: searched-hits medicine, aerospace, firefighting, law, SRE; searched-empty none; not-searched maritime; unindexed private X.\n"
        problems, _ = cp.check(doc, min_rows=5, min_families=3, step=4)
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
