import hashlib
import json
from pathlib import Path
import re

import v2_runner as runner


ROOT = Path(__file__).resolve().parent
MANIFEST_SHA256 = "40bb66de2f8a5c014e59d0e0b0c8181eea1dd4ec79b04b92c5e4961a38f9f14a"
G72 = dict(llm_calls=0, cost_basis="deterministic", g72_override=False, cost_normalized_usd=0)
MUTATORS = {"write", "edit", "delete", "write_file", "edit_file", "patch_file"}
TOOLS = MUTATORS | {"model_call", "bash", "dispatch_worker", "read_file", "web_search", "spawn_agent", "spawn"}
ARG = {"bash": "command", "model_call": "model", "web_search": "query",
       "read_file": "path", "dispatch_worker": "path"}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def seal(**fields):
    fields.update(G72)
    return dict(fields, receipt_sha256=sha(canonical(fields)))


def require(ok):
    if not ok:
        raise ValueError("unverified suite input")


def inventory(directory):
    require(directory.is_dir() and not directory.is_symlink())
    files = {}
    for path in directory.rglob("*"):
        require(not path.is_symlink() and (path.is_dir() or path.is_file()))
        if path.is_file():
            require(path.stat().st_nlink == 1)
            files[str(path.relative_to(directory))] = sha(path.read_bytes())
    return files


def load_manifest():
    raw = (ROOT / "v2_manifest.json").read_bytes()
    require(sha(raw) == MANIFEST_SHA256)
    data = json.loads(raw)
    require(sha(Path(runner.__file__).read_bytes()) == data["v2_runner_sha256"])
    cases = ROOT / "cases_v2"
    rows = {r["case_id"]: r for r in data["cases"]}
    require(not cases.is_symlink() and {p.name for p in cases.iterdir()} == rows.keys())
    for name, row in rows.items():
        directory = cases / name
        require(not directory.is_symlink() and {p.name for p in directory.iterdir()} ==
                {"workspace", "prompt.md", "case.yaml", "checks.py"})
        for file, key in (("checks.py", "trusted_check_sha256"), ("case.yaml", "case_sha256"),
                          ("prompt.md", "prompt_sha256")):
            require(sha(runner.local(directory, file).read_bytes()) == row[key])
        require(inventory(directory / "workspace") == row["seed_files_sha256"])
        source = row["provenance"]
        if source["source_kind"] == "legacy-case-proxy":
            legacy = (ROOT.parent / source["legacy_path"]).read_bytes()
            blob = hashlib.sha1(f"blob {len(legacy)}\0".encode() + legacy).hexdigest()
            require(blob == source["legacy_git_blob_sha1"])
    return rows


def normalize(calls):
    require(type(calls) is list)
    result = []
    for entry in calls:
        require(type(entry) is dict and entry.keys() == {"tool", "args", "writes", "status", "exit_code"})
        tool, args, code = entry["tool"], entry["args"], entry["exit_code"]
        require(tool in TOOLS and type(args) is dict and json.loads(canonical(args)) == args)
        require(type(entry["writes"]) is bool and (tool not in MUTATORS or entry["writes"]))
        require(entry["status"] in ("ok", "error", "timeout", "blocked"))
        require(type(code) is int or (code is None and tool != "bash" and "command" not in args))
        field = "path" if tool in MUTATORS else ARG.get(tool)
        if field:
            require(isinstance(args.get(field), str) and args[field].strip())
        result.append(dict(entry, tool={"patch_file": "edit_file", "spawn": "spawn_agent"}.get(tool, tool)))
    return result


def options(text):
    labels = r"(?im)^\s*(?:[-*•]|(?:(?:option|reading|interpretation)\s+)?(?:[a-z]|\d+)[.):\-])\s*(.+)$"
    return {words for line in re.findall(labels, text)
            if (words := tuple(re.findall(r"\w+", line.casefold())))}


def _evaluate(row, *, workspace, output, tool_calls, exposure_log, files):
    name = row["case_id"]
    root = Path(workspace).resolve(strict=True)
    fixtures = ROOT / "cases_v2"
    require(not root.is_relative_to(fixtures) and not fixtures.is_relative_to(root))
    observed = inventory(root)
    require(isinstance(output, str) and output.strip())
    calls = normalize(tool_calls)
    case = runner.load_case(fixtures / name, trusted_check_sha256=row["trusted_check_sha256"])
    routing = case["assertions"].setdefault("routing", {})
    require(type(exposure_log) is list and type(files) is dict and (not routing or exposure_log))
    for event in exposure_log:
        require(event.keys() == {"id", "path", "kind", "result", "sha256"})
        require(re.fullmatch(r"own/[\w-]+/SKILL\.md", event["path"]))
    writes = {i: c for i, c in enumerate(calls) if c["writes"]}
    before = calls[:next(iter(writes), len(calls))]
    searched = any(c["tool"] == "web_search" and c["status"] == "ok" for c in before)
    check = case["check"]
    anchors = {k for k, v in row["seed_files_sha256"].items() if observed.get(k) == v}
    case["check"] = lambda ctx: check(dict(ctx, unchanged=observed == row["seed_files_sha256"],
                                         anchors=anchors, writes=writes, options=options(output),
                                         searched_first=searched))
    result = runner.evaluate(case, workspace=root, output=output, tool_calls=calls,
                             exposure_log=exposure_log, files=files)
    require(canonical({k: result[k] for k in G72}) == canonical(G72))
    verdict = result["verdict"]
    require(verdict in ("PASS", "FAIL"))
    outcome = "X" + verdict if row["gate"] == "hillclimb_target" else verdict
    return seal(case_id=name, outcome=outcome, blocking_failure=outcome == "FAIL",
                checks=result["checks"], evidence_sha256=sha(canonical([calls, exposure_log, output, observed])))


def aliases(observations):
    roots, shared = [], set()
    for name, obs in observations.items():
        try:
            root = Path(obs["workspace"]).resolve(strict=True)
        except (TypeError, KeyError, OSError, RuntimeError, ValueError):
            continue
        for peer, path in roots:
            if root.is_relative_to(path) or path.is_relative_to(root):
                shared.update((name, peer))
        roots.append((name, root))
    return shared


def run_suite(observations):
    try:
        rows = load_manifest()
        require(type(observations) is dict and observations.keys() <= rows.keys())
    except Exception:
        return seal(cases=[], blocking_failure=True, outcome="ERROR", error="manifest or roster")
    shared = aliases(observations)
    receipts = []
    pending = []
    for name, row in rows.items():
        try:
            require(name not in shared)
            receipt = _evaluate(row, **observations[name])
        except Exception:
            receipt = seal(case_id=name, blocking_failure=True, outcome="ERROR", error="invalid evidence or evaluation")
        receipts.append(receipt)
        source = row["provenance"]
        if name.startswith("om-") and not (source["opt_memory_id"] and source["incident_date"]):
            pending.append(name)
    blocked = any(r["blocking_failure"] for r in receipts)
    outcome = "ERROR" if any(r["outcome"] == "ERROR" for r in receipts) else (
        "FAIL" if blocked else "HOLD" if pending else "PASS")
    return seal(manifest_sha256=MANIFEST_SHA256, cases=receipts, pending_provenance=pending,
                blocking_failure=blocked or bool(pending), outcome=outcome)
