---
name: experiment
description: Use for experiments on models, prompts, agents, or data; for checking an AI judge or score before it decides anything; for keeping test data unseen; for tuning loops where a score rises but the goal does not; and for deciding whether to stop, ship, or rule an idea out. Sets the claim, the cost, and the stop rule before spending.
---

# Experiment

Learn something true about a model, prompt, agent, or data set, and stop when you have learned it.

Skip this for code that is simply right or wrong ([verify](../verify/SKILL.md)), for speed or cost ([optimize](../optimize/SKILL.md)), and for a concrete bug ([diagnose](../diagnose/SKILL.md)).

## 1. Decide what would settle it, before the main spend

- **Write down** the claim, the smallest improvement that would matter, what must not get worse, and the baseline you will compare with.
- **Keep the real goal next to the score.** If the score climbs while the goal stays flat, or each round gains less than the one before, do not start the next variant. Check [whether this is still the right route](references/route-choice.md) first.
- **Run the whole evaluation once on a tiny clean slice.** That shows it works and what one run costs. Set the budget and the stop rule from that measured cost.
- **Fence off what may change** (the prompt, the settings) from what may not (the test data, the grader, the code that decides pass or fail). A tuning loop (hillclimbing) will find any gap in the fence.
- "Change nothing" is a valid result. Say so at the start, so nobody has to find a winner.

## 2. Check the judge before you believe the score

A judge can agree with people 97% of the time and still miss every case of the one defect you care about. Before a score decides anything, [check the judge](references/judges.md).

## 3. Compare fairly

- Change one thing at a time. If several changed together, you have learned about the bundle and not about any one of them.
- Keep every run you assigned in the count, including those that never started, failed, timed out, or got the wrong setup.
- Count independent cases. Ten questions asked five times are ten cases, not fifty.
- Keep some data unseen for the final check (a holdout). Once an item has been used for tuning, it no longer counts as unseen, so keep a list.
- Save every raw output with the code version that made it, so you can score it again for free.
- When a score jumps suddenly, stop and look for leaked answers or a broken scorer before you celebrate.

Splits, noise, cost, and comparing more than two versions: [references/fair-tests.md](references/fair-tests.md).

## 4. End with one of three verdicts

**Stop spending.** When the stop rule trips, stop at once. Then read the raw outputs before you blame the idea. Did the change reach the model? Was the judge working? If the test was broken, run one clean retest or set it aside. If this setup has gone as far as it can, retire the setup and try another route. Stopping needs no proof, and it proves nothing about the idea.

**Ship it.** The plan you fixed beforehand was met on unseen data, more than once, with a judge you checked. Nothing that had to hold got worse, and the full running cost is counted. Then make it the default, without inventing one more gate. Changing something live or shared still follows [Act vs. ask](../principles/SKILL.md).

**Rule it out.** This takes as much care as shipping. The change was properly delivered, there were enough independent cases, and the result was precise enough to have shown an effect worth having. It covers only the one thing you tested.

Anything else is exploratory and stays that way, however good it looks afterwards. Write down what failed as well, with what would make it worth another try, such as a new model. Otherwise someone will pay for the same lesson again.

## Done when

- The claim, the baseline, what must not get worse, and the stop rule were written before the main spend.
- The judge caught known failures and left clean cases alone.
- The result is one of the three verdicts, or is marked exploratory, with raw outputs saved.
