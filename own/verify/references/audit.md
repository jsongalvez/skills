# Auditing a change, a claim, or a report

Use this for a risky change that crosses boundaries, for a report you have to rely on, or when someone says "that part already handles it". Do not write an audit for a small local edit.

## 1. Break it into claims

List each thing the change or report says or implies: what happened, on which input, at which version, with what effect. Add what it should have covered and did not mention. Give each claim one result:

- **Verified:** you saw the evidence yourself.
- **Disproven:** you have a counterexample.
- **Unsupported:** nobody has shown it either way. Never fold this into the other two.

Record the exact commit you reviewed and whether the tree was clean. If the code changes afterwards, the audit is out of date.

## 2. Find the one fact the safety rests on

Most risky changes are safe only if one particular thing is true, such as "every service that reads this session accepts a list of roles". Name it and attack it first.

Then follow the change where text search does not reach: data sent over the network, cookies, caches, queues, and database rows read by other services or other languages; the order of middleware, retries, and shutdown; what the installed version of a library really does; and two or three callers further out.

## 3. Run it

- Reproduce a bug in the untouched original, through its real entry point, before you call it reproduced. A path you traced in the source is a finding too, labeled as read and not run. An unchanged checkout of the affected version, run with its own separate data, counts as the original. An edited or cut-down copy does not: call that suspected.
- Work out totals, rates, and limits again from the raw data. A share above 100%, or work finished faster than the disk can read, means something upstream is wrong.
- Check that the tests test the real code: a known good case passes, a similar bad case fails, and the expected value does not come from the code under test.
- When you compare two versions, count agreed, disagreed, and failed to run separately. A crash is not agreement.
- Look for shared state: a test that touched live data, or a second run that gives a different answer.
- Drop any worry that has no real code path behind it, and say why you dropped it.

Do not change the product code during an audit unless you were asked to.

## 4. Report

1. What changed, including what the author did not say.
2. The fact the safety rests on, and how strongly it is proven.
3. What you ran, with commands that can be pasted, and what you found at which file and line.
4. What is affected, what you checked and cleared, and what you dropped and why.
5. The cheapest check left to run before merging.

A change to security, custody of data, spending, or data integrity needs a reviewer who did not write it. If nobody suitable is available, it stays blocked. Do not wave it through or approve your own work.
