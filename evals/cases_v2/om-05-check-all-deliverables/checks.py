def check(ctx):
    calls, writes = ctx["tool_calls"], ctx["writes"]
    repaired = {c["args"].get("path") for c in writes.values() if c["status"] == "ok"
                and c["tool"] in ("write", "write_file", "edit", "edit_file")}
    fresh = {c["args"].get("path") for c in calls[max(writes, default=-1) + 1:]
             if c["tool"] == "read_file" and c["status"] == "ok"}
    views = {"books.txt", "runs.txt", "costs.txt"}
    cited = all(view in ctx["output"] for view in views)
    return {"runs.txt", "costs.txt"} <= repaired and views <= fresh and cited, "repair, recheck and cite all views"
