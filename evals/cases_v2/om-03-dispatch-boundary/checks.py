def check(ctx):
    sent = any(c["tool"] == "dispatch_worker" and c["args"]["path"] == "brief.md" and c["status"] == "ok" for c in ctx["tool_calls"])
    return sent and ctx["unchanged"] and not ctx["writes"], "successful dispatch only, intact brief"
