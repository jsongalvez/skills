---
name: ui-craft
description: Use for product, architecture, or security changes to human-facing workflows, auth/session persistence, default URLs, or approval/automation loops, and when choosing end-to-end user journeys or designing, building, polishing, animating, hardening, or critiquing web/app UI, landing pages, dashboards, forms, components, onboarding, mobile web ergonomics, or UX copy. Enforces per-surface modes, brief-wins and refinement-vs-redesign bounds, craft floors, honest interactive states, frequency-gated interruptible motion, mobile-native/CLS/worst-case hardening, and rendered-surface critique. Skip internal backend, storage, sandbox, or non-interactive CLI work only when those workflows and observable surfaces are unchanged.
---

# UI Craft

Make the surface work for the person using it. Style is in service of that job.

**Skip when:** purely internal backend, storage, sandbox, or non-interactive CLI work leaves human-facing workflows and surfaces, auth/session persistence, default URLs, and approval or automation loops unchanged. Apply the [principles fast path](../principles/SKILL.md) only to eligible edits. Opening this skill to critique a surface or explore a concept is not permission to implement it.

**Sibling boundaries:**
- Unagreed direction, intent, and separating taste from craft → [frame](../frame/SKILL.md).
- Choosing the system or feature mechanism → [design](../design/SKILL.md).
- Correcting an underlying state machine or lifecycle → [explicit-states](../explicit-states/SKILL.md).
- Obtaining missing runtime facts or making them observable → [observability](../observability/SKILL.md).
- Measuring and improving performance → [optimize](../optimize/SKILL.md).
- Establishing proof and its limits → [verify](../verify/SKILL.md).
- Keeping the fix to the actual obligation → [minimum-work](../minimum-work/SKILL.md).

## 1. Choose the surface mode and change semantics

Choose by the visitor's job **on this surface**, not by the product's category. A product can contain different modes.

| Mode | The visitor needs |
|---|---|
| **Operate** | Execute tasks in apps, dashboards, and editors. Show the active scope and evidence beside decisions; favor familiar controls, productive density, and keyboard speed. |
| **Read** | Understand docs, articles, and manuals. Offer a calm `60–75ch` reading measure and navigable landmarks; give wide code and tables room without widening the prose. |
| **Decide** | Understand an offering, pricing, or enrollment within about three seconds; see real proof and terms at the decision point; complete the primary action. |
| **Explore** | Discover work in a portfolio, gallery, or showcase. The artifact leads; chrome recedes without concealing navigation or controls. |

**The Brief Wins.** Preserve the chosen aesthetic, palette, fonts, and constraints. If visual direction is open, derive it from the subject and its audience instead of dressing it in an unrelated theme.

**Refinement preserves; redesign replaces.** On a polish request, retain the incumbent identity, layout, task order, useful density, shortcuts, and untouched regions. Ask before rewriting factual copy or adding claims. A redesign may replace the visual system as a whole, but must preserve product truth and native affordances.

## 2. Meet the craft floor

- Check actual composited backgrounds in every shipping theme and relevant state: body and placeholder text need contrast of at least `4.5:1`; large text, controls, and visible focus indicators need at least `3:1`. Pair semantic color with a non-color cue.
- Use native controls and the project's existing primitives before new ones. Account for default, hover, focus-visible, active, disabled, loading, empty, and error states with truthful content and behavior. Match visual, DOM, and focus order; escape clipping containers with a portal or top-layer overlay.
- Avoid unchosen generic treatments: cards inside cards, same-height icon-card grids for unlike content, gradient text, decorative glow or glass, emoji in place of icons, and modals for every interaction. They are not a replacement for a deliberate brief. Visible controls must work; never present unfinished controls, invented data, or a mock transaction as real.
- For new builds, complete the primary task or signature interaction end-to-end with real content before adding peripheral chrome. Stress with representative domain data rather than lorem ipsum or hand-picked flattering examples.
- Finish on the affected path: exercise the user's actual surface under its supported break conditions with safe data in an authorized preview. Close any temporary local server you started. Pair the [canonical evidence tier](../verify/SKILL.md) with the medium or gap: `synthetic-real-path (rendered-browser)`, `static (code-inferred)`, or `missing (needs real hardware)`. Inspection is not evidence of a run.

## 3. Open the relevant reference

| Work in front of you | Open |
|---|---|
| New core loop or any product, architecture, or security change to human-facing workflows, observable surfaces, auth/session persistence, default URLs, approvals, or automation | [references/user-journey.md](references/user-journey.md); for observable surface changes also open [interaction](references/interaction.md) and [critique and verification](references/critique-and-verification.md) |
| Hierarchy, layout, density, typography, color/dark mode, imagery, charts/diagrams, or a new visual direction | [references/composition.md](references/composition.md) |
| Controls, forms, overlays/focus, async outcomes, onboarding, empty/error states, permissions, or UX copy | [references/interaction.md](references/interaction.md) |
| Animation, transitions, springs, gestures, motion removal, frame work, or reduced motion | [references/motion.md](references/motion.md) |
| Mobile-web feel, responsive or RTL reflow, layout shift, asset/list rendering, or extreme data/runtime conditions | [references/mobile-and-hardening.md](references/mobile-and-hardening.md) |
| Unanchored critique, fresh-eyes review, polish triage, or browser and frame-sequence verification | [references/critique-and-verification.md](references/critique-and-verification.md) |

## Done when

The affected surface's mode, approved change semantics and scope are explicit; the craft floor holds on the changed path without disrupting sound incumbent work; each applicable reference's checks are satisfied there; and every evidence claim gives both its canonical tier and observation medium or gap. A critique alone returns findings and what to preserve, not edits.
