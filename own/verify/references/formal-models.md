# When a model or generated test stands in for the real code

Use this when a model checker (such as TLA+), a proof assistant (such as Lean), a solver, or a test that generates sequences is offered as evidence about real code. A green model proves the model. It says something about the code only as far as the two match.

## 1. Freeze the statement

Write two to five rules about the whole system before any proof: it always finishes, money is never created, a finished job never restarts. Keep them where the proof work cannot edit them, and record a hash. Otherwise a proof that will not go through tends to get easier. Check that no rule is true for an empty reason, such as an assumption nothing satisfies.

## 2. Tie the model to the code

Make a table with one row for each variable, state, and action in the model: the file and line it stands for, and how they compare.

- **Same:** the model does what the code does.
- **Looser:** the model allows more. A pass carries over. A failure may not be real, so replay it on the code.
- **Tighter:** the model allows less. A pass means only "no bug found in what the model covers".
- **Different both ways:** the result says nothing about the code until you fix the model.

Find everything in the code that writes a modeled value, including scheduled jobs, admin tools, and migrations. One missing writer breaks the proof while the model stays green.

## 3. Check that each step really is one step

If the model treats an action as a single step, show that the code does too: one statement, a compare-and-set, a lock held across the read, the decision, and the write, or a transaction at an isolation level that rules out interference. A transaction alone is not enough: under PostgreSQL's default, `READ COMMITTED`, another writer can commit between two of its statements. A wait, a callback, or a second write in the middle can also let something else in. Then fix the code, split the step in the model, or narrow the claim and say what it leaves out.

## 4. Make sure something was tested

- The interesting states were reached: every action fired at least once, and the run did not stop early at a limit.
- Break a rule or a guard on purpose, and the checker reports that rule.
- Replay every counterexample on the real code.
- Better still, record real runs and check that the model accepts them.
- In a proof assistant, list the assumptions and shortcuts the finished proof depends on. A proof with a hole in it is not a proof.

## 5. State the claim with its limits

Give the assumptions (fairness, clocks, isolation level), the sizes you checked and why a bug would show up at that size, what is not covered, the exact command, and the commit. When code tied to the model changes, the claim lapses until you check again.
