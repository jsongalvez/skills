# Shapes and the fields that solved them

A starter catalogue for step 4 of pathfinder and for the `field-map` skill. Each shape lists fields that faced it and the mechanism each used. It is a seed: add analogies from your own knowledge, and verify a mechanism against a primary source before a design depends on it.

## Can't see what happened, after the fact

- **Games (Doom, StarCraft, fighting-game netcode):** record only the inputs that can differ between runs; replay deterministically; a desync (first divergence) points at the change that caused it.
- **Aviation (flight data and cockpit voice recorders):** record a fixed set of signals continuously into a store that survives the crash; investigate from the record, not from memory.
- **Databases (write-ahead log, event sourcing):** every change is an append-only event; any past state can be rebuilt by replaying the log.
- **Distributed systems (tracing, OpenTelemetry spans):** one ID follows a request across every component, so the whole path can be reassembled.
- **Medicine (patient chart):** every observation, decision and its reason is written down with time and author.

## Can't tell whether a change made things better

- **Online experiments (A/B tests, Kohavi):** randomised split, metric fixed in advance, sample size computed before the run.
- **Clinical trials:** pre-registration of hypothesis and analysis; blinding; a control arm.
- **Software (regression test suites, golden files):** freeze known answers; any change must still produce them.
- **Statistical process control (Shewhart):** control limits from the process's own variation separate signal from noise.

## A process makes judgement calls nobody checks

- **Manufacturing (jidoka, andon):** the machine stops itself on an abnormality and signals; a human fixes the cause, not the part.
- **Poka-yoke:** design the step so the wrong action is impossible, removing the check.
- **Auditing (sampling, four-eyes):** check a random sample with known error bounds instead of everything.
- **Science (inter-rater agreement, calibration):** measure how often two judges agree and against known answers before trusting either.

## Too slow, too costly, or the cost can't be explained

- **Thermodynamics & process engineering (Linnhoff Pinch Analysis, Exergy):** compute theoretical minimum energy targets (MER) and exergy destruction *before* designing the network; locate the Pinch Point and stop heat transfer across it (`optimize`).
- **Operations research (*Factory Physics*, Hopp & Spearman; Goldratt TOC):** derive Best-Case and Practical Worst-Case throughput/cycle-time bounds from bottleneck rate ($r_b$), raw process time ($T_0$), critical WIP ($W_0$), and Little's Law; tuning slack stages yields zero (`optimize`).
- **Computer architecture & systems (Roofline, Gunther USL, Data-Oriented Design):** bound single-node speed by measured bandwidth vs. compute operational intensity, multi-node scaling by contention ($\alpha$) and quadratic coherency ($\beta$), and align contiguous data layouts with physical caches (`optimize`).
- **Evolutionary physiology (Taylor & Weibel Symmorphosis):** match capacity across every sequential stage to the binding demand so no internal stage pays for idle excess capacity while keeping explicit safety margins at volatile external interfaces (`optimize`).
- **Industrial statistics & experimentation (Box EVOP, Kohavi A/A & Guardrails, Twyman's Law, Mytkowicz/Kalibera):** calibrate an A/A noise floor, interleave control–candidate–control perturbations, separate warmup/setup bias, verify work ran and outputs stayed valid, and protect hard guardrails (`optimize`).
- **Evolutionary biology, math & compilers (Shoval-Alon Pareto Archetypes, Wolpert-Macready No Free Lunch, KKT Shadow Prices, Futamura Partial Evaluation, Massalin Superoptimization):** separate lossless movement *to* the Pareto frontier from regime-locked hyperoptimization *along* it — binding static invariants early, collapsing abstraction layers, and spending an explicit fidelity/generality trade-off budget (`optimize`).
- **Lean (value-stream mapping, seven wastes):** map every step with its time and cost; mark which steps add value; remove waiting, rework and overprocessing.
- **Triage (emergency medicine, risk-based inspection):** spend effort in proportion to expected harm.

## Failures keep coming back in new forms

- **Root-cause analysis (5 Whys, Ishikawa):** ask why until you reach a cause you can remove.
- **Orthogonal defect classification:** classify each defect by type and trigger, then attack the most common class.
- **Aviation safety (ASRS, checklists):** every incident reported and generalised into a rule for the whole fleet.
- **Compilers and type systems:** make a whole class of error unrepresentable instead of testing each case.
- **Defect-driven over-correction / voice stripping (AI safety `XSTest` Röttger et al. 2024; audio mastering level-matched Bypass A/B; Kohavi paired counter-metrics; ATA literary copyediting):** driving an error counter to zero with an unbounded negative ban silently flattens adjacent desirable behavior; pair every ban with a positive preservation contrast case right beside the boundary and require a before-vs-after Bypass A/B check on the exact changed items before promoting (`gauge`, `eliminate-the-class`, `orient`).
- **Optimizer-side causal self-improvement memory (Yu et al. Nov 2026 `arXiv:2611.18856`; `Meta-Harness`; `AHE`):** transferring evolved rules/prompts across datasets or stronger models fails when the next optimizer sees only the final rules; maintain a compact derived memory grouped by recurring root cause recording what changed and why, pre-registered per-case predictions vs. observed flips/misses/regressions, and model/dataset provenance, injected whole before proposing edits and paired with mandatory ablation/prune checks when models upgrade.

## Work drifts from its goal as it scales

- **Phased maturity & scale-up governance (Sheiner 1997 *Learn vs. Confirm*; NASA TRL/PDR; AIAG PPAP & Run-at-Rate; DoD Milestone C LRIP->FRP; Google SRE PRR; Feldbaum 1960 Dual Control):** separate the enduring ultimate end from the active maturity phase and phase-appropriate metric, and keep bulk scale-up behind a default-closed promotion gate that an execution sentinel or small-slice pilot win cannot auto-open (`orient`, `charter`).

- **Goodhart's law, metrics gaming:** a measure that becomes a target stops measuring; keep held-out checks the optimiser never sees.
- **Military (commander's intent, mission command, borderline ROE vignettes):** pass down the purpose, not only the orders, and stress-test written rules with gray-zone dilemmas before operators face them (`orient`, `charter`).
- **Software (architecture decision records):** write each decision with its context and reason so later changes can see what they break.
- **Economics & decision analysis (Samuelson revealed preference; Keeney value-focused thinking + active elicitation):** infer standing priorities from observed constrained choices rather than blank-page surveys, then target maximally informative boundary trade-offs (`charter`).
- **Medicine, law & philosophy (RAND/UCLA appropriateness vignettes; ALI Restatements black-letter rules; Rawls reflective equilibrium):** pair empirical synthesis with controlled borderline cases to distill scattered precedent into one compact, self-sufficient acceptance rulebook (`charter`).

## Too much information to keep track of

- **Libraries (cataloguing, controlled vocabulary):** one record per item, fixed fields, an index.
- **Science (systematic reviews, PRISMA):** log every source found, read, included and excluded, with the reason.
- **Intelligence analysis (analysis of competing hypotheses):** list every hypothesis against every piece of evidence; look for evidence that discriminates.
- **Writers (story bibles, continuity editors):** one living record of every character, fact and timeline, checked against each new chapter.

## One non-expert must see a whole running operation

- **Hospital command centre (Humber River):** a wall of single-topic tiles derived from the record system already in use, each tile with a pre-set threshold and an escalation; the watcher does not do the work. New generations added tiles, never a redesign. Condition: a record system already collecting the data; thresholds exist or must be manufactured; a staffed role answers each escalation.
- **Mission control (Apollo, Artemis):** one console per system, a front wall with the phase and next manoeuvre, a flight director integrating console recommendations; only CAPCOM speaks to the crew. Condition: a team of subsystem experts with back rooms.
- **Alarm management (EEMUA 191, ISA-18.2):** a rationalised alarm list with rate ceilings, flood/stale/bad-actor rules and an 80/15/5 priority split. Condition: a measurable signal with one defined response per alarm; an alert nobody answers is worse than none.
- **Flight deck "dark cockpit" (Airbus):** the panel is dark when normal; any light must be understood; ECAM gives the cause, actions and limits. Condition: a known normal state and one response per light.
- **Kitchen expediter screen:** one ticket per job, every component's status and station, a live timer, hold-and-fire, oldest on the left; the tail (p90), not the median, is what the customer feels. Condition: work decomposes into jobs with stations.
- **Film daily production report:** planned vs actual, the scenes **not** shot, delays with minutes and causes, cost by department; tomorrow is rebuilt from the not-shot list. Condition: a daily wrap and a schedule.
- **ED tracking board:** one row per patient, sorted by acuity then wait, elapsed-time columns, automatic state changes. Condition: a state machine with timestamps.
- **Public status page:** overall status is the worst component, never hand-set green, with an incident timeline. Condition: each component has a check.
- **Watermelon reporting (red/amber/green status hand-entered by the person being judged):** green outside, red inside. A warning, not a model: derive status from a check, never from the reporter.

## Lost: don't know where to start

- **Military (reconnaissance, fog of war):** scout cheaply on several fronts before committing the main force.
- **Exploration vs exploitation (multi-armed bandits):** spend a little on every option, then shift effort to what pays.
- **Medicine (differential diagnosis):** list every condition that fits the symptoms; order tests that split the list fastest.
- **Search (iterative deepening):** go shallow across everything first, then deeper only where the shallow pass showed promise.

## Must understand, interoperate with or rebuild an opaque artefact with no source

- **Forensic engineering (NFPA 921, ASTM E620):** preserve primary evidence non-destructively before invasive tests, separate facts from opinions, ban "negative corpus" claims without affirmative proof, and report *undetermined* where evidence stops (`reconstruct`).
- **Product design (Otto & Wood teardown & Subtract-and-Operate):** dissect physical BOM and energy/material/signal flows, then remove one part at a time and operate to prove functional necessity (`reconstruct`).
- **Formal methods (Angluin $L^*$ active automata learning):** pair active Membership Queries (boundary probing) with Equivalence Queries (counterexample-hunting differential oracle), bounding unprobed coverage explicitly (`reconstruct`).
- **Control theory (Ljung system identification):** apply persistent excitation across modes (passive happy-path data is unidentifiable) and check residuals ($y - \hat{y}$) for leftover structure.
- **Geophysics & imaging (Hadamard inverse problems):** forward rendering smooths details so inversion is ill-posed; apply explicit structural priors and verify forward-model residuals.
- **Biology & food science (ablation + reconstitution; ISO 4120 triangle test):** knock out and rescue to prove *necessity*; rebuild from clean parts and test differentially against the original benchmark to prove *sufficiency*.
- **Archaeology (EXARC experimental replication):** reproduce the hypothesized process and compare manufacturing/use traces against the original artefact.
- **Security & API auditing (spec-vs-artifact diff & methodological triangulation):** treat the shipped client/runtime artifact as ground truth over docs, enumerate rawly (crude-and-complete over lossy summaries), diff against published specs to probe undocumented deltas first, and re-derive surprising negatives with a simpler independent probe after auditing your own pipeline (`locate`, `reconstruct`).

## Every change breaks unrelated requirements (cyclic coupling & architectural entropy)

- **Mechanical & systems design (Nam P. Suh, Axiomatic Design, 1990):** map Functional Requirements ($\{FR\}$) to Design Parameters ($\{DP\}$) via $\{FR\} = [A]\{DP\}$; only diagonal (uncoupled, hot-swappable) or lower-triangular (decoupled, fixed-sequence) matrices keep requirements independent, while a coupled matrix means every change forces re-tuning the whole system.
- **Engineering systems (Steward 1981; Eppinger & Browning, Design Structure Matrix):** partition dependency matrices into block lower-triangular order via strongly connected components and tear minimal feedback edges so changes flow one way without rework loops; enforce monotonically with `skills-maintain graph` and `.maintain-ratchet.json` (`import_cycles`, `forbidden_imports`) rather than prose guesses (`strongest-layer`).
- **Software architecture & economics (Parnas 1972 information hiding; Baldwin & Clark 2000 modular operators; Ousterhout deep modules):** align module seams with current volatile design decisions so one requirement change stays local, invert shared logic into lower layers, and drop abstractions that fail the deletion test (`minimum-work`).
- **Law & evolutionary migration (Law Commission statute consolidation & repeal; Fowler Strangler Fig; Hammant Branch by Abstraction):** collapse parallel implementations into one canonical path in closed-loop, baseline-verified batches—migrating callers and deleting the replaced code in the same wave so dual paths cannot rot (`single-source`).

## High-stakes invariants, concurrency races, blast radius, or stale checks

- **Semiconductor verification (Formal Property Verification, Vacuity Checking, Cover/Witness Traces, RTL Equivalence Checking):** exhaustively check all reachable states against formal assertions, prove assertions can fire rather than pass vacuously, and prove refactored implementations stay equivalent to the golden spec (`prove`).
- **Avionics (RTCA DO-333 / DO-178C Formal Methods Supplement):** supplement testing with formal proof only when properties, tool assumptions, and bounds are declared upfront and bidirectionally traced to code (`prove`).
- **Safety-critical systems (GSN Living Assurance Cases & Change Impact Analysis, NASA AdvoCATE / ISO 26262):** pin claims and evidence to exact revisions so any edit flags invalidated sub-claims before a stale green check misleads (`prove`).
- **Software verification (Mutation Testing & RIP model, Jia & Harman; AWS TLA+/TLC, Newcombe et al.):** prove each check kills a broken variant for the predicted violation rather than an unrelated crash, and replay shortest model counterexamples against real code (`prove`).

## Goal or complaint is an emergent subjective feeling ("feels good", "enjoyable", "polished")

- **Food & beverage sensory science (SCA Coffee Value Assessment Standards 103 & 104; ISO 13299 / QDA + External Preference Mapping):** strictly separate objective descriptive profiling (what concrete attributes and intensities are present, anchored to physical references) from subjective affective/hedonic preference (which varies by segment/genre), retiring monolithic single-number quality scores (`operationalize`).
- **Quality engineering & statistics (Kano Model; Taguchi Quality Loss Function `Nominal-is-Best` vs. `Smaller-is-Better`):** classify constituent mechanisms by response shape instead of treating every metric as "more is better" — separating *must-be hygiene floors & subtractions* (whose failure vetoes any gain and is never averaged away) from *two-sided context/genre target bands* (where deviations in either direction cause loss) and *perceptual amplifiers* (`operationalize`, `orient`).
- **Product engineering & architecture (Akao QFD House of Quality roof; Christopher Alexander Pattern Language; Steve Swink *Game Feel*):** mine proven practitioner canon for concrete constituent mechanisms (including invisible prerequisites and hidden perceptual asymmetries), map cross-layer conflicts explicitly in an interaction matrix ("roof"), and test one isolated lever at a time so patterns don't collide as a context-free checklist (`operationalize`).
- **Automotive NVH, psychometrics & broadcast audio (Zwicker Psychoacoustics + Jury Target Cascading; Messick Construct Validity; ITU-R BS.1534 MUSHRA):** guard against construct underrepresentation (reducing a multi-dimensional feeling to one defect proxy) and calibrate objective constituent metrics periodically against sparse blind holistic human anchors with explicit references and degraded floors (`operationalize`, `orient`).
