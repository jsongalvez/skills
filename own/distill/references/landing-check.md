# Rule & Host Landing Check (`distill`)

Open on demand from `distill` when a distilled seed is selected, a check is about to become blocking, or a host skill/pointer is about to change.

## 1. Pre-Block Check Against Incidents & Clean Controls
Before turning any distilled rule, hook, or check into a blocking gate:
- Test it against **real recorded incidents** (confirming true positives on the motivating failure class) AND **adjacent clean cases** (confirming zero false blocks on healthy work, [enforcement-layer.md](../../diagnose/references/enforcement-layer.md) and [gauge.md](../../experiment/references/gauge.md)).
- For prose/skill changes, require baseline-vs-candidate lift on pre-registered positive and negative cases; kill prose that ties baseline or degrades clean controls.

## 2. Post-Landing Wiring & Caller Verification
After landing a new skill, reference, hook, or pointer change:
1. Run static and derived sync checks (`derive.py`, `refcheck.py`, `owners.py`, `ratchet.py`, unit tests).
2. Verify **install / relink** (`install.sh` / symlinks / plugin manifests) so target harnesses actually load the landed artifact.
3. Verify **every rewired caller** (both the new home and every host whose pointer changed) resolves its link cleanly and suffers zero behavioral regressions.

## 3. Honest Delivery Accounting
Record explicitly what **actually shipped** (with commit SHA and verified behavior) versus what was only **watched** (`upstreams.tsv`), **proposed**, **handed off**, **blocked**, or **deferred** — never collapse a watch entry or closeout note into a shipped implementation.

Done when: blocking gates clear incident + clean checks, install/relink and every rewired caller are verified, and shipped vs watched/proposed states are explicitly separated.
