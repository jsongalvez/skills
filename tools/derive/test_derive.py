"""Tests for derive.py. Run: python3 tools/derive/test_derive.py"""
import copy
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

COMPOSITION = "own/dispatch/composition.json"
SEATS = ("dispatch", "implementer", "principal-architect", "reviewer")
REGION = "<!-- derive:composition:start -->\nstale\n<!-- derive:composition:end -->\n"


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

    def composition(self):
        for name in ("design", "diagnose", "minimum-work", "ui-craft", "verify", *SEATS):
            self.skill(name)
        for seat in SEATS:
            path = f"own/{seat}/SKILL.md"
            self.write(path, self.read(path) + f"\n{REGION}\n## Done when\nKeep this.\n")
        self.write("own/principal-architect/references/help.md", "# Handoff\n")
        self.write("own/verify/references/review.md", "# Review\n")
        roles = {
            seat: {"always": ["alpha"], "by_stage": {}, "conditional": {}, "upload_refs": []}
            for seat in SEATS
        }
        roles["principal-architect"] = {
            "always": ["minimum-work", "alpha"],
            "by_stage": {"review": ["verify"], "freeze": ["design"], "merge": ["verify"], "design": ["design"]},
            "conditional": {"ui": "ui-craft", "diagnose": "diagnose"},
            "upload_refs": [
                {"path": "verify/references/review.md", "stages": ["review", "merge"]},
                "principal-architect/references/help.md",
            ],
        }
        roles["reviewer"]["upload_refs"] = ["verify/references/review.md"]
        data = {"schema_version": 1, "upload_base": ["principles"], "roles": roles}
        self.write(COMPOSITION, json.dumps(data))
        return data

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
        self.composition()
        derive.write_all()
        self.git("add", "-A")
        self.assertEqual(derive.check_all(), 0)
        readme = self.read("README.md")
        self.assertIn("| [alpha](own/alpha/SKILL.md) | Use when a \\| b. |", readme)
        self.assertTrue(readme.endswith("keep me\n"))
        self.assertIn("11 agent skills", json.loads(self.read(".claude-plugin/plugin.json"))["description"])

    def test_check_judges_what_is_staged(self):
        self.composition()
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
        self.composition()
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
        self.composition()
        self.skill("single", desc="'Quoted: single'")
        self.write("own/folded/SKILL.md", "---\nname: folded\ndescription: >\n  Line one\n  line two.\n---\n\ndescription: body noise\n")
        derive.write_all()
        readme = self.read("README.md")
        self.assertIn("| [single](own/single/SKILL.md) | Quoted: single |", readme)
        self.assertIn("| [folded](own/folded/SKILL.md) | Line one line two. |", readme)
        self.assertNotIn("body noise", readme)

    def test_composition_renders_grouped_stage_methods_and_scoped_references(self):
        self.composition()
        path = "own/principal-architect/SKILL.md"
        before = self.read(path)
        derive.write_all()
        doc = self.read(path)
        self.assertEqual(doc.split("<!-- derive:composition:start -->")[0], before.split(REGION)[0])
        self.assertTrue(doc.endswith("<!-- derive:composition:end -->\n\n## Done when\nKeep this.\n"))
        self.assertIn("## Method Skill Composition\n", doc)
        expected_rows = [
            "| Always | [alpha](../alpha/SKILL.md), [minimum-work](../minimum-work/SKILL.md) |",
            "| Stage: `design`, `freeze` | [design](../design/SKILL.md) |",
            "| Stage: `merge`, `review` | [verify](../verify/SKILL.md) |",
            "| Trigger: `diagnose` | [diagnose](../diagnose/SKILL.md) |",
            "| Trigger: `ui` | [ui-craft](../ui-craft/SKILL.md) |",
            "| Upload reference | [help](../principal-architect/references/help.md) |",
            "| Upload reference at stage: `merge`, `review` | [review](../verify/references/review.md) |",
        ]
        self.assertEqual([ln for ln in doc.splitlines() if ln.startswith(
            ("| Always", "| Stage:", "| Trigger:", "| Upload"))], expected_rows)
        for seat in SEATS:
            self.assertNotIn("../principles/SKILL.md", self.read(f"own/{seat}/SKILL.md"))
        self.assertIn("| Upload reference | [review](../verify/references/review.md) |",
                      self.read("own/reviewer/SKILL.md"))

    def test_composition_emits_identical_bytes_for_reordered_inputs(self):
        data = self.composition()
        derive.write_all()
        paths = [f"own/{seat}/SKILL.md" for seat in SEATS]
        expected = {path: self.read(path) for path in paths}

        def reverse(value):
            if isinstance(value, dict):
                return {key: reverse(value[key]) for key in reversed(value)}
            if isinstance(value, list):
                return [reverse(item) for item in reversed(value)]
            return value

        self.write(COMPOSITION, json.dumps(reverse(data)))
        self.git("add", "-A")
        self.assertEqual(derive.check_all(), 0)
        self.assertEqual(derive.write_all(), 0)
        self.assertEqual({path: self.read(path) for path in paths}, expected)

    def test_staged_rule_change_requires_regenerated_staged_table(self):
        data = self.composition()
        derive.write_all()
        self.git("add", "-A")
        data["roles"]["implementer"]["conditional"]["ui"] = "ui-craft"
        self.write(COMPOSITION, json.dumps(data))
        self.assertEqual(derive.check_all(), 0)
        self.git("add", COMPOSITION)
        self.assertEqual(derive.check_all(), 1)
        derive.write_all()
        self.assertEqual(derive.check_all(), 1)
        self.git("add", "own/implementer/SKILL.md")
        self.assertEqual(derive.check_all(), 0)
        self.assertIn("| Trigger: `ui` | [ui-craft](../ui-craft/SKILL.md) |",
                      self.read("own/implementer/SKILL.md"))
        self.assertNotIn("| Trigger: `ui`", self.read("own/dispatch/SKILL.md"))

    def test_check_requires_staged_skill_and_upload_reference_targets(self):
        self.composition()
        derive.write_all()
        self.git("add", "-A")
        for path in ("own/verify/references/review.md", "own/ui-craft/SKILL.md"):
            with self.subTest(path=path):
                self.git("rm", "--cached", path)
                self.assertTrue(os.path.isfile(os.path.join(self.root, path)))
                with self.assertRaisesRegex(SystemExit, "restore " + path):
                    derive.check_all()
                self.assertEqual(derive.write_all(), 0)
                self.git("add", path)
                self.assertEqual(derive.check_all(), 0)

    def test_composition_rejects_missing_bad_or_unversioned_source_without_writes(self):
        data = self.composition()
        os.remove(os.path.join(self.root, COMPOSITION))
        with self.assertRaisesRegex(SystemExit, "restore the composition source"):
            derive.write_all()
        self.write(COMPOSITION, "{")
        with self.assertRaisesRegex(SystemExit, "composition.json"):
            derive.write_all()
        for version in (None, True, 1.0, "1", 2):
            with self.subTest(version=version):
                self.write(COMPOSITION, json.dumps({**data, "schema_version": version}))
                with self.assertRaisesRegex(SystemExit, "integer 1"):
                    derive.write_all()
        self.assertEqual(self.read("README.md"), README)

    def test_composition_requires_exact_fields_and_seats(self):
        data = self.composition()
        roles = data["roles"]
        for wrong, diagnostic in (
            ({**data, "extra": {}}, "root must have exactly"),
            ({**data, "roles": {**roles, "unbound": {}}}, "roles must have exactly"),
            ({**data, "roles": {k: v for k, v in roles.items() if k != "reviewer"}}, "roles must have exactly"),
            ({**data, "roles": {**roles, "reviewer": {}}}, "roles.reviewer must have exactly"),
            ({**data, "roles": {**roles, "reviewer": {**roles["reviewer"], "conditional": []}}},
             "by_stage and conditional must be objects"),
        ):
            with self.subTest(diagnostic=diagnostic):
                self.write(COMPOSITION, json.dumps(wrong))
                with self.assertRaisesRegex(SystemExit, diagnostic):
                    derive.write_all()

    def test_composition_rejects_duplicate_trigger_keys_before_json_can_overwrite(self):
        data = self.composition()
        text = json.dumps(data)
        original = '"ui": "ui-craft"'
        self.assertEqual(text.count(original), 1)
        self.write(COMPOSITION, text.replace(original, original + ', "ui": "alpha"'))
        with self.assertRaisesRegex(SystemExit, "duplicate key 'ui'"):
            derive.write_all()

    def test_composition_rejects_missing_and_overlapping_skill_entries(self):
        data = self.composition()
        for changed, diagnostic in (
            ({"always": ["missing"]}, "restore own/missing/SKILL.md"),
            ({"always": ["alpha", "alpha"]}, "remove duplicate entries"),
            ({"by_stage": {"build": ["principles"]}}, "keep upload_base skills out"),
            ({"by_stage": {"build": ["alpha"]}}, "duplicate methods across"),
            ({"by_stage": {"build": ["design", "design"]}}, "remove duplicate entries"),
            ({"conditional": {"ui": "alpha"}}, "duplicate methods across"),
            ({"conditional": {"ui": "design", "architecture": "design"}}, "remove duplicate entries"),
            ({"conditional": {"UI|perf": "design"}}, "use a lowercase identifier"),
        ):
            with self.subTest(changed=changed):
                wrong = copy.deepcopy(data)
                wrong["roles"]["implementer"].update(changed)
                self.write(COMPOSITION, json.dumps(wrong))
                with self.assertRaisesRegex(SystemExit, diagnostic):
                    derive.write_all()
        for base, diagnostic in (
            (["principles", "principles"], "upload_base: remove duplicate entries"),
            (["missing"], "restore own/missing/SKILL.md"),
            (["implementer"], "keep role seats out"),
        ):
            with self.subTest(upload_base=base):
                self.write(COMPOSITION, json.dumps({**data, "upload_base": base}))
                with self.assertRaisesRegex(SystemExit, diagnostic):
                    derive.write_all()

    def test_role_seats_cannot_be_methods(self):
        data = self.composition()
        cli = "tools/derive/derive.py"
        with open(derive.__file__, encoding="utf-8") as source:
            self.write(cli, source.read())

        def run(mode):
            return subprocess.run(
                [sys.executable, os.path.join(self.root, cli), "all", mode],
                cwd=os.path.dirname(self.root), capture_output=True, text=True,
            )

        result = run("--write")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("| Upload reference | [help](../principal-architect/references/help.md) |",
                      self.read("own/principal-architect/SKILL.md"))
        self.git("add", "-A")
        result = run("--check")
        self.assertEqual(result.returncode, 0, result.stderr)

        reviewer = "own/reviewer/SKILL.md"
        clean_readme, clean_reviewer = self.read("README.md"), self.read(reviewer)
        outputs = ("README.md", *derive.manifests(()), *(f"own/{seat}/SKILL.md" for seat in SEATS))
        for field, second in (("always", "implementer"), ("by_stage", "dispatch"),
                              ("conditional", "principal-architect")):
            for seat in ("reviewer", second):
                wrong = copy.deepcopy(data)
                role = wrong["roles"]["reviewer"]
                role[field] = {
                    "always": [*role["always"], seat],
                    "by_stage": {"build": [seat]},
                    "conditional": {"ui": seat},
                }[field]
                for mode in ("--write", "--check"):
                    with self.subTest(field=field, seat=seat, mode=mode):
                        self.write(COMPOSITION, json.dumps(wrong))
                        if mode == "--write":
                            self.write("README.md", README)  # Must not refresh even a stale output.
                        else:
                            # Stage the matching table: stale output alone must not explain rejection.
                            entry = {**role, "upload_refs": [(path, ()) for path in role["upload_refs"]]}
                            table = derive.composition_table(entry)
                            self.write(reviewer, derive.COMPOSITION_REGION.sub(table, clean_reviewer))
                            self.git("add", COMPOSITION, reviewer)
                            self.write(COMPOSITION, json.dumps(data))  # Check must read the index.
                            self.write(reviewer, clean_reviewer)
                        before = {path: self.read(path) for path in outputs}
                        result = run(mode)
                        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                        self.assertIn("roles.reviewer:", result.stderr)
                        self.assertIn("role seat", result.stderr)
                        self.assertEqual({path: self.read(path) for path in outputs}, before)
                    self.write("README.md", clean_readme)
                    self.write(reviewer, clean_reviewer)
                    self.write(COMPOSITION, json.dumps(data))
                    self.git("add", COMPOSITION, reviewer)

    def test_composition_rejects_nonliteral_missing_duplicate_or_unbound_references(self):
        data = self.composition()
        for refs, diagnostic in (
            (["verify/references/*.md"], "use a literal"),
            (["verify/references/a?dit.md"], "use a literal"),
            (["verify/references/[ab].md"], "use a literal"),
            (["verify/references/sub/review.md"], "use a literal"),
            (["verify/references/missing.md"], "restore own/verify/references/missing.md"),
            (["verify/references/review.md", "verify/references/review.md"], "remove duplicate entries"),
            ([{"path": "verify/references/review.md", "stages": ["draft"]}], "use declared stages, not draft"),
            ([{"path": "verify/references/review.md", "stages": ["merge", "merge"]}], "remove duplicate entries"),
            ([{"path": "verify/references/review.md", "stages": []}], "non-empty stage list"),
        ):
            with self.subTest(refs=refs):
                data["roles"]["principal-architect"]["upload_refs"] = refs
                self.write(COMPOSITION, json.dumps(data))
                with self.assertRaisesRegex(SystemExit, diagnostic):
                    derive.write_all()

    def test_each_role_needs_one_ordered_marker_pair(self):
        self.composition()
        path = "own/reviewer/SKILL.md"
        original = self.read(path)
        for region in ("", REGION * 2, "\n".join(reversed(REGION.splitlines()))):
            with self.subTest(region=region):
                self.write(path, original.replace(REGION, region))
                with self.assertRaisesRegex(SystemExit, "reviewer/SKILL.md: restore exactly one ordered"):
                    derive.write_all()

    def test_no_pi_means_no_settings_file(self):
        path = os.path.join(self.root, "..", "absent.json")
        self.assertEqual(derive.pi_settings(path), 0)
        self.assertFalse(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
