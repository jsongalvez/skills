"""Tests for tools/memory/skill_memory.py: causal grouping, predictions, stale gauge, no answer leaks."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skill_memory as sm  # noqa: E402


class SkillMemoryTests(unittest.TestCase):
    def test_derives_predictions_regressions_stale_gauge_and_excludes_raw_answers(self):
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
            # Run 1 on older model: r1=FAIL, r2=PASS, o1=PASS
            with open(root / "evals" / "results" / "2026-11-25T000000Z-old.jsonl", "w") as fh:
                for row in (
                    {"case": "r1", "skill": "retrospective", "verdict": "FAIL", "skill_sha": "aaa",
                     "model": "old/model", "answer": "SECRET_RAW_ANSWER_BLOB"},
                    {"case": "r2", "skill": "retrospective", "verdict": "PASS", "skill_sha": "aaa",
                     "model": "old/model", "answer": "SECRET_RAW_ANSWER_BLOB"},
                    {"case": "o1", "skill": "orient", "verdict": "PASS", "skill_sha": "bbb",
                     "model": "old/model", "answer": "SECRET_RAW_ANSWER_BLOB"},
                ):
                    fh.write(json.dumps(row) + "\n")
            # Run 2 on current gauge with --predict and --root-cause
            with open(root / "evals" / "results" / "2026-11-27T000000Z-new.jsonl", "w") as fh:
                for row in (
                    {"case": "r1", "skill": "retrospective", "verdict": "PASS", "skill_sha": "ccc",
                     "model": "opencode-go/hy4-flash-free", "predicted_flip": True,
                     "root_cause": "retro-memory-gap", "answer": "ANOTHER_SECRET_BLOB"},
                    {"case": "r2", "skill": "retrospective", "verdict": "FAIL", "skill_sha": "ccc",
                     "model": "opencode-go/hy4-flash-free", "predicted_flip": False,
                     "root_cause": "retro-memory-gap", "answer": "ANOTHER_SECRET_BLOB"},
                ):
                    fh.write(json.dumps(row) + "\n")

            data = sm.derive_skill_memory(root, retros_dir=None)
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

            # orient only ran on old/model -> stale_gauge_check must flag
            self.assertIsNotNone(by_fc["orient"]["stale_gauge_check"])


if __name__ == "__main__":
    unittest.main()
