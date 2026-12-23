"""Tests for derive.py. Run: python3 tools/derive/test_derive.py"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import derive  # noqa: E402

README = "# x\n\n<!-- derive:skills:start -->\nstale\n<!-- derive:skills:end -->\n\nkeep me\n"


class DeriveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.join(os.path.realpath(tmp.name), "repo")
        os.makedirs(self.root)
        self.git("init", "-q")
        self.write("README.md", README)
        for name in ("principles", "alpha"):
            self.skill(name)
        patch = mock.patch.object(derive, "ROOT", self.root)
        patch.start()
        self.addCleanup(patch.stop)

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", "-C", self.root, *args], check=True, capture_output=True, env=env)

    def write(self, path, text):
        full = os.path.join(self.root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)

    def read(self, path):
        with open(os.path.join(self.root, path), encoding="utf-8") as fh:
            return fh.read()

    def skill(self, name, desc="Use when a | b."):
        self.write(f"own/{name}/SKILL.md", f"---\nname: {name}\ndescription: {desc}\n---\n# {name}\n")

    def settings(self, data):
        self.write("../settings.json", json.dumps(data))
        path = os.path.join(self.root, "..", "settings.json")
        shared = os.path.join(self.root, "..", "shared")
        os.makedirs(shared, exist_ok=True)
        with mock.patch.dict(os.environ, {"AGENTS_SKILLS_DIR": shared}):
            self.assertEqual(derive.pi_settings(path), 0)
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)

    def test_write_then_check_agree(self):
        derive.write_all()
        self.git("add", "-A")
        self.assertEqual(derive.check_all(), 0)
        readme = self.read("README.md")
        self.assertIn("| [alpha](own/alpha/SKILL.md) | Use when a \\| b. |", readme)
        self.assertTrue(readme.endswith("keep me\n"))
        self.assertIn("2 agent skills", json.loads(self.read(".claude-plugin/plugin.json"))["description"])

    def test_check_judges_what_is_staged(self):
        derive.write_all()
        self.git("add", "-A")
        self.skill("beta")
        self.assertEqual(derive.check_all(), 0)  # not staged, so not part of this commit
        self.git("add", "own/beta")
        self.assertEqual(derive.check_all(), 1)
        derive.write_all()
        self.assertEqual(derive.check_all(), 1)  # regenerated but not staged: the commit would still be stale
        self.git("add", "-A")
        self.assertEqual(derive.check_all(), 0)

    def test_claude_manifest_sets_no_version_to_bump(self):
        derive.write_all()
        self.assertNotIn("version", json.loads(self.read(".claude-plugin/plugin.json")))
        self.assertIn("version", json.loads(self.read(".codex-plugin/plugin.json")))

    def test_a_readme_without_markers_is_an_error(self):
        self.write("README.md", "# x\n")
        with self.assertRaises(SystemExit):
            derive.write_all()

    def test_pi_settings_changes_only_entries_into_this_repo(self):
        own = os.path.join(self.root, "own")
        out = self.settings({
            "theme": "día",
            "skills": ["/opt/other-skill", f"{own}/alpha", f"{own}/gone", f"{self.root}/vendor/gone", "!/opt/hidden"],
            "extensions": [
                "/opt/user.ts",
                f"{self.root}/hooks/session-start/pi-bootstrap.ts",
                f"{self.root}/runtime/adapters/pi-policy.ts",
                f"{self.root}/tools/intake-gate/pi-intake-gate.ts",
                f"{self.root}/tools/plain-guard/pi-egress.ts",
            ],
        })
        self.assertEqual(out["skills"], ["/opt/other-skill", f"{own}/alpha", "!/opt/hidden", f"{own}/principles"])
        self.assertEqual(out["extensions"], ["/opt/user.ts"])
        self.assertEqual(out["theme"], "día")

    def test_pi_settings_second_run_writes_nothing(self):
        path = os.path.join(self.root, "..", "settings.json")
        self.settings({"skills": []})
        os.utime(path, (1, 1))
        with mock.patch.dict(os.environ, {"AGENTS_SKILLS_DIR": os.path.join(self.root, "..", "shared")}):
            derive.pi_settings(path)
        self.assertEqual(os.stat(path).st_mtime, 1)

    def test_pi_settings_hides_only_our_links_in_the_shared_folder(self):
        shared = os.path.join(self.root, "..", "shared")
        os.makedirs(os.path.join(shared, "theirs"))
        # Single link is hidden too, and replaced cleanly when a second link arrives.
        os.symlink(os.path.join(self.root, "own", "alpha"), os.path.join(shared, "alpha"))
        out1 = self.settings({"skills": [f"!{shared}/mine"]})["skills"]
        self.assertEqual([e for e in out1 if e.startswith("!")], [f"!{shared}/mine", f"!{shared}/alpha"])
        os.symlink(os.path.join(self.root, "own", "principles"), os.path.join(shared, "principles"))
        out2 = self.settings({"skills": [f"!{shared}/{{old,older}}", f"!{shared}/alpha", f"!{shared}/mine"]})["skills"]
        self.assertEqual([e for e in out2 if e.startswith("!")], [f"!{shared}/mine", f"!{shared}/{{alpha,principles}}"])

    def test_extract_description_frontmatter_only_and_quotes(self):
        self.skill("single", desc="'Quoted: single'")
        self.write("own/folded/SKILL.md", "---\nname: folded\ndescription: >\n  Line one\n  line two.\n---\n\ndescription: body noise\n")
        derive.write_all()
        readme = self.read("README.md")
        self.assertIn("| [single](own/single/SKILL.md) | Quoted: single |", readme)
        self.assertIn("| [folded](own/folded/SKILL.md) | Line one line two. |", readme)
        self.assertNotIn("body noise", readme)

    def test_no_pi_means_no_settings_file(self):
        path = os.path.join(self.root, "..", "absent.json")
        self.assertEqual(derive.pi_settings(path), 0)
        self.assertFalse(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
