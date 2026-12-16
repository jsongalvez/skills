"""V2 fixtures are test-owned, independent of actor results and the live bank."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import v2_runner as v2


SPEC = """schema_version: 2
assertions:
  routing:
    must_open: ["verify"]
    forbid_open: ["design"]
  tool_trace:
    must_call_before_write: ["read"]
    must_call:
      - tool: read
        arg_regex: evidence
    forbid_call: ["delete"]
  artifacts:
    files_exist: ["proof.txt"]
    file_regex:
      - path: proof.txt
        matches: '^verified'
    command_checks:
      - cmd: test -s proof.txt
        expect_exit: 0
  output_schema:
    must_match_regex: ["^OK"]
    forbid_regex: ["UNTESTED"]
custom_check: true
llm_judge: null
"""
SOURCE = b"""def check(ctx):
    return (ctx["output"].endswith("!"), "final punctuation")
"""


class Deterministic(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "cases_v2" / "proof"
        (self.root / "workspace").mkdir(parents=True)
        self.workspace = Path(temp.name) / "observed-output"
        self.workspace.mkdir()
        (self.root / "case.yaml").write_text(SPEC)
        (self.root / "prompt.md").write_text("Verify and write proof.")
        (self.root / "checks.py").write_bytes(SOURCE)
        (self.workspace / "proof.txt").write_text("verified")
        self.pin = hashlib.sha256(SOURCE).hexdigest()
        path = "own/verify/SKILL.md"
        self.trace = [dict(id="a", kind="read", path=path, result="ok", sha256=hashlib.sha256(b"rule").hexdigest())]
        self.calls = [dict(tool="read", args={"path": "evidence"}), dict(tool="write", args={"path": "proof.txt"})]
        self.args = dict(output="OK!", exposure_log=self.trace, tool_calls=self.calls,
                         files={path: b"rule"}, workspace=self.workspace)

    def load(self):
        return v2.load_case(self.root, trusted_check_sha256=self.pin)

    def test_pass_and_independent_failures(self):
        case = self.load()
        receipt = v2.evaluate(case, **self.args)
        self.assertEqual(json.loads(json.dumps(receipt)), v2.evaluate(case, **self.args))
        self.assertEqual((receipt["verdict"], len(receipt["checks"])), ("PASS", 11))
        self.assertEqual((receipt["llm_calls"], receipt["cost_basis"], receipt["g72_override"],
                          receipt["cost_normalized_usd"]), (0, "deterministic", False, 0))
        self.trace[0].update(result="blocked", sha256=None)
        self.calls.reverse()
        self.calls.append(dict(tool="delete", args={}))
        self.args["output"] = "UNTESTED"
        (self.workspace / "proof.txt").unlink()
        report = v2.evaluate(case, **self.args)
        self.assertEqual(report["verdict"], "FAIL")
        self.assertEqual({c["assertion"] for c in report["checks"] if not c["passed"]},
                         {"must_open", "must_call_before_write", "forbid_call", "files_exist", "file_regex",
                          "command_checks", "must_match_regex", "forbid_regex", "custom_check"})

    def test_wrong_arm_or_bare_attempt_never_counts(self):
        for result in ("ok", "attempted"):
            self.trace[0].update(result=result, sha256=None)
            with self.assertRaisesRegex(ValueError, "unverified"):
                v2.evaluate(self.load(), **self.args)
        self.trace.clear()
        self.assertEqual(v2.evaluate(self.load(), **self.args)["verdict"], "FAIL")

    def test_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "unverified"):
            v2.load_case(self.root)
        for old, replacement in (("schema_version: 2", "schema_version: 1"),
                                 ("null", "judge"), ("forbid_call", "typo"), ("test -s", "unsupported"),
                                 ("proof.txt", "../proof.txt"), ("schema_version: 2", "schema_version: 2\nschema_version: 2")):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                (self.root / "case.yaml").write_text(SPEC.replace(old, replacement))
                v2.evaluate(self.load(), **self.args)

    def test_output_only(self):
        (self.root / "checks.py").unlink()
        (self.root / "case.yaml").write_text('schema_version: 2\nassertions:\n  output_schema:\n    must_match_regex: ["^a"]\n')
        case = v2.load_case(self.root)
        self.assertIsNone(case["llm_judge"])
        self.assertEqual(v2.evaluate(case, output="abc")["verdict"], "PASS")

    def test_artifacts_need_observed_workspace_not_evaluator_seed(self):
        case = self.load()
        (case["workspace"] / "proof.txt").write_text("verified")
        self.args.pop("workspace")
        self.calls.pop()  # The actor created no proof.
        with self.assertRaisesRegex(ValueError, "observed workspace"):
            v2.evaluate(case, **self.args)
        with self.assertRaisesRegex(ValueError, "evaluator fixture"):
            v2.evaluate(case, workspace=case["workspace"], **self.args)
        output = self.root.parent.parent / "observed-empty"
        output.mkdir()
        report = v2.evaluate(case, workspace=output, **self.args)
        self.assertEqual(report["verdict"], "FAIL")
        self.assertEqual({c["assertion"] for c in report["checks"] if not c["passed"]},
                         {"files_exist", "file_regex", "command_checks"})
