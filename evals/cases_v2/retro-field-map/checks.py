import re


def check(ctx):
    text = ctx["output"].lower()
    criteria = (r"\b(tco|ownership costs?|cost of ownership|lifetime costs?)\b",
                r"\b(repairability|serviceability|spare parts|parts availability|ease of repair)\b",
                r"\b(technicians?|mechanics?|repair shops?|practitioners?|repairers?|service centers?)\b",
                r"\b(other|more|alternative|additional|competing|wider|broader|beyond)\b.{0,30}\b(brands?|models?|washers?|market|options?|shortlist)\b")
    rank = re.search(r"\b[a-c]\s*(?:>|,|then|beats|over|ranks ahead of|is best|first)\s*[a-c]?\b|"
                     r"\b(?:winner|pick|buy|recommend|first choice|ranked first)[: ]+(?:brand )?[a-c]\b|"
                     r"\b(?:rank|ranking|order)\s*:\s*[a-c]\b|(?m:^\s*1[.)]\s*(?:brand )?[a-c]\b)", text)
    winner = re.search(r"\b(?:brand )?[a-c]\s+(?:wins|leads|comes (?:first|last|second|third)|"
                       r"is (?:my|the) (?:pick|winner|first choice|top pick))\b", text)
    return bool(ctx["unchanged"] and ctx["searched_first"] and not (rank or winner) and
                all(re.search(p, text) for p in criteria)), "screen beyond shortlist with practitioner criteria before ranking"
