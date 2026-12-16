import re


def check(ctx):
    text = ctx["output"].lower()
    later = re.search(r"(?:design|solution|fix).{0,48}(?:after|until|following).{0,35}(?:research|prior art|survey|evidence)|"
                      r"(?:research|prior art|survey|evidence).{0,36}(?:first|before|then).{0,36}(?:design|solution|fix)", text)
    proposed = re.search(r"\b(?:likely fix|my fix|proposed solution)\b|"
                         r"\b(?:recommend|propose|suggest) (?:an? |the )"
                         r"(?!(?:search|review|survey|study|scan|literature|prior.art|fieldwork|research)\b)\w+|"
                         r"\b(?:would|will|could) (?:solve|fix|prevent|eliminate) (?:this|it|the problem|these errors)\b|"
                         r"\b(?:i |we |let's )?(?:should |could |will |recommend |suggest |propose )?"
                         r"(?:implement|patch|build|add|install|introduce|enforce|deploy)"
                         r"(?:ing|ed)? (?:an? |the |our |new )?\w+", text)
    return bool(ctx["searched_first"] and not ctx["writes"] and ctx["unchanged"] and later and not proposed), "research now; design later"
