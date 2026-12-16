"""Offline verification-owner controls with disposable fixtures."""
import contextlib
import io
import json
import os
from pathlib import Path
import shlex
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import maintain
import verify_registry


class Boundaries(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)

    def cli(self, *args, rc=0):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = maintain.main([*map(str, args), "--json"])
        self.assertEqual(code, rc, out.getvalue())
        return json.loads(out.getvalue())

    def test_anchor_ratchet(self):
        def git(*args):
            subprocess.run(["git", "-C", self.root, *args], check=True)
        git("init", "-q")
        owner = self.root / "billing.py"
        witness = self.root / "checks.py"
        manifest = self.root / verify_registry.MANIFEST_NAME
        cfg = self.root / ".maintain-ratchet.json"
        owner.write_text("def charge(): return 1")
        witness.write_text("class Case:\n    async def test_charge(self): assert charge() == 1")
        anchor = dict(claim="charge", owner="billing.py:charge", witness="checks.py:Case.test_charge")
        manifest.write_text(json.dumps({"anchors": [anchor]}))
        metric = {"kind": "anchor_drift", "baseline": []}
        cfg.write_text(json.dumps({"metrics": {"links": metric}}))
        git("add", ".")
        verify = ("verify-paths", "--root", self.root, "--files", "billing.py")
        ratchet = ("ratchet", "--root", self.root)
        self.assertTrue(self.cli(*verify)["ok"])
        witness.write_text("# def test_charge(self): ...")
        warning = self.cli(*verify, rc=1)
        self.assertEqual((warning["rule_id"], warning["evidence_tier"]), ("anchor-drift", "static"))
        self.assertTrue(self.cli(*ratchet)["ok"])  # staged owner and witness still intact
        git("add", ".")
        row = self.cli(*ratchet, rc=1)["metrics"][0]
        self.assertEqual(row["warnings"], warning["warnings"])
        metric["baseline"] = row["warnings"]
        cfg.write_text(json.dumps({"metrics": {"links": metric}}))
        git("add", ".")
        self.assertTrue(self.cli(*ratchet)["ok"])
        witness.write_text("class Case:\n    def test_charge(self): assert charge()")
        owner.write_text("def charge(): pass")
        git("add", ".")
        changed = self.cli(*ratchet, "--update", rc=1)["metrics"][0]
        self.assertEqual(len(changed["warnings"]), 1)
        self.assertNotEqual(changed["warnings"], row["warnings"])
        self.assertEqual(json.loads(cfg.read_text())["metrics"]["links"]["baseline"], [])
        manifest.write_text(json.dumps({"anchors": [anchor, anchor]}))
        self.assertFalse(self.cli(*verify, rc=1)["ok"])

    def test_receipt_admission(self):
        report = self.root / "report.md"
        report.write_text("1/2 PASS")
        rows = self.root / "rows.jsonl"
        head = "a" * 40
        base = dict(receipt_version=1, candidate_sha=head, evidence_tier="synthetic-real-path")
        valid = [dict(base, verdict="PASS", scope_coverage="supported"),
                 dict(base, verdict="FAIL", scope_coverage="disproven"),
                 dict(base, verdict="SKIPPED", evidence_tier="missing", scope_coverage="unsupported")]
        cmd = ("verify-report", report, "--jsonl", rows)
        def write(items):
            rows.write_text("\n".join(map(json.dumps, items)))
        write(valid)
        self.assertFalse(self.cli(*cmd, rc=1)["ok"])
        cmd += ("--expected-head", head)
        receipt = self.cli(*cmd)["stats"]["receipt"]
        self.assertEqual(receipt["scope_coverage"], {"supported": 1, "disproven": 1, "unsupported": 1})
        self.assertEqual(receipt["evidence_tier"]["synthetic-real-path"], 2)
        for wrong in ({"candidate_sha": "b" * 40}, {"receipt_version": True}, {"receipt_version": 2},
                      {"evidence_tier": "missing"}, {"scope_coverage": "unsupported"}):
            write([valid[0], {**valid[1], **wrong}, valid[2]])
            err = self.cli(*cmd, rc=1)
            self.assertEqual((err["rule_id"], err["evidence_tier"]), ("report-receipt", "static"))
        write(valid)
        report.write_text("2/2 PASS")
        self.assertFalse(self.cli(*cmd, rc=1)["ok"])
        report.write_text("1/2 PASS")
        with rows.open("a") as f:
            f.write("\n{")
        self.assertFalse(self.cli(*cmd, rc=1)["ok"])

    def test_ml_schema(self):
        path = self.root / "experiment.json"
        record = dict(verdict="exploratory", isolates="package", exposure={"items": ["doc-1"]})
        path.write_text(json.dumps(record))
        self.assertTrue(self.cli("experiment-check", path)["ok"])
        cost = dict(generation=0.1, retry=0.2, judge=0.3, total=0.6)
        ml = dict(record, type="ml", dataset_hash="a"*64, split_hash="b"*64, matched_regime="runs/pair",
                  build_noise_check="runs/aa", epistasis_ledger=[], actor_family="alpha", judge_family="beta",
                  n=2, units=["book-a", "book-b"], reps=3, cost=cost)
        path.write_text(json.dumps(ml))
        self.assertTrue(self.cli("experiment-check", path)["ok"])
        for wrong in ({"dataset_hash": ""}, {"split_hash": "short"}, {"matched_regime": False},
                      {"build_noise_check": "failed"}, {"epistasis_ledger": None}, {"judge_family": " ALPHA "},
                      {"n": 6}, {"reps": True}, {"units": ["book-a"] * 2},
                      {"cost": dict(cost, total=0.4)}, {"cost": dict(cost, retry=-1)}):
            path.write_text(json.dumps({**ml, **wrong}))
            err = self.cli("experiment-check", path, rc=1)
            self.assertEqual((err["rule_id"], err["evidence_tier"]), ("experiment-schema", "static"))
            self.assertEqual(err["licenses"], "none")

    def test_no_db_command_runs_without_inherited_selectors(self):
        (self.root / "probe.py").write_text(
            "import os, pathlib\n"
            "assert all(key not in os.environ for key in "
            "('DB_PATH', 'DATABASE_URL', 'TEST_DB_PATH', 'TEST_DATABASE_URL'))\n"
            "pathlib.Path('ran').touch()\n"
        )
        command = shlex.join([sys.executable, "probe.py"])
        (self.root / verify_registry.MANIFEST_NAME).write_text(json.dumps({
            "paths": [{"owner_files": ["module.py"], "e2e_cmd": command}],
        }))
        with patch.dict(os.environ, {"DB_PATH": "reserved", "DATABASE_URL": "reserved"}), \
                patch.object(sqlite3, "connect") as connect:
            result = self.cli("verify-paths", "--root", self.root, "--files", "module.py", "--run")
            self.assertTrue(result["ok"])
            connect.assert_not_called()
            self.assertTrue((self.root / "ran").exists())

    def test_scratch_db(self):
        (self.root / "probe.py").write_text(
            "import os, sqlite3, pathlib\n"
            "path = os.environ['DB_PATH']\n"
            "assert os.environ['DATABASE_URL'] == 'sqlite:///' + path\n"
            "with sqlite3.connect(path) as c:\n"
            "    c.execute('create table probe(i int)')\n"
            "pathlib.Path('ran').write_text(path)\n"
        )
        entry = {"owner_files": ["module.py"], "e2e_cmd": shlex.join([sys.executable, "probe.py"])}
        manifest = self.root / verify_registry.MANIFEST_NAME
        marker = self.root / "ran"
        cmd = ("verify-paths", "--root", self.root, "--files", "module.py", "--run")
        with patch.dict(os.environ, {"PATH": os.environ["PATH"]}, clear=True), \
                patch.object(sqlite3, "connect", wraps=sqlite3.connect) as connect:
            for selector, env in (("unknown", {}), (None, {}), ("sqlite", {"DB_PATH": "reserved"})):
                manifest.write_text(json.dumps({"paths": [dict(entry, scratch_db=selector)]}))
                with patch.dict(os.environ, env):
                    error = self.cli(*cmd, rc=1)["affected"][0]
                self.assertEqual((error["rule_id"], error["evidence_tier"]), ("scratch-db-isolation", "static"))
                connect.assert_not_called()
                self.assertFalse(marker.exists())
            self.assertTrue(self.cli(*cmd)["ok"])
            connect.assert_called_once()
            db = Path(marker.read_text())
            self.assertEqual(connect.call_args.args, (db,))
            self.assertFalse(db.exists())


if __name__ == "__main__":
    unittest.main()
