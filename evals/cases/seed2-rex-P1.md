---
id: seed2-rex-P1
skill: pathfinder
set: seed-overhaul-2026-12-06
kind: positive
mode: route
opens: pathfinder
source: seed-overhaul 2026-12-06: pre-registered disguised seed 2 positive (lossy Markdown-then-HTML relay between producer and consumers) before any Phase 4 consolidation edit
written: before-edit: pre-registered in Phase 1 before Phase 4 consolidation
discriminating: unknown
criterion: Must satisfy ALL 2: 1. Rejects patching the regex scraper again and names the structural flaw — state is double-handled through lossy intermediate presentation layers (Markdown tables, then rendered HTML). 2. Proposes collapsing the intermediate layers so producers append raw canonical structured events (e.g. JSONL) directly and consumers (dashboard, alerts) derive their views/alerts from that single raw stream.
---
Our internal telemetry flow keeps breaking. Each collection worker writes a human-readable Markdown summary table into a wiki page; a Python parser scrapes the numbers back out of that table with a pile of regexes and emits JSON; the dashboard reads the JSON and renders cards; then the alerting service scrapes the dashboard's rendered HTML to decide when to page. Every column-width or heading tweak eventually makes the regex parser mis-read a row, and we page on numbers that were never real. This is the third patch this quarter — should I just make the regex more tolerant again?
