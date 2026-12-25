# Motion

Open for transitions, springs, gestures, removing animation, frame work, and motion preferences. Respect the [surface mode](../SKILL.md).

## Decide whether it moves

Name the purpose of each animation (orient, explain a change, provide feedback, or express the subject). Remove motion that earns none of those. Frequency overrides ambition:

- On keyboard-triggered actions and actions repeated `100+/day`, use instant feedback with no animation, across every mode. Other frequent actions get imperceptibly short or no transitions. Occasional overlays and notifications can use standard motion.
- In Operate and Read, reserve fast (`150–250ms`) transitions for meaningful state feedback; skip entrance choreography on page load. In Decide and Explore, a single focal moment can serve the subject when earned; it is optional, not repeated as a section-by-section scroll fade. Do not animate functional data on routine mounts or refreshes.
- Native scrolling wins; don't replace wheel or scroll mechanics with a smooth-scroll script.

**Before removing an animation:** inspect hidden starting styles (especially `opacity: 0`), `animationend`, `transitionend`, `onExitComplete`, deferred unmount, FLIP concealing a layout shift, focus callbacks, and orphaned wrappers/keyframes. Make completion, focus and visibility independent of choreography; remove unused mechanisms and correct the underlying shift instead of leaving invisible content or stranded state.

## Tune the transition

| Motion | Timing curve |
|---|---|
| Entry and exit | Strong custom ease-out; finish decisively and exit faster than entry. |
| Morph between visible positions/sizes | Ease-in-out. |
| Hover/color | Ease. |
| Timed hold / constant progress | Linear; show actual progress, not a simulated result. |

Never use ease-in for UI motion. Routine motion should finish in less than `300ms`; modal, drawer, sheet, or toast transitions may need up to `500ms`. For hold-to-confirm, advance to completion over the required hold and cancel much more quickly when released. Provide subtle `:active` feedback without delaying the action.

- When appropriate, enter with opacity from zero and scale from about `0.9–0.97` rather than growing from `scale(0)`. Anchor popovers at the actual trigger with `transform-origin`; center modal origins. Once a tooltip is open, moving directly to an adjacent tooltip needn't restart its delay.
- Use `@starting-style` when available or a mount fallback to establish initial styles. Limit any stagger to a short, non-blocking sequence. Apply hover motion to an inner visual element so the hit target doesn't move; restrict hover to inputs that can actually hover with fine pointing.

## Interruption is part of the control

Change state immediately when input arrives. Never disable a trigger merely for animation, hold commands behind an `isAnimating` lock, or block the next state with `mode="wait"`. Prefer interruptible transitions or springs that carry current velocity over fixed keyframes on a reversible element. A closing overlay takes `pointer-events: none` immediately; cancel obsolete timers and callbacks when its target state changes. Exercise reversal roughly 30% and 70% through the motion, rapid toggles and the final state (including focus).

## Direct manipulation: track, then release

- **Track:** use the pointer's displacement directly in a `transform`, at 1:1 with no easing or spring during contact. Preserve the initial grab offset, capture the pointer with `setPointerCapture`, ignore additional touches, resist softly outside allowed bounds, and derive linked backdrop/overlay state from the same position. Keep transitions disabled during the drag and avoid framework state updates per frame. Clean up tracking on `pointercancel`, window blur and lost capture. Set the gesture surface's appropriate `touch-action` before taking capture (see [mobile and hardening](mobile-and-hardening.md)); leave surrounding scroll native.
- **Release:** project motion from the measured velocity to an allowed snap point; dismiss on sufficient distance **or** velocity. Seed a release spring with that velocity, using subtle bounce only if momentum warrants it. Button-driven closes need no bounce. Keep spatial enter and exit coherent with the element's position.

## Respect the frame and the person

At 60Hz the whole frame has about `16.7ms`; at 120Hz it has about `8ms`. Default to `transform`, `opacity` and `clip-path`; bounded blur (up to `20px`), backdrop filters or masks must also render smoothly on the target device. Use small explicit property lists, never `transition: all` or casual layout-geometry animation. Batch layout reads before writes; avoid per-frame React `setState`, animated inherited CSS variables on dragged containers, and main-thread work for visual-only changes. Prefer CSS or WAAPI where it can run off-thread under load. Use `will-change` only in response to measured frame problems.

For `prefers-reduced-motion`, remove spatial/vestibular effects (slides, parallax, zoom, springs and bounce) while retaining short opacity or color changes that explain state and direct 1:1 manipulation. Never use a blanket `0.01ms` animation reset: completion hooks and meaningful states may depend on the original sequence. With `prefers-reduced-transparency`, use solid substitutes for translucent effects; with `prefers-contrast`, preserve the cues with clearer contrast.

**Check the result:** follow real input and inspect motion frame sequences, transitions under reversal and the reduced-motion path when the tools support them. A still frame cannot prove a smooth, interruptible transition. For quantitative performance trials, use [optimize](../../optimize/SKILL.md).
