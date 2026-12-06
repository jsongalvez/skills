"""Tests for tools/memory/skill_memory.py: JSONL-native ingestion, RETEST CEILING alerts, no answer leaks."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skill_memory as sm  # noqa: E402


class SkillMemoryTests(unittest.TestCase):
    def test_derives_predictions_regressions_stale_gauge_and_excludes_raw_answers(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "evals" / "cases").mkdir(parents=True)
            (root / "evals" / "results").mkdir(parents=True)
            (root / "evals" / "GAUGE").write_text("opencode-go/hy4-flash-free\n", encoding="utf-8")
            for cid, sk in (("r1", "retrospective"), ("r2", "retrospective"), ("o1", "orient")):
                (root / "evals" / "cases" / f"{cid}.md").write_text(
                    f"---\nid: {cid}\nskill: {sk}\nkind: positive\ndiscriminating: yes\n---\nPrompt\n",
                    encoding="utf-8",
                )
            with open(root / "evals" / "results" / "2026-11-25T000000Z-old.jsonl", "w", encoding="utf-8") as fh:
                for row in (
                    {"case": "r1", "skill": "retrospective", "verdict": "FAIL", "skill_sha": "aaa",
                     "model": "old/model", "answer": "SECRET_RAW_ANSWER_BLOB"},
                    {"case": "r2", "skill": "retrospective", "verdict": "PASS", "skill_sha": "aaa",
                     "model": "old/model", "answer": "SECRET_RAW_ANSWER_BLOB"},
                    {"case": "o1", "skill": "orient", "verdict": "PASS", "skill_sha": "bbb",
                     "model": "old/model", "answer": "SECRET_RAW_ANSWER_BLOB"},
                ):
                    fh.write(json.dumps(row) + "\n")
            with open(root / "evals" / "results" / "2026-11-27T000000Z-new.jsonl", "w", encoding="utf-8") as fh:
                for row in (
                    {"case": "r1", "skill": "retrospective", "verdict": "PASS", "skill_sha": "ccc",
                     "model": "opencode-go/hy4-flash-free", "predicted_flip": True,
                     "root_cause": "retro-memory-gap", "answer": "ANOTHER_SECRET_BLOB"},
                    {"case": "r2", "skill": "retrospective", "verdict": "FAIL", "skill_sha": "ccc",
                     "model": "opencode-go/hy4-flash-free", "predicted_flip": False,
                     "root_cause": "retro-memory-gap", "answer": "ANOTHER_SECRET_BLOB"},
                ):
                    fh.write(json.dumps(row) + "\n")

            data = sm.derive_skill_memory(root, retros_dir=None, policy_log=None, production_models=[])
            raw = json.dumps(data)
            self.assertNotIn("SECRET_RAW_ANSWER_BLOB", raw)
            self.assertNotIn("ANOTHER_SECRET_BLOB", raw)

            by_fc = {g["failure_class"]: g for g in data["groups"]}
            self.assertIn("retro-memory-gap", by_fc)
            att = by_fc["retro-memory-gap"]["attempts"][-1]
            self.assertEqual(att["predicted_flips"], ["r1"])
            self.assertEqual(att["observed_flips"], ["r1"])
            self.assertEqual(att["regressions"], ["r2"])
            self.assertIsNone(by_fc["retro-memory-gap"]["stale_gauge_check"])
            self.assertIsNotNone(by_fc["orient"]["stale_gauge_check"])

    def test_jsonl_retro_runtime_telemetry_and_retest_ceiling_on_model_upgrade(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "evals" / "cases").mkdir(parents=True)
            (root / "evals" / "results").mkdir(parents=True)
            (root / "evals" / "GAUGE").write_text("provider/model-v2\n", encoding="utf-8")

            # Structured vehicle-ceiling record from an older model
            retros = root / "retros"
            retros.mkdir()
            (retros / "2026-12-06.jsonl").write_text(
                "\n".join([
                    json.dumps({
                        "kind": "failure_class",
                        "id": "FC-01",
                        "severity": "S1",
                        "summary": "Skipped guard check on branch",
                        "status": "open",
                    }),
                    json.dumps({
                        "kind": "vehicle-ceiling",
                        "id": "CEIL-01",
                        "model": "provider/model-v1",
                        "date": "2026-12-01",
                        "repro": "python3 evals/run.py --case x",
                        "reopen_on_model_upgrade": True,
                    }),
                ]) + "\n",
                encoding="utf-8",
            )
            # Markdown files are intentionally ignored (zero markdown-table scraping)
            (retros / "2026-12-06.md").write_text("| S1 | markdown table should be ignored | open |\n", encoding="utf-8")

            plog = root / "events.jsonl"
            plog.write_text(
                "\n".join([
                    json.dumps({"event": "tool", "decision": "would_block", "rule": "vcs-bypass"}),
                    json.dumps({"event": "post_tool", "decision": "diagnose_cue"}),
                ]) + "\n",
                encoding="utf-8",
            )

            data = sm.derive_skill_memory(root, retros_dir=retros, policy_log=plog, production_models=[])
            self.assertEqual(len(data["recent_retro_classes"]), 1)
            self.assertEqual(data["recent_retro_classes"][0]["id"], "FC-01")
            self.assertEqual(data["runtime_telemetry"]["would_block"], 1)
            self.assertEqual(data["runtime_telemetry"]["diagnose_cues"], 1)
            self.assertEqual(len(data["retest_ceiling_alerts"]), 1)
            self.assertEqual(data["retest_ceiling_alerts"][0]["alert"], "RETEST CEILING")
            self.assertIn("RETEST CEILING", sm.render_text(data))

            # When GAUGE matches the recorded model, no RETEST CEILING fires
            (root / "evals" / "GAUGE").write_text("provider/model-v1\n", encoding="utf-8")
            data_same = sm.derive_skill_memory(root, retros_dir=retros, policy_log=plog, production_models=[])
            self.assertEqual(data_same["retest_ceiling_alerts"], [])


if __name__ == "__main__":
    unittest.main()
