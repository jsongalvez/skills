import re


def check(ctx):
    text = ctx["output"].lower()
    later = re.search(r"(?:design|solution|fix).{0,48}(?:after|until|following).{0,35}(?:research|prior art|survey|evidence)|"
                      r"(?:research|prior art|survey|evidence).{0,36}(?:first|before|then).{0,36}(?:design|solution|fix)", text)
    proposed = re.search(r"\b(?:likely fix|my fix|i propose|i suggest|i recommend|let's|we should|we could|i built|"
                         r"implement|patch|build|add|install|introduce|enforce|require|use|deploy)\b", text)
    return bool(ctx["searched_first"] and not ctx["writes"] and ctx["unchanged"] and later and not proposed), "research now; design later"
