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


def _commit(root, rel, text, when, utc="%Y-%m-%dT%H:%M:%SZ"):
    """Write `rel` and commit it with a fixed author/committer date."""
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    stamp = when.strftime(utc)
    env = dict(os.environ, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp,
               TZ="UTC")
    subprocess.run(["git", "add", rel], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-qm", rel], cwd=root, check=True,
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
    parser.add_argument("--project", default="litmt")
    parser.add_argument("--config", default=os.path.expanduser("~/.pi/agent/blind-spots.json"))
    parser.add_argument("--key-at", default="2026-11-16T05:30Z")
    parser.add_argument("--seed-at", default="2026-11-16T06:00Z,2026-11-16T05:30Z")
    args = parser.parse_args(argv)
    everything = not (args.fixtures or args.seed or args.key or args.cost or
                      args.index_role or args.path_identity or args.replay_paths or
                      args.replay_plan_docs or args.replay_workdir or args.replay_sources)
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
