"""Tests for tools/owners/owners.py: protects single-owner topic enforcement."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import owners  # noqa: E402


class OwnersTests(unittest.TestCase):
    def setUp(self):
        self.spec = (
            [("ask", "principles", '"Asking him anything"', re.compile(r"\bask the owner\b", re.I))],
            ["own/pathfinder/references/sources.md"],
        )

    def test_blocks_restatement_outside_owner_without_pointer(self):
        lines = {"own/orient/SKILL.md": [(10, "Always ask the owner before editing.")]}
        hits = owners.check(lines, self.spec)
        self.assertEqual(len(hits), 1)
        self.assertIn("topic 'ask'", hits[0])

    def test_allows_owner_named_pointer_frontmatter_and_exempt(self):
        lines = {
            "own/principles/SKILL.md": [(5, "Always ask the owner before spending.")],
            "own/orient/SKILL.md": [
                (3, "description: Ask the owner when unsure."),
                (12, "See `principles` on when to ask the owner."),
            ],
            "own/pathfinder/references/sources.md": [(8, "Recorded rule: ask the owner.")],
        }
        self.assertEqual(owners.check(lines, self.spec), [])


if __name__ == "__main__":
    unittest.main()
