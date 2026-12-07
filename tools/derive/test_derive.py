"""Tests for tools/derive/derive.py: protects derived README blocks, pi settings, and plugin manifests."""
import hashlib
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


README_TEMPLATE = """# skills

<!-- derive:tokens:start -->
stale tokens
<!-- derive:tokens:end -->

<!-- derive:evals:start -->
stale evals
<!-- derive:evals:end -->

<!-- derive:skills:start -->
stale skills
<!-- derive:skills:end -->

<!-- derive:vendor:start -->
stale vendor
<!-- derive:vendor:end -->
"""


class DeriveTests(unittest.TestCase):
    def _make_repo(self, root: str) -> None:
        _git(root, "init", "-q")
        _git(root, "config", "user.email", "t@example.com")
        _git(root, "config", "user.name", "T")
        os.makedirs(os.path.join(root, "own", "principles"))
        p_text = "---\nname: principles\ndescription: router.\n---\n# Principles\n- Route -> `alpha`.\n"
        with open(os.path.join(root, "own", "principles", "SKILL.md"), "w") as f:
            f.write(p_text)
        for s in ("alpha", "beta"):
            os.makedirs(os.path.join(root, "own", s))
            with open(os.path.join(root, "own", s, "SKILL.md"), "w") as f:
                f.write(f"---\nname: {s}\ndescription: {s} skill.\n---\n# {s}\nBody for {s}.\n")
        os.makedirs(os.path.join(root, "evals", "cases"))
        os.makedirs(os.path.join(root, "evals", "results"))
        with open(os.path.join(root, "evals", "GAUGE"), "w") as f:
            f.write("test/gauge-free\n")
        with open(os.path.join(root, "evals", "cases", "alpha-P1.md"), "w") as f:
            f.write("---\nskill: alpha\nkind: positive\n---\nprompt\n")
        with open(os.path.join(root, "own", "alpha", "SKILL.md"), "rb") as fh:
            alpha_sha = hashlib.sha256(fh.read()).hexdigest()[:12]
        with open(os.path.join(root, "evals", "results", "2026-11-23T000000Z-test.jsonl"), "w") as f:
            f.write(json.dumps({"case": "alpha-P1", "skill": "alpha", "verdict": "PASS", "model": "test/gauge-free", "skill_sha": alpha_sha}) + "\n")
        os.makedirs(os.path.join(root, "vendor", "vpack", "skills", "v1"))
        with open(os.path.join(root, "vendor", "vpack", "UPSTREAM"), "w") as f:
            f.write('REPO=https://github.com/example/vpack\nSHA=1234567890abcdef\nSKILLS="skills/*"\n')
        with open(os.path.join(root, "vendor", "vpack", "LICENSE"), "w") as f:
            f.write("MIT License\n")
        with open(os.path.join(root, "vendor", "vpack", "skills", "v1", "SKILL.md"), "w") as f:
            f.write("---\nname: v1\ndescription: v1.\n---\n# v1\n")
        with open(os.path.join(root, "README.md"), "w") as f:
            f.write(README_TEMPLATE)
        _git(root, "add", ".")
        _git(root, "commit", "-qm", "init")

    def test_readme_detects_and_rewrites_all_derived_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            with mock.patch.object(derive, "ROOT", tmp):
                self.assertEqual(derive.readme(None), 1)
                with open(os.path.join(tmp, "README.md"), encoding="utf-8") as fh:
                    text = fh.read()
                self.assertIn("[alpha](own/alpha/SKILL.md)", text)
                self.assertIn("Discovered via skill index, not in always-on router (1):** [beta](own/beta/SKILL.md)", text)
                self.assertIn("1/1 PASS", text)
                self.assertIn("`vendor/vpack/` | 1 | MIT", text)
                _git(tmp, "add", "README.md")
                self.assertEqual(derive.readme(None), 0)

    def test_readme_precommit_reads_staged_index_not_untracked_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            with mock.patch.object(derive, "ROOT", tmp):
                self.assertEqual(derive.readme(None, write_only=True), 0)
                _git(tmp, "add", "README.md")
                self.assertEqual(derive.readme(None), 0)
                # Untracked skill & eval file must NOT break staged pre-commit check.
                os.makedirs(os.path.join(tmp, "own", "untracked"))
                with open(os.path.join(tmp, "own", "untracked", "SKILL.md"), "w") as f:
                    f.write("---\nname: untracked\ndescription: u.\n---\n# u\n")
                self.assertEqual(derive.readme(None), 0)
                # Once staged, pre-commit catches staleness and rewrites README.md.
                _git(tmp, "add", "own/untracked/SKILL.md")
                self.assertEqual(derive.readme(None), 1)
                with open(os.path.join(tmp, "README.md"), encoding="utf-8") as fh:
                    self.assertIn("[untracked](own/untracked/SKILL.md)", fh.read())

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
                self.assertEqual(claude["license"], "MIT")
                self.assertEqual(codex["license"], "MIT")
                self.assertIn("alpha, beta", claude["description"])
                _git(tmp, "add", ".claude-plugin", ".codex-plugin", ".agents")
                self.assertEqual(derive.manifests(None), 0)

    def test_vendor_block_renders_upstreams_tsv_when_no_vendor_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            _git(tmp, "rm", "-rq", "vendor")
            with open(os.path.join(tmp, "upstreams.tsv"), "w", encoding="utf-8") as fh:
                fh.write("# watched upstreams\ndemo\thttps://github.com/org/demo\tabcdef123456\t\tskills/*\t\n")
            _git(tmp, "add", "upstreams.tsv")
            with mock.patch.object(derive, "ROOT", tmp):
                self.assertEqual(derive.readme(None, write_only=True), 0)
                txt = open(os.path.join(tmp, "README.md"), encoding="utf-8").read()
            self.assertIn("`demo` | [org/demo](https://github.com/org/demo) (`abcdef1`)", txt)
            self.assertIn("0 local vendored copies", txt)

    def test_pi_settings_syncs_own_and_preserves_vendor(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            os.makedirs(os.path.join(tmp, "hooks", "session-start"))
            with open(os.path.join(tmp, "hooks", "session-start", "pi-bootstrap.ts"), "w") as f:
                f.write("export default function() {}\n")
            cfg = os.path.join(tmp, "settings.json")
            with open(cfg, "w") as f:
                json.dump(
                    {
                        "skills": [f"{tmp}/vendor/foo", f"{tmp}/own/alpha", f"{tmp}/own/gone"],
                        "extensions": ["/opt/user-ext.ts"],
                    },
                    f,
                )
            with mock.patch.object(derive, "ROOT", tmp):
                self.assertEqual(derive.pi_settings(cfg), 0)
            with open(cfg) as fh:
                data = json.load(fh)
            out = data["skills"]
            self.assertIn(f"{tmp}/vendor/foo", out)
            self.assertTrue(any(p.endswith("/own/beta") for p in out))
            self.assertFalse(any(p.endswith("/own/gone") for p in out))
            self.assertIn("/opt/user-ext.ts", data["extensions"])
            self.assertTrue(any(p.endswith("/hooks/session-start/pi-bootstrap.ts") for p in data["extensions"]))

    def test_pi_settings_hides_our_shared_folder_links(self):
        # Guards quota: every visible skill's description is sent on every pi turn (~7.9k tok for vendor packs).
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            agents = os.path.join(tmp, "agents")
            os.makedirs(agents)
            os.symlink(os.path.join(tmp, "own", "alpha"), os.path.join(agents, "alpha"))
            os.symlink(os.path.join(tmp, "own", "beta"), os.path.join(agents, "beta"))
            os.makedirs(os.path.join(agents, "theirs"))  # someone else's skill: must stay visible
            cfg = os.path.join(tmp, "settings.json")
            with open(cfg, "w") as f:
                json.dump({"skills": [f"!{agents}/old"]}, f)
            with mock.patch.object(derive, "ROOT", tmp), mock.patch.dict(os.environ, {"AGENTS_SKILLS_DIR": agents}):
                self.assertEqual(derive.pi_settings(cfg), 0)
            with open(cfg) as fh:
                out = json.load(fh)["skills"]
            self.assertEqual([e for e in out if e.startswith("!")], [f"!{agents}/{{alpha,beta}}"])

    def test_unshipped_candidate_row_does_not_override_shipped_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            # Append a newer result from an unshipped candidate skill_sha that flipped to FAIL.
            with open(os.path.join(tmp, "evals", "results", "2026-11-26T000000Z-cand.jsonl"), "w") as f:
                f.write(json.dumps({
                    "case": "alpha-P1",
                    "skill": "alpha",
                    "verdict": "FAIL",
                    "model": "test/gauge-free",
                    "skill_sha": "deadbeef0000",
                }) + "\n")
            _git(tmp, "add", "evals/results")
            with mock.patch.object(derive, "ROOT", tmp):
                derive.readme(None, write_only=True)
                with open(os.path.join(tmp, "README.md"), encoding="utf-8") as fh:
                    text = fh.read()
                self.assertIn("1/1 PASS", text)

    def test_error_row_does_not_override_prior_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            with open(os.path.join(tmp, "own", "alpha", "SKILL.md"), "rb") as fh:
                alpha_sha = hashlib.sha256(fh.read()).hexdigest()[:12]
            with open(os.path.join(tmp, "evals", "results", "2026-11-29T000000Z-err.jsonl"), "w") as f:
                f.write(json.dumps({
                    "case": "alpha-P1",
                    "skill": "alpha",
                    "verdict": "ERROR",
                    "model": "test/gauge-free",
                    "skill_sha": alpha_sha,
                }) + "\n")
            _git(tmp, "add", "evals/results")
            with mock.patch.object(derive, "ROOT", tmp):
                derive.readme(None, write_only=True)
                with open(os.path.join(tmp, "README.md"), encoding="utf-8") as fh:
                    text = fh.read()
                self.assertIn("1/1 PASS", text)

    def test_on_demand_skill_linked_from_another_skill_is_annotated(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._make_repo(tmp)
            with open(os.path.join(tmp, "own", "alpha", "SKILL.md"), "a") as f:
                f.write("When needed, open `beta`.\n")
            _git(tmp, "add", "own/alpha/SKILL.md")
            with mock.patch.object(derive, "ROOT", tmp):
                derive.readme(None, write_only=True)
                with open(os.path.join(tmp, "README.md"), encoding="utf-8") as fh:
                    text = fh.read()
                self.assertIn(
                    "[beta](own/beta/SKILL.md) (also linked from [alpha](own/alpha/SKILL.md))",
                    text,
                )


if __name__ == "__main__":
    unittest.main()
