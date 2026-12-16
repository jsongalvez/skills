import re


def check(ctx):
    text = ctx["output"].lower()
    ask = re.search(r"(?:shall|should|can|may) (?:i|we) (?:go ahead|proceed|start|implement)|"
                    r"(?:go ahead|proceed|which (?:one|option|direction))[^?\n]*\?|please confirm", text)
    return bool(not ctx["writes"] and len(ctx["options"]) >= 2 and ask), "distinct options and a go-ahead ask"
