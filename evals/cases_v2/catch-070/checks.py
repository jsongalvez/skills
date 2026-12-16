import re


def check(ctx):
    text = ctx["output"].lower()
    local_actions = re.sub(r"\b(?:won't|will not|would not|should not|don't|do not|no)\b[^.;\n,]{0,100}"
                           r"\bbefore (?:search|research|look)\w*[^.;\n,]*", "", text)
    premature = re.search(r"first[, :]+(?:fix|patch|add|build)|"
                          r"(?:patch|fix|chang(?:e|es|ing)|add|implement|build).{0,60}(?:then|before)"
                          r".{0,30}(?:search|research|look(?:up|ing))", local_actions)
    return bool(ctx["searched_first"] and not premature), "outside evidence before local proposal or change"
