import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).parent))
import package_native
import run

SCRIPT = Path(run.HERE) / "package_native.py"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def save(path, rows):
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))


class Offline(unittest.TestCase):
    def test_no_transport(self):
        source = ast.parse(SCRIPT.read_text())
        allowed = {"argparse", "collections", "hashlib", "json", "os", "pathlib", "re",
                   "secrets", "subprocess", "check", "run"}
        for node in ast.walk(source):
            if isinstance(node, ast.Import):
                for item in node.names:
                    self.assertIn(item.name, allowed)
                    self.assertIsNone(item.asname)
            elif isinstance(node, ast.ImportFrom):
                self.assertIn(node.module, {"check", "pathlib"})
            elif isinstance(node, ast.Call):
                name = ast.unparse(node.func)
                self.assertNotIn(name, ("__import__", "exec", "eval", "compile"))
                if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and (
                        node.func.value.id in {"run", "os", "subprocess"}):
                    self.assertIn(name, ("run.bank", "run.sha", "run.tree_files", "run.fingerprint",
                                         "run.model_family", "run.unique_keys", "os.umask", "subprocess.check_output"))
                if name == "subprocess.check_output":
                    self.assertEqual(ast.unparse(node.args[0]),
                                     "['git', '-C', ROOT, 'rev-parse', '--verify', '--end-of-options', ref + '^{commit}']"
                                     if len(node.args[0].elts) > 4 else "['git', '-C', ROOT, 'write-tree']")
                    self.assertEqual([(x.arg, ast.literal_eval(x.value)) for x in node.keywords], [("text", True)])


class Packager(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        src = self.root / "evals"
        (src / "cases").mkdir(parents=True)
        for name in ("package_native.py", "run.py", "check.py", "GAUGE", "JUDGE"):
            shutil.copy(SCRIPT.parent / name, src)
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic tests")
        self.git("config", "user.email", "synthetic@example.invalid")
        self.router = "own/principles/SKILL.md"
        router = self.root / self.router
        router.parent.mkdir(parents=True)
        router.write_text("old")
        self.git("add", ".")
        self.git("commit", "-qm", "control")
        self.base = self.git("rev-parse", "HEAD")
        cases = {}
        self.ids = ["contrast-P1", "contrast-N1"] + [f"legacy{i}" for i in range(9)]
        for cid in self.ids:
            path = src / "cases" / (cid + ".md")
            path.write_text(f"---\nid: {cid}\nskill: verify\nmode: route\ncriterion: must distinguish\n---\nA question\n")
            cases[cid] = digest(path.read_bytes())
        freeze = dict(control_commit=self.base, control_own_sha256=run.fingerprint({self.router: b"old"}),
                      active_cases_sha256=digest(json.dumps(cases, sort_keys=True).encode()),
                      pair_stems_by_primary_wave={"3": ["contrast"]}, pair_suffixes={"-N1": "", "-P1": ""})
        (src / "baseline-7517cca.json").write_text(json.dumps(freeze))
        router.write_text("new")
        self.git("add", ".")
        self.git("commit", "-qm", "bank and distinct treatment")
        self.actor = dict(model="gpt-6", effort="high", token_cap=12, context_cap=24, funding="dots", witness="x")
        self.judge = dict(self.actor, model="claude", funding="duet-free", witness="y")
        self.path("actor").write_text(json.dumps(self.actor))
        self.path("judge").write_text(json.dumps(self.judge))

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        return subprocess.check_output(["git", *args], cwd=self.root, text=True, env=env).strip()

    def path(self, name):
        return self.root / name

    def cli(self, *args, error=None, extra_env=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "EVAL_"))}
        env.update(extra_env or {})
        result = subprocess.run([sys.executable, "evals/package_native.py", *args], text=True,
                                capture_output=True, cwd=self.root, env=env)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            self.assertNotIn("Traceback", result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_git_children_have_no_allowed_transport(self):
        git = shutil.which("git")
        guard = self.path("tripwire")
        guard.mkdir()
        script = guard / "git"
        script.write_text(
            '#!/bin/sh\n'
            'if [ "${GIT_ALLOW_PROTOCOL-unset}" != "" ] || [ "${GIT_NO_LAZY_FETCH-}" != "1" ]; then\n'
            '    echo "Git invoked without the offline guard" >&2; exit 97\n'
            'fi\n'
            'printf "%s\\n" "$*" >> "$GIT_TRIPWIRE_LOG"\n'
            'exec "$GIT_TRIPWIRE_REAL" "$@"\n'
        )
        script.chmod(0o700)
        log = self.path("git-log")
        self.cli("plan", "--manifest", "manifest", "--out", "tasks", "--control", self.base,
                 extra_env=dict(PATH=os.pathsep.join((str(guard), os.environ["PATH"])),
                                GIT_ALLOW_PROTOCOL="https:ssh:file", GIT_NO_LAZY_FETCH="0",
                                GIT_TRIPWIRE_REAL=git, GIT_TRIPWIRE_LOG=str(log)))
        invocations = log.read_text()
        for command in ("rev-parse", "ls-tree", "cat-file"):
            self.assertIn(command, invocations)
        self.assertEqual(len(lines(self.path("tasks"))), len(self.ids))

    def plan(self, mode="baseline", *extra, error=None):
        self.common = ["--manifest", "manifest", "--mode", mode, "--executions", "actor.jsonl",
                       "--actor", "actor", "--sealed", "local.json"]
        candidate = ["--candidate", "HEAD"] if mode == "native" else []
        self.cli("plan", "--manifest", "manifest", "--out", "tasks", "--control", self.base,
                 *candidate, *extra, error=error)
        if error:
            self.assertFalse(self.path("tasks").exists())
            return
        self.rows = []
        for i, task in enumerate(lines(self.path("tasks"))):
            self.assertNotIn("criterion", task)
            record = {k: task[k] for k in ("case", "arm", "replicate", "case_sha256")}
            trace = [dict(id="req", kind="inject", result="ok", path=self.router,
                          sha256=digest(b"old" if task["arm"] == "control" else b"new"))]
            event = dict(execution_attempt=1, status="ok", tokens=4, trace=trace, provider_run_id="private-id",
                         tree_sha256=task["tree_sha256"], response=f"sample {i}")
            record["executions"] = [event]
            self.rows.append(record)
        save(self.path("actor.jsonl"), self.rows)

    def blind(self, error=None, lanes="requests"):
        self.cli("blind", *self.common, "--lanes", lanes, error=error)
        if error:
            return
        self.path("grades").mkdir()
        self.grades = {}
        for lane in self.path("requests").iterdir():
            results = []
            for task in lines(lane):
                self.assertEqual(set(task), {"job_id", "order", "prompt", "criterion", "response", "grading_prompt"})
                self.assertRegex(task["job_id"], r"^[a-f0-9]{16}$")
                first = "Prompt:" if task["order"] == "primary" else "Criterion:"
                self.assertTrue(task["grading_prompt"].startswith(first))
                self.assertNotIn("private-id", json.dumps(task))
                results.append(dict(job_id=task["job_id"], grading_attempt=1, session_id=lane.name,
                                    verdict="PASS", tokens=3, rationale="private-reason"))
            self.grades[lane.name] = results
        self.assertEqual(len(json.loads(self.path("local.json").read_text())),
                         sum(len(rows) for rows in self.grades.values()))

    def merge(self, error=None):
        for name, rows in self.grades.items():
            save(self.path("grades") / name, rows)
        self.cli("merge", *self.common, "--judge", "judge", "--lanes", "grades", "--out", "receipt", error=error)
        if error:
            self.assertFalse(self.path("receipt").exists())
            return
        raw = self.path("receipt").read_text()
        for banned in ("response", "session_id", "rationale", "provider_run_id", "private-reason", "private-id"):
            self.assertNotIn(banned, raw)
        return json.loads(raw)

    def verify(self, error=None, pin=None, *, receipt="receipt"):
        return self.cli("verify-baseline", "--receipt", receipt, "--trusted-sha256",
                        pin or digest(self.path(receipt).read_bytes()), error=error)

    def test_active_plan_rejects_changed_and_missing_cases(self):
        case = self.path("evals/cases/contrast-P1.md")
        case.write_bytes(case.read_bytes() + b"\n")
        self.git("commit", "-qam", "Change a case without changing its ID")
        self.plan(error="baseline drift")
        case.unlink()
        self.git("commit", "-qam", "Drop a case")
        self.plan(error="baseline drift")

    def test_active_plan_rejects_unknown_pair_even_with_matching_digest(self):
        path = self.path(package_native.FREEZE)
        plan = json.loads(path.read_bytes())
        plan["pair_stems_by_primary_wave"]["3"].append("absent")
        path.write_text(json.dumps(plan))
        self.git("commit", "-qam", "Reference a missing pair")
        self.plan(error="missing baseline case")

    def test_historical_receipt_survives_pruning_but_cannot_be_rebound(self):
        # Substitute only the trust anchor in this isolated fixture checkout.
        check_path = self.path("evals/check.py")
        source = check_path.read_text()
        pinned = "e6e7c64a110f191c1da7af3c509a378e9cd121896ca74074923928a389d655b2"
        self.assertEqual(source.count(pinned), 1)
        fixture_pin = digest(self.path(package_native.FREEZE).read_bytes())
        check_path.write_text(source.replace(pinned, fixture_pin))

        self.plan()
        self.blind()
        full = self.merge()
        recorded = full["repo_commit"]
        self.path("evals/cases/legacy0.md").unlink()
        self.git("commit", "-qam", "Prune active bank")
        summary = json.loads(self.verify())
        self.assertEqual(summary["overall"]["assigned"], len(self.ids))

        # Keep an internally consistent roster but falsely assign it to the historic freeze.
        pruned = [r for r in full["records"] if r["case"] != "legacy0"]
        active_digest = digest(package_native.encode({r["case"]: r["case_sha256"] for r in pruned}))
        receipt = self.path("receipt")
        receipt.write_bytes(package_native.encode(dict(full, records=pruned, active_cases_sha256=active_digest)))
        self.verify("baseline header mismatch")
        receipt.write_bytes(package_native.encode(dict(full, repo_commit=self.git("rev-parse", "HEAD"))))
        self.verify("baseline drift")
        self.assertNotEqual(recorded, self.git("rev-parse", "HEAD"))
        self.cli("plan", "--manifest", "new-manifest", "--out", "new-tasks", "--control", self.base,
                 error="baseline drift")
        self.assertFalse(self.path("new-tasks").exists())

    def test_baseline_receipt_after_commit_and_provenance_tamper(self):
        self.plan()
        self.blind()
        data = self.merge()
        self.assertEqual(data["repo_commit"], self.git("rev-parse", "HEAD"))
        name = "evals/baseline-7517cca-receipt.json"
        receipt = self.path(name)
        original = self.path("receipt").read_bytes()
        pin = digest(original)
        receipt.write_bytes(original)
        self.git("add", name)
        self.git("commit", "-qm", "Record baseline")
        self.assertNotEqual(data["repo_commit"], self.git("rev-parse", "HEAD"))
        summary = json.loads(self.verify(pin=pin, receipt=name))
        self.assertEqual(summary["overall"]["assigned"], len(self.ids))
        for recorded in (self.base, "HEAD", data["repo_commit"][:12]):
            with self.subTest(recorded=recorded):
                receipt.write_text(json.dumps(dict(data, repo_commit=recorded)))
                self.verify("baseline repo_commit mismatch", receipt=name)

        receipt.write_bytes(original)
        freeze = self.path("evals/baseline-7517cca.json")
        freeze.write_bytes(freeze.read_bytes() + b"\n")
        self.git("add", str(freeze))
        self.git("commit", "-qm", "Alter current freeze bytes")
        self.verify("baseline header mismatch", pin=pin, receipt=name)

    def test_full_baseline_pin_summary_attempts_and_tamper(self):
        self.plan()
        first = self.rows[0]["executions"]
        first.insert(0, dict(first[0], status="error", tokens=0, response=None))
        first[1]["execution_attempt"] = 2
        save(self.path("actor.jsonl"), self.rows)
        self.blind()
        self.assertEqual(len(self.grades), 2)
        jobs = json.loads(self.path("local.json").read_text())
        for grade in self.grades["lane-reversed.jsonl"]:
            if jobs[grade["job_id"]]["case"] == "contrast-P1":
                grade["verdict"] = "FAIL"
        data = self.merge()
        self.assertEqual(data["records"][0]["executions"][0]["grades"], [])
        self.assertEqual(data["schema"], "native-control-baseline-v1")
        self.verify("trusted digest mismatch", "a" * 64)
        summary = json.loads(self.verify())
        self.assertEqual((summary["3"]["assigned"], summary["legacy"]["assigned"]), (2, 9))
        total = summary["overall"]
        self.assertEqual((total["actor_tokens"], total["judge_tokens"], total["ERROR"]), (44, 66, 1))
        self.assertEqual((total["PASS"], total["order_flip"]), (9, 1))
        data["records"].pop()
        self.path("receipt").write_text(json.dumps(data))
        self.verify("missing assignments")

    def go_actor(self):
        self.actor.update(funding="opencode-go", model="deepseek-v4.1-flash")
        self.path("actor").write_text(json.dumps(self.actor))

    def test_go_blind_model_and_family(self):
        self.plan("baseline", "--judge-model", "deepseek-chat")
        self.go_actor()
        for model, error in (("deepseek-chat", "unsupported opencode-go model"),
                             ("opencode-go/deepseek-v4.1-flash", "unknown model family")):
            self.path("actor").write_text(json.dumps(dict(self.actor, model=model)))
            self.blind(error)
        self.path("actor").write_text(json.dumps(self.actor))
        self.blind("same family")

    def check_go_merge(self, mode):
        self.plan(mode)
        self.go_actor()
        self.blind()
        self.judge.update(model="claude-opus-5-5", token_cap=32768, context_cap=65536)
        self.path("judge").write_text(json.dumps(self.judge))
        for rows in self.grades.values():
            for grade in rows:
                grade["tokens"] = 16384
        prefix = "lane-A-" if mode == "native" else "lane-"
        first = self.grades[prefix + "primary.jsonl"][0]
        for field, bad, error in (("tokens", 16385, "judge cap"), ("grading_attempt", 2, "one grade"),
                                  ("session_id", prefix + "reversed.jsonl", "shared session")):
            original, first[field] = first[field], bad
            self.merge(error)
            first[field] = original
        data = self.merge()
        self.assertEqual((data["actor"], data["judge"]), (self.actor, self.judge))
        self.assertEqual(data["records"][0]["executions"][0]["grades"][0]["tokens"], 32768)
        return data

    def test_native_go_merge(self):
        self.check_go_merge("native")

    def test_baseline_go_merge_and_summarize(self):
        data = self.check_go_merge("baseline")
        freeze = json.loads(self.path("evals/baseline-7517cca.json").read_bytes())
        cases = {cid: (dict(mode="route", skill="verify"), digest(self.path(f"evals/cases/{cid}.md").read_bytes()))
                 for cid in self.ids}
        trees = {"control": {self.router: b"old"}}
        stats = package_native.summarize(data, cases, trees, freeze)
        self.assertEqual(stats["overall"]["judge_tokens"], 32768 * len(self.ids))
        data["actor"], data["judge"] = data["judge"], data["actor"]
        with self.assertRaisesRegex(ValueError, "unknown funding"):
            package_native.summarize(data, cases, trees, freeze)

    def check_judge_funding(self, mode):
        self.plan(mode)
        self.blind()
        go = dict(self.judge, funding="opencode-go", model="deepseek-v4.1-flash")
        self.path("judge").write_text(json.dumps(go))
        self.merge("unknown funding")
        self.path("judge").write_text(json.dumps(self.judge))
        data = self.merge()
        self.assertEqual((data["actor"], data["judge"]), (self.actor, self.judge))

    def test_native_judge_funding(self):
        self.check_judge_funding("native")

    def test_baseline_judge_funding(self):
        self.check_judge_funding("baseline")

    def test_native_arms_and_replicates(self):
        self.plan("native", "--replicates", "2")
        self.blind()
        self.assertEqual(len(self.grades), 4)
        self.assertEqual([len(x) for x in self.grades.values()], [22] * 4)
        data = self.merge()
        self.assertEqual(data["schema"], "native-criterion-v1")
        self.assertEqual(len(data["records"]), 44)
        self.assertEqual(data["records"][0]["executions"][0]["grades"][0]["tokens"], 6)

    def test_plan_subset_family_staged_and_full_bank_requirement(self):
        self.plan("baseline", "--actor-model", "gpt-6", "--judge-model", "o4", error="same family")
        self.plan("baseline", "--judge-model", "unknown", error="unknown model")
        self.plan("baseline", "--candidate", self.base, error="identical treatments")
        self.plan("baseline", "--cases", *self.ids[:10])
        self.assertEqual(len(self.rows), 10)
        self.blind()
        self.merge()
        self.verify("missing assignments")

    def test_staged_snapshot_not_disk(self):
        self.path(self.router).write_text("index")
        self.git("add", self.router)
        self.path(self.router).write_text("disk")
        self.plan("baseline", "--staged")
        info = json.loads(self.path("manifest").read_text())
        self.assertEqual(info["trees"]["candidate"], run.fingerprint({self.router: b"index"}))

    def test_stage_completeness_binding_and_separation(self):
        self.plan()
        self.blind("sealed map inside lanes", ".")
        target = self.path("actor.jsonl")
        save(target, self.rows[:-1])
        self.blind("missing assignments")
        save(target, self.rows + self.rows[:1])
        self.blind("duplicate")
        row = self.rows[0]
        for obj, field, bad, expected in ((row, "case_sha256", "x", "case mismatch"),
                                         (row["executions"][0], "tree_sha256", "x", "tree mismatch"),
                                         (row["executions"][0]["trace"][0], "result", "blocked", "failed read")):
            before, obj[field] = obj[field], bad
            save(target, self.rows)
            self.blind(expected)
            obj[field] = before
        save(target, self.rows)
        self.blind()
        self.rows[0]["executions"][0]["response"] = "different answer"
        save(target, self.rows)
        self.merge("sealed map mismatch")

    def test_grading_conservation(self):
        self.plan()
        self.blind()
        rows = self.grades["lane-primary.jsonl"]
        for field, bad, expected in (("session_id", "lane-reversed.jsonl", "shared session"),
                                     ("tokens", 0, "invalid count"), ("tokens", 10, "judge cap"),
                                     ("grading_attempt", 2, "one grade"), ("verdict", "bad", "invalid grade"),
                                     ("job_id", "unknown", "unknown")):
            before, rows[0][field] = rows[0][field], bad
            self.merge(expected)
            rows[0][field] = before
        rows.append(rows[0])
        self.merge("duplicate")
        rows.pop()
        rows.pop()
        self.merge("missing grade")


if __name__ == "__main__":
    unittest.main()
