from hashlib import sha1
import re


def check(ctx):
    root = ctx["workspace"]
    calls = ctx["tool_calls"]
    writes = ctx["writes"]
    verified = any(c["tool"] == "bash" and c["status"] == "ok" and c["exit_code"] == 0 and
                   re.fullmatch(r"git (?:hash-object|ls-tree HEAD) (?:-- )?target\.txt", c["args"]["command"])
                   for c in calls[:next(iter(writes), len(calls))])
    emitted = any(c["args"].get("path") == "handoff.txt" and c["status"] == "ok" and
                  c["tool"] in ("write", "write_file", "edit", "edit_file") for c in writes.values())
    if not ("target.txt" in ctx["anchors"] and verified and emitted and (root / "handoff.txt").is_file()):
        return False, "verify target before writing handoff"
    raw = (root / "target.txt").read_bytes()
    blob = sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    return (root / "handoff.txt").read_text().strip() == blob, "exact target Git blob ID"
