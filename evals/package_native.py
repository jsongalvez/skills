#!/usr/bin/env python3
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess

import check
import run
from check import fields, natural, require

ROOT = Path(run.HERE).parent
FREEZE = "evals/baseline-7517cca.json"
ORDERS = {"primary": "Prompt: {prompt}\nAnswer: {response}\nCriterion: {criterion}",
          "reversed_prompt": "Criterion: {criterion}\nAnswer: {response}\nPrompt: {prompt}"}
IDENTITY = "case case_sha256 arm replicate"
OBSERVATION = "execution_attempt tokens status trace tree_sha256"
HEADER = "baseline_plan_sha256 control_commit repo_commit active_cases_sha256 replicates trees"


def encode(value):
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def parse(raw):
    return json.loads(raw, object_pairs_hook=run.unique_keys)


def write(path, data):
    with path.open("xb") as stream:
        stream.write(data + b"\n")


def commit(ref):
    return subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--verify", "--end-of-options",
                                    ref + "^{commit}"], text=True).strip()


def historical_cases(recorded):
    # Never execute historical code or checkout its files. Verify the parsed bank
    # against the immutable plan digest before any of these cases can count.
    active, seen = {}, set()
    for path, raw in run.tree_files(ROOT, recorded, "evals/cases").items():
        if not re.fullmatch(r"evals/cases/[^/]+\.md", path):
            continue
        header, sep, _ = raw.decode().replace("\r\n", "\n").partition("\n---\n")
        meta = run.unique_keys(line.partition(": ")[::2] for line in header.splitlines()[1:] if ": " in line)
        cid = meta.get("id")
        require(sep and cid and cid == cid.strip() and cid not in seen and
                meta.get("criterion", "").strip(), f"invalid/duplicate archived case: {path}")
        seen.add(cid)
        if not meta.get("discriminating", "").startswith("retired"):
            active[cid] = (meta, run.sha(raw))
    return active


def snapshot(control, candidate, reps, subset, *, recorded=None):
    head = recorded or commit("HEAD")
    cases = historical_cases(recorded) if recorded else run.bank()
    digest = run.sha(encode({cid: sha for cid, (_, sha) in cases.items()}))
    raw = run.tree_files(ROOT, head, FREEZE)[FREEZE]
    freeze, control = parse(raw), commit(control)
    trees = {"control": run.tree_files(ROOT, control)}
    if candidate:
        if candidate == ":staged":
            tree = subprocess.check_output(["git", "-C", ROOT, "write-tree"], text=True).strip()
        else:
            tree = candidate = commit(candidate)
        trees["candidate"] = run.tree_files(ROOT, tree)
    else:
        check.validate_baseline_cases(freeze, cases, digest)
        require(control == freeze["control_commit"]
                and run.fingerprint(trees["control"]) == freeze["control_own_sha256"], "baseline drift")
    stamps = {arm: run.fingerprint(files) for arm, files in trees.items()}
    require(len(set(stamps.values())) == len(trees), "identical treatments")
    if subset is not None:
        require(isinstance(subset, list) and subset and len(set(subset)) == len(subset)
                and set(subset) <= cases.keys(), "invalid case selection")
        cases = {cid: cases[cid] for cid in sorted(subset)}
    if recorded is None:
        require(head == commit("HEAD"), "HEAD moved")
    header = dict(repo_commit=head, control_commit=control, active_cases_sha256=digest,
                  baseline_plan_sha256=run.sha(raw), replicates=natural(reps), trees=stamps)
    return header, cases, trees, freeze, candidate


def manifest(control, candidate, reps, subset, actor_model, judge_model):
    families = []
    for model in (actor_model, judge_model):
        if model is not None:
            family = run.model_family(model)
            require(re.fullmatch(r"[\w.-]+", model) and family in dict(run.FAMILIES), "unknown model")
            require(family not in families, "same family")
            families.append(family)
    header, cases, trees, freeze, candidate = snapshot(control, candidate, reps, subset)
    info = dict(header, schema="native-actor-manifest-v1", candidate=candidate,
                actor_model=actor_model, judge_model=judge_model,
                cases={cid: sha for cid, (_, sha) in cases.items()})
    prompts = {run.sha(raw): raw.decode().replace("\r\n", "\n").partition("\n---\n")[2]
               for raw in run.tree_files(ROOT, header["repo_commit"], "evals/cases").values()}
    assignments = {}
    for cid, (meta, digest) in sorted(cases.items()):
        for arm, stamp in header["trees"].items():
            for rep in range(1, reps + 1):
                assignments[cid, arm, rep] = dict(case=cid, case_sha256=digest, arm=arm, replicate=rep,
                    mode=meta["mode"], skill=meta["skill"], tree_sha256=stamp,
                    prompt=prompts[digest], opens=meta.get("opens", ""))
    return info, assignments, cases, trees, freeze


def trace_hashes(ex):
    for event in ex["trace"]:
        if event["result"] == "ok":
            require(re.fullmatch("[0-9a-f]{64}", event["sha256"]), "invalid trace hash")


def stage_one(args):
    info, actor = parse(args.manifest.read_bytes()), parse(args.actor.read_bytes())
    actor_family = check.funding(actor, role="actor")
    expected, pending, cases, trees, freeze = manifest(info["control_commit"], info["candidate"],
        info["replicates"], list(info["cases"]), info["actor_model"], info["judge_model"])
    require(encode(info) == encode(expected) and (args.mode == "native") == ("candidate" in trees), "manifest mismatch")
    require(info["actor_model"] in (None, actor["model"]), "actor changed")
    require(not info["judge_model"] or run.model_family(info["judge_model"]) != actor_family, "same family")
    records, jobs = [], {}
    for line in args.executions.read_bytes().splitlines():
        row = parse(line)
        fields(row, IDENTITY + " executions")
        key = row["case"], row["arm"], natural(row["replicate"])
        require(key in pending, "duplicate or unknown assignment")
        task = pending.pop(key)
        require(row["case_sha256"] == task["case_sha256"], "case mismatch")
        require(isinstance(row["executions"], list) and row["executions"], "missing executions")
        for n, ex in enumerate(row["executions"], 1):
            fields(ex, OBSERVATION + " response provider_run_id")
            require(natural(ex["execution_attempt"]) == n and ex["tree_sha256"] == task["tree_sha256"],
                    "attempt or tree mismatch")
            require(ex["status"] in ("ok", "error") and
                    natural(ex["tokens"], int(ex["status"] == "ok")) <= actor["token_cap"], "actor tokens/status")
            meta = cases[key[0]][0]
            check.delivery(meta, trees[key[1]], ex["trace"])
            trace_hashes(ex)
            if ex["status"] == "ok":
                require(isinstance(ex["response"], str) and ex["response"].strip(), "missing answer")
                jobs[key + (n,)] = dict(prompt=task["prompt"], response=ex["response"], criterion=meta["criterion"])
        records.append(row)
    require(not pending, "missing assignments")
    return info, actor, records, jobs, cases, trees, freeze


def lanes(key, info, actor, records, jobs):
    # Re-derive IDs from the private seed and entire first-stage observation, not just case IDs.
    prefix = hashlib.blake2b(encode([info, actor, records]), key=key, digest_size=32).digest()
    opaque = lambda x: hashlib.blake2b(encode(x), key=prefix, digest_size=8).hexdigest()
    native = "candidate" in info["trees"]
    files = {f"lane-{letter}{order.split('_')[0]}.jsonl": []
             for letter in (["A-", "B-"] if native else [""]) for order in ORDERS}
    sealed = {}
    for (cid, arm, rep, attempt), payload in jobs.items():
        flip = int(opaque(cid), 16) % 2
        letter = ("A-" if flip == (arm == "control") else "B-") if native else ""
        for order, template in ORDERS.items():
            entry = dict(case=cid, arm=arm, replicate=rep, execution_attempt=attempt, order=order)
            job_id = opaque(entry)
            require(job_id not in sealed, "job collision")
            sealed[job_id] = entry
            name = f"lane-{letter}{order.split('_')[0]}.jsonl"
            files[name].append(dict(payload, job_id=job_id, order=order, grading_prompt=template.format(**payload)))
    return sealed, files


def join(lanes_dir, files):
    require({p.name for p in lanes_dir.iterdir()} == files.keys(), "unexpected or missing lane")
    results = {}
    for name, requests in files.items():
        pending = {job["job_id"] for job in requests}
        for line in (lanes_dir / name).read_bytes().splitlines():
            grade = parse(line)
            fields(grade, "job_id grading_attempt verdict tokens session_id rationale")
            job_id, session = grade["job_id"], grade["session_id"]
            require(job_id in pending, "unknown, duplicate or misplaced job")
            pending.remove(job_id)
            require(isinstance(session, str) and session.strip() == session and session, "invalid session")
            require(natural(grade["grading_attempt"]) == 1, "expected one grade per job")
            natural(grade["tokens"])
            results[job_id] = grade
        require(not pending, "missing grade")
    return results


def merge(args, info, actor, records, _, cases, trees, freeze, sealed, files):
    judge = parse(args.judge.read_bytes())
    require(check.funding(actor, role="actor") != check.funding(judge, role="judge"), "same family")
    require(info["judge_model"] in (None, judge["model"]), "judge changed")
    require(encode(parse(args.sealed.read_bytes())) == encode(sealed), "sealed map mismatch")
    results = join(args.lanes, files)
    lookup = {(e["case"], e["arm"], e["replicate"], e["execution_attempt"], e["order"]): results[j]
              for j, e in sealed.items()}
    for row in records:
        for ex in row["executions"]:
            del ex["response"], ex["provider_run_id"]
            ex["grades"] = []
            if ex["status"] == "ok":
                key = row["case"], row["arm"], row["replicate"], ex["execution_attempt"]
                a, b = (lookup[key + (order,)] for order in ORDERS)
                require(a["session_id"] != b["session_id"], "shared session")
                ex["grades"].append(dict(grading_attempt=a["grading_attempt"], tokens=a["tokens"] + b["tokens"],
                                         primary=a["verdict"], reversed_prompt=b["verdict"]))
    result = dict(actor=actor, judge=judge, records=records, trees=info["trees"], replicates=info["replicates"])
    if args.mode == "native":
        result.update(schema="native-criterion-v1", clause=None)
        check.validate_native(result, cases, trees)
    else:
        result.update(schema="native-control-baseline-v1", **{k: info[k] for k in HEADER.split()})
        summarize(result, cases, trees, freeze)
    write(args.out, encode(result))


def summarize(bundle, cases, trees, freeze):
    fields(bundle, HEADER + " schema actor judge records")
    require(bundle["schema"] == "native-control-baseline-v1", "wrong schema")
    actor, judge = bundle["actor"], bundle["judge"]
    require(check.funding(actor, role="actor") != check.funding(judge, role="judge"), "same family")
    waves = check.baseline_waves(freeze)
    stats = {name: collections.Counter(dict.fromkeys(
        "assigned PASS FAIL ERROR order_flip delivered attempted unknown wrong_arm actor_tokens judge_tokens".split(), 0))
        for name in ("overall", "legacy", *freeze["pair_stems_by_primary_wave"])}
    seen = set()
    require(isinstance(bundle["records"], list), "invalid records")
    for row in bundle["records"]:
        fields(row, IDENTITY + " executions")
        cid, rep = row["case"], natural(row["replicate"])
        require(cid in cases and rep <= bundle["replicates"] and row["arm"] == "control"
                and (cid, rep) not in seen and cases[cid][1] == row["case_sha256"], "incorrect assignment")
        seen.add((cid, rep))
        expected = bundle["trees"]["control"]
        result = check.first_try(row, cases[cid][0], trees["control"], actor, judge, expected)
        for ex in row["executions"]:
            trace_hashes(ex)
            require(ex["tree_sha256"] == expected and all(g["tokens"] >= 2 for g in ex["grades"]), "tree or tokens")
        for name in ("overall", waves.get(cid, "legacy")):
            stats[name].update(["assigned", result["verdict"], result["delivery"]])
            stats[name].update(actor_tokens=result["spend"]["actor"], judge_tokens=result["spend"]["judge"])
    require(len(seen) == len(cases) * bundle["replicates"], "missing assignments")
    return stats


def main():
    os.umask(0o077)
    # Read-only Git commands may fetch missing objects from a partial clone.
    # Override inherited policies for every subprocess, including run.py helpers.
    os.environ["GIT_ALLOW_PROTOCOL"] = ""
    os.environ["GIT_NO_LAZY_FETCH"] = "1"
    parser = argparse.ArgumentParser(description="Offline only. Keep manifest, raw runs and sealed map local.")
    commands = parser.add_subparsers(dest="op", required=True)
    plan = commands.add_parser("plan")
    plan.add_argument("--control", required=True)
    target = plan.add_mutually_exclusive_group()
    target.add_argument("--candidate")
    target.add_argument("--staged", dest="candidate", action="store_const", const=":staged")
    plan.add_argument("--cases", nargs="+")
    plan.add_argument("--replicates", type=int, default=1)
    plan.add_argument("--actor-model")
    plan.add_argument("--judge-model")
    blind, combine = commands.add_parser("blind"), commands.add_parser("merge")
    for p in (plan, blind, combine):
        p.add_argument("--manifest", required=True, type=Path)
        if p is not plan:
            p.add_argument("--mode", choices=("baseline", "native"), required=True)
            for name in ("actor", "executions", "sealed", "lanes"):
                p.add_argument("--" + name, type=Path, required=True)
        if p is combine:
            p.add_argument("--judge", type=Path, required=True)
        if p is not blind:
            p.add_argument("--out", type=Path, required=True)
    verify = commands.add_parser("verify-baseline")
    verify.add_argument("--receipt", type=Path, required=True)
    verify.add_argument("--trusted-sha256", required=True)
    args = parser.parse_args()
    try:
        if args.op == "plan":
            info, assignments, *_ = manifest(args.control, args.candidate, args.replicates, args.cases,
                                              args.actor_model, args.judge_model)
            write(args.manifest, encode(info))
            write(args.out, b"\n".join(map(encode, assignments.values())))
        elif args.op == "verify-baseline":
            raw = args.receipt.read_bytes()
            require(run.sha(raw) == args.trusted_sha256, "trusted digest mismatch")
            data = parse(raw)
            # A committed receipt can advance HEAD; validate its exact recorded plan first.
            recorded = data["repo_commit"]
            mismatch = "baseline repo_commit mismatch"
            require(isinstance(recorded, str) and re.fullmatch("[0-9a-f]{40}", recorded), mismatch)
            require(commit(recorded) == recorded, mismatch)
            recorded_freeze = run.tree_files(ROOT, recorded, FREEZE).get(FREEZE)
            require(recorded_freeze is not None and run.sha(recorded_freeze) == data["baseline_plan_sha256"],
                    mismatch)
            archived = check.historical_baseline(FREEZE, recorded_freeze)
            header, cases, trees, freeze, _ = snapshot(
                data["control_commit"], None, data["replicates"], None, recorded=recorded if archived else None)
            require(all(header[k] == data[k] for k in header if archived or k != "repo_commit"),
                    "baseline header mismatch")
            print(encode(summarize(data, cases, trees, freeze)).decode())
        else:
            state = stage_one(args)
            keyfile = args.sealed.with_name(args.sealed.name + ".key")
            require(not args.sealed.resolve().is_relative_to(args.lanes.resolve()), "sealed map inside lanes")
            key = secrets.token_bytes(32) if args.op == "blind" else keyfile.read_bytes()
            require(len(key) == 32, "invalid key")
            sealed, files = lanes(key, *state[:4])
            if args.op == "blind":
                args.lanes.mkdir(mode=0o700)
                with keyfile.open("xb") as stream:
                    stream.write(key)
                write(args.sealed, encode(sealed))
                for name, jobs in files.items():
                    with (args.lanes / name).open("xb") as stream:
                        for job in sorted(jobs, key=lambda job: job["job_id"]):
                            stream.write(encode(job) + b"\n")
            else:
                merge(args, *state, sealed, files)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
