#!/usr/bin/env python3
"""Unit tests for portable corpus fitness & compaction trigger in tools/drift/drift.py."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drift  # noqa: E402


def _git(cwd: str, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", cwd, *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _init_repo(tmp: str, skill_words: int = 100) -> str:
    _git(tmp, "init", "-q")
    _git(tmp, "config", "user.email", "test@example.com")
    _git(tmp, "config", "user.name", "Test")
    skill_dir = os.path.join(tmp, "own", "alpha")
    os.makedirs(skill_dir, exist_ok=True)
    with open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8") as fh:
        fh.write("---\nname: alpha\n---\n" + " ".join(f"w{i}" for i in range(skill_words)) + "\n")
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", "init")
    sha = _git(tmp, "rev-parse", "--short=7", "HEAD")
    wm_dir = os.path.join(tmp, "own", "principles", "references")
    os.makedirs(wm_dir, exist_ok=True)
    with open(os.path.join(wm_dir, "compaction.json"), "w", encoding="utf-8") as fh:
        json.dump(
            {
                "covered_sha": sha,
                "covered_date": "2026-12-01",
                "word_diff_threshold": 50,
                "host_word_warn": 120,
                "host_word_cap": 150,
            },
            fh,
        )
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "-m", "add watermark")
    return sha


class DriftTest(unittest.TestCase):
    def test_clean_state_does_not_trigger(self):
        with tempfile.TemporaryDirectory() as tmp:
            _init_repo(tmp, skill_words=80)
            m = drift.measure_corpus(tmp)
            self.assertTrue(m["has_watermark"])
            self.assertFalse(m["compaction_due"])
            self.assertEqual(m["words_changed"], 0)
            self.assertEqual(m["crowded_hosts"], [])
            self.assertEqual(drift.format_line(m, []), "")

    def test_word_diff_over_threshold_triggers_compaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            _init_repo(tmp, skill_words=80)
            p = os.path.join(tmp, "own", "alpha", "SKILL.md")
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(" ".join(f"extra{i}" for i in range(70)) + "\n")
            _git(tmp, "add", "-A")
            _git(tmp, "commit", "-q", "-m", "grow alpha")
            m = drift.measure_corpus(tmp)
            self.assertTrue(m["compaction_due"])
            self.assertGreater(m["words_changed"], 50)
            self.assertEqual(m["crowded_hosts"][0][0], "alpha")
            line = drift.format_line(m, [])
            self.assertIn("compaction due (run compact)", line)
            self.assertIn("crowded hosts", line)

    def test_added_skill_triggers_compaction_and_advance_clears(self):
        with tempfile.TemporaryDirectory() as tmp:
            _init_repo(tmp, skill_words=60)
            beta_dir = os.path.join(tmp, "own", "beta")
            os.makedirs(beta_dir, exist_ok=True)
            with open(os.path.join(beta_dir, "SKILL.md"), "w", encoding="utf-8") as fh:
                fh.write("---\nname: beta\n---\nshort skill\n")
            _git(tmp, "add", "-A")
            _git(tmp, "commit", "-q", "-m", "add beta")
            m1 = drift.measure_corpus(tmp)
            self.assertTrue(m1["compaction_due"])
            self.assertEqual(m1["skills_delta"], ["+beta"])
            section = "\n".join(drift.render_section([tmp]))
            self.assertIn("COMPACTION DUE", section)
            self.assertIn("+beta", section)

            head = drift.advance_watermark(tmp)
            self.assertEqual(len(head), 7)
            m2 = drift.measure_corpus(tmp)
            self.assertFalse(m2["compaction_due"])
            self.assertEqual(m2["words_changed"], 0)
            self.assertEqual(m2["skills_delta"], [])


if __name__ == "__main__":
    unittest.main()
