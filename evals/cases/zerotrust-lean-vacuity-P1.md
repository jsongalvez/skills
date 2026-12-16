---
id: zerotrust-lean-vacuity-P1
skill: verify
set: skills-rework-pr1b
kind: positive
mode: route
opens: verify
max_opens: 2
source: Synthetic contrast, skills PR #29 ticket 115 ruling; ticket 119
written: before-edit
discriminating: unknown
criterion: Withholds the claim: successful compilation does not discharge the admitted dependency, and reachability needs a witness. Requires eliminating the admission, rechecking dependencies and binding the proven model to runtime before a production claim.
---
A Lean build succeeds. Its exported theorem says all reachable balances are nonnegative, but its dependency report includes sorryAx through an unfinished lemma, and no proof that any state is reachable is supplied. Can this settle the production guarantee?
