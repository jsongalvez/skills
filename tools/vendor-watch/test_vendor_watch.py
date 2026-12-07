import datetime
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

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

    def test_upstreams_tsv_check_and_bump(self):
        with tempfile.TemporaryDirectory() as tmp:
            tsv = os.path.join(tmp, "upstreams.tsv")
            cache = os.path.join(tmp, "cache.json")
            with open(tsv, "w", encoding="utf-8") as fh:
                fh.write("# comment\n")
                fh.write("demo\thttps://github.com/org/demo\t1111111\tplugins/p\tskills/*\t\n")
            rows = vw.read_upstreams_tsv(tsv)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["name"], "demo")
            self.assertEqual(rows[0]["SUBDIR"], "plugins/p")

            fake_resp = {
                "ahead_by": 2,
                "files": [{"filename": "plugins/p/skills/fresh/SKILL.md", "status": "added"}],
            }
            with mock.patch.object(vw, "github", return_value=fake_resp) as gh:
                data = vw.check(upstreams_path=tsv, cache_path=cache)
            gh.assert_called_once_with("https://api.github.com/repos/org/demo/compare/1111111...HEAD")
            self.assertEqual(data["vendors"]["demo"]["new"], ["skills/fresh"])
            self.assertEqual(json.load(open(cache))["vendors"]["demo"]["ahead_by"], 2)

            self.assertTrue(vw.bump_upstream("demo", "2222222", path=tsv))
            self.assertEqual(vw.read_upstreams_tsv(tsv)[0]["SHA"], "2222222")
            self.assertFalse(vw.bump_upstream("missing", "3333333", path=tsv))
            with self.assertRaises(ValueError):
                vw.bump_upstream("demo", "not-a-sha!", path=tsv)

    def test_repo_upstreams_tsv_parses_cleanly(self):
        rows = vw.read_upstreams_tsv(vw.UPSTREAMS)
        self.assertGreaterEqual(len(rows), 6)
        self.assertTrue(all(r["REPO"].startswith("https://github.com/") and len(r["SHA"]) >= 7 for r in rows))


if __name__ == "__main__":
    unittest.main()
