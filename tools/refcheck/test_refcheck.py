"""Tests for refcheck.py. Run: python3 tools/refcheck/test_refcheck.py"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refcheck  # noqa: E402


def skill(name, body="", desc="Use when x."):
    return f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n{body}\n"


GOOD = {
    "README.md": "See [verify](own/verify/SKILL.md), `tools/run.py`, `tools/` and `~/.local/bin/x`. "
                 "[site](https://example.com/a) [below](#below) `[name](../name/SKILL.md)`\n```\n[x](gone.md)\n```\n",
    "tools/run.py": "",
    "own/principles/SKILL.md": skill("principles", "[verify](../verify/SKILL.md)"),
    "own/verify/SKILL.md": skill("verify", "[audit](references/audit.md#top) and `src/queue/lease.ts`"),
    "own/verify/references/audit.md": "Back to [verify](../SKILL.md).\n",
}


class RefcheckTests(unittest.TestCase):
    def found(self, **changes):
        files = dict(GOOD)
        for path, text in changes.pop("files", {}).items():
            if text is None:
                del files[path]
            else:
                files[path] = text
        return refcheck.check(files)

    def assertFlags(self, files, *needles):
        found = self.found(files=files)
        self.assertEqual(len(found), len(needles), found)
        for needle, line in zip(needles, found):
            self.assertIn(needle, line)

    def test_a_sound_tree_passes(self):
        self.assertEqual(self.found(), [])

    def test_deleting_a_file_or_entire_top_level_dir_exposes_every_pointer_to_it(self):
        self.assertFlags({"tools/run.py": None, "tools/keep.py": ""}, "README.md:1: `tools/run.py`")
        self.assertFlags({"own/verify/references/audit.md": None}, "own/verify/SKILL.md:7: link to references/audit.md")
        # Deleting the sole file in a top-level dir (`tools/`) must still expose `tools/run.py` in README.md.
        files = dict(GOOD)
        del files["tools/run.py"]
        found = refcheck.check(files, removed=["tools/run.py"])
        self.assertTrue(any("tools/run.py" in line for line in found), found)

    def test_an_unrouted_or_commented_skill_is_flagged(self):
        self.assertFlags({"own/lonely/SKILL.md": skill("lonely")}, "not linked from own/principles/SKILL.md")
        self.assertFlags({"own/principles/SKILL.md": skill("principles", "use `verify`")}, "own/verify/SKILL.md: not linked")
        self.assertFlags(
            {"own/principles/SKILL.md": skill("principles", "<!-- [verify](../verify/SKILL.md) -->")},
            "own/verify/SKILL.md: not linked",
        )

    def test_frontmatter_every_harness_can_load(self):
        folded_over = "---\nname: verify\ndescription: >\n  " + ("word " * 220) + "\n---\n# verify\n"
        folded_ok = "---\nname: verify\ndescription: >\n  Use when: checking folded YAML.\n---\n# verify\n"
        for text, needle in (
            ("# no frontmatter\n", "does not start with frontmatter"),
            (skill("other"), "name must equal the folder name"),
            (skill("verify", desc=""), "1 to 1024 characters"),
            (skill("verify", desc="x" * 1025), "has 1025"),
            (folded_over, "1 to 1024 characters"),
            (skill("verify", desc="Use when: always"), "quote the description"),
        ):
            with self.subTest(needle=needle):
                self.assertFlags({"own/verify/SKILL.md": text}, needle)
        self.assertEqual(self.found(files={"own/verify/SKILL.md": skill("verify", desc='"Use when: always"')}), [])
        self.assertEqual(self.found(files={"own/verify/SKILL.md": skill("verify", desc="x" * 1024)}), [])
        self.assertEqual(self.found(files={"own/verify/SKILL.md": folded_ok}), [])

    def test_a_folder_without_a_skill_file_is_flagged(self):
        self.assertFlags({"own/empty/notes.md": "hi\n"}, "own/empty/SKILL.md: missing")

    def test_repo_relative_commands_and_own_backticks_are_flagged_in_skills(self):
        for cmd in (
            "python3 tools/x.py",
            "python scripts/x.py --y",
            "bash ./scripts/x.sh",
            "`node tools/x.mjs`",
            "uv run tools/derive/derive.py",
            "python3 own/retrospective/scripts/digest.py",
            "bash ./install.sh",
        ):
            with self.subTest(cmd=cmd):
                self.assertFlags({"own/verify/SKILL.md": skill("verify", cmd)}, "repo-relative path")
        self.assertFlags({"own/verify/SKILL.md": skill("verify", "See `own/missing/SKILL.md`.")}, "own/missing/SKILL.md")
        self.assertEqual(self.found(files={"README.md": "python3 tools/run.py\n"}), [])
        self.assertEqual(self.found(files={"own/verify/SKILL.md": skill("verify", "Run `skills-digest --days 7`.")}), [])

    def test_judges_the_staged_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            for path, text in GOOD.items():
                os.makedirs(os.path.dirname(os.path.join(tmp, path)) or tmp, exist_ok=True)
                with open(os.path.join(tmp, path), "w", encoding="utf-8") as fh:
                    fh.write(text)
            for args in (["init", "-q"], ["add", "README.md", "own"]):  # tools/run.py exists but is not staged
                subprocess.run(["git", "-C", tmp, *args], check=True, env=env)
            self.assertEqual(refcheck.check(refcheck.staged(tmp)), [])  # no tracked tools/, so not a repo path
            open(os.path.join(tmp, "tools", "other.py"), "w").close()
            subprocess.run(["git", "-C", tmp, "add", "tools/other.py"], check=True, env=env)
            self.assertEqual(len(refcheck.check(refcheck.staged(tmp))), 1)


if __name__ == "__main__":
    unittest.main()
