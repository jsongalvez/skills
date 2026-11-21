"""Tests for tools/copy-check/copy_check.py: protects single-source duplicate detection."""
import io
import os
import sys
import unittest
from contextlib import redirect_stderr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import copy_check  # noqa: E402


class CopyCheckTests(unittest.TestCase):
    def test_detects_new_six_word_run_and_ratchets_old_overlap(self):
        shared = "every guarantee lives at the strongest layer"
        new = {"a.md": f"Intro {shared} end.", "b.md": f"Other {shared} tail."}
        buf = io.StringIO()
        with redirect_stderr(buf):
            n = copy_check.report(new, {"a.md": "Intro end.", "b.md": new["b.md"]}, ["a.md"], ratchet=True)
        self.assertEqual(n, 1)
        self.assertIn("share 1 run(s)", buf.getvalue())

        # Same overlap already existed in old -> ratchet stays quiet
        buf2 = io.StringIO()
        with redirect_stderr(buf2):
            n2 = copy_check.report(new, new, ["a.md"], ratchet=True)
        self.assertEqual(n2, 0)
        self.assertEqual(buf2.getvalue(), "")

    def test_principles_block_regex_strips_generated_copy(self):
        raw = "Head <!-- principles:start (auto) -->\nfoo bar baz\n<!-- principles:end --> Tail"
        cleaned = copy_check.BLOCK.sub(" ", raw)
        self.assertNotIn("foo bar baz", cleaned)
        self.assertIn("Head", cleaned)
        self.assertIn("Tail", cleaned)


if __name__ == "__main__":
    unittest.main()
