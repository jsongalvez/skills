# Mobile and hardening

Open for mobile web ergonomics, responsive/RTL reflow, layout stability, media/list rendering and extreme data or runtime conditions. Preserve the [hub's](../SKILL.md) density and scope.

## Let mobile input behave natively

- Gate hover-only styling with `@media (hover: hover) and (pointer: fine)`, not user-agent or screen-width guessing. Use transparent `-webkit-tap-highlight-color` only alongside visible `:active` or pointerdown feedback.
- Use `100dvh` for app shells and viewport-filling sheets that should track the visible area; use `100svh` for heroes that should remain stable as browser chrome moves. Avoid raw `100vh`. Keep controls reachable with the actual keyboard and browser bars.
- On coarse pointers give text inputs at least `16px` font size, with the appropriate `type`, `inputmode` and `enterkeyhint`. Preserve zoom; do not set `user-scalable=no` or `maximum-scale=1`.
- Use `touch-action: manipulation` for tappables and axis-specific `pan-x`, `pan-y` or `none` only where a gesture needs ownership. Use `overscroll-behavior: contain` or `none` where scroll chaining is wrong, not non-passive touchmove hacks. Never deprive the page of native scrolling.
- Where the page extends to the edges, pair `viewport-fit=cover` with the corresponding safe-area variables (for example `env(safe-area-inset-bottom, 0px)`) on affected bars and sheets. Set `user-select: none` and `-webkit-touch-callout: none` on controls only, not the body. Supply `theme-color` values with `prefers-color-scheme` media conditions for both light and dark schemes.
- Provide hit targets of at least `44×44px`; invisible hit-area expansion can retain compact artwork as long as neighbors don't overlap. A desktop browser or emulation does not prove touch ergonomics, mobile keyboard/chrome behavior, or device-specific frame work; report real-hardware gaps.

## Reflow by content and container

Exercise 320px and 390px phone widths, intermediate container widths, desktop, landscape and 200% text zoom. Preserve comparison relationships with reachable horizontal scrolling or a true comparison view instead of flattening an expert table into disconnected cards. In Read, wide tables/code should not alter the prose measure. Test right-to-left surfaces using `dir="rtl"`, logical margins, padding and alignment; preserve physical centering and leave nondirectional icons unmirrored.

## Remove layout shift at its source

Inspect both a cold, throttled load and the settled page after interactions. Look for late banners, font swaps, unmeasured media, validation moving the submit target, Copy → Copied changing width, varying digit width, hover font-weight/border changes, scrollbar jumps on dialog open and feeds that prepend or append content.

Reserve the final geometry: explicit width/height or aspect ratio, skeletons matching final size, metric-adjusted fallback fonts, tabular digits, stable border space, `scrollbar-gutter: stable`, and space for validation feedback. Preserve the person's scroll position through feed updates unless they requested movement. A deliberate expansion after the user chooses it is different from unsolicited displacement. Fix the cause instead of hiding, fading, or delaying the render until a shift goes unseen.

Size and prioritize the main hero asset eagerly; defer nonessential assets and code. Keep rich media and WebGL work bounded with a static alternative. Paginate or virtualize lists when actual scale warrants it, preserving comparison, find, scroll position, selection, and return to the item. Use [optimize](../../optimize/SKILL.md) for quantitative latency or throughput claims.

**Web-platform compatibility:** Follow the project's declared browser or runtime targets; where none are declared, build task-critical behavior on **Baseline Widely Available** web-platform primitives. Pair Newly Available or vendor-specific enhancements with an exercised task-preserving fallback unless the declared target is verified to support them natively.

## Break it with believable extremes

Feed realistic extreme values through the actual data seam, not a hand-edited CSS example.

| Stress | What must hold |
|---|---|
| Long, unbroken emails and URLs | Allow shrinking flex/grid items (`min-width: 0`, `minmax(0, 1fr)`) and `overflow-wrap: anywhere` where appropriate. Keep controls reachable. |
| Tall scripts, diacritics, one-character names | Preserve line height and full glyphs. Derive initials or short labels on grapheme boundaries with `Intl.Segmenter` or a grapheme-safe equivalent. |
| Missing optional fields; counts of 0, 1, or 1,000+ | No orphaned dots or separators. Use `Intl.PluralRules` and `Intl.NumberFormat` for localized copy and values. |
| Broken image; multi-line row | Supply a usable `onError` fallback and reserve image geometry; use `object-fit: cover` for intended crops. Give avatars and fixed actions `flex-shrink: 0`; top-align avatars alongside multi-line text. |
| Text overflow | Choose wrap or truncate per field. If truncated, expose full text to keyboard and touch; don't truncate amounts or dates. |
| Untrusted display text | Escape untrusted content rather than inserting executable markup (XSS). On human approval, diff and review surfaces, strip or visibly escape bidi overrides/embeddings and isolates (`U+202A–U+202E`, `U+2066–U+2069`), directional marks (`U+200E–U+200F`, `U+061C`) and invisible formatters (`U+200B–U+200D`, `U+FEFF`) in agent- or repo-authored text **for display only**. Preserve exact raw bytes for storage and hashing. Keep ordinary `dir="rtl"` prose intact; never force direction overrides around LTR commands or paths. |

Try first launch, empty and huge datasets, invalid input, rapid repeated submit (idempotency matters), intermittent/slow/offline/error responses, denied permissions, reload and relaunch, interrupted and multi-touch gestures, small and wide viewports and both themes. Verify the task can be recovered without losing valid input, creating duplicates, or leaving stuck controls; retain the right state after reload. Inspect console errors and unexpected idle work or memory growth on an interactive surface.

**Check the result:** observe the real path across applicable conditions without uncontrolled displacement, clipped controls, unreadable data, unintended duplicate effects, or broken recovery. State what needed hardware or other evidence you couldn't exercise.
