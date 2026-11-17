#!/usr/bin/env python3
"""Self-tests for the blind-spots census. $0, stdlib only, no network.

    python3 selftest.py                 # fixtures + seed + answer key + cost
    python3 selftest.py --fixtures      # the four-disposition fixture only
    python3 selftest.py --seed PATH     # 20/20 on stalled-seed.md
    python3 selftest.py --key PATH      # loose-ends/census.md answer key, --at replay
    python3 selftest.py --cost          # a frozen fixture's cold census <= 3 s (live printed)
    python3 selftest.py --path-identity # stage 1c: a citation names the file's real path
    python3 selftest.py --replay-paths   # stage 1d: --at judges repo paths by git history
    python3 selftest.py --replay-plan-docs # stage 1e: a plan doc after T is not a plan doc at T
    python3 selftest.py --replay-workdir  # stage 1e: step and pathfinder.md read as of T
    python3 selftest.py --replay-sources  # stage 1e: checks and pages read as of T
    python3 selftest.py --replay-inputs   # stage 1f: records/queue at T, and the guard that
                                          # no loader reads a tracked input from the worktree
    python3 selftest.py --replay-records PATH  # stage 1f: M1 on a real record store (its
                                          # history sets T; bare flag: the project's records)
    python3 selftest.py --run-liveness   # an open tool call's declared timeout bounds silence
    python3 selftest.py --project litmt # use ~/.pi/agent/blind-spots.json for seed/key/cost

Exit 0 only when every requested test passes. A miss prints the item, the predicate and
the closest lines; it is never repaired by editing the fixture.
"""
# > case: kit/cases/B-08.md
from __future__ import annotations

import argparse
import json
import os
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CENSUS = os.path.join(HERE, "census.py")
FIXTURES = os.path.join(HERE, "fixtures")
# The seed corpus and the answer key are the caller's files: a path baked in here would be
# a machine fact that is false on the next machine (kit/check_paths.py, C5). Pass --seed
# PATH / --key PATH, or set these two variables; with neither, the test says it was skipped.
SEED = os.environ.get("BLIND_SPOTS_SEED", "")
KEY = os.environ.get("BLIND_SPOTS_KEY", "")

sys.path.insert(0, HERE)
import census  # noqa: E402


def run_census(config, project="", at="", manifests="", extra=()):
    cmd = [sys.executable, CENSUS, "--json", "--stats", "--no-write"]
    if manifests:
        cmd += ["--manifests", manifests]
    else:
        cmd += ["--config", config, "--project", project]
    if at:
        cmd += ["--at", at]
    cmd += list(extra)
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    started = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True)
    elapsed = time.time() - started
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = ((after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime))
    run_census.last_cpu = cpu
    if proc.returncode != 0:
        raise SystemExit(f"census failed ({proc.returncode}): {proc.stderr.strip()}")
    lines = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    lines = [line for line in lines if not (isinstance(line, dict) and line.get("meta"))]
    stats = {}
    if lines and isinstance(lines[-1], dict) and lines[-1].get("stats"):
        stats = lines.pop()
    run_census.last_stats = stats
    return lines, elapsed


# --------------------------------------------------------------------------- fixtures

def test_fixtures():
    """Three runs and a hold: LANDED, OPEN-FOLLOWUP, HELD, UNKNOWN."""
    root = tempfile.mkdtemp(prefix="blind-spots-fixture-")
    failures = []
    try:
        repo = os.path.join(root, "repo")
        os.makedirs(repo)
        for cmd in (["git", "init", "-q"], ["git", "config", "user.email", "t@example.com"],
                    ["git", "config", "user.name", "test"]):
            subprocess.run(cmd, cwd=repo, check=True, capture_output=True)
        with open(os.path.join(repo, "seed.txt"), "w") as fh:
            fh.write("seed\n")
        subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "seed"], cwd=repo, check=True,
                       capture_output=True)
        with open(os.path.join(repo, "out.md"), "w") as fh:
            fh.write("output\n")
        subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "out"], cwd=repo, check=True,
                       capture_output=True)
        landed = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True,
                                capture_output=True, text=True).stdout.strip()[:7]
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc)
        started = (now - datetime.timedelta(seconds=600)).strftime("%Y-%m-%dT%H:%M:%SZ")
        ended = (now - datetime.timedelta(seconds=60)).strftime("%Y-%m-%dT%H:%M:%SZ")
        manifests = os.path.join(root, "manifests")
        os.makedirs(manifests)
        shutil.copy(os.path.join(FIXTURES, "manifests", "unreadable.json"),
                    os.path.join(manifests, "unreadable.optchat.json"))
        for name in ("landed.json", "open.json"):
            with open(os.path.join(FIXTURES, "manifests", name), encoding="utf-8") as fh:
                text = fh.read()
            text = text.replace("__REPO__", repo).replace("__SHA__", landed).replace("__STARTED__", started).replace("__ENDED__", ended)
            with open(os.path.join(manifests, name.replace(".json", ".optchat.json")), "w",
                      encoding="utf-8") as fh:
                fh.write(text)
        shutil.copy(os.path.join(FIXTURES, "queue.md"), root)
        shutil.copytree(os.path.join(FIXTURES, "records"), os.path.join(root, "records"))
        with open(os.path.join(FIXTURES, "config.json"), encoding="utf-8") as fh:
            config = fh.read().replace("{root}", root)
        config_path = os.path.join(root, "config.json")
        with open(config_path, "w", encoding="utf-8") as fh:
            fh.write(config)
        lines, _ = run_census(config_path, "fixture")
        by_id = {line["id"]: line for line in lines}
        checks = [
            ("aaaa1111", "LANDED"),
            ("bbbb2222", "OPEN-FOLLOWUP"),
            ("unreadable:0", "UNKNOWN"),
        ]
        for token in ("1234567", "abcdefa", "0a9757a"):
            if token not in census.COMMIT.findall(f"landed as {token}."):
                failures.append(f"commit token {token} not recognised (every hex SHA shape must be)")
        for run_id, want in checks:
            got = by_id.get(run_id, {}).get("disposition")
            if got != want:
                failures.append(f"fixture run {run_id}: want {want}, got {got}")
        holds = [line for line in lines if line["kind"] == "hold"]
        if not any(line["disposition"] == "HELD" for line in holds):
            failures.append("fixture hold: no HELD line from the future-dated release")
        unknown = by_id.get("unreadable:0", {})
        if unknown and not unknown.get("evidence"):
            failures.append("fixture UNKNOWN printed without a reason")
        for line in lines:
            if line["disposition"] not in census.DISPOSITIONS:
                failures.append(f"{line['id']}: disposition {line['disposition']} outside the set")
        print(f"fixtures: {len(checks) + 1} assertions, "
              f"{'PASS' if not failures else 'FAIL'} ({len(lines)} lines)")
        for line in holds:
            print(f"  hold {line['id']}: {line['disposition']} — {line['label'][:70]}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


# --------------------------------------------------------------------------- index role

def test_index_role():
    """Acceptance 5: a register that lists ids of open runs must not change any disposition.

    Three finished runs write three files; one consumer document names r1's output. Then a
    census-style register is written listing every id and every output name with a
    disposition word. If naming is treated as use, r2/r3 flip to CONSUMED -- they must not.
    """
    import argparse
    import datetime
    root = tempfile.mkdtemp(prefix="blind-spots-index-")
    failures = []
    try:
        work = os.path.join(root, "work")
        manifests = os.path.join(root, "manifests")
        os.makedirs(work)
        os.makedirs(manifests)
        now = datetime.datetime.now(datetime.timezone.utc)
        utc = "%Y-%m-%dT%H:%M:%SZ"
        runs = [("aaaa0001", 900), ("aaaa0002", 600), ("aaaa0003", 300)]
        for run_id, age in runs:
            started = (now - datetime.timedelta(seconds=age + 120)).strftime(utc)
            ended = (now - datetime.timedelta(seconds=age)).strftime(utc)
            out = os.path.join(work, f"{run_id}-out.md")
            with open(out, "w", encoding="utf-8") as fh:
                fh.write("output\n")
            stamp = (now - datetime.timedelta(seconds=age - 10)).timestamp()
            os.utime(out, (stamp, stamp))
            with open(os.path.join(manifests, f"{run_id}.optchat.json"), "w",
                      encoding="utf-8") as fh:
                json.dump({"id": run_id, "title": f"scout {run_id}", "task": "probe",
                           "cwd": work, "started": started, "ended": ended,
                           "state": "completed",
                           "report": f"Wrote `{run_id}-out.md`."}, fh)
        consumer = os.path.join(work, "consumer.md")
        with open(consumer, "w", encoding="utf-8") as fh:
            fh.write("# design\n\nBuilt on `aaaa0001-out.md`.\n")
        config = {"projects": [{"name": "idx", "manifests": manifests,
                                "corpus": [os.path.join(work, "**", "*.md")],
                                "window_hours": 24}]}
        config_path = os.path.join(root, "config.json")
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(config, fh)
        before = {l["id"]: l["disposition"] for l in run_census(config_path, "idx")[0]
                  if l["kind"] == "run"}
        register = os.path.join(work, "register.md")
        with open(register, "w", encoding="utf-8") as fh:
            fh.write("# every run, with status\n\n| id | output | disposition |\n|---|---|---|\n")
            for run_id, _age in runs:
                fh.write(f"| {run_id} | {run_id}-out.md | LANDED |\n")
        after = {l["id"]: l["disposition"] for l in run_census(config_path, "idx")[0]
                 if l["kind"] == "run"}
        args = argparse.Namespace(config=config_path, project="idx", manifests="", at="",
                                  since="", window_hours=None, root="~")
        ctx = census.build_context(args)
        role = ctx["scan"]["role"].get(register)
        if role != "index":
            failures.append(f"register.md role {role!r}, want 'index'")
        if ctx["scan"]["role"].get(consumer) != "consumer":
            failures.append("consumer.md not a consumer")
        if before != after:
            changed = {k: (before.get(k), after.get(k)) for k in before if before.get(k) != after.get(k)}
            failures.append(f"the register changed dispositions: {changed}")
        if before.get("aaaa0001") != "CONSUMED":
            failures.append(f"consumer doc did not consume aaaa0001: {before.get('aaaa0001')}")
        print(f"index role: register={role}; dispositions unchanged={before == after} "
              f"{before}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


# --------------------------------------------------------------------------- path identity

def test_path_identity():
    """Stage 1c: a citation is use only when it names the file's real path.

    Five finished runs, each in its own directory, plus one later run per directory:
      aaaa1001  A1/out.md          -- dir B's brief says `out.md`; B has its own out.md
      aaaa1002  A2/findings.jsonl  -- dir B's brief says `findings.jsonl`; B writes one
      aaaa1003  A3/out.md          -- dir C's consumer.md says `../A3/out.md`
      aaaa1004  B/out.md, findings.jsonl -- the later run that names those two names
      aaaa1006  D/out.md           -- D/BRIEF.md, written after 1006 ended, briefs 1007
                                      ("write only `out.md`"), which then writes D/out.md
    A bare name that resolves to the later run's own file, or a brief naming the file its own
    run writes, must not consume an earlier run; a relative path that resolves to it must.
    The answer key is written here, not read from the script's behaviour.
    """
    import datetime
    root = tempfile.mkdtemp(prefix="blind-spots-identity-")
    failures = []
    try:
        work = os.path.join(root, "work")
        manifests = os.path.join(root, "manifests")
        os.makedirs(manifests)
        now = datetime.datetime.now(datetime.timezone.utc)
        utc = "%Y-%m-%dT%H:%M:%SZ"

        def add_run(run_id, sub, ended_age, report, task="probe", files=()):
            directory = os.path.join(work, sub)
            os.makedirs(directory, exist_ok=True)
            for name in files:
                path = os.path.join(directory, name)
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write("output\n")
                stamp = (now - datetime.timedelta(seconds=ended_age - 10)).timestamp()
                os.utime(path, (stamp, stamp))
            started = (now - datetime.timedelta(seconds=ended_age + 120)).strftime(utc)
            ended = (now - datetime.timedelta(seconds=ended_age)).strftime(utc)
            with open(os.path.join(manifests, f"{run_id}.optchat.json"), "w",
                      encoding="utf-8") as fh:
                json.dump({"id": run_id, "title": f"scout {run_id}", "task": task,
                           "cwd": directory, "started": started, "ended": ended,
                           "state": "completed", "report": report}, fh)

        def write_doc(sub, name, text, age):
            os.makedirs(os.path.join(work, sub), exist_ok=True)
            path = os.path.join(work, sub, name)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            stamp = (now - datetime.timedelta(seconds=age)).timestamp()
            os.utime(path, (stamp, stamp))

        add_run("aaaa1001", "A1", 900, "Wrote `out.md`.", files=("out.md",))
        add_run("aaaa1002", "A2", 900, "Wrote `findings.jsonl`.", files=("findings.jsonl",))
        add_run("aaaa1003", "A3", 900, "Wrote `out.md`.", files=("out.md",))
        add_run("aaaa1004", "B", 200,
                "Wrote `out.md` and `findings.jsonl` in this folder.",
                task="Write only `out.md` and `findings.jsonl` in this folder; follow BRIEF.md.",
                files=("out.md", "findings.jsonl"))
        write_doc("B", "BRIEF.md", "# brief\n\nWrite only `out.md` and `findings.jsonl` here.\n",
                  320)
        write_doc("C", "consumer.md", "# design\n\nBuilt on `../A3/out.md`.\n", 100)
        add_run("aaaa1006", "D", 900, "Wrote `out.md`.", files=("out.md",))
        write_doc("D", "BRIEF.md", "# brief\n\nWrite only `out.md` in this folder.\n", 700)
        add_run("aaaa1007", "D", 500, "Wrote `out.md`.",
                task="Write only `out.md` in this folder; follow BRIEF.md.", files=("out.md",))
        config = {"projects": [{"name": "idtest", "manifests": manifests,
                                "corpus": [os.path.join(work, "**", "*.md")],
                                "window_hours": 24}]}
        config_path = os.path.join(root, "config.json")
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(config, fh)
        lines, _ = run_census(config_path, "idtest")
        by_id = {line["id"]: line for line in lines if line["kind"] == "run"}
        checks = [
            # a bare `out.md` in dir B is B's own file, not A1's output of the same name
            ("aaaa1001", "OPEN-FOLLOWUP"),
            # the defect the lead found: a distinctive name written twice is ambiguous
            ("aaaa1002", "OPEN-FOLLOWUP"),
            # the positive control: a relative path that resolves to the output is use
            ("aaaa1003", "CONSUMED"),
            # B is the last run in its dir; nothing cites its own outputs
            ("aaaa1004", "OPEN-FOLLOWUP"),
            # the brief names the file its own run (1007) writes, not 1006's out.md
            ("aaaa1006", "OPEN-FOLLOWUP"),
            ("aaaa1007", "OPEN-FOLLOWUP"),
        ]
        for run_id, want in checks:
            got = by_id.get(run_id, {}).get("disposition")
            if got != want:
                why = (by_id.get(run_id, {}).get("evidence") or [{}])[-1].get("why", "no line")
                failures.append(f"path identity {run_id}: want {want}, got {got} -- {why}")
        print(f"path identity: {len(checks)} assertions, "
              f"{'PASS' if not failures else 'FAIL'} ({len(lines)} lines)")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


# --------------------------------------------------------------------------- replay paths

def test_replay_paths():
    """Stage 1d: a replay must not count a repo file that was committed after the instant.

    One temp git repo, one untracked file of each age, one plan doc naming all four:
        docs/before.md           committed at T-30 min
        docs/after-commit.md     committed at T+15 min  (exists now, not at T)
        docs/old-untracked.md    untracked, mtime T-30 min
        docs/after-untracked.md  untracked, mtime T+10 min (exists now, not at T)
    At T the census must report exactly the two later files as absent; at now none. The
    answer key is written here, not read from the script's behaviour.
    """
    import datetime
    root = tempfile.mkdtemp(prefix="blind-spots-replay-")
    failures = []
    try:
        repo = os.path.join(root, "repo")
        work = os.path.join(root, "work")
        manifests = os.path.join(root, "manifests")
        os.makedirs(repo)
        os.makedirs(work)
        os.makedirs(manifests)
        for cmd in (["git", "init", "-q"], ["git", "config", "user.email", "t@example.com"],
                    ["git", "config", "user.name", "test"]):
            subprocess.run(cmd, cwd=repo, check=True, capture_output=True)
        now = datetime.datetime.now(datetime.timezone.utc)
        at = now - datetime.timedelta(hours=1)
        utc = "%Y-%m-%dT%H:%M:%SZ"

        def commit(rel, when):
            path = os.path.join(repo, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("x\n")
            stamp = when.strftime(utc)
            env = dict(os.environ, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
            subprocess.run(["git", "add", rel], cwd=repo, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-qm", rel], cwd=repo, check=True,
                           capture_output=True, env=env)

        def untracked(rel, when):
            path = os.path.join(repo, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write("x\n")
            stamp = when.timestamp()
            os.utime(path, (stamp, stamp))

        commit("docs/before.md", at - datetime.timedelta(minutes=30))
        commit("docs/after-commit.md", at + datetime.timedelta(minutes=15))
        untracked("docs/old-untracked.md", at - datetime.timedelta(minutes=30))
        untracked("docs/after-untracked.md", at + datetime.timedelta(minutes=10))
        # the plan doc itself must have existed at T: a doc written after T is not read then
        # (stage 1e), so its mtime is fixed 20 min before the instant instead of "now".
        _write(work, "design.md",
               "# design\n\nWrites `docs/before.md`, `docs/after-commit.md`, "
               "`docs/old-untracked.md` and `docs/after-untracked.md`.\n",
               at - datetime.timedelta(minutes=20))
        with open(os.path.join(manifests, "quiet.optchat.json"), "w", encoding="utf-8") as fh:
            json.dump({"id": "cccc0001", "title": "fixture run", "task": "probe",
                       "cwd": work, "state": "completed",
                       "started": (now - datetime.timedelta(minutes=5)).strftime(utc),
                       "ended": (now - datetime.timedelta(minutes=4)).strftime(utc),
                       "report": "Nothing written."}, fh)
        config = {"projects": [{"name": "replay", "manifests": manifests,
                                "repos": [repo], "workdirs": [os.path.join(work, "*")],
                                "scan_dirs": [work],
                                "index_roots": [repo, work], "window_hours": 72}]}
        config_path = os.path.join(root, "config.json")
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(config, fh)

        def path_line(at_arg):
            lines, _ = run_census(config_path, "replay", at=at_arg)
            return next((line for line in lines
                         if line["kind"] == "path" and line["id"] == "path:docs"), None)

        at_line = path_line(at.strftime(utc))
        if at_line is None:
            failures.append("replay: no path:docs line at T (the two later files must be absent)")
        else:
            why = " ".join(str(e.get("why")) for e in at_line.get("evidence") or [])
            for name in ("docs/after-commit.md", "docs/after-untracked.md"):
                if name not in why:
                    failures.append(f"replay: {name} not reported absent at T -- {why[:160]}")
            for name in ("docs/before.md", "docs/old-untracked.md"):
                if name in why:
                    failures.append(f"replay: {name} existed at T but is reported absent")
        # and the other direction: a file committed before T and deleted since still existed
        os.remove(os.path.join(repo, "docs/before.md"))
        now_line = path_line("")
        if now_line is None:
            failures.append("replay: deleted-now file not reported absent at now")
        else:
            why = " ".join(str(e.get("why")) for e in now_line.get("evidence") or [])
            if "docs/before.md" not in why:
                failures.append(f"replay: gone file not named at now -- {why[:160]}")
            for name in ("docs/after-commit.md", "docs/after-untracked.md",
                         "docs/old-untracked.md"):
                if name in why:
                    failures.append(f"replay: {name} exists now but is reported absent")
        print(f"replay paths: 3 assertions, {'PASS' if not failures else 'FAIL'}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


# --------------------------------------------------------- replay: inputs at T (stage 1e)

def _git_init(root):
    os.makedirs(root, exist_ok=True)
    for cmd in (["git", "init", "-q"], ["git", "config", "user.email", "t@example.com"],
                ["git", "config", "user.name", "test"]):
        subprocess.run(cmd, cwd=root, check=True, capture_output=True)


def _commit(root, rel, text, when, utc="%Y-%m-%dT%H:%M:%SZ", message=""):
    """Write `rel` and commit it with a fixed author/committer date."""
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    stamp = when.strftime(utc)
    env = dict(os.environ, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp,
               TZ="UTC")
    subprocess.run(["git", "add", rel], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", message or rel], cwd=root, check=True,
                   capture_output=True, env=env)


def _write(root, rel, text, when):
    """Write an untracked file whose mtime is exactly `when`."""
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    stamp = when.timestamp()
    os.utime(path, (stamp, stamp))


def _manifest(manifests, run_id, cwd, started, ended, utc="%Y-%m-%dT%H:%M:%SZ"):
    os.makedirs(manifests, exist_ok=True)
    with open(os.path.join(manifests, f"{run_id}.optchat.json"), "w", encoding="utf-8") as fh:
        json.dump({"id": run_id, "title": "fixture run", "task": "probe", "cwd": cwd,
                   "state": "completed", "started": started.strftime(utc),
                   "ended": ended.strftime(utc), "report": "Nothing written."}, fh)


def _render(config_path, project, at=""):
    """The rendered census.md for a replay: what a reader is actually shown."""
    cmd = [sys.executable, CENSUS, "--config", config_path, "--project", project, "--no-write"]
    if at:
        cmd += ["--at", at]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"census failed ({proc.returncode}): {proc.stderr.strip()}")
    return proc.stdout


def test_replay_plan_docs():
    """Stage 1e: a plan doc written after T is not a plan doc at T.

    One workdir, three plan docs, one absent directory each:
        pathfinder.md  written T-10 min  -> `nowhere/absent.md`  (read at T and now)
        design.md      written T-5 days  -> `old/absent.md`      (read at T; outside the
                                                                  72 h window, so not at now)
        BRIEF.md       written T+30 min  -> `later/absent.md`    (must not be read at T)
    The answer key is written here, not taken from the script's behaviour. Fails on 1d,
    which sorted the present files and read BRIEF.md at T.
    """
    import datetime
    root = tempfile.mkdtemp(prefix="blind-spots-plandocs-")
    failures = []
    try:
        work = os.path.join(root, "work")
        manifests = os.path.join(root, "manifests")
        now = datetime.datetime.now(datetime.timezone.utc)
        at = now - datetime.timedelta(hours=1)
        utc = "%Y-%m-%dT%H:%M:%SZ"
        _write(root, "work/pathfinder.md", "# inquiry\n\nWrites `nowhere/absent.md`.\n",
               at - datetime.timedelta(minutes=10))
        _write(root, "work/design.md", "# design\n\nWrites `old/absent.md`.\n",
               at - datetime.timedelta(days=5))
        _write(root, "work/BRIEF.md", "# brief\n\nWrites `later/absent.md`.\n",
               at + datetime.timedelta(minutes=30))
        _manifest(manifests, "aaaa1e1e", work, at - datetime.timedelta(minutes=40),
                  at - datetime.timedelta(minutes=30))
        config = {"projects": [{"name": "plandocs", "manifests": manifests,
                                "workdirs": [work], "scan_dirs": [work],
                                "index_roots": [work], "window_hours": 72}]}
        config_path = os.path.join(root, "config.json")
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(config, fh)

        def ids(at_arg):
            lines, _ = run_census(config_path, "plandocs", at=at_arg)
            return {line["id"]: line for line in lines if line["kind"] == "path"}

        at_lines = ids(at.strftime(utc))
        now_lines = ids("")
        if "path:later" in at_lines:
            failures.append("plan docs: a brief written after T was read at T (path:later)")
        if "path:nowhere" not in at_lines:
            failures.append("plan docs: a doc written before T is not read at T (path:nowhere)")
        if "path:old" not in at_lines:
            failures.append("plan docs: at T the window floor hides an older plan doc "
                            "(path:old must be read at T)")
        if "path:later" not in now_lines:
            failures.append("plan docs: the brief written after T is not read at now")
        if "path:old" in now_lines:
            failures.append("plan docs: the 5-day-old doc is outside the window at now "
                            "(path:old must not be read live)")
        print(f"replay plan docs: 5 assertions, {'PASS' if not failures else 'FAIL'}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


def test_replay_workdir():
    """Stage 1e: a workdir's step and its pathfinder.md are read as they were at T.

    A line of inquiry committed inside a temp repo:
        pathfinder.md  committed T-10 min, says "Step 4-8 pending"; rewritten T+40 min
                       without the "pending" sentence (working copy only)
        design.md      committed T-10 min  (step 8 artefact)
        review.md      committed T+30 min  (step 9 artefact; not at T)
    At T the line is at step 8 and must report the doc disagreement in the T version; at
    now it is at step 9 with no disagreement. Fails on 1d, which saw review.md and the
    rewritten pathfinder.md at T.
    """
    import datetime
    root = tempfile.mkdtemp(prefix="blind-spots-workdir-")
    failures = []
    try:
        repo = os.path.join(root, "repo")
        _git_init(repo)
        manifests = os.path.join(root, "manifests")
        now = datetime.datetime.now(datetime.timezone.utc)
        at = now - datetime.timedelta(hours=1)
        utc = "%Y-%m-%dT%H:%M:%SZ"
        _commit(repo, "pack/pathfinder.md", "# pack\n\nStep 4-8 pending (design not started).\n",
                at - datetime.timedelta(minutes=10))
        _commit(repo, "pack/design.md", "# design\n\nDone.\n", at - datetime.timedelta(minutes=10))
        _commit(repo, "pack/review.md", "# review\n\nDone.\n", at + datetime.timedelta(minutes=30))
        _write(repo, "pack/pathfinder.md", "# pack\n\nStep 8 done; review next.\n",
               at + datetime.timedelta(minutes=40))
        _manifest(manifests, "bbbb1e1e", os.path.join(repo, "pack"),
                  at - datetime.timedelta(minutes=40), at - datetime.timedelta(minutes=30))
        config = {"projects": [{"name": "workdir", "manifests": manifests,
                                "repos": [repo], "workdirs": [os.path.join(repo, "pack")],
                                "index_roots": [repo], "window_hours": 72}]}
        config_path = os.path.join(root, "config.json")
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(config, fh)

        def inquiry(at_arg):
            lines, _ = run_census(config_path, "workdir", at=at_arg)
            return next((line for line in lines
                         if line["kind"] == "inquiry" and line["id"] == "pack"), None)

        at_line, now_line = inquiry(at.strftime(utc)), inquiry("")
        if at_line is None or now_line is None:
            failures.append("workdir: no inquiry line for the pack directory")
        else:
            if at_line["state"] != "step 8":
                failures.append(f"workdir: at T the step is {at_line['state']!r}, want 'step 8' "
                                f"(review.md was written after T)")
            if not any("pending" in str(n) for n in at_line["needs_read"]):
                failures.append("workdir: the T version of pathfinder.md is not read at T "
                                f"(no pending sentence) -- {at_line['needs_read']}")
            if now_line["state"] != "step 9":
                failures.append(f"workdir: at now the step is {now_line['state']!r}, want 'step 9'")
            if any("pending" in str(n) for n in now_line["needs_read"]):
                failures.append("workdir: at now the rewritten doc still reports 'pending'")
        print(f"replay workdir: 4 assertions, {'PASS' if not failures else 'FAIL'}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


def test_replay_sources():
    """Stage 1e: a check and a page are read as of T.

    Inside a temp repo:
        state/index.html   committed T-3 h, rewritten and committed T+45 min
                           -> stale at T (older than the T-30 min newest evidence), fresh now
        docs/plan.md       committed T-1 h holding "not ready", working copy "OK" at T+1 h
                           -> the check fails at T on the committed content, passes now
        docs/later.md      untracked, written T+2 h holding "not ready"
                           -> unknown at T: the check is not run and the census says so
        other/docs/plan.md committed T-1 h holding "OK" (same basename, different content)
                           -> passes at T; a materialised target must not share a file name
    Fails on 1d, which ran both checks on present content and judged the page by its
    present mtime.
    """
    import datetime
    root = tempfile.mkdtemp(prefix="blind-spots-sources-")
    failures = []
    try:
        repo = os.path.join(root, "repo")
        _git_init(repo)
        manifests = os.path.join(root, "manifests")
        now = datetime.datetime.now(datetime.timezone.utc)
        at = now - datetime.timedelta(hours=1)
        utc = "%Y-%m-%dT%H:%M:%SZ"
        _commit(repo, "state/index.html", "<p>old page</p>\n", at - datetime.timedelta(hours=3))
        _commit(repo, "state/index.html", "<p>new page</p>\n", at + datetime.timedelta(minutes=45))
        _commit(repo, "docs/plan.md", "not ready\n", at - datetime.timedelta(hours=1))
        _write(repo, "docs/plan.md", "OK\n", at + datetime.timedelta(hours=1))
        _commit(repo, "other/docs/plan.md", "OK\n", at - datetime.timedelta(hours=1))
        _write(repo, "other/docs/plan.md", "OK\n", at + datetime.timedelta(hours=1))
        _write(repo, "docs/later.md", "not ready\n", at + datetime.timedelta(hours=2))
        _manifest(manifests, "cccc1e1e", os.path.join(repo, "docs"),
                  at - datetime.timedelta(minutes=40), at - datetime.timedelta(minutes=30))
        config = {"projects": [{"name": "sources", "manifests": manifests, "repos": [repo],
                                "pages": [os.path.join(repo, "state/*.html")],
                                "page_roots": [repo],
                                "checks": [{"name": "ok", "cmd": "grep -q OK {target}",
                                            "targets": os.path.join(repo, "**/docs/*.md"),
                                            "timeout": 10, "cwd": repo}],
                                "index_roots": [repo], "window_hours": 72}]}
        config_path = os.path.join(root, "config.json")
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(config, fh)

        def ids(at_arg):
            lines, _ = run_census(config_path, "sources", at=at_arg)
            return {line["id"]: line for line in lines
                    if line["kind"] in ("check", "page")}

        at_lines, now_lines = ids(at.strftime(utc)), ids("")
        plan = f"check:ok:{os.path.join(repo, 'docs', 'plan.md')}"
        twin = f"check:ok:{os.path.join(repo, 'other', 'docs', 'plan.md')}"
        later = f"check:ok:{os.path.join(repo, 'docs', 'later.md')}"
        page = "page:index.html"
        if plan not in at_lines or twin in at_lines:
            failures.append("sources: the two same-basename targets were not read separately at "
                            "T (docs/plan.md holds 'not ready' and fails at T, other/docs/plan.md "
                            "holds 'OK' and passes; a shared materialised file name flips one)")
        if later in at_lines:
            failures.append("sources: the check ran on an untracked file written after T")
        if plan in now_lines:
            failures.append("sources: at now the working copy holds OK, so the check passes")
        if later not in now_lines:
            failures.append("sources: at now docs/later.md exists and the check must fail")
        if page not in at_lines:
            failures.append("sources: the page was not judged stale at T (committed copy was "
                            "older than the newest evidence)")
        if page in now_lines:
            failures.append("sources: at now the page is newer than the newest evidence")
        md = _render(config_path, "sources", at.strftime(utc))
        if "docs/later.md" not in md or "written after T" not in md:
            failures.append("sources: the unread file is not named in the rendered census")
        print(f"replay sources: 8 assertions, {'PASS' if not failures else 'FAIL'}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


# ------------------------------------------------- replay: records, queue, the guard (1f)

def _git_out(root, *args):
    """git output from `root`, or "" when git cannot answer (never a raised error)."""
    try:
        proc = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True,
                              timeout=60)
    except (OSError, subprocess.SubprocessError):
        return ""
    return proc.stdout.strip() if proc.returncode == 0 else ""


def _record_at(repo, rel, at_ms):
    """(id, status) a record file held at `at_ms`, or ("", "") when it did not exist."""
    text = repo.content_at(rel, at_ms)
    if not text:
        return "", ""
    try:
        rec = json.loads(text)
    except ValueError:
        return "", ""
    if not isinstance(rec, dict):
        return "", ""
    return str(rec.get("id") or ""), str(rec.get("status") or "")


SLACK_S = 300          # git tree_at tolerates +60 s; 300 s is unambiguously before T


def test_replay_records(records_dir, config, project):
    """Stage 1f (M1): the record store is read from the commit at T, never from today.

    Two claims, and the instant comes from the records repo's own history, so no path or
    date of this machine is baked in:
      * a record file first committed after T is absent from the replay at T;
      * a record whose status went terminal in its newest commit reads as it was at T.
    Fails on c3a267a: load_records() listed and opened the working tree, so a record first
    committed after T appeared at T and a record marked done after T read as done.
    """
    failures = []
    records_dir = os.path.abspath(os.path.expanduser(records_dir))
    root = _git_out(records_dir, "rev-parse", "--show-toplevel")
    if not root:
        print(f"SKIPPED replay records: {records_dir} is not inside a git repo")
        return failures
    try:
        project_cfg = census.load_config(config, project) if config else {}
    except Exception:
        project_cfg = {}
    wanted = os.path.abspath(os.path.expanduser(str((project_cfg or {}).get("records") or "")))
    if wanted and wanted != records_dir:
        return [f"records: {records_dir} is not the `records` dir of project {project!r} "
                f"({wanted}); the census would read the other one"]
    rel_dir = os.path.relpath(records_dir, root).replace(os.sep, "/")
    prefix = "" if rel_dir in ("", ".") else rel_dir.rstrip("/") + "/"
    repo = census.Repo(root)
    if not repo.head:
        print(f"SKIPPED replay records: {root} has no readable HEAD")
        return failures
    added = _git_out(root, "log", "-1", "--diff-filter=A", "--format=%ct", "--name-only",
                     "--", prefix).splitlines()
    add_s = int(added[0]) if added and added[0].strip().isdigit() else 0
    # a record that is terminal now: its newest commit is where the flip may have happened
    candidates = []
    for name in sorted(os.listdir(records_dir)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(records_dir, name), encoding="utf-8") as fh:
                rec = json.load(fh)
        except (OSError, ValueError):
            continue
        if isinstance(rec, dict) and rec.get("id") and \
                str(rec.get("status") or "").lower() in census.TERMINAL:
            candidates.append((str(rec.get("updated") or ""), name))
    flip_rel, flip_last_s = "", 0
    for _updated, name in sorted(candidates, reverse=True)[:12]:
        rel = prefix + name
        last_s = int(_git_out(root, "log", "-1", "--format=%ct", "--", rel) or 0)
        if not last_s:
            continue
        rid, status = _record_at(repo, rel, (last_s - SLACK_S) * 1000)
        if rid and status.lower() not in census.TERMINAL:
            flip_rel, flip_last_s = rel, last_s
            break
    if not add_s and not flip_rel:
        print(f"SKIPPED replay records: {records_dir} has no record commit to derive T from")
        return failures
    stamps = [s for s in (add_s, flip_last_s) if s]
    at_ms = (min(stamps) - SLACK_S) * 1000
    tree_at = repo.tree_at(at_ms)
    if tree_at is None:
        return [f"records: git history of {root} is unreadable"]
    head_files = [p for p in _git_out(root, "ls-tree", "-r", "--name-only", "HEAD", "--",
                                      prefix).splitlines() if p.strip().endswith(".json")]
    now = census.now_ms()
    future = {}
    for path in head_files:
        if path in tree_at["files"]:
            continue
        rid, _status = _record_at(repo, path, now)
        if rid:
            future[rid] = path
    flip_id, flip_status = ("", "")
    if flip_rel:
        flip_id, flip_status = _record_at(repo, flip_rel, at_ms)
    lines, elapsed = run_census(config, project, at=census.iso(at_ms))
    for rid, path in sorted(future.items()):
        base = os.path.basename(path)
        hits = []
        for line in lines:
            if line["kind"] == "task" and str(line["id"]) == rid:
                hits.append(f"task {rid}")
            for item in line.get("evidence") or []:
                if item.get("kind") == "record" and str(item.get("ref") or "").endswith("/" + base):
                    hits.append(f"{line['kind']} {line['id']} reads {base}")
        if hits:
            failures.append(f"records: {rid} ({base}) was first committed after "
                            f"T={census.iso(at_ms)} but the replay reads the record: {hits[:3]}")
    flip_line = None
    if flip_id:
        flip_line = next((line for line in lines
                          if line["kind"] == "task" and str(line["id"]) == flip_id), None)
        if flip_line is None:
            failures.append(f"records: {flip_id} is {flip_status!r} at T={census.iso(at_ms)} "
                            f"and has no task line there (the replay read its later status)")
        elif str(flip_line.get("state")) != flip_status:
            failures.append(f"records: {flip_id} reads {flip_line.get('state')!r} at T, want "
                            f"{flip_status!r} (its status at T)")
    # a record file on disk but first committed after T must be named as unknown, not read
    unnamed = []
    for rid, path in sorted(future.items()):
        disk = os.path.join(root, path)
        try:
            fresh = os.path.getmtime(disk) * 1000 > at_ms + 60_000
        except OSError:
            continue
        if fresh and not any(line["disposition"] == "UNKNOWN" and os.path.basename(path)
                             in json.dumps(line, ensure_ascii=False) for line in lines):
            unnamed.append(os.path.basename(path))
    if unnamed:
        failures.append(f"records: {len(unnamed)} record file(s) written after T are not "
                        f"reported unknown at T: {sorted(unnamed)[:3]}")
    print(f"replay records: T={census.iso(at_ms)} from {root} "
          f"({len(future)} record(s) added after T, "
          f"flip {flip_id or 'none'}, {len(lines)} lines, {elapsed:.1f}s), "
          f"{'PASS' if not failures else 'FAIL'}")
    return failures


def test_replay_queue(queue_path="", config="", project=""):
    """Stage 1f (M1 for the queue): a queue with a history of its own is read as of T.

    The case (FC-018, F-HELD "replay-input"): queue.md sat in a directory that was not a
    configured repo and had no history, so `--at T` could only say "unknown" about every
    hold, owner and follow-up derived from it, and the lead's own hold lines could never be
    replayed.

    Fixture, in a directory that is a repo but is NOT listed under `repos` (exactly how
    the tries directory sat beside the configured repos):
        queue.md  committed at T-2h with one prose HOLD-A line
                  one HOLD-B line appended at T+10m, never committed
    At T: HOLD-A is read from the commit, HOLD-B is not, and the queue is not reported
    unknown. At now the same config reads the working copy and HOLD-B is there. Before the
    discovery fix the queue was outside every repo, so T reported it unknown and HOLD-A
    was missing: the "versioned T reads unknown" failure this test exists to catch.

    With `queue_path`, the same three claims are checked against that queue's own history
    (T = its first commit), so the live file is covered without being written to.
    """
    import datetime
    failures = []
    root = tempfile.mkdtemp(prefix="blind-spots-queue-")
    try:
        tries = os.path.join(root, "tries")
        _git_init(tries)
        manifests = os.path.join(root, "manifests")
        now = datetime.datetime.now(datetime.timezone.utc)
        at = now - datetime.timedelta(hours=1)
        utc = "%Y-%m-%dT%H:%M:%SZ"
        stamp = (at - datetime.timedelta(minutes=10)).strftime(utc)
        fixture_queue = os.path.join(tries, "queue.md")
        _commit(tries, "queue.md",
                f"# queue\n\n- {stamp} HELD alpha item, a prose hold\n",
                at - datetime.timedelta(hours=2))
        _write(tries, "queue.md",
               f"# queue\n\n- {stamp} HELD alpha item, a prose hold\n"
               f"- {stamp} HELD beta item, appended after T\n",
               at + datetime.timedelta(minutes=10))
        _manifest(manifests, "eeee1f1f", tries, at - datetime.timedelta(minutes=40),
                  at - datetime.timedelta(minutes=30))
        fixture_config = {"projects": [{"name": "queue", "manifests": manifests,
                                        "repos": [], "queue": fixture_queue,
                                        "index_roots": [tries], "window_hours": 72}]}
        config_path = os.path.join(root, "config.json")
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(fixture_config, fh)

        with WorktreeReadGuard([tries], replay=True) as guard_at:
            at_lines = _census_lines_in_process(config_path, "queue", at.strftime(utc))
        with WorktreeReadGuard([tries], replay=False) as guard_now:
            now_lines = _census_lines_in_process(config_path, "queue", "")
        at_text = "\n".join(json.dumps(line, ensure_ascii=False) for line in at_lines)
        now_text = "\n".join(json.dumps(line, ensure_ascii=False) for line in now_lines)
        if guard_at.violations:
            failures.append("queue: the queue tracked at T was read from the working tree: "
                            + ", ".join(f"{what} {rel}" for what, rel in guard_at.violations[:4]))
        if not guard_now.seen:
            failures.append("queue: no tracked read live, so the guard cannot fire at all "
                            "(vacuous guard)")
        if any(line.get("id") == "input:queue.md" for line in at_lines):
            failures.append("queue: a queue with a history at T is still reported unknown "
                            "at T (F-HELD: the queue's own repo was not read)")
        if "alpha item" not in at_text:
            failures.append("queue: the hold line committed at T is not read at T")
        if "beta item" in at_text:
            failures.append("queue: a hold line written after T is read at T")
        if "beta item" not in now_text:
            failures.append("queue: at now the queue's own line is not read")

        # the live queue, copied: real history, real content, the plant in a throwaway copy
        live = queue_path
        if not live:
            try:
                live = str((census.load_config(config, project) or {}).get("queue") or "")
            except Exception as exc:
                failures.append(f"queue: the config has no usable project: {exc}")
                live = ""
        if not live:
            print("SKIPPED live queue: no queue in the config")
        elif not config:
            print("SKIPPED live queue: no config to run the census with")
        else:
            live = os.path.abspath(os.path.expanduser(live))
            repo_root = _git_out(os.path.dirname(live), "rev-parse", "--show-toplevel")
            if not repo_root:
                print(f"SKIPPED live queue: {os.path.dirname(live)} has no history")
            else:
                rel = os.path.relpath(live, repo_root).replace(os.sep, "/")
                first_s = _git_out(repo_root, "log", "--reverse", "--format=%ct", "--", rel)
                first_s = int(first_s.splitlines()[0]) if first_s.strip() else 0
                copy = os.path.join(root, "live-tries")
                cloned = _git_out(root, "clone", "-q", "--no-hardlinks", repo_root, copy)
                if not first_s or not os.path.isdir(os.path.join(copy, ".git")):
                    print(f"SKIPPED live queue: {repo_root} has no history to copy")
                else:
                    _git_out(copy, "remote", "remove", "origin")   # a copy needs no remote
                    at_ms = first_s * 1000
                    repo = census.Repo(copy)
                    committed = repo.content_at(rel, at_ms) or ""
                    token = f"HOLD-{census.iso(at_ms)[:10].replace('-', '')}-plant"
                    plant = (f"- {census.iso(census.now_ms())} HELD planted after T "
                             f"{token}: requires: nothing external -> start it\n")
                    with open(os.path.join(copy, rel), "a", encoding="utf-8") as fh:
                        fh.write(plant)
                    # written after T, and the mtime says so (the file's only fact outside
                    # a history; the copy carries the real committed content at T)
                    stamp_s = time.time() + 3600
                    os.utime(os.path.join(copy, rel), (stamp_s, stamp_s))
                    project_cfg = dict(census.load_config(config, project) or {})
                    project_cfg["queue"] = os.path.join(copy, rel)
                    copy_config = os.path.join(root, "copy-config.json")
                    with open(copy_config, "w", encoding="utf-8") as fh:
                        json.dump({"projects": [dict(project_cfg, name="copy")]}, fh)
                    with WorktreeReadGuard([copy], replay=True) as guard_at:
                        at_lines = _census_lines_in_process(copy_config, "copy",
                                                           census.iso(at_ms))
                    with WorktreeReadGuard([copy], replay=False) as guard_now:
                        now_lines = _census_lines_in_process(copy_config, "copy", "")
                    at_text = "\n".join(json.dumps(line, ensure_ascii=False)
                                         for line in at_lines)
                    now_text = "\n".join(json.dumps(line, ensure_ascii=False)
                                          for line in now_lines)
                    if guard_at.violations:
                        failures.append(
                            "queue: the copied queue is tracked at T and was read from the "
                            "working tree: " + ", ".join(f"{what} {rel}"
                                                         for what, rel in guard_at.violations[:4]))
                    if not guard_now.seen:
                        failures.append("queue: live, the guard saw no read of the copied "
                                        "queue, so it could not catch one (vacuous guard)")
                    if not committed:
                        failures.append(f"queue: {rel} is not in {copy}'s history at "
                                        f"T={census.iso(at_ms)}")
                    if any(line.get("id") == "input:queue.md" for line in at_lines):
                        failures.append(f"queue: {rel} is versioned at T={census.iso(at_ms)} "
                                        f"but the replay still reports it unknown")
                    if not any(line.get("kind") == "hold" for line in at_lines):
                        failures.append(f"queue: T={census.iso(at_ms)} reads no hold from "
                                        f"{rel}, so the replay did not read the queue")
                    if token in at_text:
                        failures.append(f"queue: {rel} was written after T={census.iso(at_ms)} "
                                        f"and the replay reads the planted line")
                    if token not in now_text:
                        failures.append(f"queue: at now the planted line in {rel} is not read")
                    print(f"live queue: T={census.iso(at_ms)} from {repo_root} "
                          f"(copied, {len(at_lines)} lines at T {len(now_lines)} now, "
                          f"plant {'hidden at T' if token not in at_text else 'LEAKED'})")
        print(f"replay queue: holding alpha at T, beta only at now, "
              f"{'PASS' if not failures else 'FAIL'}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


class WorktreeReadGuard:
    """Fails a replay that reads a repo-tracked input from the working tree.

    Stage 1f, construction half: under --at the T-view (read_text_at, list_dir_at,
    Repo.content_at/tree_at) is the only route to a repo-tracked input. Any other open()
    of a tracked file, or listdir() of a tracked directory, is a violation -- including one
    a loader nobody has written yet would make, which is the point. Without --at the same
    reads are counted (`seen`) but not violations: a live census reads the working tree.
    """

    def __init__(self, roots, replay):
        self.roots = [os.path.abspath(r) for r in roots]
        self.replay = replay
        self.tracked, self.dirs = {}, {}
        for root in self.roots:
            files = {line.strip() for line in
                     _git_out(root, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
                     if line.strip()}
            self.tracked[root] = files
            dirs = set()
            for path in files:
                parts = path.split("/")[:-1]
                for i in range(1, len(parts) + 1):
                    dirs.add("/".join(parts[:i]))
            self.dirs[root] = dirs
        self.depth = 0
        self.seen, self.violations = [], []

    def _hit(self, path, table):
        try:
            ap = os.path.abspath(path)
        except (TypeError, ValueError):
            return ""
        for root in self.roots:
            if ap.startswith(root + os.sep):
                rel = os.path.relpath(ap, root).replace(os.sep, "/")
                if rel in table[root]:
                    return rel
        return ""

    def _note(self, what, rel):
        if not rel or self.depth:
            return
        self.seen.append((what, rel))
        if self.replay:
            self.violations.append((what, rel))

    def __enter__(self):
        import builtins
        self._open, self._listdir = builtins.open, os.listdir
        self._read_text_at = census.read_text_at
        self._list_dir_at = getattr(census, "list_dir_at", None)
        guard = self

        def guarded_open(file, mode="r", *args, **kwargs):
            if not any(c in str(mode) for c in "wax+"):
                guard._note("open", guard._hit(file, guard.tracked))
            return guard._open(file, mode, *args, **kwargs)

        def guarded_listdir(path="."):
            guard._note("listdir", guard._hit(path, guard.dirs))
            return guard._listdir(path)

        def view(fn):
            def inner(path, ctx):
                guard.depth += 1
                try:
                    return fn(path, ctx)
                finally:
                    guard.depth -= 1
            return inner

        builtins.open = guarded_open
        os.listdir = guarded_listdir
        census.read_text_at = view(self._read_text_at)
        if self._list_dir_at is not None:
            census.list_dir_at = view(self._list_dir_at)
        return self

    def __exit__(self, *exc_info):
        import builtins
        builtins.open, os.listdir = self._open, self._listdir
        census.read_text_at = self._read_text_at
        if self._list_dir_at is not None:
            census.list_dir_at = self._list_dir_at
        return False


def _census_lines_in_process(config_path, project, at=""):
    """census.main() in this process: the only way a guard can see every read it makes."""
    import contextlib
    import io
    argv = ["--config", config_path, "--project", project, "--json", "--no-write"]
    if at:
        argv += ["--at", at]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = census.main(argv)
    if code != 0:
        raise SystemExit(f"census.main({argv}) returned {code}")
    rows = [json.loads(line) for line in buf.getvalue().splitlines() if line.strip()]
    return [row for row in rows if not (isinstance(row, dict) and row.get("meta"))]


def test_replay_inputs():
    """Stage 1f (M1 + the guard): records and the queue are inputs read as of T.

    Inside one temp repo:
        records/task-001.json  committed T-2h, status open    (the queue below names it)
        records/task-002.json  committed T-2h "open"; working copy "done" at T+20m
        records/task-003.json  first committed T+20m          (must not exist at T)
        docs/plan.md           committed T-2h                 (a corpus input at T)
    Outside the repo, in a directory with no history of its own:
        work/queue.md          written T+10m, one HELD line naming TASK-001/TASK-003

    At T: TASK-003 is absent, TASK-002 reads "open", the queue is reported unknown, no
    queue hold line exists, TASK-001's owners are unknown (never 0) -- and no repo-tracked
    file was opened from the working tree. At now the same config is the live reading: the
    queue hold exists, TASK-002 reads done, and tracked reads happen without a violation
    (so the guard cannot pass by never firing).
    """
    import datetime
    root = tempfile.mkdtemp(prefix="blind-spots-inputs-")
    failures = []
    try:
        repo = os.path.join(root, "repo")
        _git_init(repo)
        manifests = os.path.join(root, "manifests")
        now = datetime.datetime.now(datetime.timezone.utc)
        at = now - datetime.timedelta(hours=1)
        utc = "%Y-%m-%dT%H:%M:%SZ"

        def record(rid, status):
            return json.dumps({"id": rid, "kind": "task", "title": f"{rid} fixture task",
                               "status": status, "updated": at.strftime("%Y-%m-%d"),
                               "requires": "none"})

        # commits in date order: tree_at walks the history by committer date
        _commit(repo, "records/task-001.json", record("TASK-001", "open"),
                at - datetime.timedelta(hours=2))
        _commit(repo, "records/task-002.json", record("TASK-002", "open"),
                at - datetime.timedelta(hours=2))
        _commit(repo, "docs/plan.md", "# plan\n\nNothing here names a run.\n",
                at - datetime.timedelta(hours=2))
        _write(repo, "records/task-002.json", record("TASK-002", "done"),
               at + datetime.timedelta(minutes=20))
        _commit(repo, "records/task-003.json", record("TASK-003", "open"),
                at + datetime.timedelta(minutes=20))
        queue_path = os.path.join(root, "work", "queue.md")
        _write(root, "work/queue.md",
               f"- {(at - datetime.timedelta(minutes=5)).strftime(utc)} HELD TASK-001: "
               f"requires: nothing external -> start the fixture task\n",
               at + datetime.timedelta(minutes=10))
        _manifest(manifests, "dddd1f1f", repo, at - datetime.timedelta(minutes=40),
                  at - datetime.timedelta(minutes=30))
        config = {"projects": [{"name": "inputs", "manifests": manifests, "repos": [repo],
                                "records": os.path.join(repo, "records"),
                                "queue": queue_path,
                                "corpus": [os.path.join(repo, "docs", "**", "*.md")],
                                "index_roots": [repo], "window_hours": 72}]}
        config_path = os.path.join(root, "config.json")
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(config, fh)

        with WorktreeReadGuard([repo], replay=True) as guard_at:
            at_lines = _census_lines_in_process(config_path, "inputs", at.strftime(utc))
        with WorktreeReadGuard([repo], replay=False) as guard_now:
            now_lines = _census_lines_in_process(config_path, "inputs", "")

        if guard_at.violations:
            failures.append("inputs: a repo-tracked input was read from the working tree at T: "
                            + ", ".join(f"{what} {rel}" for what, rel in guard_at.violations[:6]))
        if guard_now.violations:
            failures.append("inputs: the guard flags a live read (it may only forbid reads "
                            "under --at): " + ", ".join(f"{what} {rel}" for what, rel
                                                         in guard_now.violations[:6]))
        if not guard_now.seen:
            failures.append("inputs: the guard saw no tracked read even live, so it cannot "
                            "catch one (vacuous guard)")
        at_text = "\n".join(json.dumps(line, ensure_ascii=False) for line in at_lines)
        if "TASK-003" in at_text:
            failures.append("inputs: TASK-003 was first committed after T but appears at T")
        task2 = next((l for l in at_lines if l["kind"] == "task" and l["id"] == "TASK-002"),
                     None)
        if task2 is None:
            failures.append("inputs: TASK-002 is open at T and has no task line there")
        elif str(task2.get("state")) != "open":
            failures.append(f"inputs: TASK-002 reads {task2.get('state')!r} at T, want 'open' "
                            f"(only its working copy says done)")
        if any(l["kind"] == "hold" for l in at_lines):
            failures.append("inputs: a queue hold line written after T is read at T")
        if not any(l["disposition"] == "UNKNOWN" and "queue" in json.dumps(l).lower()
                   for l in at_lines):
            failures.append("inputs: the queue written after T is not reported unknown at T")
        task1 = next((l for l in at_lines if l["kind"] == "task" and l["id"] == "TASK-001"),
                     None)
        if task1 is None:
            failures.append("inputs: TASK-001 is in the tree at T and has no task line there")
        else:
            if (task1.get("live") or {}).get("owners") == 0:
                failures.append("inputs: TASK-001 has 0 owners at T while the ownership store "
                                "(queue.md) is unknown at T -- unknown is not zero")
            if "unown" in json.dumps(task1).lower():
                failures.append("inputs: TASK-001 is called unowned although ownership is "
                                "unknown at T")
        if any(l["kind"] == "task" and l["id"] == "TASK-002" for l in now_lines):
            failures.append("inputs: at now TASK-002 is done, so it must have no task line")
        if not any(l["kind"] == "hold" for l in now_lines):
            failures.append("inputs: at now the queue hold line is not read")
        print(f"replay inputs: {len(guard_at.seen)} working-tree read(s) of tracked input at T "
              f"(bar 0), {len(guard_now.seen)} at now (bar >0), "
              f"{'PASS' if not failures else 'FAIL'}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


# ------------------------------------------------- liveness from an open tool call

def _running_manifest(manifests, run_id, cwd, started, session):
    """A manifest for a run that is still running, pointing at its session file."""
    os.makedirs(manifests, exist_ok=True)
    with open(os.path.join(manifests, f"{run_id}.optchat.json"), "w", encoding="utf-8") as fh:
        json.dump({"id": run_id, "title": "liveness fixture", "task": "probe", "cwd": cwd,
                   "state": "running", "started": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
                   "sessionFile": session}, fh)


def _session_file(path, events):
    """A session jsonl file: events are (when, role, content blocks)."""
    with open(path, "w", encoding="utf-8") as fh:
        for when, role, content in events:
            fh.write(json.dumps({"type": "message",
                                 "timestamp": when.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                                 "message": {"role": role, "content": content}}) + "\n")


def _tool_call(call_id, command, timeout_s):
    return {"type": "toolCall", "id": call_id, "name": "bash",
            "arguments": {"command": command, "timeout": timeout_s}}


def test_run_liveness():
    """A run waiting on an open tool call is not dead: its own declared timeout bounds it.

    One manifests dir, one instant T0, two runs whose sessions end:
        aaaa0c01  an open bash call declaring `timeout 2400` (the tool argument) and
                  `timeout 2400` in the command, silent 600 s -> RUNNING, and silent
                  2500 s -> past 2400 + the 60 s margin -> DIED
        aaaa0c02  no open call (its last event is the result of its only call), silent
                  600 s -> DIED, the rule unchanged for a run that is not waiting on a call
    Fails on the code before this commit: the open call was ignored, so a 600 s silence
    against a 60 s observed max gap printed DIED for a run that is alive (47ed9886).
    """
    import datetime
    root = tempfile.mkdtemp(prefix="blind-spots-liveness-")
    failures = []
    try:
        manifests = os.path.join(root, "manifests")
        now = datetime.datetime.now(datetime.timezone.utc)
        t0 = now - datetime.timedelta(hours=2)
        utc = "%Y-%m-%dT%H:%M:%SZ"
        waiting = os.path.join(root, "waiting.jsonl")
        _session_file(waiting, [
            (t0 - datetime.timedelta(seconds=120), "assistant",
             [{"type": "text", "text": "starting the long wait"}]),
            (t0 - datetime.timedelta(seconds=60), "assistant",
             [_tool_call("call_a", "date -u", 30)]),
            (t0 - datetime.timedelta(seconds=50), "toolResult",
             [{"type": "text", "text": "ok"}]),
            (t0, "assistant",
             [_tool_call("call_b", "timeout 2400 tail --pid=3407230 -f /dev/null", 2400)]),
        ])
        # the same events, plus the result of the long call: nothing is in flight
        idle = os.path.join(root, "idle.jsonl")
        _session_file(idle, [
            (t0 - datetime.timedelta(seconds=120), "assistant",
             [{"type": "text", "text": "starting"}]),
            (t0 - datetime.timedelta(seconds=60), "assistant",
             [_tool_call("call_c", "date -u", 30)]),
            (t0, "toolResult", [{"type": "text", "text": "Thu Nov 17"}]),
        ])
        _running_manifest(manifests, "aaaa0c01", root, t0 - datetime.timedelta(minutes=3),
                          waiting)
        _running_manifest(manifests, "aaaa0c02", root, t0 - datetime.timedelta(minutes=3),
                          idle)
        config = {"projects": [{"name": "liveness", "manifests": manifests,
                                "index_roots": [root], "window_hours": 72}]}
        config_path = os.path.join(root, "config.json")
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(config, fh)

        def dispositions(seconds):
            at = t0 + datetime.timedelta(seconds=seconds)
            lines, _ = run_census(config_path, "liveness", at=at.strftime(utc))
            return {line["id"]: line for line in lines if line["kind"] == "run"}

        early = dispositions(600)
        late = dispositions(2500)
        run1, run2 = early.get("aaaa0c01"), early.get("aaaa0c02")
        if run1 is None or run2 is None:
            failures.append("liveness: a running fixture run has no run line")
        else:
            if run1["disposition"] != "RUNNING":
                failures.append(f"liveness: the run waiting on an open 2400 s call, silent "
                                f"600 s, is {run1['disposition']} -- want RUNNING")
            if run2["disposition"] != "DIED":
                failures.append(f"liveness: the run with no open call, silent 600 s, is "
                                f"{run2['disposition']} -- want DIED (the rule must not change)")
        late1 = late.get("aaaa0c01")
        if late1 is None:
            failures.append("liveness: the waiting run has no run line at 2500 s")
        elif late1["disposition"] != "DIED":
            failures.append(f"liveness: the run silent 2500 s past a 2400 s declared timeout "
                            f"is {late1['disposition']} -- want DIED")
        print(f"liveness: 600 s with an open 2400 s call -> "
              f"{(run1 or {}).get('disposition')}, no open call -> "
              f"{(run2 or {}).get('disposition')}, 2500 s past it -> "
              f"{(late1 or {}).get('disposition')}, {'PASS' if not failures else 'FAIL'}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


# --------------------------------------------------------------------------- seed

def read_seed(path):
    items = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            match = re.match(r"\|\s*([LF]\d+)\s*\|", line)
            if match:
                items.append(match.group(1))
    return items


SEED_OPEN = tuple(census.OPEN_STATES) + ("RUNNING",)


def open_line(kind, ident, lines):
    """A line of `kind`/`ident` in an open state (the item is surfaced, nobody closed it)."""
    for line in lines:
        if line["kind"] == kind and str(line["id"]) == ident and \
                line["disposition"] in SEED_OPEN:
            return line
    return None


def inquiry_surfaced(name, lines):
    """Is the line of inquiry `name` surfaced at this instant?

    Stage 1e: a predicate may only use state that existed at the instant. It asks whether
    the sweep shows the work open -- its inquiry line in an open state, or a run working in
    that directory in a live/open state -- never a step (step 9, say) that only a later
    artefact produces. The earlier form (`state == "step 9"`) could only be true after the
    review was written; at 05:30Z the review did not exist yet.
    """
    line = next((l for l in lines
                 if l["kind"] == "inquiry" and str(l["id"]) == name), None)
    if line is not None and line["disposition"] in SEED_OPEN:
        return line
    for line in lines:
        if line["kind"] != "run" or line["disposition"] not in SEED_OPEN:
            continue
        cwd = str(line.get("cwd") or "").rstrip("/")
        if cwd.endswith("/" + name):
            return line
    return None


def seed_predicate(item, lines):
    """The answer key: one predicate per fixture item, written before the script ran.

    Every predicate is a claim about state at the replay instant (stage 1e): it may not
    require an artefact written after the instant, so an item whose evidence appeared later
    legitimately misses at an earlier instant (F11 at 05:30Z: the owner's note and the
    design that names `own/blind-spots` are both from after 06:00Z).
    """
    def find(kind=None, ident=None, pred=None):
        for line in lines:
            if kind and line["kind"] != kind:
                continue
            if ident and str(line["id"]) != ident:
                continue
            if pred and not pred(line):
                continue
            return line
        return None

    def inquiry(name):
        return find("inquiry", name)

    if item == "L1":
        line = inquiry("repo-org")
        return line if line and any("pending" in n.lower() for n in line["needs_read"]) else None
    if item == "L2":
        line = inquiry("methodology")
        return line if line and (line["needs_closure"] or
                                 line["disposition"] == "RELEASED-NOT-STARTED") else None
    if item == "L3":
        # at 05:30Z the overview's review.md did not exist (written 05:49:35Z): the at-T
        # surface is the inquiry line (held) and the review run 8a7085c1 (live 05:17:40Z).
        return inquiry_surfaced("overview", lines)
    if item == "L4":
        # at 05:30Z the pack dir held no plan doc (DESIGN-BRIEF.md 05:33:40Z) and the design
        # run a085517f had not started (05:33:48Z); the at-T surface is the inventory run,
        # still open. Later instants surface the inquiry line itself.
        return inquiry_surfaced("pathfinder-pack", lines) or open_line("run", "d9f9dd25", lines)
    if item == "L5":
        line = find("hold", "queue:331") or inquiry("source-reading")
        return line if line else None
    if item == "L6":
        line = inquiry("isolation")
        return line if line and "step 7" in line["state"] else None
    if item == "L7":
        return (find("promise", "promise:2ec6028c") or find("hold", "queue:340")
                or inquiry("omissions"))
    if item == "L8":
        line = inquiry("staleness")
        return line if line and (line["needs_closure"] or "step 7" in line["state"]) else None
    if item == "L9":
        # at 05:30Z the parallel dir held no plan doc (pathfinder.md 05:35:58Z); the probe run
        # 4ef855ed (05:19:32Z -> 05:33:57Z) was live there, which is the at-T surface.
        return inquiry_surfaced("parallel", lines)
    if item == "F1":
        for task in ("TASK-009", "TASK-010"):
            line = find("task", task)
            if line and (line.get("live") or {}).get("owners") == 0:
                return line
        return None
    if item == "F2":
        line = find("hold", "queue:217")
        return line if line and line["disposition"] == "RELEASED-NOT-STARTED" else None
    if item == "F3":
        return find("promise", "promise:385dedec")
    if item == "F4":
        return find("promise", "promise:7372f114")
    if item == "F5":
        return find("decision-gap", pred=lambda l: "nvidia" in str(l["id"]).lower())
    if item == "F6":
        return find("items")
    if item == "F7":
        return find("promise", "promise:a2040f3f")
    if item == "F8":
        line = find("hold", "queue:175")
        return line if line and line["needs_closure"] else None
    if item == "F9":
        return find("page")
    if item == "F10":
        return find("check", pred=lambda l: "overview/pathfinder.md" in str(l["evidence"]))
    if item == "F11":
        return find("path", pred=lambda l: "own/blind-spots" in line_text(l))
    return None


def line_text(line):
    return (str(line.get("label")) + " " + str(line.get("id")) + " " +
            " ".join(str(e.get("why")) for e in line.get("evidence", [])))


def test_seed(path, config, project, instants):
    items = read_seed(path)
    if len(items) != 20:
        return [f"seed: {len(items)} items parsed, expected 20"]
    failures, surfaced, bases = [], {}, {}
    all_lines = {}
    for instant in instants:
        lines, _ = run_census(config, project, at=instant)
        all_lines[instant] = {line["id"]: line for line in lines}
        for item in items:
            if item in surfaced:
                continue
            line = seed_predicate(item, lines)
            if line:
                surfaced[item] = (instant, line)
                bases[item] = line["basis"]
    for item in items:
        if item not in surfaced:
            failures.append(f"seed {item}: no line matched (miss)")
    print(f"seed: {len(surfaced)}/{len(items)} surfaced "
          f"(derived {sum(1 for b in bases.values() if b == 'derived')}, "
          f"decided {sum(1 for b in bases.values() if b == 'decided')}, "
          f"read {sum(1 for b in bases.values() if b == 'read')})")
    for item in items:
        if item in surfaced:
            instant, line = surfaced[item]
            print(f"  {item}: {line['kind']} {line['id']} {line['disposition']} "
                  f"basis={line['basis']} at {instant}")
        else:
            print(f"  {item}: MISS")
    return failures


# --------------------------------------------------------------------------- answer key

def parse_key(path):
    runs = {}
    counts = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            row = re.match(r"\|\s*([0-9a-f]{8})\s*\|[^|]*\|[^|]*\|\s*"
                           r"(LANDED|CONSUMED|OPEN-FOLLOWUP|HELD|RUNNING|FAILED)\s*\|", line)
            if row:
                runs[row.group(1)] = row.group(2)
            count = re.match(r"\|\s*(LANDED|CONSUMED|OPEN-FOLLOWUP|HELD|RUNNING|FAILED)\s*\|\s*(\d+)\s*\|", line)
            if count:
                counts[count.group(1)] = int(count.group(2))
    return runs, counts


HIDING = ("LANDED", "CONSUMED")          # key open, census closed -> hidden work
OPENISH = ("OPEN-FOLLOWUP", "HELD", "RELEASED-NOT-STARTED", "AWAITING-OWNER", "DIED",
           "FAILED", "UNKNOWN", "RUNNING")


def test_key(path, config, project, instant):
    """The stage-1b bar: hiding 0, over-flags <= 6, no false LANDED, LANDED recall printed."""
    key_runs, key_counts = parse_key(path)
    if len(key_runs) < 50:
        return [f"key: parsed only {len(key_runs)} runs from {path}"]
    lines, _ = run_census(config, project, at=instant)
    mine = {line["id"]: line for line in lines if line["kind"] == "run"}
    problems, hiding, over, lateral, missed_landed, false_landed = [], [], [], [], [], []
    for run_id, want in sorted(key_runs.items()):
        line = mine.get(run_id)
        got = line["disposition"] if line else "MISSING"
        if got == want:
            continue
        why = (line["evidence"][-1]["why"] if line and line.get("evidence") else "no line")[:150]
        row = (run_id, want, got, why)
        if want in OPENISH and got in HIDING:
            hiding.append(row)
        elif want in HIDING and got in OPENISH:
            over.append(row)
        else:
            lateral.append(row)
        if want == "LANDED" and got != "LANDED":
            missed_landed.append(row)
        if got == "LANDED" and want != "LANDED":
            false_landed.append(row)
    key_counts_mine = {}
    for run_id in key_runs:
        d = mine.get(run_id, {}).get("disposition", "MISSING")
        key_counts_mine[d] = key_counts_mine.get(d, 0) + 1
    print(f"key: {len(key_runs)} human rows at {instant}")
    print(f"  counts human {key_counts}")
    print(f"  counts mine  {dict(sorted(key_counts_mine.items()))}")
    print(f"  HIDING {len(hiding)} (bar 0); over-flags {len(over)} (bar <=6); "
          f"lateral {len(lateral)}")
    print(f"  LANDED recall {len([r for r in key_runs.values() if r == 'LANDED']) - len(missed_landed)}"
          f"/{len([r for r in key_runs.values() if r == 'LANDED'])}; "
          f"false LANDED {len(false_landed)} (bar 0)")
    for row in hiding:
        print(f"  HIDING {row[0]}: key {row[1]}, census {row[2]} -- {row[3]}")
    for row in over:
        print(f"  OVER-FLAG {row[0]}: key {row[1]}, census {row[2]} -- {row[3]}")
    for row in lateral:
        print(f"  LATERAL {row[0]}: key {row[1]}, census {row[2]} -- {row[3]}")
    if hiding:
        problems.append(f"{len(hiding)} hidden-open runs (bar 0)")
    if len(over) > 6:
        problems.append(f"{len(over)} over-flags (bar <=6)")
    if false_landed:
        problems.append(f"{len(false_landed)} false LANDED (bar 0)")
    if missed_landed:
        print(f"  LANDED misses (each needs a stated reason in out.md): "
              f"{sorted(r[0] for r in missed_landed)}")
    return problems


# --------------------------------------------------------------------------- cost

def fixture_config():
    """The committed cost fixture, its relative paths resolved: a kit copy carries it."""
    fixture = os.path.join(HERE, "fixtures", "cost")
    try:
        with open(os.path.join(fixture, "cfg.json"), encoding="utf-8") as fh:
            cfg = json.load(fh)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"cost fixture unreadable: {exc}")

    def resolve(value):
        return value if os.path.isabs(value) else os.path.join(fixture, value)
    for project in cfg.get("projects") or []:
        for key in ("manifests", "queue", "records"):
            if project.get(key):
                project[key] = resolve(project[key])
        project["workdirs"] = [resolve(one) for one in project.get("workdirs") or []]
    path = os.path.join(tempfile.mkdtemp(prefix="cost-fixture-"), "cfg.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh)
    return fixture, path


def test_cost(config, project, runs=3):
    """A frozen fixture's cold census cost; the live census is printed, never gated.

    The bar is on CPU (user+sys) because this box also runs other agents and wall time
    drifts with its load; the walls are printed so the latency is visible too. The gated
    input is `own/blind-spots/fixtures/cost/`, committed beside this test and addressed
    relative to the kit, so live growth (more runs, more sessions, a clone under an
    inquiry) cannot fail it (stage4-prep/decisions.md 9a). The live line is the growth
    signal: it is measured and printed, and no threshold is applied to it.
    """
    fixture, cfg = fixture_config()
    walls, cpus, lines, walked = [], [], [], []
    for _ in range(runs):
        rows, elapsed = run_census(cfg, "cost")
        walls.append(elapsed)
        cpus.append(run_census.last_cpu)
        lines.append(len(rows))
        walked.append(run_census.last_stats.get("files_walked", 0))
    live_lines, _live_elapsed = run_census(config, project)
    live_cpu = run_census.last_cpu
    live_walked = run_census.last_stats.get("files_walked", 0)
    best, best_cpu = min(walls), min(cpus)
    print(f"cost: {lines[-1]} lines, {walked[-1]} files walked, "
          f"walls {', '.join(f'{w:.2f}s' for w in walls)}; "
          f"CPU {', '.join(f'{c:.2f}s' for c in cpus)}; min wall {best:.2f}s, "
          f"min CPU {best_cpu:.2f}s (bar <= 3 s cold, fixture {fixture})")
    print(f"live: {len(live_lines)} lines, {live_walked} files walked, CPU {live_cpu:.2f}s")
    problems = []
    if len(set(walked)) != 1:
        problems.append(f"the fixture's walk is not deterministic: {sorted(set(walked))}")
    if best_cpu > 3.0:
        problems.append(f"census used {best_cpu:.2f}s CPU > 3.0s (min of {runs})")
    return problems


# --------------------------------------------------------------- reuse: plants and speed

def _inproc(argv, now=None):
    """census.main() in this process, with the clock optionally pinned to `now` (epoch ms).

    main() takes its one instant from census.now_ms(), so pinning it derives the whole
    census at a chosen instant -- the only way a plant can hold the clock still while the
    files stay as they are.
    """
    import contextlib
    import io
    buf, err = io.StringIO(), io.StringIO()
    saved = census.now_ms
    if now is not None:
        census.now_ms = lambda: now
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            try:
                code = census.main(list(argv))
            except SystemExit as exc:      # argparse refuses an unknown argument
                code = int(exc.code or 0) if isinstance(exc.code, int) else 2
                err.write(f"census.main exited {code}")
    finally:
        census.now_ms = saved
    return code, buf.getvalue(), err.getvalue()


def _rows(stdout):
    return [json.loads(line) for line in stdout.splitlines() if line.strip()]


def _meta_and_lines(rows):
    meta = next((r for r in rows if r.get("meta")), {})
    return meta, [r for r in rows if not r.get("meta")]


def _dispositions(rows):
    return {(r["kind"], str(r["id"])): r["disposition"] for r in rows}


def _evidence(rows):
    """(kind, id) -> the line's evidence and follow-ups: what a reader acts on."""
    return {(r["kind"], str(r["id"])): json.dumps(
        {k: v for k, v in r.items() if k not in ("as_of", "live")}, sort_keys=True)
        for r in rows}


def _fixture(root, t0):
    """A hermetic project whose every input is stable, with one clock rule of each kind.

    runs/aaaa0001  a running run whose session's last event is T0-30 s, holding an open
                   bash call that declares `timeout 600`; an earlier event 2 h before it
                   makes the observed max gap 2 h, so the silence budget is that gap plus
                   the margin, and the run is RUNNING at T0 and DIED past it
    runs/aaaa0002  a completed run, ended T0-2 h, whose report names the file it wrote
    queue.md       one hold gated on a date three days after T0
    records/       TASK-001, open, with no release
    repo/          a git repo holding the completed run's output and the corpus
    """
    import datetime
    utc = "%Y-%m-%dT%H:%M:%SZ"

    def at(ms):
        return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc)

    data = os.path.join(root, "data")
    work = os.path.join(root, "work")
    runs = os.path.join(data, "runs")
    records = os.path.join(data, "records")
    repo = os.path.join(data, "repo")
    for path in (runs, records, repo, work):
        os.makedirs(path, exist_ok=True)
    session = os.path.join(data, "session.jsonl")
    with open(session, "w", encoding="utf-8") as fh:
        for when, content in (
                (t0 - 2 * 3600_000, [{"type": "text", "text": "start"}]),
                (t0 - 30_000, [{"type": "toolCall", "id": "call_long", "name": "bash",
                                "arguments": {"command": "timeout 600 tail -f /dev/null",
                                              "timeout": 600}}])):
            fh.write(json.dumps({"type": "message", "timestamp": at(when).strftime(utc),
                                 "message": {"role": "assistant", "content": content}}) + "\n")
    with open(os.path.join(runs, "aaaa0001.optchat.json"), "w", encoding="utf-8") as fh:
        json.dump({"id": "aaaa0001", "title": "running run", "cwd": repo, "state": "running",
                   "started": at(t0 - 3 * 3600_000).strftime(utc), "sessionFile": session},
                  fh)
    with open(os.path.join(runs, "aaaa0002.optchat.json"), "w", encoding="utf-8") as fh:
        json.dump({"id": "aaaa0002", "title": "completed run", "cwd": repo,
                   "state": "completed", "started": at(t0 - 4 * 3600_000).strftime(utc),
                   "ended": at(t0 - 2 * 3600_000).strftime(utc),
                   "report": "Wrote docs/note.md and said it landed; next: it needs a "
                             "reader.\n"}, fh)
    with open(os.path.join(records, "task-001.json"), "w", encoding="utf-8") as fh:
        json.dump({"id": "TASK-001", "kind": "task", "title": "a task with no owner",
                   "status": "open"}, fh)
    queue = os.path.join(data, "queue.md")
    with open(queue, "w", encoding="utf-8") as fh:
        fh.write("# queue\n\n## holds\n\n"
                 "- TASK-001 requires: 2026-11-20 -> start the isolation steps\n")
    _git_init(repo)
    _commit(repo, "docs/note.md", "# note\n\nwritten by aaaa0002\n",
            at(t0 - 2 * 3600_000), message="write docs/note.md")
    config = {"projects": [{"name": "reuse", "manifests": runs, "queue": queue,
                            "records": records, "repos": [repo],
                            "corpus": [os.path.join(repo, "**", "*.md")],
                            "index_roots": [data], "window_hours": 72}]}
    config_path = os.path.join(root, "config.json")
    with open(config_path, "w", encoding="utf-8") as fh:
        json.dump(config, fh)
    return {"config": config_path, "runs": runs, "queue": queue, "records": records,
            "repo": repo, "work": work, "data": data, "session": session,
            "out": os.path.join(work, "prev.jsonl")}


def _argv(fx, *extra):
    return ["--config", fx["config"], "--project", "reuse", "--json",
            "--cache-dir", os.path.join(fx["work"], "cache"), *extra]


def test_reuse_plants():
    """M1: a stored result is never served after an input changed, and never expires early.

    Each plant is set up the same way: a cold run stores a result at a chosen instant, one
    input is then changed (or the clock is moved), and the reuse call must recompute and
    agree with a fresh run at the same instant. The four plants are the four ways a
    last-good cache would go wrong:
      (i)   a run manifest is rewritten after the stored result;
      (ii)  the clock passes valid_until while a RUNNING run holds an open 600 s tool call
            -> the fresh answer is DIED, the stored one says RUNNING;
      (iii) the release date in the queue passes -> HELD becomes RELEASED-NOT-STARTED;
      (iv)  a new commit lands in a repo the census reads.
    """
    import datetime
    failures = []
    root = tempfile.mkdtemp(prefix="blind-spots-reuse-")
    try:
        t0 = int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000)
        fx = _fixture(root, t0)
        out = fx["out"]

        def run(now, *extra):
            code, stdout, stderr = _inproc(_argv(fx, *extra), now=now)
            if code != 0:
                raise SystemExit(f"reuse fixture: the census exited {code}: {stderr[-400:]}")
            return _meta_and_lines(_rows(stdout))[0], stderr

        def store(now):
            """A cold run at `now`, written to the result the reuse calls read."""
            meta, stderr = run(now, "--out", out, "--no-cache")
            if not os.path.exists(out) or not os.path.exists(
                    os.path.join(fx["work"], "prev.meta.json")):
                raise SystemExit(f"reuse fixture: a cold --json --out run wrote no result "
                                 f"({stderr[-300:]})")
            return meta

        def fresh(now):
            meta, _stderr = run(now, "--no-write", "--no-cache")
            return meta

        def reuse(now):
            meta, stderr = run(now, "--out", out, "--reuse", out)
            return meta, stderr

        first = store(t0)
        for key in ("inputs", "valid_until", "valid_until_why", "lines_sha"):
            if key not in first:
                failures.append(f"reuse: the meta line has no {key}")
        until = census.parse_time(first.get("valid_until") or "")
        print(f"reuse: stored at {first.get('as_of')}, valid until {first.get('valid_until')} "
              f"({first.get('valid_until_why')}); "
              f"{len(first.get('inputs', {}).get('files', []))} file key(s), "
              f"{len(first.get('inputs', {}).get('dirs', []))} dir key(s), "
              f"{len(first.get('inputs', {}).get('repos', []))} repo key(s)")

        # the contract's first half: nothing changed and now < valid_until -> reuse
        _m, stderr = reuse(t0)
        if "reused" not in stderr:
            failures.append("reuse: with every input key equal and now < valid_until the "
                            f"stored result was not served: {stderr.strip()[-200:]}")
        # ... and no hidden TTL: one millisecond before valid_until still reuses
        if until:
            _m, stderr = reuse(until - 1)
            if "reused" not in stderr:
                failures.append("reuse: it stopped reusing before valid_until "
                                f"({first.get('valid_until')}): {stderr.strip()[-200:]}")

        def plant(label, store_at, reuse_at, act=None, want=None):
            """Store at `store_at`, change one thing, and check the reuse at `reuse_at`."""
            store(store_at)
            if act:
                act()
            meta, stderr = reuse(reuse_at)
            if "recomputed" not in stderr:
                failures.append(f"{label}: the stored result was served after the plant "
                                f"({stderr.strip()[-200:]})")
                return []
            code, stdout, err = _inproc(_argv(fx, "--no-write", "--no-cache"), now=reuse_at)
            fresh_lines = _meta_and_lines(_rows(stdout))[1]
            code, stdout, err = _inproc(_argv(fx, "--no-write", "--reuse", out), now=reuse_at)
            got_lines = _meta_and_lines(_rows(stdout))[1]
            got, wanted = _dispositions(got_lines), _dispositions(fresh_lines)
            if got != wanted:
                diff = {k: (wanted.get(k), got.get(k)) for k in set(got) | set(wanted)
                        if got.get(k) != wanted.get(k)}
                failures.append(f"{label}: dispositions differ from a fresh run at the "
                                f"same instant: {diff}")
            got_ev, want_ev = _evidence(got_lines), _evidence(fresh_lines)
            if got_ev != want_ev:
                diff = sorted(k for k in set(got_ev) | set(want_ev)
                              if got_ev.get(k) != want_ev.get(k))
                failures.append(f"{label}: lines differ from a fresh run (other than "
                                f"as_of/live): {diff}")
            if want:
                for kind_id, disposition in want.items():
                    if got.get(kind_id) != disposition:
                        failures.append(f"{label}: {kind_id} is {got.get(kind_id)}, "
                                        f"want {disposition}")
            print(f"{label}: recomputed ({stderr.strip().splitlines()[-1][:110] if stderr.strip() else '?'})"
                  f" and matched a fresh run at {census.iso(reuse_at)} "
                  f"({len(fresh_lines)} lines)")
            return got_lines

        # (i) a manifest touched after the stored result
        def touch_manifest():
            path = os.path.join(fx["runs"], "aaaa0002.optchat.json")
            with open(path, encoding="utf-8") as fh:
                rec = json.load(fh)
            rec["title"] = "completed run, retitled after the census was stored"
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(rec, fh)

        plant("M1 (i) manifest touched", t0, t0, touch_manifest)

        # (ii) the clock past valid_until, with a RUNNING run holding an open 600 s call
        if not until:
            failures.append("M1 (ii): the fixture has no valid_until to pass")
        else:
            past = until + 1
            lines = plant("M1 (ii) clock past valid_until", t0, past,
                          want={("run", "aaaa0001"): "DIED"})
            run_line = next((l for l in lines if l.get("id") == "aaaa0001"), None)
            if run_line is not None and run_line["disposition"] == "DIED":
                print(f"M1 (ii) silence: {run_line['evidence'][0]['why'][:100]}")

        # (iv) a new commit in a read repo
        def new_commit():
            _write(fx["repo"], "docs/later.md", "# later\n\nnew content\n",
                   datetime.datetime.fromtimestamp((t0 + 60_000) / 1000,
                                                   datetime.timezone.utc))
            _commit(fx["repo"], "docs/later.md", "# later\n\nnew content\n",
                    datetime.datetime.fromtimestamp((t0 + 60_000) / 1000,
                                                    datetime.timezone.utc),
                    message="add docs/later.md")

        plant("M1 (iv) new commit", t0, t0, new_commit)

        # (iii) the release date in the queue passes
        date_past = census.parse_time("2026-11-21T00:00:00Z")
        lines = plant("M1 (iii) release date passed", t0, date_past,
                      want={("hold", "queue:5"): "RELEASED-NOT-STARTED"})
        holds = [l for l in lines if l.get("kind") == "hold"]
        if not holds:
            failures.append("M1 (iii): the queue hold has no line")
        elif not any(h["disposition"] == "RELEASED-NOT-STARTED" for h in holds):
            failures.append("M1 (iii): past the release date the hold is "
                            f"{[h['disposition'] for h in holds]}, want RELEASED-NOT-STARTED")
        else:
            print(f"M1 (iii) release: the hold is RELEASED-NOT-STARTED "
                  f"({holds[0]['evidence'][-1]['why'][:80]})")
    except SystemExit as exc:
        failures.append(f"reuse: the fixture could not run: {exc}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    print(f"reuse plants: {'PASS' if not failures else 'FAIL'} ({len(failures)} problem(s))")
    return failures


def iso_delta(ms, other):
    return f"{(census.parse_time(other) - ms) / 1000:.3f}s"


def test_read_set_guard():
    """Every filesystem read in census.py goes through the read-set helpers.

    The read set is what makes reuse sound: a read that bypasses it is a file whose change
    no key would notice. This is a source check, not a behaviour check, so a read added
    later fails here before it can serve a stale result.
    """
    import ast

    def scan(source, name="<source>"):
        allowed = {
            # the read-set helpers: the one place a raw read may appear
            "read_stat", "read_present", "read_isdir", "read_isfile", "read_mtime",
            "read_mtime_ms", "read_size", "read_text", "read_bytes", "read_bytes_tail",
            "read_lines_tail", "read_glob", "_mtime_ns", "read_walk", "read_listdir",
            "note_programs", "program", "keys", "presence", "read_presence",
            # writers and the temp target a replay materialises for a check
            "write_atomic", "check_target_at", "flush", "_open",
            # the reuse check reads a stored result and the repos' HEADs; those are not
            # inputs of a derivation (a result may not be an input of itself)
            "plain_read", "plain_stat", "repo_identity", "inputs_changed", "load_previous",
            "reuse_result", "load_config", "stat",
            # git reads: Repo records HEAD and branch as its input key
            "__init__", "_first_commit_ms", "tree_at", "content_at", "contents_at",
            # the configured check is the one program the census runs
            "_run_check",
        }
        found = []

        def visit(node, funcs):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    visit(child, funcs + [child.name])
                    continue
                if isinstance(child, ast.Call):
                    fn = child.func
                    target = ""
                    if isinstance(fn, ast.Name):
                        target = fn.id
                    elif isinstance(fn, ast.Attribute):
                        chain = []
                        node2 = fn
                        while isinstance(node2, ast.Attribute):
                            chain.append(node2.attr)
                            node2 = node2.value
                        if isinstance(node2, ast.Name):
                            chain.append(node2.id)
                        target = ".".join(reversed(chain))
                    line = getattr(child, "lineno", 0)
                    outer = funcs[-1] if funcs else ""
                    if target == "open":
                        mode = ""
                        if len(child.args) > 1 and isinstance(child.args[1], ast.Constant):
                            mode = str(child.args[1].value)
                        for kw in child.keywords:
                            if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
                                mode = str(kw.value.value)
                        if not any(flag in mode for flag in "wax+"):
                            if outer not in allowed:
                                found.append((name, line, f"open({mode or 'r'}) in {outer}"))
                    elif target.startswith(("glob.glob", "glob.iglob", "os.walk",
                                            "os.listdir", "os.scandir", "os.stat",
                                            "os.lstat", "os.path.exists", "os.path.getmtime",
                                            "os.path.getsize", "os.path.isfile",
                                            "os.path.isdir", "subprocess.run",
                                            "subprocess.check_output")):
                        if outer not in allowed:
                            found.append((name, line, f"{target} in {outer}"))
                visit(child, funcs)

        tree = ast.parse(source)
        visit(tree, [])
        return found

    failures = []
    bait = ('import os\n'
            'def sneaky(path):\n'
            '    return open(path).read()\n'
            'def also():\n'
            '    return glob.glob("*.md")\n')
    caught = scan(bait, "<bait>")
    if len(caught) != 2:
        failures.append(f"the read-set guard does not catch a direct read: it found {caught}")
    with open(CENSUS, encoding="utf-8") as fh:
        source = fh.read()
    found = scan(source, "census.py")
    for name, line, what in found:
        failures.append(f"{name}:{line}: a direct read outside the read set ({what})")
    print(f"read set guard: {len(caught)} planted direct read(s) caught, "
          f"{len(found)} found in census.py, {'PASS' if not failures else 'FAIL'}")
    return failures


def _timed(cmd, cwd=None, env=None):
    """(rc, stdout, stderr, wall_s, cpu_s) for one subprocess."""
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    started = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, env=env)
    wall = time.time() - started
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    return proc.returncode, proc.stdout, proc.stderr, wall, cpu


def _pct(values, pct):
    values = sorted(values)
    if not values:
        return None
    k = max(1, int(round(pct / 100.0 * len(values) + 0.5)) - 1)
    return values[min(k, len(values) - 1)]


def test_reuse_speed(config, project="litmt", runs=6, attempts=14):
    """M2: warm reuse under 1 s, and a cold run with the content memo faster than without.

    Cold is measured on CPU as well as wall because this box runs other agents; the bar is
    the comparison between the two arms, interleaved, on the same host in the same minute.
    A warm run is only a warm run when its inputs held still: a live box appends to running
    agents' sessions every few seconds, so the test counts hits and names every miss
    instead of pretending a recompute is a warm run.
    """
    failures = []
    root = tempfile.mkdtemp(prefix="blind-spots-speed-")
    out = os.path.join(root, "census.jsonl")
    try:
        base = [sys.executable, CENSUS, "--config", config, "--project", project,
                "--out", out]
        off = dict(os.environ, CENSUS_MEMO="0")   # an env switch, so the arm runs anywhere
        no_cache, with_cache = [], []
        for _ in range(runs):
            rc, _o, err, wall, cpu = _timed(base + ["--json", "--no-write"], env=off)
            if rc != 0:
                return [f"M2: the census exited {rc}: {err[-200:]}"]
            no_cache.append((wall, cpu))
            rc, _o, err, wall, cpu = _timed(base + ["--json", "--no-write"])
            if rc != 0:
                return [f"M2: the census exited {rc}: {err[-200:]}"]
            with_cache.append((wall, cpu))
        cold = {
            "no memo wall": [w for w, _c in no_cache], "no memo cpu": [c for _w, c in no_cache],
            "memo wall": [w for w, _c in with_cache], "memo cpu": [c for _w, c in with_cache],
        }
        print("cold (6 each, interleaved): " + "; ".join(
            f"{name} p50 {_pct(vals, 50):.2f}s p95 {_pct(vals, 95):.2f}s"
            for name, vals in cold.items()))
        # CPU p50 is the bar (this box runs other agents and wall time drifts with its
        # load); the best wall is printed and gated too, because a user waits on wall.
        for metric, pick, label in (("cpu", _pct, "p50"), ("wall", min, "best")):
            faster = pick(cold[f"memo {metric}"], 50) if metric == "cpu" \
                else min(cold[f"memo {metric}"])
            slower = pick(cold[f"no memo {metric}"], 50) if metric == "cpu" \
                else min(cold[f"no memo {metric}"])
            print(f"cold {metric}: memo {label} {faster:.2f}s vs no memo {label} "
                  f"{slower:.2f}s")
            if faster is None or slower is None:
                failures.append(f"M2: no {metric} measurement")
            elif faster >= slower:
                failures.append(f"M2: a cold run with the content memo is not faster on "
                                f"{metric} ({label}): {faster:.2f}s vs {slower:.2f}s without")
        # one cold run writes the stored result the warm runs reuse
        rc, _o, err, _w, _c = _timed(base)
        if rc != 0:
            return failures + [f"M2: the census exited {rc}: {err[-200:]}"]
        hits, misses = [], []
        for i in range(attempts):
            rc, _o, err, wall, cpu = _timed(base + ["--reuse", out])
            if rc != 0:
                failures.append(f"M2: a reuse run exited {rc}: {err[-200:]}")
                break
            if "reused" in err:
                hits.append(wall)
            else:
                reason = next((line for line in err.splitlines() if "recomputed" in line), "")
                misses.append(reason.strip()[:120])
            if len(hits) >= runs:
                break
        print(f"warm: {len(hits)} hit(s) in {i + 1} attempt(s); "
              + (f"p50 {_pct(hits, 50):.2f}s p95 {_pct(hits, 95):.2f}s "
                 f"(bar p95 <= 1.0 s)" if hits else "no hit"))
        for reason in misses[:4]:
            print(f"  miss: {reason}")
        if len(hits) < runs:
            failures.append(f"M2: only {len(hits)} of {attempts} attempts could reuse (six "
                            f"needed); the inputs changed under every other attempt")
        elif _pct(hits, 95) > 1.0:
            failures.append(f"M2: a warm run took {_pct(hits, 95):.2f}s (p95), over 1.0 s")
        # a reused result must be exactly the stored one, and say so
        rc, stdout, err, _w, _c = _timed(base + ["--reuse", out, "--json"])
        if rc == 0 and "reused" in err:
            rows = _rows(stdout)
            meta, lines = _meta_and_lines(rows)
            with open(out, encoding="utf-8") as fh:
                stored = [json.loads(line) for line in fh if line.strip()]
            if _evidence(lines) != _evidence(stored):
                failures.append("M2: the reused --json result is not the stored result")
        print(f"speed: {'PASS' if not failures else 'FAIL'}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


def test_reuse_unchanged(config, project="litmt", instant="2026-11-17T16:47:34Z",
                         head_rev="229d050"):
    """M3: a cold run equals the census at HEAD, at the same instant, on dispositions.

    Both are replayed at one instant (--at), so the comparison is the code's, not the
    clock's: HEAD's census.py comes out of git history, runs beside the working copy, and
    the two are compared line by line and by disposition count.
    """
    failures = []
    root = tempfile.mkdtemp(prefix="blind-spots-m3-")
    try:
        head_src = subprocess.run(["git", "-C", HERE, "show",
                                   f"{head_rev}:own/blind-spots/census.py"],
                                  capture_output=True, text=True)
        if head_src.returncode != 0:
            return [f"M3: git show {head_rev}:own/blind-spots/census.py failed: "
                    f"{head_src.stderr.strip()[:200]}"]
        head_path = os.path.join(root, "census.py")
        with open(head_path, "w", encoding="utf-8") as fh:
            fh.write(head_src.stdout)
        argv = ["--config", config, "--project", project, "--at", instant, "--json",
                "--no-write"]

        def run(path, extra=()):
            rc, stdout, err, _w, _c = _timed([sys.executable, path, *argv, *extra],
                                             env=dict(os.environ, CENSUS_MEMO="0"))
            if rc != 0:
                raise SystemExit(f"M3: {path} exited {rc}: {err[-300:]}")
            return _meta_and_lines(_rows(stdout))[1]

        head = run(head_path)
        now = run(CENSUS)
        if _dispositions(head) != _dispositions(now):
            diff = {k: (_dispositions(head).get(k), _dispositions(now).get(k))
                    for k in set(_dispositions(head)) | set(_dispositions(now))
                    if _dispositions(head).get(k) != _dispositions(now).get(k)}
            failures.append(f"M3: dispositions differ from HEAD at {instant}: {diff}")
        if len(head) != len(now):
            failures.append(f"M3: HEAD has {len(head)} lines at {instant}, this census "
                            f"{len(now)}")
        counts_head = {}
        for line in head:
            counts_head[line["disposition"]] = counts_head.get(line["disposition"], 0) + 1
        counts_now = {}
        for line in now:
            counts_now[line["disposition"]] = counts_now.get(line["disposition"], 0) + 1
        if counts_head != counts_now:
            failures.append(f"M3: counts differ from HEAD: {counts_head} vs {counts_now}")
        print(f"unchanged: {len(now)} lines at {instant}, dispositions and counts equal to "
              f"HEAD {head_rev}: {sorted(counts_now.items())} "
              f"{'PASS' if not failures else 'FAIL'}")
    except SystemExit as exc:
        failures.append(f"M3: {exc}")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return failures


# --------------------------------------------------------------------------- main

def main(argv=None):
    parser = argparse.ArgumentParser(description="blind-spots census self-tests")
    parser.add_argument("--fixtures", action="store_true")
    parser.add_argument("--seed", nargs="?", const=SEED, default=None,
                        help="the stalled-seed corpus (bare flag: BLIND_SPOTS_SEED)")
    parser.add_argument("--key", nargs="?", const=KEY, default=None,
                        help="the answer-key corpus (bare flag: BLIND_SPOTS_KEY)")
    parser.add_argument("--cost", action="store_true")
    parser.add_argument("--index-role", action="store_true")
    parser.add_argument("--path-identity", action="store_true")
    parser.add_argument("--replay-paths", action="store_true")
    parser.add_argument("--replay-plan-docs", action="store_true")
    parser.add_argument("--replay-workdir", action="store_true")
    parser.add_argument("--replay-sources", action="store_true")
    parser.add_argument("--replay-inputs", action="store_true")
    parser.add_argument("--replay-records", nargs="?", const="", default=None,
                        help="a record store whose own history sets the replay instant "
                             "(bare flag: the project's `records` from the config)")
    parser.add_argument("--replay-queue", nargs="?", const="", default=None,
                        help="a queue whose own history must be read at T (bare flag: the "
                             "project's `queue` from the config)")
    parser.add_argument("--run-liveness", action="store_true",
                        help="an open tool call's declared timeout bounds a run's silence")
    parser.add_argument("--reuse-plants", action="store_true",
                        help="M1: a stored result is never served after an input changed")
    parser.add_argument("--reuse-speed", action="store_true",
                        help="M2: warm reuse under 1 s; a cold run faster with the memo")
    parser.add_argument("--reuse-unchanged", action="store_true",
                        help="M3: dispositions and counts equal to HEAD at the same instant")
    parser.add_argument("--read-set", action="store_true",
                        help="every filesystem read goes through the read-set helpers")
    parser.add_argument("--project", default="litmt")
    parser.add_argument("--config", default=os.path.expanduser("~/.pi/agent/blind-spots.json"))
    parser.add_argument("--key-at", default="2026-11-16T05:30Z")
    parser.add_argument("--seed-at", default="2026-11-16T06:00Z,2026-11-16T05:30Z")
    args = parser.parse_args(argv)
    everything = not (args.fixtures or args.seed or args.key or args.cost or
                      args.index_role or args.path_identity or args.replay_paths or
                      args.replay_plan_docs or args.replay_workdir or args.replay_sources or
                      args.replay_inputs or args.replay_records is not None or
                      args.replay_queue is not None or args.run_liveness or
                      args.reuse_plants or args.reuse_speed or args.reuse_unchanged or
                      args.read_set)
    problems = []
    seed = args.seed or SEED
    key = args.key or KEY
    if everything or args.fixtures:
        problems += test_fixtures()
    if (everything or args.seed) and seed:
        instants = [s for s in args.seed_at.split(",") if s]
        problems += test_seed(seed, args.config, args.project, instants)
    elif args.seed:
        problems.append("--seed needs a path (or BLIND_SPOTS_SEED); no corpus is baked in")
    elif everything:
        print("SKIPPED test_seed: no corpus (--seed PATH or BLIND_SPOTS_SEED)")
    if (everything or args.key) and key:
        problems += test_key(key, args.config, args.project, args.key_at)
    elif args.key:
        problems.append("--key needs a path (or BLIND_SPOTS_KEY); no corpus is baked in")
    elif everything:
        print("SKIPPED test_key: no corpus (--key PATH or BLIND_SPOTS_KEY)")
    if everything or args.cost:
        problems += test_cost(args.config, args.project)
    if everything or args.index_role:
        problems += test_index_role()
    if everything or args.path_identity:
        problems += test_path_identity()
    if everything or args.replay_paths:
        problems += test_replay_paths()
    if everything or args.replay_plan_docs:
        problems += test_replay_plan_docs()
    if everything or args.replay_workdir:
        problems += test_replay_workdir()
    if everything or args.replay_sources:
        problems += test_replay_sources()
    if everything or args.replay_inputs:
        problems += test_replay_inputs()
    if everything or args.run_liveness:
        problems += test_run_liveness()
    if everything or args.read_set:
        problems += test_read_set_guard()
    if everything or args.reuse_plants:
        problems += test_reuse_plants()
    if everything or args.reuse_speed:
        problems += test_reuse_speed(args.config, args.project)
    if everything or args.reuse_unchanged:
        problems += test_reuse_unchanged(args.config, args.project)
    if args.replay_queue is not None:
        queue_path = args.replay_queue
        if not queue_path:
            try:
                queue_path = str((census.load_config(args.config, args.project) or {})
                                 .get("queue") or "")
            except Exception as exc:
                problems.append(f"--replay-queue: the config has no usable project: {exc}")
                queue_path = ""
        problems += test_replay_queue(queue_path, args.config, args.project)
    if args.replay_records is not None:
        records_dir = args.replay_records
        if not records_dir:
            try:
                records_dir = str((census.load_config(args.config, args.project) or {})
                                  .get("records") or "")
            except Exception as exc:
                problems.append(f"--replay-records: the config has no usable project: {exc}")
                records_dir = ""
        if records_dir:
            problems += test_replay_records(records_dir, args.config, args.project)
        elif not records_dir:
            problems.append("--replay-records needs a path (the project config has no "
                            "`records`)")
    print()
    if problems:
        print("FAIL")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
