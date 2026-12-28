"""Tests for check_public.py. Private-looking strings are assembled here, since this file is scanned too.
Run: python3 tools/test_check_public.py"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
HOME_DIR = "/ho" + "me/alice/notes.md"
MOUNT = "/mn" + "t/disk1/data"
CHAT = "see i" + "=12345"


class CheckPublicTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo, self.home = os.path.join(tmp.name, "repo"), os.path.join(tmp.name, "h")
        os.makedirs(os.path.join(self.repo, "tools"))
        os.makedirs(self.home)
        with open(os.path.join(HERE, "check_public.py"), encoding="utf-8") as fh:
            self.write("tools/check_public.py", fh.read())
        self.git("init", "-q")
        self.git("add", "-A")

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", "-C", self.repo, *args], check=True, capture_output=True, env=env)

    def write(self, path, text):
        full = os.path.join(self.repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(text)
        return full

    def run_check(self, *args, terms=None):
        env = {"PATH": os.environ["PATH"], "HOME": self.home}
        if terms is not None:
            env["SKILLS_PRIVATE_TERMS"] = terms
        return subprocess.run([sys.executable, os.path.join(self.repo, "tools/check_public.py"), *args],
                              capture_output=True, text=True, env=env)

    def test_its_own_source_placeholders_and_folders_named_home_pass(self):
        self.write("a.md", "clone into /home/user/skills or ~/skills\n")
        self.write("tests/data/ho" + "me/logs/a.txt", "ok\n")
        self.git("add", "-A")
        p = self.run_check()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("only general shapes were checked", p.stderr)  # a partial check never looks like a full one

    def test_general_shapes_are_caught_in_any_tracked_file_and_not_echoed(self):
        for path in ("own/x/SKILL.md", "tests/testdata/log.jsonl", "evidence.md", "LICENSE"):
            for text in (HOME_DIR, MOUNT, CHAT):
                with self.subTest(path=path, text=text):
                    self.write(path, "ok\n" + text + "\n")
                    self.git("add", "-A")
                    p = self.run_check()
                    self.assertEqual(p.returncode, 1)
                    self.assertIn(f"{path}:2:", p.stderr)
                    self.assertNotIn(text, p.stderr)
                    self.write(path, "ok\n")
                    self.git("add", "-A")

    def test_reads_what_is_staged_not_what_is_on_disk(self):
        self.write("a.md", MOUNT)
        self.git("add", "-A")
        self.write("a.md", "fixed on disk, not staged\n")
        self.assertEqual(self.run_check().returncode, 1)

    def test_private_names_come_from_a_list_outside_the_repo(self):
        terms = os.path.join(self.home, "terms.txt")
        with open(terms, "w", encoding="utf-8") as fh:
            fh.write("# my hosts\n  # indented comment must be ignored\n\nsecret[-_]?host\n")
        self.write("a.md", "ssh Secret-Host\n  # indented comment must be ignored\n")
        self.write("docs/secret_host.md", "clean text, private name\n")
        self.git("add", "-A")
        p = self.run_check(terms=terms)
        self.assertEqual(p.returncode, 1)
        self.assertIn("a.md:1: private-terms line 4", p.stderr)
        self.assertIn("docs/secret_host.md:file name", p.stderr)
        self.assertNotIn("private-terms line 2", p.stderr)

    def test_a_named_list_that_cannot_be_read_fails(self):
        self.assertNotEqual(self.run_check(terms=os.path.join(self.home, "absent.txt")).returncode, 0)

    def test_files_given_by_name_are_checked_instead(self):
        body = os.path.join(self.home, "pr.md")
        with open(body, "w", encoding="utf-8") as fh:
            fh.write(f"moved from {MOUNT}\n")
        self.assertEqual(self.run_check(body).returncode, 1)

    def home_draft(self, text):
        # A second slash preserves the absolute-home shape inside an isolated fixture.
        relative = "ho" + "me/alice/draft.md"
        self.write(relative, text)
        return f"{self.repo}//{relative}"

    def test_clean_home_draft_passes_without_scanning_parent_directories(self):
        draft = self.home_draft("Plain draft.\n")
        p = self.run_check(draft)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn(draft, p.stderr)

    def test_dirty_home_draft_is_rejected_without_echoing_content_or_path(self):
        private = "fixture-private-draft-term"
        terms = self.write("terms.txt", private + "\n")
        draft = self.home_draft(f"Plain draft.\n{private}\n")
        p = self.run_check(draft, terms=terms)
        self.assertEqual(p.returncode, 1)
        self.assertIn("draft.md:2: private-terms line 1", p.stderr)
        self.assertNotIn(draft, p.stderr)
        self.assertNotIn(private, p.stderr)

    def test_files_with_the_same_basename_are_all_checked(self):
        dirty = self.write("first/draft.md", MOUNT)
        clean = self.write("second/draft.md", "Plain draft.\n")
        p = self.run_check(dirty, clean)
        self.assertEqual(p.returncode, 1)
        self.assertIn("draft.md:1: a mounted disk", p.stderr)
        self.assertNotIn(MOUNT, p.stderr)


if __name__ == "__main__":
    unittest.main()
