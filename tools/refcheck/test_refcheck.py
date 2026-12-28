"""Tests for refcheck.py. Run: python3 tools/refcheck/test_refcheck.py"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refcheck  # noqa: E402


def skill(name, body="", desc="Use when x."):
    return f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n{body}\n"


AUDIT_LINK = "\n[audit](references/audit.md#top)\n"

GOOD = {
    "README.md": "See [verify](own/verify/SKILL.md), `tools/run.py`, `tools/` and `~/.local/bin/x`. "
                 "[site](https://example.com/a) [below](#below) `[name](../name/SKILL.md)`\n```\n[x](gone.md)\n```\n\n## Below\n",
    "tools/run.py": "",
    "own/principles/SKILL.md": skill("principles", "[verify](../verify/SKILL.md)"),
    "own/verify/SKILL.md": skill("verify", "[audit](references/audit.md#top) and `src/queue/lease.ts`"),
    "own/verify/references/audit.md": "# Top\n\nBack to [verify](../SKILL.md).\n",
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
        for inert in ("<!-- [verify](../verify/SKILL.md) -->", "![verify](../verify/SKILL.md)",
                      "[verify](/own/verify/SKILL.md)"):
            self.assertFlags(
                {"own/principles/SKILL.md": skill("principles", inert)}, "own/verify/SKILL.md: not linked",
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
                self.assertFlags({"own/verify/SKILL.md": text + AUDIT_LINK}, needle)
        self.assertEqual(self.found(files={"own/verify/SKILL.md": skill("verify", desc='"Use when: always"') + AUDIT_LINK}), [])
        self.assertEqual(self.found(files={"own/verify/SKILL.md": skill("verify", desc="x" * 1024) + AUDIT_LINK}), [])
        self.assertEqual(self.found(files={"own/verify/SKILL.md": folded_ok + AUDIT_LINK}), [])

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
                self.assertFlags({"own/verify/SKILL.md": skill("verify", cmd) + AUDIT_LINK}, "repo-relative path")
        self.assertFlags({"own/verify/SKILL.md": skill("verify", "See `own/missing/SKILL.md`.") + AUDIT_LINK}, "own/missing/SKILL.md")
        self.assertEqual(self.found(files={"README.md": "python3 tools/run.py\n"}), [])
        self.assertEqual(self.found(files={"own/verify/SKILL.md": skill("verify", "Run `skills-digest --days 7`.") + AUDIT_LINK}), [])

    def test_reachability_ignores_inert_links_and_follows_live_edges(self):
        ref = "own/verify/references/extra.md"
        link = "[extra](references/extra.md#extra)"
        inert = f"<!--\n{link}\n-->\n\n~~~md\n{link}\n~~~\n\n`{link}`"
        self.assertFlags(
            {ref: "# Extra\n", "own/verify/SKILL.md": GOOD["own/verify/SKILL.md"] + inert},
            f"{ref}: orphan reference",
        )
        self.assertEqual(self.found(files={
            ref: "# Extra\n",
            "own/verify/SKILL.md": GOOD["own/verify/SKILL.md"] + inert + f"\n{link}",
        }), [])

    def test_disconnected_reference_cycle_does_not_count_as_reachable(self):
        a, b = ("own/verify/references/a.md", "own/verify/references/b.md")
        cycle = {a: "[b](b.md)", b: "[a](a.md)"}
        self.assertFlags(cycle, f"{a}: orphan reference", f"{b}: orphan reference")
        cycle["README.md"] = GOOD["README.md"] + f"\n[a]({a})\n"
        self.assertEqual(self.found(files=cycle), [])

    def test_composition_only_upload_refs_are_roots_including_staged_objects(self):
        ref = "own/verify/references/bundle.md"
        peer = "own/verify/references/peer.md"
        helper = "own/verify/references/helper.md"
        comp = "own/dispatch/composition.json"
        files = {ref: "[helper](helper.md)", helper: "", peer: "", "own/dispatch/SKILL.md": skill("dispatch")}
        files["own/principles/SKILL.md"] = GOOD["own/principles/SKILL.md"] + "\n[dispatch](../dispatch/SKILL.md)"

        def composition(refs):
            return json.dumps({"schema_version": 1, "upload_base": ["principles"], "roles": {
                "dispatch": {"upload_refs": refs},
            }})

        self.assertFlags(
            {**files, comp: composition(["verify/references/peer.md"])},
            f"{ref}: orphan reference", f"{helper}: orphan reference",
        )
        self.assertEqual(self.found(files={**files, comp: composition([
            "verify/references/peer.md", {"path": "verify/references/bundle.md", "stages": ["merge"]},
        ])}), [])

    def test_broken_same_and_cross_file_anchors_without_phantom_duplicates(self):
        md = "own/verify/references/audit.md"
        broken = GOOD["README.md"] + f"\n[bad](#missing) [cross]({md}#other)\n"
        self.assertFlags({"README.md": broken},
                         "link to #missing has no anchor", f"link to {md}#other has no anchor")
        head = "## This'll be _Helpful_ & `a_b`!\n"
        valid = head * 3 + """
Heading without hash
--------------------
<a name="legacy-Name"></a> <span id='archive'></span>
## 中文
"""
        links = (
            "[first](#thisll-be-helpful--a_b) [second](#thisll-be-helpful--a_b-1) "
            "[third](#thisll-be-helpful--a_b-2) [setext](#heading-without-hash) "
            "[name](#legacy-Name) [id](#archive) [decoded](#%E4%B8%AD%E6%96%87)"
        )
        self.assertEqual(self.found(files={md: valid + links, "own/verify/SKILL.md":
            skill("verify", "[cross](references/audit.md#thisll-be-helpful--a_b-2)")}), [])

    def test_comments_fences_and_inline_code_cannot_supply_links_or_anchors(self):
        hidden = """
<!--
## Ghost
[not checked](nope.md#nope)
-->
~~~~md
```md
## Ghost
[not checked](nope.md#nope)
~~~
~~~~
`<a name="Ghost"></a> [not checked](nope.md#nope)`
``![](<video-path>)``
[external](https://example.org/nope#nope)
"""
        self.assertFlags({"README.md": GOOD["README.md"] + hidden + "[bad](#ghost)"},
                         "link to #ghost has no anchor")
        self.assertEqual(self.found(files={"README.md": GOOD["README.md"] + hidden + "\n## Ghost\n[ok](#ghost)"}), [])

    def test_reference_links_and_multiline_inert_code(self):
        md = "own/verify/references/extra.md"
        readme = GOOD["README.md"] + f"""
[extra][ref]
[ref]: </{md}#extra> "Details"

Example ``literal
[link](missing.md#bad) <!--
closes`` and [real](#below).
"""
        self.assertEqual(self.found(files={"README.md": readme, md: "# Extra\n"}), [])
        self.assertFlags({"README.md": readme.replace("#below).", "#missing).") + "[bad](#missing)\n",
                          md: "# Extra\n"}, "link to #missing has no anchor", "link to #missing has no anchor")
        self.assertFlags({"README.md": GOOD["README.md"] + f"\n![not a reading path]({md})\n",
                          md: "# Extra\n"}, f"{md}: orphan reference")

    def test_corpus_map_cli_is_deterministic_and_only_reads_staged_bytes(self):
        with tempfile.TemporaryDirectory() as root:
            repo = Path(root)
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            script = repo / "tools/refcheck/refcheck.py"
            script.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(refcheck.__file__, script)
            reference = "own/verify/references/extra.md"
            script_data = "own/verify/scripts/data.txt"
            comp = "own/dispatch/composition.json"
            docs = {**GOOD,
                    "README.md": GOOD["README.md"] + "\n## Proof ladder\n",
                    reference: "# Proof ladder\n`![](<video-path>)`\n",
                    script_data: "fixture\n第二行",
                    "own/dispatch/SKILL.md": skill("dispatch"),
                    "own/principles/SKILL.md": GOOD["own/principles/SKILL.md"] + "\n[dispatch](../dispatch/SKILL.md)",
                    comp: json.dumps({"upload_base": ["principles"], "roles": {
                        "dispatch": {"always": ["verify"], "upload_refs": [
                            {"path": "verify/references/extra.md", "stages": ["merge"]},
                        ]},
                    }})}
            for path, text in docs.items():
                (repo / path).parent.mkdir(parents=True, exist_ok=True)
                (repo / path).write_text(text, encoding="utf-8")

            def git(*args):
                return subprocess.run(["git", "-C", root, *args], check=True, env=env,
                                      capture_output=True, text=True).stdout.strip()

            def run(*args):
                return subprocess.run([sys.executable, str(script), *args], cwd=repo.parent,
                                      env=env, capture_output=True, text=True)

            git("init", "-q")
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.com", "commit", "-qm", "fixture")
            (repo / script_data).write_text("staged\n第二行", encoding="utf-8")
            git("add", script_data)
            staged_bytes = (repo / script_data).read_bytes()
            (repo / script_data).write_bytes(b"worktree only")
            (repo / reference).write_text("[unstaged](missing.md#anchor)", encoding="utf-8")
            untracked = repo / "own/verify/scripts/__pycache__/demo.pyc"
            untracked.parent.mkdir()
            untracked.write_bytes(b"untracked")
            index = (repo / ".git/index").read_bytes()
            first, second = run("--corpus-map"), run("--corpus-map")
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(first.stdout, second.stdout)
            data = json.loads(first.stdout)
            self.assertEqual(data["revision"], git("rev-parse", "HEAD"))
            self.assertTrue(data["staged"])
            self.assertEqual(data["orphan_count"], 0)
            self.assertIn({"path": script_data, "lines": 2, "bytes": len(staged_bytes)},
                          data["inventory"]["scripts_testdata"])
            self.assertIn(reference, {entry["path"] for entry in data["inventory"]["normative"]})
            self.assertIn({"role": "dispatch", "kind": "upload_ref", "target": reference, "stages": ["merge"]},
                          data["composition_edges"])
            self.assertIn(reference + ":1", data["keyword_hits"]["proof ladder"])
            self.assertNotIn("__pycache__", first.stdout)
            self.assertNotIn("<video-path>", first.stdout)
            self.assertEqual((repo / ".git/index").read_bytes(), index)
            self.assertEqual(run().returncode, 0)
            git("add", reference)
            blocked = run()
            self.assertEqual(blocked.returncode, 1)
            self.assertIn(f"{reference}:1: link to missing.md#anchor", blocked.stderr)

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

    def test_balanced_reference_labels_use_definitions(self):
        ref = "own/verify/references/guide.md"
        readme = f"[Guide [v2]][manual]\n\n[manual]: {ref}#fixed\n"
        self.assertEqual(self.found(files={"README.md": readme, ref: "# Fixed\n"}), [])
        self.assertFlags({"README.md": readme}, f"README.md:1: link to {ref}#fixed")


class StagedMarkdownTests(unittest.TestCase):
    ref = "own/verify/references/guide.md"

    def assertStaged(self, readme, *, tracked=False, error=None):
        with tempfile.TemporaryDirectory() as scratch:
            repo = Path(scratch, "repo")
            source = repo / "tools/refcheck/refcheck.py"
            source.parent.mkdir(parents=True)
            shutil.copyfile(refcheck.__file__, source)
            files = {**GOOD, "README.md": readme}
            if tracked:
                files[self.ref] = "# Fixed\n"
            for path, text in files.items():
                dest = repo / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(text, encoding="utf-8")
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            for args in (("init", "-q"), ("add", ".")):
                subprocess.run(["git", *args], cwd=repo, env=env, check=True)
            checked = subprocess.run([sys.executable, str(source)], cwd=scratch, env=env,
                                     capture_output=True, text=True)
            self.assertEqual(checked.returncode, 1 if error else 0, checked.stderr)
            if error:
                self.assertIn(error, checked.stderr)

    def test_staged_heading_slugs_use_rendered_link_labels(self):
        for label, definition in (
            ("[Docs][reference]", "[reference]: https://example.org/docs"),
            ("[Docs][]", "[Docs]: https://example.org/docs"),
            ("[Docs]", "[Docs]: https://example.org/docs"),
        ):
            heading = f"## API {label}\n\n{definition}\n\n"
            with self.subTest(label=label, anchor="api-docs"):
                self.assertStaged(heading + "[ok](#api-docs)\n")
            with self.subTest(label=label, anchor="api-docsreference"):
                self.assertStaged(heading + "[bad](#api-docsreference)\n",
                                  error="README.md:5: link to #api-docsreference has no anchor")

        self.assertStaged("## API [Docs [v2]](https://example.org/docs)\n\n[ok](#api-docs-v2)\n")

    def test_staged_balanced_wrapped_and_image_labels_resolve(self):
        for form in (
            "[Guide [v2]]({dest})",
            "[Guide](\n{dest}\n)",
            "[Multi\nLine]({dest})",
            "[![badge](own/verify/references/audit.md)]({dest})",
        ):
            with self.subTest(form=form, target="tracked"):
                self.assertStaged("Intro\n\n" + form.format(dest=f"{self.ref}#fixed") + "\n", tracked=True)
            with self.subTest(form=form, target="missing"):
                self.assertStaged("Intro\n\n" + form.format(dest="missing.md") + "\n",
                                  error="README.md:3: link to missing.md does not resolve")

    def test_staged_comments_and_block_boundaries_do_not_manufacture_edges(self):
        for link in (
            f"[Guide]<!-- note -->(<{self.ref}#fixed>)",
            f"[Guide](\n\n{self.ref}#fixed\n)",
            f"[Guide](\n~~~\n~~~\n{self.ref}#fixed\n)",
        ):
            with self.subTest(link=link):
                self.assertStaged(link + "\n", tracked=True, error=f"{self.ref}: orphan reference")
        self.assertStaged(f"[Guide <!-- note -->]({self.ref}#fixed)\n", tracked=True)
        self.assertStaged("[Guide](\n***\n)\n")

    def test_staged_wrapped_links_inside_containers(self):
        for form, number in (
            ("- [Field\n  Manual]({dest})", 1),
            ("* [Field\n  Manual]({dest})", 1),
            ("+ [Field\n  Manual]({dest})", 1),
            ("1. [Field\n   Manual]({dest})", 1),
            ("1) [Field\n   Manual]({dest})", 1),
            ("> [Field\n> Manual]({dest})", 1),
            ("> > [Field\n> > Manual]({dest})", 1),
            ("> [Field\nManual]({dest})", 1),
            ("Intro [Field\n    Manual]({dest})", 1),
            ("- a\n  - [Field\n    Manual]({dest})", 2),
            ("- [Doc<!-- note -->s\n  Guide]({dest})", 1),
            ("- [Field](\n  {dest}\n)", 1),
            ("- [Field](\n   {dest}\n)", 1),
            ("- [Field](\n    {dest}\n)", 1),
            ("- [Field](\n\t{dest}\n)", 1),
            ("Intro [Field](\n    {dest}\n)", 1),
            ("> - [Field](\n>   {dest}\n>   )", 1),
            ("- > [Field\n  > Manual]({dest})", 1),
            ("- [Field\n  Manual][m]\n\n[m]: {dest}", 1),
        ):
            with self.subTest(form=form, target="tracked"):
                self.assertStaged(form.format(dest=f"{self.ref}#fixed") + "\n", tracked=True)
            with self.subTest(form=form, target="missing"):
                self.assertStaged(form.format(dest="missing.md") + "\n",
                                  error=f"README.md:{number}: link to missing.md does not resolve")

    def test_staged_paragraph_breaks_do_not_glue_links(self):
        for text in (
            "- [Field\n- Manual](missing.md)",
            "- [Field\n  - Manual](missing.md)",
            "- [Field\n\n  Manual](missing.md)",
            "> > [Field\n> Manual](missing.md)",
            "> [Field\n> > Manual](missing.md)",
            "[Field\n## Manual](missing.md)",
            "[Field\n---\nManual](missing.md)",
            "[Field\n***\nManual](missing.md)",
            "[Field\n| Manual](missing.md) |",
            "[Field\n~~~\n[ignored](missing.md)\n~~~\nManual](missing.md)",
            "First | Second\n--- | ---\n[Field | xxx\nManual](missing.md) | xxx",
            "First | Second\n--- | ---\n[Field\nManual](missing.md) | xxx",
            "[Field]<!-- note -->(missing.md)",
            "> ``literal\n> [ignored](missing.md)\n> ends``",
            "- ``literal\n  [ignored](missing.md)\n  ends``",
        ):
            with self.subTest(text=text):
                self.assertStaged(text + "\n")

    def test_staged_container_fences_end_at_the_container_boundary(self):
        for fenced in (
            "- ~~~\n  [ignored](missing.md)\n",
            "> ~~~\n> [ignored](missing.md)\n",
            "> - ~~~\n>   [ignored](missing.md)\n",
        ):
            with self.subTest(fence=fenced):
                self.assertStaged(fenced + "Ordinary paragraph.\n")
                self.assertStaged(fenced + "[real](missing.md)\n",
                                  error="README.md:3: link to missing.md does not resolve")
        self.assertStaged("First | Second\n--- | ---\n[real](missing.md) | xxx\n",
                          error="README.md:3: link to missing.md does not resolve")

    def test_staged_heading_comments_mask_syntax_but_do_not_render(self):
        for text, actual, phantom in (
            ("## API [Doc<!-- note -->s](https://example.org/)", "api-docs", "api-doc-s"),
            ("## API [Doc<!-- note -->s][ref]\n\n[ref]: https://example.org/", "api-docs", "api-doc-s"),
            ("## Doc<!-- note -->s", "docs", "doc-s"),
            ("## Foo<!-- note -->bar", "foobar", "foo-bar"),
            ("## Foo<!-- x -->_bar_", "foobar", "foo-bar"),
            ("## Foo`bar`<!-- x -->baz", "foobarbaz", "foobar-baz"),
            ("Doc<!-- note -->s\n---", "docs", "doc-s"),
            ("## API [Doc]<!-- note -->(https://example.org/)", "api-dochttpsexampleorg", "api-doc"),
        ):
            n = text.count("\n") + 3
            heading = text + "\n\n"
            with self.subTest(heading=text, anchor=actual):
                self.assertStaged(heading + f"[real](#{actual})\n")
            with self.subTest(heading=text, anchor=phantom):
                self.assertStaged(heading + f"[phantom](#{phantom})\n",
                                  error=f"README.md:{n}: link to #{phantom} has no anchor")
        self.assertStaged("## Doc<!-- note -->s\n## Docs\n\n[duplicate](#docs-1)\n")
        self.assertStaged("<!--\n## Ghost\n-->\n\n[phantom](#ghost)\n",
                          error="README.md:5: link to #ghost has no anchor")


if __name__ == "__main__":
    unittest.main()
