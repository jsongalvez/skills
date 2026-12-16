"""Offline Tier 1 only. No model transport or workspace code execution.

load_case(directory) reads trusted, evaluator-owned fixtures, separate from
the actor workspace. A custom check is Python (not sandboxed); only load one
with its independent reviewed SHA-256, never from the actor or a sibling file.
command_checks accepts only local 'test -f/-d/-s PATH', never a shell.
evaluate receives host-recorded traces, not self-reported model claims.
"""
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess


def parse_yaml(text):
    """A strict case.yaml subset: JSON, or indented maps/sequences with JSON
    flow values, single quoted strings, and plain scalar values. No tags/aliases.
    """
    def unique(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError(f"duplicate field: {key}")
            out[key] = value
        return out

    if text.strip().startswith("{"):
        return json.loads(text, object_pairs_hook=unique)
    lines = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        line = raw.lstrip(" ")
        indent = len(raw) - len(line)
        if line.startswith("- ") and re.match(r"[\w-]+:\s", line[2:]):
            lines.append((indent, "-"))
            indent, line = indent + 2, line[2:]
        lines.append((indent, line.rstrip()))

    def block(i, depth):
        seq = lines[i][1].startswith("-")
        out = []
        while i < len(lines) and lines[i][0] == depth:
            line = lines[i][1]
            key, _, raw = line.partition(":")
            if seq and (line == "-" or line.startswith("- ")):
                raw = line[1:]
            elif seq or not re.fullmatch(r"[\w-]+", key) or ":" not in line:
                raise ValueError(f"unsupported YAML at {line}")
            i += 1
            raw = raw.strip()
            if not raw:
                if i == len(lines) or lines[i][0] <= depth:
                    raise ValueError("missing indented block")
                value, i = block(i, lines[i][0])
            elif raw.startswith(("[", "{", '"')) or raw in ("null", "true", "false") or raw.isdecimal():
                value = json.loads(raw, object_pairs_hook=unique)
            elif raw.startswith("'") and raw.endswith("'"):
                value = raw[1:-1].replace("''", "'")
            elif raw.startswith(("!", "*", "&", "|", ">", "'", "\t")):
                raise ValueError(f"unsupported scalar: {raw}")
            else:
                value = raw
            out.append(value if seq else (key, value))
        return (out if seq else unique(out)), i

    if not lines or lines[0][0]:
        raise ValueError("expected case mapping")
    doc, end = block(0, 0)
    if end != len(lines):
        raise ValueError("inconsistent indentation")
    return doc


GROUPS = {
    "routing": {"must_open", "forbid_open"},
    "tool_trace": {"must_call_before_write", "must_call", "forbid_call"},
    "artifacts": {"files_exist", "file_regex", "command_checks"},
    "output_schema": {"must_match_regex", "forbid_regex"},
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def local(root, name):
    require(isinstance(name, str) and name.strip() and not Path(name).is_absolute()
            and ".." not in Path(name).parts, "expected relative artifact")
    path = root / name
    require(path.resolve() == path, "artifacts must not follow links")
    return path


def load_case(directory, *, trusted_check_sha256=None, tier2=False):
    root = Path(directory).resolve(strict=True)
    doc = parse_yaml(local(root, "case.yaml").read_text(encoding="utf8"))
    require(isinstance(doc, dict) and type(doc.get("schema_version")) is int and doc["schema_version"] == 2,
            "expected schema_version: 2")
    require(not doc.keys() - {"schema_version", "case_id", "assertions", "llm_judge", "custom_check"},
            "unsupported case fields")
    require(doc.get("case_id", root.name) == root.name, "case ID mismatch")
    if doc.get("llm_judge") is not None:
        raise ValueError("Tier-2 not implemented" if tier2 else "Tier-2 opt-in required")
    prompt = local(root, "prompt.md").read_text(encoding="utf8")
    workspace = local(root, "workspace")
    require(prompt.strip() and (not workspace.exists() or workspace.is_dir()), "invalid prompt or workspace")
    checks = local(root, "checks.py")
    custom = doc.get("custom_check", checks.exists())
    require(type(custom) is bool and custom == checks.is_file(), "custom_check requires matching checks.py")
    source = None
    if custom:
        raw = checks.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == trusted_check_sha256, "unverified checks.py")
        namespace = {}
        exec(compile(raw, "checks.py", "exec"), namespace)
        source = namespace.get("check")
        require(callable(source), "missing check(ctx)")
    assertions = doc.get("assertions", {})
    require(isinstance(assertions, dict) and assertions.keys() <= GROUPS.keys(), "unknown assertion group")
    for group, rules in assertions.items():
        require(isinstance(rules, dict) and rules and rules.keys() <= GROUPS[group], "unknown or empty group")
        for values in rules.values():
            require(isinstance(values, list) and values, "expected nonempty assertion list")
    require(assertions or custom, "no assertions")
    return dict(case_id=root.name, prompt=prompt, fixture_root=root, workspace=workspace if workspace.exists() else None,
                assertions=assertions, check=source, llm_judge=None)


def command_check(root, item):
    require(isinstance(item, dict) and item.keys() == {"cmd", "expect_exit"}, "invalid command check")
    args = shlex.split(item["cmd"]) if isinstance(item["cmd"], str) else item["cmd"]
    require(isinstance(args, list) and len(args) == 3 and args[0] == "test" and args[1] in ("-f", "-d", "-s")
            and type(item["expect_exit"]) is int and item["expect_exit"] in (0, 1), "unsupported command")
    target = local(root, args[2])
    return subprocess.run(["/usr/bin/test", args[1], str(target)], env={}, timeout=5,
                          stdin=subprocess.DEVNULL).returncode == item["expect_exit"]


def evaluate(case, *, output, exposure_log=None, tool_calls=None, workspace=None, files=None):
    """files maps arm-relative skill paths to frozen bytes. Trace entries use native v1's
    joined read-result shape. A write is a canonical write/edit/delete or writes=true.
    Tool arguments are matched as sorted JSON. Inputs remain inert data.
    workspace is the host-observed output directory, separate from evaluator
    fixtures. Artifact assertions require it, even when a seed exists.
    """
    rules, checks = case["assertions"], []
    root = Path(workspace).resolve() if workspace is not None else None
    require("artifacts" not in rules or root is not None, "missing observed workspace")
    if root is not None:
        fixture = case["fixture_root"]
        require(root.is_dir(), "missing observed workspace directory")
        require(not root.is_relative_to(fixture) and not fixture.is_relative_to(root),
                "observed workspace must be separate from the evaluator fixture")

    def record(name, ok, reason=""):
        checks.append(dict(assertion=name, passed=bool(ok), reason=reason))

    if "routing" in rules:
        require(isinstance(exposure_log, list) and isinstance(files, dict), "missing host exposure evidence")
        delivered, seen = set(), set()
        for event in exposure_log:
            eid, path, kind = event["id"], event["path"], event["kind"]
            require(isinstance(eid, str) and eid.strip() and eid not in seen and kind in ("read", "inject"),
                    "invalid or duplicate exposure")
            seen.add(eid)
            if event["result"] == "blocked":
                require(event["sha256"] is None, "inconsistent denied read")
                continue
            require(event["result"] == "ok" and path in files and
                    hashlib.sha256(files[path]).hexdigest() == event["sha256"], "unverified exposure")
            match = re.fullmatch(r"own/([^/]+)/SKILL\.md", path)
            if kind == "read" and match:
                delivered.add(match[1])
        for key, names in rules["routing"].items():
            for name in names:
                require(isinstance(name, str) and name.strip(), "invalid skill")
                record(key, (name in delivered) == (key == "must_open"))

    if "tool_trace" in rules:
        require(isinstance(tool_calls, list), "missing tool trace")
        for call in tool_calls:
            require(isinstance(call["tool"], str) and call["tool"] and "args" in call
                    and type(call.get("writes", False)) is bool,
                    "malformed tool call")
        first_write = next((i for i, c in enumerate(tool_calls)
                            if c.get("writes") or c["tool"].lower() in ("write", "edit", "delete", "write_file")),
                           len(tool_calls))
        for key, items in rules["tool_trace"].items():
            for item in items:
                item = {"tool": item} if isinstance(item, str) else item
                require(isinstance(item, dict) and item.keys() in ({"tool"}, {"tool", "arg_regex"})
                        and isinstance(item["tool"], str) and item["tool"], "invalid tool assertion")
                pattern = re.compile(item.get("arg_regex", ""))
                limit = first_write if key == "must_call_before_write" else len(tool_calls)
                found = any(c["tool"] == item["tool"] and pattern.search(json.dumps(c["args"], sort_keys=True))
                            for c in tool_calls[:limit])
                record(key, found != (key == "forbid_call"))

    if "artifacts" in rules:
        for key, items in rules["artifacts"].items():
            for item in items:
                if key == "files_exist":
                    ok = local(root, item).is_file()
                elif key == "file_regex":
                    require(isinstance(item, dict) and item.keys() == {"path", "matches"}, "invalid file regex")
                    path = local(root, item["path"])
                    ok = path.is_file() and re.search(item["matches"], path.read_text(encoding="utf8"))
                else:
                    ok = command_check(root, item)
                record(key, ok)

    require(isinstance(output, str), "expected output text")
    for key, patterns in rules.get("output_schema", {}).items():
        for pattern in patterns:
            require(isinstance(pattern, str) and pattern, "expected regex")
            record(key, bool(re.search(pattern, output)) == (key == "must_match_regex"))
    if case["check"] is not None:
        result = case["check"](dict(output=output, exposure_log=exposure_log,
                                         tool_calls=tool_calls, workspace=root, prompt=case["prompt"]))
        require(type(result) is tuple and len(result) == 2 and type(result[0]) is bool
                and isinstance(result[1], str), "expected check(ctx) -> (bool, str)")
        record("custom_check", *result)
    require(checks, "empty evaluation")
    return dict(case_id=case["case_id"], verdict="PASS" if all(c["passed"] for c in checks) else "FAIL",
                checks=checks, llm_calls=0, cost_basis="deterministic", g72_override=False, cost_normalized_usd=0)
