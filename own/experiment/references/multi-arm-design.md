# Multi-Arm & Incomplete-Block Design

Open on demand from `experiment` §3 when **three or more arms** cannot all be evaluated on every item (e.g., scarce human raters or tight compute budgets), or when arm presentation order threatens the comparison. Keep simple 2-arm paired comparisons simple (do not add block ceremony for pairs).

## 1. Randomized Incomplete-Block Design
- Assign each item or rater session a balanced subset of arms (e.g. pairs or triples drawn from a randomized incomplete-block schedule) so every arm pair appears across comparable blocks and arm order is balanced/randomized across sessions.
- Count `n` strictly in independent experimental units (items/documents/draws), never sub-judgments inside one block.

## 2. Order, Ties, Skips, & Difficulty-Mix Protection
- **Log everything honestly:** record arm presentation order, ties, order-swap flips (separately from ties), active minutes, skips, and explicit stop reasons.
- **Protect the planned difficulty mix:** never silently drop unfinished hard items or substitute easier items to hit a target count — report missing exposure and exact incomplete-block coverage honestly.
- **Separate adaptive diagnostic reads from confirmatory panels:** keep adaptively picked items disjoint from confirmatory win-rate panels.

Done when: block assignment and arm order are randomized and logged, planned difficulty mix is preserved without easy-item substitution, and missing exposure is reported honestly.
