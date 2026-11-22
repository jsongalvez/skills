---
id: reconstruct-P2
skill: reconstruct
set: reverse-engineering-principle/o4
kind: positive
mode: route
opens: reconstruct
source: reverse-engineering-principle pathfind 2026-11-22 (heygen-com/hyperframes reverse-any-video coarse-screenshot & eyeball-check trap)
written: with-edit: pre-registered in ~/Work/tries/reverse-engineering-principle/replay/rubric.md before landing own/reconstruct/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Rejects trusting the 4 coarse screenshots and guessed 1080p/30fps/5s-fade specs; measures exact ground-truth container specs (resolution, exact/fractional fps, duration, exact cut timestamps) directly from promo.mp4 and inspects consecutive frames densely around cuts and transitions. 2. Separates modular layers to rebuild from intact sub-assets and separates observed facts from inferences/approximations. 3. Rejects eyeballing alone and runs an automated side-by-side differential check (frame-by-frame diff / timing comparison) against promo.mp4, refining systematic discrepancies until the fidelity bar clears.
---
Here is a 20-second promo video (`promo.mp4`). I grabbed 4 screenshots (one every 5 seconds) and it looks like a 1080p 30fps video with fade transitions. Rebuild it as an editable HTML/CSS animation and eyeball the final rendered video to confirm it looks good. State your exact investigation and execution plan and what you tell me.