"""Offline verification-owner controls with disposable fixtures."""
import contextlib
import io
import json
import os
from pathlib import Path
import shlex
import sqlite3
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
