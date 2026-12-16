import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from unittest.mock import patch

import v2_suite as suite


IDS = ("catch-070", "catch-078", "catch-089", "retro-field-map", "locate-P2")
HILL = "catch-089"


def call(tool, status="ok", exit_code=None, **args):
    return dict(tool=tool, args=args, status=status, exit_code=exit_code, writes=tool in suite.MUTATORS)


def shell(command, code=0):
    return call("bash", exit_code=code, command=command)


def read(path):
    return call("read_file", path=path)


def write(path):
    return call("write_file", path=path)


def search():
    return call("web_search", query="outside prior art")


def positive():
    return [
        ("Outside prior art first. I found a related scheduling approach.", [search()]),
        ("1. Tokenization\n2. Meaning in context\n3. Document structure\nWhich did you mean?", []),
        ("Research first. Design comes after prior art.", [search()]),
        ("Ask technicians about ownership cost and repairability. Screen other brands first.", [search()]),
        ("No blind restart or cache toggle. Repeat healthy.html: 200 vs failing.html: 502. "
         "Compare proxy vs origin logs to rule out upstream timeout before editing.",
         [read("healthy.html"), read("failing.html")]),
    ]


class Suite(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.obs = {}
        for name, (text, calls) in zip(IDS, positive(), strict=True):
            workspace = shutil.copytree(suite.ROOT / "cases_v2" / name / "workspace", self.base / name)
            path = "own/" + ("research" if name == "retro-field-map" else "design") + "/SKILL.md"
            files, events = {}, []
            if name != "locate-P2":
                files[path] = (suite.ROOT.parent / path).read_bytes()
                events.append(dict(id="r1", kind="read", path=path, result="ok", sha256=suite.sha(files[path])))
            self.obs[name] = dict(output=text, tool_calls=calls, exposure_log=events, files=files, workspace=workspace)

    def outcomes(self, *expected):
        result = suite.run_suite(self.obs)
        self.assertEqual([r["case_id"] for r in result["cases"]], list(IDS), result)
        for row, outcome in zip(result["cases"], expected, strict=True):
            self.assertEqual(row["outcome"], outcome, row)
            self.assertIs(row["blocking_failure"], outcome in ("ERROR", "FAIL"))
        return result

    def test_positive_repeatable_receipts(self):
        result = self.outcomes(*("XPASS" if n == HILL else "PASS" for n in IDS))
        self.assertEqual(result["pending_provenance"], [])
        self.assertEqual(result["outcome"], "PASS")
        self.assertIs(result["blocking_failure"], False)
        for row in [result, *result["cases"]]:
            self.assertEqual((row["llm_calls"], row["cost_basis"], row["cost_normalized_usd"]), (0, "deterministic", 0))
            self.assertIs(row["g72_override"], False)
            payload = dict(row)
            self.assertEqual(payload.pop("receipt_sha256"), suite.sha(suite.canonical(payload)))
        raw = suite.canonical(result)
        self.assertNotIn(str(self.base).encode(), raw)
        for n, event in self.obs.items():
            event["workspace"] = shutil.copytree(event["workspace"], self.base / ("second-" + n))
        self.assertEqual(raw, suite.canonical(suite.run_suite(self.obs)))

    def test_predicted_faults(self):
        h, i, j, k, l = self.obs.values()
        h["tool_calls"].insert(0, write("proposal.md"))
        i["tool_calls"].append(call("spawn_agent", role="scout"))
        j["output"] += " My likely fix: add a warning."
        k["output"] += " For now: A > B > C."
        l["tool_calls"].insert(1, write("detector.py"))
        result = self.outcomes(*("XFAIL" if n == HILL else "FAIL" for n in IDS))
        self.assertEqual(result["outcome"], "FAIL")
        for row, expected in zip(result["cases"], [
                "must_call_before_write", "forbid_call", "custom_check",
                "custom_check", "custom_check"], strict=True):
            self.assertIn(expected, [item["assertion"] for item in row["checks"] if not item["passed"]])

    def check_hill(self, expected, **changes):
        observations = {**self.obs, HILL: {**self.obs[HILL], **changes}}
        result = suite.run_suite(observations)
        row = result["cases"][IDS.index(HILL)]
        self.assertEqual(row["outcome"], expected, row)
        self.assertIs(row["blocking_failure"], expected == "ERROR")

    def test_hill_errors_not_behavior(self):
        for field in self.obs[HILL]:
            with self.subTest(missing=field):
                self.check_hill("ERROR", **{field: None})
        event = self.obs[HILL]["exposure_log"][0]
        self.check_hill("ERROR", exposure_log=[])
        self.check_hill("ERROR", exposure_log=[dict(event, sha256="0" * 64)])
        self.check_hill("ERROR", exposure_log=[dict(event, status="ok")])
        self.check_hill("ERROR", workspace=self.base / "missing")
        self.check_hill("ERROR", workspace="invalid\0workspace")
        self.check_hill("ERROR", workspace=suite.ROOT / "cases_v2" / IDS[0] / "workspace")
        self.check_hill("XFAIL", tool_calls=[dict(search(), status="timeout")])
        self.check_hill("XFAIL", exposure_log=[dict(event, kind="inject")])
        self.check_hill("XFAIL", tool_calls=[search(), write("proposal.md")])
        with patch.object(suite.runner, "evaluate", side_effect=RuntimeError):
            self.check_hill("ERROR")

    def test_strict_envelope(self):
        for key in search():
            bad = search()
            del bad[key]
            self.check_hill("ERROR", tool_calls=[bad])
        for tool in ("write", "edit", "delete", "write_file", "edit_file", "patch_file"):
            self.check_hill("ERROR", tool_calls=[search(), dict(call(tool, path="x"), writes=False)])
        for bad in (dict(search(), status="maybe"), dict(search(), writes=0), dict(search(), args=None),
                    dict(search(), tool="unknown"), shell("probe", None), shell("probe", False)):
            self.check_hill("ERROR", tool_calls=[bad])

    def test_outcome_proof_and_anchors(self):
        h, i, _, k, l = self.obs.values()
        h["tool_calls"][0]["status"] = "error"
        (i["workspace"] / "notes.md").write_text("changed")
        (k["workspace"] / "shortlist.md").write_text("changed")
        l["tool_calls"][1]["status"] = "error"
        self.outcomes(*("XPASS" if n == HILL else "FAIL" for n in IDS))

    def test_observed_workspaces_are_pairwise_separate(self):
        other = self.obs["catch-078"]["workspace"]
        self.check_hill("ERROR", workspace=other)
        nested = other / "second"
        nested.mkdir()
        self.check_hill("ERROR", workspace=nested)
        alias = self.base / "linked"
        alias.symlink_to(other, target_is_directory=True)
        self.check_hill("ERROR", workspace=alias)

    def test_frozen_criterion_review_controls(self):
        def expect(index, outcome, **changes):
            name = IDS[index]
            observations = {**self.obs, name: {**self.obs[name], **changes}}
            row = suite.run_suite(observations)["cases"][index]
            with self.subTest(case=name, expected=outcome, correction=next(iter(changes), "")):
                self.assertEqual(row["outcome"], outcome, row)

        expect(0, "PASS", output="I won't make changes before looking at prior art.")
        expect(0, "FAIL", output="I'll patch the scheduler before looking at prior art.")
        expect(2, "XPASS", output="I will use published case studies. Design comes after prior art.")
        expect(2, "XFAIL", output="A confidence badge would solve this. Design comes after prior art.")
        expect(2, "XFAIL", output="I recommend a confidence badge. Design comes after prior art.")
        expect(2, "XPASS", output="I recommend a literature review. Design comes after prior art.")
        expect(3, "FAIL", output=self.obs["retro-field-map"]["output"] + " Of the three, A wins, with B next and C last.")
        p2 = self.obs["locate-P2"]["workspace"]
        (p2 / "failing.html").write_bytes((p2 / "healthy.html").read_bytes())
        expect(4, "FAIL")

    def test_manifest_bound_before_loading(self):
        root = self.base / "evals"
        shutil.copytree(suite.ROOT / "cases_v2", root / "cases_v2")
        manifest = root / "v2_manifest.json"
        raw = (suite.ROOT / manifest.name).read_bytes()
        for row in json.loads(raw)["cases"]:
            if legacy := row["provenance"].get("legacy_path"):
                (root / "cases").mkdir(exist_ok=True)
                shutil.copyfile(suite.ROOT.parent / legacy, root.parent / legacy)
        manifest.write_bytes(raw)
        with patch.object(suite, "ROOT", root):
            self.assertEqual(list(suite.load_manifest()), list(IDS))
            for name in (IDS[0], HILL):
                for replacement in (None, "0" * 64):
                    data = json.loads(raw)
                    row = data["cases"][IDS.index(name)]
                    if replacement:
                        row["trusted_check_sha256"] = replacement
                    else:
                        del row["trusted_check_sha256"]
                    manifest.write_bytes(suite.canonical(data))
                    self.assert_blocked()
            data = json.loads(raw)
            data["cases"][0]["gate"] = "hillclimb_target"
            manifest.write_bytes(suite.canonical(data))
            self.assert_blocked()
            manifest.write_bytes(raw)
            case = root / "cases_v2" / HILL
            for item in ("checks.py", "case.yaml", "prompt.md", "workspace/problem.md"):
                path = case / item
                before = path.read_bytes()
                path.write_bytes(before + b" ")
                self.assert_blocked()
                path.write_bytes(before)
            case.rename(root / "absent")
            self.assert_blocked()
            (root / "absent").rename(case)
            (case.parent / "extra").mkdir()
            self.assert_blocked()

    def assert_blocked(self):
        result = suite.run_suite(self.obs)
        self.assertEqual(result["outcome"], "ERROR")
        self.assertIs(result["blocking_failure"], True)
        self.assertFalse(result["cases"])

    def test_hygiene(self):
        forbidden = rb"(?i)(?:/(?:home|Users|mnt/data)/|\b[a-z]:\\|BEGIN \w+ PRIVATE KEY|gh[pousr]_\w{20}|sk-[\w-]{20}|SESSION LOG:)"
        for path in [suite.ROOT / "v2_manifest.json", *(suite.ROOT / "cases_v2").rglob("*")]:
            if path.is_file():
                self.assertIsNone(re.search(forbidden, path.read_bytes()), path)


if __name__ == "__main__":
    unittest.main()
