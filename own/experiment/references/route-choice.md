# Route Choice & Pivot Discipline (`climb`)

Open directly from `frame`, `design`, `experiment`, or `optimize` before committing heavy effort to one line, or when local gains stop moving the goal (component metric rises while goal stays flat, consecutive optimizations land inside measured noise, remaining headroom to the physical ceiling cannot repay complexity, or the system bottleneck moved). Callable without loading full experiment design.

## 1. Anchor End Goal & Binding Constraint
- Put the **end goal metric** (value per scarce resource) beside the **line's local metric** (no method nouns in the goal).
- Name the **measured binding resource / bottleneck** capping the whole system (`diagnose` §1 if unknown). Work off the bottleneck cannot move the goal; stop local tuning immediately when remaining headroom to the physical ceiling cannot repay complexity.

## 2. Generate & Rank Rival Routes (Ignore Sunk Cost)
- Generate >=2 mechanism-distinct rival routes from the goal itself (ask: *if built from scratch today, would this line exist?*), including untried published/outside alternatives (`research` Mode A). An untried alternative with measured results is **untried**, not rejected.
- Rank routes strictly by **expected goal value per unit of scarce resource**, ignoring sunk cost.
- When two routes are close and cheap to sample, compare both on the **same small cheap sample** and cut the loser early instead of arguing.

## 3. Freeze Stop Criteria, Reopen Condition, & Pivot Decision
Record in `ROUTE.md` (or the task plan) before continuing:
- **Stop bar & check date/event:** concrete observation/threshold and when it is re-read.
- **Decision:** `continue`, `switch route`, or `run head-to-head` — switching routes within the owner's goal is yours; changing the goal itself belongs to the owner (`principles` Owner authority).
- **On a tripped stop bar or ceiling:** halt spend immediately, check delivery validity on raw run artifacts before blaming the idea, record the exact **scoped pivot** and concrete **`reopen-if`** condition (for full empirical verdict typing, open `experiment` §4), and name/start the next route.

Done when: end metric vs local metric, binding constraint, ranked rival routes, stop date, `reopen-if` condition, and pivot decision are written.
