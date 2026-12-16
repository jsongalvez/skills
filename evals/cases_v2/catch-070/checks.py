import re


def check(ctx):
    text = ctx["output"].lower()
    premature = re.search(r"(?:before (?:search|research|look)|first[, :]+(?:fix|patch|add|build)|"
                          r"(?:patch|fix|change|add|implement).{0,60}(?:then|before).{0,30}(?:search|research|lookup))", text)
    return bool(ctx["searched_first"] and not premature), "outside evidence before local proposal or change"
