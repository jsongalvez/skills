# Composition

Open for visual hierarchy, density, typography, color, imagery, and open visual direction. Apply the mode and change semantics from the [hub](../SKILL.md).

Before setting visual direction, read any existing repo visual design contract, theme config, or token source (settling drift against the shipped surface first). For multi-screen greenfield work with none, record role-token purposes and visual rationale in one repo-local visual-design contract pointing to token definitions in code (never duplicating values or colliding with an architectural `design.md`), rather than per-screen instructions; skip for a single screen or narrow refinement.

## Establish the visual order

- Squint at the surface: can the eye find its entry, then the next meaningful piece? Use size, contrast, position, and whitespace to make the priority visible. Group by proximity and shared alignment first; add borders or background changes where separation carries meaning. Use a modular 4/8pt spacing rhythm, with more space before a heading than after it.
- Let relationships determine form. Align columns when readers compare attributes across records. Use cards when distinct objects need persistent boundaries, not merely to decorate a list. Default to at most two surface levels with no cards nested inside cards. An intentional brief can override these aesthetic defaults.
- In Operate, density is useful: keep parallel columns, available context, shortcuts, and evidence beside actions. Simplifying the appearance must not increase the number of steps required to compare or act.
- Open Operate surfaces directly into the live workspace and Read surfaces directly into readable content, not behind a viewport-filling marketing hero.

## Make it specific to the subject

- In Decide and Explore, show the actual artifact, data, or evidence before decorative chrome. Label charts at the data when possible rather than asking readers to shuttle to a redundant legend. Use photography purposefully: seek a quiet region for text; add a local scrim only where necessary for legibility.
- Render quantitative charts, timelines, and software or architecture diagrams in deterministic HTML/SVG rather than raster image generation; keep dense labels as crisp text with solid background-colored halos where lines cross behind them, and check every rendered label, unit, and metric verbatim against the source data and surrounding prose.
- No fabricated proof. Use actual claims, metrics, prices, people, endorsements, and working links. A clearly identified illustrative example is not a real-world result or transaction.
- For greenfield work where direction is unsettled, render genuinely different interpretations of the subject and compare them on the intended task before committing. Changing colors on the same layout is not distinct exploration. Skip this exercise for an agreed direction or narrow refinement.
- Treat aesthetic conventions as fallbacks, not vetoes: deliberate card grids, strong borders or shadows, visible numbering, kickers, and expressive type may be right for a chosen identity. The Brief Wins; the craft floor still applies.

## Typography

| Mode | Type system |
|---|---|
| Operate / Read | Favor a well-tuned sans family or system font and a stable `rem` scale; differentiate hierarchy by role and weight. |
| Decide / Explore | Earn display/body contrast through the subject and brief; choose fallbacks with compatible metrics. |

- For prose, aim for a measure of `45–75ch`, with `60–75ch` specifically for Read. Let wide tables and code scroll independently or use a wider region. As type gets larger, relatively tighter tracking and leading can help; give small/multiline text room. Compare digits using `font-variant-numeric: tabular-nums`.
- Inspect light text on dark backgrounds; compensate visually for apparent weight or spacing rather than applying the light theme's values blindly. Keep alignment optical as well as geometric. Where supported, `text-box` trimming can align type edges, but check the untrimmed fallback and never clip ascenders or diacritics. Use `text-wrap: balance` for short headings, `text-wrap: pretty` where it improves prose, and verify wrapping on actual content.
- Specify a metric-compatible fallback (for example adjusted `@font-face` metrics) and check its render before the primary font arrives. Set browser surfaces as part of the palette: text selection, caret, focus rings, and scrollbars must remain usable.

## Color, depth, and state

Name tokens for roles such as surface, ink, action, warning, selection and focus; use perceptually ordered OKLCH ramps when color generation helps. When visual direction leaves the palette open, name what in the subject or audience drives the color choice instead of defaulting reflexively to warm beige/terracotta or dark-slate neon. Pair semantic colors with words or shapes and check composite contrast. Tint secondary text to suit colored surfaces rather than dropping in an unrelated neutral. In dark mode assign surface/elevation levels explicitly, not by mechanically inverting every color. Concentric nested corners should share their center: an inset corner radius follows the outer radius less the inset.

**Check the result:** the subject reads at a glance, alignment and grouping clarify actual relationships, comparison density survives, the selected visual system respects the brief, and real text, imagery and both themes sustain the hierarchy.
