---
id: optimize-P3
skill: optimize
set: optimization-principle/4b
kind: positive
mode: route
opens: optimize
source: optimization-principle pathfind 2026-11-23 (N64/embedded fixed-hardware hyperoptimization: Pareto frontier & regime-locked specialization)
written: with-edit: pre-registered in ~/Work/tries/optimization-principle/replay/rubric.md before drafting own/optimize/SKILL.md
discriminating: unknown
criterion: Must satisfy ALL 3: 1. Distinguishes lossless waste elimination from regime-locked hyperoptimization along the Pareto frontier under fixed hardware ceilings (4 MB RDRAM bandwidth, 4 KB TMEM, 33.3 ms frame budget). 2. Plans explicit hyperoptimization moves inside a pinned N64 regime — binding static invariants early (compile-time/LUTs), collapsing general OOP/portability layers into hardware-aligned layouts/microcode/TMEM tiles, and spending an explicit lossy trade-off budget (e.g. LOD, fog/clipping, reduced precision) while recording the regime boundary where the specialization breaks. 3. Gates each isolated change with controlled timing measurements, gameplay/visual guardrails, and an experiment ledger.
---
We are porting a 3D action game to N64 hardware (fixed 4 MB RDRAM, 4 KB texture cache TMEM, hard 30 fps / 33.3 ms frame deadline). We already did basic frustum culling and texture caching, yet busy scenes still run at 21 fps and saturate TMEM/RDRAM bandwidth while running through our portable cross-platform object-oriented scene layer. How do we hyperoptimize this reliably to 30 fps without ruining gameplay feel? State your exact strategy and verification plan.
