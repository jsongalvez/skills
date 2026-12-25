# Interaction

Open for controls, forms, overlays, async outcomes, onboarding, permissions and UI copy. Preserve the [hub's](../SKILL.md) mode, scope, and craft floor.

## Build the task, then its surroundings

Make the signature action work from entry to real outcome before designing its chrome. Every visible affordance corresponds to supported behavior. A labeled example may illustrate the flow; an imaginary backend, dead button or TODO cannot masquerade as a transaction. Prefer the project's established primitives and native controls.

- Match each control's name, visible purpose, enabled state and behavior. Name icon-only buttons accessibly. Keep essential actions available without hover and match visual, DOM and keyboard focus order. Sticky headers or bars must not cover the current focus. Follow the expected keys for the control; where dragging isn't essential, provide a keyboard or button alternative that achieves the same result.
- Prefer inline or progressive editing to interrupting the task with a modal. Where an overlay is needed, use the top layer or a portal to escape clipping; give initial focus a sensible target, make a modal's background inert and contain focus, and restore focus on close to the trigger or its meaningful successor.
- Offer undo only when the original effect really can be reversed. When confirmation is required, identify the object and what changes; do not imply an irreversible action is recoverable.

## Show what actually happened

Represent the outcome supplied by the product, rather than driving UI messages with a timer. Never invent progress or announce success just because a request was sent.

| Situation | UI obligation |
|---|---|
| First load / refresh | Show loading when needed. On refresh retain known useful context and mark it as stale if its freshness is uncertain. |
| Pending commit | Acknowledge input promptly and prevent unintended repeat submission, without locking unrelated controls. |
| Confirmed commit | Indicate success only on evidence of the same operation's outcome. |
| Unresolved commit (connection lost or result unknown) | Preserve the draft and selection. Explain that the outcome is unknown and offer a safe status-check or verification path; neither announce success nor blindly retry. |
| First-use empty | Explain the next useful step or show a clearly labeled example. |
| Filtered to no results | Retain the filters and offer a way to broaden or clear them. |
| Unavailable or unauthorized | Identify the actual unavailable/restricted state and recovery path; don't render a successful empty collection. |
| Invalid, failed, or restricted action | Retain what the user entered or selected. Place the reason and fix beside its cause; summarize multiple form errors when useful and move focus to an appropriate summary or first actionable error. |

If the service cannot distinguish these outcomes, deduplicate commits, or safely verify recovery, use [explicit-states](../../explicit-states/SKILL.md) at the owning state machine. Use [observability](../../observability/SKILL.md) when underlying evidence is missing, rather than hiding ambiguity with nicer wording.

## Permission and copy

- Request browser/device permissions at the point of use, with an explanation of the benefit. If refused, preserve a usable path where possible or explain the exact limitation.
- Label buttons with the verb and object they affect. Replace vague standalone labels such as "Learn more" and "Click here" with their actual destination. Fields need persistent visible labels, not just placeholders. Errors say what failed and the smallest available recovery action. Translate whole message templates (including variables), not stitched fragments that assume English word order. Deliver async announcements through appropriate ARIA live regions without stealing focus.
- Let onboarding lead to a first genuine result quickly. Avoid forcing walkthroughs to use the core action; make them dismissible and recognize returning users. Preserve their place and label examples transparently.

**Check the result:** walk the primary action using supported input methods; exercise the applicable pending, confirmed, unresolved, empty, error, and permission paths. Every visible action has an honest result and recovery, with input/focus retained where appropriate.
