"""Tests for tools/memory/skill_memory.py: JSONL-native ingestion, RETEST CEILING alerts, no answer leaks."""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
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


def _init_git(root: Path) -> str:
    git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
           "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false"]
    subprocess.run(git + ["init", "-q"], check=True)
    subprocess.run(git + ["add", "-A"], check=True)
    subprocess.run(git + ["commit", "-q", "-m", "init"], check=True)
    return subprocess.run(git + ["rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def _rev_shas(root: Path, rev: str) -> dict[str, str]:
    ok, shas, err = sm._skill_shas_at_rev(root, rev)
    assert ok, err
    return shas


def _pass_row(case: str, skill: str, shas: dict[str, str]) -> dict:
    row = {"case": case, "skill": skill, "verdict": "PASS", "skill_sha": shas[skill]}
    if "principles" in shas:
        row["router_sha"] = shas["principles"]
    return row


def _corpus_fixture(root: Path, skills=("principles", "distill", "verify", "execute-safely")) -> Path:
    """Repo with installed skills well under every size cap, plus an empty retro dir."""
    (root / "evals" / "cases").mkdir(parents=True)
    (root / "evals" / "results").mkdir(parents=True)
    (root / "evals" / "GAUGE").write_text("provider/model-v1\n", encoding="utf-8")
    for cid, sk in (("c1", "distill"), ("c2", "verify"), ("c3", "execute-safely"), ("e1", "execute-safely")):
        (root / "evals" / "cases" / f"{cid}.md").write_text(
            f"---\nid: {cid}\nskill: {sk}\nkind: positive\ndiscriminating: yes\n---\nPrompt\n",
            encoding="utf-8",
        )
    for sk in skills:
        (root / "own" / sk).mkdir(parents=True)
        (root / "own" / sk / "SKILL.md").write_text(f"---\nname: {sk}\n---\n# {sk}\nShort body.\n", encoding="utf-8")
    retros = root / "retros"
    retros.mkdir()
    return retros


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _cli(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = sm.main(list(args))
    return rc, out.getvalue(), err.getvalue()


CROSS_SKILL_MISSES = [
    {"kind": "failure_class", "id": "FC-closeout-scatter", "date": "2026-12-05", "skills": ["distill", "verify"],
     "severity": "S1", "summary": "closeout duty split across hosts", "status": "open"},
    {"kind": "obligation_scatter", "id": "OS-handoff", "date": "2026-12-06", "skill": "execute-safely",
     "summary": "handoff obligation restated in two hosts"},
]


class CorpusReviewTests(unittest.TestCase):
    def test_repeated_cross_skill_failures_fire_one_review_while_caps_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            retros = _corpus_fixture(root)
            _write_jsonl(retros / "2026-12-06.jsonl", CROSS_SKILL_MISSES)
            rc, out, _ = _cli("--root", str(root), "--retros", str(retros), "--json")
            self.assertEqual(rc, 0)
            cr = json.loads(out)["corpus_review"]
            self.assertTrue(cr["review_due"])
            self.assertEqual(cr["triggering_skills"], ["distill", "execute-safely", "verify"])
            self.assertEqual(cr["triggering_classes"], ["FC-closeout-scatter", "OS-handoff"])
            self.assertEqual(cr["reviewed_through"], "")
            rc, text, _ = _cli("--root", str(root), "--retros", str(retros))
            self.assertEqual(text.count("CORPUS REVIEW DUE"), 1)

    def test_word_only_churn_does_not_fire(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            retros = _corpus_fixture(root)
            git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                   "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false"]
            subprocess.run(git + ["init", "-q"], check=True)
            for i, sk in enumerate(("distill", "verify", "execute-safely", "distill", "verify")):
                with open(root / "own" / sk / "SKILL.md", "a", encoding="utf-8") as fh:
                    fh.write(f"Reworded line {i}.\n")
                subprocess.run(git + ["add", "-A"], check=True)
                subprocess.run(git + ["commit", "-q", "-m", f"docs({sk}): reword {i}"], check=True)
            data = sm.derive_skill_memory(root, retros_dir=retros, policy_log=None, production_models=[])
            cr = data["corpus_review"]
            self.assertGreaterEqual(cr["skill_wording_commits_since_review"], 5)
            self.assertFalse(cr["review_due"])
            self.assertNotIn("CORPUS REVIEW DUE", sm.render_text(data))

    def test_single_isolated_miss_does_not_fire(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            retros = _corpus_fixture(root)
            _write_jsonl(retros / "2026-12-06.jsonl", [CROSS_SKILL_MISSES[1]])
            data = sm.derive_skill_memory(root, retros_dir=retros, policy_log=None, production_models=[])
            self.assertFalse(data["corpus_review"]["review_due"])
            self.assertEqual(len(data["corpus_review"]["pending_records"]), 1)
            self.assertNotIn("CORPUS REVIEW DUE", sm.render_text(data))

    def test_cross_skill_eval_root_cause_counts_only_installed_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            retros = _corpus_fixture(root)
            _write_jsonl(root / "evals" / "results" / "2026-12-07T000000Z-run.jsonl", [
                {"case": "a", "skill": "distill", "verdict": "FAIL", "root_cause": "rc-shared"},
                {"case": "b", "skill": "verify", "verdict": "FAIL", "root_cause": "rc-shared"},
                {"case": "c", "skill": "retired-x", "verdict": "FAIL", "root_cause": "rc-old"},
                {"case": "d", "skill": "retired-y", "verdict": "FAIL", "root_cause": "rc-old"},
            ])
            cr = sm.derive_skill_memory(root, retros_dir=retros, policy_log=None, production_models=[])["corpus_review"]
            self.assertEqual([r["id"] for r in cr["pending_records"]], ["rc-shared"])
            self.assertFalse(cr["review_due"])
            _write_jsonl(retros / "2026-12-06.jsonl", [CROSS_SKILL_MISSES[1]])
            cr = sm.derive_skill_memory(root, retros_dir=retros, policy_log=None, production_models=[])["corpus_review"]
            self.assertTrue(cr["review_due"])

    def test_record_review_is_gated_on_clean_replay(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            retros = _corpus_fixture(root)
            rev = _init_git(root)
            _write_jsonl(retros / "2026-12-06.jsonl", CROSS_SKILL_MISSES)
            base = ("--root", str(root), "--retros", str(retros))
            rec = base + ("--record-review", "--review-rev", rev, "--review-scope", "distill,verify,execute-safely",
                          "--reviewed-at", "2026-12-07T12:00:00Z")

            def due() -> bool:
                return json.loads(_cli(*base, "--json")[1])["corpus_review"]["review_due"]

            failed = root / "replay-fail.jsonl"
            _write_jsonl(failed, [
                {"case": "x", "skill": "distill", "verdict": "PASS"},
                {"case": "y", "skill": "verify", "verdict": "FAIL"},
            ])
            errored = root / "replay-error.jsonl"
            _write_jsonl(errored, [
                {"case": "x", "skill": "distill", "verdict": "PASS"},
                {"case": "z", "skill": "verify", "verdict": "ERROR"},
            ])
            empty = root / "replay-empty.jsonl"
            _write_jsonl(empty, [{"note": "no completed rows"}])
            unattributed = root / "replay-unattributed.jsonl"
            _write_jsonl(unattributed, [{"case": "unrelated", "verdict": "PASS"}])
            unrelated = root / "replay-unrelated.jsonl"
            _write_jsonl(unrelated, [{"case": "unrelated", "skill": "design", "verdict": "PASS"}])
            missing_host = root / "replay-missing-host.jsonl"
            _write_jsonl(missing_host, [
                {"case": "x", "skill": "distill", "verdict": "PASS"},
                {"case": "y", "skill": "verify", "verdict": "PASS"},
            ])
            zero_skill_pass = root / "replay-zero-skill.jsonl"
            _write_jsonl(zero_skill_pass, [
                {"case": "x", "skill": "distill", "verdict": "PASS", "zero_skill": True},
                {"case": "y", "skill": "verify", "verdict": "PASS", "zero_skill": True},
                {"case": "z", "skill": "execute-safely", "verdict": "PASS", "zero_skill": True},
            ])
            non_str_case = root / "replay-nonstr-case.jsonl"
            _write_jsonl(non_str_case, [
                {"case": {"junk": 1}, "skill": "distill", "verdict": "PASS"},
                {"case": "y", "skill": "verify", "verdict": "PASS"},
                {"case": "z", "skill": "execute-safely", "verdict": "PASS"},
            ])
            for bad in (failed, errored, empty, unattributed, unrelated, missing_host, zero_skill_pass, non_str_case):
                rc, _, err = _cli(*rec, "--replay-jsonl", str(bad))
                self.assertNotEqual(rc, 0, bad.name)
                self.assertIn("Fix:", err)
                self.assertIn("unresolved", err)
                self.assertFalse((retros / sm.CORPUS_LEDGER_NAME).exists())
                self.assertTrue(due())
            rc, _, err = _cli(*rec, "--replay-jsonl", str(root / "missing.jsonl"))
            self.assertNotEqual(rc, 0)
            self.assertTrue(due())

            # Nonexistent git revision is refused even with clean attributed replay rows
            shas = _rev_shas(root, rev)
            passed = root / "replay-pass.jsonl"
            _write_jsonl(passed, [
                _pass_row("c1", "distill", shas),
                _pass_row("c2", "verify", shas),
                _pass_row("c3", "execute-safely", shas),
            ])
            # Missing or stale skill_sha / router_sha is refused even when labels match
            missing_sha = root / "replay-missing-sha.jsonl"
            _write_jsonl(missing_sha, [
                {"case": "c1", "skill": "distill", "verdict": "PASS"},
                {"case": "c2", "skill": "verify", "verdict": "PASS"},
                {"case": "c3", "skill": "execute-safely", "verdict": "PASS"},
            ])
            stale_sha = root / "replay-stale-sha.jsonl"
            _write_jsonl(stale_sha, [
                {"case": "c1", "skill": "distill", "verdict": "PASS", "skill_sha": "000000000000", "router_sha": shas["principles"]},
                _pass_row("c2", "verify", shas),
                _pass_row("c3", "execute-safely", shas),
            ])
            stale_router = root / "replay-stale-router.jsonl"
            _write_jsonl(stale_router, [
                {"case": "c1", "skill": "distill", "verdict": "PASS", "skill_sha": shas["distill"], "router_sha": "ffffffffffff"},
                _pass_row("c2", "verify", shas),
                _pass_row("c3", "execute-safely", shas),
            ])
            for bad_sha in (missing_sha, stale_sha, stale_router):
                rc_s, _, err_s = _cli(*rec, "--replay-jsonl", str(bad_sha))
                self.assertNotEqual(rc_s, 0, bad_sha.name)
                self.assertIn("checked rev", err_s)
                self.assertTrue(due())

            # Nonexistent case ID with matching hashes and uninstalled scope token are both refused
            ghost_case = root / "replay-ghost-case.jsonl"
            _write_jsonl(ghost_case, [
                _pass_row("does-not-exist", "distill", shas),
                _pass_row("c2", "verify", shas),
                _pass_row("c3", "execute-safely", shas),
            ])
            rc_ghost, _, err_ghost = _cli(*rec, "--replay-jsonl", str(ghost_case))
            self.assertNotEqual(rc_ghost, 0)
            self.assertIn("not found in evals/cases", err_ghost)
            rc_scope, _, err_scope = _cli(
                *base, "--record-review", "--review-rev", rev,
                "--review-scope", "distill,verify,execute-safely,explicit-states",
                "--replay-jsonl", str(passed),
            )
            self.assertNotEqual(rc_scope, 0)
            self.assertIn("unknown or uninstalled", err_scope)

            rc_bad_rev, _, err_rev = _cli(
                *base, "--record-review", "--review-rev", "deadbeef9999",
                "--review-scope", "distill,verify,execute-safely", "--replay-jsonl", str(passed),
            )
            self.assertNotEqual(rc_bad_rev, 0)
            self.assertIn("real commit", err_rev)
            self.assertTrue(due())

            rc, _, err = _cli(*rec, "--replay-jsonl", str(passed))
            self.assertEqual(rc, 0, err)
            rows = [json.loads(l) for l in (retros / sm.CORPUS_LEDGER_NAME).read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["kind"], "corpus_review")
            self.assertEqual(rows[0]["reviewed_through"], rev)
            self.assertTrue(rows[0]["reviewed_commit"].startswith(rev))
            self.assertEqual(rows[0]["scope"], "distill,verify,execute-safely")
            self.assertEqual(rows[0]["replay_evidence"][0]["rows"], 3)
            self.assertEqual(rows[0]["replay_evidence"][0]["skills"], ["distill", "execute-safely", "verify"])
            self.assertEqual(rows[0]["resolved_classes"], ["FC-closeout-scatter", "OS-handoff"])
            self.assertFalse(due())
            cr = json.loads(_cli(*base, "--json")[1])["corpus_review"]
            self.assertEqual(cr["reviewed_through"], rev)

            # One new post-review miss stays below the bar; a second cross-skill miss reopens the review.
            _write_jsonl(retros / "2026-12-08.jsonl", [
                {"kind": "strike", "id": "ST-new", "date": "2026-12-08", "skill": "verify"},
            ])
            self.assertFalse(due())
            _write_jsonl(retros / "2026-12-09.jsonl", [
                {"kind": "failure_class", "id": "FC-closeout-scatter", "date": "2026-12-09", "skill": "distill"},
            ])
            cr = json.loads(_cli(*base, "--json")[1])["corpus_review"]
            self.assertTrue(cr["review_due"])
            self.assertEqual(cr["triggering_classes"], ["FC-closeout-scatter", "ST-new"])

    def test_partial_replay_same_day_misses_superseded_evals_and_strict_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            retros = _corpus_fixture(root)
            rev = _init_git(root)
            _write_jsonl(retros / "2026-12-06.jsonl", CROSS_SKILL_MISSES + [
                {"kind": "strike", "date": "2026-12-06", "skill": "verify", "summary": "un-id strike 1"},
                {"kind": "strike", "date": "2026-12-06", "skill": "distill", "summary": "un-id strike 2"},
                {"kind": "strike", "date": "2026-12-06", "summary": "no skill attribution"},
            ])
            cr0 = sm.derive_skill_memory(root, retros_dir=retros, policy_log=None, production_models=[])["corpus_review"]
            # Unattributed strike ignored; two distinct id-less strikes both kept
            self.assertEqual(len(cr0["pending_records"]), 4)

            # Partial replay covering only 'execute-safely' clears only OS-handoff, NOT distill/verify records
            shas = _rev_shas(root, rev)
            base = ("--root", str(root), "--retros", str(retros))
            partial = root / "partial.jsonl"
            _write_jsonl(partial, [_pass_row("e1", "execute-safely", shas)])
            rc, _, err = _cli(*base, "--record-review", "--review-rev", rev,
                              "--review-scope", "execute-safely", "--reviewed-at", "2026-12-06T12:00:01Z",
                              "--replay-jsonl", str(partial))
            self.assertEqual(rc, 0, err)
            cr1 = json.loads(_cli(*base, "--json")[1])["corpus_review"]
            self.assertTrue(cr1["review_due"])
            self.assertNotIn("OS-handoff", cr1["triggering_classes"])
            self.assertIn("FC-closeout-scatter", cr1["triggering_classes"])

            # Strict replay gate rejects lowercase 'pass', unattributed PASS, and malformed verdict-less rows
            lower = root / "lower.jsonl"
            _write_jsonl(lower, [{"case": "x", "skill": "distill", "verdict": "pass"}])
            malformed = root / "malformed.jsonl"
            _write_jsonl(malformed, [{"case": "x", "skill": "distill", "verdict": "PASS"}, {"case": "bad"}])
            no_skill = root / "no-skill.jsonl"
            _write_jsonl(no_skill, [{"case": "x", "verdict": "PASS"}])
            for bad in (lower, malformed, no_skill):
                rc, _, _ = _cli(*base, "--record-review", "--review-rev", rev,
                                "--review-scope", "all", "--replay-jsonl", str(bad))
                self.assertNotEqual(rc, 0, bad.name)

            # Full replay resolves remaining items, then same-day post-review date-only miss still surfaces
            full = root / "full.jsonl"
            _write_jsonl(full, [
                _pass_row("c1", "distill", shas),
                _pass_row("c2", "verify", shas),
            ])
            rc, _, err = _cli(*base, "--record-review", "--review-rev", rev,
                              "--review-scope", "all", "--reviewed-at", "2026-12-06T12:00:01Z",
                              "--replay-jsonl", str(full))
            self.assertEqual(rc, 0, err)
            self.assertFalse(json.loads(_cli(*base, "--json")[1])["corpus_review"]["review_due"])

            # Date-only miss logged AFTER review on the same day + eval failure 7s later at 12:00:08Z
            _write_jsonl(retros / "2026-12-06-late.jsonl", [
                {"kind": "strike", "id": "ST-late", "date": "2026-12-06", "skill": "execute-safely"},
            ])
            _write_jsonl(root / "evals" / "results" / "2026-12-06T120008Z-late.jsonl", [
                {"case": "a", "skill": "distill", "verdict": "FAIL", "root_cause": "rc-late"},
                {"case": "b", "skill": "verify", "verdict": "FAIL", "root_cause": "rc-late"},
            ])
            cr2 = json.loads(_cli(*base, "--json")[1])["corpus_review"]
            self.assertTrue(cr2["review_due"])
            self.assertEqual(cr2["triggering_classes"], ["ST-late", "rc-late"])

            # Superseding eval FAIL with later PASS clears that eval root cause
            _write_jsonl(root / "evals" / "results" / "2026-12-06T120500Z-fixed.jsonl", [
                {"case": "a", "skill": "distill", "verdict": "PASS", "root_cause": "rc-late"},
                {"case": "b", "skill": "verify", "verdict": "PASS", "root_cause": "rc-late"},
            ])
            cr3 = json.loads(_cli(*base, "--json")[1])["corpus_review"]
            self.assertFalse(cr3["review_due"])


if __name__ == "__main__":
    unittest.main()
