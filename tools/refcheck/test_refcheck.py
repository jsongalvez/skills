#!/usr/bin/env python3
"""Tests for refcheck's reach check: an own/ skill nothing links to must declare discovery: index-only.
Run: python3 tools/refcheck/test_refcheck.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from refcheck import unreachable  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
