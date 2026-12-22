# Checking a judge before you trust its score

Use this when an AI judge, a rubric, a stand-in metric, or a detector is about to decide something. For a single small, important item, skip all this and have one strong model or person read it directly.

1. **Test it on answers you already know.** Give it real failures you have recorded and similar clean cases, and count each separately. An overall agreement rate hides a judge that misses the one thing that matters. List what it cannot see. One confirmed miss on new data withdraws any claim that the rest is clean.

2. **Test whether it is steady.** Run the same item again, reword the prompt slightly, and swap which answer comes first. If the verdict flips, report that as instability and not as a tie.

3. **Do not let a model grade its own family's work.** Use a different family, checks in code, or people.

4. **If a cheap judge stands in for a careful one,** run both on the same fixed items. Record how often they agree, which way the cheap one errs, and a "not sure" range that goes to the careful one.

5. **When the judge, the rubric, or its prompt changes:**
   - Keep the old scores.
   - Score the same saved outputs, from every arm, with both the old judge and the new one.
   - Report which verdicts flipped and whether the ranking or the margins moved.
   - A new judge that passes an old result does not prove the old claim. That takes a new run on unseen data.

6. **When people judge,** plan for the minutes they can really concentrate. Record skips and why they stopped. Do not swap a hard item for an easy one to reach the count.

7. **Next to every score,** write the versions of the judge and rubric, the number of cases, the cost, and where the pass mark came from.
