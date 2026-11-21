"""Tests for tools/derive/derive.py: protects derived README, pi settings, and plugin manifests."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import derive  # noqa: E402


def _git(cwd: str, *args: str) -> None:
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True, text=True)


class DeriveTests(unittest.TestCase):
    def _make_repo(self, root: str) -> None:
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "t@example.com")
        _git(root, "config", "user.name", "T")
        for s in ("alpha", "beta"):
            os.makedirs(os.path.join(root, "own", s))
            with open(os.path.join(root, "own", s, "SKILL.md"), "w") as f:
                f.write(f"---\nname: {s}\ndescription: {s}.\n---\n# {s}\n")
        with open(os.path.join(root, "README.md"), "w") as f:
            f.write("# skills\n- `own/` — skills I wrote: alpha.\n")
        _git(root, "add", ".")
        _git(root, "commit", "-qm", "init")

    def test_readme_detects_and_rewrites_stale_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            with mock.patch.object(derive, "ROOT", tmp):
                self.assertEqual(derive.readme(None), 1)
                with open(os.path.join(tmp, "README.md")) as fh:
                    self.assertIn("alpha, beta.", fh.read())
                _git(tmp, "add", "README.md")
                self.assertEqual(derive.readme(None), 0)

    def test_manifests_derive_and_validate_staged_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            with mock.patch.object(derive, "ROOT", tmp):
                self.assertEqual(derive.manifests(None), 1)
                with open(os.path.join(tmp, ".claude-plugin/plugin.json")) as fh:
                    claude = json.load(fh)
                with open(os.path.join(tmp, ".codex-plugin/plugin.json")) as fh:
                    codex = json.load(fh)
                self.assertEqual(claude["skills"], "./own")
                self.assertEqual(codex["skills"], "./own/")
                self.assertIn("alpha, beta", claude["description"])
                _git(tmp, "add", ".claude-plugin", ".codex-plugin", ".agents")
                self.assertEqual(derive.manifests(None), 0)

    def test_pi_settings_syncs_own_and_preserves_vendor(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            cfg = os.path.join(tmp, "settings.json")
            with open(cfg, "w") as f:
                json.dump({"skills": [f"{tmp}/vendor/foo", f"{tmp}/own/alpha", f"{tmp}/own/gone"]}, f)
            with mock.patch.object(derive, "ROOT", tmp):
                self.assertEqual(derive.pi_settings(cfg), 0)
            with open(cfg) as fh:
                out = json.load(fh)["skills"]
            self.assertIn(f"{tmp}/vendor/foo", out)
            self.assertTrue(any(p.endswith("/own/beta") for p in out))
            self.assertFalse(any(p.endswith("/own/gone") for p in out))


if __name__ == "__main__":
    unittest.main()
