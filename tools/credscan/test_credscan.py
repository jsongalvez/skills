"""Stdlib tests for credscan's prefix pass: python3 -m unittest tools/credscan/test_credscan.py
Keys are built at run time from a prefix plus filler, so no key-shaped literal sits in this file."""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import credscan  # noqa: E402

FAKE = {
    "google_api_key": "AIza" + "0" * 35,
    "anthropic_key": "sk-" + "ant-" + "a" * 30,
    "openai_project_key": "sk-" + "proj-" + "b" * 30,
    "openai_key": "sk-" + "c" * 40,
    "github_token": "gh" + "p_" + "d" * 36,
    "github_fine_pat": "github" + "_pat_" + "e" * 70,
    "slack_token": "xo" + "xb-" + "1" * 12,
    "aws_access_key": "AK" + "IA" + "Z" * 16,
    "huggingface_token": "h" + "f_" + "f" * 34,
    "nvidia_key": "nv" + "api-" + "g" * 50,
    "private_key": "-----BEGIN " + "RSA PRIVATE" + " KEY-----",
}


def run(paths):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = credscan.patterns(paths)
    return rc, out.getvalue()


class Patterns(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)

    def write(self, name, text, mode="w"):
        p = os.path.join(self.d.name, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, mode) as f:
            f.write(text)
        return p

    def test_every_pattern_has_a_case_and_names_it_once(self):
        self.assertEqual(set(FAKE), set(credscan.PATTERNS))
        for name, key in FAKE.items():
            p = self.write(f"{name}.jsonl", f'{{"role":"user","text":"here is the key {key} ok"}}\n')
            self.assertEqual(credscan.pattern_hits(p), [(name, 1)], name)

    def test_output_is_name_file_line_never_the_value(self):
        self.write("chat/a.jsonl", "line one\nline two\n" + f"pasted: {FAKE['google_api_key']}\n")
        rc, out = run([self.d.name])
        self.assertEqual(rc, 1)
        self.assertEqual(out, f"google_api_key\t{self.d.name}/chat/a.jsonl:3\n")
        for key in FAKE.values():
            self.assertNotIn(key, out)
            self.assertNotIn(key[4:20], out)

    def test_binary_store_and_single_file_argument(self):
        p = self.write("conv.db", b"\x00\x01SQLite\n\xff" + FAKE["anthropic_key"].encode() + b"\x00", "wb")
        rc, out = run([p])
        self.assertEqual((rc, out), (1, f"anthropic_key\t{p}:2\n"))

    def test_clean_and_near_misses_exit_0(self):
        self.write("ok.txt", "\n".join([
            "AIza" + "0" * 20,                    # too short
            "xAIza" + "0" * 35,                   # prefix inside a longer token
            "sk-" + "short",
            "task-" + "c" * 40,                   # ends in sk- but is one token
            "ghp_ is a GitHub token prefix",      # prose about a prefix
        ]) + "\n")
        self.assertEqual(run([self.d.name]), (0, ""))

    def test_skips_git_dirs_and_symlinks(self):
        self.write(".git/objects/x", FAKE["github_token"] + "\n")
        target = self.write("../outside-" + os.path.basename(self.d.name), FAKE["github_token"] + "\n")
        self.addCleanup(os.remove, target)
        os.symlink(target, os.path.join(self.d.name, "link"))
        self.assertEqual(run([self.d.name]), (0, ""))

    def test_main_dispatch(self):
        p = self.write("x.log", FAKE["slack_token"] + "\n")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = credscan.main(["credscan.py", "patterns", p])
        self.assertEqual((rc, out.getvalue()), (1, f"slack_token\t{p}:1\n"))


if __name__ == "__main__":
    unittest.main()
