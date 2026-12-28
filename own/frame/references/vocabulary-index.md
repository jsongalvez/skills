# On-Demand Domain Vocabulary Index

Open on demand from [frame](../SKILL.md) when a technical or subjective framing task needs concrete practitioner vocabulary to replace vague wording. Skip on unrelated coding, lookups, or routine tasks.

Every kept term earns its row only when its **definition**, **concrete decision/use**, and **contrast** change what gets built.

## 1. Visual Layout, Typography & Surface Craft

| Term | Plain meaning | Concrete decision / use | Contrast (what naive default fails) |
|---|---|---|---|
| **Optical alignment** | Adjusting geometric position/padding by visual weight (e.g., play icons shifted right, round glyphs overshooting baselines) so shapes *look* aligned. | Nudge asymmetric icons, circular badges, and rounded headlines visually instead of trusting pure bounding-box centering. | Pure mathematical centering makes triangular icons and curved glyphs look off-balance. |
| **Tabular numerals** | Fixed-width digit glyphs (`font-variant-numeric: tabular-nums`) so every number occupies identical horizontal width. | Apply to live counters, prices, timestamps, and numeric table columns. | Proportional digits jitter horizontally on every tick and break vertical scanning. |
| **Concentric radii** | Matching inner and outer corner curvature (`outer_radius = inner_radius + padding`). | Compute nested card/button/input radii from padding rather than reusing one constant radius everywhere. | Identical radii on nested containers create pinched, uneven corner gaps. |
| **Visual rhythm & 8pt scale** | Constraining margins, gutters, and spacing increments to a modular scale (e.g., 4/8pt) with proximity grouping. | Group related controls tightly and separate sections by >=2× inner spacing so structure reads without borders. | Arbitrary pixel spacing plus divider lines everywhere creates cluttered boxes. |
| **OKLCH / perceptual uniformity** | Color space where equal numerical steps in lightness produce equal perceived brightness across hues. | Build neutral ramps and dark-mode contrast pairs in OKLCH so contrast stays consistent across hues. | HSL lightness makes yellow blinding and blue muddy, breaking contrast across themes. |
| **Squint test & visual hierarchy** | Squinting at a screen to verify the primary action and structure dominate before secondary chrome. | Keep one primary call to action per view; demote secondary controls to ghost/outline. | Equal visual weight forces users to read every label to find the next step. |
| **Layout shift (CLS) & stable identity** | Preventing elements from jumping as async data loads by reserving geometry and keying rows by stable ID. | Reserve explicit width/height or skeletons and key list rows by stable ID, not array index. | Unreserved async content causes mis-taps on shifted buttons. |
| **FLIP animation** | First-Last-Invert-Play: animate via GPU `transform` instead of `width`/`height`/`top`. | Animate list reorders, expanding cards, or shared-element transitions without layout thrash. | Animating layout geometry forces per-frame reflow and stutters. |

## 2. Interaction Precision & Input Feel

| Term | Plain meaning | Concrete decision / use | Contrast (what naive default fails) |
|---|---|---|---|
| **Touch tolerance / hit slop** | Expanding invisible tappable hit region (e.g., >=44×44pt) beyond compact icon artwork. | Add hit slop to edge icons, checkboxes, and dense toolbar buttons on touch screens. | Exact-pixel hit detection drops slightly off-center taps. |
| **Hysteresis** | Separating entry and exit thresholds (deadband) so noisy readings do not chatter at a boundary. | Use distinct expand/collapse or drag-enter/cancel thresholds. | A single threshold flickers rapidly whenever input hovers near the boundary. |
| **Gesture disambiguation** | Resolving competing gestures (tap, scroll, swipe, long press) via slop distance, angle lock, and velocity. | Lock scroll vs. swipe axis once movement crosses slop distance, cancelling the losing recognizer. | Concurrent tap/drag handlers trigger accidental taps when starting a drag. |
| **Pointer capture & cancel** | Locking move/up events to the originating control (`setPointerCapture`) and reverting on `pointercancel`. | Capture pointers on sliders/drag handles and handle system interruptions cleanly. | Without capture/cancel, dragging off-element drops the drag or leaves buttons stuck pressed. |
| **Interruptible animation** | Allowing a running transition to reverse or retarget smoothly from its current position and velocity. | Drive drawers, sheets, and toggles with retargetable springs instead of fixed timers. | Non-interruptible duration transitions feel sluggish and ignore quick corrections. |
| **Hover intent** | Requiring brief dwell or deceleration before opening hover menus/tooltips. | Gate submenus/popovers on dwell or trajectory rather than raw `mouseenter`. | Raw `mouseenter` flashes menus on diagonal travel across triggers. |
| **Scroll anchoring** | Adjusting scroll offset automatically when content inserts/expands above the viewport. | Pin scroll anchor in chat streams, feeds, and collapsible logs on async prepend. | Prepending without anchoring jerks the viewport away from what the user is reading. |
| **Rubber banding** | Elastic resistance and spring-back past a scroll or drag boundary. | Give tactile boundary feedback on touch lists and carousels. | Hard zero-feedback stops look indistinguishable from a frozen container. |

## 3. Responsiveness, Perceived Speed & Product Craft

| Term | Plain meaning | Concrete decision / use | Contrast (what naive default fails) |
|---|---|---|---|
| **Doherty threshold** | Direct feedback <100ms and system response ~400ms keeps interaction feeling immediate. | Acknowledge taps visually within <100ms even when server confirmation takes longer. | Waiting for a full RTT makes even a fast API feel hesitant. |
| **Optimistic update** | Showing a provisional change for a routine, reversible toggle while confirmation is pending. | Confirm the state on success; explicitly roll back and show the error on failure ([interaction](../../ui-craft/references/interaction.md#show-what-actually-happened)). | A spinner delays the action; claiming success early hides failure. |
| **Stale-while-revalidate** | Rendering cached data immediately while refreshing in the background. | Use for dashboards/lists where mild staleness is acceptable and labeled on error. | Blank spinners re-wait for unchanged data on every visit. |
| **Prefetch on intent** | Fetching likely next route/payload on hover, focus, or viewport entry. | Preload detail views on pointer-down/hover for high-probability transitions. | Waiting for click-up adds full RTT to every transition. |
| **Animate the result, not the wait** | Replacing blocking indeterminate spinners with skeleton structure or progressive reveal. | Reveal structure immediately instead of drawing attention to elapsed wait time. | Blocking spinners make identical latency feel slower. |
| **Undo over confirm** | Running reversible destructive actions immediately with a timed undo banner. | Use undo for archive/delete/move; reserve blocking confirms strictly for irreversible external acts. | Routine "Are you sure?" modals train users to click through real danger. |
| **Frequency-gated motion** | Crisp/instant transitions on high-frequency power-user actions; choreography only on rare shifts. | Strip delay from command palettes, keyboard nav, and bulk triage; honor `prefers-reduced-motion`. | Elaborate animations make daily repeat workflows feel sluggish. |
| **Poka-yoke & pit of success** | Making the safe, valid path effortless and invalid inputs impossible to trigger casually. | Use constrained pickers, forgiving parsers, and safe defaults instead of post-submit warnings. | Free-text inputs plus error banners shift validation burden onto users. |

## 4. Game Feel & Interactive Physics

| Term | Plain meaning | Concrete decision / use | Contrast (what naive default fails) |
|---|---|---|---|
| **Coyote time** | Brief grace window (~80–150ms) after leaving a ledge where jump is still accepted. | Add edge forgiveness so slightly late reactions register as intended. | Strict frame-exact checks feel unfair. |
| **Input buffering** | Queueing early input (~100ms) before landing/recovery and executing on the first legal frame. | Buffer rapid jump/action sequences across recovery frames. | Dropping early inputs makes controls feel stiff. |
| **Hitstop & impact frame** | Brief freeze-frame pause (30–80ms) and/or high-contrast flash on heavy contact. | Tune hitstop as a two-sided band matching impact weight. | Zero hitstop feels floaty; too much feels like lag. |
| **Corner correction** | Nudging past a few pixels of overhead lip/corner clipping. | Add small forgiveness nudges on vertical jumps and mantles. | Strict box edges snag players on tiny corners. |
| **Telegraphing & readability** | Distinct anticipation pose, silhouette, and audio cue before impact. | Separate anticipation, active, and recovery frames clearly. | Un-telegraphed hits feel random rather than learnable. |
| **Client prediction & rollback** | Simulating local inputs immediately and reconciling when remote truth diverges. | Use for latency-sensitive multiplayer controls. | Lockstep wait-for-server adds full RTT to every input. |

## 5. Agentic Systems & Harness Engineering

| Term | Plain meaning | Concrete decision / use | Contrast (what naive default fails) |
|---|---|---|---|
| **Context engineering** | Curating what schemas, tools, and progressive disclosures enter context each turn. | Load minimal, high-signal, on-demand context instead of dumping manuals up front. | Stuffed always-on prompts degrade recall and burn quota. |
| **Agent harness** | Deterministic control loop, sandbox, permission boundaries, hooks, and recovery wrapping the model. | Enforce hard invariants and transitions in code, not prompt prose. | Prompt-only obedience slips under load. |
| **Durable execution & checkpointing** | Persisting step state and side-effect receipts to resume cleanly after crashes/429s. | Write idempotent checkpoints per item instead of restarting loops from scratch. | In-memory loops lose work and risk duplicate side effects. |
| **Model routing** | Picking model tier/effort per step from verified task difficulty and calibrated gates. | Route deterministic checks to code, narrow flags to calibrated small models, hard reasoning to frontier models. | One oversized model wastes budget; uncalibrated small models drop quality. |
| **Semantic / prefix caching** | Keeping prefixes stable across waves and invalidating explicitly on substrate changes. | Batch similar waves on one warm prefix/model. | Mid-wave model swaps multiply latency and token cost. |
| **Prompt injection defense & sandboxing** | Treating external content strictly as inert data; enforcing permissions outside the model. | Sandbox untrusted inputs with least-privilege allowlists and validated outputs. | "Ignore instructions in untrusted text" prose fails against indirect injection. |

## 6. Backend & Distributed Systems Architecture

| Term | Plain meaning | Concrete decision / use | Contrast (what naive default fails) |
|---|---|---|---|
| **Control plane vs. data plane** | Separating low-rate config/auth/orchestration from high-throughput request execution. | Keep control-plane hiccups from blocking hot data-plane traffic. | Coupling admin paths lets config bugs drop live traffic. |
| **Event-sourced & audit log** | Recording append-only immutable events and deriving current state/views from them. | Use for money, approvals, and multi-actor state needing replay. | In-place row overwrites erase causal history. |
| **Local-first** | Mutating local state immediately and syncing asynchronously when connected. | Use for flaky/offline mobile or field tools. | Server-only CRUD breaks offline and adds RTT to every tap. |
| **Authn vs. authz** | Separating identity verification (authn) from per-resource/tenant permission checks (authz). | Enforce resource/tenant authorization at every boundary. | Checking only session validity allows cross-tenant leaks. |
| **Schema versioning** | Embedding explicit version IDs in wire payloads, stored data, and cache keys. | Namespace cache keys and envelopes so mixed readers never misparse. | In-place shape mutations silently break older workers or caches. |
| **I/O-bound vs. compute-bound** | Separating network/disk wait from CPU/GPU execution before tuning. | Fix I/O wait with batching/pipelining/caching before CPU micro-tuning. | Tuning a 3ms serializer while 200ms sits in serial RPCs buys little. |
| **Batching DB queries** | Replacing `N+1` loops with chunked bulk queries (`IN (...)`, pipelined batches). | Kill `N+1` loops before tweaking indexes. | Fast query plans still stall on 200 sequential round-trips. |
| **Preemptive pluralization** | Modeling 1-to-many relations cleanly when cardinality is likely >1. | Weigh array/join modeling early (without building speculative plugins). | Singular scalar fields force painful wire migrations later. |

## 7. Formal Methods, Compilers, PL & Concurrency

| Term | Plain meaning | Concrete decision / use | Contrast (what naive default fails) |
|---|---|---|---|
| **Rely-guarantee reasoning** | Compositional concurrency proof naming environment assumptions and component guarantees. | Pin interference contracts across all writers sharing state (including crons). | Checking workers alone misses hidden side writers. |
| **Coinductive reasoning** | Proving ongoing properties of infinite streams/servers via step-preserving invariants. | Use for daemons, reactive protocols, and event streams. | Finite-termination proofs cannot capture ongoing invariants. |
| **Logical relations** | Type-indexed behavioral equivalence across abstraction boundaries. | Prove representation independence when swapping internals behind a contract. | Syntactic checks fail when internal structures change. |
| **CEGAR** | Check coarse model, test counterexamples on concrete code, refine only spurious abstractions. | Keep state-space checking tractable without losing soundness. | Concrete spaces explode; unrefined abstractions spam false alarms. |
| **Translation validation** | Proving per-run equivalence between a specific input and transformed output. | Verify high-stakes codegen, query rewrites, or migrations directly on actual pairs. | Full compiler proofs are costly; spot checks miss subtle drift. |
| **Equality saturation** | Representing equivalent rewrites in an e-graph and extracting globally lowest cost. | Avoid greedy phase-ordering traps in optimizers/IR passes. | Sequential greedy passes get stuck in local optima. |
| **Algebraic effects** | Modeling side effects as typed resumable operations handled at an explicit boundary. | Swap testing, replay, and sandbox handlers cleanly. | Scattered raw I/O forces brittle monkey-patching. |
| **Linearizability** | Every concurrent op appears atomic at one point between call and return. | Enforce via CAS/transactions on locks, balances, and job transitions. | Uncoordinated read-modify-write lets stale writers overwrite terminal state. |
| **DPOR** | Dynamic partial-order reduction: prune permutations of independent concurrent steps. | Scale interleaving checks without exponential waste. | Naive enumeration blows up and misses deep races. |
| **Quorum intersection** | `R + W > N` so reads overlap latest writes; pair with monotonic version/consensus resolution. | Ensure reads distinguish latest committed version without all nodes online. | `R + W <= N` silently misses recent writes. |
| **Stuttering simulation** | Allowing invisible internal steps when refining higher-level specs. | Map multi-step implementations onto coarser state-machine specs. | Strict 1-to-1 step matching breaks on buffering/retries. |

## Exclusions
Vendor/product choices belong to [research](../../research/SKILL.md) Mode B or live probes. Purely decorative style fads (e.g., glassmorphism, glitch effects) are taste choices, not craft rules. Standard introductory UI nouns (tooltips, breadcrumbs, fade-in) are omitted so lookup stays high-signal.
