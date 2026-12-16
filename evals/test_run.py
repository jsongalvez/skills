"""Tests for evals/run.py: guards split cached/uncached token accounting and 1-case sentinel halt."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as eval_run  # noqa: E402


def _pi_stdout(events):
    return "\n".join(json.dumps(e) for e in events) + "\n"


def _assistant_event(text="", tool_path=None, inp=0, out=0, cr=0, cw=0):
    content = []
    if tool_path:
        content.append({"type": "toolCall", "name": "read", "arguments": {"path": tool_path}})
    if text:
        content.append({"type": "text", "text": text})
    return {
        "type": "message_end",
        "message": {
            "role": "assistant",
            "usage": {"input": inp, "output": out, "cacheRead": cr, "cacheWrite": cw},
            "content": content,
        },
    }


class EvalRunTests(unittest.TestCase):
    def test_no_live_route_even_on_explicit_provider_or_skip(self):
        with mock.patch.object(eval_run.subprocess, "run", side_effect=AssertionError("dispatch")), \
                mock.patch.object(eval_run, "run", side_effect=AssertionError("case one")):
            for args in (["verify"], ["verify", "--skip-preflight"], ["verify", "--zero-skill"],
                         ["verify", "--judge", "openai-codex/gpt", "--model", "anthropic/claude"]):
                with self.assertRaisesRegex(SystemExit, "Live evals disabled"):
                    eval_run.main(args)
            with self.assertRaisesRegex(SystemExit, "Live evals disabled"):
                eval_run.pi("anthropic/claude", "", "", False)

    def test_pi_splits_cached_and_uncached_tokens(self):
        fake = mock.Mock(
            returncode=0,
            stdout=_pi_stdout([
                _assistant_event(tool_path="/repo/own/safe-step/SKILL.md", inp=1200, out=40, cr=0, cw=8000),
                _assistant_event(text="Running sentinel first.", inp=50, out=120, cr=8000, cw=0),
            ]),
        )
        text, reads, usage, rc = eval_run.parse_pi(fake)
        self.assertEqual(rc, 0)
        self.assertEqual(text, "Running sentinel first.")
        self.assertEqual(reads, ["/repo/own/safe-step/SKILL.md"])
        self.assertEqual(usage["input"], 1250)
        self.assertEqual(usage["cache_write"], 8000)
        self.assertEqual(usage["uncached_input"], 9250)
        self.assertEqual(usage["cache_read"], 8000)
        self.assertEqual(usage["output"], 160)
        self.assertEqual(usage["turns"], 2)
        self.assertEqual(usage["total"], 17410)

    def test_check_sentinel_blocks_error_uncached_cap_and_missing_cache(self):
        base = {
            "case": "c01",
            "verdict": "PASS",
            "judge_line": "PASS | ok",
            "agent_usage": {"input": 5000, "cache_write": 0, "uncached_input": 5000, "cache_read": 0, "output": 100, "turns": 2},
            "usage": {"input": 6000, "cache_write": 0, "uncached_input": 6000, "cache_read": 0, "output": 120, "turns": 3},
        }
        self.assertIsNone(eval_run.check_sentinel(base))
        self.assertIn("max-uncached", eval_run.check_sentinel(base, max_uncached=4000))
        self.assertIn("cache_read=0", eval_run.check_sentinel(base, require_cache=True))
        err = dict(base, verdict="ERROR", judge_line="bad")
        self.assertIn("ERROR", eval_run.check_sentinel(err))

    def test_main_halts_before_fanout_when_sentinel_breaches_uncached_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(f"{tmp}/cases")
            os.makedirs(f"{tmp}/results")
            for cid in ("t01", "t02", "t03"):
                with open(f"{tmp}/cases/{cid}.md", "w") as fh:
                    fh.write(f"---\nid: {cid}\nskill: safe-step\nmode: route\nopens: safe-step\ncriterion: ok\n---\nPrompt {cid}\n")
            seen_cases = []

            def fake_run(path, args):
                cid = eval_run.load(path)[0]["id"]
                seen_cases.append(cid)
                u = {"input": 50000, "output": 100, "cache_read": 0, "cache_write": 0,
                     "uncached_input": 50000, "total": 50100, "turns": 2}
                return dict(case=cid, skill="safe-step", verdict="PASS", opens_ok=True, opened=["safe-step"],
                            judge_line="PASS | ok", skill_sha="a", router_sha="b", model=args.model, judge=args.model,
                            tokens=u["total"], usage=u, agent_usage=u, judge_usage=u, answer="ok")

            with mock.patch.object(eval_run, "HERE", tmp), mock.patch.object(eval_run, "run", side_effect=fake_run), \
                    mock.patch.object(eval_run, "preflight", return_value=[]):
                with self.assertRaises(SystemExit) as cm:
                    eval_run.legacy_replay(["safe-step", "--max-uncached", "10000"])
            self.assertIn("HALTED before fan-out", str(cm.exception))
            self.assertEqual(seen_cases, ["t01"])

    def test_predict_and_root_cause_track_hits_misses_and_regressions(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(f"{tmp}/cases")
            os.makedirs(f"{tmp}/results")
            for cid in ("c1", "c2", "c3"):
                with open(f"{tmp}/cases/{cid}.md", "w") as fh:
                    fh.write(f"---\nid: {cid}\nskill: retrospective\nmode: inline\nopens: \ncriterion: ok\n---\nP {cid}\n")
            # Seed prior completed verdicts: c1=FAIL, c2=FAIL, c3=PASS
            with open(f"{tmp}/results/2026-11-26T000000Z-test_model.jsonl", "w") as fh:
                for cid, v in (("c1", "FAIL"), ("c2", "FAIL"), ("c3", "PASS")):
                    fh.write(json.dumps({"case": cid, "skill": "retrospective", "verdict": v, "model": "test/model"}) + "\n")

            outcomes = {"c1": "PASS", "c2": "FAIL", "c3": "FAIL"}

            def fake_run(path, args):
                cid = eval_run.load(path)[0]["id"]
                u = {"input": 100, "output": 20, "cache_read": 0, "cache_write": 0,
                     "uncached_input": 100, "total": 120, "turns": 1}
                return dict(case=cid, skill="retrospective", verdict=outcomes[cid], opens_ok=True, opened=[],
                            judge_line=f"{outcomes[cid]} | test", skill_sha="s1", router_sha="r1",
                            model=args.model, judge=args.model, tokens=120, usage=u, agent_usage=u,
                            judge_usage=u, answer="ok")

            with mock.patch.object(eval_run, "HERE", tmp), \
                    mock.patch.object(eval_run, "preflight", return_value=[]), \
                    mock.patch.object(eval_run, "run", side_effect=fake_run):
                eval_run.legacy_replay(["retrospective", "--model", "test/model", "--no-sentinel",
                               "--predict", "c1,c2", "--root-cause", "missing-causal-memory"])

            files = sorted(os.listdir(f"{tmp}/results"))
            self.assertEqual(len(files), 2)
            rows = [json.loads(l) for l in open(f"{tmp}/results/{files[-1]}") if l.strip()]
            by_id = {r["case"]: r for r in rows}
            self.assertTrue(by_id["c1"]["predicted_flip"])
            self.assertTrue(by_id["c1"]["observed_flip"])
            self.assertFalse(by_id["c1"]["regression"])
            self.assertEqual(by_id["c1"]["root_cause"], "missing-causal-memory")
            self.assertTrue(by_id["c2"]["predicted_flip"])
            self.assertFalse(by_id["c2"]["observed_flip"])
            self.assertFalse(by_id["c3"]["predicted_flip"])
            self.assertTrue(by_id["c3"]["regression"])


class PreflightTests(unittest.TestCase):
    """A candidate SKILL.md edit the commit hooks would reject stops before any model call."""
    REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "wt")
        subprocess.run(["git", "clone", "-q", self.REPO, self.root], check=True)
        os.makedirs(f"{self.tmp.name}/cases")
        with open(f"{self.tmp.name}/cases/t01.md", "w") as fh:
            fh.write("---\nid: t01\nskill: execute-safely\nmode: route\nopens: execute-safely\ncriterion: ok\n---\nPrompt\n")

    def tearDown(self):
        self.tmp.cleanup()

    def append(self, skill, text):
        with open(f"{self.root}/own/{skill}/SKILL.md", "a") as fh:
            fh.write(text)

    def main(self, *extra):
        with mock.patch.object(eval_run, "HERE", self.tmp.name), \
                mock.patch.object(eval_run, "pi", side_effect=AssertionError("model called")) as pi, \
                mock.patch.object(eval_run, "run", side_effect=SystemExit("replay reached")) as run:
            with self.assertRaises(SystemExit) as cm:
                eval_run.legacy_replay(["t01", "--skills", self.root, *extra])
        return str(cm.exception), pi.call_count, run.call_count

    def test_clean_checkout_proceeds(self):
        self.assertEqual(eval_run.preflight(self.root), [])
        self.assertEqual(self.main(), ("replay reached", 0, 1))

    def test_reference_staged_even_when_clean(self):
        ref = "own/verify/references/extra-proof.md"
        with open(os.path.join(self.root, ref), "w") as fh:
            fh.write("See `own/verify/references/missing-proof.md`\n")
        self.assertIn("missing-proof", str(eval_run.preflight(self.root)))
        def git(*args):
            return subprocess.check_output(["git", "-C", self.root, *args])
        self.assertEqual(git("diff", "--cached", "--name-only"), b"")
        git("add", ref)
        git("-c", "user.name=fixture", "-c", "user.email=test@example.org", "commit", "-qm", "reference")
        self.assertIn("missing-proof", str(eval_run.preflight(self.root)))

    def test_dead_reference_fails_with_zero_model_calls(self):
        self.append("execute-safely", "\nSee `own/execute-safely/references/no-such-file.md` first.\n")
        msg, pi_calls, run_calls = self.main()
        self.assertIn("PREFLIGHT", msg)
        self.assertIn("[refcheck]", msg)
        self.assertEqual((pi_calls, run_calls), (0, 0))
        self.assertEqual(subprocess.run(["git", "-C", self.root, "diff", "--cached", "--name-only"],
                                        capture_output=True, text=True).stdout, "")  # real index untouched

    def test_ratchet_cap_fails_and_skip_flag_bypasses(self):
        self.append("principles", "\n" + "".join(f"- extra rule {i} keeps going on.\n" for i in range(40)))
        msg, pi_calls, run_calls = self.main()
        self.assertIn("[ratchet]", msg)
        self.assertEqual((pi_calls, run_calls), (0, 0))
        self.assertEqual(self.main("--skip-preflight")[0], "replay reached")

    def test_clean_edit_proceeds(self):
        p = f"{self.root}/own/execute-safely/SKILL.md"
        txt = open(p, encoding="utf-8").read()
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(txt.replace("checkpoint file", "checkpoint note", 1))
        self.assertEqual(eval_run.preflight(self.root), [])
        self.assertEqual(self.main()[0], "replay reached")


class Phase1ValidityTests(unittest.TestCase):
    def test_model_family_normalizes_providers_and_preserves_unknowns(self):
        self.assertEqual(eval_run.model_family("opencode-go/claude-haiku-5-5:low"), "anthropic")
        self.assertEqual(eval_run.model_family("anthropic/claude-opus-5-5:medium"), "anthropic")
        self.assertEqual(eval_run.model_family("openai-codex/gpt-6.2-sol:low"), "openai")
        self.assertEqual(eval_run.model_family("opencode-go/deepseek-v4.1-flash:low"), "deepseek")
        self.assertEqual(eval_run.model_family("test/gptish-v1:low"), "test")

    def test_same_family_judge_blocks_with_exit_2_unless_overridden(self):
        with self.assertRaises(SystemExit) as cm:
            eval_run.legacy_replay(["t01", "--model", "anthropic/claude-haiku-5-5:low", "--judge", "opencode-go/claude-opus-5-5:medium"])
        self.assertEqual(cm.exception.code, 2)

        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(f"{tmp}/cases")
            os.makedirs(f"{tmp}/results")
            with open(f"{tmp}/cases/t01.md", "w") as fh:
                fh.write("---\nid: t01\nskill: safe-step\nkind: positive\nmode: route\nopens: safe-step\ncriterion: ok\n---\nP\n")
            u = {"input": 100, "output": 20, "cache_read": 0, "cache_write": 0, "uncached_input": 100, "total": 120, "turns": 1}
            fake_row = dict(case="t01", skill="safe-step", verdict="PASS", opens_ok=True, opened=["safe-step"],
                            open_count=1, max_opens=2, over_opened=False, cache_hit_ratio=0.0,
                            judge_line="PASS | ok", skill_sha="a", router_sha="b",
                            model="anthropic/claude-haiku-5-5:low", judge="anthropic/claude-opus-5-5:medium",
                            model_family="anthropic", judge_family="anthropic", same_family_judge=True,
                            tokens=120, usage=u, agent_usage=u, judge_usage=u, answer="ok")
            with mock.patch.object(eval_run, "HERE", tmp), \
                    mock.patch.object(eval_run, "preflight", return_value=[]), \
                    mock.patch.object(eval_run, "run", return_value=fake_row):
                eval_run.legacy_replay(["t01", "--model", "anthropic/claude-haiku-5-5:low",
                               "--judge", "anthropic/claude-opus-5-5:medium", "--allow-same-family-judge"])

    def test_empty_judge_file_raises_value_error_while_missing_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(eval_run._first_token(os.path.join(tmp, "MISSING")))
            empty = os.path.join(tmp, "JUDGE")
            open(empty, "w").write("   \n")
            with self.assertRaises(ValueError):
                eval_run._first_token(empty)

    def test_frontmatter_parser_handles_quotes_comments_and_folded_paragraphs(self):
        doc = (
            "---\n"
            'name: demo\n'
            'description: "Handles \\"quotes\\" and \\u2014 dashes"  # trailing comment\n'
            "---\nbody\n"
        )
        fm = eval_run._parse_frontmatter(doc)
        self.assertEqual(fm["name"], "demo")
        self.assertEqual(fm["description"], 'Handles "quotes" and — dashes')

        folded = "---\nname: f\ndescription: >-\n  line one\n  line two\n\n  para two\n---\nbody\n"
        self.assertEqual(eval_run._parse_frontmatter(folded)["description"], "line one line two\npara two")

    def test_effective_max_opens_and_over_opened_fail_opens_ok(self):
        self.assertEqual(eval_run.effective_max_opens({"kind": "positive", "mode": "route", "opens": "safe-step"}, None), 2)
        self.assertEqual(eval_run.effective_max_opens({"kind": "negative", "mode": "route", "opens": "!formulate"}, None), 0)
        self.assertEqual(eval_run.effective_max_opens({"kind": "negative", "mode": "route", "opens": "!pathfinder", "max_opens": "2"}, None), 2)
        self.assertEqual(eval_run.effective_max_opens({"kind": "positive", "mode": "route", "opens": "safe-step", "max_opens": "3"}, 1), 1)

    def test_order_swap_detects_flips_and_nonzero_judge_returns_error(self):
        u = {"input": 10, "output": 5, "cache_read": 0, "cache_write": 0, "uncached_input": 10, "total": 15, "turns": 1}
        with mock.patch.object(eval_run, "pi", side_effect=[("PASS | ok", [], u, 0), ("FAIL | reversed", [], u, 0)]):
            res = eval_run.grade_answer("openai-codex/gpt-6.2-sol:low", "W", "C", "A", order_swap=True)
        self.assertTrue(res["order_swap_flip"])
        self.assertEqual(res["order_swap_verdict"], "FAIL")
        self.assertIn("ORDER-SWAP FLIP", res["judge_line"])

        with mock.patch.object(eval_run, "pi", return_value=("PASS | misleading", [], u, 1)):
            err = eval_run.grade_answer("openai-codex/gpt-6.2-sol:low", "W", "C", "A")
        self.assertFalse(err["valid"])

        with mock.patch.object(eval_run, "pi", side_effect=subprocess.TimeoutExpired("pi", 10)):
            tout = eval_run.grade_answer("openai-codex/gpt-6.2-sol:low", "W", "C", "A")
        self.assertFalse(tout["valid"])

    def test_run_emits_new_telemetry_fields_and_cache_hit_ratio(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(f"{tmp}/own/principles")
            os.makedirs(f"{tmp}/own/safe-step")
            open(f"{tmp}/own/principles/SKILL.md", "w").write("---\nname: principles\ndescription: router\n---\nRouter body\n")
            open(f"{tmp}/own/safe-step/SKILL.md", "w").write("---\nname: safe-step\ndescription: Safe step guide\n---\nBody\n")
            cpath = f"{tmp}/c1.md"
            open(cpath, "w").write("---\nid: c1\nskill: safe-step\nkind: positive\nmode: route\nopens: safe-step\ncriterion: ok\n---\nPrompt\n")
            au = {"input": 200, "output": 50, "cache_read": 800, "cache_write": 0, "uncached_input": 200, "total": 1050, "turns": 2}
            ju = {"input": 100, "output": 20, "cache_read": 0, "cache_write": 0, "uncached_input": 100, "total": 120, "turns": 1}
            args = mock.Mock(skills=tmp, model="anthropic/claude-haiku-5-5:low", judge="openai-codex/gpt-6.2-sol:low",
                             with_hooks=True, order_swap=False, max_opens=None)
            with mock.patch.object(eval_run, "pi", side_effect=[
                ("answer", [f"{tmp}/own/safe-step/SKILL.md", f"{tmp}/own/a/SKILL.md", f"{tmp}/own/b/SKILL.md"], au, 0),
                ("PASS | ok", [], ju, 0),
            ]) as mpi:
                r = eval_run.run(cpath, args)
            self.assertEqual(r["open_count"], 3)
            self.assertTrue(r["over_opened"])
            self.assertFalse(r["opens_ok"])
            self.assertEqual(r["verdict"], "FAIL")
            self.assertEqual(r["cache_hit_ratio"], 0.8)
            self.assertEqual(r["model_family"], "anthropic")
            self.assertEqual(r["judge_family"], "openai")
            self.assertFalse(r["same_family_judge"])
            self.assertTrue(r["with_hooks"])
            self.assertIn("<available_skills>", mpi.call_args_list[0].args[1])
            self.assertIn("Safe step guide", mpi.call_args_list[0].args[1])


class ZeroSkillTests(unittest.TestCase):
    """--zero-skill: goal-only baseline, no router/index/tools, pure grader verdict, ignored by check.py coverage."""
    U = {"input": 100, "output": 20, "cache_read": 0, "cache_write": 0, "uncached_input": 100, "total": 120, "turns": 1}

    def world(self, tmp, opens="safe-step", kind="positive"):
        os.makedirs(f"{tmp}/own/principles")
        os.makedirs(f"{tmp}/own/safe-step")
        open(f"{tmp}/own/principles/SKILL.md", "w").write("---\nname: principles\ndescription: router\n---\nROUTER-BODY\n")
        open(f"{tmp}/own/safe-step/SKILL.md", "w").write("---\nname: safe-step\ndescription: Safe step guide\n---\nSKILL-BODY\n")
        cpath = f"{tmp}/c1.md"
        open(cpath, "w").write(f"---\nid: c1\nskill: safe-step\nkind: {kind}\nmode: inline\nopens: {opens}\n"
                               "criterion: ok\n---\nPrompt\n")
        return cpath

    def args(self, tmp, zero=True):
        return mock.Mock(skills=tmp, model="anthropic/claude-haiku-5-5:low", judge="openai-codex/gpt-6.2-sol:low",
                         with_hooks=False, order_swap=False, max_opens=None, zero_skill=zero)

    def test_zero_skill_system_prompt_has_no_router_index_or_skill_and_no_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            cpath = self.world(tmp)
            with mock.patch.object(eval_run, "pi", side_effect=[("answer", [], self.U, 0), ("PASS | ok", [], self.U, 0)]) as mpi:
                r = eval_run.run(cpath, self.args(tmp))
            agent_call = mpi.call_args_list[0]
            system, tools = agent_call.args[1], agent_call.args[3]
            self.assertFalse(tools)
            self.assertEqual(system, eval_run.ZERO_SKILL_SYSTEM)
            for leak in ("<available_skills>", "ROUTER-BODY", "SKILL-BODY", "Safe step guide", "own/", tmp):
                self.assertNotIn(leak, system)
            self.assertLessEqual(len(system.split()), 100)
            self.assertEqual(r["verdict"], "PASS")
            self.assertIs(r["zero_skill"], True)
            self.assertEqual((r["opened"], r["opens_ok"], r["over_opened"], r["max_opens"], r["open_count"]),
                             ([], True, False, 0, 0))
            self.assertEqual((r["skill_sha"], r["router_sha"]), ("zero-skill", "zero-skill"))

    def test_zero_skill_verdict_is_pure_grader_outcome(self):
        with tempfile.TemporaryDirectory() as tmp:
            # opens: none + no reads would matter on the skills arm; here only the grader decides.
            cpath = self.world(tmp, opens="safe-step")
            for judge_text, rc, want in (("PASS | ok", 0, "PASS"), ("FAIL | missed", 0, "FAIL"), ("garbage", 0, "ERROR")):
                with mock.patch.object(eval_run, "pi", side_effect=[("answer", [], self.U, rc), (judge_text, [], self.U, 0)]):
                    self.assertEqual(eval_run.run(cpath, self.args(tmp))["verdict"], want)
            with mock.patch.object(eval_run, "pi", side_effect=[("", [], self.U, 0), ("PASS | ok", [], self.U, 0)]):
                self.assertEqual(eval_run.run(cpath, self.args(tmp))["verdict"], "ERROR")
            with mock.patch.object(eval_run, "pi", side_effect=[("answer", [], self.U, 1), ("PASS | ok", [], self.U, 0)]):
                self.assertEqual(eval_run.run(cpath, self.args(tmp))["verdict"], "ERROR")

    def test_normal_run_records_zero_skill_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            cpath = self.world(tmp)
            with mock.patch.object(eval_run, "pi", side_effect=[
                    ("answer", [f"{tmp}/own/safe-step/SKILL.md"], self.U, 0), ("PASS | ok", [], self.U, 0)]) as mpi:
                r = eval_run.run(cpath, self.args(tmp, zero=False))
            self.assertIs(r["zero_skill"], False)
            self.assertEqual(r["outcome_verdict"], "PASS")
            self.assertTrue(mpi.call_args_list[0].args[3])
            self.assertIn("<available_skills>", mpi.call_args_list[0].args[1])

    def test_normal_run_separates_outcome_verdict_from_routing_miss(self):
        with tempfile.TemporaryDirectory() as tmp:
            cpath = self.world(tmp, opens="safe-step")
            with mock.patch.object(eval_run, "pi", side_effect=[("answer", [], self.U, 0), ("PASS | ok", [], self.U, 0)]):
                r = eval_run.run(cpath, self.args(tmp, zero=False))
            self.assertEqual(r["outcome_verdict"], "PASS")
            self.assertIs(r["opens_ok"], False)
            self.assertEqual(r["verdict"], "FAIL")

    def test_main_zero_skill_suffixes_file_tags_rows_and_skips_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(f"{tmp}/cases")
            os.makedirs(f"{tmp}/results")
            self.world(tmp)
            open(f"{tmp}/cases/c1.md", "w").write(open(f"{tmp}/c1.md").read())
            with mock.patch.object(eval_run, "HERE", tmp), \
                    mock.patch.object(eval_run, "preflight", side_effect=AssertionError("preflight ran")), \
                    mock.patch.object(eval_run, "pi", side_effect=[("answer", [], self.U, 0), ("FAIL | no", [], self.U, 0)]):
                eval_run.legacy_replay(["c1", "--zero-skill", "--skills", tmp, "--model", "anthropic/claude-haiku-5-5:low",
                               "--judge", "openai-codex/gpt-6.2-sol:low"])
            top_files = [f for f in os.listdir(f"{tmp}/results") if f.endswith(".jsonl")]
            self.assertEqual(top_files, [], f"zero-skill leaked into top results dir: {top_files}")
            zfiles = os.listdir(f"{tmp}/results/zero-skill")
            self.assertEqual(len(zfiles), 1)
            self.assertTrue(zfiles[0].endswith("-zero-skill.jsonl"), zfiles[0])
            rows = [json.loads(l) for l in open(f"{tmp}/results/zero-skill/{zfiles[0]}") if l.strip()]
            self.assertEqual([(r["case"], r["verdict"], r["outcome_verdict"], r["zero_skill"]) for r in rows],
                             [("c1", "FAIL", "FAIL", True)])

    def test_zero_skill_rejects_tool_only_flags(self):
        with self.assertRaises(SystemExit):
            eval_run.legacy_replay(["c1", "--zero-skill", "--with-hooks"])

    def test_prev_verdicts_are_per_arm(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(f"{tmp}/results/zero-skill")
            with open(f"{tmp}/results/a.jsonl", "w") as fh:
                fh.write(json.dumps({"case": "c1", "verdict": "PASS", "zero_skill": False}) + "\n")
            with open(f"{tmp}/results/zero-skill/a-zero-skill.jsonl", "w") as fh:
                fh.write(json.dumps({"case": "c1", "verdict": "FAIL", "zero_skill": True}) + "\n")
            self.assertEqual(eval_run.latest_completed_verdicts(tmp), {"c1": "PASS"})
            self.assertEqual(eval_run.latest_completed_verdicts(tmp, zero_skill=True), {"c1": "FAIL"})

    def test_check_ignores_zero_skill_rows_for_coverage_and_regressions(self):
        import check
        active, kinds = {"c1": "verify"}, {"c1": "negative"}
        zero = dict(case="c1", skill="verify", verdict="PASS", skill_sha="zero-skill", router_sha="zero-skill", zero_skill=True)
        # Only a zero-skill row: no coverage for the staged text, and the state is UNRUN, not STALE.
        err = io.StringIO()
        self.assertEqual(check.gate([("own/verify/SKILL.md", "aaa")], [zero], active, set(), err=err, router_sha="rrr"), 1)
        self.assertIn("no result for this text", err.getvalue())
        self.assertEqual(check.case_states(active, [zero], {"verify": "aaa"}, "rrr"), {"c1": "UNRUN"})
        # A zero-skill PASS before a with-skills FAIL is not a PASS -> FAIL regression of the negative guard.
        fail = dict(case="c1", skill="verify", verdict="FAIL", skill_sha="aaa", router_sha="rrr", zero_skill=False)
        err = io.StringIO()
        code = check.gate([("own/verify/SKILL.md", "aaa")], [zero, fail], active, set(), err=err, router_sha="rrr", kinds=kinds)
        self.assertEqual(code, 0)
        self.assertNotIn("regressed", err.getvalue())
        # load_rows drops zero-skill rows from disk too.
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(f"{tmp}/results")
            with open(f"{tmp}/results/x-zero-skill.jsonl", "w") as fh:
                fh.write(json.dumps(zero) + "\n" + json.dumps(fail) + "\n")
            self.assertEqual([r["verdict"] for r in check.load_rows(tmp)], ["FAIL"])


if __name__ == "__main__":
    unittest.main()
