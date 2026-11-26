"""Tests for tools/owners/owners.py pointer check: protects the owner pointers a blocked commit is sent to."""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import owners  # noqa: E402

ROOT = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=os.path.dirname(os.path.abspath(__file__)),
                      capture_output=True, text=True, check=True).stdout.strip()


def spec(*rows: str):
    with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False) as f:
        f.write("\n".join(rows) + "\n")
    try:
        return owners.load(f.name)
    finally:
        os.unlink(f.name)


SKILLS = {"own/a/SKILL.md": 'Step 2 "Keep it" here.\nA fallback that hides a missing dependency is a defect.\n'}


class StalePointers(unittest.TestCase):
    def test_live_owners_tsv_has_no_stale_pointer(self):
        live = owners.load(os.path.join(ROOT, owners.TOPICS))
        self.assertEqual(owners.stale_pointers(live, owners.Repo(ROOT, None).show), [])

    def test_quoted_phrase_present_passes(self):
        s = spec('t\ta\tstep 2 "A fallback that hides a missing dependency"\t\\bx\\b')
        self.assertEqual(owners.stale_pointers(s, lambda p: SKILLS.get(p, "")), [])

    def test_reworded_owner_line_fails(self):
        s = spec('t\ta\t"A fallback that hides the error is a defect"\t\\bx\\b')
        out = owners.stale_pointers(s, lambda p: SKILLS.get(p, ""))
        self.assertEqual(len(out), 1)
        self.assertIn("not found in own/a/SKILL.md", out[0])

    def test_missing_owner_file_fails(self):
        s = spec('t\tgone\t"Keep it"\t\\bx\\b')
        self.assertIn("is missing", owners.stale_pointers(s, lambda p: SKILLS.get(p, ""))[0])

    def test_unquoted_owner_line_fails(self):
        s = spec('t\ta\tstep 2\t\\bx\\b')
        self.assertIn("quotes no phrase", owners.stale_pointers(s, lambda p: SKILLS.get(p, ""))[0])


if __name__ == "__main__":
    unittest.main()
