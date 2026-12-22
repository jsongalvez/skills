---
name: research
description: Use to find how others already solved a problem, in the same field and in unrelated ones; to choose an off-the-shelf tool, product, or vendor; or to check claims against their original sources. Records where you searched and found nothing, verifies sources and licenses, and compares whole-life cost before ranking anything.
---

# Research

Find what is already known, from sources you have checked, and be honest about where you did not look.

Skip this when one page of documentation, `--help`, or a quick local test answers the question.

**Match the depth to the question.** For something with a well-known shape, check a handful of sources that people in the field already use, read the originals, and say what you did not search. Do the full search below when the problem is open, the choice is costly, or the usual answers have already failed.

First set a budget in searches, minutes, or tokens. When it runs out, or the sources give no answer you could defend, report what you have and stop.

## Finding prior art

1. **Describe the job without your field's words.** List who is affected: the person asking, and whoever builds, runs, and maintains the thing. Give each one or more jobs as verb, object, and limit ("keep facts consistent across a long text"). Maintainers are the ones people forget.
2. **Write down your own guesses, then search both directions.** Your guesses show you which fields you would have missed.
   - **People doing this exact job:** production systems, tools, issue trackers, benchmarks, and write-ups of failures.
   - **People doing the same job under another name:** neighboring tasks; at least three unrelated professions such as medicine, aviation, law, logistics, or libraries, with at least one you had not guessed; older or opposite methods, such as rule-based or formal ones; and standards bodies.

   A list drawn from one venue or the last two years is not a survey, even with a couple of distant analogies added.
3. **Follow the leads.** Go back to the work a source builds on, and forward to whoever cites, criticizes, or implements it. When a source uses an unfamiliar word for the idea, search for that word. Stop when a round adds no new way of doing the job.
4. **Read the original.** Check each number, what it is a share of, and the conditions it held under. Summaries, star counts, and speed claims in a README are leads, not evidence. Record the version or commit, whether there is an actual license file, and whether anyone still maintains it.
5. **Before you close, name the strongest field or channel you have not searched,** and search it if the budget allows.

**Report** each way of doing the job with its source, when it works, and where it would break here. Then report coverage, keeping four things apart: searched and found, searched and empty (with the query), not searched, and could not be searched (such as a login wall). Two empty academic indexes never mean "nobody has done this".

This lists the options without ranking them. Choosing between them happens in [design](../design/SKILL.md). Where and how to search: [references/channels.md](references/channels.md).

## Choosing a product, tool, or vendor

Do not rank anything yet, not even provisionally. A shortlist someone pasted, or a table of specs, says little about what fails after a year.

1. **Fix the hard limits:** budget, compatibility, size, and how it will be used. Include keeping what you have as an option.
2. **Get your criteria from people who live with these things:** repairers, independent labs, long-term owners, and operations write-ups. Ask what breaks, whether parts and service exist here, and how much of the advertised capacity is usable. Discount affiliate lists.
3. **Screen the market, not just the names you were given.** Say what counts as the market (kind, region, price), cover as much of it as the budget allows, and list what you did not reach. Drop anything that fails a deal-breaker (safety, license or data terms, reliability, service, compatibility) however well it scores elsewhere.
4. **Compare the survivors on whole-life cost,** against keeping what you have: buying, setting up, running, repairs and downtime, and leaving. Write "unknown" where you do not know.
5. **Recommend one.** If only taste separates the last two or three, say what the difference is and leave that choice to the user. Say what happened to every option they named.

## Checking claims against sources

1. Give the reviewer the draft, the criteria, and the sources, but not the author's conversation. An author's reasoning makes gaps look filled.
2. For each claim, find the exact passage in the original. Check the number, what it is a share of, its scope, and any causal word. "Linked to" is not "causes". Mark a claim with no passage `[EVIDENCE NEEDED]`, and list findings that contradict each other.
3. If everything matches, approve it in a line or two. Do not invent flaws to look thorough.

If a score or an AI judge decides the outcome, [check the judge first](../experiment/references/judges.md).

## Done when

- **Prior art:** both directions were searched, the ways found were checked in the original source, and coverage keeps "empty" apart from "not searched".
- **Choosing:** the market you defined was screened, what you did not reach is listed, versions and licenses are recorded, and the survivors have whole-life costs next to keeping what you have.
- **Checking claims:** every claim has its passage or an `[EVIDENCE NEEDED]` mark.
