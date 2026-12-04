import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vendor_watch as vw  # noqa: E402


class SkillChanges(unittest.TestCase):
    """Guards the distill queue: a new upstream skill must show up, not vanish in the mapping."""

    def test_new_and_changed_skills_by_glob(self):
        files = [
            {"filename": "be-new/SKILL.md", "status": "added"},
            {"filename": "be-new/README.md", "status": "added"},
            {"filename": "modsmith/references/x.md", "status": "modified"},
            {"filename": "README.md", "status": "modified"},
        ]
        self.assertEqual(vw.skill_changes(files, "", "*"), (["be-new"], ["modsmith"]))

    def test_nested_glob_and_subdir(self):
        files = [{"filename": "pkg/skills/eng/tdd/SKILL.md", "status": "modified"},
                 {"filename": "other/skills/eng/x/SKILL.md", "status": "added"}]
        self.assertEqual(vw.skill_changes(files, "pkg", "skills/*/*"), ([], ["skills/eng/tdd"]))

    def test_uncopied_paths_stay_quiet(self):
        files = [{"filename": "skills/in-progress/x/SKILL.md", "status": "added"},
                 {"filename": "skills/misc/y/SKILL.md", "status": "added"}]
        self.assertEqual(vw.skill_changes(files, "", "skills/*/*", "LICENSE skills/misc"), (["skills/misc/y"], []))

    def test_line_quiet_when_current_loud_when_stale(self):
        now = datetime.datetime(2026, 12, 10, tzinfo=datetime.timezone.utc)
        fresh = {"checked": "2026-12-09T00:00:00+00:00", "vendors": {"a": {"ahead_by": 0, "new": [], "changed": []}}}
        self.assertEqual(vw.format_line(fresh, now), "")
        stale = dict(fresh, checked="2026-12-01T00:00:00+00:00")
        self.assertIn("stale", vw.format_line(stale, now))


if __name__ == "__main__":
    unittest.main()
