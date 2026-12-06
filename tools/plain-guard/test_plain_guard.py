"""Tests for tools/plain-guard/plain_guard.py with externalized user jargon and generic IDs."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plain_guard  # noqa: E402

SAMPLE_RULES = {
    "terms": [
        {"pattern": r"\bQAC\b", "label": "QAC", "plain": "automated rule check"},
        {"pattern": r"\bDLP2\b", "label": "DLP2", "plain": "2-pass line edit"},
        {"pattern": r"\bBLD4\b", "label": "BLD4", "plain": "4-option blind reading deck"},
        {"pattern": r"\bStage\s*[012]\b", "label": "Stage 0/1/2", "plain": "screening tier"},
    ],
    "id_patterns": [
        {"pattern": r"\b\d{8}T\d{6}Z-[0-9a-f]{6,}\b", "label": "raw run ID"},
        {"pattern": r"\b0\d{2}-[a-z0-9-]+\b", "label": "internal job ID"},
        {"pattern": r"\b(?:CATCH|FND)-\d{3,}\b", "label": "internal finding ID"},
    ],
}

SAMPLE_JARGON_REPLY = """
### 1. Pre-Filter Validated
Promoted strictly as a Stage 1 screening filter after a DLP2 pass with QAC rollback.
Live 4-card BLD4 deck passed.
Run 20261124T094518Z-536e01 under 023-wave2-check passed (closed CATCH-037).
"""

CLEAN_PLAIN_REPLY = """
We finished testing two versions of our pipeline on sample 349:
- The 1-pass version cleared 0 automated rule-check issues and cut errors by 21%.
- QAC (Quality Assurance Check — our automated rule-checker) found zero issues.
See [stage2.py](https://example.org/repo/stage2.py).
"""


class PlainGuardTest(unittest.TestCase):
    def test_catches_configured_jargon_and_generic_ids(self):
        findings = plain_guard.check_text(SAMPLE_JARGON_REPLY, SAMPLE_RULES)
        labels = {f["label"] for f in findings}
        for must_catch in ("QAC", "DLP2", "BLD4", "Stage 0/1/2"):
            self.assertIn(must_catch, labels, f"missed {must_catch}")
        self.assertTrue(any(f["kind"] == "internal_id" for f in findings))

    def test_repo_terms_json_has_no_project_jargon(self):
        raw = json.loads(plain_guard.TERMS_FILE.read_text("utf-8"))
        self.assertEqual(raw.get("terms"), [])
        self.assertTrue(len(raw.get("id_patterns", [])) >= 3)

    def test_passes_clean_plain_english_reply(self):
        findings = plain_guard.check_text(CLEAN_PLAIN_REPLY, SAMPLE_RULES)
        self.assertEqual(findings, [])

    def test_stop_hook_loads_policy_config_and_respects_continuation_active(self):
        with tempfile.TemporaryDirectory() as td:
            cfg = Path(td) / "policy.json"
            cfg.write_text(json.dumps({"jargon_terms": SAMPLE_RULES["terms"]}), encoding="utf-8")
            tp = Path(td) / "transcript.jsonl"
            tp.write_text(json.dumps({
                "step_index": 5, "type": "PLANNER_RESPONSE", "content": SAMPLE_JARGON_REPLY,
            }) + "\n", encoding="utf-8")
            prev = os.environ.get("SKILLS_POLICY_CONFIG")
            os.environ["SKILLS_POLICY_CONFIG"] = str(cfg)
            try:
                first = plain_guard.run_hook({
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": False,
                    "transcriptPath": str(tp),
                })
                self.assertEqual(first.get("decision"), "continue")
                self.assertIn("QAC", first.get("reason", ""))
                self.assertIn("Fix:", first.get("reason", ""))
                second = plain_guard.run_hook({
                    "terminationReason": "NO_TOOL_CALL",
                    "continuationActive": True,
                    "transcriptPath": str(tp),
                })
                self.assertEqual(second, {})
            finally:
                if prev is None:
                    os.environ.pop("SKILLS_POLICY_CONFIG", None)
                else:
                    os.environ["SKILLS_POLICY_CONFIG"] = prev


if __name__ == "__main__":
    unittest.main()
