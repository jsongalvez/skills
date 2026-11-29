#!/usr/bin/env python3
"""Unit and live-git integration tests for tools/conflict-context/extract_conflict_context.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "extract_conflict_context.py"
sys.path.insert(0, str(HERE))
import extract_conflict_context as mod  # noqa: E402


def _git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=check,
    )


def _init_repo(repo: Path) -> None:
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.name", "Test User")
    _git(repo, "config", "user.email", "test@example.com")


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestConflictContext(unittest.TestCase):
    def test_clean_repo_text_and_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            (repo / "a.txt").write_text("hello\n", encoding="utf-8")
            _git(repo, "add", "a.txt")
            _git(repo, "commit", "-m", "init")

            r_text = _run_cli("--repo", str(repo))
            self.assertEqual(r_text.returncode, 0, r_text.stderr)
            self.assertIn("conflicted files: 0", r_text.stdout)

            r_json = _run_cli("--repo", str(repo), "--json")
            self.assertEqual(r_json.returncode, 0, r_json.stderr)
            payload = json.loads(r_json.stdout)
            self.assertEqual(payload["conflicted_files"], [])

    def test_text_conflict_summary_detail_and_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            (repo / "app.txt").write_text("line1\nshared\nline3\n", encoding="utf-8")
            _git(repo, "add", "app.txt")
            _git(repo, "commit", "-m", "base")

            _git(repo, "checkout", "-b", "feature")
            (repo / "app.txt").write_text("line1\ntheirs-change\nline3\n", encoding="utf-8")
            _git(repo, "commit", "-am", "feature")

            _git(repo, "checkout", "main")
            (repo / "app.txt").write_text("line1\nours-change\nline3\n", encoding="utf-8")
            _git(repo, "commit", "-am", "main")

            merge = _git(repo, "merge", "feature", check=False)
            self.assertNotEqual(merge.returncode, 0)

            summary = _run_cli("--repo", str(repo))
            self.assertEqual(summary.returncode, 0, summary.stderr)
            self.assertIn("conflicted files: 1", summary.stdout)
            self.assertIn("- app.txt | type=text | stages=1,2,3 | hunks=1", summary.stdout)

            detail = _run_cli("--repo", str(repo), "--file", "app.txt", "--context", "1")
            self.assertEqual(detail.returncode, 0, detail.stderr)
            self.assertIn("== app.txt ==", detail.stdout)
            self.assertIn("ours-change", detail.stdout)
            self.assertIn("theirs-change", detail.stdout)
            self.assertIn("ours vs theirs diff:", detail.stdout)

            detail_json = _run_cli("--repo", str(repo), "--all", "--json")
            self.assertEqual(detail_json.returncode, 0, detail_json.stderr)
            data = json.loads(detail_json.stdout)
            self.assertEqual(len(data["conflicted_files"]), 1)
            entry = data["conflicted_files"][0]
            self.assertEqual(entry["conflict_type"], "text")
            self.assertEqual(entry["hunks"][0]["ours"], ["ours-change"])
            self.assertEqual(entry["hunks"][0]["theirs"], ["theirs-change"])

    def test_diff3_empty_base_preserved(self) -> None:
        lines = [
            "before",
            "<<<<<<< HEAD",
            "ours",
            "||||||| base",
            "=======",
            "theirs",
            ">>>>>>> feature",
            "after",
        ]
        hunks, err = mod.parse_conflict_hunks(lines, context=1)
        self.assertIsNone(err)
        self.assertEqual(len(hunks), 1)
        self.assertEqual(hunks[0]["base"], [])
        self.assertEqual(hunks[0]["base_label"], "base")

    def test_unterminated_conflict_reports_parse_error(self) -> None:
        lines = ["<<<<<<< HEAD", "ours only"]
        hunks, err = mod.parse_conflict_hunks(lines, context=2)
        self.assertEqual(hunks, [])
        self.assertIsNotNone(err)
        self.assertIn("unterminated conflict", err or "")

    def test_deleted_by_them_and_empty_stage_preview(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            _init_repo(repo)
            (repo / "keep.txt").write_text("v1\n", encoding="utf-8")
            _git(repo, "add", "keep.txt")
            _git(repo, "commit", "-m", "base")

            _git(repo, "checkout", "-b", "drop-branch")
            _git(repo, "rm", "keep.txt")
            _git(repo, "commit", "-m", "delete keep")

            _git(repo, "checkout", "main")
            (repo / "keep.txt").write_text("", encoding="utf-8")
            _git(repo, "commit", "-am", "empty keep")

            merge = _git(repo, "merge", "drop-branch", check=False)
            self.assertNotEqual(merge.returncode, 0)

            res = _run_cli("--repo", str(repo), "--all", "--json")
            self.assertEqual(res.returncode, 0, res.stderr)
            entry = json.loads(res.stdout)["conflicted_files"][0]
            self.assertEqual(entry["conflict_type"], "deleted-by-them")
            self.assertEqual(entry["stages"], [1, 2])
            self.assertEqual(entry["index_preview"]["ours"], [])
            self.assertEqual(entry["index_preview"]["base"], ["v1"])
            self.assertIsNone(entry["index_preview"]["theirs"])

    def test_error_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            non_repo = _run_cli("--repo", tmp)
            self.assertEqual(non_repo.returncode, 2)

            repo = Path(tmp) / "repo"
            repo.mkdir()
            _init_repo(repo)
            (repo / "f.txt").write_text("base\n", encoding="utf-8")
            _git(repo, "add", "f.txt")
            _git(repo, "commit", "-m", "base")
            _git(repo, "checkout", "-b", "b")
            (repo / "f.txt").write_text("b\n", encoding="utf-8")
            _git(repo, "commit", "-am", "b")
            _git(repo, "checkout", "main")
            (repo / "f.txt").write_text("m\n", encoding="utf-8")
            _git(repo, "commit", "-am", "m")
            _git(repo, "merge", "b", check=False)

            missing = _run_cli("--repo", str(repo), "--file", "nope.txt")
            self.assertEqual(missing.returncode, 2)
            self.assertIn("conflicted file not found", missing.stderr)

            outside = _run_cli("--repo", str(repo), "--file", "../escape.txt")
            self.assertEqual(outside.returncode, 2)
            self.assertIn("outside repository", outside.stderr)


if __name__ == "__main__":
    unittest.main()
