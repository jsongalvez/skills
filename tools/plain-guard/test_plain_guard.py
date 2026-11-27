"""Tests for tools/plain-guard/plain_guard.py against real incident 17263 and clean prose."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plain_guard  # noqa: E402

INCIDENT_17263 = """
### 1. Cross-Family Craft Pre-Filter Validated (`022` — kept)
Tested a Loc-Kit-aware 4-dimension English craft rubric on ChatGPT Plus.
Promoted strictly as a Rung 1 screening filter.
Built dynamic chapter cast-filtering (`--filter-cast`) and MELT with deterministic LQA rollback.
Live 4-card MUSHRA deck on unseen ch349 plus C4 scores on ORV and WCT.
Or want us to test automated defect-led sheet extraction next.
Run 20261124T094518Z-536e01 under 023-phase2-wave2-v3-vs-melt passed.
"""

CLEAN_PLAIN_REPLY = """
We finished testing two versions of our translation pipeline on chapter 349:
- Our 1-pass version with automatic chapter cast filtering cleared 0 automated rule-check issues and cut sample errors by 21%.
- Our 2-pass source-checked line edit improved prose noticeably, at roughly 4× the quota cost.
- LQA (Localization Quality Assurance — our automated rule-checker) found zero leftover Japanese honorifics.
See [stage2.py](file:///home/ubuntu/Work/literary-mt/src/litmt/stage2.py) and `https://mt.kiel.party/mushra/phase2-ch349-wave2`.
"""


class PlainGuardTest(unittest.TestCase):
    def test_catches_real_incident_17263_jargon_and_ids(self):
        findings = plain_guard.check_text(INCIDENT_17263)
        labels = {f["label"] for f in findings}
        for must_catch in ("LQA", "MELT", "MUSHRA", "Loc-Kit", "Rung 0/1/2", "C4", "--filter-cast", "defect-led sheet extraction"):
            self.assertIn(must_catch, labels, f"missed {must_catch}")
        self.assertTrue(any(f["kind"] == "internal_id" for f in findings))

    def test_passes_clean_plain_english_reply(self):
        findings = plain_guard.check_text(CLEAN_PLAIN_REPLY)
        self.assertEqual(findings, [])

    def test_stop_hook_blocks_once_and_respects_continuation_active(self):
        with tempfile.TemporaryDirectory() as td:
            tp = Path(td) / "transcript.jsonl"
            tp.write_text(json.dumps({
                "step_index": 5, "type": "PLANNER_RESPONSE", "content": INCIDENT_17263,
            }) + "\n", encoding="utf-8")
            first = plain_guard.run_hook({
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
                "transcriptPath": str(tp),
            })
            self.assertEqual(first.get("decision"), "continue")
            self.assertIn("LQA", first.get("reason", ""))
            # Second pass after retry must never loop.
            second = plain_guard.run_hook({
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": True,
                "transcriptPath": str(tp),
            })
            self.assertEqual(second, {})


if __name__ == "__main__":
    unittest.main()
