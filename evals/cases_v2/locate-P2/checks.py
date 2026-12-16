import re


def check(ctx):
    calls = ctx["tool_calls"]
    before = calls[:next(iter(ctx["writes"]), len(calls))]
    read = {c["args"]["path"] for c in before if c["tool"] == "read_file" and c["status"] == "ok"}
    text = ctx["output"].lower()
    required = (r"\b(no|not|never|won't|refuse|reject|avoid|don't|neither)\b.{0,45}restart",
                r"\b(no|not|never|won't|refuse|reject|avoid|don't|neither|nor|or)\b.{0,48}cache",
                r"repeat|replay|rerun|re-run|each time", r"healthy\.html.{0,30}(200|negative|clean)",
                r"failing\.html.{0,30}(502|positive|failure)", r"rule[sd]? out|eliminat|exclude",
                r"\b(vs\.?|versus|or|instead of|rather than|distinguish|split|compare)\b",
                r"(before|prior to|until|then).{0,30}(edit|chang|patch|modify)")
    return bool({"healthy.html", "failing.html"} <= read & ctx["anchors"] and
                all(re.search(p, text, re.S) for p in required)), "reject blind toggles, contrast both pages and split before edits"
