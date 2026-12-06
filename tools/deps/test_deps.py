#!/usr/bin/env python3
"""Unit tests for tools/deps/deps.py including snapshot diffing (new vs orphaned) and tools.tsv."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import deps  # noqa: E402


class DepsTests(unittest.TestCase):
    def test_tools_tsv_loads_and_includes_uphill(self) -> None:
        tools = deps.load()
        names = {t.name for t in tools}
        self.assertIn("gitleaks", names)
        self.assertIn("uphill", names)
        uphill = next(t for t in tools if t.name == "uphill")
        self.assertEqual(uphill.level, "optional")

    def test_snapshot_detects_added_and_orphaned_capabilities(self) -> None:
        t_a = deps.Tool("alpha", "optional", "alpha", "tests", [], "alpha")
        t_b = deps.Tool("beta", "optional", "beta", "tests", [], "beta")
        t_c = deps.Tool("gamma", "optional", "gamma", "tests", [], "gamma")

        s1 = deps.probe_capabilities([t_a, t_b, t_c], finder=lambda n: f"/usr/bin/{n}" if n in ("alpha", "beta") else None)
        s2 = deps.probe_capabilities([t_a, t_b, t_c], finder=lambda n: f"/usr/bin/{n}" if n in ("beta", "gamma") else None)

        diff = deps.diff_snapshots(s1, s2)
        self.assertEqual(diff["new"], ["tool:gamma"])
        self.assertEqual(diff["orphaned"], ["tool:alpha"])
        self.assertEqual(diff["unchanged_count"], 1)

    def test_snapshot_cli_persists_and_diffs_layers(self) -> None:
        with tempfile.TemporaryDirectory(prefix="deps-snap-") as td:
            snap_file = Path(td) / "snap.json"
            manifest = Path(td) / "tools.tsv"
            manifest.write_text(
                "py\trequired\tpython3\ttests\turl:https://python.org\tpython\n",
                encoding="utf-8",
            )
            r1 = subprocess.run(
                [
                    sys.executable,
                    str(HERE / "deps.py"),
                    "--manifest",
                    str(manifest),
                    "snapshot",
                    "--file",
                    str(snap_file),
                    "--layer",
                    "custom=python3 -c 'print(\"cap1\\ncap2\")'",
                    "--write",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            d1 = json.loads(r1.stdout)
            self.assertIn("custom:cap1", d1["diff"]["new"])
            self.assertIn("custom:cap2", d1["diff"]["new"])
            self.assertEqual(d1["diff"]["orphaned"], [])

            r2 = subprocess.run(
                [
                    sys.executable,
                    str(HERE / "deps.py"),
                    "--manifest",
                    str(manifest),
                    "snapshot",
                    "--file",
                    str(snap_file),
                    "--layer",
                    "custom=python3 -c 'print(\"cap2\\ncap3\")'",
                    "--write",
                    "--json",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            d2 = json.loads(r2.stdout)
            self.assertEqual(d2["diff"]["new"], ["custom:cap3"])
            self.assertEqual(d2["diff"]["orphaned"], ["custom:cap1"])


if __name__ == "__main__":
    unittest.main()
