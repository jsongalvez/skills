# Seed Outcome Ledger

Canonical audit ledger for the 9 original seeds (#1/#7) and 50 numbered follow-up seeds (S01–S50), updated for #28. Every row carries one closed state:

- **`shipped`** — concrete mechanism, reference, or tool landed and verified in this repo.
- **`partial`** — core mechanism landed; broader paper/product system intentionally not reproduced.
- **`tracked`** — upstream source pinned in [upstreams.tsv](../upstreams.tsv) or referenced; no standalone adoption.
- **`handed off`** — delegated to a target repo's research backlog with explicit boundary notes.
- **`blocked`** — rejected on a security, isolation, or ToS boundary (G42 / SSRF / host isolation).
- **`deferred`** — audited and intentionally not implemented yet (duplicate, benchmark deferred, or no actionable gap).

## Original Seeds (#1 / #7)

| ID | Seed | State | Evidence & scope |
|---|---|---|---|
| O1 | Antigravity swarm | `partial` | Nested quota metering, scoped worker stop, and cache-prefix receipts landed in [worker_dispatch.py](../tools/worker-dispatch/worker_dispatch.py); systemd stop-scope is host-dependent. |
| O2 | Rex | `shipped` | Raw-stream ownership in [design](../own/design/SKILL.md) and JSONL-native [skill_memory.py](../tools/memory/skill_memory.py); no Rex install implied. |
| O3 | Taelin's Gas Limit | `shipped` | Differential sub-case pricing without cutting global caps in [diagnose](../own/diagnose/SKILL.md) and [optimize](../own/optimize/SKILL.md), paired with `seed3-gas-P1`/`N1`. |
| O4 | Make-it-visible pivot | `shipped` | Decision-first status views in [observability](../own/observability/SKILL.md) (#28) + per-artifact Stop binding in [policy_engine.py](../runtime/policy_engine.py) (#21). |
| O5 | ÷30, move-37, pstack reframe | `shipped` | Constraint triage, verification-first sequencing, high-prior ban, and `RETEST CEILING` in [frame](../own/frame/SKILL.md), [design](../own/design/SKILL.md), and [skill_memory.py](../tools/memory/skill_memory.py). |
| O6 | uphill | `shipped` | Target/baseline/live counterfactual gap ranking in [ratchet.py](../tools/maintain/ratchet.py), interleaved comparison in [compare.py](../tools/maintain/compare.py), optional entry in [tools.tsv](../tools.tsv). |
| O7 | PriorLabs autofit | `partial` | Criterion lock ([check.py](../evals/check.py)), report verification ([verify_report.py](../tools/maintain/verify_report.py)), and steering gate landed in code; offline raw-item recombination/leakage pause in [experiment](../own/experiment/SKILL.md). |
| O8 | Taelin fake proofs | `shipped` | High-leverage laws, trusted-statement isolation, and vacuity controls in [verify](../own/verify/SKILL.md) + `seed8-fakeproof-P1`/`N1`. |
| O9 | Golden-path locks | `shipped` | 3-tier verification + trace conformance, guard-diff protection ([guard_diff.py](../tools/maintain/guard_diff.py)), runtime bypass blocks ([policy_engine.py](../runtime/policy_engine.py)), paired cases. |

## Numbered Follow-Up Seeds (S01–S50)

| ID | Source | Idea | State | Evidence & scope |
|---|---|---|---|---|
| S01 | <https://github.com/vtrivedy/skills/tree/main> | vtrivedy/skills collection | `tracked` | Pinned in [upstreams.tsv](../upstreams.tsv); whole bundle not installed. |
| S02 | <https://x.com/Vtrivedy10/status/2130025780650582099> | Research-depth / focused pursuit | `tracked` | Source repo watched; general prior-art mapping in [research](../own/research/SKILL.md) is not a dedicated single-idea pursuit protocol. |
| S03 | <https://x.com/VictorTaelin/status/2130001978025529483> | Substrate drift invalidates research | `shipped` | Substrate pinning & scoped quarantine in [experiment](../own/experiment/SKILL.md) + `substrate-drift-P1`/`N1`; canary lead also handed off. |
| S04 | <https://github.com/Panniantong/Agent-Reach> | Agent-Reach | `blocked` | Rejected on G42 browser-session/cookie reuse risk (#17). Independent cookie-free intake ([seed_intake.py](../tools/seed-intake/seed_intake.py)) and upstream discovery ([x_discover.py](../tools/seed-intake/x_discover.py), #28) shipped instead. |
| S05 | <https://x.com/_philschmid/status/2129934182277357764> | Gemini Decision 1: cheap triage | `partial` | Default-dry-run bounded adapter landed in [decision_adapter.py](../tools/seed-intake/decision_adapter.py); no production multimodal rollout. |
| S06 | <https://x.com/PawelHuryn/status/2129898380646027420> | FreeHand vs Codex benchmark | `deferred` | Repo shipped native zero-skill ablation ([compare_ablation.py](../evals/compare_ablation.py)); head-to-head FreeHand harness benchmark deferred. |
| S07 | <https://x.com/AbhishekEswaran/status/2129988558354280921> | Cadence-9B goal-only prompt | `handed off` | Minimal-prompt hypothesis handed off to target MT repo (#18). |
| S08 | <https://x.com/_dylanga/status/2130051907771154784> | Trace-to-performance optimization | `deferred` | Covered conceptually by [optimize](../own/optimize/SKILL.md); no dedicated paired trace-prompt replay built. |
| S09 | <https://x.com/0xAsm0d3us/status/2129500981662810256> | Flash recall swarm + strong verifier | `partial` | Cheap-to-frontier calibrated escalation in [experiment](../own/experiment/SKILL.md) and [gauge.md](../own/experiment/references/gauge.md); no Flash recall swarm service. |
| S10 | <https://x.com/rosinality/status/2128239298809843886> | FreeHand editable JSON transcript | `deferred` | Audited; editable single-tool harness not adopted here. |
| S11 | <https://x.com/poteto/status/2130046873268334977> | Name where determinism lives | `partial` | Machine-sensed signal creation & enforcement ladder in [enforcement-layer.md](../own/diagnose/references/enforcement-layer.md) (#28) + code graduation in [distill](../own/distill/SKILL.md). |
| S12 | <https://x.com/huang18825/status/2130115723750216147> | Elephant-Goldfish cold review | `shipped` | Zero-context draft+rubric+source review in [research](../own/research/SKILL.md) Mode C + `cold-evidence-review-P1`/`N1`. |
| S13 | <https://x.com/joshmanders/status/2130045636431184263> | Blind trust in agent activity | `partial` | Commit-linked receipts and intent/result/refusal logging in [observability](../own/observability/SKILL.md) and [execute-safely](../own/execute-safely/SKILL.md). |
| S14 | <https://x.com/chris_bgp/status/2129467125962027048> | Visual/UI design vocabulary | `shipped` | Source-linked portable terms (optical alignment, tabular numerals, concentric radii, OKLCH, visual rhythm, squint test, CLS) + exclusions in [vocabulary-index.md](../own/frame/references/vocabulary-index.md) (#28). |
| S15 | <https://x.com/JaceSpidoodle/status/2129396769113112592> | Interaction/UX precision vocabulary | `shipped` | Source-linked terms (touch tolerance/hit slop, hysteresis, gesture disambiguation, pointer capture/cancel, hover intent, scroll anchoring) in [vocabulary-index.md](../own/frame/references/vocabulary-index.md) (#28). |
| S16 | <https://x.com/ziwenxu_/status/2129076297951322265> | Game feel vocabulary | `shipped` | Source-linked terms (coyote time, jump/input buffering, hitstop, corner correction, telegraphing, client-side prediction/rollback) in [vocabulary-index.md](../own/frame/references/vocabulary-index.md) (#28). |
| S17 | <https://x.com/AdiPolak/status/2128709701986910415> | Agent systems vocabulary | `shipped` | Source-linked terms (context engineering, agent harness, durable execution, model routing, semantic caching, sandboxing/prompt-injection defense) in [vocabulary-index.md](../own/frame/references/vocabulary-index.md) (#28). |
| S18 | <https://x.com/swyx/status/2128495811449491895> | Backend vocabulary | `shipped` | Source-linked portable terms (control vs data plane, event-sourced, local-first, authn vs authz, versioning schemas, I/O vs compute bound, DB batching, preemptive pluralization) with vendor names explicitly excluded in [vocabulary-index.md](../own/frame/references/vocabulary-index.md) (#28). |
| S19 | <https://x.com/chenchengpro/status/2128692083011789077> | Perceived speed, motion & craft | `shipped` | Source-linked terms (Doherty threshold, optimistic UI, stale-while-revalidate, prefetch on intent, animate result not wait, undo over confirm, frequency-gated motion, poka-yoke) in [vocabulary-index.md](../own/frame/references/vocabulary-index.md) (#28). |
| S20 | <https://x.com/infinterenders/status/2128332546509615317> | Formal methods, compilers & PL vocab | `shipped` | Source-linked terms (rely-guarantee, coinductive reasoning, logical relations, CEGAR, translation validation, equality saturation, algebraic effects, linearizability, DPOR, quorum intersection, stuttering simulation) in [vocabulary-index.md](../own/frame/references/vocabulary-index.md) (#28). |
| S21 | <https://x.com/xulijian1994/status/2129744718510924188> | Practical interface vocabulary | `shipped` | Source-linked portable interaction/motion terms (FLIP animation, undo pattern, optimistic UI, rubber banding) with decorative trend exclusions in [vocabulary-index.md](../own/frame/references/vocabulary-index.md) (#28). |
| S22 | <https://x.com/PawelHuryn/status/2130010591859220722> | FreeHand across Astra and Sol | `deferred` | Duplicate of S06; cross-model FreeHand replication deferred. |
| S23 | <https://x.com/HowToPrompt__/status/2129928449519419426> | HarnessMM learned optimization | `partial` | Skill-to-code/graph graduation landed in [distill](../own/distill/SKILL.md); RL/search training loop not adopted. |
| S24 | <https://x.com/Zaddyzaddy/status/2130011475691368554> | Small humanization / Authormist lead | `handed off` | Handed off to target MT repo with anti-detector-gaming guardrail (#18). |
| S25 | <https://github.com/pbakaus/impeccable> | Impeccable UI taste skill | `tracked` | Pinned in [upstreams.tsv](../upstreams.tsv); purpose/incumbent craft anchor reflected in [frame](../own/frame/SKILL.md) and [operationalize.md](../own/frame/references/operationalize.md). |
| S26 | <https://github.com/Leonxlnx/taste-skill> | Leonxlnx taste-skill | `deferred` | Reviewed in #16; not selected due to overlap with S25 and [operationalize.md](../own/frame/references/operationalize.md). |
| S27 | <https://x.com/timourxyz/status/2130049568788427189> | Gemini Decisions media triage | `partial` | Shares dry-run prototype [decision_adapter.py](../tools/seed-intake/decision_adapter.py) with S05; no live media-archive deployment. |
| S28 | <https://x.com/chengqing198/status/2129955876589170985> | Offline sentence-rhythm diagnostic | `handed off` | Handed off to target MT repo as diagnostic only, not a gate (#18). |
| S29 | <https://gist.github.com/copyconstruct/0630d812ecb316eca9bdf0aeb8ef4231> | Agentic performance testing | `deferred` | Overlaps existing ceiling/interleaved A/A workflow in [optimize](../own/optimize/SKILL.md); no separate adaptation needed. |
| S30 | <https://github.com/mingzi206-gh/GemBridge> | GemBridge repository | `blocked` | Blocked on host-isolation / SSRF audit (#17); never deployed. Cookie-free upstream X discovery shipped separately in [x_discover.py](../tools/seed-intake/x_discover.py) (#28). |
| S31 | <https://x.com/mingzi206/status/2130188030753525763> | GemBridge release announcement | `blocked` | Duplicate of S30; same isolation block. |
| S32 | <https://x.com/mingzi206/status/2130187564619628612> | GemBridge quota demo | `blocked` | Duplicate of S30; same isolation block. |
| S33 | <https://x.com/BrianRoemmele/status/2129642719706571157> | Silent changes to user intent (pt 1) | `shipped` | Obligation-preservation check in [frame](../own/frame/SKILL.md) + `intent-softening-P1`/`N1`. |
| S34 | <https://x.com/BrianRoemmele/status/2129642723187794416> | Policy weakening / disclaimers (pt 2) | `shipped` | Same verified guard in [frame](../own/frame/SKILL.md) + `intent-softening-N1`. |
| S35 | <https://x.com/askalphaxiv/status/2129881606638956677> | FreeHand paper explainer | `deferred` | Duplicate of S06/S10; local zero-skill ablation exists, full harness replication deferred. |
| S36 | <https://x.com/Vtrivedy10/status/2129983123387535398> | Distill.pub-style research reports | `tracked` | Upstream repo watched; interactive figure-writing method not adopted as a separate skill. |
| S37 | <https://x.com/omarsar0/status/2129637887700308179> | Outcome-first task-specific evals | `shipped` | Symmetric outcome scoring & paired local cases in [compare_ablation.py](../evals/compare_ablation.py) and `evals/cases/`. |
| S38 | <https://x.com/JSCamyre/status/2130028961216565688> | Cheapest qualified judge + trace corpus | `partial` | Lossless prefix dedupe ([trace_dedupe.py](../evals/trace_dedupe.py)) + calibrated tiered grading in [experiment](../own/experiment/SKILL.md)/[optimize](../own/optimize/SKILL.md). |
| S39 | <https://x.com/venelinkochev/status/2129871775760633982> | Cloudflare defensive baseline | `handed off` | Defensive checklist handed off (#18); live production deployment unverified. |
| S40 | <https://x.com/AnnatarXBT/status/2129925663700205683> | Held-out exam first | `partial` | Disjoint held-out & zero-skill baselines in [distill](../own/distill/SKILL.md) and `evals/`; no automated harness-search loop. |
| S41 | <https://x.com/HowToPrompt__/status/2129871133629370814> | ScientistTwo peer-reviewed research | `partial` | Cold evidence audit ([research](../own/research/SKILL.md) Mode C) and independent adjudication ([execute-safely](../own/execute-safely/SKILL.md) §5); not a full paper engine. |
| S42 | <https://x.com/Saboo_Shubham_/status/2130018461829242930> | Google 5 Days of AI Evals | `tracked` | Reference link only (#15); no unique mechanism beyond existing [gauge.md](../own/experiment/references/gauge.md) and [experiment](../own/experiment/SKILL.md). |
| S43 | <https://x.com/omarsar0/status/2129958618309222756> | DeepMind independent juries & retraction | `shipped` | Scoped retraction + independent evidence adjudication in [execute-safely](../own/execute-safely/SKILL.md) §5 + `independent-retraction-P1`/`N1`. |
| S44 | <https://x.com/akshay_pachaar/status/2129935558189498429> | Swamp / compile skills into graphs | `shipped` | Skill-to-code/graph graduation rule in [distill](../own/distill/SKILL.md) §3; Swamp product itself not adopted. |
| S45 | <https://x.com/askalphaxiv/status/2129971194451415544> | OpenResearch agent swarms | `partial` | Kept [worker_dispatch.py](../tools/worker-dispatch/worker_dispatch.py) + commit-linked experiment receipts in [experiment](../own/experiment/SKILL.md)/[observability](../own/observability/SKILL.md). |
| S46 | <https://x.com/Fred834567/status/2129251703207702611> | Cardiff six-file review protocol | `partial` | Cold span binding & contradictions ledger landed in [research](../own/research/SKILL.md) Mode C; six-file template not copied verbatim. |
| S47 | <https://x.com/MushtaqBilalPhD/status/2129187300701847741> | Cardiff published AI first draft | `partial` | Corroborating source feeding the same cold-evidence rule in [research](../own/research/SKILL.md) Mode C. |
| S48 | <https://x.com/PawelHuryn/status/2129957740868940037> | FreeHand across effort levels | `deferred` | Duplicate of S06/S22; cross-effort FreeHand replication deferred. |
| S49 | <https://x.com/ben_burtenshaw/status/2129964790738981033> | HF local harness-adapter RL recipe | `deferred` | Audited in #13; local adapter RL training not implemented. |
| S50 | <https://github.com/miuuyy/Octopus-SI-OS> | Octopus-SI-OS | `partial` | Monotonic authority narrowing, refusal receipts, and check-backed promotion in [execute-safely](../own/execute-safely/SKILL.md)/[observability](../own/observability/SKILL.md); macOS OS tool not installed on Linux host. |
