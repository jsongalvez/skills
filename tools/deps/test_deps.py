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


    def test_clean_refresh_keeps_legacy_diff_and_human_line(self) -> None:
        with tempfile.TemporaryDirectory(prefix="deps-snap-") as td:
            snap, manifest = self._files(td)
            self._snap(snap, manifest, "custom=python3 -c 'print(\"cap1\")'")
            r = self._snap(snap, manifest, "custom=python3 -c 'print(\"cap1\")'", as_json=False)
            self.assertEqual(r.returncode, 0)
            self.assertEqual(r.stdout.splitlines()[0], f"snapshot ({snap}): total=2 new=0 orphaned=0 unchanged=2")
            self.assertEqual(len(r.stdout.splitlines()), 1)
            d = json.loads(self._snap(snap, manifest, "custom=python3 -c 'print(\"cap1\")'").stdout)["diff"]
            for key in ("total", "new", "orphaned", "unchanged_count", "captured_at", "previous_at"):
                self.assertIn(key, d)
            self.assertEqual((d["unknown"], d["unobserved"]), ({}, {}))
            self.assertEqual(d["layers"]["custom"]["outcome"], "observed")

    def test_successful_empty_probe_reports_scoped_removal(self) -> None:
        with tempfile.TemporaryDirectory(prefix="deps-snap-") as td:
            snap, manifest = self._files(td)
            self._snap(snap, manifest, "custom=python3 -c 'print(\"cap1\")'")
            r = self._snap(snap, manifest, "custom=python3 -c 'pass'")
            self.assertEqual(r.returncode, 0)
            out = json.loads(r.stdout)
            self.assertEqual(out["diff"]["orphaned"], ["custom:cap1"])
            self.assertEqual((out["diff"]["unknown"], out["diff"]["unobserved"]), ({}, {}))
            layer = out["snapshot"]["layers"]["custom"]
            self.assertEqual((layer["status"], layer["count"]), ("ok", 0))
            self.assertEqual(json.loads(snap.read_text())["last_known_capabilities"], {})
            self._snap(snap, manifest, "custom=python3 -c 'print(\"cap1\")'")
            human = self._snap(snap, manifest, "custom=python3 -c 'pass'", as_json=False).stdout
            self.assertIn("- ORPHANED custom:cap1", human)
            self.assertNotIn("UNKNOWN", human)
            self.assertNotIn("UNOBSERVED", human)

    def test_failed_and_timed_out_probes_are_unknown_not_removed(self) -> None:
        cases = {
            "failed": ("custom=python3 -c 'import sys; sys.exit(3)'", 3),
            "timed_out": ("custom=python3 -c 'import time; time.sleep(5)'", None),
        }
        for status, (spec, rc) in cases.items():
            with self.subTest(status=status), tempfile.TemporaryDirectory(prefix="deps-snap-") as td:
                snap, manifest = self._files(td)
                self._snap(snap, manifest, "custom=python3 -c 'print(\"cap1\")'")
                r = self._snap(snap, manifest, spec)
                self.assertEqual(r.returncode, 1)
                out = json.loads(r.stdout)
                diff = out["diff"]
                self.assertEqual(diff["orphaned"], [])
                self.assertEqual(diff["unknown"], {"custom": ["custom:cap1"]})
                self.assertEqual(diff["unobserved"], {})
                row = diff["layers"]["custom"]
                self.assertEqual((row["outcome"], row["status"], row["returncode"]), ("unknown", status, rc))
                self.assertEqual(row["last_known"], ["custom:cap1"])
                self.assertNotIn("custom:cap1", out["snapshot"]["capabilities"])
                stored = json.loads(snap.read_text())
                self.assertEqual(stored["layers"]["custom"]["status"], status)
                self.assertNotIn("count", stored["layers"]["custom"])
                kept = stored["last_known_capabilities"]["custom:cap1"]
                self.assertEqual((kept["observation"], kept["reason"]), ("last_known", "unknown"))
                human = self._snap(snap, manifest, spec, as_json=False).stdout
                self.assertIn(f"? UNKNOWN    layer custom ({status}", human)
                self.assertIn("LAST-KNOWN custom:cap1", human)
                self.assertNotIn("ORPHANED custom", human)
                # A later successful probe still sees the retained capability as prior evidence.
                again = json.loads(self._snap(snap, manifest, "custom=python3 -c 'print(\"cap1\")'").stdout)
                self.assertEqual((again["diff"]["new"], again["diff"]["orphaned"]), ([], []))

    def test_omitted_layer_is_unobserved_and_preserved(self) -> None:
        with tempfile.TemporaryDirectory(prefix="deps-snap-") as td:
            snap, manifest = self._files(td)
            self._snap(snap, manifest, "custom=python3 -c 'print(\"cap1\")'")
            r = self._snap(snap, manifest, None)
            self.assertEqual(r.returncode, 0)
            out = json.loads(r.stdout)
            self.assertEqual(out["diff"]["orphaned"], [])
            self.assertEqual(out["diff"]["unobserved"], {"custom": ["custom:cap1"]})
            self.assertEqual(out["diff"]["unknown"], {})
            self.assertEqual(out["diff"]["layers"]["custom"]["outcome"], "unobserved")
            kept = json.loads(snap.read_text())["last_known_capabilities"]["custom:cap1"]
            self.assertEqual((kept["observation"], kept["reason"]), ("last_known", "unobserved"))
            human = self._snap(snap, manifest, None, as_json=False).stdout
            self.assertIn(". UNOBSERVED layer custom (not requested this refresh) last-known=1", human)
            self.assertNotIn("ORPHANED", human)
            back = json.loads(self._snap(snap, manifest, "custom=python3 -c 'print(\"cap1\")'").stdout)["diff"]
            self.assertEqual((back["new"], back["orphaned"], back["unobserved"]), ([], [], {}))

    def test_tool_subset_diffs_only_requested_scope(self) -> None:
        tools = [deps.Tool(n, "optional", n, "tests", [], n) for n in ("alpha", "beta")]
        s1 = deps.probe_capabilities(tools, finder=lambda n: f"/usr/bin/{n}")
        s2 = deps.probe_capabilities(tools[:1], finder=lambda n: None, tool_scope=["alpha"])
        self.assertEqual(s2["layers"]["tools.tsv"]["probe"], "tools.tsv[alpha]")
        diff = deps.diff_snapshots(s1, s2)
        self.assertEqual(diff["orphaned"], ["tool:alpha"])
        self.assertEqual(diff["unobserved"], {"tools.tsv": ["tool:beta"]})
        merged = deps.merge_snapshots(s1, s2)
        self.assertEqual(list(merged["last_known_capabilities"]), ["tool:beta"])

    def test_reserved_layer_rejected_and_host_oserror_stays_unknown(self) -> None:
        with tempfile.TemporaryDirectory(prefix="deps-snap-") as td:
            snap, manifest = self._files(td)
            for bad_layer in ("tools.tsv=true", "tool=true"):
                r = self._snap(snap, manifest, bad_layer)
                self.assertEqual(r.returncode, 2)
                self.assertIn("reserved", r.stderr)
            # Successful empty probe with no prior items is distinct from an omitted layer in human output.
            empty_human = self._snap(snap, manifest, "empty_layer=python3 -c 'pass'", as_json=False)
            self.assertEqual(empty_human.returncode, 0)
            self.assertIn("= EMPTY      layer empty_layer (probed ok, count=0)", empty_human.stdout)

        tools = [deps.Tool(n, "optional", n, "tests", [], n) for n in ("alpha", "beta")]
        s1 = deps.probe_capabilities(tools, finder=lambda n: f"/usr/bin/{n}")

        def boom(name: str) -> str | None:
            if name == "beta":
                raise OSError("stat failed")
            return f"/usr/bin/{name}"

        s2 = deps.probe_capabilities(tools, finder=boom)
        self.assertEqual(s2["layers"]["tools.tsv"]["status"], "failed")
        self.assertEqual(s2["capabilities"], {})
        diff = deps.diff_snapshots(s1, s2)
        self.assertEqual(diff["orphaned"], [])
        self.assertEqual(diff["unknown"], {"tools.tsv": ["tool:alpha", "tool:beta"]})
        merged = deps.merge_snapshots(s1, s2)
        self.assertEqual(sorted(merged["last_known_capabilities"]), ["tool:alpha", "tool:beta"])

    def test_tool_subset_human_output_reports_outside_requested_scope(self) -> None:
        with tempfile.TemporaryDirectory(prefix="deps-snap-") as td:
            snap = Path(td) / "snap.json"
            manifest = Path(td) / "tools.tsv"
            manifest.write_text(
                "py\trequired\tpython3\ttests\turl:https://python.org\tpython\n"
                "sh\trequired\tsh\ttests\turl:https://posix.org\tsh\n",
                encoding="utf-8",
            )
            subprocess.run(
                [sys.executable, str(HERE / "deps.py"), "--manifest", str(manifest), "snapshot", "--file", str(snap), "--write"],
                capture_output=True, text=True, check=True,
            )
            sub = subprocess.run(
                [sys.executable, str(HERE / "deps.py"), "--manifest", str(manifest), "snapshot", "--file", str(snap), "py"],
                capture_output=True, text=True, check=True,
            )
            self.assertIn(". UNOBSERVED layer tools.tsv (outside requested scope) last-known=1", sub.stdout)

    def test_successful_empty_probe_retained_across_omitted_host_only_writes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="deps-snap-") as td:
            snap, manifest = self._files(td)
            # First probe custom layer successfully with zero capabilities (verified empty)
            r1 = self._snap(snap, manifest, "custom=python3 -c 'pass'")
            self.assertEqual(r1.returncode, 0)
            # Second write is host-only (omits custom): must retain empty layer record & provenance in JSON and human output
            r2 = self._snap(snap, manifest, None)
            self.assertEqual(r2.returncode, 0)
            out2 = json.loads(r2.stdout)
            self.assertEqual(out2["diff"]["orphaned"], [])
            self.assertIn("custom", out2["diff"]["unobserved"])
            self.assertEqual(out2["diff"]["unobserved"]["custom"], [])
            layer_diff = out2["diff"]["layers"]["custom"]
            self.assertEqual(layer_diff["outcome"], "unobserved")
            self.assertEqual(layer_diff["last_known_status"], "ok")
            self.assertEqual(layer_diff["last_known_count"], 0)
            self.assertTrue(layer_diff["last_observed_at"])
            self.assertTrue(layer_diff["last_known_probe"])
            stored = json.loads(snap.read_text(encoding="utf-8"))
            self.assertIn("custom", stored["last_known_layers"])
            self.assertEqual(stored["last_known_layers"]["custom"]["status"], "ok")
            self.assertEqual(stored["last_known_layers"]["custom"]["count"], 0)
            self.assertEqual(stored["last_known_layers"]["custom"]["reason"], "unobserved")
            # A subsequent host-only write in human format STILL reports the unobserved empty layer
            human = self._snap(snap, manifest, None, as_json=False)
            self.assertEqual(human.returncode, 0)
            self.assertIn(". UNOBSERVED layer custom (not requested this refresh) last-known=0 (last-known ok, count=0)", human.stdout)
            # Persisted snapshot still carries custom after repeated omitted writes
            stored2 = json.loads(snap.read_text(encoding="utf-8"))
            self.assertEqual(stored2["last_known_layers"]["custom"]["count"], 0)
            # Verified empty -> failed probe -> omitted host-only write retains last-known ok count=0!
            r_fail = self._snap(snap, manifest, "custom=python3 -c 'import sys; sys.exit(2)'")
            self.assertEqual(r_fail.returncode, 1)
            r_omit_after_fail = self._snap(snap, manifest, None)
            self.assertEqual(r_omit_after_fail.returncode, 0)
            out_af = json.loads(r_omit_after_fail.stdout)
            self.assertEqual(out_af["diff"]["layers"]["custom"]["last_known_status"], "ok")
            self.assertEqual(out_af["diff"]["layers"]["custom"]["last_known_count"], 0)
            human_af = self._snap(snap, manifest, None, as_json=False)
            self.assertIn("(last-known ok, count=0)", human_af.stdout)

    def _files(self, td: str) -> tuple[Path, Path]:
        manifest = Path(td) / "tools.tsv"
        manifest.write_text("py\trequired\tpython3\ttests\turl:https://python.org\tpython\n", encoding="utf-8")
        return Path(td) / "snap.json", manifest

    def _snap(self, snap: Path, manifest: Path, layer: str | None, as_json: bool = True) -> subprocess.CompletedProcess:
        cmd = [sys.executable, str(HERE / "deps.py"), "--manifest", str(manifest), "snapshot",
               "--file", str(snap), "--write", "--timeout", "0.5"]
        if layer:
            cmd += ["--layer", layer]
        if as_json:
            cmd.append("--json")
        return subprocess.run(cmd, capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
