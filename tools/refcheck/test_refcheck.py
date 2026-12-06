#!/usr/bin/env python3
"""Tests for refcheck's reach and skill-reference graph (cycle & fanout) checks.
Run: python3 tools/refcheck/test_refcheck.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refcheck import MAX_SKILL_FANOUT, skill_graph_findings, unreachable  # noqa: E402

FM = "---\nname: {n}\ndescription: Use when x.\n---\n\n# {n}\n"
INDEX_ONLY = "---\nname: {n}\ndescription: Use when x.\nmetadata:\n  discovery: index-only\n---\n\n# {n}\n"


class Reach(unittest.TestCase):
    def test_unlinked_skill_without_tag_fails(self):
        texts = {"a": FM.format(n="a") + "Then run `b`.\n", "b": FM.format(n="b"), "lone": FM.format(n="lone")}
        self.assertEqual(unreachable(texts), ["a", "lone"])

    def test_link_forms_count(self):
        for line in ["Run `lone`.", "See `lone` step 3.", "Read own/lone/SKILL.md.", "[x](../lone/SKILL.md)"]:
            texts = {"a": FM.format(n="a") + line + "\n", "lone": FM.format(n="lone") + "Back to `a`.\n"}
            self.assertEqual(unreachable(texts), [], line)

    def test_bare_word_and_self_link_do_not_count(self):
        texts = {"a": FM.format(n="a") + "We distill lone verdicts; own/lonely/ too.\n",
                 "lone": FM.format(n="lone") + "I am `lone`, see `a`.\n"}
        self.assertEqual(unreachable(texts), ["lone"])

    def test_index_only_tag_passes_only_in_frontmatter(self):
        tagged = {"a": FM.format(n="a") + "`b`\n", "b": INDEX_ONLY.format(n="b") + "`a`\n"}
        self.assertEqual(unreachable(tagged), [])
        in_body = {"a": FM.format(n="a"), "b": FM.format(n="b") + "discovery: index-only\n`a`\n"}
        self.assertEqual(unreachable(in_body), ["b"])


class SkillGraph(unittest.TestCase):
    def test_acyclic_dag_within_fanout_passes(self):
        texts = {
            "principles": FM.format(n="principles") + "`a` `b` `c` `d` `e`\n",
            "a": FM.format(n="a") + "See `b`, `c`, `principles`.\n",
            "b": FM.format(n="b") + "See `c`, `d`, `principles`.\n",
            "c": FM.format(n="c") + "See `d`.\n",
            "d": FM.format(n="d") + "Leaf referencing `principles`.\n",
            "e": FM.format(n="e") + "Leaf.\n",
        }
        self.assertEqual(skill_graph_findings(texts), [])

    def test_two_node_cycle_fails(self):
        texts = {
            "a": FM.format(n="a") + "Open `b`.\n",
            "b": FM.format(n="b") + "Open `a`.\n",
        }
        findings = skill_graph_findings(texts)
        self.assertEqual(len(findings), 1)
        self.assertIn("cycle: skill reference cycle a -> b -> a", findings[0][2])

    def test_three_node_cycle_fails(self):
        texts = {
            "a": FM.format(n="a") + "Open `b`.\n",
            "b": FM.format(n="b") + "Open `c`.\n",
            "c": FM.format(n="c") + "Open `a`.\n",
        }
        findings = skill_graph_findings(texts)
        self.assertEqual(len(findings), 1)
        self.assertIn("cycle: skill reference cycle a -> b -> c -> a", findings[0][2])

    def test_excessive_fanout_fails_and_router_is_exempt(self):
        targets = [f"s{i}" for i in range(MAX_SKILL_FANOUT + 1)]
        texts = {
            "principles": FM.format(n="principles") + " ".join(f"`{t}`" for t in targets) + " `hub`\n",
            "hub": FM.format(n="hub") + " ".join(f"`{t}`" for t in targets) + " `principles`\n",
        }
        for t in targets:
            texts[t] = FM.format(n=t) + "Leaf.\n"
        findings = skill_graph_findings(texts)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0][0], "own/hub/SKILL.md")
        self.assertIn(f"fanout: links {MAX_SKILL_FANOUT + 1} other own/ skills", findings[0][2])


if __name__ == "__main__":
    unittest.main()
